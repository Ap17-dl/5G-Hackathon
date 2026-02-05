"""
CHECKPOINT 5 (Part 2): Streamlit Dashboard for 5G Crime Analytics Platform.

Interactive web interface showing:
- Live crime heatmap
- Hotspot evolution
- Risk prediction panel
- Alert feed
- Geo-fenced zones
- Ethics & Privacy panel
"""

import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
from datetime import datetime, timedelta
import requests

from processing.ingest import DataIngestor
from processing.aggregation import DataAggregator
from models.hotspot_detection import HotspotDetector
from models.predictive_model import PredictiveModel
from alerts.geofencing import GeofenceManager
from utils.config import (
    CITY_BOUNDS, CITY_GRID_SIZE, DASHBOARD_REFRESH_INTERVAL,
    ALERT_THRESHOLD
)


# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="5G Crime Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    .alert-critical {
        background: #ffcccc;
        color: #cc0000;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .alert-high {
        background: #ffe6cc;
        color: #ff8c00;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
    .alert-medium {
        background: #ffffcc;
        color: #ff9900;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================================
# SESSION STATE & INITIALIZATION
# ============================================================================

@st.cache_resource
def load_components():
    """Load all analytics components."""
    with st.spinner("🔄 Initializing analytics components..."):
        # Data loading
        ingestor = DataIngestor()
        df = ingestor.load_from_csv()
        
        # Aggregation
        aggregator = DataAggregator()
        aggregator.ingest_raw_data(df)
        df_agg = aggregator.aggregate_spatial_temporal(df)
        aggregator.store_aggregated(df_agg)
        
        # Hotspot detection
        df_crimes = df[df['crime_type'] != 'none'].copy()
        hotspot_detector = HotspotDetector()
        hotspot_detector.detect_hotspots_dbscan(df_crimes)
        zone_risks = hotspot_detector.compute_zone_risk_scores(df_agg, df_crimes)
        geojson_heatmap = hotspot_detector.generate_geojson_heatmap(zone_risks)
        
        # Predictive model
        df_features = aggregator.extract_features_for_ml(df_agg)
        predictive_model = PredictiveModel()
        if not predictive_model.load_model():
            predictive_model.train(df_features)
            predictive_model.save_model()
        
        # Geo-fencing
        geofence_manager = GeofenceManager()
        for zone_id, risk_score in zone_risks.items():
            if risk_score > 60:
                geofence_manager.create_geofence(zone_id, risk_score)
                # Evaluate zone for alerts
                zone_agg = df_agg[df_agg['zone_id'] == zone_id]
                if len(zone_agg) > 0:
                    geofence_manager.evaluate_zone_for_alerts(
                        zone_id, zone_agg.iloc[0], risk_score
                    )
        
        return {
            'ingestor': ingestor,
            'df': df,
            'aggregator': aggregator,
            'df_agg': df_agg,
            'df_crimes': df_crimes,
            'hotspot_detector': hotspot_detector,
            'zone_risks': zone_risks,
            'geojson_heatmap': geojson_heatmap,
            'predictive_model': predictive_model,
            'df_features': df_features,
            'geofence_manager': geofence_manager,
        }


# Load components
components = load_components()


# ============================================================================
# SIDEBAR NAVIGATION
# ============================================================================

st.sidebar.title("🗺️ 5G Crime Analytics")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Select View:",
    [
        "🏠 Dashboard",
        "🔴 Hotspots",
        "⚠️ Alerts",
        "🔮 Predictions",
        "🛡️ Ethics & Privacy",
    ],
)

st.sidebar.markdown("---")
st.sidebar.subheader("ℹ️ System Status")
st.sidebar.metric("Zones Analyzed", len(components['zone_risks']))
st.sidebar.metric(
    "High-Risk Zones",
    sum(1 for z in components['zone_risks'].values() if z > 60)
)
st.sidebar.metric(
    "Active Alerts",
    len(components['geofence_manager'].get_active_alerts())
)
st.sidebar.metric(
    "Last Updated",
    datetime.now().strftime("%H:%M:%S"),
)


# ============================================================================
# PAGE 1: MAIN DASHBOARD
# ============================================================================

def page_dashboard():
    st.title("📊 5G Crime Analytics Dashboard")
    st.markdown("""
    Real-time crime hotspot detection and predictive analytics using anonymized 5G metadata.
    """)
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Events",
            len(components['df']),
            delta=f"Last 24h"
        )
    
    with col2:
        crimes = len(components['df_crimes'])
        st.metric(
            "Crime Incidents",
            crimes,
            delta=f"Detected"
        )
    
    with col3:
        high_risk = sum(1 for z in components['zone_risks'].values() if z > 60)
        st.metric(
            "High-Risk Zones",
            high_risk,
            delta=f"Critical"
        )
    
    with col4:
        alerts = len(components['geofence_manager'].get_active_alerts())
        st.metric(
            "Active Alerts",
            alerts,
            delta=f"Generated"
        )
    
    st.markdown("---")
    
    # Interactive map with heatmap
    st.subheader("🗺️ Crime Heatmap")
    
    # Create folium map
    m = folium.Map(
        location=[
            (CITY_BOUNDS['min_lat'] + CITY_BOUNDS['max_lat']) / 2,
            (CITY_BOUNDS['min_lon'] + CITY_BOUNDS['max_lon']) / 2,
        ],
        zoom_start=13,
        tiles='OpenStreetMap',
    )
    
    # Add heatmap zones
    geojson_heatmap = components['geojson_heatmap']
    
    for feature in geojson_heatmap['features']:
        props = feature['properties']
        risk_level = props['risk_level']
        risk_score = props['risk_score']
        
        color = {
            'HIGH': '#d62728',
            'MEDIUM': '#ff7f0e',
            'LOW': '#2ca02c',
        }.get(risk_level, '#grey')
        
        folium.GeoJson(
            feature,
            style_function=lambda x, color=color: {
                'fillColor': color,
                'color': color,
                'weight': 2,
                'opacity': 0.8,
                'fillOpacity': 0.6,
            },
            popup=f"Zone {props['zone_id']}: Risk {risk_score:.1f} ({risk_level})",
        ).add_to(m)
    
    # Add geofences
    for geofence in components['geofence_manager'].get_geofence_polygons():
        folium.Circle(
            location=[geofence['center_lat'], geofence['center_lon']],
            radius=geofence['radius_km'] * 1000,
            popup=f"Geofence: Zone {geofence['zone_id']}",
            color='red',
            fill=False,
            weight=2,
            dash_array='5, 5',
        ).add_to(m)
    
    st_folium(m, width=1400, height=600)
    
    # Risk statistics
    st.subheader("📈 Risk Distribution")
    
    risk_levels = {
        'HIGH': sum(1 for z in components['zone_risks'].values() if z >= 66),
        'MEDIUM': sum(1 for z in components['zone_risks'].values() if 33 <= z < 66),
        'LOW': sum(1 for z in components['zone_risks'].values() if z < 33),
    }
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.bar_chart(pd.DataFrame(
            list(risk_levels.items()),
            columns=['Risk Level', 'Count']
        ).set_index('Risk Level'))
    
    with col2:
        st.metric("Average Risk Score", f"{np.mean(list(components['zone_risks'].values())):.1f}")
        st.metric("Max Risk Score", f"{max(components['zone_risks'].values()):.1f}")
        st.metric("Min Risk Score", f"{min(components['zone_risks'].values()):.1f}")


# ============================================================================
# PAGE 2: HOTSPOTS
# ============================================================================

def page_hotspots():
    st.title("🔴 Hotspot Analysis")
    st.markdown("""
    Spatial clustering of crime incidents and zone-level risk scores.
    """)
    
    # Hotspot clusters
    st.subheader("🎯 Detected Crime Clusters")
    
    clusters = components['hotspot_detector'].hotspots
    if clusters and len(clusters) > 0:
        cluster_df = pd.DataFrame([
            {
                'Cluster': f['id'],
                'Size': f['size'],
                'Center Lat': round(f['center_lat'], 4),
                'Center Lon': round(f['center_lon'], 4),
            }
            for f in clusters
        ])
        st.dataframe(cluster_df, use_container_width=True)
    else:
        st.info("No hotspot clusters detected yet.")
    
    st.markdown("---")
    
    # Zone risk scores
    st.subheader("📊 Zone Risk Scores")
    
    zone_risk_df = pd.DataFrame([
        {
            'Zone ID': zone_id,
            'Risk Score': risk_score,
            'Risk Level': 'HIGH' if risk_score >= 66 else ('MEDIUM' if risk_score >= 33 else 'LOW'),
        }
        for zone_id, risk_score in sorted(
            components['zone_risks'].items(),
            key=lambda x: x[1],
            reverse=True
        )
    ])
    
    # Color code by risk level
    def highlight_risk(row):
        if row['Risk Level'] == 'HIGH':
            return ['background-color: #ffcccc'] * len(row)
        elif row['Risk Level'] == 'MEDIUM':
            return ['background-color: #ffe6cc'] * len(row)
        else:
            return ['background-color: #ccffcc'] * len(row)
    
    st.dataframe(
        zone_risk_df.style.apply(highlight_risk, axis=1),
        use_container_width=True,
        height=400,
    )


# ============================================================================
# PAGE 3: ALERTS
# ============================================================================

def page_alerts():
    st.title("⚠️ Alert Feed")
    st.markdown("""
    Real-time alerts based on risk thresholds, crowd anomalies, and crime patterns.
    """)
    
    alerts = components['geofence_manager'].get_active_alerts()
    
    if len(alerts) == 0:
        st.info("✅ No active alerts at this time.")
    else:
        # Alert summary
        summary = components['geofence_manager'].get_alert_summary()
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Active", summary['total_active'])
        with col2:
            st.metric("🔴 Critical", summary['severity_breakdown']['CRITICAL'])
        with col3:
            st.metric("🟠 High", summary['severity_breakdown']['HIGH'])
        with col4:
            st.metric("🟡 Medium", summary['severity_breakdown']['MEDIUM'])
        
        st.markdown("---")
        
        # Alert list
        st.subheader("📋 Active Alerts")
        
        for alert in sorted(alerts, key=lambda x: x['timestamp'], reverse=True)[:20]:
            severity = alert['severity']
            alert_type = alert['alert_type']
            risk_score = alert['risk_score']
            timestamp = alert['timestamp']
            
            # Color based on severity
            if severity == 'CRITICAL':
                st.markdown(f"""
                <div class='alert-critical'>
                    <b>🔴 {severity}</b> | Zone {alert['zone_id']} | {alert_type} | Risk: {risk_score:.1f}
                    <br><small>{timestamp}</small>
                </div>
                """, unsafe_allow_html=True)
            elif severity == 'HIGH':
                st.markdown(f"""
                <div class='alert-high'>
                    <b>🟠 {severity}</b> | Zone {alert['zone_id']} | {alert_type} | Risk: {risk_score:.1f}
                    <br><small>{timestamp}</small>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class='alert-medium'>
                    <b>🟡 {severity}</b> | Zone {alert['zone_id']} | {alert_type} | Risk: {risk_score:.1f}
                    <br><small>{timestamp}</small>
                </div>
                """, unsafe_allow_html=True)


# ============================================================================
# PAGE 4: PREDICTIONS
# ============================================================================

def page_predictions():
    st.title("🔮 Crime Risk Predictions")
    st.markdown("""
    Machine learning predictions of crime probability in the next time window.
    """)
    
    st.subheader("📈 Predictive Model")
    
    # Model info
    model_info = components['predictive_model'].get_model_info()
    
    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Model Type:** {model_info['model_type']}")
        st.write(f"**Estimators:** {model_info['n_estimators']}")
    with col2:
        st.write(f"**Max Depth:** {model_info['max_depth']}")
        st.write(f"**Features:** {model_info['n_features']}")
    
    st.markdown("---")
    
    # Feature importance
    st.subheader("🔍 Top Features")
    
    features = components['predictive_model'].get_feature_importance(top_n=8)
    feat_df = pd.DataFrame(features, columns=['Feature', 'Importance'])
    
    st.bar_chart(feat_df.set_index('Feature'))
    
    st.markdown("---")
    
    # Zone prediction selector
    st.subheader("🎯 Predict Zone Crime Probability")
    
    zone_id = st.slider(
        "Select Zone ID:",
        min_value=0,
        max_value=CITY_GRID_SIZE ** 2 - 1,
        value=0,
    )
    
    # Get latest features for zone
    latest = components['aggregator'].get_latest_zone_features(zone_id)
    
    if latest is None:
        st.warning(f"No data available for zone {zone_id}")
    else:
        # Prepare features
        zone_features = {
            'historical_crime_count': latest.get('crime_count', 0),
            'crowd_density_change': 0.0,
            'crowd_density_variance': latest.get('crowd_density_variance', 0),
            'avg_crowd_density': latest.get('avg_crowd_density', 0),
            'max_movement_speed': latest.get('max_movement_speed', 0),
            'is_weekend': latest.get('is_weekend', 0),
            'has_event': 1 if latest.get('events_present', 0) > 0 else 0,
            'hour_morning': 1 if latest.get('hour_category') == 'morning' else 0,
            'hour_afternoon': 1 if latest.get('hour_category') == 'afternoon' else 0,
            'hour_evening': 1 if latest.get('hour_category') == 'evening' else 0,
            'hour_night': 1 if latest.get('hour_category') == 'night' else 0,
        }
        
        crime_prob = components['predictive_model'].predict_for_zone(zone_features)
        
        # Display prediction
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                f"Zone {zone_id} Crime Probability",
                f"{crime_prob * 100:.1f}%",
            )
        
        with col2:
            if crime_prob > 0.7:
                st.error("🔴 High Risk")
            elif crime_prob > 0.4:
                st.warning("🟠 Medium Risk")
            else:
                st.success("🟢 Low Risk")
        
        # Zone features
        st.subheader("📊 Zone Features")
        
        feat_display = pd.DataFrame({
            'Feature': list(zone_features.keys()),
            'Value': list(zone_features.values()),
        })
        
        st.dataframe(feat_display, use_container_width=True)


# ============================================================================
# PAGE 5: ETHICS & PRIVACY
# ============================================================================

def page_ethics():
    st.title("🛡️ Ethics & Privacy")
    st.markdown("""
    This platform is designed with privacy and ethical AI principles at its core.
    """)
    
    # Privacy principles
    st.subheader("🔐 Privacy Safeguards")
    
    st.markdown("""
    ✅ **No Individual Tracking**
    - The system operates only on aggregated, anonymized data
    - No personal identifiers or device tracking
    - No facial recognition or biometric data
    
    ✅ **Data Aggregation**
    - All observations are aggregated at the zone level
    - Temporal aggregation (hourly windows) obscures individual movements
    - Crowd density is anonymized statistical data
    
    ✅ **5G Metadata Only**
    - Uses only non-personal 5G cell tower metadata
    - Crowd density and movement patterns (anonymized)
    - No content inspection or personal data
    
    ✅ **Synthetic Demonstration Data**
    - This demo uses entirely synthetic data
    - No real crime records or surveillance feeds
    - Designed to demonstrate analytics capabilities safely
    """)
    
    st.markdown("---")
    
    st.subheader("⚖️ Ethical AI Principles")
    
    st.markdown("""
    **1. Decision Support, Not Deterministic**
    - Predictions are probabilistic support tools for human decision-makers
    - Not used for autonomous enforcement or arrests
    - Requires human review and judgment
    
    **2. Transparency**
    - Clear feature importance and model explainability
    - Stakeholders understand how predictions are made
    - Regular audits and bias assessments
    
    **3. Fairness**
    - Model training includes fairness constraints
    - Monitoring for disparate impact across geographic areas
    - Regular evaluation for demographic bias
    
    **4. Accountability**
    - All alerts and actions are logged
    - Clear audit trail for decision-making
    - Regular oversight and review processes
    
    **5. Community Benefit**
    - Goals aligned with public safety and community well-being
    - Not designed to surveil or discriminate against communities
    - Used to prevent crimes, not to over-police neighborhoods
    """)
    
    st.markdown("---")
    
    st.subheader("📋 Regulatory Compliance")
    
    st.markdown("""
    - **GDPR Compliant**: No personal data processing
    - **Accessibility**: Aggregated, zone-level insights only
    - **Bias Mitigation**: Regular fairness audits
    - **Oversight**: Human review of all high-risk recommendations
    """)
    
    st.markdown("---")
    
    st.subheader("📚 Further Reading")
    
    st.markdown("""
    - [AI Now Institute Report on Predictive Policing](https://ainowinstitute.org/)
    - [Partnership on AI - Algorithmic Risk Assessment](https://www.partnershiponai.org/)
    - [Tech Policy Lab - Ethical Frameworks for Smart Cities](https://techpolicy.org/)
    """)


# ============================================================================
# MAIN ROUTING
# ============================================================================

if page == "🏠 Dashboard":
    page_dashboard()
elif page == "🔴 Hotspots":
    page_hotspots()
elif page == "⚠️ Alerts":
    page_alerts()
elif page == "🔮 Predictions":
    page_predictions()
elif page == "🛡️ Ethics & Privacy":
    page_ethics()


# ============================================================================
# FOOTER
# ============================================================================

st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray; font-size: 12px;'>
    <p>5G Crime Analytics Platform | Privacy-First | Ethical AI</p>
    <p>This is a demonstration system using synthetic data only.</p>
</div>
""", unsafe_allow_html=True)

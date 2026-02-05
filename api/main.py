"""
CHECKPOINT 5 (Part 1): FastAPI Backend for 5G Crime Analytics Platform.

Exposes REST endpoints for:
- Heatmap data (GeoJSON)
- Crime predictions
- Alert feed
- Zone risk scores
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
import json

from processing.ingest import DataIngestor
from processing.aggregation import DataAggregator
from models.hotspot_detection import HotspotDetector
from models.predictive_model import PredictiveModel
from alerts.geofencing import GeofenceManager
from utils.config import API_HOST, API_PORT


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class ZoneRiskResponse(BaseModel):
    zone_id: int
    risk_score: float
    risk_level: str
    center_lat: float
    center_lon: float


class AlertResponse(BaseModel):
    alert_id: str
    timestamp: str
    zone_id: int
    alert_type: str
    risk_score: float
    risk_level: str
    severity: str
    details: Dict


class PredictionRequest(BaseModel):
    zone_id: int


class PredictionResponse(BaseModel):
    zone_id: int
    crime_probability: float
    prediction_confidence: str


class HealthResponse(BaseModel):
    status: str
    message: str
    timestamp: str


# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

app = FastAPI(
    title="5G Crime Analytics API",
    description="Privacy-preserving crime analytics platform",
    version="1.0.0",
)

# Global state (loaded on startup)
ingestor = None
aggregator = None
hotspot_detector = None
predictive_model = None
geofence_manager = None
df_agg = None
zone_risks = None
geojson_heatmap = None


# ============================================================================
# STARTUP & SHUTDOWN
# ============================================================================

@app.on_event('startup')
async def startup_event():
    """Initialize all components on startup."""
    global ingestor, aggregator, hotspot_detector, predictive_model
    global geofence_manager, df_agg, zone_risks, geojson_heatmap
    
    print("🚀 Initializing 5G Crime Analytics API...")
    
    try:
        # Load and process data
        ingestor = DataIngestor()
        df = ingestor.load_from_csv()
        
        aggregator = DataAggregator()
        aggregator.ingest_raw_data(df)
        df_agg = aggregator.aggregate_spatial_temporal(df)
        aggregator.store_aggregated(df_agg)
        
        # Run hotspot detection
        df_crimes = df[df['crime_type'] != 'none'].copy()
        hotspot_detector = HotspotDetector()
        hotspot_detector.detect_hotspots_dbscan(df_crimes)
        zone_risks = hotspot_detector.compute_zone_risk_scores(df_agg, df_crimes)
        geojson_heatmap = hotspot_detector.generate_geojson_heatmap(zone_risks)
        
        # Load or train predictive model
        df_features = aggregator.extract_features_for_ml(df_agg)
        predictive_model = PredictiveModel()
        
        # Try to load existing model, otherwise train new one
        if not predictive_model.load_model():
            print("  Training new predictive model...")
            predictive_model.train(df_features)
            predictive_model.save_model()
        
        # Initialize geofence manager and create geofences for high-risk zones
        geofence_manager = GeofenceManager()
        for zone_id, risk_score in zone_risks.items():
            if risk_score > 60:
                geofence_manager.create_geofence(zone_id, risk_score)
        
        print("✅ API initialization complete!")
        
    except Exception as e:
        print(f"❌ Initialization error: {e}")
        raise


# ============================================================================
# HEALTH & STATUS ENDPOINTS
# ============================================================================

@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        message="5G Crime Analytics API is running",
        timestamp=datetime.now().isoformat(),
    )


@app.get("/status")
async def status():
    """Get system status and component info."""
    if ingestor is None:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    data_summary = ingestor.get_summary()
    
    return {
        'status': 'operational',
        'data': data_summary,
        'zones_analyzed': len(zone_risks) if zone_risks else 0,
        'high_risk_zones': sum(1 for z in (zone_risks or {}).values() if z > 60),
        'active_alerts': len(geofence_manager.get_active_alerts()) if geofence_manager else 0,
        'geofences_active': len(geofence_manager.geofences) if geofence_manager else 0,
        'timestamp': datetime.now().isoformat(),
    }


# ============================================================================
# HEATMAP & SPATIAL DATA ENDPOINTS
# ============================================================================

@app.get("/heatmap/geojson")
async def get_heatmap_geojson():
    """Get crime heatmap as GeoJSON FeatureCollection."""
    if geojson_heatmap is None:
        raise HTTPException(status_code=503, detail="Heatmap not available")
    
    return geojson_heatmap


@app.get("/zones/risk-scores")
async def get_all_zone_risks():
    """Get risk scores for all zones."""
    if zone_risks is None:
        raise HTTPException(status_code=503, detail="Zone risks not computed")
    
    zones = []
    for zone_id, risk_score in zone_risks.items():
        zone_info = hotspot_detector.get_zone_classification(zone_id)
        zones.append(ZoneRiskResponse(
            zone_id=zone_id,
            risk_score=risk_score,
            risk_level=zone_info['risk_level'],
            center_lat=zone_info['bounds']['center_lat'],
            center_lon=zone_info['bounds']['center_lon'],
        ))
    
    return zones


@app.get("/zones/{zone_id}/risk")
async def get_zone_risk(zone_id: int):
    """Get risk information for a specific zone."""
    if zone_risks is None or zone_id not in zone_risks:
        raise HTTPException(status_code=404, detail="Zone not found")
    
    zone_info = hotspot_detector.get_zone_classification(zone_id)
    
    return ZoneRiskResponse(
        zone_id=zone_id,
        risk_score=zone_risks[zone_id],
        risk_level=zone_info['risk_level'],
        center_lat=zone_info['bounds']['center_lat'],
        center_lon=zone_info['bounds']['center_lon'],
    )


@app.get("/zones/high-risk")
async def get_high_risk_zones(threshold: float = 66):
    """Get all zones above risk threshold."""
    if hotspot_detector is None:
        raise HTTPException(status_code=503, detail="Hotspot detection not available")
    
    high_risk = hotspot_detector.get_high_risk_zones(threshold=threshold)
    
    return {
        'threshold': threshold,
        'zones': high_risk,
        'count': len(high_risk),
    }


# ============================================================================
# PREDICTION ENDPOINTS
# ============================================================================

@app.post("/predict/crime-probability", response_model=PredictionResponse)
async def predict_crime_probability(request: PredictionRequest):
    """Predict crime probability for a zone in next time window."""
    if predictive_model is None:
        raise HTTPException(status_code=503, detail="Predictive model not available")
    
    zone_id = request.zone_id
    
    if zone_id < 0 or zone_id >= 100:  # Assuming 10x10 grid
        raise HTTPException(status_code=400, detail="Invalid zone_id")
    
    # Get latest zone features
    latest_features = aggregator.get_latest_zone_features(zone_id)
    
    if latest_features is None:
        raise HTTPException(status_code=404, detail="No data for zone")
    
    # Prepare features for model
    zone_features = {
        'historical_crime_count': latest_features.get('crime_count', 0),
        'crowd_density_change': 0.0,
        'crowd_density_variance': latest_features.get('crowd_density_variance', 0),
        'avg_crowd_density': latest_features.get('avg_crowd_density', 0),
        'max_movement_speed': latest_features.get('max_movement_speed', 0),
        'is_weekend': latest_features.get('is_weekend', 0),
        'has_event': 1 if latest_features.get('events_present', 0) > 0 else 0,
        'hour_morning': 1 if latest_features.get('hour_category') == 'morning' else 0,
        'hour_afternoon': 1 if latest_features.get('hour_category') == 'afternoon' else 0,
        'hour_evening': 1 if latest_features.get('hour_category') == 'evening' else 0,
        'hour_night': 1 if latest_features.get('hour_category') == 'night' else 0,
    }
    
    crime_prob = predictive_model.predict_for_zone(zone_features)
    
    # Confidence level
    if crime_prob > 0.7:
        confidence = 'high'
    elif crime_prob > 0.4:
        confidence = 'medium'
    else:
        confidence = 'low'
    
    return PredictionResponse(
        zone_id=zone_id,
        crime_probability=crime_prob,
        prediction_confidence=confidence,
    )


@app.get("/model/info")
async def get_model_info():
    """Get information about the predictive model."""
    if predictive_model is None:
        raise HTTPException(status_code=503, detail="Model not available")
    
    info = predictive_model.get_model_info()
    
    return {
        'model': info,
        'feature_importance': dict(predictive_model.get_feature_importance(top_n=10)),
    }


# ============================================================================
# ALERT ENDPOINTS
# ============================================================================

@app.get("/alerts/active", response_model=List[AlertResponse])
async def get_active_alerts():
    """Get all active alerts."""
    if geofence_manager is None:
        raise HTTPException(status_code=503, detail="Alert system not available")
    
    alerts = geofence_manager.get_active_alerts()
    
    return [AlertResponse(**alert) for alert in alerts]


@app.get("/alerts/summary")
async def get_alert_summary():
    """Get summary of alerts by severity and type."""
    if geofence_manager is None:
        raise HTTPException(status_code=503, detail="Alert system not available")
    
    summary = geofence_manager.get_alert_summary()
    
    return summary


@app.get("/alerts/zone/{zone_id}", response_model=List[AlertResponse])
async def get_zone_alerts(zone_id: int):
    """Get alerts for a specific zone."""
    if geofence_manager is None:
        raise HTTPException(status_code=503, detail="Alert system not available")
    
    alerts = geofence_manager.get_alerts_for_zone(zone_id)
    
    return [AlertResponse(**alert) for alert in alerts]


@app.get("/geofences")
async def get_geofences():
    """Get all active geofences."""
    if geofence_manager is None:
        raise HTTPException(status_code=503, detail="Geofence system not available")
    
    geofences = geofence_manager.get_geofence_polygons()
    
    return {'geofences': geofences, 'count': len(geofences)}


# ============================================================================
# HOTSPOTS ENDPOINT
# ============================================================================

@app.get("/hotspots/clusters")
async def get_hotspot_clusters():
    """Get detected hotspot clusters."""
    if hotspot_detector is None or hotspot_detector.hotspots is None:
        raise HTTPException(status_code=503, detail="Hotspot detection not available")
    
    return {
        'clusters': hotspot_detector.hotspots,
        'count': len(hotspot_detector.hotspots),
    }


# ============================================================================
# ROOT ENDPOINT
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with API documentation."""
    return {
        'name': '5G Crime Analytics Platform',
        'version': '1.0.0',
        'description': 'Privacy-preserving crime hotspot detection and predictive analytics',
        'endpoints': {
            'health': '/health',
            'status': '/status',
            'heatmap': '/heatmap/geojson',
            'zones': '/zones/risk-scores',
            'predictions': '/predict/crime-probability',
            'alerts': '/alerts/active',
            'documentation': '/docs',
        },
    }


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    import uvicorn
    
    print("🚀 Starting 5G Crime Analytics API...")
    print(f"📡 Listening on http://{API_HOST}:{API_PORT}")
    print(f"📚 Docs available at http://localhost:{API_PORT}/docs")
    
    uvicorn.run(app, host=API_HOST, port=API_PORT)

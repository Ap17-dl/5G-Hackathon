"""
CHECKPOINT 3: Hotspot Detection and Crime Mapping for 5G Crime Analytics.

Implements spatial clustering (DBSCAN, KDE) and generates GeoJSON heatmaps
with zone-wise risk scores and classifications.
"""

import numpy as np
import pandas as pd
import json
from datetime import datetime
from scipy.stats import gaussian_kde
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
import os

from utils.config import (
    HOTSPOT_EPS, HOTSPOT_MIN_SAMPLES, HOTSPOT_KDE_BANDWIDTH,
    RISK_SCORE_MAX, RISK_THRESHOLDS, DATA_DIR, RANDOM_SEED,
    CITY_GRID_SIZE, CITY_BOUNDS, HOTSPOT_INTENSITY_LOW,
    HOTSPOT_INTENSITY_MEDIUM, HOTSPOT_INTENSITY_HIGH
)
from utils.helpers import zone_id_to_lat_lon_bounds, classify_risk_level


class HotspotDetector:
    """
    Detects crime hotspots using spatial clustering and kernel density estimation.
    """
    
    def __init__(self, seed=RANDOM_SEED):
        """
        Initialize hotspot detector.
        
        Args:
            seed (int): Random seed for reproducibility
        """
        self.seed = seed
        np.random.seed(seed)
        self.hotspots = None
        self.zone_risks = {}
    
    def detect_hotspots_dbscan(self, df_crimes):
        """
        Detect hotspots using DBSCAN clustering on crime locations.
        
        Args:
            df_crimes (pd.DataFrame): DataFrame with latitude, longitude columns
        
        Returns:
            dict: Hotspot clusters with labels and points
        """
        if len(df_crimes) == 0:
            print("⚠️  No crime data for hotspot detection")
            return {'clusters': [], 'labels': []}
        
        # Extract coordinates
        coords = df_crimes[['latitude', 'longitude']].values
        
        # Standardize coordinates for DBSCAN
        scaler = StandardScaler()
        coords_scaled = scaler.fit_transform(coords)
        
        # Run DBSCAN
        dbscan = DBSCAN(eps=HOTSPOT_EPS, min_samples=HOTSPOT_MIN_SAMPLES)
        labels = dbscan.fit_predict(coords_scaled)
        
        # Extract clusters (label -1 is noise)
        clusters = []
        for cluster_id in set(labels):
            if cluster_id == -1:
                continue
            
            cluster_mask = labels == cluster_id
            cluster_points = df_crimes[cluster_mask]
            
            clusters.append({
                'id': int(cluster_id),
                'center_lat': cluster_points['latitude'].mean(),
                'center_lon': cluster_points['longitude'].mean(),
                'size': int(cluster_mask.sum()),
                'points': cluster_points[['latitude', 'longitude']].values.tolist(),
            })
        
        self.hotspots = clusters
        print(f"✓ Detected {len(clusters)} hotspot clusters using DBSCAN")
        
        return {'clusters': clusters, 'labels': labels}
    
    def estimate_kde(self, df):
        """
        Estimate probability density using Kernel Density Estimation (KDE).
        
        Args:
            df (pd.DataFrame): DataFrame with latitude, longitude columns
        
        Returns:
            callable: KDE probability density function
        """
        if len(df) < 2:
            return None
        
        coords = df[['latitude', 'longitude']].values.T
        
        kde = gaussian_kde(coords, bw_method=HOTSPOT_KDE_BANDWIDTH)
        
        return kde
    
    def compute_zone_risk_scores(self, df_agg, df_crimes):
        """
        Compute risk scores for each zone based on:
        - Crime density in zone
        - Crowd density in zone
        - Temporal patterns
        
        Args:
            df_agg (pd.DataFrame): Aggregated zone data
            df_crimes (pd.DataFrame): Crime incident data
        
        Returns:
            dict: Zone ID -> Risk Score (0-100)
        """
        zone_risks = {}
        
        for zone_id in range(CITY_GRID_SIZE ** 2):
            # Get records for this zone
            zone_agg = df_agg[df_agg['zone_id'] == zone_id]
            zone_crimes = df_crimes[df_crimes['zone_id'] == zone_id]
            
            if len(zone_agg) == 0:
                zone_risks[zone_id] = 0
                continue
            
            # Crime density component (0-100)
            crime_density = len(zone_crimes) / max(len(df_crimes), 1)
            crime_score = min(100, crime_density * 500)
            
            # Crowd density component (0-100)
            avg_crowd = zone_agg['avg_crowd_density'].mean()
            max_crowd = 1000  # Expected max
            crowd_score = (avg_crowd / max_crowd) * 100 if max_crowd > 0 else 0
            
            # Temporal component (higher at night)
            night_hours = zone_agg[zone_agg['hour_category'].isin(['evening', 'night'])]
            temporal_score = (len(night_hours) / max(len(zone_agg), 1)) * 50
            
            # Event impact
            event_score = 0
            if len(zone_agg[zone_agg['events_present'] > 0]) > 0:
                event_score = 20
            
            # Weighted combination
            risk_score = (
                crime_score * 0.5 +
                crowd_score * 0.3 +
                temporal_score * 0.1 +
                event_score * 0.1
            )
            
            zone_risks[zone_id] = min(RISK_SCORE_MAX, max(0, risk_score))
        
        self.zone_risks = zone_risks
        print(f"✓ Computed risk scores for {len(zone_risks)} zones")
        
        return zone_risks
    
    def generate_geojson_heatmap(self, zone_risks=None):
        """
        Generate GeoJSON heatmap from zone risk scores.
        
        Args:
            zone_risks (dict): Zone ID -> Risk Score mapping. If None, uses stored scores.
        
        Returns:
            dict: GeoJSON FeatureCollection
        """
        if zone_risks is None:
            zone_risks = self.zone_risks
        
        features = []
        
        for zone_id, risk_score in zone_risks.items():
            bounds = zone_id_to_lat_lon_bounds(zone_id)
            risk_level = classify_risk_level(risk_score)
            
            # Create rectangle GeoJSON feature
            coords = [
                [bounds['min_lon'], bounds['min_lat']],
                [bounds['max_lon'], bounds['min_lat']],
                [bounds['max_lon'], bounds['max_lat']],
                [bounds['min_lon'], bounds['max_lat']],
                [bounds['min_lon'], bounds['min_lat']],  # Close the polygon
            ]
            
            # Determine color based on risk level
            if risk_level == 'HIGH':
                color = '#d62728'  # Red
                intensity = HOTSPOT_INTENSITY_HIGH
            elif risk_level == 'MEDIUM':
                color = '#ff7f0e'  # Orange
                intensity = HOTSPOT_INTENSITY_MEDIUM
            else:
                color = '#2ca02c'  # Green
                intensity = HOTSPOT_INTENSITY_LOW
            
            feature = {
                'type': 'Feature',
                'properties': {
                    'zone_id': zone_id,
                    'risk_score': round(risk_score, 2),
                    'risk_level': risk_level,
                    'color': color,
                    'intensity': intensity,
                    'center_lat': bounds['center_lat'],
                    'center_lon': bounds['center_lon'],
                },
                'geometry': {
                    'type': 'Polygon',
                    'coordinates': [coords],
                },
            }
            
            features.append(feature)
        
        geojson = {
            'type': 'FeatureCollection',
            'features': features,
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'total_zones': len(features),
            },
        }
        
        print(f"✓ Generated GeoJSON heatmap with {len(features)} zones")
        
        return geojson
    
    def save_geojson(self, geojson, output_path=None):
        """
        Save GeoJSON to file.
        
        Args:
            geojson (dict): GeoJSON FeatureCollection
            output_path (str): Output file path. If None, uses default.
        """
        if output_path is None:
            output_path = os.path.join(DATA_DIR, 'hotspot_heatmap.geojson')
        
        os.makedirs(DATA_DIR, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(geojson, f, indent=2)
        
        print(f"✓ Saved GeoJSON to {output_path}")
    
    def get_zone_classification(self, zone_id):
        """
        Get risk classification for a specific zone.
        
        Args:
            zone_id (int): Zone identifier
        
        Returns:
            dict: Zone classification with risk info
        """
        risk_score = self.zone_risks.get(zone_id, 0)
        risk_level = classify_risk_level(risk_score)
        bounds = zone_id_to_lat_lon_bounds(zone_id)
        
        return {
            'zone_id': zone_id,
            'risk_score': round(risk_score, 2),
            'risk_level': risk_level,
            'bounds': bounds,
        }
    
    def get_high_risk_zones(self, threshold=66):
        """
        Get all zones above risk threshold.
        
        Args:
            threshold (float): Risk score threshold (0-100)
        
        Returns:
            list: List of high-risk zone IDs and their scores
        """
        high_risk = []
        
        for zone_id, risk_score in self.zone_risks.items():
            if risk_score >= threshold:
                bounds = zone_id_to_lat_lon_bounds(zone_id)
                high_risk.append({
                    'zone_id': zone_id,
                    'risk_score': round(risk_score, 2),
                    'center_lat': bounds['center_lat'],
                    'center_lon': bounds['center_lon'],
                })
        
        return sorted(high_risk, key=lambda x: x['risk_score'], reverse=True)


if __name__ == '__main__':
    # Demo: Run hotspot detection
    from processing.ingest import DataIngestor
    from processing.aggregation import DataAggregator
    
    # Load and process data
    ingestor = DataIngestor()
    df = ingestor.load_from_csv()
    
    # Separate crimes
    df_crimes = df[df['crime_type'] != 'none'].copy()
    
    aggregator = DataAggregator()
    df_agg = aggregator.aggregate_spatial_temporal(df)
    
    # Detect hotspots
    detector = HotspotDetector()
    detector.detect_hotspots_dbscan(df_crimes)
    detector.compute_zone_risk_scores(df_agg, df_crimes)
    
    # Generate and save heatmap
    geojson = detector.generate_geojson_heatmap()
    detector.save_geojson(geojson)
    
    # Print high-risk zones
    print("\n🔴 HIGH-RISK ZONES:")
    high_risk = detector.get_high_risk_zones(threshold=66)
    for zone in high_risk[:5]:
        print(f"  Zone {zone['zone_id']}: Risk Score {zone['risk_score']}")

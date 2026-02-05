"""
CHECKPOINT 4: Geo-fencing and Alert Generation for 5G Crime Analytics.

Defines virtual boundaries around high-risk zones and triggers alerts based on:
- Risk score threshold
- Crowd density anomalies
- Crime type patterns
"""

import pandas as pd
from datetime import datetime, timedelta
from uuid import uuid4

from utils.config import (
    ALERT_THRESHOLD, GEOFENCE_BUFFER_KM, RISK_SCORE_MAX,
    CROWD_DENSITY_ANOMALY_THRESHOLD,
)
from utils.helpers import (
    zone_id_to_lat_lon_bounds, haversine_distance, classify_risk_level
)


class GeofenceManager:
    """
    Manages virtual geofences around high-risk zones and generates alerts.
    """
    
    def __init__(self):
        """Initialize geofence manager."""
        self.geofences = {}  # zone_id -> geofence_polygon
        self.active_alerts = []
        self.alert_history = []
    
    def create_geofence(self, zone_id, risk_score, buffer_km=GEOFENCE_BUFFER_KM):
        """
        Create a geofence around a zone.
        
        Args:
            zone_id (int): Zone identifier
            risk_score (float): Risk score for the zone (0-100)
            buffer_km (float): Buffer radius in kilometers
        
        Returns:
            dict: Geofence definition
        """
        bounds = zone_id_to_lat_lon_bounds(zone_id)
        
        center_lat = bounds['center_lat']
        center_lon = bounds['center_lon']
        
        # Create circular geofence around zone center
        geofence = {
            'id': f'GEO_{zone_id}_{int(datetime.now().timestamp())}',
            'zone_id': zone_id,
            'center_lat': center_lat,
            'center_lon': center_lon,
            'radius_km': buffer_km,
            'risk_level': classify_risk_level(risk_score),
            'risk_score': risk_score,
            'created_at': datetime.now().isoformat(),
            'is_active': True,
        }
        
        self.geofences[zone_id] = geofence
        
        return geofence
    
    def check_geofence_entry(self, latitude, longitude, zone_id):
        """
        Check if a location is within a geofence.
        
        Args:
            latitude (float): Latitude
            longitude (float): Longitude
            zone_id (int): Zone ID to check
        
        Returns:
            bool: True if location is within geofence
        """
        if zone_id not in self.geofences:
            return False
        
        geofence = self.geofences[zone_id]
        
        distance = haversine_distance(
            latitude, longitude,
            geofence['center_lat'], geofence['center_lon']
        )
        
        return distance <= geofence['radius_km']
    
    def generate_alert(self, zone_id, alert_type, risk_score, details=None):
        """
        Generate an alert for a zone.
        
        Args:
            zone_id (int): Zone identifier
            alert_type (str): Type of alert (risk, density, crime_pattern, etc.)
            risk_score (float): Risk score (0-100)
            details (dict): Additional alert details
        
        Returns:
            dict: Alert object
        """
        alert = {
            'alert_id': str(uuid4()),
            'timestamp': datetime.now().isoformat(),
            'zone_id': zone_id,
            'alert_type': alert_type,
            'risk_score': round(risk_score, 2),
            'risk_level': classify_risk_level(risk_score),
            'severity': self._compute_severity(risk_score, alert_type),
            'details': details or {},
            'status': 'active',
        }
        
        self.active_alerts.append(alert)
        self.alert_history.append(alert)
        
        return alert
    
    def _compute_severity(self, risk_score, alert_type):
        """
        Compute alert severity level.
        
        Args:
            risk_score (float): Risk score (0-100)
            alert_type (str): Alert type
        
        Returns:
            str: Severity level (CRITICAL, HIGH, MEDIUM, LOW)
        """
        if risk_score >= 85 and alert_type == 'risk':
            return 'CRITICAL'
        elif risk_score >= 70:
            return 'HIGH'
        elif risk_score >= 50:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def evaluate_zone_for_alerts(self, zone_id, zone_agg_row, risk_score):
        """
        Evaluate a zone and trigger alerts if needed.
        
        Args:
            zone_id (int): Zone identifier
            zone_agg_row (pd.Series): Aggregated zone data
            risk_score (float): Current risk score
        
        Returns:
            list: List of triggered alerts
        """
        alerts_triggered = []
        
        # Alert 1: High risk threshold
        if risk_score > ALERT_THRESHOLD:
            alert = self.generate_alert(
                zone_id, 'risk', risk_score,
                details={'reason': f'Risk score {risk_score:.1f} exceeds threshold {ALERT_THRESHOLD}'}
            )
            alerts_triggered.append(alert)
        
        # Alert 2: Crowd density anomaly
        if hasattr(zone_agg_row, 'crowd_density_variance') and zone_agg_row['crowd_density_variance'] > 100:
            alert = self.generate_alert(
                zone_id, 'crowd_anomaly', risk_score * 0.8,
                details={
                    'reason': 'Unusual crowd density variance detected',
                    'variance': round(zone_agg_row['crowd_density_variance'], 2),
                }
            )
            alerts_triggered.append(alert)
        
        # Alert 3: Crime pattern detected
        if hasattr(zone_agg_row, 'crime_count') and zone_agg_row['crime_count'] > 2:
            alert = self.generate_alert(
                zone_id, 'crime_pattern', risk_score,
                details={
                    'reason': 'Multiple crimes detected in zone',
                    'crime_count': int(zone_agg_row['crime_count']),
                    'crime_types': zone_agg_row.get('crime_types', ''),
                }
            )
            alerts_triggered.append(alert)
        
        # Alert 4: Event + High Risk combo
        if hasattr(zone_agg_row, 'events_present') and zone_agg_row['events_present'] > 0 and risk_score > 50:
            alert = self.generate_alert(
                zone_id, 'event_risk_combo', risk_score * 0.9,
                details={
                    'reason': 'Event detected in moderate-risk zone',
                    'event': zone_agg_row.get('has_event', ''),
                }
            )
            alerts_triggered.append(alert)
        
        return alerts_triggered
    
    def get_active_alerts(self):
        """
        Get all active alerts.
        
        Returns:
            list: List of active alerts sorted by severity
        """
        severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
        
        sorted_alerts = sorted(
            self.active_alerts,
            key=lambda x: (severity_order.get(x['severity'], 4), x['timestamp']),
        )
        
        return sorted_alerts
    
    def get_alerts_for_zone(self, zone_id):
        """
        Get all alerts for a specific zone.
        
        Args:
            zone_id (int): Zone identifier
        
        Returns:
            list: List of alerts for the zone
        """
        return [a for a in self.active_alerts if a['zone_id'] == zone_id]
    
    def clear_expired_alerts(self, expiry_minutes=120):
        """
        Clear alerts older than expiry time.
        
        Args:
            expiry_minutes (int): Alert expiry time in minutes
        """
        cutoff_time = datetime.now() - timedelta(minutes=expiry_minutes)
        
        initial_count = len(self.active_alerts)
        
        self.active_alerts = [
            a for a in self.active_alerts
            if datetime.fromisoformat(a['timestamp']) > cutoff_time
        ]
        
        cleared = initial_count - len(self.active_alerts)
        if cleared > 0:
            print(f"✓ Cleared {cleared} expired alerts")
    
    def get_alert_summary(self):
        """
        Get summary of current alerts.
        
        Returns:
            dict: Alert summary statistics
        """
        severity_counts = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
        alert_type_counts = {}
        
        for alert in self.active_alerts:
            severity = alert.get('severity', 'LOW')
            severity_counts[severity] += 1
            
            alert_type = alert.get('alert_type', 'unknown')
            alert_type_counts[alert_type] = alert_type_counts.get(alert_type, 0) + 1
        
        return {
            'total_active': len(self.active_alerts),
            'severity_breakdown': severity_counts,
            'alert_types': alert_type_counts,
            'total_history': len(self.alert_history),
        }
    
    def get_geofence_polygons(self):
        """
        Get all geofence definitions for mapping.
        
        Returns:
            list: List of geofence definitions
        """
        return list(self.geofences.values())


if __name__ == '__main__':
    # Demo: Create geofences and generate alerts
    gm = GeofenceManager()
    
    # Create some geofences
    gm.create_geofence(5, 85.5)
    gm.create_geofence(12, 72.3)
    gm.create_geofence(18, 55.0)
    
    print("✓ Created 3 geofences")
    
    # Generate some alerts
    alert1 = gm.generate_alert(5, 'risk', 85.5, {'reason': 'High risk in zone 5'})
    alert2 = gm.generate_alert(12, 'crowd_anomaly', 72.3, {'reason': 'Crowd anomaly detected'})
    
    print("\n📢 ACTIVE ALERTS:")
    for alert in gm.get_active_alerts():
        print(f"  [{alert['severity']}] Zone {alert['zone_id']}: {alert['alert_type']}")
    
    print("\n📊 ALERT SUMMARY:")
    print(gm.get_alert_summary())

"""
Helper functions for 5G Crime Analytics Platform.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from utils.config import (
    CITY_BOUNDS, CITY_GRID_SIZE, RISK_SCORE_MAX, RISK_THRESHOLDS
)


def lat_lon_to_zone_id(lat, lon):
    """
    Convert latitude/longitude to zone_id based on grid.
    
    Args:
        lat (float): Latitude
        lon (float): Longitude
    
    Returns:
        int: Zone ID (0 to CITY_GRID_SIZE^2 - 1)
    """
    min_lat = CITY_BOUNDS['min_lat']
    max_lat = CITY_BOUNDS['max_lat']
    min_lon = CITY_BOUNDS['min_lon']
    max_lon = CITY_BOUNDS['max_lon']
    
    # Clamp values to bounds
    lat = np.clip(lat, min_lat, max_lat)
    lon = np.clip(lon, min_lon, max_lon)
    
    # Calculate grid indices
    lat_idx = int(((lat - min_lat) / (max_lat - min_lat)) * CITY_GRID_SIZE)
    lon_idx = int(((lon - min_lon) / (max_lon - min_lon)) * CITY_GRID_SIZE)
    
    # Clamp indices
    lat_idx = np.clip(lat_idx, 0, CITY_GRID_SIZE - 1)
    lon_idx = np.clip(lon_idx, 0, CITY_GRID_SIZE - 1)
    
    zone_id = lat_idx * CITY_GRID_SIZE + lon_idx
    return zone_id


def zone_id_to_lat_lon_bounds(zone_id):
    """
    Convert zone_id back to latitude/longitude bounds.
    
    Args:
        zone_id (int): Zone ID
    
    Returns:
        dict: {'min_lat', 'max_lat', 'min_lon', 'max_lon', 'center_lat', 'center_lon'}
    """
    min_lat = CITY_BOUNDS['min_lat']
    max_lat = CITY_BOUNDS['max_lat']
    min_lon = CITY_BOUNDS['min_lon']
    max_lon = CITY_BOUNDS['max_lon']
    
    lat_step = (max_lat - min_lat) / CITY_GRID_SIZE
    lon_step = (max_lon - min_lon) / CITY_GRID_SIZE
    
    lat_idx = zone_id // CITY_GRID_SIZE
    lon_idx = zone_id % CITY_GRID_SIZE
    
    z_min_lat = min_lat + lat_idx * lat_step
    z_max_lat = min_lat + (lat_idx + 1) * lat_step
    z_min_lon = min_lon + lon_idx * lon_step
    z_max_lon = min_lon + (lon_idx + 1) * lon_step
    
    return {
        'min_lat': z_min_lat,
        'max_lat': z_max_lat,
        'min_lon': z_min_lon,
        'max_lon': z_max_lon,
        'center_lat': (z_min_lat + z_max_lat) / 2,
        'center_lon': (z_min_lon + z_max_lon) / 2,
    }


def classify_risk_level(risk_score):
    """
    Classify risk score into LOW, MEDIUM, or HIGH.
    
    Args:
        risk_score (float): Risk score (0-100)
    
    Returns:
        str: Risk level classification
    """
    if risk_score < RISK_THRESHOLDS['MEDIUM'][0]:
        return 'LOW'
    elif risk_score < RISK_THRESHOLDS['HIGH'][0]:
        return 'MEDIUM'
    else:
        return 'HIGH'


def get_hour_of_day_category(timestamp):
    """
    Categorize hour into: morning, afternoon, evening, night.
    
    Args:
        timestamp (pd.Timestamp or datetime): Timestamp
    
    Returns:
        str: Hour category
    """
    if isinstance(timestamp, str):
        timestamp = pd.to_datetime(timestamp)
    
    hour = timestamp.hour
    
    if 6 <= hour < 12:
        return 'morning'
    elif 12 <= hour < 18:
        return 'afternoon'
    elif 18 <= hour < 24:
        return 'evening'
    else:
        return 'night'


def is_weekend(timestamp):
    """
    Check if timestamp is weekend.
    
    Args:
        timestamp (pd.Timestamp or datetime): Timestamp
    
    Returns:
        bool: True if weekend, False otherwise
    """
    if isinstance(timestamp, str):
        timestamp = pd.to_datetime(timestamp)
    
    return timestamp.dayofweek >= 5


def normalize_to_0_1(value, min_val, max_val):
    """
    Normalize value to [0, 1] range.
    
    Args:
        value (float): Value to normalize
        min_val (float): Minimum value in range
        max_val (float): Maximum value in range
    
    Returns:
        float: Normalized value [0, 1]
    """
    if max_val == min_val:
        return 0.5
    return (value - min_val) / (max_val - min_val)


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate haversine distance between two points in km.
    
    Args:
        lat1, lon1: First point coordinates
        lat2, lon2: Second point coordinates
    
    Returns:
        float: Distance in kilometers
    """
    R = 6371  # Earth radius in km
    
    lat1_rad = np.radians(lat1)
    lat2_rad = np.radians(lat2)
    delta_lat = np.radians(lat2 - lat1)
    delta_lon = np.radians(lon2 - lon1)
    
    a = np.sin(delta_lat / 2) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(delta_lon / 2) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    
    return R * c


def generate_timestamp_range(start_time, num_records, freq_minutes=1):
    """
    Generate timestamp range for synthetic data.
    
    Args:
        start_time (datetime): Start timestamp
        num_records (int): Number of records
        freq_minutes (int): Frequency in minutes between records
    
    Returns:
        list: List of datetime objects
    """
    timestamps = []
    current_time = start_time
    for _ in range(num_records):
        timestamps.append(current_time)
        current_time += timedelta(minutes=freq_minutes)
    return timestamps

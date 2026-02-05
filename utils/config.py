"""
Configuration and constants for 5G Crime Analytics Platform.
"""

import os

# ============================================================================
# CITY GRID CONFIGURATION
# ============================================================================
CITY_GRID_SIZE = 10  # 10x10 grid of zones (configurable)
CELL_TOWER_DENSITY = 2  # Cell towers per zone
CITY_BOUNDS = {
    'min_lat': 40.7128,
    'max_lat': 40.8128,
    'min_lon': -74.0060,
    'max_lon': -73.9060,
}

# ============================================================================
# TIME & SLIDING WINDOW CONFIGURATION
# ============================================================================
WINDOW_SIZE_MINUTES = 60  # Aggregate data in 60-minute windows
STEP_SIZE_MINUTES = 15   # Slide window every 15 minutes
SIMULATION_HOURS = 24    # Simulate 24 hours of data

# ============================================================================
# CRIME TYPES & EVENT TYPES
# ============================================================================
CRIME_TYPES = [
    'theft',
    'assault',
    'burglary',
    'robbery',
    'vandalism',
]

EVENT_TYPES = [
    'concert',
    'protest',
    'festival',
    'none',
]

WEATHER_CONDITIONS = [
    'clear',
    'rainy',
    'foggy',
    'cloudy',
]

# ============================================================================
# RISK SCORING CONFIGURATION
# ============================================================================
RISK_SCORE_MIN = 0
RISK_SCORE_MAX = 100

RISK_THRESHOLDS = {
    'LOW': (0, 33),
    'MEDIUM': (33, 66),
    'HIGH': (66, 100),
}

# Alert threshold (triggers alert when risk > this value)
ALERT_THRESHOLD = 60

# ============================================================================
# CROWD DENSITY CONFIGURATION
# ============================================================================
CROWD_DENSITY_MIN = 10
CROWD_DENSITY_MAX = 1000  # people per zone

CROWD_DENSITY_ANOMALY_THRESHOLD = 2.0  # 2x baseline = anomaly

# ============================================================================
# MOVEMENT SPEED CONFIGURATION
# ============================================================================
MOVEMENT_SPEED_MIN = 0.5   # km/h
MOVEMENT_SPEED_MAX = 15.0  # km/h

# ============================================================================
# ML MODEL CONFIGURATION
# ============================================================================
RANDOM_SEED = 42  # For reproducible demo
TRAIN_TEST_SPLIT = 0.8

# Hotspot detection parameters
HOTSPOT_EPS = 0.002  # DBSCAN epsilon (degrees)
HOTSPOT_MIN_SAMPLES = 5
HOTSPOT_KDE_BANDWIDTH = 0.003

# Predictive model parameters
PREDICTIVE_MODEL_N_ESTIMATORS = 100
PREDICTIVE_MODEL_MAX_DEPTH = 10

# ============================================================================
# DATA STORAGE
# ============================================================================
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
DATABASE_PATH = os.path.join(DATA_DIR, 'crime_analytics.db')
SYNTHETIC_CSV_PATH = os.path.join(DATA_DIR, 'synthetic_crime.csv')
SYNTHETIC_JSON_PATH = os.path.join(DATA_DIR, 'synthetic_events.jsonl')

# ============================================================================
# API & DASHBOARD CONFIGURATION
# ============================================================================
API_HOST = '0.0.0.0'
API_PORT = 8000
DASHBOARD_PORT = 8501

# Auto-refresh interval for dashboard (seconds)
DASHBOARD_REFRESH_INTERVAL = 30

# ============================================================================
# GEOFENCING CONFIGURATION
# ============================================================================
GEOFENCE_BUFFER_KM = 0.5  # Buffer around high-risk zones (km)

# ============================================================================
# FEATURE ENGINEERING CONFIGURATION
# ============================================================================
FEATURE_NORMALIZATION_SCALE = 100  # Scale features to [0, scale]

# Historical context window for features
HISTORICAL_WINDOW_HOURS = 6

# ============================================================================
# HOTSPOT CLASSIFICATION
# ============================================================================
HOTSPOT_INTENSITY_LOW = 0.33
HOTSPOT_INTENSITY_MEDIUM = 0.66
HOTSPOT_INTENSITY_HIGH = 1.0

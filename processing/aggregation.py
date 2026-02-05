"""
CHECKPOINT 2: Data Aggregation and Feature Engineering for 5G Crime Analytics.

Aggregates raw events into spatial grids, applies sliding time windows,
and calculates anomaly indicators.
"""

import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime, timedelta
import os

from utils.config import (
    DATABASE_PATH, DATA_DIR, WINDOW_SIZE_MINUTES, STEP_SIZE_MINUTES,
    CITY_GRID_SIZE, CROWD_DENSITY_ANOMALY_THRESHOLD,
    FEATURE_NORMALIZATION_SCALE, RISK_SCORE_MAX,
    HISTORICAL_WINDOW_HOURS,
)
from utils.helpers import (
    zone_id_to_lat_lon_bounds, normalize_to_0_1,
    is_weekend, get_hour_of_day_category
)


class DataAggregator:
    """
    Aggregates raw 5G and crime data into spatial grids with time windows.
    Performs feature engineering and stores results in SQLite.
    """
    
    def __init__(self, db_path=None):
        """
        Initialize aggregator and create database schema.
        
        Args:
            db_path (str): Path to SQLite database
        """
        if db_path is None:
            db_path = DATABASE_PATH
        
        self.db_path = db_path
        os.makedirs(DATA_DIR, exist_ok=True)
        
        self._create_schema()
    
    def _create_schema(self):
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Raw events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS raw_events (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                zone_id INTEGER,
                cell_tower_id TEXT,
                crowd_density INTEGER,
                movement_speed REAL,
                crime_type TEXT,
                weather TEXT,
                event_flag TEXT
            )
        """)
        
        # Aggregated zones table (time-windowed, zone-level features)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS aggregated_zones (
                id INTEGER PRIMARY KEY,
                window_start TEXT NOT NULL,
                window_end TEXT NOT NULL,
                zone_id INTEGER NOT NULL,
                crime_count INTEGER DEFAULT 0,
                avg_crowd_density REAL,
                crowd_density_variance REAL,
                max_movement_speed REAL,
                events_present INTEGER DEFAULT 0,
                has_event TEXT,
                weather_mode TEXT,
                is_weekend INTEGER,
                hour_category TEXT,
                crime_types TEXT,
                UNIQUE(window_start, zone_id)
            )
        """)
        
        # Crime history table (for historical features)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crime_history (
                id INTEGER PRIMARY KEY,
                zone_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                crime_type TEXT,
                UNIQUE(zone_id, timestamp)
            )
        """)
        
        # Feature cache table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feature_cache (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                zone_id INTEGER NOT NULL,
                historical_crime_count INTEGER,
                crowd_density_change REAL,
                crowd_density_variance REAL,
                is_weekend INTEGER,
                hour_category TEXT,
                UNIQUE(timestamp, zone_id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def ingest_raw_data(self, df):
        """
        Ingest raw data into database.
        
        Args:
            df (pd.DataFrame): Raw data from generator
        """
        conn = sqlite3.connect(self.db_path)
        
        # Insert into raw_events table
        df_insert = df.copy()
        df_insert['timestamp'] = df_insert['timestamp'].astype(str)
        
        df_insert.to_sql('raw_events', conn, if_exists='append', index=False)
        
        conn.commit()
        conn.close()
        
        print(f"✓ Ingested {len(df)} raw events into database")
    
    def aggregate_spatial_temporal(self, df):
        """
        Aggregate raw data into spatial grids with time windows.
        
        Args:
            df (pd.DataFrame): Raw data
        
        Returns:
            pd.DataFrame: Aggregated features per zone per time window
        """
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Create time windows
        min_time = df['timestamp'].min()
        max_time = df['timestamp'].max()
        
        windows = []
        current = min_time
        
        while current < max_time:
            window_end = current + timedelta(minutes=WINDOW_SIZE_MINUTES)
            windows.append((current, window_end))
            current += timedelta(minutes=STEP_SIZE_MINUTES)
        
        aggregated_records = []
        
        for window_start, window_end in windows:
            window_data = df[
                (df['timestamp'] >= window_start) & 
                (df['timestamp'] < window_end)
            ]
            
            if len(window_data) == 0:
                continue
            
            for zone_id in range(CITY_GRID_SIZE ** 2):
                zone_data = window_data[window_data['zone_id'] == zone_id]
                
                if len(zone_data) == 0:
                    continue
                
                # Calculate aggregations
                crime_count = int((zone_data['crime_type'] != 'none').sum())
                avg_crowd = zone_data['crowd_density'].mean()
                crowd_var = zone_data['crowd_density'].var()
                max_speed = zone_data['movement_speed'].max()
                
                events_present = int((zone_data['event_flag'] != 'none').sum())
                event_types = zone_data[zone_data['event_flag'] != 'none']['event_flag'].unique()
                has_event = list(event_types) if len(event_types) > 0 else []
                
                weather_mode = zone_data['weather'].mode()
                weather_mode = weather_mode[0] if len(weather_mode) > 0 else 'unknown'
                
                crime_types = zone_data[zone_data['crime_type'] != 'none']['crime_type'].unique()
                crime_types_str = ','.join(list(crime_types)) if len(crime_types) > 0 else ''
                
                # Sample a record to get time features
                sample = zone_data.iloc[0]
                is_wknd = 1 if is_weekend(sample['timestamp']) else 0
                hour_cat = get_hour_of_day_category(sample['timestamp'])
                
                aggregated_records.append({
                    'window_start': window_start,
                    'window_end': window_end,
                    'zone_id': zone_id,
                    'crime_count': crime_count,
                    'avg_crowd_density': round(avg_crowd, 2) if not pd.isna(avg_crowd) else 0,
                    'crowd_density_variance': round(crowd_var, 2) if not pd.isna(crowd_var) else 0,
                    'max_movement_speed': round(max_speed, 2),
                    'events_present': events_present,
                    'has_event': str(has_event),
                    'weather_mode': weather_mode,
                    'is_weekend': is_wknd,
                    'hour_category': hour_cat,
                    'crime_types': crime_types_str,
                })
        
        df_agg = pd.DataFrame(aggregated_records)
        print(f"✓ Generated {len(df_agg)} aggregated zone-window records")
        
        return df_agg
    
    def store_aggregated(self, df_agg):
        """
        Store aggregated data in database.
        
        Args:
            df_agg (pd.DataFrame): Aggregated data
        """
        conn = sqlite3.connect(self.db_path)
        
        df_insert = df_agg.copy()
        df_insert['window_start'] = df_insert['window_start'].astype(str)
        df_insert['window_end'] = df_insert['window_end'].astype(str)
        
        # Use 'replace' mode to handle duplicate key conflicts on re-initialization
        df_insert.to_sql('aggregated_zones', conn, if_exists='replace', index=False)
        
        conn.commit()
        conn.close()
        
        print(f"✓ Stored aggregated data in database")
    
    def extract_features_for_ml(self, df_agg):
        """
        Extract ML features from aggregated data.
        
        Features include:
        - Historical crime count (past N hours)
        - Crowd density change (vs baseline)
        - Crowd density variance
        - Time features (hour, day of week)
        - Weather
        - Event presence
        
        Args:
            df_agg (pd.DataFrame): Aggregated zone data
        
        Returns:
            pd.DataFrame: Features ready for ML with columns:
                - timestamp
                - zone_id
                - historical_crime_count
                - crowd_density_change
                - crowd_density_variance
                - max_movement_speed
                - is_weekend
                - hour_category
                - has_event
        """
        features = []
        
        for idx, row in df_agg.iterrows():
            window_start = pd.to_datetime(row['window_start'])
            zone_id = row['zone_id']
            
            # Historical crime count: sum crimes in past N hours
            historical_window_start = window_start - timedelta(hours=HISTORICAL_WINDOW_HOURS)
            
            historical_records = df_agg[
                (df_agg['zone_id'] == zone_id) &
                (pd.to_datetime(df_agg['window_start']) >= historical_window_start) &
                (pd.to_datetime(df_agg['window_start']) < window_start)
            ]
            
            historical_crime_count = historical_records['crime_count'].sum()
            
            # Crowd density change: current vs historical average
            if len(historical_records) > 0:
                historical_avg_crowd = historical_records['avg_crowd_density'].mean()
                crowd_density_change = row['avg_crowd_density'] - historical_avg_crowd
            else:
                historical_avg_crowd = row['avg_crowd_density']
                crowd_density_change = 0
            
            # Normalize crowd density change
            if historical_avg_crowd > 0:
                crowd_density_change_norm = crowd_density_change / historical_avg_crowd
            else:
                crowd_density_change_norm = 0
            
            # Event presence
            has_event_flag = 1 if row['events_present'] > 0 else 0
            
            features.append({
                'timestamp': window_start,
                'zone_id': zone_id,
                'historical_crime_count': int(historical_crime_count),
                'crowd_density_change': round(crowd_density_change_norm, 3),
                'crowd_density_variance': row['crowd_density_variance'],
                'avg_crowd_density': row['avg_crowd_density'],
                'max_movement_speed': row['max_movement_speed'],
                'is_weekend': row['is_weekend'],
                'hour_category': row['hour_category'],
                'has_event': has_event_flag,
                'crime_count': row['crime_count'],  # Target variable
            })
        
        df_features = pd.DataFrame(features)
        print(f"✓ Extracted features for {len(df_features)} records")
        
        return df_features
    
    def get_aggregated_data(self, limit=1000):
        """
        Retrieve aggregated data from database.
        
        Args:
            limit (int): Maximum number of records to retrieve
        
        Returns:
            pd.DataFrame: Aggregated data
        """
        conn = sqlite3.connect(self.db_path)
        
        query = f"SELECT * FROM aggregated_zones ORDER BY window_start DESC LIMIT {limit}"
        df = pd.read_sql_query(query, conn)
        df['window_start'] = pd.to_datetime(df['window_start'])
        df['window_end'] = pd.to_datetime(df['window_end'])
        
        conn.close()
        
        return df
    
    def get_latest_zone_features(self, zone_id):
        """
        Get latest features for a specific zone.
        
        Args:
            zone_id (int): Zone identifier
        
        Returns:
            dict: Latest features for zone
        """
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT * FROM aggregated_zones 
            WHERE zone_id = ? 
            ORDER BY window_start DESC 
            LIMIT 1
        """
        
        df = pd.read_sql_query(query, conn, params=(zone_id,))
        conn.close()
        
        if len(df) == 0:
            return None
        
        return df.iloc[0].to_dict()


if __name__ == '__main__':
    # Demo: Process sample data
    from processing.ingest import DataIngestor
    
    ingestor = DataIngestor()
    df = ingestor.load_from_csv()
    
    aggregator = DataAggregator()
    aggregator.ingest_raw_data(df)
    
    df_agg = aggregator.aggregate_spatial_temporal(df)
    aggregator.store_aggregated(df_agg)
    
    df_features = aggregator.extract_features_for_ml(df_agg)
    print("\n✅ Features extracted and ready for ML")
    print(df_features.head())

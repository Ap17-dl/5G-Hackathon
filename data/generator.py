"""
CHECKPOINT 1: Synthetic Data Generator for 5G Crime Analytics Platform.

Generates synthetic 5G metadata and crime incident data.
Outputs: CSV (batch) and JSON (streaming-like) formats.
"""

import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
import os

from utils.config import (
    CITY_GRID_SIZE, CITY_BOUNDS, CELL_TOWER_DENSITY,
    CRIME_TYPES, EVENT_TYPES, WEATHER_CONDITIONS,
    CROWD_DENSITY_MIN, CROWD_DENSITY_MAX,
    MOVEMENT_SPEED_MIN, MOVEMENT_SPEED_MAX,
    SIMULATION_HOURS, RANDOM_SEED, 
    DATA_DIR, SYNTHETIC_CSV_PATH, SYNTHETIC_JSON_PATH
)
from utils.helpers import lat_lon_to_zone_id, generate_timestamp_range


class SyntheticDataGenerator:
    """
    Generates synthetic 5G metadata and crime incident data.
    """
    
    def __init__(self, seed=RANDOM_SEED, city_grid_size=CITY_GRID_SIZE):
        """
        Initialize data generator.
        
        Args:
            seed (int): Random seed for reproducibility
            city_grid_size (int): Size of city grid (grid_size x grid_size)
        """
        self.seed = seed
        self.city_grid_size = city_grid_size
        self.rng = np.random.RandomState(seed)
        
        # Initialize synthetic crime hotspots (zones with higher crime probability)
        self.hotspot_zones = self._generate_hotspots()
        
    def _generate_hotspots(self, num_hotspots=3):
        """
        Define synthetic crime hotspots (high-crime zones).
        
        Args:
            num_hotspots (int): Number of hotspot zones
        
        Returns:
            list: Zone IDs with elevated crime
        """
        total_zones = self.city_grid_size ** 2
        hotspots = self.rng.choice(total_zones, num_hotspots, replace=False)
        return list(hotspots)
    
    def _get_crime_probability(self, zone_id, hour):
        """
        Get crime probability for a zone based on hotspot status and time.
        
        Args:
            zone_id (int): Zone identifier
            hour (int): Hour of day (0-23)
        
        Returns:
            float: Crime probability [0, 1]
        """
        # Base probability higher in hotspot zones
        base_prob = 0.15 if zone_id in self.hotspot_zones else 0.05
        
        # Increase crime probability at night (20:00-04:00)
        if hour >= 20 or hour < 4:
            base_prob *= 1.8
        # Decrease during day (09:00-17:00)
        elif 9 <= hour < 17:
            base_prob *= 0.5
        
        return min(base_prob, 1.0)
    
    def _get_crowd_density_baseline(self, zone_id, hour):
        """
        Get baseline crowd density for a zone and hour.
        
        Args:
            zone_id (int): Zone identifier
            hour (int): Hour of day (0-23)
        
        Returns:
            float: Baseline crowd density
        """
        # Hotspot zones have higher baseline density
        base_density = 400 if zone_id in self.hotspot_zones else 200
        
        # Peak hours (12:00-22:00)
        if 12 <= hour <= 22:
            base_density *= 1.5
        # Off-peak (00:00-06:00)
        elif hour < 6:
            base_density *= 0.4
        
        return base_density
    
    def generate_5g_metadata(self, num_records):
        """
        Generate synthetic 5G cell tower metadata and crowd observations.
        
        Args:
            num_records (int): Number of records to generate
        
        Returns:
            pd.DataFrame: 5G metadata with columns:
                - timestamp
                - latitude
                - longitude
                - zone_id
                - cell_tower_id
                - crowd_density
                - movement_speed
                - weather
        """
        records = []
        start_time = datetime.now() - timedelta(hours=SIMULATION_HOURS)
        
        for i in range(num_records):
            timestamp = start_time + timedelta(minutes=i)
            hour = timestamp.hour
            
            # Randomly select a zone and position within it
            zone_id = self.rng.randint(0, self.city_grid_size ** 2)
            
            # Generate lat/lon within zone
            min_lat = CITY_BOUNDS['min_lat']
            max_lat = CITY_BOUNDS['max_lat']
            min_lon = CITY_BOUNDS['min_lon']
            max_lon = CITY_BOUNDS['max_lon']
            
            lat_range = (max_lat - min_lat) / self.city_grid_size
            lon_range = (max_lon - min_lon) / self.city_grid_size
            
            lat_idx = zone_id // self.city_grid_size
            lon_idx = zone_id % self.city_grid_size
            
            lat = min_lat + (lat_idx + self.rng.random()) * lat_range
            lon = min_lon + (lon_idx + self.rng.random()) * lon_range
            
            # Generate 5G metadata
            cell_tower_id = f"TOWER_{zone_id}_{self.rng.randint(0, CELL_TOWER_DENSITY)}"
            
            baseline_density = self._get_crowd_density_baseline(zone_id, hour)
            crowd_density = int(baseline_density + self.rng.normal(0, baseline_density * 0.2))
            crowd_density = np.clip(crowd_density, CROWD_DENSITY_MIN, CROWD_DENSITY_MAX)
            
            movement_speed = self.rng.uniform(MOVEMENT_SPEED_MIN, MOVEMENT_SPEED_MAX)
            
            weather = self.rng.choice(WEATHER_CONDITIONS)
            
            records.append({
                'timestamp': timestamp,
                'latitude': round(lat, 6),
                'longitude': round(lon, 6),
                'zone_id': zone_id,
                'cell_tower_id': cell_tower_id,
                'crowd_density': crowd_density,
                'movement_speed': round(movement_speed, 2),
                'weather': weather,
            })
        
        df = pd.DataFrame(records)
        return df
    
    def generate_crime_incidents(self, num_records_5g):
        """
        Generate synthetic crime incident data (sparse, aggregated).
        
        Crime incidents are generated based on zone hotspots and time patterns,
        with probability of a crime event for each zone-hour combination.
        
        Args:
            num_records_5g (int): Total number of 5G records (used to scale crimes)
        
        Returns:
            pd.DataFrame: Crime data with columns:
                - timestamp
                - latitude
                - longitude
                - zone_id
                - crime_type
        """
        records = []
        start_time = datetime.now() - timedelta(hours=SIMULATION_HOURS)
        
        # Generate approximately 1 crime per 20 5G records (sparse)
        num_crimes = max(1, num_records_5g // 20)
        
        for _ in range(num_crimes):
            # Random time within simulation window
            time_offset = self.rng.randint(0, SIMULATION_HOURS * 60)
            timestamp = start_time + timedelta(minutes=time_offset)
            hour = timestamp.hour
            
            # Select zone based on crime probability
            probabilities = np.array([
                self._get_crime_probability(z, hour)
                for z in range(self.city_grid_size ** 2)
            ])
            probabilities /= probabilities.sum()
            
            zone_id = self.rng.choice(self.city_grid_size ** 2, p=probabilities)
            
            # Generate position within zone
            min_lat = CITY_BOUNDS['min_lat']
            max_lat = CITY_BOUNDS['max_lat']
            min_lon = CITY_BOUNDS['min_lon']
            max_lon = CITY_BOUNDS['max_lon']
            
            lat_range = (max_lat - min_lat) / self.city_grid_size
            lon_range = (max_lon - min_lon) / self.city_grid_size
            
            lat_idx = zone_id // self.city_grid_size
            lon_idx = zone_id % self.city_grid_size
            
            lat = min_lat + (lat_idx + self.rng.random()) * lat_range
            lon = min_lon + (lon_idx + self.rng.random()) * lon_range
            
            crime_type = self.rng.choice(CRIME_TYPES)
            
            records.append({
                'timestamp': timestamp,
                'latitude': round(lat, 6),
                'longitude': round(lon, 6),
                'zone_id': zone_id,
                'crime_type': crime_type,
            })
        
        df = pd.DataFrame(records).sort_values('timestamp').reset_index(drop=True)
        return df
    
    def generate_events_data(self, num_records_5g):
        """
        Generate synthetic event data (festivals, protests, concerts, etc.).
        
        Args:
            num_records_5g (int): Total number of 5G records (used to scale events)
        
        Returns:
            pd.DataFrame: Event data with columns:
                - timestamp
                - zone_id
                - event_type
        """
        records = []
        start_time = datetime.now() - timedelta(hours=SIMULATION_HOURS)
        
        # Approximately 1 event per 40 5G records
        num_events = max(1, num_records_5g // 40)
        
        for _ in range(num_events):
            time_offset = self.rng.randint(0, SIMULATION_HOURS * 60)
            timestamp = start_time + timedelta(minutes=time_offset)
            
            zone_id = self.rng.randint(0, self.city_grid_size ** 2)
            event_type = self.rng.choice(EVENT_TYPES)
            
            if event_type != 'none':  # Only include non-trivial events
                records.append({
                    'timestamp': timestamp,
                    'zone_id': zone_id,
                    'event_type': event_type,
                })
        
        df = pd.DataFrame(records).sort_values('timestamp').reset_index(drop=True)
        return df
    
    def merge_and_export(self, num_5g_records=1440, output_csv=True, output_json=True):
        """
        Generate complete dataset and export to CSV and JSON.
        
        Args:
            num_5g_records (int): Number of 5G metadata records to generate
            output_csv (bool): Export to CSV
            output_json (bool): Export to JSON Lines
        
        Returns:
            dict: Summary of generated data
        """
        # Create data directory if not exists
        os.makedirs(DATA_DIR, exist_ok=True)
        
        print("🔄 Generating synthetic 5G metadata...")
        df_5g = self.generate_5g_metadata(num_5g_records)
        print(f"   ✓ Generated {len(df_5g)} 5G records")
        
        print("🔄 Generating crime incidents...")
        df_crimes = self.generate_crime_incidents(num_5g_records)
        print(f"   ✓ Generated {len(df_crimes)} crime records")
        
        print("🔄 Generating event data...")
        df_events = self.generate_events_data(num_5g_records)
        print(f"   ✓ Generated {len(df_events)} event records")
        
        # Merge crime and event data into 5G records
        print("🔄 Merging datasets...")
        df_merged = df_5g.copy()
        df_merged['crime_type'] = None
        df_merged['event_flag'] = None
        
        # Add crime data
        for _, crime_row in df_crimes.iterrows():
            # Find 5G records near this crime (within 5 minutes and same zone)
            mask = (
                (df_merged['zone_id'] == crime_row['zone_id']) &
                ((df_merged['timestamp'] - crime_row['timestamp']).dt.total_seconds().abs() < 300)
            )
            if mask.any():
                df_merged.loc[mask, 'crime_type'] = crime_row['crime_type']
        
        # Add event data
        for _, event_row in df_events.iterrows():
            mask = (
                (df_merged['zone_id'] == event_row['zone_id']) &
                ((df_merged['timestamp'] - event_row['timestamp']).dt.total_seconds().abs() < 300)
            )
            if mask.any():
                df_merged.loc[mask, 'event_flag'] = event_row['event_type']
        
        # Fill NAs
        df_merged['crime_type'] = df_merged['crime_type'].fillna('none')
        df_merged['event_flag'] = df_merged['event_flag'].fillna('none')
        
        # Export CSV
        if output_csv:
            df_merged.to_csv(SYNTHETIC_CSV_PATH, index=False)
            print(f"✅ Exported CSV to {SYNTHETIC_CSV_PATH}")
        
        # Export JSON Lines (streaming format)
        if output_json:
            with open(SYNTHETIC_JSON_PATH, 'w') as f:
                for _, row in df_merged.iterrows():
                    json_obj = row.to_dict()
                    json_obj['timestamp'] = json_obj['timestamp'].isoformat()
                    f.write(json.dumps(json_obj) + '\n')
            print(f"✅ Exported JSON Lines to {SYNTHETIC_JSON_PATH}")
        
        summary = {
            'num_5g_records': len(df_5g),
            'num_crime_records': len(df_crimes),
            'num_event_records': len(df_events),
            'num_merged_records': len(df_merged),
            'csv_path': SYNTHETIC_CSV_PATH,
            'json_path': SYNTHETIC_JSON_PATH,
        }
        
        return summary


if __name__ == '__main__':
    # Demo: Generate synthetic data
    generator = SyntheticDataGenerator()
    summary = generator.merge_and_export(num_5g_records=1440)
    
    print("\n" + "="*60)
    print("📊 SYNTHETIC DATA GENERATION SUMMARY")
    print("="*60)
    for key, value in summary.items():
        print(f"{key}: {value}")

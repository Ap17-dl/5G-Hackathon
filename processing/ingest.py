"""
CHECKPOINT 2: Data Ingestion Module for 5G Crime Analytics Platform.

Loads synthetic data from CSV/JSON and initializes data storage.
"""

import pandas as pd
import json
from datetime import datetime
import os

from utils.config import SYNTHETIC_CSV_PATH, SYNTHETIC_JSON_PATH, DATA_DIR


class DataIngestor:
    """
    Ingests synthetic data from CSV or JSON sources.
    """
    
    def __init__(self):
        """Initialize ingestor."""
        self.data = None
    
    def load_from_csv(self, csv_path=None):
        """
        Load data from CSV file.
        
        Args:
            csv_path (str): Path to CSV file. If None, uses default path.
        
        Returns:
            pd.DataFrame: Loaded data
        """
        if csv_path is None:
            csv_path = SYNTHETIC_CSV_PATH
        
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        
        df = pd.read_csv(csv_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        self.data = df
        print(f"✓ Loaded {len(df)} records from CSV")
        return df
    
    def load_from_json_lines(self, json_path=None):
        """
        Load data from JSON Lines file (streaming format).
        
        Args:
            json_path (str): Path to JSON Lines file. If None, uses default path.
        
        Returns:
            pd.DataFrame: Loaded data
        """
        if json_path is None:
            json_path = SYNTHETIC_JSON_PATH
        
        if not os.path.exists(json_path):
            raise FileNotFoundError(f"JSON file not found: {json_path}")
        
        records = []
        with open(json_path, 'r') as f:
            for line in f:
                record = json.loads(line)
                records.append(record)
        
        df = pd.DataFrame(records)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        self.data = df
        print(f"✓ Loaded {len(df)} records from JSON Lines")
        return df
    
    def get_data(self):
        """
        Get currently loaded data.
        
        Returns:
            pd.DataFrame: Loaded data or None if nothing loaded
        """
        return self.data
    
    def get_summary(self):
        """
        Get summary statistics of loaded data.
        
        Returns:
            dict: Summary statistics
        """
        if self.data is None:
            return None
        
        return {
            'total_records': len(self.data),
            'time_range': {
                'start': str(self.data['timestamp'].min()),
                'end': str(self.data['timestamp'].max()),
            },
            'zones_covered': int(self.data['zone_id'].nunique()),
            'crimes_detected': int((self.data['crime_type'] != 'none').sum()),
            'events_detected': int((self.data['event_flag'] != 'none').sum()),
        }


if __name__ == '__main__':
    ingestor = DataIngestor()
    df = ingestor.load_from_csv()
    print(ingestor.get_summary())

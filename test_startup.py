#!/usr/bin/env python3
"""Test startup sequence"""
import sys
sys.path.insert(0, '.')

print('Testing startup sequence...')

from processing.ingest import DataIngestor
from processing.aggregation import DataAggregator
from models.hotspot_detection import HotspotDetector
from models.predictive_model import PredictiveModel

print('Step 1: Ingest data...')
ingestor = DataIngestor()
df = ingestor.load_from_csv()
print(f'✓ Loaded {len(df)} records')

print('\nStep 2: Aggregate data...')
aggregator = DataAggregator()
aggregator.ingest_raw_data(df)
df_agg = aggregator.aggregate_spatial_temporal(df)
print(f'✓ Aggregated {len(df_agg)} records')

print('\nStep 3: Store in database...')
aggregator.store_aggregated(df_agg)
print('✓ Stored in database')

print('\nStep 4: Hotspot detection...')
df_crimes = df[df['crime_type'] != 'none'].copy()
hotspot_detector = HotspotDetector()
hotspot_detector.detect_hotspots_dbscan(df_crimes)
zone_risks = hotspot_detector.compute_zone_risk_scores(df_agg, df_crimes)
geojson_heatmap = hotspot_detector.generate_geojson_heatmap(zone_risks)
print(f'✓ Found {len(zone_risks)} zones')

print('\nStep 5: Load/train ML model...')
df_features = aggregator.extract_features_for_ml(df_agg)
predictive_model = PredictiveModel()
if not predictive_model.load_model():
    print('  Training new model...')
    predictive_model.train(df_features)
    predictive_model.save_model()
print('✓ Model ready')

print('\n✅ All startup steps completed successfully!')
print('API is ready to start.')

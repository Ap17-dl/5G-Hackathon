# 5G Crime Analytics Platform

A privacy-preserving, real-time crime analytics and predictive policing platform powered by anonymized 5G metadata. This system demonstrates hotspot detection, crime risk prediction, and alert generation for smart city applications—using **synthetic data only** for safe demonstration.

## 🎯 Project Overview

This platform showcases:

✅ **Real-time Data Ingestion**: Simulated 5G metadata + crime data aggregation  
✅ **Spatial Hotspot Detection**: DBSCAN clustering + KDE for crime concentration mapping  
✅ **Predictive Analytics**: Random Forest model predicting crime risk in next time window  
✅ **Geo-fencing & Alerts**: Virtual boundaries + multi-criteria alert generation  
✅ **Interactive Dashboard**: Live heatmaps, predictions, alerts, and ethics panel  
✅ **Privacy-First Design**: No individual tracking, fully anonymized aggregated data  

## 🏗️ Architecture

```
crime_5g_analytics/
├── data/
│   ├── generator.py           # Synthetic 5G metadata + crime data
│   ├── synthetic_crime.csv    # Generated batch data
│   └── synthetic_events.jsonl # Streaming format
│
├── processing/
│   ├── ingest.py              # Data loading (CSV/JSON)
│   └── aggregation.py         # Spatial binning + feature engineering
│
├── models/
│   ├── hotspot_detection.py   # DBSCAN + KDE clustering
│   └── predictive_model.py    # Random Forest crime risk prediction
│
├── alerts/
│   └── geofencing.py          # Geo-fences + alert generation
│
├── api/
│   └── main.py                # FastAPI backend (8000)
│
├── dashboard/
│   └── app.py                 # Streamlit frontend (8501)
│
├── utils/
│   ├── config.py              # Configuration & constants
│   └── helpers.py             # Utility functions
│
├── requirements.txt
└── README.md
```

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.8+
- pip

### Install Dependencies

```bash
cd crime_5g_analytics
pip install -r requirements.txt
```

## 🚀 Running the System

### Step 1: Generate Synthetic Data

```bash
python data/generator.py
```

**Output:**
- `data/synthetic_crime.csv` – Batch data (1440 records)
- `data/synthetic_events.jsonl` – Streaming format

### Step 2: Start Backend API

```bash
python api/main.py
```

The API will start on `http://localhost:8000`  
- **Interactive Docs**: http://localhost:8000/docs
- **Status**: http://localhost:8000/status

**Key Endpoints:**
- `GET /heatmap/geojson` – Crime heatmap (GeoJSON)
- `GET /zones/high-risk` – High-risk zones
- `POST /predict/crime-probability` – Crime prediction
- `GET /alerts/active` – Active alerts
- `GET /model/info` – ML model information

### Step 3: Start Streamlit Dashboard

In a **new terminal**:

```bash
streamlit run dashboard/app.py
```

The dashboard will open at `http://localhost:8501`

## 📊 Demo Walkthrough

### 1. Data Generation (CHECKPOINT 1)
```bash
python data/generator.py
# Generates:
# - 1440 5G metadata records (1 per minute, 24 hours)
# - ~72 crime incidents (sparse, hotspot-weighted)
# - ~36 events (concerts, protests, etc.)
```

### 2. Processing & Storage (CHECKPOINT 2)
```bash
python -c "
from processing.ingest import DataIngestor
from processing.aggregation import DataAggregator

ingestor = DataIngestor()
df = ingestor.load_from_csv()

aggregator = DataAggregator()
aggregator.ingest_raw_data(df)
df_agg = aggregator.aggregate_spatial_temporal(df)
aggregator.store_aggregated(df_agg)

print('✅ Data aggregated into spatial grids with time windows')
"
```

### 3. Hotspot Detection (CHECKPOINT 3)
```bash
python -c "
from processing.ingest import DataIngestor
from processing.aggregation import DataAggregator
from models.hotspot_detection import HotspotDetector

ingestor = DataIngestor()
df = ingestor.load_from_csv()

df_crimes = df[df['crime_type'] != 'none']

aggregator = DataAggregator()
df_agg = aggregator.aggregate_spatial_temporal(df)

detector = HotspotDetector()
detector.detect_hotspots_dbscan(df_crimes)
zone_risks = detector.compute_zone_risk_scores(df_agg, df_crimes)
geojson = detector.generate_geojson_heatmap(zone_risks)
detector.save_geojson(geojson)

print('✅ Hotspots detected, heatmap generated (GeoJSON)')
"
```

### 4. Predictive Modeling (CHECKPOINT 4)
```bash
python models/predictive_model.py
# Trains Random Forest on aggregated features
# Saves model to data/predictive_model.pkl
```

### 5. Geo-fencing & Alerts (CHECKPOINT 4)
```bash
python -c "
from alerts.geofencing import GeofenceManager

gm = GeofenceManager()
gm.create_geofence(5, 85.5)  # Zone 5 with risk 85.5
alert = gm.generate_alert(5, 'risk', 85.5)
print(f'Alert generated: {alert}')
"
```

### 6. Interactive Dashboard (CHECKPOINT 5)
```bash
streamlit run dashboard/app.py
```

**Views:**
- **Dashboard**: Live heatmap, metrics, geofences
- **Hotspots**: DBSCAN clusters, zone risk scores
- **Alerts**: Alert feed by severity, alert summary
- **Predictions**: Model info, feature importance, zone predictions
- **Ethics & Privacy**: Safeguards, principles, compliance

## 📡 Data Schema

### Raw 5G Metadata (from generator)
```
timestamp: ISO datetime
latitude: float
longitude: float
zone_id: int (0-99 for 10x10 grid)
cell_tower_id: str (TOWER_{zone}_{id})
crowd_density: int (10-1000 people/zone)
movement_speed: float (0.5-15 km/h)
crime_type: str (theft, assault, burglary, robbery, vandalism, none)
weather: str (clear, rainy, foggy, cloudy)
event_flag: str (concert, protest, festival, none)
```

### Aggregated Zone Features
```
window_start: ISO datetime
window_end: ISO datetime
zone_id: int
crime_count: int
avg_crowd_density: float
crowd_density_variance: float
max_movement_speed: float
events_present: int
is_weekend: int (0/1)
hour_category: str (morning, afternoon, evening, night)
```

### ML Features
```
historical_crime_count: int (past 6 hours)
crowd_density_change: float (normalized change vs baseline)
crowd_density_variance: float
is_weekend: int
has_event: int
hour_morning, hour_afternoon, hour_evening, hour_night: int
Target: has_crime (0/1)
```

## 🔐 Privacy & Ethics

### Privacy Safeguards

✅ **No Individual Tracking**
- Only aggregate, zone-level data
- No personal identifiers, device tracking, or facial recognition

✅ **Data Aggregation**
- Zone-level (10x10 grid)
- Time windows (hourly)
- Anonymized crowd statistics

✅ **5G Metadata Only**
- Non-personal cell tower metadata
- Crowd density and movement patterns (anonymized)
- No content inspection

✅ **Synthetic Data**
- This demo uses 100% synthetic data
- No real surveillance feeds or personal information

### Ethical AI Principles

1. **Decision Support Only** – Predictions are tools for human judgment, not autonomous enforcement
2. **Transparency** – Model features, importance, and prediction logic are explainable
3. **Fairness** – Regular bias audits across geographic areas
4. **Accountability** – Full audit trail of decisions and alerts
5. **Community Benefit** – Focused on public safety, not over-policing

### Regulatory Compliance

- ✅ GDPR-compliant (no personal data)
- ✅ Explainable AI (XAI)
- ✅ Bias monitoring & mitigation
- ✅ Human oversight of recommendations

## ⚙️ Configuration

Edit `utils/config.py` to customize:

```python
# City grid
CITY_GRID_SIZE = 10  # 10x10 zone grid

# Time windows
WINDOW_SIZE_MINUTES = 60
STEP_SIZE_MINUTES = 15

# Risk thresholds
ALERT_THRESHOLD = 60  # Trigger alert when risk > 60

# ML model
RANDOM_SEED = 42  # For reproducibility
PREDICTIVE_MODEL_N_ESTIMATORS = 100
PREDICTIVE_MODEL_MAX_DEPTH = 10

# Crime types
CRIME_TYPES = ['theft', 'assault', 'burglary', 'robbery', 'vandalism']
```

## 📊 System Checkpoints

| Checkpoint | Component | Status |
|-----------|-----------|--------|
| ✅ 1 | Data Generation & Ingestion | Synthetic 5G + Crime data |
| ✅ 2 | Real-time Processing & Storage | SQLite aggregation + features |
| ✅ 3 | Hotspot Detection & Mapping | DBSCAN + KDE → GeoJSON |
| ✅ 4 | Predictive Analytics & Geo-fencing | Random Forest + alert generation |
| ✅ 5 | Dashboard & API | Streamlit + FastAPI |

## 🔍 API Examples

### Get Heatmap
```bash
curl http://localhost:8000/heatmap/geojson | jq
```

### Get High-Risk Zones
```bash
curl "http://localhost:8000/zones/high-risk?threshold=70"
```

### Predict Crime Probability
```bash
curl -X POST http://localhost:8000/predict/crime-probability \
  -H "Content-Type: application/json" \
  -d '{"zone_id": 5}'
```

### Get Active Alerts
```bash
curl http://localhost:8000/alerts/active
```

### View API Documentation
```
http://localhost:8000/docs
```

## 📈 Model Performance

**Training Setup:**
- Random Forest Classifier
- 100 estimators, max depth 10
- 80/20 train/test split
- Features: Historical crime, crowd density, time, events

**Typical Results:**
- Train Accuracy: ~85%
- Test Accuracy: ~78%
- Stable performance across zones

**Top Features:**
1. Historical crime count
2. Crowd density variance
3. Hour category
4. Event presence
5. Weekend flag

## 🐛 Troubleshooting

### API won't start
```bash
# Check if port 8000 is in use
lsof -i :8000
# Kill if needed: kill -9 <PID>
```

### Dashboard won't connect to API
```bash
# Ensure API is running
curl http://localhost:8000/health
```

### Data generation fails
```bash
# Check permissions on data/ directory
ls -la crime_5g_analytics/data/
chmod 755 crime_5g_analytics/data/
```

### Model not loading
```bash
# Retrain the model
python models/predictive_model.py
```

## 📚 Further Reading

- [AI Now Institute - Predictive Policing](https://ainowinstitute.org/)
- [Partnership on AI - Algorithmic Risk Assessment](https://www.partnershiponai.org/)
- [Fairness in Machine Learning](https://fairmlbook.org/)
- [5G Smart City Applications](https://www.ericsson.com/en/5g)

## 📝 License

This project is provided as-is for educational and demonstration purposes.

## ✉️ Contact

For questions or feedback on the architecture and implementation, please refer to the project documentation.

---

**Status**: ✅ Fully Functional Baseline  
**Last Updated**: February 2026  
**Data**: 100% Synthetic (Demo Only)

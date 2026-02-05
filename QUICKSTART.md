# 5G Crime Analytics Platform - Quick Start Guide

## 🚀 Quick Start (5 minutes)

### 1. Install
```bash
cd crime_5g_analytics
pip install -r requirements.txt
```

### 2. Generate Data
```bash
python data/generator.py
```

### 3. Start API (Terminal 1)
```bash
python api/main.py
```
API available at: http://localhost:8000

### 4. Start Dashboard (Terminal 2)
```bash
streamlit run dashboard/app.py
```
Dashboard available at: http://localhost:8501

## 📊 What You'll See

- **Heatmap**: Interactive map with crime risk zones (GREEN/ORANGE/RED)
- **Metrics**: Total crimes, high-risk zones, active alerts
- **Predictions**: ML model predicting next-hour crime probability
- **Alerts**: Real-time alert feed with severity levels
- **Ethics Panel**: Privacy safeguards and ethical AI principles

## 🔗 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | System health |
| `/heatmap/geojson` | GET | Crime heatmap (GeoJSON) |
| `/zones/risk-scores` | GET | All zone risk scores |
| `/zones/{id}/risk` | GET | Specific zone risk |
| `/zones/high-risk` | GET | High-risk zones only |
| `/predict/crime-probability` | POST | Predict crime risk |
| `/alerts/active` | GET | All active alerts |
| `/alerts/summary` | GET | Alert statistics |
| `/docs` | GET | Interactive API docs |

## 📁 Key Files

- `data/generator.py` - Generates synthetic 5G + crime data
- `processing/aggregation.py` - Spatial aggregation & features
- `models/hotspot_detection.py` - DBSCAN hotspot clustering
- `models/predictive_model.py` - Random Forest predictions
- `alerts/geofencing.py` - Geo-fences & alert generation
- `api/main.py` - FastAPI backend
- `dashboard/app.py` - Streamlit frontend
- `utils/config.py` - Configuration constants

## 🎯 Five Checkpoints

1. ✅ **Data Generation**: Synthetic 5G metadata + crimes
2. ✅ **Processing**: Spatial aggregation + SQLite storage
3. ✅ **Hotspot Detection**: DBSCAN clustering + risk scoring
4. ✅ **Predictive Model**: Random Forest + geo-fencing
5. ✅ **Dashboard**: Live heatmap + alerts + predictions

## 🛡️ Privacy First

- ✅ **Zero Individual Tracking** - Zone-level data only
- ✅ **Fully Anonymized** - No personal identifiers
- ✅ **Synthetic Demo** - No real surveillance data
- ✅ **Human-in-Loop** - Predictions support, don't replace decisions

## 📖 Full Documentation

See `README.md` for detailed architecture, configuration, and troubleshooting.

---

**Status**: ✅ Ready to Demo  
**Demo Data**: Fully Synthetic  
**Privacy**: Privacy-First Design

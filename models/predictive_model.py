"""
CHECKPOINT 4: Predictive Crime Risk Model for 5G Crime Analytics.

Trains a machine learning model to predict crime probability in next time window.
Features: Historical crime, crowd density, time features, weather, events.
"""

import numpy as np
import pandas as pd
import pickle
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from datetime import datetime

from utils.config import (
    RANDOM_SEED, TRAIN_TEST_SPLIT, DATA_DIR,
    PREDICTIVE_MODEL_N_ESTIMATORS, PREDICTIVE_MODEL_MAX_DEPTH,
)


class PredictiveModel:
    """
    Trains and uses a random forest model to predict crime risk in next time window.
    """
    
    def __init__(self, seed=RANDOM_SEED):
        """
        Initialize predictive model.
        
        Args:
            seed (int): Random seed for reproducibility
        """
        self.seed = seed
        self.model = None
        self.encoders = {}
        self.feature_names = None
        self.model_path = os.path.join(DATA_DIR, 'predictive_model.pkl')
        
        os.makedirs(DATA_DIR, exist_ok=True)
    
    def prepare_training_data(self, df_features):
        """
        Prepare training data from feature engineering output.
        
        Args:
            df_features (pd.DataFrame): Features from aggregation module
        
        Returns:
            tuple: (X, y) - Features and target
        """
        df = df_features.copy()
        
        # Create binary target: 1 if crime in window, 0 otherwise
        df['has_crime'] = (df['crime_count'] > 0).astype(int)
        
        # Select features for model
        feature_cols = [
            'historical_crime_count',
            'crowd_density_change',
            'crowd_density_variance',
            'avg_crowd_density',
            'max_movement_speed',
            'is_weekend',
            'has_event',
        ]
        
        # Add encoded categorical features
        # hour_category -> one-hot
        hour_dummies = pd.get_dummies(df['hour_category'], prefix='hour')
        
        X = pd.concat([df[feature_cols], hour_dummies], axis=1)
        y = df['has_crime']
        
        self.feature_names = list(X.columns)
        
        print(f"✓ Prepared training data with {len(X)} samples and {len(self.feature_names)} features")
        
        return X, y
    
    def train(self, df_features):
        """
        Train the predictive model.
        
        Args:
            df_features (pd.DataFrame): Features from aggregation module
        
        Returns:
            dict: Training metrics
        """
        X, y = self.prepare_training_data(df_features)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=(1 - TRAIN_TEST_SPLIT), random_state=self.seed
        )
        
        # Train random forest
        self.model = RandomForestClassifier(
            n_estimators=PREDICTIVE_MODEL_N_ESTIMATORS,
            max_depth=PREDICTIVE_MODEL_MAX_DEPTH,
            random_state=self.seed,
            n_jobs=-1,
        )
        
        self.model.fit(X_train, y_train)
        
        # Evaluate
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)
        
        metrics = {
            'train_score': round(train_score, 3),
            'test_score': round(test_score, 3),
            'n_samples': len(X),
            'n_features': len(self.feature_names),
        }
        
        print(f"✓ Trained model - Train Accuracy: {train_score:.3f}, Test Accuracy: {test_score:.3f}")
        
        return metrics
    
    def predict_proba(self, X):
        """
        Predict crime probability.
        
        Args:
            X (pd.DataFrame or np.ndarray): Feature matrix
        
        Returns:
            np.ndarray: Crime probabilities (0-1)
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        # Probabilities for class 1 (crime present)
        proba = self.model.predict_proba(X)[:, 1]
        
        return proba
    
    def predict(self, X):
        """
        Predict crime occurrence (binary).
        
        Args:
            X (pd.DataFrame or np.ndarray): Feature matrix
        
        Returns:
            np.ndarray: Binary predictions (0 or 1)
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        return self.model.predict(X)
    
    def predict_for_zone(self, zone_features_dict):
        """
        Predict crime probability for a single zone at next time window.
        
        Args:
            zone_features_dict (dict): Zone features with keys matching feature names
        
        Returns:
            float: Crime probability (0-1)
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        # Create feature vector
        feature_vector = np.zeros(len(self.feature_names))
        
        for i, feat_name in enumerate(self.feature_names):
            if feat_name in zone_features_dict:
                feature_vector[i] = zone_features_dict[feat_name]
        
        proba = self.model.predict_proba(feature_vector.reshape(1, -1))[0, 1]
        
        return round(float(proba), 3)
    
    def get_feature_importance(self, top_n=10):
        """
        Get feature importances from the trained model.
        
        Args:
            top_n (int): Number of top features to return
        
        Returns:
            list: List of (feature_name, importance) tuples
        """
        if self.model is None or self.feature_names is None:
            return []
        
        importances = self.model.feature_importances_
        
        feature_importance = list(zip(self.feature_names, importances))
        feature_importance.sort(key=lambda x: x[1], reverse=True)
        
        return feature_importance[:top_n]
    
    def save_model(self, path=None):
        """
        Save trained model to file.
        
        Args:
            path (str): Path to save model. If None, uses default.
        """
        if self.model is None:
            raise ValueError("No model to save. Train the model first.")
        
        if path is None:
            path = self.model_path
        
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        with open(path, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'feature_names': self.feature_names,
            }, f)
        
        print(f"✓ Saved model to {path}")
    
    def load_model(self, path=None):
        """
        Load trained model from file.
        
        Args:
            path (str): Path to load model from. If None, uses default.
        
        Returns:
            bool: True if loaded successfully
        """
        if path is None:
            path = self.model_path
        
        if not os.path.exists(path):
            print(f"⚠️  Model file not found at {path}")
            return False
        
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.feature_names = data['feature_names']
        
        print(f"✓ Loaded model from {path}")
        return True
    
    def get_model_info(self):
        """
        Get information about the trained model.
        
        Returns:
            dict: Model information
        """
        if self.model is None:
            return None
        
        return {
            'model_type': 'RandomForest',
            'n_estimators': self.model.n_estimators,
            'max_depth': self.model.max_depth,
            'n_features': len(self.feature_names),
            'feature_names': self.feature_names,
            'trained_at': datetime.now().isoformat(),
        }


if __name__ == '__main__':
    # Demo: Train predictive model
    from processing.aggregation import DataAggregator
    from processing.ingest import DataIngestor
    
    # Load and process data
    ingestor = DataIngestor()
    df = ingestor.load_from_csv()
    
    aggregator = DataAggregator()
    df_agg = aggregator.aggregate_spatial_temporal(df)
    df_features = aggregator.extract_features_for_ml(df_agg)
    
    # Train model
    model = PredictiveModel()
    metrics = model.train(df_features)
    
    print("\n" + "="*60)
    print("📊 TRAINING RESULTS")
    print("="*60)
    for key, value in metrics.items():
        print(f"{key}: {value}")
    
    # Feature importance
    print("\n🔍 TOP FEATURES:")
    for feat, importance in model.get_feature_importance(top_n=5):
        print(f"  {feat}: {importance:.4f}")
    
    # Save model
    model.save_model()

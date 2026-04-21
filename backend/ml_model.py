"""
ML Model Module for Smart Farming
Uses a Decision Tree Classifier trained on synthetic data to:
- Recommend irrigation (Water / No Water)
- Suggest suitable crops based on sensor readings
"""

import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

# ─── Synthetic Training Data Generation ──────────────────────────────────────

def generate_training_data(n_samples=500):
    """
    Generate synthetic sensor data for training.
    Features: [temperature (°C), humidity (%), soil_moisture (0-1024)]
    Labels:
      - irrigation: 'Water' or 'No Water'
      - crop: one of Wheat, Rice, Maize, Tomato, Lettuce, Pepper
    """
    np.random.seed(42)

    temperature  = np.random.uniform(5, 45, n_samples)
    humidity     = np.random.uniform(10, 100, n_samples)
    soil_moisture = np.random.randint(0, 1024, n_samples)

    irrigation_labels = []
    crop_labels = []

    for t, h, sm in zip(temperature, humidity, soil_moisture):
        # Irrigation: water if soil is dry OR hot AND not too wet
        if sm < 400 or (t > 30 and sm < 600):
            irrigation_labels.append("Water")
        else:
            irrigation_labels.append("No Water")

        # Crop suggestion based on conditions
        if t < 15 and h > 60:
            crop_labels.append("Wheat")
        elif t > 30 and h > 70:
            crop_labels.append("Rice")
        elif 15 <= t <= 25 and h >= 50:
            crop_labels.append("Maize")
        elif 20 <= t <= 30 and h >= 60:
            crop_labels.append("Tomato")
        elif t <= 20 and h >= 50:
            crop_labels.append("Lettuce")
        else:
            crop_labels.append("Pepper")

    X = np.column_stack([temperature, humidity, soil_moisture])
    return X, np.array(irrigation_labels), np.array(crop_labels)


class SmartFarmMLModel:
    """
    Encapsulates two classifiers:
    1. Irrigation Decision Tree – predicts Water / No Water
    2. Crop Random Forest – suggests the best crop
    """

    def __init__(self):
        # Decision Tree for irrigation (simple, interpretable)
        self.irrigation_model = DecisionTreeClassifier(max_depth=5, random_state=42)

        # Random Forest for crop recommendation (more robust)
        self.crop_model = RandomForestClassifier(n_estimators=50, random_state=42)

        self.crop_encoder = LabelEncoder()
        self._trained = False

    def train(self):
        """Train both models on synthetic data."""
        X, irrigation_labels, crop_labels = generate_training_data()

        # Train irrigation classifier
        self.irrigation_model.fit(X, irrigation_labels)

        # Encode and train crop classifier
        encoded_crops = self.crop_encoder.fit_transform(crop_labels)
        self.crop_model.fit(X, encoded_crops)

        self._trained = True
        print("[ML] Models trained successfully on synthetic data.")

    def predict(self, temperature: float, humidity: float, soil_moisture: int) -> dict:
        """
        Predict irrigation decision and crop suggestion for given sensor values.
        Returns a dict with ml_recommendation, crop_suggestion, and ml_confidence.
        """
        if not self._trained:
            self.train()

        features = np.array([[temperature, humidity, soil_moisture]])

        # Irrigation prediction with probability
        irrigation_pred = self.irrigation_model.predict(features)[0]
        irrigation_proba = self.irrigation_model.predict_proba(features)[0]
        confidence = float(np.max(irrigation_proba))

        # Crop prediction
        crop_encoded = self.crop_model.predict(features)[0]
        crop_pred = self.crop_encoder.inverse_transform([crop_encoded])[0]

        return {
            "ml_recommendation": irrigation_pred,   # "Water" or "No Water"
            "crop_suggestion": crop_pred,            # e.g. "Rice"
            "ml_confidence": round(confidence, 3),  # 0.0 – 1.0
        }


# Singleton instance – shared across the application
ml_model = SmartFarmMLModel()
ml_model.train()

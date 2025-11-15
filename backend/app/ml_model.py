import os
import json
import joblib
import numpy as np

class XGBoostRiskModel:
    def __init__(self):
        base = os.path.join(os.path.dirname(__file__), "models")

        self.model_path = os.path.join(base, "xgb_risk_model.pkl")
        self.scaler_path = os.path.join(base, "scaler.pkl")
        self.feature_path = os.path.join(base, "feature_columns.json")

        # Load files
        self.model = joblib.load(self.model_path)
        self.scaler = joblib.load(self.scaler_path)

        with open(self.feature_path, "r") as f:
            self.features = json.load(f)

        print(f"[XGB] XGBoost model loaded with features: {self.features}")

    def predict(self, segment_row):
        """segment_row = dictionary with all required features"""
        x = np.array([[segment_row[f] for f in self.features]], dtype=float)

        x_scaled = self.scaler.transform(x)
        y_pred = self.model.predict(x_scaled)[0]

        return float(y_pred)

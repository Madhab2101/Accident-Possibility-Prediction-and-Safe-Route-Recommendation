# backend/app/explain.py
import os
import joblib
import json
import numpy as np
import torch
import pandas as pd
from typing import List, Dict

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")

# -------- XGBoost SHAP helper --------
def load_xgb_and_metadata():
    xgb = joblib.load(os.path.join(MODEL_DIR, "xgb_risk_model.pkl"))
    scaler = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
    with open(os.path.join(MODEL_DIR, "feature_columns.json"), "r") as f:
        feature_cols = json.load(f)
    return xgb, scaler, feature_cols

# compute SHAP values for a route (segment-level features)
def compute_shap_for_segments(segments: List[Dict]):
    """
    segments: list of dicts, each dict must have the feature columns used by XGBoost
    Returns: list of {features, shap_values, base_value, pred}
    """
    import shap  # ensure shap installed in backend environment

    xgb, scaler, feature_cols = load_xgb_and_metadata()
    # prepare X matrix
    X = []
    for seg in segments:
        row = [seg.get(col, 0.0) for col in feature_cols]
        X.append(row)
    X = np.array(X, dtype=float)
    Xs = scaler.transform(X)

    explainer = shap.TreeExplainer(xgb)  # works for XGB
    shap_values = explainer.shap_values(Xs)  # shape: (n_segments, n_features)
    base_value = explainer.expected_value

    results = []
    for i in range(X.shape[0]):
        res = {
            "segment_index": i,
            "pred": float(xgb.predict(Xs[i].reshape(1, -1))[0]),
            "base_value": float(base_value),
            "feature_names": feature_cols,
            "shap_values": [float(x) for x in shap_values[i].tolist()],
        }
        results.append(res)
    return results

# -------- GNN approximate feature importance --------
def compute_gnn_feature_importance(gnn_model_obj, node_idx_list: List[int], top_k: int = 6):
    """
    Very lightweight method:
      - For each node index in node_idx_list, we compute gradient (w.r.t input features)
        using a single forward/backward pass (model on CPU) to get gradients of output node
        w.r.t node features — absolute gradients average => importance.
    Returns dict mapping node_idx -> list of (feature_name, importance)
    """

    # Load graph and model inside gnn_model_obj (expects instance of GNNSaferRouteModel)
    model = gnn_model_obj.model
    graph = gnn_model_obj.graph_data
    model.eval()

    feature_names = getattr(gnn_model_obj, "graph_feature_names", None)
    if feature_names is None:
        # Fall back - use a reasonable list (should match saved metadata)
        feature_names = ["length_m","driver_age","rain_1h","visibility_m","temp_c","estimated_speed_kmh","congestion_level","travel_time_s"]

    x = graph.x.clone().detach().requires_grad_(True)

    out = model(x, graph.edge_index)  # shape: [num_nodes, 1]
    # We'll compute importance per requested node
    importance = {}
    for n in node_idx_list:
        model.zero_grad()
        scalar = out[n].squeeze()
        scalar.backward(retain_graph=True)
        grads = x.grad[n].abs().cpu().numpy()  # gradient per input feature
        # normalize
        grads = grads / (grads.sum() + 1e-9)
        # pair names
        feats = list(zip(feature_names, grads.tolist()))
        feats_sorted = sorted(feats, key=lambda x: x[1], reverse=True)[:top_k]
        importance[n] = feats_sorted
        # zero grad
        x.grad.zero_()
    return importance

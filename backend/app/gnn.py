# backend/app/gnn.py
import os
import torch
import numpy as np
import pandas as pd
from torch_geometric.nn import GATConv
from torch_geometric.data import Data
import torch.serialization

# ============================================================
# FIX: PyTorch 2.6 Security - Allowlist PyG Classes
# ============================================================
torch.serialization.add_safe_globals([
    np.core.multiarray.scalar,
    Data,  # PyTorch Geometric Data class
])

# Also need to allowlist internal PyG classes
try:
    from torch_geometric.data.data import DataEdgeAttr
    torch.serialization.add_safe_globals([DataEdgeAttr])
except ImportError:
    pass

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")

class GNNModel(torch.nn.Module):
    def __init__(self, in_channels, hidden, out):
        super().__init__()
        self.g1 = GATConv(in_channels, hidden, heads=4, concat=True)
        self.g2 = GATConv(hidden * 4, hidden, heads=1, concat=False)
        self.g3 = GATConv(hidden, out, heads=1, concat=False)
        self.dropout = torch.nn.Dropout(0.2)

    def forward(self, x, edge_index):
        x = self.g1(x, edge_index).relu()
        x = self.dropout(x)
        x = self.g2(x, edge_index).relu()
        x = self.dropout(x)
        x = self.g3(x, edge_index)
        return x

class GNNSaferRouteModel:
    def __init__(self):
        print("[GNN] Loading GNN model...")

        # Load model checkpoint (weights_only=False is safe for our own models)
        checkpoint = torch.load(
            os.path.join(MODEL_DIR, "gnn_model.pt"),
            map_location="cpu",
            weights_only=False
        )

        self.node_to_idx = checkpoint["node_to_idx"]
        self.graph_feature_names = checkpoint["feature_names"]
        num_nodes = checkpoint["num_nodes"]

        # Load graph structure (FIXED: Use weights_only=False for PyG Data objects)
        self.graph_data = torch.load(
            os.path.join(MODEL_DIR, "graph_data.pt"),
            map_location="cpu",
            weights_only=False  # Required for PyG Data objects
        )

        in_ch = len(self.graph_feature_names)
        self.model = GNNModel(in_ch, 32, 1)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

        print(f"[GNN] Model loaded successfully with {num_nodes} nodes")

    def predict_nodes(self):
        """Get accident risk predictions for all nodes."""
        with torch.no_grad():
            out = self.model(self.graph_data.x, self.graph_data.edge_index)
        return out.squeeze().tolist()

    def predict_node(self, osm_node_id):
        """Get prediction for a single node."""
        try:
            idx = self.node_to_idx[int(osm_node_id)]
            preds = self.predict_nodes()
            return preds[idx]
        except (KeyError, IndexError):
            # Node not in training data, return neutral risk
            return 0.5

# Global instance (lazy loading)
gnn_global = None

def compute_route_gnn_risk(node_ids):
    """
    Compute average GNN-predicted risk for a route.
    
    Args:
        node_ids: List of OSM node IDs along the route
        
    Returns:
        float: Average accident risk score (0-1 scale)
    """
    global gnn_global
    if gnn_global is None:
        gnn_global = GNNSaferRouteModel()

    preds = gnn_global.predict_nodes()
    idx_map = gnn_global.node_to_idx

    values = []
    for osm_id in node_ids:
        try:
            graph_idx = idx_map[int(osm_id)]
            values.append(preds[graph_idx])
        except (KeyError, IndexError, ValueError):
            # Skip nodes not in training data
            continue

    if not values:
        # No predictions available, return neutral risk
        return 0.5

    return float(sum(values) / len(values))


def get_high_risk_nodes(threshold=0.7):
    """
    Get list of high-risk nodes for visualization.
    
    Args:
        threshold: Risk threshold (0-1)
        
    Returns:
        list: [(osm_node_id, risk_score), ...]
    """
    global gnn_global
    if gnn_global is None:
        gnn_global = GNNSaferRouteModel()

    preds = gnn_global.predict_nodes()
    idx_to_node = {v: k for k, v in gnn_global.node_to_idx.items()}
    
    high_risk = []
    for idx, risk in enumerate(preds):
        if risk > threshold:
            osm_id = idx_to_node.get(idx)
            if osm_id:
                high_risk.append((osm_id, float(risk)))
    
    return sorted(high_risk, key=lambda x: x[1], reverse=True)
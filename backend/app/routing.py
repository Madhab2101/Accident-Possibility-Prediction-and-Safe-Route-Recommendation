# backend/app/routing.py
import os
import json
import math
import networkx as nx
import osmnx as ox
from .ml_model import XGBoostRiskModel
from .gnn import GNNSaferRouteModel

# Load the Bangalore graph ONCE when backend starts
print("[ROUTING] Loading OSM graph...")
GRAPH_PATH = os.path.join(os.path.dirname(__file__), "../data/osm_bengaluru.graphml")
G = ox.load_graphml(GRAPH_PATH)
print("[ROUTING] Graph loaded successfully.")

# --------------------------
# Compute GNN risk per route
# --------------------------

def compute_route_gnn_risk(route_segments, gnn_model):
    """Compute average GNN accident risk across all route segments."""
    risks = []
    for seg in route_segments:
        u = seg["u"]
        v = seg["v"]
        risk = gnn_model.get_segment_risk(u, v)
        risks.append(risk)

    if len(risks) == 0:
        return 0.0
    return float(sum(risks) / len(risks))


# --------------------------
# Generate segments from a route node list
# --------------------------

def extract_route_segments(G, route_nodes):
    """Convert list of route nodes into segment list with attributes."""
    segments = []

    for i in range(len(route_nodes) - 1):
        u = route_nodes[i]
        v = route_nodes[i + 1]

        # Handle multiple edges between same u and v
        try:
            edge_data = G.get_edge_data(u, v)[0]
        except:
            edge_data = {"length": 0}

        segments.append({
            "u": u,
            "v": v,
            "length_m": edge_data.get("length", 0)
        })

    return segments


# --------------------------
# Calculate multiple candidate routes
# --------------------------

def compute_candidate_routes(G, source_point, dest_point):
    """Generate multiple route options from source → destination."""
    
    # Find nearest nodes in the graph
    orig = ox.nearest_nodes(G, source_point[1], source_point[0])
    dest = ox.nearest_nodes(G, dest_point[1], dest_point[0])

    routes = []

    # 1) Shortest route (distance)
    try:
        r1 = nx.shortest_path(G, orig, dest, weight='length')
        routes.append(("shortest", r1))
    except:
        pass

    # 2) Fastest route (travel time)
    try:
        r2 = nx.shortest_path(G, orig, dest, weight='travel_time')
        routes.append(("fastest", r2))
    except:
        pass

    # 3) Alt route (if available)
    try:
        r3 = nx.shortest_path(G, orig, dest, weight='length', method='bellman-ford')
        routes.append(("alternative", r3))
    except:
        pass

    return routes

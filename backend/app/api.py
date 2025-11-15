from .ml_model import XGBoostRiskModel
from fastapi import APIRouter, HTTPException
from .explain import compute_shap_for_segments, compute_gnn_feature_importance
from fastapi import APIRouter
from pydantic import BaseModel
from .routing import compute_candidate_routes, extract_route_segments, compute_route_gnn_risk
from .gnn import GNNSaferRouteModel
import osmnx as ox
import os
from .geocode import geocode_address, geocode_place

router = APIRouter()

# Load models once
xgb_model = XGBoostRiskModel()
gnn_model = GNNSaferRouteModel()

# Load graph
GRAPH_PATH = os.path.join(os.path.dirname(__file__), "../data/osm_bengaluru.graphml")
G = ox.load_graphml(GRAPH_PATH)

# ---------------------------
# Request Model
# ---------------------------

class RouteRequest(BaseModel):
    source: str
    destination: str
    driver_age: int

# ---------------------------
# Geocoding helper
# ---------------------------

from .geocode import geocode_address

# ---------------------------
# API ENDPOINT
# ---------------------------

@router.post("/get_routes")
async def get_routes(req: RouteRequest):

    # 1. Convert source & destination to coordinates
    src_lat, src_lon = geocode_address(req.source)
    dst_lat, dst_lon = geocode_address(req.destination)

    if src_lat is None or dst_lat is None:
        return {"error": "Invalid source or destination"}

    # 2. Compute candidate routes
    route_variants = compute_candidate_routes(
        G,
        (src_lat, src_lon),
        (dst_lat, dst_lon)
    )

    results = []

    for route_name, route_nodes in route_variants:
        
        # 3. Extract route segments
        segments = extract_route_segments(G, route_nodes)

        # 4. Compute XGBoost risk
        xgb_risk = xgb_model.compute_route_risk(segments, driver_age=req.driver_age)

        # 5. Compute GNN risk
        gnn_risk = compute_route_gnn_risk(segments, gnn_model)

        # 6. Combined risk (hybrid)
        combined_risk = round((0.6 * gnn_risk + 0.4 * xgb_risk), 4)

        # 7. Build polyline for frontend
        polyline = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in route_nodes]

        # 8. Build route object
        results.append({
            "route_type": route_name,
            "distance_m": sum(seg["length_m"] for seg in segments),
            "xgboost_risk": xgb_risk,
            "gnn_risk": gnn_risk,
            "combined_risk": combined_risk,
            "segments": segments,
            "polyline": polyline,
        })

    # Sort by safest combined risk
    results = sorted(results, key=lambda x: x["combined_risk"])

    return {"routes": results}

@router.post("/explain")
async def explain_route(route_payload: dict):
    """
    Expects JSON:
    {
      "segments": [ { ... segment features used by XGB ... } ],
      "route_nodes": [ <osm_u>, <osm_v>, ... ]  # optional: nodes to inspect for GNN
    }
    """
    segments = route_payload.get("segments")
    route_nodes = route_payload.get("route_nodes", [])

    if not segments:
        raise HTTPException(status_code=400, detail="segments required")

    # XGBoost SHAP
    try:
        x_shap = compute_shap_for_segments(segments)
    except Exception as e:
        x_shap = {"error": str(e)}

    # GNN feature importance (optional)
    gnn_info = {}
    try:
        # map route_nodes (OSM ids) to graph indices using GNNSaferRouteModel.node_to_idx
        node_idx_list = []
        from .gnn import GNNSaferRouteModel
        gnn_model = GNNSaferRouteModel()
        for osm_id in route_nodes:
            try:
                node_idx = gnn_model.node_to_idx[int(osm_id)]
                node_idx_list.append(node_idx)
            except:
                pass
        if node_idx_list:
            gnn_info = compute_gnn_feature_importance(gnn_model, node_idx_list)
    except Exception as e:
        gnn_info = {"error": str(e)}

    return {"xgboost_shap": x_shap, "gnn_feature_importance": gnn_info}

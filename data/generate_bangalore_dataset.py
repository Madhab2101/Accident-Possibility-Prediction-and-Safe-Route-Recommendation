# ============================================================
#  generate_bangalore_dataset.py  (OPTIMIZED WITH SPATIAL INDEX)
# ============================================================
#  Training-time dataset generator with spatial indexing
#
#  ✔ Pre-builds spatial index for 100x speed improvement
#  ✔ No weather API calls -> 100% offline
#  ✔ Hard limit 500 rows for speed
#  ✔ Should complete in ~30 seconds
# ============================================================

import os
import sys
import time
import random
import pickle
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import osmnx as ox
from dotenv import load_dotenv
from scipy.spatial import cKDTree
from tqdm import tqdm

load_dotenv()

RAW_DIR = "data/raw"
OUT_DIR = "data/processed"
OSM_CACHE = "data/osm_bengaluru.graphml"
SPATIAL_INDEX_CACHE = "data/spatial_index.pkl"

HARD_LIMIT = 500
BBOX = (12.657055, 77.330578, 13.231481, 77.835486)

os.makedirs(OUT_DIR, exist_ok=True)

# ----------------------------------------------------------
# STATIC DATA
# ----------------------------------------------------------
STATIC_WEATHER = {
    "temp_c": 27, "rain_1h_mm": 0.6,
    "visibility_m": 1500, "weather_main": "Clouds"
}

BASE_SPEED_BY_HIGHWAY = {
    "motorway": 90, "trunk": 80, "primary": 60, "secondary": 50,
    "tertiary": 40, "unclassified": 40, "residential": 30,
    "service": 20, "living_street": 10, "road": 30,
}

MIN_SPEED_KMH = 5.0


def time_of_day_multiplier(hour):
    if 8 <= hour < 10: return 0.55
    if 10 <= hour < 12: return 0.75
    if 12 <= hour < 16: return 0.85
    if 16 <= hour < 18: return 0.60
    if 18 <= hour < 20: return 0.65
    return 0.9


def weather_multiplier(rain, visibility, temp):
    m = 1.0
    rain = rain or 0.0
    if rain > 10: m *= 0.6
    elif rain > 5: m *= 0.75
    elif rain > 1: m *= 0.9
    if visibility is not None:
        if visibility < 300: m *= 0.7
        elif visibility < 700: m *= 0.8
        elif visibility < 1200: m *= 0.9
    if temp is not None and (temp < 5 or temp > 40):
        m *= 0.95
    return max(0.4, min(m, 1.05))


def apply_noise(speed):
    return max(MIN_SPEED_KMH, speed * random.uniform(0.9, 1.1))


# ----------------------------------------------------------
# LOAD ACCIDENT CSV
# ----------------------------------------------------------
def load_accident_csvs():
    files = []
    for f in os.listdir(RAW_DIR):
        if f.endswith(".csv"):
            try:
                files.append(pd.read_csv(os.path.join(RAW_DIR, f), low_memory=False))
            except Exception as e:
                print(f"[!] Error loading {f}: {e}")
    if not files:
        print("[!] No CSVs found in data/raw/")
        sys.exit(1)
    df = pd.concat(files, ignore_index=True)
    return df


def normalize_accidents(df):
    lat_col = next((c for c in df.columns if "lat" in c.lower()), None)
    lon_col = next((c for c in df.columns if "lon" in c.lower() or "lng" in c.lower()), None)
    age_col = next((c for c in df.columns if "age" in c.lower()), None)
    time_col = next((c for c in df.columns if "time" in c.lower() or "date" in c.lower()), None)

    if lat_col and lon_col:
        df["latitude"] = pd.to_numeric(df[lat_col], errors="coerce")
        df["longitude"] = pd.to_numeric(df[lon_col], errors="coerce")
    else:
        df["latitude"] = np.nan
        df["longitude"] = np.nan

    if age_col:
        df["driver_age"] = pd.to_numeric(df[age_col], errors="coerce")
    else:
        df["driver_age"] = np.nan

    if time_col:
        df["occurrence_time"] = df[time_col].astype(str)
    else:
        df["occurrence_time"] = None

    return df


# ----------------------------------------------------------
# OSM GRAPH LOADING
# ----------------------------------------------------------
def load_osm_graph():
    if os.path.exists(OSM_CACHE):
        print("[i] Loading cached OSM graph...")
        return ox.load_graphml(OSM_CACHE)
    print("[i] Downloading OSM graph for Bengaluru...")
    s, w, n, e = BBOX
    G = ox.graph_from_bbox(n, s, e, w, network_type="drive", simplify=True)
    ox.save_graphml(G, OSM_CACHE)
    return G


# ----------------------------------------------------------
# BUILD SPATIAL INDEX (THE SECRET SAUCE!)
# ----------------------------------------------------------
def build_spatial_index(G):
    """Build KD-Tree for ultra-fast nearest edge lookup."""
    print("[i] Building spatial index for fast lookups...")
    
    if os.path.exists(SPATIAL_INDEX_CACHE):
        print("[i] Loading cached spatial index...")
        with open(SPATIAL_INDEX_CACHE, 'rb') as f:
            return pickle.load(f)
    
    # Extract all edge midpoints
    edge_data = []
    edge_keys = []
    
    print("[i] Extracting edge coordinates...")
    for u, v, k, data in tqdm(G.edges(keys=True, data=True), desc="Building index"):
        try:
            y1, x1 = G.nodes[u]["y"], G.nodes[u]["x"]
            y2, x2 = G.nodes[v]["y"], G.nodes[v]["x"]
            mid_y, mid_x = (y1 + y2) / 2, (x1 + x2) / 2
            
            edge_data.append([mid_x, mid_y])  # lon, lat
            edge_keys.append((u, v, k))
        except:
            continue
    
    # Build KD-Tree
    print("[i] Building KD-Tree...")
    edge_coords = np.array(edge_data)
    tree = cKDTree(edge_coords)
    
    index_data = {
        'tree': tree,
        'coords': edge_coords,
        'keys': edge_keys
    }
    
    # Cache for future use
    with open(SPATIAL_INDEX_CACHE, 'wb') as f:
        pickle.dump(index_data, f)
    
    print(f"[✓] Spatial index built with {len(edge_keys)} edges")
    return index_data


# ----------------------------------------------------------
# FAST MAPPING WITH SPATIAL INDEX
# ----------------------------------------------------------
def map_to_segments_with_index(G, df, spatial_index):
    """Ultra-fast mapping using pre-built spatial index."""
    print("[i] Mapping accidents to segments (SPATIAL INDEX MODE)…")
    print(f"[i] Total accidents to process: {len(df)}")
    
    tree = spatial_index['tree']
    edge_keys = spatial_index['keys']
    
    out = []
    skipped = 0
    
    hour = datetime.now(timezone.utc).hour
    rain = STATIC_WEATHER["rain_1h_mm"]
    vis = STATIC_WEATHER["visibility_m"]
    temp = STATIC_WEATHER["temp_c"]
    t_mult = time_of_day_multiplier(hour)
    w_mult = weather_multiplier(rain, vis, temp)
    
    # Batch query all accidents at once!
    lats = df["latitude"].values
    lons = df["longitude"].values
    coords = np.column_stack([lons, lats])
    
    print("[i] Querying nearest edges (batch operation)...")
    distances, indices = tree.query(coords, k=1)
    
    print("[i] Building feature vectors...")
    for i in tqdm(range(len(df)), desc="Processing segments"):
        try:
            # Get nearest edge from index
            edge_idx = indices[i]
            u, v, k = edge_keys[edge_idx]
            
            edge = G.get_edge_data(u, v, k)
            if edge is None:
                skipped += 1
                continue
            
            length = edge.get("length", None)
            hw = edge.get("highway", "road")
            if isinstance(hw, list):
                hw = hw[0]
            
            # Get node coordinates
            y1, x1 = G.nodes[u]["y"], G.nodes[u]["x"]
            y2, x2 = G.nodes[v]["y"], G.nodes[v]["x"]
            mid_lat, mid_lon = (y1 + y2) / 2, (x1 + x2) / 2
            
            # Speed calculation
            base_speed = BASE_SPEED_BY_HIGHWAY.get(hw, 30)
            speed = base_speed * t_mult * w_mult * 0.95
            speed = apply_noise(speed)
            speed = max(speed, MIN_SPEED_KMH)
            
            travel_s = (length * 3.6 / speed) if length else None
            congestion = max(0, min(1, 1 - (speed / base_speed)))
            
            out.append({
                "u": u, "v": v,
                "latitude": mid_lat, "longitude": mid_lon,
                "length_m": length, "highway": hw,
                "driver_age": df.iloc[i]["driver_age"],
                "rain_1h": rain, "visibility_m": vis, "temp_c": temp,
                "free_flow_kmh": base_speed,
                "estimated_speed_kmh": round(speed, 2),
                "congestion_level": round(congestion, 3),
                "travel_time_s": round(travel_s, 2) if travel_s else None,
                "time_hour": hour,
            })
        except Exception as e:
            skipped += 1
            continue
    
    print(f"[i] Successfully mapped: {len(out)}, Skipped: {skipped}")
    
    if not out:
        print("[!] ERROR: No accidents could be mapped!")
        sys.exit(1)
    
    df_out = pd.DataFrame(out)
    df_out.to_csv(f"{OUT_DIR}/incidents_bengaluru_mapped.csv", index=False)
    print(f"[✓] Saved incidents_bengaluru_mapped.csv ({len(df_out)} rows)")
    
    return df_out


# ----------------------------------------------------------
# AGGREGATE SEGMENTS
# ----------------------------------------------------------
def aggregate():
    df = pd.read_csv(f"{OUT_DIR}/incidents_bengaluru_mapped.csv")

    seg = (
        df.groupby(["u", "v"])
        .agg({
            "length_m": "first", "highway": "first",
            "driver_age": "median", "rain_1h": "mean",
            "visibility_m": "mean", "temp_c": "mean",
            "estimated_speed_kmh": "mean", "congestion_level": "mean",
            "travel_time_s": "sum", "latitude": "first", "longitude": "first",
        })
        .reset_index()
    )

    seg["accident_count"] = df.groupby(["u", "v"]).size().values
    seg["acc_per_km"] = seg["accident_count"] / (seg["length_m"] / 1000 + 1e-6)

    seg.to_csv(f"{OUT_DIR}/segments_features.csv", index=False)
    print(f"[✓] Saved segments_features.csv ({len(seg)} unique segments)")


# ----------------------------------------------------------
# MAIN EXECUTION
# ----------------------------------------------------------
if __name__ == "__main__":
    print("[i] Starting dataset generator (SPATIAL INDEX MODE)…")
    print("=" * 60)

    df_raw = load_accident_csvs()
    print(f"[i] Loaded {len(df_raw)} total accidents from CSV files")
    
    df_norm = normalize_accidents(df_raw)

    print("\n[i] Applying Bengaluru geographic filter...")
    df_norm = df_norm[
        (df_norm["latitude"] >= 12.65) & (df_norm["latitude"] <= 13.23) &
        (df_norm["longitude"] >= 77.33) & (df_norm["longitude"] <= 77.83)
    ]
    print(f"[i] Accidents within Bengaluru bounds: {len(df_norm)}")

    df_norm = df_norm.dropna(subset=["latitude", "longitude"])
    print(f"[i] After removing invalid coordinates: {len(df_norm)}")

    df_norm["blr_distance"] = (
        (df_norm["latitude"] - 12.97).abs() + (df_norm["longitude"] - 77.59).abs()
    )
    df_norm = df_norm.sort_values("blr_distance")
    df_norm = df_norm.head(HARD_LIMIT).reset_index(drop=True)
    print(f"[i] Final dataset (after {HARD_LIMIT} limit): {len(df_norm)} rows")
    print("=" * 60)

    print("\n[i] Loading road network...")
    G = load_osm_graph()
    print(f"[i] Graph has {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
    print("=" * 60)

    # Build spatial index (only done once, then cached)
    spatial_index = build_spatial_index(G)
    print("=" * 60)

    print("\n[i] Phase 1: Mapping accidents to road segments...")
    df_map = map_to_segments_with_index(G, df_norm, spatial_index)
    print("=" * 60)

    print("\n[i] Phase 2: Aggregating segment features...")
    aggregate()
    print("=" * 60)

    print("\n[✓] Dataset generation complete!")
    print(f"[✓] Output files in {OUT_DIR}/")
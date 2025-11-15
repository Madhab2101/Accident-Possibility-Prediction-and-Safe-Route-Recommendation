# backend/app/traffic.py
import math

def estimate_synthetic_traffic(speed_limit, hour, rain_mm, visibility_m):
    """Offline synthetic traffic generator"""

    # base speed reduction
    tod_factor = 1.0
    if 8 <= hour <= 11:
        tod_factor = 0.55
    elif 17 <= hour <= 20:
        tod_factor = 0.60
    elif 22 <= hour or hour <= 6:
        tod_factor = 0.90

    weather_factor = 1.0
    if rain_mm > 4:
        weather_factor = 0.70
    elif rain_mm > 1:
        weather_factor = 0.80

    if visibility_m < 900:
        weather_factor *= 0.85

    est_speed = speed_limit * tod_factor * weather_factor
    congestion = 1 - (est_speed / max(speed_limit, 1))

    return max(est_speed, 3), min(max(congestion, 0), 1)

import requests
import time

USER_AGENT = "Bangalore-SaferRoute-App/1.0 (contact: test@example.com)"

# ------------------------------
# FREE NOMINATIM GEOCODER
# ------------------------------

def geocode_address(address: str):
    """
    Convert a text address like 'BTM Layout Bangalore'
    → (lat, lon)
    Uses free Nominatim OpenStreetMap API.
    """

    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": address,
        "format": "json",
        "limit": 1
    }

    headers = {
        "User-Agent": USER_AGENT
    }

    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()

        data = response.json()
        if len(data) == 0:
            return None

        lat = float(data[0]["lat"])
        lon = float(data[0]["lon"])
        return lat, lon

    except Exception as e:
        print(f"[GEOCODER] Error: {e}")
        return None


def geocode_place(place: str):
    """
    Alias used earlier by routing / api.
    """
    return geocode_address(place)

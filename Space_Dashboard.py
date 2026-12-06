
import requests

try:
    r = requests.get(
        "https://api.wheretheiss.at/v1/satellites/25544",
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    print("Latitude:", data["latitude"])
    print("Longitude:", data["longitude"])
    print("Height (km):", round(data["altitude"]))
    print("Speed  (km/h):", round(data["velocity"]))
except requests.HTTPError as e:
    print("Server error:", e.response.status_code)
except requests.RequestException as e:
    print("Connection error:", type(e.__name__))


from datetime import date

import requests

key = input("NASA key paste kryn aur Enter dabayn:").strip()



today = date.today().isoformat()
URL = "https://api.nasa.gov/neo/rest/v1/feed"

try:
    r = requests.get(
            URL,
            params={"start_date": today, "end_date": today, "api_key":key},
            timeout=60,
        )
    r.raise_for_status()
    for day in r.json()["near_earth_objects"].values():
        print("today's asteroids:", len(day))
        for a in day:
            size = a["estimated_diameter"]["meters"]["estimated_diameter_max"]
            km = float(a["close_approach_data"][0]["miss_distance"]["kilometers"])
            danger = "Yes" if a["is_potentially_hazardous_asteroid"] else "No"
            print(f"{a['name']} | {size:.0f} m tak | {km:,.0f} km door | Hazardous: {danger}")
except requests.HTTPError as e:
    print("Server error:", e.response.status_code)
except requests.RequestException as e:
    print("Connection error:", type(e).__name__)

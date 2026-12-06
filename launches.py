from datetime import datetime, timedelta, timezone
import requests

URL = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/"
PKT =  timezone(timedelta(hours=5))

try:
    r = requests.get(URL, params={"limits": 5}, timeout=60)

    r.raise_for_status()
    for item in r.json()["results"]:
        when = datetime.fromisoformat(item["net"].replace("Z", "+00:00"))
        status = (item.get("status") or {}).get("name", "Unknown")
        print("Mission:", item["name"])
        print("Time (PKT):", when.astimezone(PKT).strftime("%d %b %Y,%I:%M %p"))
        print("Status:", status)
        print("-" * 40)
except requests.HTTPError as e:
    print("Server error:", e.response.status_code)
except requests.RequestException as e:
    print("Connection error:", e)
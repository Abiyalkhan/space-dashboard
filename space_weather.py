from datetime import date, timedelta

import requests

URL = "https://ccmc.gsfc.nasa.gov/DONKI-API/get/FLR"

end = date.today()
start = end - timedelta(days=30)

try:
    r = requests.get(
        URL,
        params={"startDate": start.isoformat(), "endDate": end.isoformat()},
        timeout=90,
    )
    r.raise_for_status()
    flares = r.json() if r.text.strip() else []
    print("Since 30 days solar flares:", len(flares))
    for f in flares[-10:]:
        print(f"Time (UTC): {f.get('peakTime')} | Class: {f.get('classType')}")
except requests.HTTPError as e:
    print("Server error:", e.response.status_code)
except (requests.RequestException, ValueError) as e:
    print("Data is not found:", e)

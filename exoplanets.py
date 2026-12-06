from collections import Counter

import matplotlib.pyplot as plt
import requests

URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
QUERY = "select pl_name, disc_year from pscomppars"

try:
    r = requests.get(URL, params={"query": QUERY, "format": "json"}, timeout=90)
    r.raise_for_status()
    planets = r.json()
except requests.RequestException as e:
    print("Error:", e)
    raise SystemExit

print("Total exoplanets:", len(planets))

years = Counter(p["disc_year"] for p in planets if p["disc_year"])
x = sorted(years)

plt.figure(figsize=(12, 5))
plt.bar(x, [years[y] for y in x], color="purple")
plt.title("Exoplanets discovered per year")
plt.xlabel("Year")
plt.ylabel("Planets")
plt.tight_layout()
plt.show()
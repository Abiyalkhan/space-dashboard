import html
import re

import requests

URL = "https://science.nasa.gov/wp-json/wp/v2/apod-basic"

def clean(value):
    if isinstance(value, dict):
        value = value.get("rendered", "")
    return html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).strip()


try:
    r = requests.get(URL, params={"per_page": 1}, timeout=60)
    r.raise_for_status()
    data = r.json()
    item = data[0] if isinstance(data, list) else data
    print("Fields:", list(item.keys()))
    print("Date:", item.get("date"))
    print("Title:", clean(item.get("title")))
    print("Image:", item.get("hdurl") or item.get("url") or item.get("permalink"))
    print()
    print(clean(item.get("explanation")))
except requests.HTTPError as e:
    print("Server error:", e.response.status_code)
except (requests.RequestException, ValueError, KeyError, IndexError) as e:
    print("Data is not found:", e)
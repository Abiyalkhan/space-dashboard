import html
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import requests
from flask import Flask, jsonify

NASA_KEY = input("NASA key paste karein aur Enter dabayein: ").strip()
PKT = timezone(timedelta(hours=5))
app = Flask(__name__)
CACHE = {}


def get_json(url, params=None, timeout=90):
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def clean(value):
    if isinstance(value, dict):
        value = value.get("rendered", "")
    return html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).strip()


def safe(name, seconds, fn):
    now = time.time()
    if name in CACHE and now - CACHE[name][0] < seconds:
        return jsonify(CACHE[name][1])
    try:
        data = fn()
        CACHE[name] = (now, data)
        return jsonify(data)
    except requests.HTTPError as e:
        return jsonify({"error": "Server error " + str(e.response.status_code)})
    except Exception as e:
        # sirf error ka naam, poora message nahi (us mein key ho sakti hai)
        return jsonify({"error": type(e).__name__})


def iss():
    d = get_json("https://api.wheretheiss.at/v1/satellites/25544", timeout=30)
    return {k: d[k] for k in ("latitude", "longitude", "altitude", "velocity", "visibility")}


def apod():
    data = get_json("https://science.nasa.gov/wp-json/wp/v2/apod-basic", {"per_page": 1}, 60)
    item = data[0] if isinstance(data, list) else data
    return {
        "date": item.get("date"),
        "title": clean(item.get("title")),
        "explanation": clean(item.get("explanation")),
        "credit": clean(item.get("credit")),
        "media_type": item.get("media_type"),
        "image": item.get("hdurl") or item.get("url"),
        "link": item.get("permalink"),
    }


def launches():
    d = get_json("https://ll.thespacedevs.com/2.3.0/launches/upcoming/", {"limit": 5}, 60)
    out = []
    for item in d["results"][:5]:
        when = datetime.fromisoformat(item["net"].replace("Z", "+00:00"))
        out.append({
            "name": item["name"],
            "time": when.astimezone(PKT).strftime("%d %b %Y, %I:%M %p"),
            "status": (item.get("status") or {}).get("name", "Unknown"),
        })
    return out


def asteroids():
    today = date.today().isoformat()
    d = get_json(
        "https://api.nasa.gov/neo/rest/v1/feed",
        {"start_date": today, "end_date": today, "api_key": NASA_KEY},
        60,
    )
    out = []
    for day in d["near_earth_objects"].values():
        for a in day:
            out.append({
                "name": a["name"],
                "size_m": round(a["estimated_diameter"]["meters"]["estimated_diameter_max"]),
                "km": round(float(a["close_approach_data"][0]["miss_distance"]["kilometers"])),
                "hazardous": a["is_potentially_hazardous_asteroid"],
            })
    return out


def flares():
    end = date.today()
    start = end - timedelta(days=29)
    r = requests.get(
        "https://ccmc.gsfc.nasa.gov/DONKI-API/get/FLR",
        params={"startDate": start.isoformat(), "endDate": end.isoformat()},
        timeout=90,
    )
    r.raise_for_status()
    items = r.json() if r.text.strip() else []
    return {
        "total": len(items),
        "latest": [{"time": f.get("peakTime"), "cls": f.get("classType")} for f in items[-8:]],
    }


def exoplanets():
    d = get_json(
        "https://exoplanetarchive.ipac.caltech.edu/TAP/sync",
        {"query": "select pl_name, disc_year from pscomppars", "format": "json"},
        90,
    )
    years = Counter(p["disc_year"] for p in d if p["disc_year"])
    xs = sorted(years)
    return {"total": len(d), "years": xs, "counts": [years[y] for y in xs]}


@app.route("/api/iss")
def api_iss():
    return safe("iss", 4, iss)


@app.route("/api/apod")
def api_apod():
    return safe("apod", 3600, apod)


@app.route("/api/launches")
def api_launches():
    return safe("launches", 900, launches)


@app.route("/api/asteroids")
def api_asteroids():
    return safe("asteroids", 3600, asteroids)


@app.route("/api/flares")
def api_flares():
    return safe("flares", 1800, flares)


@app.route("/api/exoplanets")
def api_exoplanets():
    return safe("exoplanets", 86400, exoplanets)


PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Space Dashboard</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
  body { margin: 0; font-family: sans-serif; background: #0b1020; color: #e8ecff; }
  h1 { margin: 0; padding: 16px 20px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; padding: 0 16px 24px; }
  .card { background: #151c35; border-radius: 12px; padding: 14px; }
  .card h2 { margin: 0 0 10px; font-size: 18px; }
  .wide { grid-column: 1 / -1; }
  #map { height: 300px; border-radius: 8px; }
  img { max-width: 100%; border-radius: 8px; }
  .row { padding: 6px 0; border-bottom: 1px solid #25305a; font-size: 14px; }
  .warn { color: #ffb4b4; }
  .muted { color: #9aa6d6; font-size: 13px; }
  .small { font-size: 13px; line-height: 1.5; max-height: 140px; overflow: auto; }
</style>
</head>
<body>
<h1>🚀 Space Dashboard</h1>
<div class="grid">
  <div class="card"><h2>🛰️ ISS Live</h2><div id="issinfo" class="muted">Loading...</div><div id="map"></div></div>
  <div class="card"><h2>🌌 Aaj ki tasveer</h2><div id="apod" class="muted">Loading...</div></div>
  <div class="card"><h2>🚀 Aane wale launches (PKT)</h2><div id="launches" class="muted">Loading...</div></div>
  <div class="card"><h2>☄️ Aaj ke asteroids</h2><div id="asteroids" class="muted">Loading...</div></div>
  <div class="card"><h2>☀️ Solar flares (30 din)</h2><div id="flares" class="muted">Loading...</div></div>
  <div class="card wide"><h2>🪐 Exoplanets har saal</h2><div id="exoinfo" class="muted">Loading...</div><canvas id="exochart" height="90"></canvas></div>
</div>
<script>
const $ = id => document.getElementById(id);

function add(parent, text, cls) {
  const d = document.createElement("div");
  d.className = cls || "row";
  d.textContent = text;
  parent.appendChild(d);
  return d;
}

async function load(url) {
  try {
    const r = await fetch(url);
    return await r.json();
  } catch (e) {
    return { error: "Connection" };
  }
}

function fail(box, data) {
  box.textContent = "";
  add(box, "Data nahi mila: " + data.error, "warn");
}

// ISS
const map = L.map("map").setView([0, 0], 2);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);
const marker = L.circleMarker([0, 0], { radius: 9, color: "red" }).addTo(map);

async function updateIss() {
  const d = await load("/api/iss");
  if (d.error) {
    $("issinfo").textContent = "Data nahi mila, dobara koshish...";
  } else {
    marker.setLatLng([d.latitude, d.longitude]);
    map.panTo([d.latitude, d.longitude]);
    $("issinfo").textContent = "Height: " + Math.round(d.altitude) + " km | Speed: " +
      Math.round(d.velocity) + " km/h | " + d.visibility;
  }
  setTimeout(updateIss, 5000);
}

async function showApod() {
  const box = $("apod");
  const d = await load("/api/apod");
  if (d.error) return fail(box, d);
  box.textContent = "";
  if (d.media_type === "image" && d.image && d.image.startsWith("https://")) {
    const img = document.createElement("img");
    img.src = d.image;
    img.alt = d.title;
    box.appendChild(img);
  } else {
    add(box, "Aaj video ya alag qism ka content hai.", "row");
  }
  add(box, d.title + " (" + d.date + ")", "row");
  add(box, d.explanation, "small");
  if (d.credit) add(box, "Credit: " + d.credit, "muted");
}

async function showLaunches() {
  const box = $("launches");
  const d = await load("/api/launches");
  if (d.error) return fail(box, d);
  box.textContent = "";
  d.forEach(x => add(box, x.name + " | " + x.time + " | " + x.status));
}

async function showAsteroids() {
  const box = $("asteroids");
  const d = await load("/api/asteroids");
  if (d.error) return fail(box, d);
  box.textContent = "";
  add(box, "Total: " + d.length, "muted");
  d.forEach(x => add(box, x.name + " | " + x.size_m + " m tak | " +
    x.km.toLocaleString() + " km door | Hazardous: " + (x.hazardous ? "Haan" : "Nahi")));
}

async function showFlares() {
  const box = $("flares");
  const d = await load("/api/flares");
  if (d.error) return fail(box, d);
  box.textContent = "";
  add(box, "Total flares: " + d.total, "muted");
  d.latest.forEach(x => add(box, x.time + " | Class " + x.cls));
}

async function showExo() {
  const d = await load("/api/exoplanets");
  if (d.error) {
    $("exoinfo").textContent = "Data nahi mila: " + d.error;
    return;
  }
  $("exoinfo").textContent = "Total confirmed exoplanets: " + d.total;
  new Chart($("exochart"), {
    type: "bar",
    data: { labels: d.years, datasets: [{ label: "Planets", data: d.counts, backgroundColor: "#a66bff" }] },
    options: { plugins: { legend: { display: false } } }
  });
}

updateIss();
showApod();
showLaunches();
showAsteroids();
showFlares();
showExo();
</script>
</body>
</html>"""


@app.route("/")
def home():
    return PAGE


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)

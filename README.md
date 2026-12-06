# Space Dashboard

A Flash dashboard that shows live space data on one page:

- ISS live location on a map
- NASA Astronomy Picture of the Day
- Upcoming rocket launches (PKT)
- Near-Earth asteroids for today
- Solar flares from the last 30 days
- Exoplanets discovered per year

## Run
  
     python -m pip install flask requests
     python dashboard.py

Paste your NASA API key when asked, then open http://127.0.0.1:5000

The key is never saved in any file.

## Data sources

Where the ISS at, NASA APOD, NASA NeoWs, NASA CCMC DONKI, The Space Devs Launch Library, NASA Exoplanet Archive, OpenStreetMap.

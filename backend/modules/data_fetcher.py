"""
Data acquisition — geocoding via Nominatim, climate via Open-Meteo.
Results are cached in memory for the server session.
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from functools import lru_cache

# ── Geocoding ─────────────────────────────────────────────────────
def geocode_city(city_name: str):
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": city_name, "format": "json", "limit": 1},
            headers={"User-Agent": "eco-climate-intel/1.0"},
            timeout=10,
        )
        data = r.json()
        if not data:
            return None, None, None
        item = data[0]
        display = item.get("display_name", "").split(",")[0].strip()
        return round(float(item["lat"]), 4), round(float(item["lon"]), 4), display
    except Exception:
        return None, None, None


# ── Climate data ──────────────────────────────────────────────────
@lru_cache(maxsize=32)
def fetch_climate_data(lat: float, lon: float, years: int = 3):
    end_date   = datetime.now() - timedelta(days=5)
    start_date = end_date - timedelta(days=365 * years)

    try:
        resp = requests.get(
            "https://archive-api.open-meteo.com/v1/archive",
            params={
                "latitude":  lat,
                "longitude": lon,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date":   end_date.strftime("%Y-%m-%d"),
                "daily": [
                    "temperature_2m_max", "temperature_2m_min",
                    "temperature_2m_mean", "precipitation_sum",
                    "windspeed_10m_max", "shortwave_radiation_sum",
                ],
                "timezone": "auto",
                "wind_speed_unit": "kmh",
            },
            timeout=30,
        )
        resp.raise_for_status()
        daily = resp.json().get("daily", {})
    except Exception:
        return None

    if not daily or "time" not in daily:
        return None

    df = pd.DataFrame({
        "time": pd.to_datetime(daily["time"]),
        "tmax": daily.get("temperature_2m_max"),
        "tmin": daily.get("temperature_2m_min"),
        "tavg": daily.get("temperature_2m_mean"),
        "prcp": daily.get("precipitation_sum"),
        "wspd": daily.get("windspeed_10m_max"),
        "tsun": daily.get("shortwave_radiation_sum"),
    }).set_index("time")

    if len(df) < 90:
        return None

    if df["tavg"].isna().all():
        df["tavg"] = (df["tmax"] + df["tmin"]) / 2

    df = df.interpolate(method="linear", limit=14).ffill().bfill()
    df["month"] = df.index.month
    df["year"]  = df.index.year
    df["doy"]   = df.index.dayofyear
    return df


def latest_conditions(df) -> dict:
    recent = df.tail(7)
    return {
        "avg_temp":   round(recent["tavg"].mean(), 1),
        "max_temp":   round(recent["tmax"].max(), 1),
        "min_temp":   round(recent["tmin"].min(), 1),
        "total_prcp": round(recent["prcp"].sum(), 1),
        "avg_wspd":   round(recent["wspd"].mean(), 1) if "wspd" in df.columns else 0.0,
    }

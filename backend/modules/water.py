"""
Water Resources Module
"""
import numpy as np
import pandas as pd


def _spi(series: pd.Series, scale=3) -> pd.Series:
    rolling = series.rolling(scale).sum()
    return ((rolling - rolling.mean()) / (rolling.std() + 1e-9)).clip(-3, 3)


def _drought_label(spi: float):
    if spi >= 2:    return "EXTREMELY WET",   "#1e40af"
    if spi >= 1:    return "MODERATELY WET",  "#3b82f6"
    if spi >= -0.5: return "NEAR NORMAL",     "#22c55e"
    if spi >= -1:   return "MILD DROUGHT",    "#f59e0b"
    if spi >= -1.5: return "MODERATE DROUGHT","#f97316"
    if spi >= -2:   return "SEVERE DROUGHT",  "#ef4444"
    return "EXTREME DROUGHT", "#7f1d1d"


def compute_water(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    monthly = df.groupby(["year","month"])["prcp"].sum().reset_index()
    monthly["label"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2)
    monthly["spi"]   = _spi(monthly["prcp"])

    spi_val     = round(float(monthly["spi"].dropna().iloc[-1]), 2)
    d_label, d_color = _drought_label(spi_val)
    avg_rain    = round(monthly["prcp"].mean(), 1)
    total_rain  = round(float(df["prcp"].sum()), 0)
    flood_months= int((monthly["prcp"] > 200).sum())
    flood_risk  = "HIGH" if flood_months > 6 else "MODERATE" if flood_months > 2 else "LOW"
    flood_color = {"HIGH":"#ef4444","MODERATE":"#f59e0b","LOW":"#22c55e"}[flood_risk]

    season_map  = {12:"Winter",1:"Winter",2:"Winter",3:"Pre-Monsoon",4:"Pre-Monsoon",5:"Pre-Monsoon",
                   6:"Monsoon",7:"Monsoon",8:"Monsoon",9:"Monsoon",10:"Post-Monsoon",11:"Post-Monsoon"}
    df2 = df.copy(); df2["season"] = df2["month"].map(season_map)
    seasonal = df2.groupby("season")["prcp"].sum().reset_index()

    return {
        "module": "water", "city": city,
        "kpis": [
            {"label":"AVG MONTHLY RAIN",   "value":f"{avg_rain}",     "unit":" mm",    "color":"#3b82f6"},
            {"label":"DROUGHT INDEX (SPI)","value":f"{spi_val:+.2f}", "unit":"",       "color":d_color},
            {"label":"FLOOD RISK MONTHS",  "value":f"{flood_months}", "unit":" months","color":flood_color},
            {"label":"TOTAL RAIN (3YR)",   "value":f"{int(total_rain)}","unit":" mm",  "color":"#0369a1"},
        ],
        "risk": {"drought_label":d_label,"drought_color":d_color,"flood_risk":flood_risk,"flood_color":flood_color,"flood_months":flood_months,"spi":spi_val},
        "charts": {
            "monthly_rain": {"labels":monthly["label"].tolist(),"prcp":[round(v,1) for v in monthly["prcp"].tolist()],"mean":avg_rain},
            "spi":          {"labels":monthly["label"].dropna().tolist(),"values":[round(v,2) for v in monthly["spi"].dropna().tolist()]} if not low_bw else None,
            "seasonal_pie": {"labels":seasonal["season"].tolist(),"values":[round(v,0) for v in seasonal["prcp"].tolist()]} if not low_bw else None,
        },
    }

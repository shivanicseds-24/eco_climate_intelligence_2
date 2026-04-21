import numpy as np
import pandas as pd


def _count_events(series: pd.Series, condition, min_consecutive=3) -> int:
    count = 0; streak = 0
    for v in condition:
        streak = streak + 1 if v else 0
        if streak == min_consecutive:
            count += 1
    return count


def compute_disaster(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    hw_days   = int((df["tmax"] >= 40).sum())
    cw_days   = int((df["tmin"] <= 10).sum())
    storm_days= int((df["wspd"] >= 62).sum()) if "wspd" in df.columns else 0
    hw_events = _count_events(df["tmax"], df["tmax"] >= 40)
    cw_events = _count_events(df["tmin"], df["tmin"] <= 10)

    score = hw_events * 3 + cw_events * 2 + storm_days
    risk  = "HIGH" if score >= 10 else "MODERATE" if score >= 5 else "LOW"
    rcolor= {"HIGH":"#ef4444","MODERATE":"#f59e0b","LOW":"#22c55e"}[risk]

    # daily chart data (sampled weekly)
    weekly = df["tavg"].resample("W").mean().reset_index()
    weekly.columns = ["date","tavg"]

    monthly = df.groupby(["year","month"]).agg(tmax=("tmax","mean"),tmin=("tmin","mean")).reset_index()
    monthly["label"] = monthly["year"].astype(str)+"-"+monthly["month"].astype(str).str.zfill(2)

    alerts = []
    if hw_days > 30:  alerts.append({"type":"HEAT ALERT",  "msg":f"{hw_days} days exceeded 40°C. Enforce heat action plans.","color":"#ef4444"})
    if cw_days > 30:  alerts.append({"type":"COLD ALERT",  "msg":f"{cw_days} cold days recorded. Shelter support needed.","color":"#6366f1"})
    if storm_days>10: alerts.append({"type":"STORM ALERT", "msg":f"{storm_days} extreme wind event days. Inspect infrastructure.","color":"#f97316"})
    if not alerts:    alerts.append({"type":"ALL CLEAR",   "msg":"Extreme weather within historically normal ranges.","color":"#22c55e"})

    return {
        "module":"disaster","city":city,
        "kpis":[
            {"label":"HEAT WAVE DAYS", "value":f"{hw_days}",  "unit":" days","color":"#ef4444"},
            {"label":"COLD WAVE DAYS", "value":f"{cw_days}",  "unit":" days","color":"#6366f1"},
            {"label":"STORM DAYS",     "value":f"{storm_days}","unit":" days","color":"#f97316"},
            {"label":"RISK LEVEL",     "value":risk,           "unit":"",     "color":rcolor},
        ],
        "risk":{"level":risk,"color":rcolor,"score":score,"hw_events":hw_events,"cw_events":cw_events},
        "alerts":alerts,
        "charts":{
            "temp_extremes":{"labels":monthly["label"].tolist(),"tmax":[round(v,1) for v in monthly["tmax"].tolist()],"tmin":[round(v,1) for v in monthly["tmin"].tolist()]},
            "weekly_temp":  {"labels":[d.strftime("%b %d %Y") for d in weekly["date"]],"values":[round(v,1) for v in weekly["tavg"].tolist()]} if not low_bw else None,
        },
        "map_data":{"lat":None,"lon":None,"risk":risk,"color":rcolor},
    }

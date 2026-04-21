import numpy as np
import pandas as pd

# ══════════════════════════════════════════════════════════════════
# ENERGY INTELLIGENCE
# ══════════════════════════════════════════════════════════════════
BASE_TEMP = 18.0

def compute_energy(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    hdd  = float(np.maximum(0, BASE_TEMP - df["tavg"]).sum())
    cdd  = float(np.maximum(0, df["tavg"] - BASE_TEMP).sum())
    peak = int(((df["tmax"] >= 35) | (df["tmin"] <= 8)).sum())

    norm  = min(100, (cdd/1500 + hdd/2000)*40 + peak/300*20)
    grid  = "HIGH" if norm>=65 else "MODERATE" if norm>=35 else "LOW"
    gcol  = {"HIGH":"#ef4444","MODERATE":"#f59e0b","LOW":"#22c55e"}[grid]

    avg_temp = df["tavg"].mean()
    avg_rain = df["prcp"].mean()
    solar    = "HIGH ☀️" if avg_temp>22 and avg_rain<3 else "MODERATE 🌤️" if avg_temp>15 else "LOW 🌧️"
    avg_wspd = df["wspd"].mean() if "wspd" in df.columns else 0
    wind     = "HIGH 🌬️" if avg_wspd>20 else "MODERATE 💨" if avg_wspd>10 else "LOW 🌫️"

    monthly = df.groupby(["year","month"])["tavg"].mean().reset_index()
    monthly["label"] = monthly["year"].astype(str)+"-"+monthly["month"].astype(str).str.zfill(2)
    monthly["hdd"]   = np.maximum(0, BASE_TEMP - monthly["tavg"])
    monthly["cdd"]   = np.maximum(0, monthly["tavg"] - BASE_TEMP)

    return {
        "module":"energy","city":city,
        "kpis":[
            {"label":f"HDD (BASE {BASE_TEMP}°C)","value":f"{int(hdd):,}","unit":" HDD","color":"#3b82f6"},
            {"label":f"CDD (BASE {BASE_TEMP}°C)","value":f"{int(cdd):,}","unit":" CDD","color":"#ef4444"},
            {"label":"PEAK DEMAND DAYS",          "value":f"{peak}",     "unit":" days","color":"#f59e0b"},
            {"label":"GRID STRESS",               "value":grid,          "unit":"",     "color":gcol},
        ],
        "grid":{"label":grid,"color":gcol,"score":round(norm,1)},
        "renewables":{"solar":solar,"wind":wind,"avg_temp":round(avg_temp,1),"avg_wspd":round(avg_wspd,1)},
        "charts":{
            "hdd_cdd":{"labels":monthly["label"].tolist(),"hdd":[round(v,1) for v in monthly["hdd"].tolist()],"cdd":[round(v,1) for v in monthly["cdd"].tolist()]},
        },
    }



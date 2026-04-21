import numpy as np
import pandas as pd

SOWING = {
    "kharif": {"months": [6,7,8], "crops": ["Rice","Maize","Cotton","Soybean","Groundnut"], "season": "Kharif (Jun–Aug)"},
    "rabi":   {"months": [10,11,12], "crops": ["Wheat","Chickpea","Lentil","Sunflower"], "season": "Rabi (Oct–Dec)"},
    "zaid":   {"months": [2,3,4,5], "crops": ["Sunflower","Maize","Groundnut"], "season": "Zaid (Feb–May)"},
}

CROPS = {"Rice":10,"Wheat":0,"Maize":10,"Cotton":15,"Soybean":10,"Sugarcane":15,"Sunflower":6,"Groundnut":14,"Chickpea":0,"Lentil":0}


def compute_agriculture(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    avg_temp_7d = round(df["tavg"].tail(7).mean(), 1)
    max_temp_7d = round(df["tmax"].tail(7).max(), 1)

    # GDD base 10°C
    gdd_daily = np.maximum(0, (df["tmax"] + df["tmin"]) / 2 - 10)
    this_year = df[df["year"] == df["year"].max()]
    gdd_ytd   = round(float(np.maximum(0, (this_year["tmax"] + this_year["tmin"]) / 2 - 10).sum()), 0)

    frost_days  = int((df["tmin"] < 0).sum())
    total_rain  = round(float(df["prcp"].sum()), 0)
    frost_risk  = "HIGH" if avg_temp_7d < 5 else "LOW"

    # Sowing recommendation
    month = df.index[-1].month
    rec = next((v for v in SOWING.values() if month in v["months"]), SOWING["zaid"])

    # Monthly chart data
    monthly = df.groupby(["year","month"]).agg(
        tmax=("tmax","mean"), tmin=("tmin","mean"), tavg=("tavg","mean"), prcp=("prcp","sum")
    ).reset_index()
    monthly["label"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2)

    # GDD cumulative
    this_y = df[df["year"] == df["year"].max()].copy()
    this_y["gdd"] = np.maximum(0, (this_y["tmax"] + this_y["tmin"]) / 2 - 10)
    this_y["gdd_cum"] = this_y["gdd"].cumsum()

    # Crop suitability
    crop_table = []
    for crop, base in CROPS.items():
        gdd_week = max(0, avg_temp_7d - base) * 7
        status   = "OPTIMAL" if gdd_week > 30 else "SUBOPTIMAL" if gdd_week > 0 else "TOO COLD"
        crop_table.append({"crop": crop, "base": base, "gdd_week": round(gdd_week,1), "status": status})

    return {
        "module": "agriculture",
        "city":   city,
        "kpis": [
            {"label": "CURRENT AVG TEMP",    "value": f"{avg_temp_7d}", "unit": "°C",  "color": "#f97316"},
            {"label": "GROWING DEGREE DAYS", "value": f"{int(gdd_ytd)}","unit": " GDD","color": "#22c55e"},
            {"label": "TOTAL RAINFALL (3YR)","value": f"{int(total_rain)}","unit":" mm","color": "#3b82f6"},
            {"label": "FROST RISK DAYS",     "value": f"{frost_days}",  "unit": " days","color": "#6366f1"},
        ],
        "sowing": {
            "season": rec["season"],
            "crops":  rec["crops"],
            "frost_risk": frost_risk,
            "avg_temp": avg_temp_7d,
        },
        "charts": {
            "monthly_temp": {
                "labels": monthly["label"].tolist(),
                "tmax":   [round(v,1) for v in monthly["tmax"].tolist()],
                "tavg":   [round(v,1) for v in monthly["tavg"].tolist()],
                "tmin":   [round(v,1) for v in monthly["tmin"].tolist()],
            },
            "monthly_rain": {
                "labels": monthly["label"].tolist(),
                "prcp":   [round(v,1) for v in monthly["prcp"].tolist()],
            },
            "gdd_cumulative": {
                "labels": [d.strftime("%b %d") for d in this_y.index],
                "values": [round(v,1) for v in this_y["gdd_cum"].tolist()],
            } if not low_bw else None,
        },
        "crop_table": crop_table if not low_bw else [],
    }

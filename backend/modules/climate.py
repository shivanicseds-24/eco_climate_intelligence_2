import numpy as np
import pandas as pd
from scipy import stats

# ══════════════════════════════════════════════════════════════════
# CLIMATE RESEARCH
# ══════════════════════════════════════════════════════════════════
def compute_climate(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    annual = df.groupby("year").agg(tavg=("tavg","mean"),tmax=("tmax","mean"),tmin=("tmin","mean"),prcp=("prcp","sum")).reset_index()

    x = np.arange(len(annual))
    slope, intercept, r, p, _ = stats.linregress(x, annual["tavg"].values)
    slope_decade = round(slope * 10, 3)
    r2 = round(r**2, 3)
    trend_vals   = (slope * x + intercept).tolist()

    # Monthly anomaly
    monthly = df.groupby(["year","month"])["tavg"].mean().reset_index()
    ref     = monthly.groupby("month")["tavg"].mean()
    monthly["anomaly"] = monthly.apply(lambda row: round(row["tavg"] - ref.loc[row["month"]], 2), axis=1)
    monthly["label"]   = monthly["year"].astype(str)+"-"+monthly["month"].astype(str).str.zfill(2)

    latest_anomaly = round(float(monthly["anomaly"].iloc[-1]), 2)
    warm_months    = int((monthly["anomaly"] > 0.5).sum())

    trend_color = "#ef4444" if slope_decade > 0.1 else "#f59e0b" if slope_decade > 0 else "#22c55e"

    return {
        "module":"climate","city":city,
        "kpis":[
            {"label":"WARMING RATE",   "value":f"{slope_decade:+.3f}","unit":"°C/decade","color":trend_color},
            {"label":"TEMP ANOMALY",   "value":f"{latest_anomaly:+.2f}","unit":"°C",     "color":"#f97316"},
            {"label":"WARM MONTHS",    "value":f"{warm_months}",        "unit":"",        "color":"#ef4444"},
            {"label":"TREND R²",       "value":f"{r2}",                 "unit":"",        "color":"#3b82f6"},
        ],
        "trend":{"slope_decade":slope_decade,"r2":r2,"p_value":round(p,4),"significant":p<0.05,"color":trend_color},
        "interpretation": (
            f"Over {df['year'].nunique()} years, {city} shows a warming trend of {slope_decade:+.3f}°C/decade "
            f"(R²={r2}, p={p:.3f}). "
            + ("Statistically significant at 95% confidence." if p < 0.05 else "Not yet statistically significant — longer record needed.")
        ),
        "charts":{
            "annual_temp":{"labels":annual["year"].tolist(),"tavg":[round(v,2) for v in annual["tavg"].tolist()],"tmax":[round(v,2) for v in annual["tmax"].tolist()],"tmin":[round(v,2) for v in annual["tmin"].tolist()],"trend":trend_vals},
            "anomaly":    {"labels":monthly["label"].tolist(),"values":monthly["anomaly"].tolist()} if not low_bw else None,
            "annual_rain":{"labels":annual["year"].tolist(),"values":[round(v,0) for v in annual["prcp"].tolist()]} if not low_bw else None,
        },
    }

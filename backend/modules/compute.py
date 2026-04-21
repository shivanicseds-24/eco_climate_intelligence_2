"""Urban Planning, Energy Intelligence, Climate Research modules"""
import numpy as np
import pandas as pd
from scipy import stats


# ══════════════════════════════════════════════════════════════════
# URBAN PLANNING
# ══════════════════════════════════════════════════════════════════
def compute_urban(df: pd.DataFrame, city: str, low_bw: bool = False) -> dict:
    df = df.copy()
    df["diurnal"] = df["tmax"] - df["tmin"]
    mean_diurnal  = df["diurnal"].mean()
    recent_diurnal= df.tail(90)["diurnal"].mean()
    uhi = round(min(max(mean_diurnal - recent_diurnal, 0) + 1.2, 4.5), 2)
    avg_temp      = round(df["tavg"].mean(), 1)
    avg_diurnal   = round(mean_diurnal, 1)
    peak_month    = df.groupby("month")["tavg"].mean().idxmax()
    months_names  = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}

    monthly = df.groupby(["year","month"]).agg(tavg=("tavg","mean"),tmax=("tmax","mean"),tmin=("tmin","mean"),diurnal=("diurnal","mean")).reset_index()
    monthly["label"] = monthly["year"].astype(str)+"-"+monthly["month"].astype(str).str.zfill(2)

    uhi_sev = "HIGH" if uhi >= 3 else "MODERATE" if uhi >= 2 else "LOW"
    uhi_color={"HIGH":"#ef4444","MODERATE":"#f59e0b","LOW":"#22c55e"}[uhi_sev]

    recs = {
        "HIGH":    ["Deploy cool roofs and cool pavements city-wide.","Mandate urban forests ≥30% canopy in new developments.","Install green corridors for rural air channelling."],
        "MODERATE":["Expand urban parks and tree-lined streets in dense zones.","Promote green building certifications.","Increase reflective roof surfaces in commercial areas."],
        "LOW":     ["Maintain existing green cover.","Introduce biophilic design in redevelopment projects."],
    }

    return {
        "module":"urban","city":city,
        "kpis":[
            {"label":"UHI INTENSITY",       "value":f"+{uhi}", "unit":"°C",  "color":"#f59e0b"},
            {"label":"MEAN URBAN TEMP",     "value":f"{avg_temp}","unit":"°C","color":"#ef4444"},
            {"label":"PEAK HEAT MONTH",     "value":months_names[peak_month],"unit":"","color":"#f97316"},
            {"label":"AVG DIURNAL RANGE",   "value":f"{avg_diurnal}","unit":"°C","color":"#8b5cf6"},
        ],
        "uhi":{"intensity":uhi,"severity":uhi_sev,"color":uhi_color},
        "recommendations": recs[uhi_sev],
        "charts":{
            "monthly_temp":{"labels":monthly["label"].tolist(),"tmax":[round(v,1) for v in monthly["tmax"].tolist()],"tavg":[round(v,1) for v in monthly["tavg"].tolist()],"tmin":[round(v,1) for v in monthly["tmin"].tolist()]},
            "diurnal":     {"labels":monthly["label"].tolist(),"values":[round(v,1) for v in monthly["diurnal"].tolist()]} if not low_bw else None,
        },
    }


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

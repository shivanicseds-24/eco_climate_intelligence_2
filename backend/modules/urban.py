import numpy as np
import pandas as pd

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



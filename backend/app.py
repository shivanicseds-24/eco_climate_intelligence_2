"""
ECO-CLIMATE INTELLIGENCE — FastAPI Backend
Serves all climate computation endpoints and static frontend.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json, hashlib, os, uvicorn
from pathlib import Path

from modules.data_fetcher import geocode_city, fetch_climate_data
from modules.agriculture   import compute_agriculture
from modules.water         import compute_water
from modules.disaster      import compute_disaster
from modules.urban         import compute_urban
from modules.energy        import compute_energy
from modules.climate       import compute_climate

# ── App ───────────────────────────────────────────────────────────
app = FastAPI(title="Eco-Climate Intelligence API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
USERS_FILE   = Path(__file__).parent / "users.json"

# ── Auth helpers ──────────────────────────────────────────────────
def _load_users():
    if USERS_FILE.exists():
        return json.loads(USERS_FILE.read_text())
    return {}

def _save_users(u):
    USERS_FILE.write_text(json.dumps(u, indent=2))

def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


# ─────────────────────────────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────────────────────────────
class SignupReq(BaseModel):
    name: str
    email: str
    password: str

class LoginReq(BaseModel):
    email: str
    password: str

class FetchReq(BaseModel):
    city: str

class ModuleReq(BaseModel):
    city: str
    lat: float
    lon: float
    low_bandwidth: bool = False


# ─────────────────────────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────────────────────────
@app.post("/api/auth/signup")
def signup(req: SignupReq):
    users = _load_users()
    if req.email in users:
        raise HTTPException(400, "Account already exists. Please log in.")
    if len(req.password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters.")
    users[req.email] = {"name": req.name, "pw": _hash(req.password)}
    _save_users(users)
    return {"ok": True, "name": req.name}

@app.post("/api/auth/login")
def login(req: LoginReq):
    users = _load_users()
    u = users.get(req.email)
    if not u or u["pw"] != _hash(req.password):
        raise HTTPException(401, "Invalid email or password.")
    return {"ok": True, "name": u["name"]}


# ─────────────────────────────────────────────────────────────────
# CLIMATE DATA ROUTES
# ─────────────────────────────────────────────────────────────────
@app.post("/api/fetch-city")
def fetch_city(req: FetchReq):
    lat, lon, display = geocode_city(req.city)
    if lat is None:
        raise HTTPException(404, "City not found. Try a major city nearby.")
    df = fetch_climate_data(lat, lon)
    if df is None:
        raise HTTPException(404, "No climate data available for this location.")
    # Return summary only (full df stored server-side via cache)
    from modules.data_fetcher import latest_conditions
    cond = latest_conditions(df)
    return {
        "ok": True,
        "city": display,
        "lat": lat,
        "lon": lon,
        "records": len(df),
        "start": df.index[0].strftime("%b %Y"),
        "end":   df.index[-1].strftime("%b %Y"),
        "conditions": cond,
    }

@app.post("/api/module/agriculture")
def mod_agriculture(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_agriculture(df, req.city, req.low_bandwidth)

@app.post("/api/module/water")
def mod_water(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_water(df, req.city, req.low_bandwidth)

@app.post("/api/module/disaster")
def mod_disaster(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_disaster(df, req.city, req.low_bandwidth)

@app.post("/api/module/urban")
def mod_urban(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_urban(df, req.city, req.low_bandwidth)

@app.post("/api/module/energy")
def mod_energy(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_energy(df, req.city, req.low_bandwidth)

@app.post("/api/module/climate")
def mod_climate(req: ModuleReq):
    df = fetch_climate_data(req.lat, req.lon)
    if df is None:
        raise HTTPException(404, "No data")
    return compute_climate(df, req.city, req.low_bandwidth)


# ─────────────────────────────────────────────────────────────────
# SERVE FRONTEND
# ─────────────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

@app.get("/")
@app.get("/{path:path}")
def serve_frontend(path: str = ""):
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"error": "Frontend not found"}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

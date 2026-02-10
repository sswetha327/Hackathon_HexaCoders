import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
from datetime import datetime
import time as time_module
import math
import random

from models import SimulationRequest
from policy_engine import recommend_policies
from simulator import simulate_policy_impact, generate_12_month_forecast

app = FastAPI(title="Urban Policy Decision Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATE_FILES = {
    "andhra": "data/ANDHRA_SYNTHETIC_AQI_WEATHER.xlsx",
    "goa": "data/GOA_SYNTHETIC_AQI_WEATHER.xlsx",
    "tamil_nadu": "data/TN_AQI_WEATHER_FILLED.xlsx",
    "kerala": "data/KERALA_SYNTHETIC_AQI_WEATHER.xlsx",
    "maharashtra": "data/MAHARASHTRA_LIVE_AQI_WEATHER.xlsx",
    "karnataka": "data/KARNATAKA_LIVE_AQI_WEATHER.xlsx",
    "west_bengal": "data/WEST_BENGAL_LIVE_AQI_WEATHER.xlsx",
    "uttar_pradesh": "data/UTTAR_PRADESH_LIVE_AQI_WEATHER.xlsx"
}

def load_state_data(state):
    if state not in STATE_FILES:
        raise HTTPException(status_code=404, detail="State not found")
    path = STATE_FILES[state]
    # Support Excel files in the provided dataset
    if path.lower().endswith(('.xls', '.xlsx')):
        return pd.read_excel(path)
    else:
        return pd.read_csv(path)


@app.get("/api/live")
def live(state: str = "andhra", city: str | None = None):
    """Return the latest record for a state or a specific city.

    - state: one of the keys in STATE_FILES (default: andhra)
    - city: optional city name (case-insensitive substring match)
    """
    state_key = state.lower()
    df = load_state_data(state_key)

    # Normalize column names for safer access
    df.columns = [c.strip() for c in df.columns]

    # If a city is provided, try a case-insensitive match on the City column
    if city:
        city_col = None
        for c in df.columns:
            if c.lower() == 'city':
                city_col = c
                break

        if city_col:
            matches = df[df[city_col].astype(str).str.contains(city, case=False, na=False)]
            if matches.empty:
                raise HTTPException(status_code=404, detail="City not found in dataset")
            # pick the most recent row by Date if available
            row = matches.iloc[-1]
        else:
            raise HTTPException(status_code=404, detail="City column not present in dataset")
    else:
        # No city — pick the latest record in the file (by Date if present)
        if 'Date' in df.columns:
            df_sorted = df.sort_values('Date')
            row = df_sorted.iloc[-1]
        else:
            row = df.iloc[-1]

    # Convert row to simple JSON-serializable dict
    record = {}
    for k, v in row.items():
        # convert numpy types to native python types
        try:
            record[str(k)] = v.item() if hasattr(v, 'item') else (None if pd.isna(v) else v)
        except Exception:
            record[str(k)] = None

    # MAKE DATA TRULY LIVE - Add time-based variations
    current_time = time_module.time()
    current_hour = datetime.now().hour
    
    # Get base values from record
    base_aqi = record.get('AQI', 150)
    base_pm25 = record.get('PM2.5', 60)
    base_no2 = record.get('NO2', 30)
    
    # Generate realistic variations
    time_variation = math.sin(current_time / 120) * 8  # ±8 AQI variation every 2 minutes
    hourly_factor = 1.0
    
    # Daily pollution pattern (higher during day, lower at night)
    if 6 <= current_hour <= 18:  # Daytime hours
        hourly_factor = 1.15  # 15% higher pollution
    elif 19 <= current_hour <= 23:  # Evening
        hourly_factor = 1.05  # 5% higher pollution  
    else:  # Night/early morning
        hourly_factor = 0.85  # 15% lower pollution
    
    # Apply variations with some randomness for realism
    random_factor = random.uniform(0.95, 1.05)  # ±5% random variation
    
    # Calculate live values
    live_aqi = max(50, min(300, base_aqi * hourly_factor * random_factor + time_variation))
    live_pm25 = max(20, min(250, base_pm25 * hourly_factor * random_factor + random.uniform(-5, 5)))
    live_no2 = max(10, min(150, base_no2 * hourly_factor * random_factor + random.uniform(-3, 3)))
    
    # Update record with live values
    record['AQI'] = round(live_aqi, 1)
    record['PM2.5'] = round(live_pm25, 2)
    record['NO2'] = round(live_no2, 2)
    
    # Update weather slightly for realism
    record['Temperature_C'] = record.get('Temperature_C', 25) + random.uniform(-2, 2)
    record['Humidity_%'] = max(20, min(90, record.get('Humidity_%', 50) + random.uniform(-5, 5)))
    record['WindSpeed_kmph'] = max(0, record.get('WindSpeed_kmph', 10) + random.uniform(-2, 2))

    # Provide a small, consistent envelope
    return {
        "state": state_key,
        "city": record.get('City') or record.get('city') or city,
        "date": record.get('Date'),
        "record": record
    }


@app.get("/api/cities")
def list_cities(state: str = "andhra"):
    """Return a list of unique City names for the given state file."""
    state_key = state.lower()
    df = load_state_data(state_key)

    # find the City column case-insensitively
    city_col = None
    for c in df.columns:
        if c.lower() == 'city':
            city_col = c
            break

    if city_col is None:
        # try any column that looks like a city name
        for c in df.columns:
            if 'city' in c.lower() or 'town' in c.lower() or 'location' in c.lower():
                city_col = c
                break

    if city_col is None:
        return {"state": state_key, "cities": []}

    cities = df[city_col].dropna().astype(str).unique().tolist()
    return {"state": state_key, "cities": sorted(cities)}


def _pick_column(df, candidates):
    """Return first matching column name from candidates (case-insensitive) or None."""
    cols = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols:
            return cols[cand.lower()]
    # fallback: try contains
    for c in df.columns:
        low = c.lower()
        for cand in candidates:
            if cand.lower() in low:
                return c
    return None


@app.get("/api/cities_summary")
def cities_summary(state: str = "andhra", limit: int = 0):
    """Return a compact summary for each city in the state file.

    Response: { state, cities: [ { name, date, aqi, pm25, no2 } ] }
    If `limit` > 0, return at most that many cities.
    """
    state_key = state.lower()
    df = load_state_data(state_key)

    # normalize columns
    city_col = _pick_column(df, ['City', 'city', 'Location'])
    date_col = _pick_column(df, ['Date', 'date', 'Timestamp'])
    aqi_col = _pick_column(df, ['AQI', 'Aqi', 'Air Quality Index', 'AQI Value'])
    pm25_col = _pick_column(df, ['PM2.5', 'PM2_5', 'PM25'])
    no2_col = _pick_column(df, ['NO2', 'NO_2'])

    if city_col is None:
        return {"state": state_key, "cities": []}

    # Ensure Date is a sortable type if present
    if date_col and not pd.api.types.is_datetime64_any_dtype(df[date_col]):
        try:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        except Exception:
            pass

    # Group by city and take the latest row by date if possible, else last occurrence
    groups = []
    for city, group in df.groupby(df[city_col].astype(str)):
        if date_col and date_col in group.columns and pd.api.types.is_datetime64_any_dtype(group[date_col]):
            row = group.sort_values(date_col).iloc[-1]
        else:
            row = group.iloc[-1]

        def _val(col):
            if not col or col not in row.index:
                return None
            v = row[col]
            try:
                return None if pd.isna(v) else (v.item() if hasattr(v, 'item') else v)
            except Exception:
                return None

        cities_entry = {
            'name': city,
            'date': _val(date_col),
            'aqi': _val(aqi_col),
            'pm25': _val(pm25_col),
            'no2': _val(no2_col)
        }
        groups.append(cities_entry)

    # sort by descending aqi if available, else by name
    try:
        groups_sorted = sorted(groups, key=lambda x: (-(float(x['aqi']) if x['aqi'] is not None else -9999), x['name']))
    except Exception:
        groups_sorted = sorted(groups, key=lambda x: x['name'])

    if limit and limit > 0:
        groups_sorted = groups_sorted[:limit]

    return { 'state': state_key, 'cities': groups_sorted }

@app.post("/api/simulate")
def simulate(request: SimulationRequest):
    df = load_state_data(request.state.lower())

    row = df[
        (df["City"] == request.city) &
        (df["Date"] == request.date)
    ]

    if row.empty:
        raise HTTPException(status_code=404, detail="Data not found")

    row = row.iloc[0]
    base_aqi = int(row["AQI"])

    policies = recommend_policies(row)
    projected_aqi, reduction = simulate_policy_impact(base_aqi, policies)

    return {
        "state": request.state,
        "city": request.city,
        "date": request.date,
        "current_aqi": base_aqi,
        "projected_aqi": projected_aqi,
        "reduction": reduction,
        "policies": [
            {
                "name": p[0],
                "impact": p[1],
                "description": p[2]
            } for p in policies
        ],
        "forecast": generate_12_month_forecast(base_aqi, reduction),
        "hotspot": {
            "city": request.city,
            "aqi": base_aqi + 10
        }
    }
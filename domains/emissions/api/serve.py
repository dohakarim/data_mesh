"""
Emissions Domain API
Serves gas emissions data via REST endpoints
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import pandas as pd
import json
from datetime import datetime
from typing import Optional

# Initialize FastAPI app
app = FastAPI(
    title="Emissions Domain API",
    description="Gas emissions data service (CEEDS Data Mesh)",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load data
DOMAIN_PATH = Path(__file__).parent.parent
DATA_FILE = DOMAIN_PATH / "data" / "processed" / "emissions_data_product.csv"

def load_data():
    """Charger les données depuis le CSV"""
    try:
        df = pd.read_csv(DATA_FILE)
        print(f"✅ Loaded {len(df)} rows with columns: {df.columns.tolist()}")
        return df
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file not found: {DATA_FILE}")

df_emissions = load_data()


# ==================== ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Emissions API",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/metadata")
async def get_metadata():
    """Get data product metadata"""
    return {
        "id": "emissions_data_product",
        "name": "Gas Emissions by Source and Sector",
        "domain": "emissions",
        "owner": "Environmental Monitoring Team",
        "version": "1.0.0",
        "records": len(df_emissions),
        "columns": list(df_emissions.columns),
        "year_range": [int(df_emissions['year'].min()), int(df_emissions['year'].max())],
        "pollutants": df_emissions['airpol'].unique().tolist() if 'airpol' in df_emissions.columns else [],
        "countries": df_emissions['country'].unique().tolist() if 'country' in df_emissions.columns else [],
        "last_updated": datetime.now().isoformat()
    }


@app.get("/data/latest")
async def get_latest_data(
    country: Optional[str] = Query(None, description="Filter by country code"),
    pollutant: Optional[str] = Query(None, description="Filter by pollutant (CO2, CH4, N2O, etc.)")
):
    """Fetch most recent year's data"""
    latest_year = int(df_emissions['year'].max())
    filtered = df_emissions[df_emissions['year'] == latest_year]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if pollutant and 'airpol' in filtered.columns:
        filtered = filtered[filtered['airpol'] == pollutant]
    
    if filtered.empty:
        raise HTTPException(status_code=404, detail="No data found for given filters")
    
    data_list = json.loads(filtered.to_json(orient='records'))
    
    return {
        "year": latest_year,
        "data": data_list,
        "count": int(len(filtered))
    }


@app.get("/data/range")
async def get_data_range(
    start_year: int = Query(..., ge=1990, le=2030),
    end_year: int = Query(..., ge=1990, le=2030),
    country: Optional[str] = Query(None),
    pollutant: Optional[str] = Query(None)
):
    """Fetch data for specific year range"""
    if start_year > end_year:
        raise HTTPException(status_code=400, detail="start_year must be <= end_year")
    
    filtered = df_emissions[
        (df_emissions['year'] >= start_year) & 
        (df_emissions['year'] <= end_year)
    ]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if pollutant and 'airpol' in filtered.columns:
        filtered = filtered[filtered['airpol'] == pollutant]
    
    if filtered.empty:
        raise HTTPException(status_code=404, detail="No data found for given filters")
    
    data_list = json.loads(filtered.to_json(orient='records'))
    
    return {
        "period": f"{start_year}-{end_year}",
        "count": int(len(filtered)),
        "data": data_list
    }


@app.get("/data/by-pollutant")
async def get_data_by_pollutant(year: int = Query(None, ge=2010, le=2030)):
    """Get aggregated emissions by pollutant type"""
    # Use latest year if not specified
    if year is None:
        year = int(df_emissions['year'].max())
    
    year_data = df_emissions[df_emissions['year'] == year]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail=f"No data for year {year}")
    
    if 'airpol' not in year_data.columns:
        raise HTTPException(status_code=400, detail="Pollutant column not available")
    
    by_pollutant = year_data.groupby('airpol')['value'].sum().sort_values(ascending=False)
    
    return {
        "year": int(year),
        "by_pollutant": {k: float(v) for k, v in by_pollutant.to_dict().items()},
        "total": float(by_pollutant.sum()),
        "main_pollutants": {k: float(v) for k, v in by_pollutant.head(3).to_dict().items()}
    }


@app.get("/data/by-country")
async def get_data_by_country(
    year: int = Query(None, ge=2010, le=2030),
    pollutant: Optional[str] = Query(None)
):
    """Get emissions by country"""
    # Use latest year if not specified
    if year is None:
        year = int(df_emissions['year'].max())
    
    year_data = df_emissions[df_emissions['year'] == year]
    
    if pollutant and 'airpol' in year_data.columns:
        year_data = year_data[year_data['airpol'] == pollutant]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail="No data found")
    
    by_country = year_data.groupby('country')['value'].sum().sort_values(ascending=False)
    
    return {
        "year": int(year),
        "pollutant": pollutant if pollutant else "All",
        "by_country": {k: float(v) for k, v in by_country.to_dict().items()},
        "total": float(by_country.sum()),
        "top_emitters": {k: float(v) for k, v in by_country.head(5).to_dict().items()}
    }


@app.get("/data/pollution-trends")
async def get_pollution_trends(pollutant: str = Query("CO2")):
    """Get pollution trends over time for specific pollutant"""
    if 'airpol' not in df_emissions.columns:
        raise HTTPException(status_code=400, detail="Pollutant column not available")
    
    pollutant_data = df_emissions[df_emissions['airpol'] == pollutant]
    
    if pollutant_data.empty:
        raise HTTPException(status_code=404, detail=f"No data for pollutant {pollutant}")
    
    trends = pollutant_data.groupby('year')['value'].sum()
    
    # Calculate trend
    if len(trends) >= 2:
        first_val = trends.iloc[0]
        last_val = trends.iloc[-1]
        trend_pct = ((last_val - first_val) / first_val) * 100
    else:
        trend_pct = 0
    
    return {
        "pollutant": pollutant,
        "trend_data": trends.to_dict(),
        "first_year": int(trends.index[0]),
        "last_year": int(trends.index[-1]),
        "change_percent": trend_pct
    }


@app.post("/validate")
async def validate_data(data: dict):
    """Validate incoming data against schema"""
    required_cols = ['country', 'year', 'value', 'airpol']
    missing = [col for col in required_cols if col not in data.keys()]
    
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {missing}")
    
    valid_pollutants = ['CO2', 'CH4', 'N2O', 'HFCs', 'PFCs', 'SF6']
    if data['airpol'] not in valid_pollutants:
        raise HTTPException(status_code=400, detail=f"Pollutant must be one of {valid_pollutants}")
    
    return {
        "status": "valid",
        "message": "Data passed validation",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/stats/summary")
async def get_summary_stats():
    """Get summary statistics"""
    return {
        "total_records": len(df_emissions),
        "year_min": int(df_emissions['year'].min()),
        "year_max": int(df_emissions['year'].max()),
        "value_min": float(df_emissions['value'].min()),
        "value_max": float(df_emissions['value'].max()),
        "value_mean": float(df_emissions['value'].mean()),
        "countries_count": df_emissions['country'].nunique() if 'country' in df_emissions.columns else 0,
        "pollutants_count": df_emissions['airpol'].nunique() if 'airpol' in df_emissions.columns else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

"""
Consumption Domain API
Serves energy consumption data via REST endpoints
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
    title="Consumption Domain API",
    description="Energy consumption data service (CEEDS Data Mesh)",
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
DATA_FILE = DOMAIN_PATH / "data" / "processed" / "consumption_data_product.csv"

def load_data():
    """Charger les données depuis le CSV"""
    try:
        df = pd.read_csv(DATA_FILE)
        print(f"✅ Loaded {len(df)} rows with columns: {df.columns.tolist()}")
        return df
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file not found: {DATA_FILE}")

df_consumption = load_data()


# ==================== ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Consumption API",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/metadata")
async def get_metadata():
    """Get data product metadata"""
    return {
        "id": "consumption_data_product",
        "name": "Energy Consumption by Sector",
        "domain": "consumption",
        "owner": "Energy Demand Team",
        "version": "1.0.0",
        "records": len(df_consumption),
        "columns": list(df_consumption.columns),
        "year_range": [int(df_consumption['year'].min()), int(df_consumption['year'].max())],
        "sectors": df_consumption['sector'].unique().tolist() if 'sector' in df_consumption.columns else [],
        "countries": df_consumption['country'].unique().tolist() if 'country' in df_consumption.columns else [],
        "last_updated": datetime.now().isoformat()
    }


@app.get("/data/latest")
async def get_latest_data(
    country: Optional[str] = Query(None, description="Filter by country code"),
    sector: Optional[str] = Query(None, description="Filter by sector (Industry, Services, Transport)")
):
    """Fetch most recent year's data"""
    latest_year = int(df_consumption['year'].max())
    filtered = df_consumption[df_consumption['year'] == latest_year]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if sector and 'sector' in filtered.columns:
        filtered = filtered[filtered['sector'] == sector]
    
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
    sector: Optional[str] = Query(None)
):
    """Fetch data for specific year range"""
    if start_year > end_year:
        raise HTTPException(status_code=400, detail="start_year must be <= end_year")
    
    filtered = df_consumption[
        (df_consumption['year'] >= start_year) & 
        (df_consumption['year'] <= end_year)
    ]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if sector and 'sector' in filtered.columns:
        filtered = filtered[filtered['sector'] == sector]
    
    if filtered.empty:
        raise HTTPException(status_code=404, detail="No data found for given filters")
    
    data_list = json.loads(filtered.to_json(orient='records'))
    
    return {
        "period": f"{start_year}-{end_year}",
        "count": int(len(filtered)),
        "data": data_list
    }


@app.get("/data/by-sector")
async def get_data_by_sector(year: int = Query(None, ge=2010, le=2030)):
    """Get aggregated consumption by sector"""
    # Use latest year if not specified
    if year is None:
        year = int(df_consumption['year'].max())
    
    year_data = df_consumption[df_consumption['year'] == year]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail=f"No data for year {year}")
    
    if 'sector' not in year_data.columns:
        raise HTTPException(status_code=400, detail="Sector column not available")
    
    by_sector = year_data.groupby('sector')['value'].sum().sort_values(ascending=False)
    total_val = float(by_sector.sum())
    
    return {
        "year": int(year),
        "by_sector": {k: float(v) for k, v in by_sector.to_dict().items()},
        "total": total_val,
        "breakdown": {sector: {"value": float(val), "pct": float(val/total_val*100)} 
                     for sector, val in by_sector.items()}
    }


@app.get("/data/by-country")
async def get_data_by_country(
    year: int = Query(..., ge=2010, le=2030),
    sector: Optional[str] = Query(None)
):
    """Get consumption by country"""
    year_data = df_consumption[df_consumption['year'] == year]
    
    if sector and 'sector' in year_data.columns:
        year_data = year_data[year_data['sector'] == sector]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail="No data found")
    
    by_country = year_data.groupby('country')['value'].sum().sort_values(ascending=False)
    
    return {
        "year": year,
        "sector": sector if sector else "All",
        "by_country": by_country.to_dict(),
        "total": float(by_country.sum())
    }


@app.get("/data/sector-trends")
async def get_sector_trends():
    """Get consumption trends by sector over time"""
    if 'sector' not in df_consumption.columns:
        raise HTTPException(status_code=400, detail="Sector column not available")
    
    trends = df_consumption.groupby(['year', 'sector'])['value'].sum().unstack(fill_value=0)
    
    return {
        "trends": {
            sector: trends[sector].to_dict() 
            for sector in trends.columns
        }
    }


@app.post("/validate")
async def validate_data(data: dict):
    """Validate incoming data against schema"""
    required_cols = ['country', 'year', 'value', 'sector']
    missing = [col for col in required_cols if col not in data.keys()]
    
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {missing}")
    
    valid_sectors = ['Industry', 'Services', 'Transport']
    if data['sector'] not in valid_sectors:
        raise HTTPException(status_code=400, detail=f"Sector must be one of {valid_sectors}")
    
    return {
        "status": "valid",
        "message": "Data passed validation",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/stats/summary")
async def get_summary_stats():
    """Get summary statistics"""
    return {
        "total_records": int(len(df_consumption)),
        "year_min": int(df_consumption['year'].min()),
        "year_max": int(df_consumption['year'].max()),
        "value_min": float(df_consumption['value'].min()),
        "value_max": float(df_consumption['value'].max()),
        "value_mean": float(df_consumption['value'].mean()),
        "countries_count": int(df_consumption['country'].nunique()) if 'country' in df_consumption.columns else 0,
        "sectors_count": int(df_consumption['sector'].nunique()) if 'sector' in df_consumption.columns else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)

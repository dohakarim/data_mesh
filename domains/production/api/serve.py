"""
Production Domain API
Serves electricity production data via REST endpoints
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import pandas as pd
import json
from datetime import datetime
from typing import List, Optional

# Initialize FastAPI app
app = FastAPI(
    title="Production Domain API",
    description="Electricity production data service (CEEDS Data Mesh)",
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
DATA_FILE = DOMAIN_PATH / "data" / "processed" / "production_data_product.csv"

def load_data():
    """Charger les données depuis le CSV"""
    try:
        df = pd.read_csv(DATA_FILE)
        print(f"✅ Loaded {len(df)} rows with columns: {df.columns.tolist()}")
        return df
    except FileNotFoundError:
        raise FileNotFoundError(f"Data file not found: {DATA_FILE}")

df_production = load_data()


# ==================== ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Production API",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/metadata")
async def get_metadata():
    """Get data product metadata"""
    return {
        "id": "production_data_product",
        "name": "Electricity Production by Source",
        "domain": "production",
        "owner": "Energy Statistics Team",
        "version": "1.0.0",
        "records": len(df_production),
        "columns": list(df_production.columns),
        "year_range": [int(df_production['year'].min()), int(df_production['year'].max())],
        "sources": df_production['siec'].unique().tolist() if 'siec' in df_production.columns else [],
        "countries": df_production['country'].unique().tolist() if 'country' in df_production.columns else [],
        "last_updated": datetime.now().isoformat()
    }


@app.get("/data/latest")
async def get_latest_data(
    country: Optional[str] = Query(None, description="Filter by country code"),
    source: Optional[str] = Query(None, description="Filter by energy source")
):
    """Fetch most recent year's data"""
    latest_year = int(df_production['year'].max())
    filtered = df_production[df_production['year'] == latest_year]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if source and 'siec' in filtered.columns:
        filtered = filtered[filtered['siec'] == source]
    
    if filtered.empty:
        raise HTTPException(status_code=404, detail="No data found for given filters")
    
    # Convert numpy types to Python native types
    data_list = json.loads(filtered.to_json(orient='records'))
    
    return {
        "year": latest_year,
        "data": data_list,
        "count": int(len(filtered))
    }


@app.get("/data/range")
async def get_data_range(
    start_year: int = Query(..., ge=1990, le=2030, description="Start year"),
    end_year: int = Query(..., ge=1990, le=2030, description="End year"),
    country: Optional[str] = Query(None, description="Filter by country code"),
    source: Optional[str] = Query(None, description="Filter by energy source")
):
    """Fetch data for specific year range"""
    if start_year > end_year:
        raise HTTPException(status_code=400, detail="start_year must be <= end_year")
    
    filtered = df_production[
        (df_production['year'] >= start_year) & 
        (df_production['year'] <= end_year)
    ]
    
    if country:
        filtered = filtered[filtered['country'] == country.upper()]
    
    if source and 'siec' in filtered.columns:
        filtered = filtered[filtered['siec'] == source]
    
    if filtered.empty:
        raise HTTPException(status_code=404, detail="No data found for given filters")
    
    # Convert numpy types to Python native types
    data_list = json.loads(filtered.to_json(orient='records'))
    
    return {
        "period": f"{start_year}-{end_year}",
        "count": int(len(filtered)),
        "data": data_list
    }


@app.get("/data/by-country")
async def get_data_by_country(year: int = Query(None, ge=2010, le=2030)):
    """Get aggregated data by country"""
    # Use latest year if not specified
    if year is None:
        year = int(df_production['year'].max())
    
    year_data = df_production[df_production['year'] == year]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail=f"No data for year {year}")
    
    by_country = year_data.groupby('country')['value'].sum().sort_values(ascending=False)
    
    return {
        "year": int(year),
        "by_country": {k: float(v) for k, v in by_country.to_dict().items()},
        "total": float(by_country.sum())
    }


@app.get("/data/by-source")
async def get_data_by_source(year: int = Query(None, ge=2010, le=2030)):
    """Get aggregated data by energy source"""
    # Use latest year if not specified
    if year is None:
        year = int(df_production['year'].max())
    
    year_data = df_production[df_production['year'] == year]
    
    if year_data.empty:
        raise HTTPException(status_code=404, detail=f"No data for year {year}")
    
    if 'siec' not in year_data.columns:
        raise HTTPException(status_code=400, detail="Source column not available")
    
    by_source = year_data.groupby('siec')['value'].sum().sort_values(ascending=False)
    
    return {
        "year": int(year),
        "by_source": {k: float(v) for k, v in by_source.to_dict().items()},
        "total": float(by_source.sum()),
        "top_5": {k: float(v) for k, v in by_source.head(5).to_dict().items()}
    }


@app.post("/validate")
async def validate_data(data: dict):
    """Validate incoming data against schema"""
    required_cols = ['country', 'year', 'value']
    missing = [col for col in required_cols if col not in data.keys()]
    
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {missing}")
    
    # Type validation
    if not isinstance(data['year'], int) or not (2010 <= data['year'] <= 2030):
        raise HTTPException(status_code=400, detail="Year must be integer between 2010-2030")
    
    if not isinstance(data['value'], (int, float)) or data['value'] < 0:
        raise HTTPException(status_code=400, detail="Value must be non-negative number")
    
    if not isinstance(data['country'], str) or len(data['country']) != 2:
        raise HTTPException(status_code=400, detail="Country must be 2-letter ISO code")
    
    return {
        "status": "valid",
        "message": "Data passed validation",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/stats/summary")
async def get_summary_stats():
    """Get summary statistics"""
    return {
        "total_records": int(len(df_production)),
        "year_min": int(df_production['year'].min()),
        "year_max": int(df_production['year'].max()),
        "value_min": float(df_production['value'].min()),
        "value_max": float(df_production['value'].max()),
        "value_mean": float(df_production['value'].mean()),
        "value_median": float(df_production['value'].median()),
        "countries_count": int(df_production['country'].nunique()) if 'country' in df_production.columns else 0,
        "sources_count": int(df_production['siec'].nunique()) if 'siec' in df_production.columns else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

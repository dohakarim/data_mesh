"""
SPARQL API Service
REST endpoint for SPARQL queries
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
from datetime import datetime
import json
import sys

# Import SPARQL engine
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from platform_services.semantic.sparql_engine import SPARQLEngine

# Initialize FastAPI
app = FastAPI(
    title="SPARQL Query Service",
    description="Execute semantic SPARQL queries against CEEDS ontology",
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

# Initialize SPARQL Engine
SEMANTIC_PATH = Path(__file__).parent
engine = SPARQLEngine(str(SEMANTIC_PATH / "ontology.ttl"))


# ==================== MODELS ====================

class SPARQLQueryRequest(BaseModel):
    """SPARQL query request"""
    query: str
    description: str = None


# ==================== ENDPOINTS ====================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "SPARQL Query API",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/query")
async def execute_query(request: SPARQLQueryRequest):
    """
    Execute a SPARQL query
    
    Args:
        request: SPARQL query request
        
    Returns:
        Query results
    """
    if not request.query or request.query.strip() == "":
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    # Validate query
    validation = engine.validate_query(request.query)
    
    if not validation["valid"]:
        return {
            "status": "error",
            "error": "Invalid SPARQL query",
            "details": validation["message"],
            "results": []
        }
    
    # Execute query
    result = engine.execute_query(request.query)
    
    return {
        "status": result["status"],
        "count": result["count"],
        "results": result["results"],
        "columns": result.get("columns", []),
        "error": result.get("error")
    }


@app.get("/query/validate")
async def validate_query(q: str = Query(..., description="SPARQL query to validate")):
    """
    Validate SPARQL query syntax
    
    Args:
        q: Query string
        
    Returns:
        Validation result
    """
    validation = engine.validate_query(q)
    return validation


@app.get("/queries/predefined")
async def get_predefined_queries():
    """
    Get predefined SPARQL queries
    
    Returns:
        Dictionary of predefined queries
    """
    queries = engine.get_predefined_queries()
    
    return {
        "queries": {
            name: {
                "name": name,
                "query": query,
                "description": f"Predefined query: {name}"
            }
            for name, query in queries.items()
        }
    }


@app.get("/queries/predefined/{name}")
async def get_predefined_query(name: str):
    """
    Get a specific predefined query by name
    
    Args:
        name: Query name
        
    Returns:
        Query string
    """
    queries = engine.get_predefined_queries()
    
    if name not in queries:
        raise HTTPException(
            status_code=404,
            detail=f"Query '{name}' not found. Available: {list(queries.keys())}"
        )
    
    return {
        "name": name,
        "query": queries[name]
    }


@app.get("/ontology/info")
async def get_ontology_info():
    """
    Get information about the loaded ontology
    
    Returns:
        Ontology statistics
    """
    info = engine.get_ontology_info()
    return {
        "timestamp": datetime.now().isoformat(),
        "ontology": info
    }


@app.get("/ontology/classes")
async def get_classes():
    """
    Get all classes in the ontology
    
    Returns:
        List of classes
    """
    query = """
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    
    SELECT ?class ?label ?comment
    WHERE {
        ?class a rdfs:Class .
        ?class rdfs:label ?label .
        OPTIONAL { ?class rdfs:comment ?comment }
    }
    ORDER BY ?label
    """
    
    result = engine.execute_query(query)
    return result


@app.get("/ontology/properties")
async def get_properties():
    """
    Get all properties in the ontology
    
    Returns:
        List of properties
    """
    query = """
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    
    SELECT ?property ?label ?domain ?range
    WHERE {
        ?property a rdf:Property .
        ?property rdfs:label ?label .
        OPTIONAL { ?property rdfs:domain ?domain }
        OPTIONAL { ?property rdfs:range ?range }
    }
    ORDER BY ?label
    """
    
    result = engine.execute_query(query)
    return result


@app.get("/ontology/namespaces")
async def get_namespaces():
    """
    Get all namespaces in the ontology
    
    Returns:
        List of namespace prefixes and URIs
    """
    namespaces = list(engine.graph.namespaces())
    
    return {
        "count": len(namespaces),
        "namespaces": [
            {"prefix": prefix, "uri": str(uri)}
            for prefix, uri in namespaces
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)

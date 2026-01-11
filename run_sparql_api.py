#!/usr/bin/env python
"""
SPARQL API Launcher
Starts the SPARQL API server with proper path configuration
"""

import subprocess
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Import and run with uvicorn
if __name__ == "__main__":
    import uvicorn
    from platform_services.semantic.sparql_api import app
    
    print("=" * 60)
    print("🚀 SPARQL API SERVER")
    print("=" * 60)
    print("📡 Starting on http://localhost:8004")
    print("🔗 SPARQL Interface: sparql_query_interface.html")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8004,
        log_level="info"
    )

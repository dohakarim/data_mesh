#!/usr/bin/env python
"""
Web Server for SPARQL Interface
Serves the HTML interface on port 8005
"""

import http.server
import socketserver
from pathlib import Path
import os

PORT = 8005
DIRECTORY = Path(__file__).parent

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIRECTORY), **kwargs)

if __name__ == "__main__":
    os.chdir(DIRECTORY)
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print("=" * 60)
        print("🌐 WEB SERVER")
        print("=" * 60)
        print(f"📡 Server running on http://localhost:{PORT}")
        print(f"🔍 SPARQL Interface: http://localhost:{PORT}/sparql_query_interface.html")
        print(f"📊 Dashboard: http://localhost:{PORT}/energy_transition_dashboard.html")
        print("=" * 60)
        print("Press CTRL+C to stop\n")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n✅ Server stopped")

#!/usr/bin/env python3
"""
Startup wrapper for 5G Crime Analytics API.
Sets up the Python path and starts the FastAPI server.
"""

import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Now import and run uvicorn
import uvicorn
from api.main import app
from utils.config import API_HOST, API_PORT

if __name__ == '__main__':
    print("=" * 70)
    print("🚀 Starting 5G Crime Analytics API")
    print("=" * 70)
    print(f"📡 Listening on http://{API_HOST}:{API_PORT}")
    print(f"📚 Docs available at http://localhost:{API_PORT}/docs")
    print("=" * 70)
    print("\nPress CTRL+C to stop the server\n")
    
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="info")

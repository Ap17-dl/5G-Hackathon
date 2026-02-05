#!/usr/bin/env python3
"""
Startup wrapper for 5G Crime Analytics Dashboard.
Sets up the Python path and starts Streamlit.
"""

import sys
import os
import subprocess

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

if __name__ == '__main__':
    print("=" * 70)
    print("🚀 Starting 5G Crime Analytics Dashboard")
    print("=" * 70)
    print("📊 Dashboard available at http://localhost:8501")
    print("=" * 70)
    print("\nPress CTRL+C to stop the server\n")
    
    # Run streamlit
    subprocess.run([
        sys.executable, '-m', 'streamlit', 'run',
        'dashboard/app.py',
        '--logger.level=error'
    ])

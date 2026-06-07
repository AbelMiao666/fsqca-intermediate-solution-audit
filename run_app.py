"""Run the Streamlit app from PyCharm or another IDE.

Open this file and click Run. It starts Streamlit with app.py.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    app_path = Path(__file__).resolve().parent / "app.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=False)

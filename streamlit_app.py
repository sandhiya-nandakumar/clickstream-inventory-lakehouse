"""Cloud entry point: bootstrap a reproducible synthetic demo, then render dashboard."""
from pathlib import Path
import subprocess
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "data" / "gold"
required = [GOLD / "gold_daily_metrics.csv", GOLD / "gold_inventory.csv", GOLD / "gold_event_funnel.csv"]

if not all(path.exists() for path in required):
    with st.spinner("Preparing the reproducible 5,000-event demonstration dataset..."):
        subprocess.run(
            [sys.executable, "-m", "src.generate_data", "--count", "5000", "--output", "data/bronze/events.jsonl"],
            cwd=ROOT, check=True,
        )
        subprocess.run([sys.executable, "-m", "src.pipeline", "--strict"], cwd=ROOT, check=True)

# Reuse the tested local dashboard implementation rather than maintaining a fork.
exec(compile((ROOT / "src" / "dashboard.py").read_text(encoding="utf-8"), str(ROOT / "src" / "dashboard.py"), "exec"))

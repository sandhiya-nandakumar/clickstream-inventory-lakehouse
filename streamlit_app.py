"""Cloud entry point: bootstrap the synthetic demo and render the dashboard."""
from pathlib import Path
import shutil
import subprocess
import sys

import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
GOLD = DATA / "gold"
REQUIRED = [
    GOLD / "gold_daily_metrics.csv",
    GOLD / "gold_inventory.csv",
    GOLD / "gold_event_funnel.csv",
]


def run_step(command: list[str], label: str) -> None:
    """Run a setup command and show its real output if it fails."""
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        st.error(f"{label} failed (exit code {result.returncode}).")
        if result.stdout:
            st.code(result.stdout[-12000:], language="text")
        if result.stderr:
            st.code(result.stderr[-12000:], language="text")
        st.stop()
    if result.stdout:
        st.caption(result.stdout[-2000:])


if not all(path.exists() for path in REQUIRED):
    with st.spinner("Preparing the reproducible 5,000-event synthetic demonstration..."):
        BRONZE.mkdir(parents=True, exist_ok=True)
        events_file = BRONZE / "events.jsonl"
        # Cloud instances can restart with an incomplete previous bootstrap.
        # Replace only this generated demo input, never user-provided files.
        if events_file.exists():
            events_file.unlink()

        run_step(
            [
                sys.executable, "-m", "src.generate_data",
                "--count", "5000",
                "--output", "data/bronze/events.jsonl",
            ],
            "Synthetic event generation",
        )
        run_step(
            [sys.executable, "-m", "src.pipeline"],
            "Bronze-to-Gold pipeline",
        )

        # The pipeline's canonical output is daily_metrics.csv. The existing
        # dashboard expects the explicit gold_daily_metrics.csv export name.
        source_daily = GOLD / "daily_metrics.csv"
        if source_daily.exists():
            shutil.copy2(source_daily, GOLD / "gold_daily_metrics.csv")

missing = [str(path.relative_to(ROOT)) for path in REQUIRED if not path.exists()]
if missing:
    st.error("The pipeline completed without creating all dashboard inputs:")
    st.code("\n".join(missing))
    st.stop()

# Execute the existing, tested dashboard implementation.
dashboard_path = ROOT / "src" / "dashboard.py"
exec(compile(dashboard_path.read_text(encoding="utf-8"), str(dashboard_path), "exec"))

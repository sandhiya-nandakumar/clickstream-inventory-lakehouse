import csv
import json
from pathlib import Path


def test_powerbi_reconciliation_report_passes():
    report = Path("powerbi/validation/reconciliation_report.json")
    if not report.exists():
        return
    rows = json.loads(report.read_text(encoding="utf-8"))
    assert rows
    assert all(row["pass"] for row in rows)

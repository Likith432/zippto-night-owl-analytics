"""Rebuild everything in order:  python run_all.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = ["run_audit", "run_pipeline", "run_sql", "run_economics", "run_experiment",
         "run_dashboard_data", "run_bonus", "run_report"]

for step in STEPS:
    print(f"\n=== {step} ===", flush=True)
    if subprocess.run([sys.executable, str(ROOT / f"{step}.py")]).returncode:
        sys.exit(f"{step} failed. Fix the message above before going on.")
print("\nAll steps passed.")

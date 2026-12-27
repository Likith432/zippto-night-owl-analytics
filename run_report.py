"""Build the submission PDF:  python run_report.py  (put your live link in dashboard_url.txt first)"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import report


def main():
    link = (ROOT / "dashboard_url.txt").read_text(encoding="utf-8").strip()
    ready = link.startswith("https://")
    checked = report.build(link if ready else "NOT ADDED YET")
    print(f"Report: {report.PDF.name}")
    print(f"{checked} of 12 answers checked against the SQL results")
    if not ready:
        print("WARNING: paste your live link into dashboard_url.txt and run this again before submitting.")


if __name__ == "__main__":
    main()

"""Paths and business rules."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
REPORTS = ROOT / "reports"

LAUNCH = pd.Timestamp("2026-09-28")                 # IST
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)
NIGHT_END_HOUR = 4                                  # night is 00:00 up to 04:00 IST
HOUR_BANDS = {"Night (00-04)": range(0, 4), "Morning (06-12)": range(6, 12),
              "Afternoon (12-17)": range(12, 17), "Evening (17-24)": range(17, 24)}
CITY_MAP = {"mumbai": "Mumbai", "bombay": "Mumbai",
            "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
            "gurugram": "Gurugram", "gurgaon": "Gurugram",
            "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

"""Paths and business rules."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

LAUNCH = pd.Timestamp("2026-09-28")                 # IST
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)
NIGHT_END_HOUR = 4                                  # night is 00:00 up to 04:00 IST
CITY_MAP = {"mumbai": "Mumbai", "bombay": "Mumbai",
            "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
            "gurugram": "Gurugram", "gurgaon": "Gurugram",
            "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

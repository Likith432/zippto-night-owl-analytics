"""Raw files to data quality report:  python run_audit.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import audit
import config as cfg
from checks import integrity, validate
from cleaning import build, read


def markdown(frame):
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join(lines)


def main():
    raw = read("orders")
    tables = build(raw)
    sections = [
        ("Issues and fixes (M1)", "issue_summary", audit.issue_summary(raw, tables)),
        ("Raw rows to delivered orders", "row_waterfall", audit.row_waterfall(raw, tables)),
        ("Duplicate detection methods", "dedup_methods", audit.dedup_methods(raw)),
        ("City spellings", "city_labels", audit.city_labels(raw)),
        ("Validation checks", "validation_checks", validate(raw, tables)),
        ("Integrity checks (0 means clean)", "integrity_checks", integrity(tables)),
        ("What changes if a fix is skipped", "cleaning_impact", audit.cleaning_impact(raw)),
    ]

    cfg.OUTPUTS.mkdir(exist_ok=True)
    cfg.PROCESSED.mkdir(parents=True, exist_ok=True)
    report = ["# Data quality audit"]
    for title, name, frame in sections:
        frame.to_csv(cfg.OUTPUTS / f"{name}.csv", index=False)
        report += [f"## {title}", markdown(frame)]
    (cfg.OUTPUTS / "data_quality_report.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")
    for name, table in tables.items():
        table.to_csv(cfg.PROCESSED / f"{name}.csv", index=False)

    checks = sections[4][2]
    failed = checks[checks.result == "FAIL"]
    if len(failed):
        sys.exit(failed.to_string(index=False))
    print(f"{len(checks)} checks passed")
    print(f"Delivered orders after cleaning: {len(tables['delivered_orders']):,}")
    print(f"Duplicate rows removed: {raw.order_id.duplicated().sum():,}")
    print(f"UTC raw rows: {raw.created_at.str.endswith('Z').sum():,}")
    print("Report: outputs/data_quality_report.md")


if __name__ == "__main__":
    main()

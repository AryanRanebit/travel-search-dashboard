"""Run the whole pipeline: generate -> clean -> load -> write reports.

    python -m src.pipeline
"""
from pathlib import Path

from . import report
from .cleaning import clean_all
from .generate_data import RAW_DIR, generate
from .loader import DB_PATH, connect, load

REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"


def run(raw_dir=RAW_DIR, db_path=DB_PATH, report_dir=REPORT_DIR, regenerate=True):
    counts = generate(raw_dir) if regenerate else None
    df = clean_all(raw_dir)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = connect(db_path)
    n = load(df, con)
    Path(report_dir).mkdir(parents=True, exist_ok=True)
    report.build_reports(con, report_dir, raw_rows=sum(counts.values()) if counts else None)
    con.close()
    return dict(raw_rows=counts, loaded=n)


if __name__ == "__main__":
    print(run())

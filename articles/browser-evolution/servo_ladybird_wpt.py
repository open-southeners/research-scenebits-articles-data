"""Compare the intersection of four archived Servo/Ladybird WPT summaries."""

import csv
import json
from pathlib import Path
import sys

from ladybird_wpt import AREAS, fully_passed


def main():
    if len(sys.argv) != 5:
        raise SystemExit("Pass Ladybird old, Ladybird current, Servo old, and Servo current summaries")
    runs = [json.loads(Path(path).read_text(encoding="utf-8")) for path in sys.argv[1:]]
    paths = sorted(set.intersection(*(set(run) for run in runs)))
    data = Path(__file__).parent / "data"
    with (data / "servo-ladybird-wpt-tests.csv").open("w", newline="", encoding="utf-8") as detail, (
        data / "servo-ladybird-wpt-summary.csv"
    ).open("w", newline="", encoding="utf-8") as summary:
        detail_rows = csv.writer(detail, lineterminator="\n")
        summary_rows = csv.writer(summary, lineterminator="\n")
        run_labels = ("ladybird_old", "ladybird_current", "servo_old", "servo_current")
        detail_rows.writerow(["area", "test_path"] + [
            f"{run}_{field}" for run in run_labels for field in ("status", "passed", "total")
        ])
        summary_rows.writerow(["area", "shared_test_paths"] + [
            f"{run}_fully_passed" for run in run_labels
        ])
        for area, prefix in AREAS.items():
            selected = [path for path in paths if path.startswith(prefix)]
            for path in selected:
                records = [run[path] for run in runs]
                detail_rows.writerow([area, path] + [
                    field for record in records for field in (record["s"], *record["c"])
                ])
            summary_rows.writerow([area, len(selected)] + [
                sum(fully_passed(run[path]) for path in selected) for run in runs
            ])


if __name__ == "__main__":
    main()

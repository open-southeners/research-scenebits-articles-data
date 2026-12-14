"""Summarize measured trials and expose any missing runs per build and suite."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import median

from run import SUITES, TARGET

EXPECTED = 5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Suite directory containing runs/")
    args = parser.parse_args()
    builds = json.loads(Path(__file__).with_name("mac-builds.json").read_text())
    groups = defaultdict(list)
    checked = args.folder / "preflight.csv"
    blocked = set()
    if checked.exists():
        with checked.open(newline="", encoding="utf-8") as file:
            blocked = {row["build"] for row in csv.DictReader(file) if row["status"] == "blocked"}
    for path in sorted((args.folder / "runs").glob("*.json")):
        row = json.loads(path.read_text())
        if row["phase"] == "measured":
            groups[row["build"], row["suite"]].append(row)

    with (args.folder / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["build", "version", "suite", "expected", "complete", "failed",
                      "timeout", "blocked", "pending", "off_target_viewport", "target_frame_rates",
                      "median", "minimum", "maximum"])
        for build in builds:
            for suite in SUITES:
                rows = groups[build["id"], suite]
                completed = [row for row in rows if row["status"] == "complete"]
                values = [row["score"] for row in completed]
                fps = [re.search(r"@ (\d+(?:\.\d+)?)fps", row["displayedScore"]) for row in completed]
                rows_with_other_viewports = sum(tuple(row["display"]["viewport"]) != TARGET
                                                for row in completed)
                remaining = EXPECTED - len(rows)
                blocked_trials = remaining if build["id"] in blocked else 0
                out.writerow([build["id"], build["version"], suite, EXPECTED, len(values),
                              sum(r["status"] == "failed" for r in rows),
                              sum(r["status"] == "timeout" for r in rows), blocked_trials,
                              remaining - blocked_trials,
                              rows_with_other_viewports, " ".join(sorted({m[1] for m in fps if m})),
                              median(values) if values else "", min(values) if values else "",
                              max(values) if values else ""])


if __name__ == "__main__":
    main()

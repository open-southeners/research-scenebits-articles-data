"""Extract and summarize HTML/CSS paths shared by two wpt.fyi summary_v2 runs."""

import csv
import json
from pathlib import Path
import sys

AREAS = {
    "HTML dialog": "/html/semantics/interactive-elements/the-dialog-element/",
    "HTML popover": "/html/semantics/popovers/",
    "HTML select": "/html/semantics/forms/the-select-element/",
    "CSS subgrid": "/css/css-grid/subgrid/",
    "CSS container queries": "/css/css-conditional/container-queries/",
    "CSS anchor positioning": "/css/css-anchor-position/",
    "CSS scope": "/css/css-cascade/scope-",
}


def fully_passed(test):
    passed, total = test["c"]
    return test["s"] == "P" or (test["s"] == "O" and total > 0 and passed == total)


def main():
    old, current = [json.loads(Path(path).read_text(encoding="utf-8")) for path in sys.argv[1:]]
    paths = sorted(old.keys() & current.keys())
    data = Path(__file__).parent / "data"
    with (data / "ladybird-wpt-tests.csv").open("w", newline="", encoding="utf-8") as raw, (
        data / "ladybird-wpt-summary.csv"
    ).open("w", newline="", encoding="utf-8") as summary:
        raw_rows = csv.writer(raw, lineterminator="\n")
        summaries = csv.writer(summary, lineterminator="\n")
        raw_rows.writerow(["area", "test_path", "old_status", "old_subtests_passed",
                           "old_subtests_total", "current_status", "current_subtests_passed",
                           "current_subtests_total"])
        summaries.writerow(["area", "shared_test_paths", "year_ago_fully_passed",
                            "current_fully_passed"])
        for area, prefix in AREAS.items():
            selected = [path for path in paths if path.startswith(prefix)]
            for path in selected:
                before, after = old[path], current[path]
                raw_rows.writerow([area, path, before["s"], *before["c"], after["s"], *after["c"]])
            summaries.writerow([area, len(selected), sum(fully_passed(old[p]) for p in selected),
                                sum(fully_passed(current[p]) for p in selected)])


if __name__ == "__main__":
    main()

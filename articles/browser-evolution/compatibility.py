"""Generate the sampled MDN compatibility CSV from a pinned BCD data.json."""

import csv
import json
from pathlib import Path
import re
import sys

FEATURES = (
    "html.elements.dialog.closedby",
    "html.elements.details.name",
    "html.elements.select.hr_in_select",
    "html.elements.template.shadowrootmode",
    "html.elements.button.commandfor",
    "html.global_attributes.inert",
    "html.global_attributes.popover",
    "html.global_attributes.popover.hint",
    "css.properties.grid-template-columns.subgrid",
    "css.properties.container-type.inline-size",
    "css.properties.container-type.scroll-state",
    "css.properties.anchor-name",
    "css.properties.field-sizing",
    "css.properties.text-wrap.pretty",
    "css.selectors.has",
    "css.at-rules.scope",
    "css.at-rules.starting-style",
)
BROWSERS = {"Google Chrome": "chrome", "Safari": "safari", "Firefox": "firefox"}


def version_parts(version):
    return tuple(map(int, version.split(".")))


def available(bound, target):
    if isinstance(bound, bool) or bound is None:
        return bound
    if not re.fullmatch(r"≤?\d+(?:\.\d+)*", bound):
        return None
    limit = version_parts(bound.lstrip("≤"))
    current = version_parts(target)
    width = max(len(limit), len(current))
    if current + (0,) * (width - len(current)) >= limit + (0,) * (width - len(limit)):
        return True
    return None if bound.startswith("≤") else False


def status(statements, target):
    states = []
    for statement in statements:
        added = available(statement.get("version_added"), target)
        removed = available(statement.get("version_removed", False), target)
        if added is False or removed is True:
            states.append("unavailable")
        elif added is None or removed is None:
            states.append("unknown")
        elif any(statement.get(key) for key in ("flags", "prefix", "alternative_name")):
            states.append("conditional")
        elif statement.get("partial_implementation"):
            states.append("partial")
        else:
            states.append("available")
    return next(state for state in ("available", "partial", "conditional", "unknown", "unavailable")
                if state in states)


def main():
    dataset = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    version = dataset["__meta"]["version"]
    if version != "8.1.13":
        raise ValueError(f"Expected MDN BCD 8.1.13, got {version}")
    path = Path(__file__).parent / "data" / "versions.csv"
    with path.open(newline="", encoding="utf-8") as file:
        browsers = [row for row in csv.DictReader(file) if row["browser"] in BROWSERS]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["feature", "browser", "year_ago_version", "year_ago_status",
                     "current_version", "current_status", "mdn_support_statements", "mdn_url"])
    for feature in FEATURES:
        node = dataset
        for key in feature.split("."):
            node = node[key]
        metadata = node["__compat"]
        for browser in browsers:
            name = browser["browser"]
            support = metadata["support"][BROWSERS[name]]
            statements = support if isinstance(support, list) else [support]
            old = browser["year_ago_snapshot"]
            current = browser["current_snapshot"]
            writer.writerow([feature, name, old, status(statements, old), current,
                             status(statements, current), json.dumps(support, ensure_ascii=False),
                             metadata.get("mdn_url", "")])


if __name__ == "__main__":
    main()

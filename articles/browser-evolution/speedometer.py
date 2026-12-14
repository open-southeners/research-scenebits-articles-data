"""Record one headed Speedometer 3.1 pilot from a running WebDriver server."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

BENCHMARK = "https://browserbench.org/Speedometer3.1/"
WEB_ELEMENT = "element-6066-11e4-a52e-4f735466cecf"


def request(base, path, payload=None, method=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(base + path, data=data, method=method,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=90) as response:
        return json.load(response)["value"] if response.status != 204 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("driver", help="Local WebDriver URL, e.g. http://127.0.0.1:9515")
    parser.add_argument("browser", help="WebDriver browserName")
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", help="Chrome or Firefox executable")
    args = parser.parse_args()
    base = args.driver.rstrip("/")
    capabilities = {"browserName": args.browser}
    if args.binary:
        capability = {"chrome": "goog:chromeOptions", "firefox": "moz:firefoxOptions"}
        capabilities[capability[args.browser]] = {"binary": args.binary}
    session = request(base, "/session", {"capabilities": {"alwaysMatch": capabilities}})
    route = "/session/" + session["sessionId"]

    def script(source):
        return request(base, route + "/execute/sync", {"script": source, "args": []})

    try:
        request(base, route + "/window/rect", {"width": 1280, "height": 900, "x": 0, "y": 0})
        request(base, route + "/url", {"url": BENCHMARK})
        display = script("""
            return {viewport: [innerWidth, innerHeight], screen: [screen.width, screen.height],
                    devicePixelRatio, userAgent: navigator.userAgent};
        """)
        width, height = display["viewport"]
        if width < 850 or height < 650:
            raise RuntimeError(f"Benchmark viewport is too small: {display['viewport']}")
        element = request(base, route + "/element",
                          {"using": "css selector", "value": ".start-tests-button"})
        started = datetime.now(timezone.utc)
        request(base, route + "/element/" + element[WEB_ELEMENT] + "/click", {})
        score = ""
        for _ in range(60):
            time.sleep(10)
            score = script("return document.getElementById('result-number').textContent.trim();")
            if score:
                break
        if not score or score == "Error":
            raise RuntimeError(f"Speedometer did not return a valid score: {score!r}")
        result = {
            "benchmark": BENCHMARK, "browser": args.browser,
            "browserVersion": session["capabilities"].get("browserVersion"),
            "startedUtc": started.isoformat(timespec="seconds"),
            "mode": "headed WebDriver pilot", **display, "displayedScore": score,
        }
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(result, output, indent=2)
            output.write("\n")
        print(json.dumps(result, indent=2))
    finally:
        request(base, route, method="DELETE")


if __name__ == "__main__":
    main()

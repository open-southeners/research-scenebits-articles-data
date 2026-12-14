"""Run unmodified BrowserBench suites sequentially in headed local browsers."""
import argparse
from base64 import b64encode
from contextlib import contextmanager, suppress
from datetime import datetime, timezone
from io import BytesIO
import json
import math
from pathlib import Path
import re
import socket
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from mac_usage import MacUsage

SUITES = {
    "Speedometer3.1": {
        "start": ".start-tests-button",
        "score": "#result-number",
        "details": """return {confidence: read('#confidence-number'),
            exportAvailable: Boolean(document.querySelector('#download-full-json[href^="blob:"]'))};""",
        "limit": 360,
    },
    "JetStream3.0": {
        "start": "#status a.button",
        "score": "#result-summary.done .score",
        "details": """return {benchmarks: JetStream.benchmarks.map(test =>
            ({name: test.name, score: test.score})), errors: JetStream.errors};""",
        "limit": 1800,
    },
    "MotionMark1.3.2": {
        "start": "#start-button:not([disabled])",
        "score": "#results.selected .score",
        "details": """return {confidence: read('#results .confidence'),
            frameRateLabel: read('#frame-rate-label'),
            screenClass: ['small', 'medium', 'large'].find(name => document.body.classList.contains(name)),
            tests: [...document.querySelectorAll('#results-header tr')]
                .map((row, i) => [row.textContent.trim(),
                    document.querySelectorAll('#results-score tr')[i]?.textContent.trim()])};""",
        "limit": 420,
    },
}
TARGET = (1440, 840)
ELEMENT = "element-6066-11e4-a52e-4f735466cecf"
ORIGIN = "https://browserbench.org"
DISPLAY = """return {viewport: [innerWidth, innerHeight],
    screen: [screen.width, screen.height], devicePixelRatio, crossOriginIsolated: globalThis.crossOriginIsolated ?? null,
    visibility: document.visibilityState, focused: document.hasFocus(), userAgent: navigator.userAgent};"""


class DriverError(RuntimeError):
    pass


class BenchmarkError(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def request(base, path, body=None, method=None, timeout=30):
    data = None if body is None else json.dumps(body).encode()
    req = Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read()
            return json.loads(raw)["value"] if raw else None
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        with suppress(ValueError, KeyError, TypeError):
            detail = json.loads(detail)["value"]["message"]
        raise DriverError(f"{path.split('/')[-1]} returned HTTP {error.code}: {detail[:500]}") from error


def profile_archive(path):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        # Keep the isolated profile's choices. Leave locks, cache and browsing history behind.
        for name in ("prefs.js", "user.js", "times.json"):
            file = path / name
            if file.is_file():
                archive.write(file, name)
    return b64encode(stream.getvalue()).decode()


@contextmanager
def browser(build, root, log):
    with socket.socket() as reservation, socket.socket() as auxiliary:
        reservation.bind(("127.0.0.1", 0))
        auxiliary.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
        aux_port = auxiliary.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with TemporaryDirectory(prefix="scenebits-bench-") as profile, log.open("wb") as stream:
        context = {"port": port, "aux_port": aux_port, "root": root, "profile": profile}
        command = [part.format(**context) for part in build["driver"]]
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        route = None
        try:
            for _ in range(60):
                if process.poll() is not None:
                    raise DriverError(f"Driver exited at startup ({process.returncode})")
                # Servo's older driver may not provide the W3C status endpoint.
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                        break
                except OSError:
                    time.sleep(0.25)
            else:
                raise DriverError("Driver did not listen within 15 seconds")

            name = build["browser"]
            caps = {} if name == "servo" else {"browserName": name}
            if name == "chrome":
                caps["goog:chromeOptions"] = {"binary": build["binary"].format(**context)}
            if name == "firefox":
                caps["moz:firefoxOptions"] = {
                    "binary": build["binary"].format(**context),
                    "profile": profile_archive(Path(build["profile"].format(**context))),
                    "prefs": {"app.update.disabledForTesting": True},
                }
            session = request(base, "/session", {"capabilities": {"alwaysMatch": caps}}, timeout=80)
            route = "/session/" + session["sessionId"]
            yield base, route, session.get("capabilities", {}), process.pid
        finally:
            if route:
                with suppress(DriverError, OSError):
                    request(base, route, method="DELETE", timeout=10)
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def script(base, route, source, timeout=30):
    return request(base, route + "/execute/sync", {"script": source, "args": []}, timeout=timeout)


def matching_viewport(base, route):
    display = script(base, route, DISPLAY)
    try:
        rect = request(base, route + "/window/rect")
        for _ in range(3):
            width, height = display["viewport"]
            if (width, height) == TARGET:
                break
            rect = request(base, route + "/window/rect", {
                "x": 0, "y": 0, "width": rect["width"] + TARGET[0] - width,
                "height": rect["height"] + TARGET[1] - height,
            })
            time.sleep(0.4)
            display = script(base, route, DISPLAY)
    except DriverError as error:
        display["resizeNote"] = str(error)
    return display


def text_expression(selector):
    return f"document.querySelector({json.dumps(selector)})?.textContent.trim() || ''"


def trial(build, suite, root, log, result):
    config = SUITES[suite]
    with browser(build, root, log) as (base, route, capabilities, driver_pid):
        actual = capabilities.get("browserVersion")
        result["webdriverVersion"] = actual
        if build["browser"] != "servo" and actual != build["version"]:
            raise BenchmarkError(f"Expected {build['version']}, got {actual}")
        request(base, route + "/url", {"url": result["url"]}, timeout=90)
        result["display"] = matching_viewport(base, route)
        width, height = result["display"]["viewport"]
        if width < 850 or height < 650:
            raise BenchmarkError(f"Viewport {width}x{height} is below the study minimum")
        if result["display"]["visibility"] == "hidden":
            with suppress(DriverError):
                handle = request(base, route + "/window")
                request(base, route + "/window", {"handle": handle})
            for _ in range(10):
                time.sleep(1)
                result["display"] = script(base, route, DISPLAY)
                if result["display"]["visibility"] == "visible":
                    break
            else:
                raise BenchmarkError("The page remained hidden after switching to its browser window")

        # Wait for the default start control. JetStream creates it after loading its resources.
        selector = config["start"]
        for _ in range(45):
            ready = script(base, route, f"return Boolean(document.querySelector({json.dumps(selector)}));")
            if ready:
                break
            time.sleep(2)
        else:
            raise BenchmarkError(f"The start control did not appear within 90 seconds: {selector}")
        if suite == "JetStream3.0":
            with suppress(DriverError):
                request(base, route + "/timeouts", {"script": 175000})
        if suite == "MotionMark1.3.2" and result.get("requiredMotionMarkFps"):
            detected_fps = script(base, route, "return benchmarkController.benchmarkDefaultParameters['frame-rate'];")
            result["detectedMotionMarkFps"] = detected_fps
            required_fps = result["requiredMotionMarkFps"]
            if detected_fps != required_fps:
                raise BenchmarkError(f"MotionMark detected {detected_fps} fps, expected {required_fps} fps")
        button = request(base, route + "/element", {"using": "css selector", "value": selector})
        usage = MacUsage(driver_pid, build["browser"])
        usage.start()
        result["startedUtc"] = now()
        try:
            measure(base, route, button, config, suite, result, usage)
        finally:
            result["hardware"] = usage.finish()


def measure(base, route, button, config, suite, result, usage):
    request(base, route + "/element/" + button[ELEMENT] + "/click", {})
    deadline = time.monotonic() + config["limit"]
    last_progress = None
    last_change = time.monotonic()
    while time.monotonic() < deadline:
        time.sleep(2)
        state = script(base, route, f"""
            return {{score: {text_expression(config['score'])},
                progress: {text_expression('#info-progress') if suite == 'Speedometer3.1' else "''"},
                motionmarkFrame: document.querySelector('#test-container iframe')?.getAttribute('src'),
                visibility: document.visibilityState, focused: document.hasFocus(),
                transport: [document, ...Array.from(document.querySelectorAll('iframe'), frame => frame.contentDocument)]
                    .map(doc => doc?.querySelector('h1')?.textContent.trim())
                    .find(title => /^(?:50[234]) (?:Bad Gateway|Service Temporarily Unavailable|Gateway Timeout)/i.test(title || '')),
                error: {('JetStream.errors?.map(e => e.benchmark + ": " + e.error).join("; ")' if suite == 'JetStream3.0' else "''")}}};
        """, timeout=180 if suite == "JetStream3.0" else 45)
        if suite == "Speedometer3.1" and not state["score"]:
            if state["progress"] != last_progress:
                last_progress = state["progress"]
                last_change = time.monotonic()
            elif time.monotonic() - last_change > 60:
                raise TimeoutError(f"Speedometer did not progress for 60 seconds ({last_progress})")
        if suite == "MotionMark1.3.2":
            progress = result.setdefault("progress", [])
            frame = state.get("motionmarkFrame")
            if not progress or progress[-1]["workload"] != frame:
                progress.append({"workload": frame, "observedUtc": now(),
                                 "visibility": state["visibility"], "focused": state["focused"]})
        if state.get("transport"):
            raise BenchmarkError(f"Benchmark resource returned {state['transport']}")
        if state.get("error"):
            raise BenchmarkError(state["error"][:500])
        if state["score"]:
            score_text = state["score"]
            number = re.match(r"^([0-9]+(?:\.[0-9]+)?)(?:\s|$)", score_text)
            if number is None or not math.isfinite(float(number[1])) or float(number[1]) <= 0:
                raise BenchmarkError(f"Invalid displayed score: {score_text}")
            result.update(status="complete", displayedScore=score_text, score=float(number[1]))
            usage.finish()
            try:
                result["details"] = script(
                    base, route, "const read = s => document.querySelector(s)?.textContent.trim();"
                    + config["details"])
                if suite == "Speedometer3.1" and result["details"].get("exportAvailable"):
                    result["metrics"] = request(base, route + "/execute/async", {
                        "script": """const done = arguments[arguments.length - 1];
                            fetch(document.querySelector('#download-full-json').href)
                                .then(r => r.json()).then(done).catch(() => done(null));""",
                        "args": [],
                    })
            except (DriverError, OSError) as error:
                result["detailsError"] = str(error)[:500]
            return
    raise TimeoutError(f"No valid score after {config['limit']} seconds")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Local archive and driver directory")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--build", action="append", required=True, help="Build id, repeat as needed")
    parser.add_argument("--suite", action="append", choices=SUITES)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--motionmark-fps", type=int, help="Require the detected MotionMark target")
    parser.add_argument("--motionmark-display-mode", choices=("fixed-60-hz", "ProMotion"),
                        help="Record the observed macOS display setting")
    parser.add_argument("--origin", default=ORIGIN, help="Official or loopback benchmark origin")
    parser.add_argument("--measured-start", type=int, default=1)
    parser.add_argument("--skip-warmup", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"https://browserbench\.org|http://127\.0\.0\.1:\d+", args.origin):
        parser.error("--origin must be BrowserBench or an HTTP loopback server")
    builds = {b["id"]: b for b in json.loads(Path(__file__).with_name("mac-builds.json").read_text())}
    selected = [builds[name] for name in args.build]
    args.output.mkdir(parents=True, exist_ok=True)
    args.logs.mkdir(parents=True, exist_ok=True)
    for suite in args.suite or SUITES:
        rounds = list(range(args.measured_start, args.rounds + 1))
        if not args.skip_warmup:
            rounds.insert(0, 0)
        for index in rounds:
            offset = index % len(selected)
            for build in selected[offset:] + selected[:offset]:
                key = f"{suite}-{build['id']}-{'warmup' if index == 0 else index}"
                output = args.output / f"{key}.json"
                if output.exists():
                    continue
                if build.get("profile"):
                    prefs = Path(build["profile"].format(root=args.root)) / "prefs.js"
                    if not prefs.exists() or 'user_pref("termsofuse.acceptedVersion",' not in prefs.read_text():
                        print(now(), "pending Firefox terms", key, flush=True)
                        continue
                print(now(), "starting", key, flush=True)
                result = {
                    "suite": suite, "url": f"{args.origin}/{suite}/",
                    "build": build["id"], "version": build["version"], "round": index,
                    "phase": "warmup" if index == 0 else "measured",
                    "setupStartedUtc": now(),
                }
                if suite == "MotionMark1.3.2":
                    if args.motionmark_fps:
                        result["requiredMotionMarkFps"] = args.motionmark_fps
                    if args.motionmark_display_mode:
                        result["motionmarkDisplayMode"] = args.motionmark_display_mode
                try:
                    trial(build, suite, args.root, args.logs / f"{key}.log", result)
                except (DriverError, BenchmarkError, OSError, TypeError, KeyError) as error:
                    result.update(status="timeout" if isinstance(error, TimeoutError) else "failed",
                                  error=str(error)[:500])
                result["finishedUtc"] = now()
                temporary = output.with_suffix(".tmp")
                temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
                temporary.replace(output)
                print(now(), key, result["status"], result.get("displayedScore", result.get("error")), flush=True)


if __name__ == "__main__":
    main()

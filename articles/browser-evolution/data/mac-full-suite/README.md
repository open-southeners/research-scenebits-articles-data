# Five-run BrowserBench study on Mac

**Collection complete.** The dataset contains 93 valid measured runs, with per-run CPU time and memory samples. The summary distinguishes completed trials, failures, timeouts, and builds blocked before a measured trial could run.

[Summary CSV](summary.csv) · [Trial records](runs/) · [Runner](../../benchmarks/run.py) · [Build definitions](../../benchmarks/mac-builds.json) · [Pinned suite assets](suite-sources.csv) · [Preflight issues](preflight.csv) · [Archive URLs and hashes](../benchmark-downloads.csv)

The study serves pinned upstream BrowserBench release assets over loopback with the public deployment’s cross-origin isolation headers. The home pages and primary runners were checked against the public deployment by SHA-256. A hosted Speedometer iframe returned HTTP 503. The [score-only hosted trials](hosted-pilots/) are kept apart from the instrumented measurements. The [instrumented preflight trials](instrumented-preflight/) used the local server before persistent HTTP/1.1 connections were enabled. The measured study was restarted after that change so every build uses the same server configuration.

The study uses unmodified BrowserBench defaults with a headed browser, a 1440 × 840 CSS pixel target viewport, and one warm-up followed by five measured trials per build and suite. The Mac is the Apple M3 Max machine in the [host record](../host.json), running on AC power with macOS power mode 0 at the start of the study. macOS sleep is inhibited while a suite is running. Trials run sequentially and build order rotates between rounds. Each browser uses an isolated profile. Firefox profiles contain the tester’s first-run choices. The Firefox 146 archive and accepted profile were verified after an earlier writable copy updated itself. Firefox 146 remains blocked in the main automated matrix because the historical release did not establish a driver session. Servo uses its standard features with no experimental flags enabled.

The trial records capture viewport, display size, device pixel ratio, visible state at setup, start and finish times in UTC, and the score shown by the suite. Speedometer JSON metrics are retained when the browser can export them. JetStream details record individual workload scores, and MotionMark details record the suite-selected screen class, frame-rate label, and displayed subtest rows. Background workload and GPU temperature were not controlled continuously. The runner records any viewport-size difference if a browser’s automation cannot reach the target.

The summary counts five measured trials as the target and excludes warm-ups from statistics. An unattempted trial is pending unless a documented preflight issue blocks that build. The historical Servo nightly reported the page as hidden even with a focused window, so the 2025 Servo performance cells are blocked. Its archived HTML/CSS evidence is available in the article. A failed trial or timeout has a record and an error. When setup stops before the start action, there is no timed hardware sample. [Retried attempts](run-retries/) retain the original records separately from the measured slots. JetStream allows a longer score wait because individual workloads can occupy a browser’s process for over 30 seconds. Read incomplete medians with their sample size. The primary MotionMark group used the Mac’s built-in display at a fixed 60 Hz. Each measured result in that group passed a 60 fps check. The original ProMotion setting was restored after the fixed-display trials. Under ProMotion, the adaptive warm-ups detected 120 fps in Chrome and 60 fps in Safari, so those records remain in the [adaptive-refresh preflight](motionmark-adaptive-preflight/). Compare MotionMark scores at the same target refresh rate and screen class. The fixed-display run detected 45 fps for Servo and 30 fps for Safari. Safari’s follow-up used restored ProMotion and passed the same 60 fps check, with three completed trials and two timeouts. Its display mode differs from the primary group. A Servo follow-up under restored ProMotion reached Suits, where the workload called an unavailable SVG transform API. That partial attempt retains resource samples and has no aggregate score. [WebKit’s frame-rate guidance](https://webkit.org/blog/14908/motionmark-1-3/)

## CPU and memory

The runner samples the browser process family about once per second, from immediately before the start action until the suite score or failure is detected. CPU seconds combine user and kernel CPU time across the browser’s measured processes. For average utilization, 100% is one logical core running for the whole interval. A multi-process browser can exceed 100%.

Memory values are MiB. The runner records sampled physical footprint and resident memory from macOS process accounting. The summary gives the median of each trial’s peak footprint and peak RSS. Peaks between samples and CPU used by processes that start and exit between samples can be missed. Process sums are accounting estimates. Shared memory may affect totals, especially summed RSS.

The Chrome, Firefox and Ladybird measurements track browser processes descended from the corresponding driver. Servoshell hosts its own driver and is counted together with its children. Safari is measured as the Safari process family, with WebKit helpers attributed using macOS’s process responsibility API when available. Any existing Safari windows can contribute to that family. The local HTTP server and unrelated desktop apps are excluded from the per-browser totals. [Apple process accounting](https://developer.apple.com/documentation/kernel/rusage_info_v4)

## Reproduce

From the article folder, use a local directory containing the official browser archives, executables, and drivers listed in the [build definitions](../../benchmarks/mac-builds.json). Change the build definition paths to match the local installation when needed. For MotionMark, select 60 Hz on the test display before running the measurements. Extract the pinned benchmark assets into the suite-named subdirectories listed in [the source manifest](suite-sources.csv). Start the local server in a separate terminal. Each build and suite runs one warm-up and five measured trials by default. Select any combination of build IDs. Existing trial filenames are kept so the run can resume.

```sh
python3 benchmarks/serve.py /path/to/benchmark-suites --port 18726
```

```sh
caffeinate -dis python3 benchmarks/run.py \
  --root /path/to/benchmark-builds \
  --origin http://127.0.0.1:18726 \
  --motionmark-fps 60 \
  --output data/mac-full-suite/runs \
  --logs /path/to/bench-driver-logs \
  --build ladybird-2026.50.2 --build servo-0.9.0
python3 benchmarks/summarize.py data/mac-full-suite
```

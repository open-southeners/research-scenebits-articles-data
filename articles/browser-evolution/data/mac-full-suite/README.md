# Five-run BrowserBench study on Mac

**Collection in progress.** Pending cells in the summary have no recorded measurement yet.

[Summary CSV](summary.csv) · [Trial records](runs/) · [Runner](../../benchmarks/run.py) · [Build definitions](../../benchmarks/mac-builds.json) · [Preflight issues](preflight.csv) · [Archive URLs and hashes](../benchmark-downloads.csv)

The study uses unmodified BrowserBench defaults with a headed browser, a 1440 × 840 CSS pixel target viewport, and one warm-up followed by five measured trials per build and suite. The Mac is the Apple M3 Max machine in the [host record](../host.json), running on AC power with macOS power mode 0 at the start of the study. macOS sleep is inhibited while a suite is running. Trials run sequentially and build order rotates between rounds. Each browser uses an isolated profile. Firefox profiles contain the tester’s first-run choices. The historical Firefox archive is mounted read-only after an earlier writable copy updated itself. Servo uses its standard features with no experimental flags enabled.

The trial records capture viewport, display size, device pixel ratio, visible state at setup, start and finish times in UTC, and the score shown by the suite. Speedometer JSON metrics are retained when the browser can export them. JetStream details record individual workload scores, and MotionMark details record the suite-selected screen class, frame-rate label, and displayed subtest rows. Background workload and GPU temperature were not controlled continuously. The runner records any viewport-size difference if a browser’s automation cannot reach the target.

The summary counts five measured trials as the target and excludes warm-ups from statistics. An unattempted trial is pending unless a documented preflight issue blocks that build. The historical Servo nightly reported the page as hidden even with a focused window, so the 2025 Servo performance cells are blocked. Its archived HTML/CSS evidence is available in the article. A failed trial or timeout has a record and an error. Read incomplete medians with their sample size. Compare MotionMark scores at the same target refresh rate and screen class.

## Reproduce

From the article folder, use a local directory containing the official browser archives, executables, and drivers listed in the [build definitions](../../benchmarks/mac-builds.json). Change the build definition paths to match the local installation when needed. Run one of each benchmark per warm-up and five measured rounds by default, using any combination of build IDs. Existing trial filenames are kept so the run can resume.

```sh
caffeinate -dis python3 benchmarks/run.py \
  --root /path/to/benchmark-builds \
  --output data/mac-full-suite/runs \
  --logs /path/to/bench-driver-logs \
  --build ladybird-2026.50.2 --build servo-0.9.0
python3 benchmarks/summarize.py data/mac-full-suite
```

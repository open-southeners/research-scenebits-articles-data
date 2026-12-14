# Web browser performance, compatibility, and evolution

Desktop macOS study for Scenebits, with release cutoffs on 14 December 2025 and 14 December 2026 in Europe/Madrid. The five engine families are Chromium/Blink, WebKit, Gecko, Ladybird’s LibWeb, and Servo. The benchmark runs use an Apple M3 Max Mac with 48 GB RAM and macOS 27.2. [Host metadata](data/host.json) · [Release decisions and sources](data/versions.csv)

## Browser selection

| Browser | Why include it | 2025 snapshot | 2026 snapshot |
| --- | --- | --- | --- |
| Google Chrome | Blink and V8, representing the Chromium family | 143.0.7499.110 stable | 159.0.8154.59 stable |
| Safari | WebKit and JavaScriptCore, integrated into macOS | 26.2 stable | 27.2 stable |
| Firefox | Gecko and SpiderMonkey, a fourth engine family for this Mac study | 146.0 stable | 162.0 stable |
| Ladybird | Independent LibWeb and LibJS, with a public desktop alpha in 2026 | Source commit `46b32182413941d3cd9de505f44d7bfbef3ffccd` | 2026.50.2 alpha |
| Servo (servoshell) | Independent Rust rendering engine with SpiderMonkey and a technology-demo shell | 14 December nightly, `0.0.3-0bdceee67` | `0.9.0-d3c09dcb1` |

For stable browsers, use the latest broadly released desktop macOS version on each date. For Ladybird, use the latest public alpha in 2026 and the last commit on its default branch at or before 14 December 2025, 23:59:59 CET. Ladybird first shipped a public alpha on 23 November 2026. The Chrome bundle on this Mac was on 158.0.8127.109, so its score has its own row. [Ladybird alpha announcement](https://ladybird.org/posts/alpha/)

Chromium and WebKit are open-source projects underlying the branded Chrome and Safari products. Brave, Edge, or Vivaldi would be useful for a second browser-feature comparison within the Chromium family. Servo is included as an engine comparison with Ladybird. Servoshell is a technology demo with fewer end-user browser features. Its 2025 nightly and 2026 release are official Apple Silicon builds. [Chromium project](https://www.chromium.org/chromium-projects/) · [WebKit](https://webkit.org/) · [Servo release](https://servo.org/blog/2026/12/11/servo-0.9.0-release/) · [Servo Book](https://book.servo.org/trying/getting-servoshell.html)

## Performance

[Five-run study results and protocol](data/mac-full-suite/)

### Initial pilots

Single-run headed Speedometer 3.1 pilots. Scores measure web application responsiveness. Each JSON records the browser-reported version, UTC start time, viewport, display size, device pixel ratio, user agent, and displayed score. Use these measurements to validate the test procedure. Viewport height varied by browser, power and thermal conditions were not logged, and one run gives no estimate of run-to-run variance. Ladybird printed background callback errors during the run and returned a displayed score. [BrowserBench](https://browserbench.org/Speedometer3.1/)

| Build | Version | Pilot score |
| --- | --- | ---: |
| Installed Chrome | 158.0.8127.109 | [50.6](data/speedometer-chrome-158-pilot.json) |
| Installed Safari | 27.2 | [47.6](data/speedometer-safari-pilot.json) |
| Installed Ladybird | 2026.50.2 alpha | [18.5](data/speedometer-ladybird-pilot.json) |
| Chrome for Testing, December 2025 milestone | 143.0.7499.42 | [43.5](data/speedometer-cft-143.0.7499.42-pilot.json) |
| Chrome for Testing, December 2026 milestone | 159.0.8154.59 | [49.9](data/speedometer-cft-159.0.8154.59-pilot.json) |

Google's Chrome for Testing index carries the exact newer version and lacks the historical stable patch 143.0.7499.110. The pilot uses 143.0.7499.42 as an available same-milestone proxy and uses the same testing distribution at both endpoints. For an exact Chrome product comparison, source the historical signed enterprise package from an existing archive and verify its version and provenance. Safari 26.2 requires a compatible archived macOS installation with that Safari build. If the OS or GPU environment differs, identify it with the score. Ladybird's 2025 endpoint requires a release-mode build from the pinned commit. Record toolchain and dependency revisions for that build. [Archive URLs and hashes](data/benchmark-downloads.csv) · [Chrome for Testing archive](https://github.com/GoogleChromeLabs/chrome-for-testing) · [Mozilla release archive](https://archive.mozilla.org/pub/firefox/releases/) · [Apple Safari 26.2 notes](https://developer.apple.com/documentation/safari-release-notes/safari-26_2-release-notes)

The original Firefox 146.0 pilot was blocked by the first-run Terms of Use window. The five-run study uses isolated Firefox profiles after the tester completes that setup. [Initial attempt record](data/benchmark-attempts.csv)

### Publication run

1. Confirm exact app builds and architecture. Use a fresh unsigned-in test profile with default browser settings. Keep historical builds in a test environment and use them with the benchmark suites and local fixtures only. Record the OS image and the source of each binary.
2. Keep the Mac plugged in with a fixed power mode, monitor, display scaling, refresh rate, and matching content viewport. Close unrelated apps and run one foreground browser at a time. Record actual viewport and display conditions for every trial.
3. Use a warm-up and five measured runs for each build and suite. Rotate build order between rounds. Record individual scores and completion states, then report medians and ranges. Calculate year-over-year change for each suite as `100 × (current / previous − 1)`. Keep crash, timeout, and unsupported states with their error details. Export benchmark result JSON where available.
4. Use [Speedometer 3.1](https://browserbench.org/Speedometer3.1/) for web app responsiveness, [JetStream 3.0](https://browserbench.org/JetStream3.0/) for JS and WebAssembly, and [MotionMark 1.3.2](https://browserbench.org/MotionMark1.3.2/) for graphics. Pin suite versions across runs and publish each score in its own units.

To reproduce the pilot, start the matching local WebDriver on loopback. Run the command from this folder, adding `--binary` with the full executable path for a particular Chrome or Firefox build. For Safari, use `safaridriver` with remote automation available. For Ladybird, use the bundled `ladybird-driver` with a disposable profiles directory. ChromeDriver and GeckoDriver create temporary browser profiles. The runner opens the official benchmark, checks its minimum viewport, and saves the displayed score under a new filename.

```sh
python3 speedometer.py http://127.0.0.1:9515 chrome trial.json
```

## HTML and CSS compatibility

[MDN comparison](data/mdn-html-css.csv) covers 17 features and 51 browser-feature comparisons at the two release cutoffs using MDN Browser Compatibility Data 8.1.13. It includes the source support statements, partial and conditional support, and version thresholds. Five rows change status. For example, Firefox gains `anchor-name` and `field-sizing`, and Safari's recorded `@scope` support goes from partial to available. These are documented support records. [MDN Browser Compatibility Data](https://github.com/mdn/browser-compat-data)

[Ladybird WPT summary](data/ladybird-wpt-summary.csv) reports 1,212 shared HTML and CSS test paths drawn from two archived Linux nightly runs near the cutoff dates. For example, the number of fully passed subgrid paths goes from 39 to 106 of 112. A path counts as fully passed when its overall status is PASS or when its overall status is OK with one or more subtests and every subtest passes. Test content and subtest counts can change at the same path. The runs use different revisions of WPT and Linux, and their engine commits differ from the macOS endpoints above. Treat them as evidence of direction. [Run metadata](data/ladybird-wpt-runs.json) · [Per-path results](data/ladybird-wpt-tests.csv) · [WPT summary format](https://github.com/web-platform-tests/wpt.fyi/blob/main/api/README.md#results-summaries)

The [Servo–Ladybird comparison](data/servo-ladybird-wpt-summary.csv) uses the 1,211 test paths present across both snapshots of both engines. In the 2026 Linux archive, Servo fully passed 113 of 140 shared dialog tests and Ladybird passed 128. For subgrid the counts were 42 and 106 of 112. Both Servo runs and both Ladybird runs use independently archived builds and WPT revisions. [Per-path results](data/servo-ladybird-wpt-tests.csv) · [Servo run metadata](data/servo-wpt-runs.json)

For a matched local WPT study, check out a single WPT revision and execute the same HTML/CSS paths in each build on the Mac. Start with the seven areas in the Ladybird sample. Keep missing, skipped, timeout, and crash states in the denominator when showing the proportion of scheduled paths fully passed, and include counts alongside any percentage. Supplement results with a few visual checks covering dialog dismissal, container query layout, anchor positioning, and subgrid alignment. [Run WPT locally](https://web-platform-tests.org/running-tests/from-local-system.html)

To regenerate the data, extract `package/data.json` from the [MDN BCD 8.1.13 archive](https://registry.npmjs.org/@mdn/browser-compat-data/-/browser-compat-data-8.1.13.tgz). Save each `results_url` from `data/ladybird-wpt-runs.json` to a decompressed JSON file. Pass the older WPT summary first.

```sh
python3 compatibility.py /path/to/data.json > data/mdn-html-css.csv
python3 ladybird_wpt.py /path/to/old-wpt.json /path/to/current-wpt.json
```

## Browser features and maintenance

The [feature evidence](data/browser-features.csv) covers changes such as Chrome's vertical tabs, Firefox's picture-in-picture speed control, and Ladybird's native task manager. Each row cites its release note or product documentation. The sample tracks what changed and flags cases where the historical state is undocumented.

For comparable hands-on evidence, use the same test profile and fixtures at both endpoints. Open and restore a set of tabs, create a group, test a second profile, open a page in reader mode, use picture-in-picture on a local video, inspect and edit CSS in developer tools, and check extension availability and per-site privacy controls. Record whether each action works by default, after opt-in, or with an account, plus the exact steps and a screenshot where helpful. Distinguish shipping changes from operating-system or regional availability. Reuse those two snapshots for performance and WPT, and use dated release notes to explain the changes observed between them.

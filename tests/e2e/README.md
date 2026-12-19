# Browser end-to-end tests

Playwright (pytest-playwright) tests for the ClawBio skills that have a browser UI.
Every test can be recorded as a video, so a reviewer can watch Playwright drive the UI.

## What's covered

| File | Target | Covers |
|---|---|---|
| `test_data_extractor_ui.py` | `skills/data-extractor/web/` ("Get Me The Data"), real FastAPI server started per session | page load; upload via file picker, drag-and-drop, clipboard paste, JPEG; auto-detect (pending, 0 results, server error); drawing, resizing, deleting and renumbering boxes; extraction (results table, context disclosure, error bars, empty result, server error); cell edits sent to `/api/edit-cell`; per-figure CSV, all-CSV and JSON downloads checked by content; "Copy pd.DataFrame" code executed against pandas; Clear; bad file type, empty selection, unreadable images; keyboard-only flow; axe-core; mobile viewport |
| `test_pharmgx_report_ui.py` | HTML report from `clawbio run pharmgx --demo` (falls back to `skills/pharmgx-reporter/examples/demo_report.html`) | header, disclaimer, summary counts and table row counts against `result.json`; each collapsible section by mouse and keyboard; rsID links open in a new tab; axe-core; mobile viewport |

Plot detection and digitisation call Claude vision, so `/api/detect-plots` and
`/api/extract-image-region` are mocked with `page.route` using responses built
from the skill's own pydantic models. Upload, image serving and static files
use the real server. The chart image is a synthetic matplotlib bar chart.

Known app bugs are `xfail(strict=True)` tests whose reason names the bug, so
they turn red (XPASS) once the bug is fixed.

Any browser console error fails a test unless the test declares it with
`@pytest.mark.allow_console_errors(regex)`.

## Running locally

```bash
uv sync --extra e2e
uv run playwright install chromium        # once
uv run pytest tests/e2e -m e2e --video=on
```

Without `-m e2e` these tests are skipped, so a plain `uv run pytest` needs no browser.

- Videos land in `test-results/<test-name>/video.webm` (one folder per test).
  pytest-playwright wipes `test-results/` at the start of every pytest run.
- `E2E_SLOWMO_MS` sets the delay between actions (default 300 ms with
  `--video=on`, 0 otherwise). Use 500 for demo-quality videos.
- `--headed` shows the browser; `--tracing=retain-on-failure` keeps traces
  you can open with `uv run playwright show-trace`.
- `PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chrome` uses a preinstalled
  Chromium instead of the one `playwright install` downloads.
- index.html loads Tailwind from `cdn.tailwindcss.com`. When that host is
  unreachable the tests serve a small stub with the few utility classes the
  app's behaviour depends on, so videos recorded offline look unstyled.

To convert a video to mp4: `ffmpeg -i video.webm -c:v libx264 -pix_fmt yuv420p video.mp4`.

## Watching videos from CI

`.github/workflows/e2e-ui.yml` runs this suite on every pull request. Open the
run from the PR's checks, scroll to **Artifacts**, and download
`e2e-ui-videos` (one `video.webm` per test; any browser or VLC plays it) or
`e2e-ui-report` (JUnit XML).

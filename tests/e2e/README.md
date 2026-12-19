# Browser end-to-end tests

Playwright (pytest-playwright) tests for the ClawBio skills with a browser UI.
Every test can be recorded as a video, so a reviewer can watch Playwright drive the UI.

## What's covered

Synthetic charts are drawn with matplotlib at a fixed size and dpi, so the
tests know each chart's values **and** where its plot sits in image pixels.
Selections are dragged exactly around that plot, and the crop the browser
sends to the server is checked against it.

| File | Needs | Covers |
|---|---|---|
| `test_data_extractor_live.py` (marker `e2e_live`) | `E2E_LIVE_ANTHROPIC_API_KEY` | The real pipeline with no mocks: upload a bar chart (A–E = 3, 7.5, 2, 9, 5), a line chart and a bar chart with SD error bars; select the plot by drawing or by Auto-detect; Extract; table values within 5% of the axis range of ground truth, categories exact, error bars checked, CSV download equals the table, detected box overlaps the plot (IoU ≥ 0.6). |
| `test_data_extractor_ui.py` | nothing | Real server without a key. Full flow: upload, draw, extract, edit a cell, CSV/JSON/pandas exports. Also Auto-detect box placement, error-bar columns, drop/paste upload, resize/delete changing what is extracted, Clear, and the real "Claude unavailable" failures for detection and extraction. Also an empty model result, a rejected non-image, keyboard-only use and a phone viewport. |
| `test_pharmgx_report_ui.py` | nothing | The `pharmgx --demo` report shows the right content. Detected variants match `demo_patient.txt` genotypes. Gene diplotypes and phenotypes match `result.json`, and CYP2C9/VKORC1 match hand-derived CPIC calls. Avoid/caution/standard drug lists match the analysis. |

In `test_data_extractor_ui.py`, a successful model answer is the one state
that cannot be produced without a key. For it, the extraction response is
built with the server's own code (`digitizer._parse_tool_result` +
`validate_extraction` on a `report_extracted_data` tool input): the exact
JSON the server returns when Claude reads the chart perfectly. Everything
else hits the real server.

Known app bugs are `xfail(strict=True)` tests whose reason names the bug, so
they go red (XPASS) once the bug is fixed. Each one was reproduced by hand.
Any browser console error fails a test unless it is declared with
`@pytest.mark.allow_console_errors(regex)`.

## Running locally

```bash
uv sync --extra e2e --extra data-extractor
uv run playwright install chromium         # once
uv run pytest tests/e2e -m e2e --video=on  # live tests skip without a key
E2E_LIVE_ANTHROPIC_API_KEY=sk-ant-... uv run pytest tests/e2e -m e2e_live --video=on
```

Without `-m e2e` these tests are skipped, so a plain `uv run pytest` needs no browser.
The live key is read only from `E2E_LIVE_ANTHROPIC_API_KEY`. It is handed to
the server as `ANTHROPIC_API_KEY`, and no other `ANTHROPIC_*` variable from your
shell reaches the server.

- Videos are saved to `test-results/<test-name>/video.webm`. pytest-playwright
  wipes `test-results/` at the start of every pytest run.
- `E2E_SLOWMO_MS` sets the delay between actions. It defaults to 300 ms with
  `--video=on` and 0 otherwise.
- `--headed` shows the browser. `--tracing=retain-on-failure` keeps traces for
  `uv run playwright show-trace`.
- `PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chrome` uses a preinstalled Chromium.
- index.html loads the Tailwind v3 Play CDN. When `cdn.tailwindcss.com` is
  unreachable, the tests serve `assets/tailwind-data-extractor.css` instead.
  That file is a Tailwind v3 CLI build of the classes in `index.html` and
  `app.js`, and its header gives the command to regenerate it. Pages look the
  same either way.

To convert a video: `ffmpeg -i video.webm -c:v libx264 -pix_fmt yuv420p video.mp4`.

## Watching videos from CI

`.github/workflows/e2e-ui.yml` runs this suite on every pull request. The
`ANTHROPIC_API_KEY` repository secret enables the live tests. Open the run from
the PR's checks and scroll to **Artifacts**. Download `e2e-ui-videos` for one
`video.webm` per test (plays in any browser or VLC), or `e2e-ui-report` for the
JUnit XML.

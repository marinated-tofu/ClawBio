"""Live end-to-end tests: the real data-extractor pipeline, real Claude, no mocks.

Each test uploads a synthetic chart whose values are known, selects the plot
(by drawing exactly around it, or with Auto-detect), clicks Extract and checks
the numbers the app shows against ground truth.

Tolerance: every value must be within 5% of its axis range (0.5 on the 0-10
y axes, 0.35 on the 0-7 x axis), the error the digitiser's own prompts aim
under for clean charts. Category labels must match exactly.

These need ``E2E_LIVE_ANTHROPIC_API_KEY`` and skip without it. Each extraction
makes several sequential model calls, so the waits are long.
"""

from __future__ import annotations

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Page, expect

from .conftest import Chart
from .extractor_page import (
    assert_pct_box,
    box_button,
    boxes,
    download_text,
    draw_plot_box,
    open_app,
    parse_csv,
    read_table,
    region_result,
    upload,
)

pytestmark = [pytest.mark.e2e, pytest.mark.e2e_live]

MODEL_TIMEOUT_MS = 240_000
TOLERANCE = 0.05


def _tol(rng: tuple[float, float]) -> float:
    return TOLERANCE * (rng[1] - rng[0])


def extract_and_check(page: Page, chart: Chart) -> list[list[str]]:
    """Click Extract on box #1 and check the shown table against ground truth."""
    with page.expect_request("**/api/extract-image-region") as req:
        box_button(page, 0, "Extract").click()
    result = region_result(page)
    expect(result).to_be_visible(timeout=MODEL_TIMEOUT_MS)
    expect(page.get_by_text("Extraction failed")).to_have_count(0)
    rows = read_table(result)
    assert len(rows) == len(chart.y), rows

    y_tol = _tol(chart.y_range)
    for row, want_x, want_y in zip(rows, chart.x, chart.y, strict=True):
        if isinstance(want_x, str):
            assert row[0].strip().lower() == want_x.lower(), (row, want_x)
        else:
            assert abs(float(row[0]) - want_x) <= _tol(chart.x_range), (row, want_x)
        assert abs(float(row[1]) - want_y) <= y_tol, (row, want_y, y_tol)
    if chart.err:
        assert len(rows[0]) == 4, "error bar columns missing"
        for row, want_e in zip(rows, chart.err, strict=True):
            for got in row[2:]:
                assert abs(float(got) - want_e) <= y_tol, (row, want_e)

    # The CSV download carries exactly what the table shows.
    _, text = download_text(page, result.get_by_role("button", name="CSV"))
    csv_rows = parse_csv(text)[1:]
    assert [r[1:] for r in csv_rows] == rows
    return req.value.post_data_json


@pytest.fixture
def live(page: Page, live_extractor_url: str) -> Page:
    open_app(page, live_extractor_url)
    return page


@pytest.mark.parametrize("name", ["bar", "line", "errorbar"])
def test_live_extract_drawn_plot_matches_ground_truth(
    live: Page, charts, name: str
) -> None:
    chart = charts[name]
    upload(live, chart.path)
    draw_plot_box(live, chart)
    expect(boxes(live)).to_have_count(1)
    sent = extract_and_check(live, chart)
    assert_pct_box(sent, chart)


def test_live_auto_detect_then_extract(live: Page, charts) -> None:
    """Auto-detect must find the one plot, roughly where it is, and extract it."""
    chart = charts["bar"]
    upload(live, chart.path)
    live.get_by_role("button", name="Auto-detect plots").click()
    expect(live.get_by_text("1 plot(s) detected and added")).to_be_visible(
        timeout=MODEL_TIMEOUT_MS
    )

    # Detected box overlaps the true plot box (intersection over union >= 0.6).
    g = live.get_by_role("img", name="Uploaded image").bounding_box()
    b = boxes(live).first.bounding_box()
    px, py, pw, ph = chart.plot_box_pct()
    det = (
        (b["x"] - g["x"]) / g["width"] * 100,
        (b["y"] - g["y"]) / g["height"] * 100,
        b["width"] / g["width"] * 100,
        b["height"] / g["height"] * 100,
    )
    ix = max(0.0, min(px + pw, det[0] + det[2]) - max(px, det[0]))
    iy = max(0.0, min(py + ph, det[1] + det[3]) - max(py, det[1]))
    inter = ix * iy
    iou = inter / (pw * ph + det[2] * det[3] - inter)
    assert iou >= 0.6, (
        f"detected box {det} vs plot {chart.plot_box_pct()}: IoU {iou:.2f}"
    )

    extract_and_check(live, chart)

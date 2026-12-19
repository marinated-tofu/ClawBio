"""Browser tests for the data-extractor web UI ("Get Me The Data").

The real FastAPI server handles upload, image serving and static files. Plot
detection and digitisation call Claude vision, so those two endpoints (and the
fire-and-forget cell-edit PATCH, whose server store the mock never fills) are
mocked at the network layer with ``page.route``; responses are built from the
skill's own pydantic models so they match the real schema.
"""

from __future__ import annotations

import base64
import csv
import io
import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Page, Route, expect

from .conftest import CHART_CATEGORIES, CHART_VALUES, REPO_ROOT

pytestmark = pytest.mark.e2e

_SKILL_ROOT = REPO_ROOT / "skills" / "data-extractor"
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))
from data_extractor_core.models import (
    Confidence,
    DataSeries,
    ExtractedData,
    PlotType,
)

DETECTED_BOX = {
    "label": "a",
    "type": "bar",
    "title": "bars",
    "x_pct": 10,
    "y_pct": 10,
    "w_pct": 60,
    "h_pct": 60,
}


def extraction(title: str = "Synthetic expression by group", **overrides) -> list[dict]:
    data = ExtractedData(
        figure_id="synthetic_region",
        plot_type=PlotType.BAR,
        title=title,
        x_label="Group",
        y_label="Expression",
        y_unit="a.u.",
        series=[
            DataSeries(
                name="Series 1",
                x_values=list(CHART_CATEGORIES),
                y_values=list(CHART_VALUES),
            )
        ],
        confidence=Confidence.HIGH,
        legend_text="Bars show synthetic values",
        text_mentions=["Group D is highest"],
        **overrides,
    )
    return [data.model_dump(mode="json")]


def fulfill_json(route: Route, body, status: int = 200) -> None:
    route.fulfill(status=status, content_type="application/json", body=json.dumps(body))


# ---------------------------------------------------------------- helpers


def open_app(page: Page, url: str) -> None:
    page.goto(url)
    expect(page.get_by_role("heading", name="Get Me The Data", level=1)).to_be_visible()


def upload_via_chooser(page: Page, path: Path) -> None:
    with page.expect_file_chooser() as fc:
        page.get_by_text("Drop an image here").click()
    fc.value.set_files(str(path))
    expect(page.get_by_text("Image loaded. Draw boxes around plots")).to_be_visible()
    expect(page.get_by_role("img", name="Uploaded image")).to_be_visible()


def image_loaded(page: Page) -> None:
    img = page.get_by_role("img", name="Uploaded image")
    expect(img).to_have_js_property("complete", True)
    page.wait_for_function("document.getElementById('main-image').naturalWidth > 0")


def draw_box(page: Page, x0: float, y0: float, x1: float, y1: float) -> None:
    """Drag on the image, coordinates as fractions of the image size."""
    bb = page.get_by_role("img", name="Uploaded image").bounding_box()
    assert bb
    page.mouse.move(bb["x"] + bb["width"] * x0, bb["y"] + bb["height"] * y0)
    page.mouse.down()
    page.mouse.move(bb["x"] + bb["width"] * x1, bb["y"] + bb["height"] * y1, steps=8)
    page.mouse.up()


def boxes(page: Page):
    return page.locator("#plot-boxes-layer .plot-box")


def results_section(page: Page):
    return page.locator("section").filter(
        has=page.get_by_role("heading", name="Extracted Data")
    )


def mock_detect(page: Page, plots: list[dict]) -> None:
    page.route("**/api/detect-plots/*", lambda r: fulfill_json(r, {"plots": plots}))


def mock_extract(page: Page, body=None) -> list[dict]:
    calls: list[dict] = []

    def handle(route: Route) -> None:
        calls.append(route.request.post_data_json)
        fulfill_json(route, body if body is not None else extraction())

    page.route("**/api/extract-image-region", handle)
    return calls


@pytest.fixture
def app(page: Page, extractor_url: str) -> Page:
    open_app(page, extractor_url)
    return page


@pytest.fixture
def loaded(app: Page, chart_png: Path) -> Page:
    upload_via_chooser(app, chart_png)
    image_loaded(app)
    return app


# ---------------------------------------------------------------- page load


def test_page_loads_with_drop_zone_and_hidden_panels(app: Page) -> None:
    expect(app).to_have_title("Get Me The Data")
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    expect(app.get_by_text("PNG, JPG, or paste from clipboard")).to_be_visible()
    expect(app.get_by_role("heading", name="Image")).to_be_hidden()
    expect(app.get_by_role("heading", name="Extracted Data")).to_be_hidden()
    expect(app.get_by_role("button", name="Auto-detect plots")).to_be_hidden()


# ---------------------------------------------------------------- main flow


def test_full_flow_upload_detect_extract_edit_export(
    loaded: Page, chart_png: Path, context
) -> None:
    page = loaded
    context.grant_permissions(["clipboard-read", "clipboard-write"])

    # The real server converted and re-serves the upload at its true size.
    size = page.evaluate(
        "[document.getElementById('main-image').naturalWidth, document.getElementById('main-image').naturalHeight]"
    )
    assert size == [600, 400]

    mock_detect(page, [DETECTED_BOX])
    calls = mock_extract(page)
    edits: list[dict] = []
    page.route(
        "**/api/edit-cell",
        lambda r: (
            edits.append(r.request.post_data_json),
            fulfill_json(r, {"ok": True}),
        ),
    )

    page.get_by_role("button", name="Auto-detect plots").click()
    expect(page.get_by_text("1 plot(s) detected and added")).to_be_visible()
    expect(boxes(page)).to_have_count(1)
    expect(boxes(page).first.get_by_text("#1")).to_be_visible()

    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(boxes(page).first).to_have_class(re.compile(r"\bdone\b"))
    assert calls[0]["crop_x_pct"] == 10 and calls[0]["crop_w_pct"] == 60
    assert len(calls[0]["image_id"]) == 12

    region = page.locator("#page-results")
    expect(region.get_by_text("Region #1")).to_be_visible()
    expect(region.get_by_text("Synthetic expression by group")).to_be_visible()
    expect(region.get_by_text("1 series, 5 pts")).to_be_visible()
    expect(region.get_by_text("high", exact=False).first).to_be_visible()
    cells = region.get_by_role("textbox")
    expect(cells).to_have_count(10)
    expect(cells.nth(1)).to_have_value("3")
    expect(cells.nth(7)).to_have_value("9")
    expect(region.locator("svg").first).to_be_visible()
    expect(results_section(page)).to_be_visible()

    # Extraction context disclosure.
    summary = region.get_by_text("Extraction context (legend & mentions)")
    expect(region.get_by_text("Group D is highest")).to_be_hidden()
    summary.click()
    expect(region.get_by_text("Group D is highest")).to_be_visible()

    # Edit a cell: value posted to the server and used by later exports.
    with page.expect_request("**/api/edit-cell"):
        cells.nth(3).fill("7.5")
        cells.nth(3).press("Enter")
    assert edits == [
        {
            "image_id": calls[0]["image_id"],
            "result_index": 0,
            "series_index": 0,
            "field": "y_values",
            "point_index": 1,
            "value": 7.5,
        }
    ]

    # Per-figure CSV.
    with page.expect_download() as dl:
        region.get_by_role("button", name="CSV").click()
    assert dl.value.suggested_filename == "Synthetic_expression_by_group.csv"
    rows = list(csv.reader(io.StringIO(Path(dl.value.path()).read_text())))
    assert rows[0] == ["series", "Group", "Expression"]
    assert rows[1:] == [
        ["Series 1", c, f"{v:g}"] for c, v in zip(CHART_CATEGORIES, [3, 7.5, 2, 9, 5])
    ]

    # Export all: CSV and JSON.
    section = results_section(page)
    with page.expect_download() as dl:
        section.get_by_role("button", name="CSV", exact=True).click()
    assert dl.value.suggested_filename == "extracted_data.csv"
    rows = list(csv.DictReader(io.StringIO(Path(dl.value.path()).read_text())))
    assert [r["x"] for r in rows] == CHART_CATEGORIES
    assert [float(r["y"]) for r in rows] == [3, 7.5, 2, 9, 5]
    assert {r["plot_type"] for r in rows} == {"bar"}

    with page.expect_download() as dl:
        section.get_by_role("button", name="JSON").click()
    assert dl.value.suggested_filename == "extracted_data.json"
    exported = json.loads(Path(dl.value.path()).read_text())
    assert exported[0]["series"][0]["y_values"] == [3, 7.5, 2, 9, 5]
    assert exported[0]["title"] == "Synthetic expression by group"

    # Copy pandas code: alert confirms, clipboard holds runnable code.
    with page.expect_event("dialog") as dialog:
        section.get_by_role("button", name="Copy pd.DataFrame").click()
    assert dialog.value.message == "DataFrame code copied to clipboard!"
    dialog.value.accept()
    clip = page.evaluate("navigator.clipboard.readText()")
    namespace: dict = {}
    pd = pytest.importorskip("pandas")
    exec(clip, namespace)  # noqa: S102 - code the app generated from synthetic values
    df = namespace["df_fig0_series_1"]
    assert list(df["Group"]) == CHART_CATEGORIES
    assert list(df["Expression"]) == [3, 7.5, 2, 9, 5]
    assert isinstance(df, pd.DataFrame)


# ---------------------------------------------------------------- other upload paths


def _file_payload(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


_MAKE_FILE_JS = """([b64, name, type]) => {
    const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    const dt = new DataTransfer();
    dt.items.add(new File([bytes], name, {type}));
    return dt;
}"""


def test_drag_and_drop_upload(app: Page, chart_png: Path) -> None:
    dt = app.evaluate_handle(
        _MAKE_FILE_JS, [_file_payload(chart_png), "dropped.png", "image/png"]
    )
    zone = app.locator("#drop-zone")
    zone.dispatch_event("dragover", {"dataTransfer": dt})
    expect(zone).to_have_class(re.compile(r"\bdragover\b"))
    zone.dispatch_event("dragleave")
    expect(zone).not_to_have_class(re.compile(r"\bdragover\b"))
    zone.dispatch_event("drop", {"dataTransfer": dt})
    expect(app.get_by_text("Image loaded. Draw boxes around plots")).to_be_visible()
    expect(app.get_by_role("img", name="Uploaded image")).to_be_visible()
    expect(app.get_by_text("Drop an image here")).to_be_hidden()


def test_dropping_a_non_image_file_is_ignored(app: Page) -> None:
    uploads: list[str] = []
    app.on(
        "request",
        lambda r: uploads.append(r.url) if "/api/upload-image" in r.url else None,
    )
    dt = app.evaluate_handle(
        _MAKE_FILE_JS,
        [base64.b64encode(b"a,b\n1,2\n").decode(), "data.csv", "text/csv"],
    )
    app.locator("#drop-zone").dispatch_event("drop", {"dataTransfer": dt})
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    expect(app.get_by_role("img", name="Uploaded image")).to_be_hidden()
    assert uploads == []


def test_paste_image_from_clipboard(app: Page, chart_png: Path) -> None:
    app.evaluate(
        """([b64]) => {
            const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            const dt = new DataTransfer();
            dt.items.add(new File([bytes], 'pasted.png', {type: 'image/png'}));
            document.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt}));
        }""",
        [_file_payload(chart_png)],
    )
    expect(app.get_by_text("Image loaded. Draw boxes around plots")).to_be_visible()
    expect(app.get_by_role("img", name="Uploaded image")).to_be_visible()


def test_jpeg_upload_is_accepted(app: Page, chart_png: Path, tmp_path: Path) -> None:
    from PIL import Image

    jpg = tmp_path / "chart.jpg"
    Image.open(chart_png).convert("RGB").save(jpg, quality=90)
    upload_via_chooser(app, jpg)
    image_loaded(app)


# ---------------------------------------------------------------- drawing boxes


def test_draw_resize_and_delete_boxes(loaded: Page) -> None:
    page = loaded
    # A drag under 20 px is treated as a click, not a box.
    draw_box(page, 0.50, 0.50, 0.51, 0.51)
    expect(boxes(page)).to_have_count(0)

    draw_box(page, 0.05, 0.05, 0.45, 0.40)
    draw_box(page, 0.55, 0.05, 0.95, 0.40)
    expect(boxes(page)).to_have_count(2)
    expect(boxes(page).nth(0).get_by_text("#1")).to_be_visible()
    expect(boxes(page).nth(1).get_by_text("#2")).to_be_visible()

    second = boxes(page).nth(1)
    after = second.bounding_box()

    # Resize it from the south-east handle.
    handle = second.locator(".box-handle.se")
    expect(handle).to_be_in_viewport()
    hb = handle.bounding_box()
    page.mouse.move(hb["x"] + 5, hb["y"] + 5)
    page.mouse.down()
    page.mouse.move(hb["x"] - 35, hb["y"] - 25, steps=6)
    page.mouse.up()
    resized = second.bounding_box()
    assert resized["width"] == pytest.approx(after["width"] - 40, abs=2)
    assert resized["height"] == pytest.approx(after["height"] - 30, abs=2)

    # Delete box 1: box 2 is renumbered to #1.
    boxes(page).nth(0).get_by_role("button", name="×").click()
    expect(boxes(page)).to_have_count(1)
    expect(boxes(page).first.get_by_text("#1")).to_be_visible()


@pytest.mark.xfail(
    strict=True,
    reason="app bug: #draw-layer is stacked above #plot-boxes-layer, so dragging a "
    "box's body starts a new selection instead of moving the box (handles and "
    "buttons sit above it via z-index and still work)",
)
def test_moved_box_coordinates_are_sent_to_extraction(loaded: Page) -> None:
    page = loaded
    calls = mock_extract(page)
    draw_box(page, 0.10, 0.10, 0.50, 0.50)
    box = boxes(page).first
    bb = box.bounding_box()
    img = page.get_by_role("img", name="Uploaded image").bounding_box()
    page.mouse.move(bb["x"] + 20, bb["y"] + 20)
    page.mouse.down()
    page.mouse.move(bb["x"] + 20 + img["width"] * 0.2, bb["y"] + 20, steps=6)
    page.mouse.up()
    expect(boxes(page)).to_have_count(1)
    box.get_by_role("button", name="Extract").click()
    expect(page.get_by_text("Region #1")).to_be_visible()
    assert calls[0]["crop_x_pct"] == pytest.approx(30, abs=1)
    assert calls[0]["crop_y_pct"] == pytest.approx(10, abs=1)
    assert calls[0]["crop_w_pct"] == pytest.approx(40, abs=1)


def test_deleting_a_box_removes_its_result(loaded: Page) -> None:
    page = loaded
    mock_extract(page)
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(page.get_by_text("Region #1")).to_be_visible()
    boxes(page).first.get_by_role("button", name="×").click()
    expect(boxes(page)).to_have_count(0)
    expect(page.get_by_text("Region #1")).to_be_hidden()


def test_clear_returns_to_drop_zone(loaded: Page) -> None:
    page = loaded
    mock_extract(page)
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(results_section(page)).to_be_visible()
    page.get_by_role("button", name="Clear").click()
    expect(page.get_by_text("Drop an image here")).to_be_visible()
    expect(page.get_by_role("heading", name="Image")).to_be_hidden()
    expect(results_section(page)).to_be_hidden()
    expect(boxes(page)).to_have_count(0)
    expect(page.locator("#image-upload")).to_have_value("")


@pytest.mark.xfail(
    strict=True,
    reason="app bug: clearImage() resets _drawingInitialized but leaves the old "
    "draw-layer listeners attached, so after Clear + re-upload every drag adds two boxes",
)
def test_drawing_after_clear_and_reupload_adds_one_box(
    loaded: Page, chart_png: Path
) -> None:
    page = loaded
    page.get_by_role("button", name="Clear").click()
    upload_via_chooser(page, chart_png)
    image_loaded(page)
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    expect(boxes(page)).to_have_count(1, timeout=2000)


# ---------------------------------------------------------------- detection states


def test_auto_detect_disables_button_while_pending(loaded: Page) -> None:
    page = loaded
    pending: list[Route] = []
    page.route("**/api/detect-plots/*", lambda r: pending.append(r))
    button = page.get_by_role("button", name="Auto-detect plots")
    button.click()
    expect(page.get_by_text("Auto-detecting plots...")).to_be_visible()
    expect(button).to_be_disabled()
    assert len(pending) == 1
    fulfill_json(
        pending[0],
        {"plots": [DETECTED_BOX, {**DETECTED_BOX, "x_pct": 72, "w_pct": 20}]},
    )
    expect(page.get_by_text("2 plot(s) detected and added")).to_be_visible()
    expect(button).to_be_enabled()
    expect(boxes(page)).to_have_count(2)


def test_auto_detect_with_no_plots(loaded: Page) -> None:
    mock_detect(loaded, [])
    loaded.get_by_role("button", name="Auto-detect plots").click()
    expect(loaded.get_by_text("0 plot(s) detected and added")).to_be_visible()
    expect(boxes(loaded)).to_have_count(0)


@pytest.mark.allow_console_errors(r"status of 500")
def test_auto_detect_server_error_is_reported(loaded: Page) -> None:
    loaded.route(
        "**/api/detect-plots/*",
        lambda r: fulfill_json(r, {"detail": "vision model unavailable"}, 500),
    )
    button = loaded.get_by_role("button", name="Auto-detect plots")
    button.click()
    expect(
        loaded.get_by_text("Detection failed: vision model unavailable")
    ).to_be_visible()
    expect(button).to_be_enabled()


@pytest.mark.allow_console_errors(r"status of 500")
def test_extraction_server_error_is_reported(loaded: Page) -> None:
    page = loaded
    page.route(
        "**/api/extract-image-region",
        lambda r: fulfill_json(r, {"detail": "Extraction failed: boom"}, 500),
    )
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(
        page.get_by_text("Extraction failed: Extraction failed: boom")
    ).to_be_visible()
    expect(boxes(page).first).not_to_have_class(re.compile(r"\bextracting\b"))
    expect(results_section(page)).to_be_hidden()


def test_extraction_with_no_series_shows_empty_state(loaded: Page) -> None:
    page = loaded
    empty = extraction()
    empty[0]["series"] = []
    mock_extract(page, empty)
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(page.get_by_text("No data extracted")).to_be_visible()


def test_error_bars_get_their_own_columns(loaded: Page) -> None:
    page = loaded
    body = extraction()
    body[0]["series"][0]["error_bars_lower"] = [0.5] * 5
    body[0]["series"][0]["error_bars_upper"] = [0.7] * 5
    mock_extract(page, body)
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    region = page.locator("#page-results")
    expect(region.get_by_role("columnheader", name="Err-")).to_be_visible()
    expect(region.get_by_role("columnheader", name="Err+")).to_be_visible()
    expect(region.get_by_role("textbox")).to_have_count(20)
    with page.expect_download() as dl:
        region.get_by_role("button", name="CSV").click()
    rows = list(csv.reader(io.StringIO(Path(dl.value.path()).read_text())))
    assert rows[0] == ["series", "Group", "Expression", "error_lower", "error_upper"]
    assert rows[1] == ["Series 1", "A", "3", "0.5", "0.7"]


@pytest.mark.allow_console_errors(r"status of 404")  # the injected <img src=x>
@pytest.mark.xfail(
    strict=True,
    reason="app bug: extraction results (title, notes, legend, series names) are "
    "inserted with innerHTML unescaped, so text read from an image can run script",
)
def test_extracted_text_is_rendered_as_text_not_html(loaded: Page) -> None:
    page = loaded
    payload = '<img src=x onerror="window.__xss=1">'
    mock_extract(page, extraction(title=payload))
    draw_box(page, 0.10, 0.10, 0.60, 0.60)
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(page.get_by_text("Region #1")).to_be_visible()
    assert page.evaluate("window.__xss") is None
    expect(page.get_by_text(payload)).to_be_visible()


# ---------------------------------------------------------------- upload errors


@pytest.mark.allow_console_errors(r"status of 400")
def test_non_image_upload_is_rejected(app: Page, tmp_path: Path) -> None:
    bad = tmp_path / "notes.txt"
    bad.write_text("not an image")
    with app.expect_response("**/api/upload-image") as resp:
        app.locator("#image-upload").set_input_files(str(bad))
    assert resp.value.status == 400
    # The drop section stays; the status line lives in the hidden viewer.
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    expect(app.locator("#viewer-status")).to_have_text(
        "Upload failed: File must be an image"
    )


def test_empty_selection_does_nothing(app: Page) -> None:
    uploads: list[str] = []
    app.on("request", lambda r: uploads.append(r.url) if "/api/" in r.url else None)
    app.locator("#image-upload").set_input_files([])
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    expect(app.get_by_role("img", name="Uploaded image")).to_be_hidden()
    assert uploads == []


@pytest.mark.xfail(
    strict=True,
    reason="app bug: server.py passes unreadable images straight to PIL, so an empty "
    "or corrupt image returns HTTP 500 instead of 400",
)
@pytest.mark.allow_console_errors(r"status of 500")
@pytest.mark.parametrize(
    "content", [b"", b"\x89PNG\r\n\x1a\n not really a png"], ids=["empty", "corrupt"]
)
def test_unreadable_image_upload_gets_a_client_error(
    app: Page, tmp_path: Path, content: bytes
) -> None:
    bad = tmp_path / "broken.png"
    bad.write_bytes(content)
    with app.expect_response("**/api/upload-image") as resp:
        app.locator("#image-upload").set_input_files(str(bad))
    expect(app.locator("#viewer-status")).to_contain_text("Upload failed")
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    assert resp.value.status == 400


# ---------------------------------------------------------------- accessibility


def axe_violations(page: Page, impacts=("critical", "serious")) -> list[dict]:
    """Run the axe-core bundled with axe-playwright-python (no network).

    color-contrast is off: most colours come from the Tailwind CDN, which is
    stubbed when offline, so the result would depend on the network.
    """
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    results = axe_mod.Axe().run(
        page,
        options={
            "runOnly": ["wcag2a", "wcag2aa"],
            "rules": {"color-contrast": {"enabled": False}},
        },
    )
    return [
        {
            "id": v["id"],
            "impact": v["impact"],
            "nodes": [n["html"] for n in v["nodes"]][:2],
        }
        for v in results.response["violations"]
        if v["impact"] in impacts
    ]


def test_keyboard_drives_detection_and_extraction(loaded: Page) -> None:
    page = loaded
    mock_detect(page, [DETECTED_BOX])
    mock_extract(page)
    clear = page.get_by_role("button", name="Clear")
    detect = page.get_by_role("button", name="Auto-detect plots")
    clear.focus()
    page.keyboard.press("Tab")
    expect(detect).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.get_by_text("1 plot(s) detected and added")).to_be_visible()
    # Box buttons are real <button>s, so Tab reaches them next.
    page.keyboard.press("Tab")
    extract = boxes(page).first.get_by_role("button", name="Extract")
    expect(extract).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.get_by_text("Region #1")).to_be_visible()
    page.keyboard.press("Tab")
    expect(boxes(page).first.get_by_role("button", name="×")).to_be_focused()
    page.keyboard.press("Space")
    expect(boxes(page)).to_have_count(0)


@pytest.mark.xfail(
    strict=True,
    reason="app bug: the upload drop zone is a <div onclick> with no tabindex or "
    "role and the file input is display:none, so keyboard users cannot open the "
    "file picker",
)
def test_upload_is_reachable_by_keyboard(app: Page) -> None:
    app.locator("body").focus()
    for _ in range(5):
        app.keyboard.press("Tab")
        focused = app.evaluate("document.activeElement.id")
        if focused in ("drop-zone", "image-upload"):
            break
    with app.expect_file_chooser(timeout=2000):
        app.keyboard.press("Enter")


def test_axe_landing_page(app: Page) -> None:
    violations = axe_violations(app)
    assert violations == [], violations


@pytest.mark.xfail(
    strict=True,
    reason="app bug: the editable data-table cells are <input>s with no label or "
    "aria-label (axe rule 'label')",
)
def test_axe_after_extraction(loaded: Page) -> None:
    page = loaded
    mock_detect(page, [DETECTED_BOX])
    mock_extract(page)
    page.get_by_role("button", name="Auto-detect plots").click()
    boxes(page).first.get_by_role("button", name="Extract").click()
    expect(results_section(page)).to_be_visible()
    violations = axe_violations(page)
    assert violations == [], violations


# ---------------------------------------------------------------- mobile


MOBILE = {"width": 390, "height": 844}


@pytest.mark.browser_context_args(
    viewport=MOBILE,
    record_video_size=MOBILE,
    is_mobile=True,
    has_touch=True,
    device_scale_factor=2,
)
def test_mobile_viewport_upload_and_detect(
    page: Page, extractor_url: str, chart_png: Path
) -> None:
    open_app(page, extractor_url)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    upload_via_chooser(page, chart_png)
    image_loaded(page)
    mock_detect(page, [DETECTED_BOX])
    page.get_by_role("button", name="Auto-detect plots").tap()
    expect(page.get_by_text("1 plot(s) detected and added")).to_be_visible()
    expect(boxes(page).first.get_by_role("button", name="Extract")).to_be_visible()

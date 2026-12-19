"""Browser tests for the data-extractor web UI ("Get Me The Data"), no AI needed.

The real FastAPI server runs with no model credentials. Upload, image serving,
static files and the "Claude unavailable" failures are all real. The one thing
this suite cannot produce without a key is a successful model answer; where a
test needs one, ``/api/detect-plots`` or ``/api/extract-image-region`` is
fulfilled with a body built by the server's own code path
(``digitizer._parse_tool_result`` + ``validate_extraction`` on a
``report_extracted_data`` tool input), i.e. exactly what the server returns
when Claude reads the chart perfectly. test_data_extractor_live.py runs the
same flow against the real model.
"""

from __future__ import annotations

import json
import re

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Page, Route, expect

from .conftest import Chart
from .extractor_page import (
    assert_pct_box,
    box_button,
    boxes,
    download_text,
    draw_box,
    draw_plot_box,
    open_app,
    parse_csv,
    read_table,
    region_result,
    results_section,
    to_screen,
    upload,
)

pytestmark = pytest.mark.e2e


# ---------------------------------------------------------------- realistic AI responses


def ai_extraction(image_id: str, chart: Chart, **overrides) -> list[dict]:
    """What /api/extract-image-region returns when Claude reads ``chart`` exactly."""
    from data_extractor_core.digitizer import _parse_tool_result, validate_extraction

    series = {
        "name": chart.series_name,
        "x_values": list(chart.x),
        "y_values": list(chart.y),
    }
    if chart.err:
        series["error_bars_lower"] = list(chart.err)
        series["error_bars_upper"] = list(chart.err)
    tool_input = {
        "plot_type": "line" if chart.name == "line" else "bar",
        "title": f"Synthetic {chart.name} chart",
        "x_label": chart.x_label,
        "y_label": chart.y_label,
        "y_min": chart.y_range[0],
        "y_max": chart.y_range[1],
        "x_scale": "linear",
        "y_scale": "linear",
        "series": [series],
        "confidence": "high",
        "notes": None,
        **overrides,
    }
    result = validate_extraction(
        _parse_tool_result(tool_input, f"{image_id}_region"), {}
    )
    return [result.model_dump(mode="json")]


def ai_detection(chart: Chart) -> dict:
    """What /api/detect-plots returns when Claude boxes ``chart``'s plot exactly."""
    x, y, w, h = chart.plot_box_pct()
    return {
        "plots": [
            {
                "label": "a",
                "type": "bar",
                "title": chart.name,
                "x_pct": x,
                "y_pct": y,
                "w_pct": w,
                "h_pct": h,
            }
        ]
    }


def fulfill_json(route: Route, body, status: int = 200) -> None:
    route.fulfill(status=status, content_type="application/json", body=json.dumps(body))


def mock_extraction(page: Page, chart: Chart, **overrides) -> list[dict]:
    """Answer extraction like a perfect model; record each request body."""
    sent: list[dict] = []

    def handle(route: Route) -> None:
        body = route.request.post_data_json
        sent.append(body)
        fulfill_json(route, ai_extraction(body["image_id"], chart, **overrides))

    page.route("**/api/extract-image-region", handle)
    return sent


@pytest.fixture
def app(page: Page, extractor_url: str) -> Page:
    open_app(page, extractor_url)
    return page


# ---------------------------------------------------------------- main flow


def test_full_flow_draw_extract_edit_export(app: Page, charts, context) -> None:
    """Upload a chart, select its plot, extract, correct a value, export it."""
    page, chart = app, charts["bar"]
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    upload(page, chart.path)
    # The server re-serves the upload at its true size, and it is all on screen.
    img = page.get_by_role("img", name="Uploaded image")
    assert img.evaluate("i => [i.naturalWidth, i.naturalHeight]") == [
        chart.width,
        chart.height,
    ]
    expect(img).to_be_in_viewport(ratio=1)

    sent = mock_extraction(page, chart)
    edits: list[dict] = []
    page.route(
        "**/api/edit-cell",
        lambda r: (
            edits.append(r.request.post_data_json),
            fulfill_json(r, {"ok": True}),
        ),
    )

    draw_plot_box(page, chart)
    expect(boxes(page)).to_have_count(1)
    # The drawn box sits exactly on the chart's plot area.
    want = to_screen(page, chart.plot_box)
    got = boxes(page).first.bounding_box()
    for k in ("x", "y", "width", "height"):
        assert got[k] == pytest.approx(want[k], abs=3), k

    box_button(page, 0, "Extract").click()
    result = region_result(page)
    expect(result).to_be_visible()
    expect(boxes(page).first).to_have_class(re.compile(r"\bdone\b"))
    assert len(sent) == 1
    assert_pct_box(sent[0], chart)

    result.scroll_into_view_if_needed()
    expect(result.get_by_text("Synthetic bar chart")).to_be_visible()
    expect(result.get_by_text("1 series, 5 pts")).to_be_visible()
    assert read_table(result) == [
        [x, f"{y:g}"] for x, y in zip(chart.x, chart.y, strict=True)
    ]

    # Correct B from 7.5 to 7.4: sent to the server and used by every export.
    cell = result.get_by_role("textbox").nth(3)
    with page.expect_request("**/api/edit-cell"):
        cell.fill("7.4")
        cell.press("Enter")
    assert edits == [
        {
            "image_id": sent[0]["image_id"],
            "result_index": 0,
            "series_index": 0,
            "field": "y_values",
            "point_index": 1,
            "value": 7.4,
        }
    ]
    expected_y = [3, 7.4, 2, 9, 5]

    name, text = download_text(page, result.get_by_role("button", name="CSV"))
    assert name.endswith(".csv")
    assert parse_csv(text) == [["series", "Group", "Expression"]] + [
        ["Series 1", x, f"{y:g}"] for x, y in zip(chart.x, expected_y, strict=True)
    ]

    section = results_section(page)
    section.scroll_into_view_if_needed()
    expect(section).to_be_visible()
    name, text = download_text(
        page, section.get_by_role("button", name="CSV", exact=True)
    )
    assert name == "extracted_data.csv"
    rows = parse_csv(text)
    assert rows[0] == [
        "figure_id",
        "plot_type",
        "series",
        "x",
        "y",
        "error_lower",
        "error_upper",
    ]
    assert [(r[3], float(r[4])) for r in rows[1:]] == list(
        zip(chart.x, expected_y, strict=True)
    )

    name, text = download_text(page, section.get_by_role("button", name="JSON"))
    assert name == "extracted_data.json"
    assert json.loads(text)[0]["series"][0]["y_values"] == expected_y

    with page.expect_event("dialog") as dialog:
        section.get_by_role("button", name="Copy pd.DataFrame").click()
    assert dialog.value.message == "DataFrame code copied to clipboard!"
    dialog.value.accept()
    pd = pytest.importorskip("pandas")
    namespace: dict = {}
    exec(page.evaluate("navigator.clipboard.readText()"), namespace)  # noqa: S102 - app-generated
    df = namespace["df_fig0_series_1"]
    assert isinstance(df, pd.DataFrame)
    assert list(df["Group"]) == chart.x
    assert list(df["Expression"]) == expected_y


def test_auto_detect_places_box_on_the_plot(app: Page, charts) -> None:
    """A detected plot becomes a box over the chart, and Extract crops that region."""
    page, chart = app, charts["line"]
    upload(page, chart.path)
    page.route("**/api/detect-plots/*", lambda r: fulfill_json(r, ai_detection(chart)))
    sent = mock_extraction(page, chart)
    page.get_by_role("button", name="Auto-detect plots").click()
    expect(page.get_by_text("1 plot(s) detected and added")).to_be_visible()
    want = to_screen(page, chart.plot_box)
    got = boxes(page).first.bounding_box()
    for k in ("x", "y", "width", "height"):
        assert got[k] == pytest.approx(want[k], abs=3), k
    box_button(page, 0, "Extract").click()
    result = region_result(page)
    expect(result).to_be_visible()
    assert_pct_box(sent[0], chart, tol=0.01)
    assert read_table(result) == [
        [f"{x:g}", f"{y:g}"] for x, y in zip(chart.x, chart.y, strict=True)
    ]


def test_error_bars_shown_and_exported(app: Page, charts) -> None:
    page, chart = app, charts["errorbar"]
    upload(page, chart.path)
    mock_extraction(page, chart)
    draw_plot_box(page, chart)
    box_button(page, 0, "Extract").click()
    result = region_result(page)
    expect(result.get_by_role("columnheader", name="Err+")).to_be_visible()
    assert read_table(result) == [
        [x, f"{y:g}", f"{e:g}", f"{e:g}"]
        for x, y, e in zip(chart.x, chart.y, chart.err, strict=True)
    ]
    _, text = download_text(page, result.get_by_role("button", name="CSV"))
    assert parse_csv(text)[0] == [
        "series",
        "Treatment",
        "Score",
        "error_lower",
        "error_upper",
    ]
    assert parse_csv(text)[2] == ["Series 1", "Drug A", "6.5", "1", "1"]


# ---------------------------------------------------------------- other inputs


_MAKE_FILE_JS = """([b64, name, type]) => {
    const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    const dt = new DataTransfer();
    dt.items.add(new File([bytes], name, {type}));
    return dt;
}"""


@pytest.mark.parametrize("how", ["drop", "paste"])
def test_upload_by_drop_or_paste(app: Page, charts, how: str) -> None:
    import base64

    chart = charts["bar"]
    dt = app.evaluate_handle(
        _MAKE_FILE_JS,
        [base64.b64encode(chart.path.read_bytes()).decode(), "chart.png", "image/png"],
    )
    if how == "drop":
        app.locator("#drop-zone").dispatch_event("drop", {"dataTransfer": dt})
    else:
        app.evaluate(
            "dt => document.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt}))",
            dt,
        )
    expect(app.get_by_text("Image loaded. Draw boxes around plots")).to_be_visible()
    img = app.get_by_role("img", name="Uploaded image")
    expect(img).to_have_js_property("naturalWidth", chart.width)


def test_resize_and_delete_change_what_is_extracted(app: Page, charts) -> None:
    """Resizing a box changes the crop sent to the server; deleting drops its result."""
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    sent = mock_extraction(page, chart)
    left, top, w, h = chart.plot_box
    draw_box(page, (left + 40, top + 30, w / 2, h / 2))  # misplaced and too small
    draw_box(page, (left + w * 0.7, top + h * 0.7, w * 0.25, h * 0.25))
    expect(boxes(page)).to_have_count(2)

    # Fix box #1 by dragging its corners onto the plot's corners.
    target = to_screen(page, chart.plot_box)
    corners = {
        "nw": (target["x"], target["y"]),
        "se": (target["x"] + target["width"], target["y"] + target["height"]),
    }
    for corner, (tx, ty) in corners.items():
        bb = boxes(page).first.bounding_box()
        cx = bb["x"] if corner == "nw" else bb["x"] + bb["width"]
        cy = bb["y"] if corner == "nw" else bb["y"] + bb["height"]
        hb = boxes(page).first.locator(f".box-handle.{corner}").bounding_box()
        gx, gy = hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2
        page.mouse.move(gx, gy)
        page.mouse.down()
        page.mouse.move(
            gx + tx - cx, gy + ty - cy, steps=8
        )  # move the corner itself onto target
        page.mouse.up()
    box_button(page, 0, "Extract").click()
    expect(region_result(page, 1)).to_be_visible()
    assert_pct_box(sent[0], chart, tol=0.5)

    # Deleting #1 removes its result; the remaining box is renumbered #1.
    box_button(page, 0, "×").click()
    expect(boxes(page)).to_have_count(1)
    expect(page.locator("#page-results").get_by_text("Region #1")).to_have_count(0)
    expect(boxes(page).first.get_by_text("#1", exact=True)).to_be_visible()


def test_clear_starts_over(app: Page, charts) -> None:
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    mock_extraction(page, chart)
    draw_plot_box(page, chart)
    box_button(page, 0, "Extract").click()
    expect(results_section(page)).to_be_visible()
    page.get_by_role("button", name="Clear").click()
    expect(page.get_by_text("Drop an image here")).to_be_visible()
    expect(page.get_by_role("img", name="Uploaded image")).to_be_hidden()
    expect(results_section(page)).to_be_hidden()


# ---------------------------------------------------------------- real failures


@pytest.mark.allow_console_errors(r"status of 500")
def test_detection_without_model_reports_failure(app: Page, charts) -> None:
    """Real server, no API key: detection fails and the user is told."""
    upload(app, charts["bar"].path)
    button = app.get_by_role("button", name="Auto-detect plots")
    button.click()
    expect(app.get_by_text(re.compile(r"^Detection failed: "))).to_be_visible()
    expect(button).to_be_enabled()
    expect(boxes(app)).to_have_count(0)


@pytest.mark.allow_console_errors(r"status of 500")
def test_extraction_without_model_reports_failure(app: Page, charts) -> None:
    """Real server, no API key: extraction fails, the box is reusable, no results appear."""
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    draw_plot_box(page, chart)
    with page.expect_response("**/api/extract-image-region") as resp:
        box_button(page, 0, "Extract").click()
    assert resp.value.status == 500
    expect(
        page.get_by_text(re.compile(r"^Extraction failed: Extraction failed: "))
    ).to_be_visible()
    expect(boxes(page).first).not_to_have_class(re.compile(r"\b(extracting|done)\b"))
    expect(results_section(page)).to_be_hidden()


def test_model_finding_no_data_shows_empty_state(app: Page, charts) -> None:
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    mock_extraction(
        page, chart, series=[], confidence="low", notes="No quantitative data visible"
    )
    draw_plot_box(page, chart)
    box_button(page, 0, "Extract").click()
    result = region_result(page)
    expect(result.get_by_text("No data extracted")).to_be_visible()
    expect(result.get_by_text("No quantitative data visible")).to_be_visible()


@pytest.mark.allow_console_errors(r"status of 400")
def test_non_image_upload_is_rejected(app: Page, tmp_path) -> None:
    bad = tmp_path / "notes.txt"
    bad.write_text("not an image")
    with app.expect_response("**/api/upload-image") as resp:
        app.locator("#image-upload").set_input_files(str(bad))
    assert resp.value.status == 400
    expect(app.get_by_text("Drop an image here")).to_be_visible()
    expect(app.get_by_role("img", name="Uploaded image")).to_be_hidden()


# ---------------------------------------------------------------- verified app bugs


@pytest.mark.xfail(
    strict=True,
    reason="app bug: server.py passes uploads straight to PIL, so an empty or corrupt "
    "image returns HTTP 500 instead of 400",
)
@pytest.mark.allow_console_errors(r"status of 500")
@pytest.mark.parametrize(
    "content", [b"", b"\x89PNG\r\n\x1a\n not really a png"], ids=["empty", "corrupt"]
)
def test_unreadable_image_gets_a_client_error(
    app: Page, tmp_path, content: bytes
) -> None:
    bad = tmp_path / "broken.png"
    bad.write_bytes(content)
    with app.expect_response("**/api/upload-image") as resp:
        app.locator("#image-upload").set_input_files(str(bad))
    assert resp.value.status == 400


@pytest.mark.xfail(
    strict=True,
    reason="app bug: clearImage() resets _drawingInitialized but leaves the old "
    "draw-layer listeners attached, so after Clear + re-upload one drag adds two boxes",
)
def test_drawing_after_clear_and_reupload_adds_one_box(app: Page, charts) -> None:
    chart = charts["bar"]
    upload(app, chart.path)
    app.get_by_role("button", name="Clear").click()
    upload(app, chart.path)
    draw_plot_box(app, chart)
    expect(boxes(app)).to_have_count(1, timeout=2000)


@pytest.mark.xfail(
    strict=True,
    reason="app bug: #draw-layer is stacked above #plot-boxes-layer, so dragging a "
    "box's body starts a new selection instead of moving the box",
)
def test_dragging_a_box_moves_it(app: Page, charts) -> None:
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    left, top, w, h = chart.plot_box
    draw_box(page, (left, top, w / 2, h / 2))
    before = boxes(page).first.bounding_box()
    cx, cy = before["x"] + before["width"] / 2, before["y"] + before["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + 120, cy, steps=8)
    page.mouse.up()
    assert boxes(page).first.bounding_box()["x"] == pytest.approx(
        before["x"] + 120, abs=3
    )


@pytest.mark.allow_console_errors(r"status of 404")  # the injected <img src=x>
@pytest.mark.xfail(
    strict=True,
    reason="app bug: model output (title, notes, series names) is inserted with "
    "innerHTML unescaped, so text read from an image can run script",
)
def test_model_text_is_rendered_as_text(app: Page, charts) -> None:
    page, chart = app, charts["bar"]
    payload = '<img src=x onerror="window.__xss=1">'
    upload(page, chart.path)
    mock_extraction(page, chart, title=payload)
    draw_plot_box(page, chart)
    box_button(page, 0, "Extract").click()
    expect(region_result(page)).to_be_visible()
    assert page.evaluate("window.__xss") is None


@pytest.mark.xfail(
    strict=True,
    reason="app bug: the drop zone is a <div onclick> with no tabindex/role and the "
    "file input is display:none, so the keyboard cannot reach the upload",
)
def test_upload_is_reachable_by_keyboard(app: Page) -> None:
    for _ in range(5):
        app.keyboard.press("Tab")
        if app.evaluate("document.activeElement.id") in ("drop-zone", "image-upload"):
            break
    with app.expect_file_chooser(timeout=2000):
        app.keyboard.press("Enter")


@pytest.mark.xfail(
    strict=True,
    reason="app bug (axe-core): the editable table cells are <input>s with no label "
    "(rule 'label', critical) and gray-300/400 text fails WCAG AA contrast "
    "(rule 'color-contrast', serious)",
)
def test_results_page_has_no_serious_axe_violations(app: Page, charts) -> None:
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    mock_extraction(page, chart)
    draw_plot_box(page, chart)
    box_button(page, 0, "Extract").click()
    expect(results_section(page)).to_be_visible()
    response = (
        axe_mod.Axe().run(page, options={"runOnly": ["wcag2a", "wcag2aa"]}).response
    )
    serious = [
        (v["id"], [n["target"] for n in v["nodes"]][:4])
        for v in response["violations"]
        if v["impact"] in ("critical", "serious")
    ]
    assert serious == [], serious


# ---------------------------------------------------------------- keyboard + mobile


def test_keyboard_only_detect_extract_delete(app: Page, charts) -> None:
    page, chart = app, charts["bar"]
    upload(page, chart.path)
    page.route("**/api/detect-plots/*", lambda r: fulfill_json(r, ai_detection(chart)))
    mock_extraction(page, chart)
    page.get_by_role("button", name="Clear").focus()
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="Auto-detect plots")).to_be_focused()
    page.keyboard.press("Enter")
    expect(boxes(page)).to_have_count(1)
    page.keyboard.press("Tab")
    expect(box_button(page, 0, "Extract")).to_be_focused()
    page.keyboard.press("Enter")
    expect(region_result(page)).to_be_visible()
    page.keyboard.press("Tab")
    expect(box_button(page, 0, "×")).to_be_focused()
    page.keyboard.press("Space")
    expect(boxes(page)).to_have_count(0)
    expect(page.locator("#page-results").get_by_text("Region #1")).to_have_count(0)


MOBILE = {"width": 390, "height": 844}


@pytest.mark.browser_context_args(
    viewport=MOBILE,
    record_video_size=MOBILE,
    is_mobile=True,
    has_touch=True,
    device_scale_factor=2,
)
def test_mobile_upload_fits_screen(page: Page, extractor_url: str, charts) -> None:
    open_app(page, extractor_url)
    upload(page, charts["bar"].path)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    expect(page.get_by_role("img", name="Uploaded image")).to_be_in_viewport(ratio=1)
    expect(page.get_by_role("button", name="Auto-detect plots")).to_be_in_viewport()

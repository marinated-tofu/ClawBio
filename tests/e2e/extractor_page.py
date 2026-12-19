"""Page helpers for the data-extractor UI, shared by the mocked and live suites."""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

from playwright.sync_api import Locator, Page, expect

from .conftest import REPO_ROOT, Chart

_SKILL_ROOT = REPO_ROOT / "skills" / "data-extractor"
if str(_SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(_SKILL_ROOT))


def open_app(page: Page, url: str) -> None:
    page.goto(url)
    expect(page.get_by_role("heading", name="Get Me The Data", level=1)).to_be_visible()


def upload(page: Page, path: Path) -> None:
    """Upload through the drop zone's file picker, as a user would."""
    with page.expect_file_chooser() as fc:
        page.get_by_text("Drop an image here").click()
    fc.value.set_files(str(path))
    expect(page.get_by_text("Image loaded. Draw boxes around plots")).to_be_visible()
    img = page.get_by_role("img", name="Uploaded image")
    expect(img).to_be_visible()
    expect(img).to_have_js_property("complete", True)
    page.wait_for_function("document.getElementById('main-image').naturalWidth > 0")


def image_geometry(page: Page) -> dict:
    """On-screen content box of the uploaded image and its natural size."""
    return page.evaluate(
        """() => {
            const img = document.getElementById('main-image');
            const r = img.getBoundingClientRect();
            return {x: r.x + img.clientLeft, y: r.y + img.clientTop,
                    w: img.clientWidth, h: img.clientHeight,
                    nw: img.naturalWidth, nh: img.naturalHeight};
        }"""
    )


def to_screen(page: Page, box: tuple[float, float, float, float]) -> dict:
    """Map an image-pixel box (left, top, w, h) to viewport coordinates."""
    g = image_geometry(page)
    sx, sy = g["w"] / g["nw"], g["h"] / g["nh"]
    left, top, w, h = box
    return {
        "x": g["x"] + left * sx,
        "y": g["y"] + top * sy,
        "width": w * sx,
        "height": h * sy,
    }


def draw_box(page: Page, box: tuple[float, float, float, float]) -> None:
    """Drag a selection exactly around an image-pixel box."""
    r = to_screen(page, box)
    page.mouse.move(r["x"], r["y"])
    page.mouse.down()
    page.mouse.move(r["x"] + r["width"], r["y"] + r["height"], steps=10)
    page.mouse.up()


def draw_plot_box(page: Page, chart: Chart) -> None:
    draw_box(page, chart.plot_box)


def boxes(page: Page) -> Locator:
    return page.locator("#plot-boxes-layer .plot-box")


def box_button(page: Page, n: int, name: str) -> Locator:
    return boxes(page).nth(n).get_by_role("button", name=name)


def results_section(page: Page) -> Locator:
    return page.locator("section").filter(
        has=page.get_by_role("heading", name="Extracted Data")
    )


def region_result(page: Page, num: int = 1) -> Locator:
    return page.locator("#page-results > div").filter(has_text=f"Region #{num}")


def read_table(result: Locator) -> list[list[str]]:
    """Rows of the editable data table: [x, y] or [x, y, err-, err+]."""
    result.locator("table").scroll_into_view_if_needed()
    return result.locator("table").evaluate(
        """t => [...t.querySelectorAll('tr')]
              .map(tr => [...tr.querySelectorAll('input')].map(i => i.value))
              .filter(r => r.length)"""
    )


def download_text(page: Page, button: Locator) -> tuple[str, str]:
    with page.expect_download() as dl:
        button.click()
    return dl.value.suggested_filename, Path(dl.value.path()).read_text()


def parse_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def assert_pct_box(sent: dict, chart: Chart, tol: float = 0.5) -> None:
    """The crop sent to /api/extract-image-region matches the chart's plot box."""
    want = chart.plot_box_pct()
    got = (
        sent["crop_x_pct"],
        sent["crop_y_pct"],
        sent["crop_w_pct"],
        sent["crop_h_pct"],
    )
    for g, w, name in zip(got, want, ("x", "y", "w", "h"), strict=True):
        assert abs(g - w) <= tol, (
            f"crop_{name}_pct {g:.2f} != expected {w:.2f} (±{tol})"
        )

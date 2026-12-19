"""Browser tests for the static HTML report from ``clawbio run pharmgx --demo``.

The demo input is the skill's bundled synthetic genotype file. The report is
regenerated per session; if that fails, the checked-in
skills/pharmgx-reporter/examples/demo_report.html is used instead.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Page, expect

from .conftest import REPO_ROOT

pytestmark = pytest.mark.e2e

FALLBACK = REPO_ROOT / "skills" / "pharmgx-reporter" / "examples" / "demo_report.html"


@pytest.fixture(scope="session")
def pharmgx_report(tmp_path_factory) -> tuple[Path, dict | None]:
    """(report.html, result.json summary or None when using the fallback)."""
    out = tmp_path_factory.mktemp("pharmgx-demo")
    proc = subprocess.run(
        [
            sys.executable,
            "clawbio.py",
            "run",
            "pharmgx",
            "--demo",
            "--output",
            str(out),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    report = out / "report.html"
    if proc.returncode == 0 and report.exists():
        return report, json.loads((out / "result.json").read_text())["summary"]
    warnings.warn(
        f"pharmgx demo failed (exit {proc.returncode}); using {FALLBACK.name}"
    )
    return FALLBACK, None


@pytest.fixture
def report(page: Page, pharmgx_report, context) -> Page:
    # External links must never hit the network from a test.
    context.route(
        re.compile(r"^https?://"),
        lambda r: r.fulfill(
            status=200,
            content_type="text/html",
            body="<title>stub</title>stubbed external page",
        ),
    )
    page.goto(pharmgx_report[0].as_uri())
    expect(
        page.get_by_role("heading", name="Your Medication Report", level=1)
    ).to_be_visible()
    return page


def details(page: Page, summary_text: str):
    return page.locator("details").filter(
        has=page.locator("summary", has_text=summary_text)
    )


def test_report_renders_header_disclaimer_and_summary(
    report: Page, pharmgx_report
) -> None:
    summary = pharmgx_report[1]
    expect(report).to_have_title("ClawBio PharmGx Report")
    # Shown at the top and again at the foot of the report.
    expect(report.get_by_text("Disclaimer:")).to_have_count(2)
    expect(report.get_by_text("Disclaimer:").first).to_be_in_viewport()
    expect(report.get_by_text("It is not a medical device").first).to_be_visible()
    expect(report.get_by_role("heading", name="Summary")).to_be_visible()
    expect(report.get_by_role("heading", name="Drug Recommendations")).to_be_visible()
    if summary:
        expect(
            report.get_by_text(f"{summary['drugs_avoid']} drug(s) to avoid")
        ).to_be_visible()
        expect(
            report.get_by_text(f"{summary['drugs_caution']} drug(s) requiring caution")
        ).to_be_visible()


def test_drug_table_lists_flagged_drugs(report: Page, pharmgx_report) -> None:
    table = report.get_by_role("table").first
    expect(table.get_by_role("columnheader")).to_have_text(
        ["Drug", "Recommendation", "Evidence", "Class", "Genes"]
    )
    warfarin = table.get_by_role("row").filter(has_text="Warfarin")
    expect(warfarin).to_be_visible()
    expect(warfarin.get_by_text("Avoid", exact=True)).to_be_visible()
    expect(warfarin.get_by_role("link", name="VKORC1:rs9923231")).to_be_visible()
    summary = pharmgx_report[1]
    if summary:
        flagged = table.locator("tbody tr.row-avoid, tbody tr.row-caution")
        expect(flagged).to_have_count(summary["drugs_avoid"] + summary["drugs_caution"])


@pytest.mark.parametrize(
    ("summary_text", "expected_text"),
    [
        ("Standard Drugs", "Standard"),
        ("Gene Profiles", "CYP2D6"),
        ("Detected Variants", "rs4244285"),
        ("Input Details", None),
    ],
)
def test_collapsible_sections_toggle(
    report: Page, summary_text: str, expected_text: str | None
) -> None:
    section = details(report, summary_text)
    expect(section).to_have_count(1)
    expect(section).not_to_have_attribute("open", "")
    body = section.locator(":scope > :not(summary)").first
    expect(body).to_be_hidden()
    section.locator("summary").click()
    expect(section).to_have_attribute("open", "")
    expect(body).to_be_visible()
    if expected_text:
        expect(section.get_by_text(expected_text).first).to_be_visible()
    section.locator("summary").click()
    expect(body).to_be_hidden()


def test_sections_toggle_with_keyboard(report: Page) -> None:
    summary = details(report, "Gene Profiles").locator("summary")
    summary.focus()
    expect(summary).to_be_focused()
    report.keyboard.press("Enter")
    expect(details(report, "Gene Profiles")).to_have_attribute("open", "")
    report.keyboard.press("Space")
    expect(details(report, "Gene Profiles")).not_to_have_attribute("open", "")


def test_gene_and_variant_tables_match_result_json(
    report: Page, pharmgx_report
) -> None:
    summary = pharmgx_report[1]
    if summary is None:
        pytest.skip("fallback report has no result.json to compare against")
    genes = details(report, "Gene Profiles")
    genes.locator("summary").click()
    expect(genes.locator("tbody tr")).to_have_count(summary["genes_profiled"])
    for gene in ("CYP2C19", "CYP2D6", "CYP2C9", "VKORC1"):
        expect(genes.get_by_role("cell", name=gene, exact=True)).to_be_visible()
    variants = details(report, "Detected Variants")
    variants.locator("summary").click()
    expect(variants.locator("tbody tr")).to_have_count(summary["pgx_snps_found"])
    standard = details(report, "Standard Drugs")
    expect(standard.locator("summary")).to_contain_text(
        f"{summary['drugs_standard']} medications"
    )


def test_rsid_links_open_clinpgx_in_new_tab(report: Page) -> None:
    link = report.get_by_role("link", name="CYP2C9:rs1799853").first
    expect(link).to_have_attribute("href", "https://www.clinpgx.org/rsid/rs1799853")
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("rel", re.compile(r"noopener"))
    with report.context.expect_page() as popup:
        link.click()
    expect(popup.value).to_have_url("https://www.clinpgx.org/rsid/rs1799853")
    popup.value.close()


@pytest.mark.xfail(
    strict=True,
    reason="report bug: the .disclaimer banner text fails WCAG AA colour contrast "
    "(axe rule 'color-contrast', serious)",
)
def test_report_axe_checks(report: Page) -> None:
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    results = axe_mod.Axe().run(report, options={"runOnly": ["wcag2a", "wcag2aa"]})
    serious = [
        {"id": v["id"], "nodes": [n["html"] for n in v["nodes"]][:2]}
        for v in results.response["violations"]
        if v["impact"] in ("critical", "serious")
    ]
    assert serious == [], serious


MOBILE = {"width": 390, "height": 844}


@pytest.mark.browser_context_args(
    viewport=MOBILE, record_video_size=MOBILE, is_mobile=True, has_touch=True
)
def test_report_on_mobile_keeps_tables_scrollable(report: Page) -> None:
    # The page itself must not scroll sideways; wide tables scroll in .table-wrap.
    assert report.evaluate(
        "document.documentElement.scrollWidth <= window.innerWidth + 1"
    )
    details(report, "Gene Profiles").locator("summary").tap()
    expect(details(report, "Gene Profiles").get_by_text("CYP2D6").first).to_be_visible()

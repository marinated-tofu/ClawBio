"""Browser tests that the PharmGx HTML report shows the RIGHT content.

The report comes from ``clawbio run pharmgx --demo``, whose input is the
bundled synthetic genotype file skills/pharmgx-reporter/demo_patient.txt.
Checks go against two sources: the genotype file itself (independent of the
report code) and the run's result.json (the report must render what the
analysis concluded, in the section a reader looks for it).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Locator, Page, expect

from .conftest import REPO_ROOT

pytestmark = pytest.mark.e2e

DEMO_INPUT = REPO_ROOT / "skills" / "pharmgx-reporter" / "demo_patient.txt"


@pytest.fixture(scope="session")
def pharmgx_run(tmp_path_factory) -> tuple[Path, dict]:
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
    assert proc.returncode == 0, proc.stderr[-2000:]
    return out / "report.html", json.loads((out / "result.json").read_text())


@pytest.fixture
def report(page: Page, pharmgx_run, context) -> Page:
    context.route(
        re.compile(r"^https?://"), lambda r: r.abort()
    )  # report must be offline
    page.goto(pharmgx_run[0].as_uri())
    expect(
        page.get_by_role("heading", name="Your Medication Report", level=1)
    ).to_be_visible()
    return page


def section_rows(page: Page, summary: str) -> Locator:
    """Open a collapsible section and return its table body rows."""
    details = page.locator("details").filter(
        has=page.locator("summary", has_text=summary)
    )
    details.locator("summary").click()
    expect(details).to_have_attribute("open", "")
    rows = details.locator("tbody tr")
    rows.first.scroll_into_view_if_needed()
    return rows


def table_cells(rows: Locator) -> list[list[str]]:
    return rows.evaluate_all(
        "rs => rs.map(r => [...r.cells].map(c => c.textContent.trim()))"
    )


def demo_genotypes() -> dict[str, str]:
    out = {}
    for line in DEMO_INPUT.read_text().splitlines():
        if line and not line.startswith("#"):
            rsid, _chrom, _pos, gt = line.split("\t")
            out[rsid] = gt
    return out


def test_detected_variants_match_the_demo_genotypes(report: Page, pharmgx_run) -> None:
    rows = table_cells(section_rows(report, "Detected Variants"))
    genotypes = demo_genotypes()
    assert len(rows) == pharmgx_run[1]["summary"]["pgx_snps_found"]
    shown = {r[0]: r[3] for r in rows}
    assert set(shown) <= set(genotypes)
    assert shown == {rsid: genotypes[rsid] for rsid in shown}


def test_gene_phenotypes_are_correct(report: Page, pharmgx_run) -> None:
    rows = {r[0]: r for r in table_cells(section_rows(report, "Gene Profiles"))}
    profiles = pharmgx_run[1]["data"]["gene_profiles"]
    assert set(rows) == set(profiles)
    for gene, p in profiles.items():
        assert rows[gene][2:4] == [p["diplotype"], p["phenotype"]], gene
    # Hand-derived from demo_patient.txt with CPIC allele definitions:
    # rs1799853 CT + rs1057910 AA = CYP2C9 *1/*2 (activity score 1.5 -> IM);
    # rs9923231 TT = VKORC1 -1639 A/A -> high warfarin sensitivity.
    assert rows["CYP2C9"][2:4] == ["*1/*2", "Intermediate Metabolizer"]
    assert rows["VKORC1"][3] == "High Warfarin Sensitivity"


def test_drug_recommendations_match_the_analysis(report: Page, pharmgx_run) -> None:
    summary, recs = (
        pharmgx_run[1]["summary"],
        pharmgx_run[1]["data"]["drug_recommendations"],
    )
    expect(
        report.get_by_text(f"{summary['drugs_avoid']} drug(s) to avoid")
    ).to_be_visible()
    expect(
        report.get_by_text(f"{summary['drugs_caution']} drug(s) requiring caution")
    ).to_be_visible()

    table = report.get_by_role("table").first
    flagged = dict(
        table.locator("tbody tr.row-avoid, tbody tr.row-caution").evaluate_all(
            "rs => rs.map(r => [r.cells[0].textContent.trim(), r.querySelector('.badge').textContent])"
        )
    )
    expected = {d["drug"]: "Avoid" for d in recs["avoid"]} | {
        d["drug"]: "Caution" for d in recs["caution"]
    }
    assert {name.split(" (")[0]: badge for name, badge in flagged.items()} == expected
    # Warfarin is flagged because of the CYP2C9/VKORC1 results above, and the
    # row links the variants that drive it.
    warfarin = table.get_by_role("row").filter(has_text="Warfarin")
    for link in ("CYP2C9:rs1799853", "VKORC1:rs9923231"):
        expect(warfarin.get_by_role("link", name=link)).to_have_attribute(
            "href", f"https://www.clinpgx.org/rsid/{link.split(':')[1]}"
        )

    standard = section_rows(report, "Standard Drugs")
    assert sorted(r[0].split(" (")[0] for r in table_cells(standard)) == sorted(
        d["drug"] for d in recs["standard"]
    )


@pytest.mark.xfail(
    strict=True,
    reason="report bug (axe-core 'color-contrast', serious): the orange-on-cream "
    ".disclaimer (#e65100 on #fff3e0 at 12.8px) and other muted text fail WCAG AA",
)
def test_report_meets_wcag_aa_contrast(report: Page) -> None:
    axe_mod = pytest.importorskip("axe_playwright_python.sync_playwright")
    response = axe_mod.Axe().run(report, options={"runOnly": ["wcag2aa"]}).response
    serious = [
        (v["id"], len(v["nodes"]))
        for v in response["violations"]
        if v["impact"] in ("critical", "serious")
    ]
    assert serious == [], serious

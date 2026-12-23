#!/usr/bin/env python3
"""
WES Clinical Report Generator (English) - ClawBio Skill
Generates professional clinical PDF reports from WES (Whole Exome Sequencing)
markdown reports. English language output.
"""

import html
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

# The script runs as a file, not a package: make `clawbio.common` importable.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from clawbio.common.report import skill_version  # noqa: E402

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.platypus import (
        Paragraph, Spacer, Table, TableStyle,
        HRFlowable, NextPageTemplate, Image, Frame, PageTemplate,
        BaseDocTemplate,
    )
    _REPORTLAB_AVAILABLE = True
except ImportError:
    colors = None
    A4 = None
    getSampleStyleSheet = None
    ParagraphStyle = None
    mm = None
    TA_LEFT = None
    TA_CENTER = None
    TA_JUSTIFY = None
    Paragraph = None
    Spacer = None
    Table = None
    TableStyle = None
    HRFlowable = None
    NextPageTemplate = None
    Image = None
    Frame = None
    PageTemplate = None
    BaseDocTemplate = None
    _REPORTLAB_AVAILABLE = False

SKILL_NAME = "wes-clinical-report-en"
PDF_SUFFIX = "_WES_Clinical_Report"

# Set from the command line.
LOGO_LEFT = LOGO_RIGHT = None
ANCESTRY_DIR = None
PREPARED_BY = ""

TXT = {
    "description": "WES Clinical Report Generator - English (ClawBio Skill)",
    "warnings": {
        "missing_sections": "The input has no section for: {sections}. Nothing can be concluded about what is missing.",
        "build_conflict": "The input names both GRCh37/hg19 and GRCh38/hg38. Confirm the genome build before using any "
                          "coordinate or annotation in this report.",
        "build_missing": "The input does not state the genome build. Confirm it before using any coordinate.",
        "plp_mismatch": "The input states {stated} ClinVar pathogenic/likely pathogenic variant(s) but lists {listed}. "
                        "Check the source files for the difference.",
        "pgx_not_called": "No usable genotype for the pharmacogenomic marker(s) in {genes}. This is not a normal result.",
    },
}

if _REPORTLAB_AVAILABLE:
    # ── Colour palette ──────────────────────────────────────────────────
    NAVY       = colors.HexColor("#1B2A4A")
    DARK_BLUE  = colors.HexColor("#2C4A7C")
    MID_BLUE   = colors.HexColor("#4A90D9")
    LIGHT_BLUE = colors.HexColor("#D6E8F7")
    PALE_BLUE  = colors.HexColor("#EBF3FB")
    ACCENT_RED = colors.HexColor("#C0392B")
    ACCENT_AMBER = colors.HexColor("#E67E22")
    ACCENT_GREEN = colors.HexColor("#27AE60")
    WARM_GREY  = colors.HexColor("#7F8C8D")
    LIGHT_GREY = colors.HexColor("#F4F6F8")
    WHITE      = colors.white
    BLACK      = colors.black
    ROW_ALT    = colors.HexColor("#F8FAFC")

    PAGE_W, PAGE_H = A4
    MARGIN = 20 * mm
else:
    NAVY = DARK_BLUE = MID_BLUE = LIGHT_BLUE = PALE_BLUE = None
    ACCENT_RED = ACCENT_AMBER = ACCENT_GREEN = None
    WARM_GREY = LIGHT_GREY = WHITE = BLACK = ROW_ALT = None
    PAGE_W = PAGE_H = MARGIN = None


def _require_reportlab():
    """Raise a helpful error when PDF generation is requested without reportlab."""
    if not _REPORTLAB_AVAILABLE:
        raise ImportError(
            "reportlab is required for PDF generation. Install it with "
            "`pip install -r skills/wes-clinical-report-en/requirements.txt`."
        )


# ── Markdown parser ─────────────────────────────────────────────────────

# Section titles in the input, in order. The report says so when one is missing.
EXPECTED_SECTIONS = [
    "Exome Summary", "Clinically Significant Variants", "Pharmacogenomics", "Fitness and Nutrition Traits",
    "Prioritised Rare Damaging Variants", "Disease and Pathway Context", "Methods",
]
# These tables are never shortened: a dropped row is a dropped finding.
FULL_TABLE_SECTIONS = ("Clinically Significant", "Pharmacogenomics")
MAX_ROWS = 20
MAX_CELL = 600


def parse_markdown_report(filepath):
    """Parse a WES markdown report into structured sections."""
    text = filepath.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    report = {"sample_id": "", "metadata": {}, "sections": [], "text": text}

    m = re.search(r"^#\s.*?Report:[ \t]*(\S.*?)[ \t]*$", text, re.MULTILINE)
    if m:
        report["sample_id"] = m.group(1).replace("**", "")

    header = re.split(r"\n(?:---|## )", text, maxsplit=1)[0]
    for line in header.split("\n"):
        if line.startswith(">"):
            for key, value in re.findall(r"\*\*(\w[\w\s]*?):?\*\*:?\s*([^|\n]+)", line):
                report["metadata"][key.strip()] = value.strip()

    section_splits = re.split(r"\n## (\d+\.\s+.+)", text)
    for i in range(1, len(section_splits), 2):
        heading = section_splits[i].strip()
        body = section_splits[i + 1] if i + 1 < len(section_splits) else ""
        report["sections"].append({"heading": heading, "body": body.strip()})

    return report


def _split_row(line):
    """Split a markdown table row, keeping empty cells so later columns do not shift left."""
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip().replace("**", "").replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def parse_table(text):
    """Parse a markdown table into headers and rows, each row as long as the header."""
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    if len(lines) < 2:
        return [], []
    headers = _split_row(lines[0])
    has_separator = re.fullmatch(r"[|:\-\s]+", lines[1]) is not None
    rows = []
    for line in lines[2 if has_separator else 1:]:
        if "|" not in line:
            break
        cells = _split_row(line)
        if len(cells) > len(headers):
            cells = cells[:len(headers) - 1] + [" | ".join(cells[len(headers) - 1:])]
        if any(cells):
            rows.append(cells + [""] * (len(headers) - len(cells)))
    return headers, rows


# The built-in PDF fonts cover Windows-1252 only; anything else prints as a black box.
_PDF_CHARS = str.maketrans({
    "\u2265": ">=", "\u2264": "<=", "\u2212": "-", "\u2192": "->", "\u00a0": " ", "\u202f": " ",
    "\u03b1": "alpha", "\u03b2": "beta", "\u03b3": "gamma", "\u03b4": "delta", "\u03ba": "kappa", "\u03bc": "\u00b5",
})


def pdf_text(text):
    """Escape text for reportlab markup: `AF <0.001` is otherwise read as a broken tag and the PDF fails."""
    text = html.unescape(str(text)).translate(_PDF_CHARS)
    text = "".join(
        c if c.encode("cp1252", "ignore") else unicodedata.normalize("NFKD", c).encode("cp1252", "ignore").decode("cp1252") or "?"
        for c in text)
    return html.escape(text, quote=False)


def count_value(text):
    """'25,432' -> 25432; None when the cell holds no whole number ('N/A', '-')."""
    digits = re.sub(r"(?<=\d)[,\s\u00a0\u202f](?=\d{3})", "", str(text).strip())
    return int(digits) if re.fullmatch(r"\d+", digits, re.ASCII) else None


def classify(text):
    """'pathogenic', 'likely_pathogenic', 'conflicting' or 'other' from a ClinVar label.

    Accepts the ANNOVAR/ClinVar spellings: Likely_pathogenic, Pathogenic/Likely_pathogenic,
    Conflicting_classifications_of_pathogenicity.
    """
    words = re.sub(r"[_\s]+", " ", text.lower()).strip()
    if "conflict" in words:
        return "conflicting"
    if words in ("p", "p/lp", "lp"):
        return "likely_pathogenic" if words == "lp" else "pathogenic"
    words = re.sub(r"\b(?:non|not)[ -]pathogenic\b", "", words)
    if re.search(r"(?<!likely )\bpathogenic\b", words):
        return "pathogenic"
    return "likely_pathogenic" if "likely pathogenic" in words else "other"


def zygosity(text):
    """'Hom', 'Het', 'Hemi' or '' (reference, no-call or not stated)."""
    value = text.strip().lower().replace("|", "/")
    if value.startswith("hom") and "ref" not in value or value == "1/1":
        return "Hom"
    if value.startswith("hemi"):
        return "Hemi"
    return "Het" if value.startswith("het") or value in ("0/1", "1/0", "1/2") else ""


def genome_builds(text):
    """Genome builds named in a text, as a set of 'GRCh37' and 'GRCh38'."""
    found = set()
    if re.search(r"GRCh38|hg38", text, re.IGNORECASE):
        found.add("GRCh38")
    if re.search(r"GRCh37|hg19|\bb37\b|\bhs37d5\b", text, re.IGNORECASE):
        found.add("GRCh37")
    return found


def find_section(report, title):
    return next((s for s in report["sections"] if title.lower() in s["heading"].lower()), None)


def extract_tables_and_text(body):
    """Split section body into alternating text and table blocks."""
    parts = []
    lines = body.split("\n")
    buf = []
    in_table = False
    table_buf = []

    for line in lines:
        stripped = line.strip()
        is_table_line = stripped.startswith("|") and "|" in stripped[1:]

        if is_table_line:
            if not in_table:
                if buf:
                    parts.append(("text", "\n".join(buf)))
                    buf = []
                in_table = True
                table_buf = []
            table_buf.append(stripped)
        else:
            if in_table:
                parts.append(("table", "\n".join(table_buf)))
                table_buf = []
                in_table = False
            buf.append(line)

    if in_table and table_buf:
        parts.append(("table", "\n".join(table_buf)))
    if buf:
        joined = "\n".join(buf).strip()
        if joined:
            parts.append(("text", joined))

    return parts


# ── PDF styles ──────────────────────────────────────────────────────────

def build_styles():
    ss = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "ClinTitle", parent=ss["Title"],
            fontName="Helvetica-Bold", fontSize=22,
            textColor=NAVY, spaceAfter=4 * mm, alignment=TA_LEFT,
        ),
        "subtitle": ParagraphStyle(
            "ClinSubtitle", parent=ss["Normal"],
            fontName="Helvetica", fontSize=10,
            textColor=WARM_GREY, spaceAfter=6 * mm,
        ),
        "heading1": ParagraphStyle(
            "ClinH1", parent=ss["Heading1"],
            fontName="Helvetica-Bold", fontSize=14,
            textColor=NAVY, spaceBefore=8 * mm, spaceAfter=3 * mm,
            borderWidth=0, borderPadding=0,
        ),
        "heading2": ParagraphStyle(
            "ClinH2", parent=ss["Heading2"],
            fontName="Helvetica-Bold", fontSize=11,
            textColor=DARK_BLUE, spaceBefore=5 * mm, spaceAfter=2 * mm,
        ),
        "body": ParagraphStyle(
            "ClinBody", parent=ss["Normal"],
            fontName="Helvetica", fontSize=9,
            textColor=BLACK, leading=13, alignment=TA_JUSTIFY,
            spaceAfter=2 * mm,
        ),
        "body_bold": ParagraphStyle(
            "ClinBodyBold", parent=ss["Normal"],
            fontName="Helvetica-Bold", fontSize=9,
            textColor=BLACK, leading=13, spaceAfter=2 * mm,
        ),
        "bullet": ParagraphStyle(
            "ClinBullet", parent=ss["Normal"],
            fontName="Helvetica", fontSize=9,
            textColor=BLACK, leading=13,
            leftIndent=12, bulletIndent=4,
            spaceBefore=1, spaceAfter=1,
        ),
        "small": ParagraphStyle(
            "ClinSmall", parent=ss["Normal"],
            fontName="Helvetica", fontSize=7.5,
            textColor=WARM_GREY, leading=10, spaceAfter=1 * mm,
        ),
        "disclaimer": ParagraphStyle(
            "ClinDisclaimer", parent=ss["Normal"],
            fontName="Helvetica-Oblique", fontSize=7.5,
            textColor=ACCENT_RED, leading=10,
            spaceBefore=4 * mm, spaceAfter=2 * mm,
        ),
        "table_header": ParagraphStyle(
            "ClinTH", fontName="Helvetica-Bold", fontSize=7.5,
            textColor=WHITE, leading=10, alignment=TA_LEFT,
        ),
        "table_cell": ParagraphStyle(
            "ClinTD", fontName="Helvetica", fontSize=7.5,
            textColor=BLACK, leading=10, alignment=TA_LEFT,
        ),
        "table_cell_bold": ParagraphStyle(
            "ClinTDBold", fontName="Helvetica-Bold", fontSize=7.5,
            textColor=BLACK, leading=10, alignment=TA_LEFT,
        ),
        "kpi_number": ParagraphStyle(
            "KPINum", fontName="Helvetica-Bold", fontSize=18,
            textColor=NAVY, alignment=TA_CENTER, leading=22,
        ),
        "kpi_label": ParagraphStyle(
            "KPILabel", fontName="Helvetica", fontSize=7.5,
            textColor=WARM_GREY, alignment=TA_CENTER, leading=10,
        ),
        "footer": ParagraphStyle(
            "ClinFooter", fontName="Helvetica", fontSize=7,
            textColor=WARM_GREY, alignment=TA_CENTER,
        ),
    }
    return styles


# ── Page templates ──────────────────────────────────────────────────────

def _draw_logos(canvas, y_center):
    """Draw institutional logos (left and right) centred on y_center."""
    pred_h = 16 * mm
    pred_w = pred_h * (166 / 100)
    pred_x = MARGIN
    pred_y = y_center - pred_h / 2
    try:
        if LOGO_LEFT:
            canvas.drawImage(LOGO_LEFT, pred_x, pred_y, pred_w, pred_h,
                         preserveAspectRatio=True, mask='auto')
    except Exception:
        pass

    inb_h = 14 * mm
    inb_w = inb_h * (431 / 133)
    inb_x = PAGE_W - MARGIN - inb_w
    inb_y = y_center - inb_h / 2
    try:
        if LOGO_RIGHT:
            canvas.drawImage(LOGO_RIGHT, inb_x, inb_y, inb_w, inb_h,
                         preserveAspectRatio=True, mask='auto')
    except Exception:
        pass


def header_footer_en(canvas, doc):
    """Header and footer for body pages (English)."""
    canvas.saveState()

    # Small logo strip
    logo_bar_h = 12 * mm
    logo_bar_y = PAGE_H - logo_bar_h
    canvas.setFillColor(WHITE)
    canvas.rect(0, logo_bar_y, PAGE_W, logo_bar_h, fill=1, stroke=0)

    pred_h = 8 * mm
    pred_w = pred_h * (166 / 100)
    try:
        if LOGO_LEFT:
            canvas.drawImage(LOGO_LEFT, MARGIN, logo_bar_y + 2 * mm,
                         pred_w, pred_h,
                         preserveAspectRatio=True, mask='auto')
    except Exception:
        pass

    inb_h = 7 * mm
    inb_w = inb_h * (431 / 133)
    try:
        if LOGO_RIGHT:
            canvas.drawImage(LOGO_RIGHT,
                         PAGE_W - MARGIN - inb_w, logo_bar_y + 2.5 * mm,
                         inb_w, inb_h,
                         preserveAspectRatio=True, mask='auto')
    except Exception:
        pass

    # Navy header bar
    navy_bar_y = logo_bar_y - 11 * mm
    canvas.setFillColor(NAVY)
    canvas.rect(0, navy_bar_y, PAGE_W, 11 * mm, fill=1, stroke=0)

    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(MARGIN, navy_bar_y + 3.5 * mm,
                      "WHOLE EXOME SEQUENCING CLINICAL REPORT")

    canvas.setFont("Helvetica", 8)
    sample_id = getattr(doc, '_sample_id', '')
    canvas.drawRightString(PAGE_W - MARGIN, navy_bar_y + 3.5 * mm,
                           sample_id)

    # Accent line
    canvas.setStrokeColor(MID_BLUE)
    canvas.setLineWidth(1.5)
    canvas.line(0, navy_bar_y - 0.5 * mm, PAGE_W, navy_bar_y - 0.5 * mm)

    # Footer
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(WARM_GREY)
    canvas.setStrokeColor(LIGHT_BLUE)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 12 * mm, PAGE_W - MARGIN, 12 * mm)

    canvas.drawString(MARGIN, 8 * mm, f"ClawBio {SKILL_NAME} v{skill_version(__file__)}")
    canvas.drawCentredString(PAGE_W / 2, 8 * mm,
                             getattr(doc, "_project", ""))
    canvas.drawRightString(PAGE_W - MARGIN, 8 * mm,
                           f"Page {doc.page}")

    canvas.setFont("Helvetica-Oblique", 6)
    canvas.setFillColor(colors.HexColor("#BDC3C7"))
    canvas.drawCentredString(PAGE_W / 2, 4 * mm,
                             "CONFIDENTIAL - FOR RESEARCH USE ONLY"
                             " - NOT FOR CLINICAL DIAGNOSIS")
    canvas.restoreState()


def first_page_header_en(canvas, doc):
    """Cover page header (English)."""
    canvas.saveState()

    # Logo strip
    logo_strip_h = 22 * mm
    logo_strip_y = PAGE_H - logo_strip_h
    canvas.setFillColor(WHITE)
    canvas.rect(0, logo_strip_y, PAGE_W, logo_strip_h, fill=1, stroke=0)
    _draw_logos(canvas, logo_strip_y + logo_strip_h / 2)

    canvas.setStrokeColor(LIGHT_BLUE)
    canvas.setLineWidth(0.8)
    canvas.line(MARGIN, logo_strip_y, PAGE_W - MARGIN, logo_strip_y)

    # Navy header block
    header_h = 48 * mm
    header_y = logo_strip_y - header_h
    canvas.setFillColor(NAVY)
    canvas.rect(0, header_y, PAGE_W, header_h, fill=1, stroke=0)

    # Accent stripe
    canvas.setFillColor(MID_BLUE)
    canvas.rect(0, header_y - 2 * mm, PAGE_W, 2 * mm, fill=1, stroke=0)

    # Title
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 24)
    canvas.drawString(MARGIN, header_y + header_h - 16 * mm,
                      "Whole Exome")
    canvas.drawString(MARGIN, header_y + header_h - 26 * mm,
                      "Sequencing Report")

    # Sample ID badge
    sample_id = getattr(doc, '_sample_id', '')
    canvas.setFont("Helvetica-Bold", 14)
    canvas.setFillColor(MID_BLUE)
    badge_w = 50 * mm
    badge_h = 12 * mm
    badge_x = PAGE_W - MARGIN - badge_w
    badge_y = header_y + header_h - 29 * mm
    canvas.roundRect(badge_x, badge_y, badge_w, badge_h, 3 * mm,
                     fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    size = 14
    while size > 6 and canvas.stringWidth(sample_id, "Helvetica-Bold", size) > badge_w - 4 * mm:
        size -= 1
    canvas.setFont("Helvetica-Bold", size)
    canvas.drawCentredString(badge_x + badge_w / 2, badge_y + 3 * mm,
                             sample_id)

    # Metadata
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#A0B4CC"))
    canvas.drawString(MARGIN, header_y + 9 * mm, getattr(doc, "_cover_line", ""))
    now = datetime.now()
    date_str = now.strftime("%d %B %Y")
    canvas.drawString(MARGIN, header_y + 3 * mm,
                      f"Report generated: {date_str}")

    # Footer
    canvas.setStrokeColor(LIGHT_BLUE)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 12 * mm, PAGE_W - MARGIN, 12 * mm)

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(WARM_GREY)
    canvas.drawString(MARGIN, 8 * mm, f"ClawBio {SKILL_NAME} v{skill_version(__file__)}")
    canvas.drawCentredString(PAGE_W / 2, 8 * mm,
                             getattr(doc, "_project", ""))
    canvas.drawRightString(PAGE_W - MARGIN, 8 * mm, f"Page {doc.page}")

    canvas.setFont("Helvetica-Oblique", 6)
    canvas.setFillColor(colors.HexColor("#BDC3C7"))
    canvas.drawCentredString(PAGE_W / 2, 4 * mm,
                             "CONFIDENTIAL - FOR RESEARCH USE ONLY"
                             " - NOT FOR CLINICAL DIAGNOSIS")
    canvas.restoreState()


# ── KPI cards ───────────────────────────────────────────────────────────

def build_kpi_row(metrics, styles):
    cells = []
    for label, value in metrics.items():
        cell_content = [
            Paragraph(pdf_text(value), styles["kpi_number"]),
            Paragraph(pdf_text(label), styles["kpi_label"]),
        ]
        cells.append(cell_content)

    n = len(cells)
    col_w = (PAGE_W - 2 * MARGIN) / n
    data = [cells]

    t = Table(data, colWidths=[col_w] * n, rowHeights=[22 * mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOX", (0, 0), (-1, -1), 0.5, LIGHT_BLUE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LIGHT_BLUE),
        ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * mm),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
        ("ROUNDEDCORNERS", [3, 3, 3, 3]),
    ]))
    return t


# ── Table builder ───────────────────────────────────────────────────────

def build_clinical_table(headers, rows, styles):
    usable_w = PAGE_W - 2 * MARGIN

    # A phenotype needs both alleles, so the column is headed as what it holds.
    headers = ["Allele effect" if h == "Clinical Effect" else h for h in headers]
    header_paras = [Paragraph(pdf_text(h), styles["table_header"]) for h in headers]

    data_paras = []
    for row in rows:
        para_row = []
        for j, cell in enumerate(row):
            cell_text = pdf_text(cell[:MAX_CELL] + " [...]" if len(cell) > MAX_CELL else cell)
            if j == 0:
                para_row.append(Paragraph(cell_text, styles["table_cell_bold"]))
            else:
                para_row.append(Paragraph(cell_text, styles["table_cell"]))
        data_paras.append(para_row)

    table_data = [header_paras] + data_paras
    ncols = len(headers)

    # Each column gets room for its longest word, so no header or allele is broken mid-word;
    # the rest is shared by how much text each column holds.
    def width(text):
        return stringWidth(text, "Helvetica-Bold", 7.5)

    columns = [[headers[j], *(row[j] for row in rows)] for j in range(ncols)]
    needed = [max(width(w) for c in col for w in (c.split() or [""])) + 6 * mm for col in columns]
    needed = [min(n, usable_w / 4) for n in needed] if ncols > 3 else needed
    spare = usable_w - sum(needed)
    if spare > 0:
        weight = [max(max(len(c) for c in col[:50]), 4) for col in columns]
        col_widths = [n + spare * w / sum(weight) for n, w in zip(needed, weight)]
    else:
        col_widths = [usable_w * n / sum(needed) for n in needed]

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7.5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 3 * mm),
        ("TOPPADDING", (0, 0), (-1, 0), 3 * mm),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 7.5),
        ("TOPPADDING", (0, 1), (-1, -1), 2 * mm),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 2 * mm),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2 * mm),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DEE2E6")),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ROW_ALT]),
    ]

    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle(style_cmds))
    return t


# ── KPI extraction ──────────────────────────────────────────────────────

KPI_NAMES = {'Total SNP': 'Total SNPs',
             'Missense': 'Missense',
             'ClinVar': 'ClinVar P/LP',
             'Rare + comp': 'Rare Damaging',
             'Stopgain': 'Stopgain'}


def fmt_count(number):
    return f"{number:,}".replace(",", ",")


def extract_exome_kpis(section_body):
    """Headline numbers for the cover, exactly as the input states them."""
    kpis = {}
    for kind, content in extract_tables_and_text(section_body):
        if kind == "table":
            for row in parse_table(content)[1]:
                label, value = row[0], row[1] if len(row) > 1 else ""
                name = next((name for start, name in KPI_NAMES.items() if start in label and "+ frameshift" not in label), None)
                if name:
                    count = count_value(value)
                    kpis[name] = value if count is None else fmt_count(count)
            break
    return kpis


# ── Data extraction helpers ─────────────────────────────────────────────

def _rows_with(section, column):
    """(headers, row) for every row of the tables in a section that have `column`."""
    for kind, content in extract_tables_and_text(section["body"]) if section else []:
        if kind == "table":
            headers, rows = parse_table(content)
            if column in headers:
                yield from ((headers, row) for row in rows)


def _cell(headers, row, name):
    return row[headers.index(name)].strip() if name in headers else ""


def _extract_pathogenic_variants(report):
    """Extract P/LP variants from section 2."""
    variants = []
    for headers, row in _rows_with(find_section(report, "Clinically Significant"), "Classification"):
        label = classify(_cell(headers, row, "Classification"))
        if label in ("pathogenic", "likely_pathogenic"):
            variants.append({
                "gene": _cell(headers, row, "Gene") or row[0],
                "variant": _cell(headers, row, "Variant"),
                "zygosity": zygosity(_cell(headers, row, "Zygosity")),
                "classification": label,
                "condition": _cell(headers, row, "Associated Condition"),
            })
    return variants


def _extract_pgx_alerts(report):
    """Extract PGx rows from section 3. `called` is False when the row says it has no genotype."""
    alerts = []
    for headers, row in _rows_with(find_section(report, "Pharmacogenomics"), "Clinical Effect"):
        zyg = zygosity(_cell(headers, row, "Zygosity"))
        alerts.append({
            "gene": _cell(headers, row, "Gene") or row[0],
            "allele": _cell(headers, row, "Allele").strip("-"),
            "zygosity": zyg,
            "effect": _cell(headers, row, "Clinical Effect"),
            "meds": _cell(headers, row, "Affected Medications"),
            "called": bool(zyg) or "Zygosity" not in headers,
        })
    return alerts


def _extract_rare_damaging(report):
    """Extract top rare damaging variants from section 5."""
    variants = []
    for headers, row in _rows_with(find_section(report, "Rare Damaging"), "Gene"):
        omim = next((row[i] for i, h in enumerate(headers) if "OMIM" in h), "")
        variants.append({"gene": _cell(headers, row, "Gene"), "revel": _cell(headers, row, "REVEL"), "omim": omim})
    return variants[:5]


def _extract_metrics(report):
    """Extract key metrics from section 1."""
    metrics = {}
    sec = find_section(report, "Exome Summary")
    if not sec:
        return metrics
    for kind, content in extract_tables_and_text(sec["body"]):
        if kind == "table":
            for row in parse_table(content)[1]:
                if len(row) >= 2:
                    metrics[row[0].strip()] = row[1].strip()
            break

    # The direction matters: 2.0 is typical for het/hom and very high for hom/het.
    hom, het = r"hom(?:ozyg\w*)?", r"het(?:erozyg\w*)?"
    tail = r"\s+ratio\s*(?:is|was|of|=|:)?\s*\**(\d+(?:\.\d+)?)"
    m = re.search(rf"\b{hom}\s*(?:to|/|:)\s*{het}{tail}", sec["body"], re.IGNORECASE)
    if m:
        metrics["hom_het_ratio"] = float(m.group(1))
    else:
        m = re.search(rf"\b{het}\s*(?:to|/|:)\s*{hom}{tail}", sec["body"], re.IGNORECASE)
        if m and float(m.group(1)) > 0:
            metrics["hom_het_ratio"] = 1 / float(m.group(1))
    return metrics


def _extract_acmg_cancer(report):
    """Extract ACMG and cancer panel counts from section 2."""
    info = {"acmg_plp": 0, "cancer_plp": 0}
    sec = find_section(report, "Clinically Significant")
    if sec:
        m = re.search(r"of which (\d+) (?:have|has) ClinVar P/LP", sec["body"])
        if m:
            info["acmg_plp"] = int(m.group(1))
        m = re.search(r"Cancer predisposition panel:[^.\n]*?(\d+) with P/LP", sec["body"])
        if m:
            info["cancer_plp"] = int(m.group(1))
    return info


def stated_plp_count(report):
    """How many P/LP variants the input says it found, or None when it does not say."""
    counts = [count_value(v) for k, v in _extract_metrics(report).items() if isinstance(v, str) and "ClinVar" in k]
    sec = find_section(report, "Clinically Significant")
    m = re.search(r"carries (\d+) variant", sec["body"]) if sec else None
    counts = [c for c in [*counts, int(m.group(1)) if m else None] if c is not None]
    return max(counts, default=None)


def review_input(report):
    """Problems in the input that change what the report can claim, as (code, values)."""
    problems = []
    missing = [t for t in EXPECTED_SECTIONS if not find_section(report, t)]
    if missing:
        problems.append(("missing_sections", {"sections": missing}))
    builds = genome_builds(report["text"])
    if len(builds) > 1:
        problems.append(("build_conflict", {}))
    elif not builds:
        problems.append(("build_missing", {}))
    stated, listed = stated_plp_count(report), len(_extract_pathogenic_variants(report))
    if stated is not None and stated != listed:
        problems.append(("plp_mismatch", {"stated": stated, "listed": listed}))
    uncalled = [p["gene"] for p in _extract_pgx_alerts(report) if not p["called"]]
    if uncalled:
        problems.append(("pgx_not_called", {"genes": uncalled}))
    return problems


def plp_assessed(report):
    """False when nothing in the input shows that ClinVar P/LP variants were looked for."""
    has_table = any(True for _ in _rows_with(find_section(report, "Clinically Significant"), "Classification"))
    return has_table or stated_plp_count(report) == 0


def cover_metadata(report):
    """What the input says about how the sample was sequenced. Nothing is assumed."""
    meta = report["metadata"]
    return [meta[k] for k in ("Platform", "Capture", "Reference", "Pipeline") if meta.get(k)]


def check_identity(md_path, sample_id):
    """Refuse a file named for one sample whose heading names another: the results may be someone else's."""
    m = re.fullmatch(r"(.+)_WES_Report", md_path.stem)
    def key(s):
        return re.sub(r"[\W_]+", "", s).lower()
    if m and sample_id and key(m.group(1)) != key(sample_id):
        raise ValueError(
            f"sample mismatch: the file is named {m.group(1)!r} but its heading says {sample_id!r}. "
            "Find out which is right and correct the file before making a report.")


def summarise_report(report):
    """The findings the PDF states, for result.json."""
    metrics = _extract_metrics(report)
    return {
        "sample_id": report["sample_id"],
        "reference": report["metadata"].get("Reference", ""),
        "plp_assessed": plp_assessed(report),
        "plp_variants": _extract_pathogenic_variants(report),
        "pgx": _extract_pgx_alerts(report),
        "hom_het_ratio": metrics.get("hom_het_ratio"),
        "warnings": [warning_text(code, values) for code, values in review_input(report)],
    }


def warning_text(code, values):
    return TXT["warnings"][code].format(**{k: ", ".join(v) if isinstance(v, list) else v for k, v in values.items()})


# ── Interpretation ──────────────────────────────────────────────────

def _render_interpretation(title, warning_title, sentences, report, styles):
    elements = [
        Paragraph(f"<b>{title}</b>", styles["heading2"]),
        HRFlowable(width="100%", thickness=0.8, color=MID_BLUE, spaceAfter=3 * mm, spaceBefore=0),
    ]
    problems = [warning_text(code, values) for code, values in review_input(report)]
    if problems:
        elements.append(Paragraph(f"<b>{warning_title}:</b> {pdf_text(' '.join(problems))}", styles["disclaimer"]))
    # One paragraph per finding: a single block of this length is not read.
    elements.extend(Paragraph(pdf_text(sentence), styles["body"]) for sentence in sentences)
    elements.append(Spacer(1, 4 * mm))
    return elements


def build_interpretation_paragraph(report, styles):
    """Build an interpretive summary paragraph in English."""
    pathogenic = _extract_pathogenic_variants(report)
    pgx = [p for p in _extract_pgx_alerts(report) if p["called"]]
    rare_dmg = _extract_rare_damaging(report)
    metrics = _extract_metrics(report)
    acmg = _extract_acmg_cancer(report)
    hom_het = metrics.get("hom_het_ratio", 0)
    rare_count = count_value(metrics.get("Rare + computationally damaging", ""))
    sample_id = report["sample_id"] or "this sample"

    sentences = []

    # Pathogenic variants
    if pathogenic:
        n_path = sum(v["classification"] == "pathogenic" for v in pathogenic)
        sentences.append(
            f"The exome analysis of {sample_id} lists {len(pathogenic)} variant(s) reported in ClinVar as "
            f"pathogenic ({n_path}) or likely pathogenic ({len(pathogenic) - n_path}), "
            f"in: {', '.join(dict.fromkeys(v['gene'] for v in pathogenic))}."
        )
        conditions = sorted({v["condition"] for v in pathogenic if v["condition"].strip("-. ")})
        if conditions:
            sentences.append(f"Conditions linked to these variants: {'; '.join(conditions)}.")
        by_zyg = {z: ", ".join(dict.fromkeys(v["gene"] for v in pathogenic if v["zygosity"] == z))
                  for z in ("Hom", "Hemi", "Het", "")}
        if by_zyg["Hom"]:
            sentences.append(
                f"Homozygous (both copies affected, so a recessive condition can be present): {by_zyg['Hom']}.")
        if by_zyg["Hemi"]:
            sentences.append(f"Hemizygous (the only copy is affected): {by_zyg['Hemi']}.")
        if by_zyg["Het"]:
            sentences.append(
                f"Heterozygous (one copy affected): {by_zyg['Het']}. For a recessive condition one copy usually means "
                f"carrier status, not disease; for a dominant condition one copy can be enough. "
                f"Check the inheritance of each condition.")
        if by_zyg[""]:
            sentences.append(f"Zygosity is not stated for: {by_zyg['']}.")
    elif plp_assessed(report):
        sentences.append(
            f"The exome analysis of {sample_id} lists no variants reported as pathogenic or likely pathogenic in "
            f"ClinVar. This does not exclude a genetic cause: see Limitations."
        )
    else:
        sentences.append(
            f"Clinically significant variants could not be assessed for {sample_id}: the input has no ClinVar "
            f"classification table. This is not a negative result."
        )

    # ACMG / Cancer: subsets of the variants above, not further findings
    parts = []
    if acmg["acmg_plp"] > 0:
        parts.append(f"{acmg['acmg_plp']} in ACMG SF v3.2 medically actionable genes")
    if acmg["cancer_plp"] > 0:
        parts.append(f"{acmg['cancer_plp']} in cancer predisposition genes")
    if parts:
        sentences.append(
            f"The input counts pathogenic or likely pathogenic variants by panel: {' and '.join(parts)}. "
            f"The panels overlap, so do not add these counts. They may require specialised clinical follow-up.")

    # PGx
    if pgx:
        copies = {"Hom": "two copies", "Het": "one copy", "Hemi": "one copy"}
        items = []
        for p in pgx:
            name = " ".join(filter(None, [p["gene"], p["allele"]]))
            details = [copies.get(p["zygosity"], ""), p["effect"]]
            text = f"{name} ({', '.join(filter(None, details))}"
            items.append(text + (f"; affects {p['meds']})" if p["meds"] else ")"))
        sentences.append(
            f"Pharmacogenomic variants were detected: {'; '.join(items)}. The effect named is that of the allele. "
            f"With one copy, the person's overall function also depends on the other allele, which is not reported "
            f"here, so this is not a metaboliser phenotype. Confirm with a validated assay before prescribing."
        )

    # Homozygosity. Expected het/hom 1.4-2.0 by ancestry: Wang et al. 2015, Bioinformatics 31:318 (PMC4308666).
    if hom_het > 1.0:
        sentences.append(
            f"Homozygosity is elevated (Hom/Het ratio = {hom_het:.2f}; about 0.5 to 0.7 is typical, that is Het/Hom "
            f"1.4 to 2.0). This may reflect parental relatedness, population structure or a technical problem such as "
            f"missed heterozygous calls, and matters when interpreting recessive disease risk."
        )

    # Rare damaging
    if rare_count:
        top_genes = ", ".join(dict.fromkeys(v["gene"] for v in rare_dmg[:3]))
        sentences.append(
            f"{rare_count:,} rare variants predicted damaging by software were prioritised"
            + (f", including variants in {top_genes}" if top_genes else "")
            + ". These are predictions, not established pathogenic variants, and need correlation with the phenotype."
        )

    # Closing
    sentences.append(
        "Clinically relevant variants should be validated by Sanger sequencing or another independent method, and the "
        "patient referred to a clinical genetics service for counselling and family evaluation as appropriate."
    )

    return _render_interpretation("Results Interpretation", "Check before use", sentences, report, styles)


# ── Ancestry section ────────────────────────────────────────────────────

def _build_ancestry_section(sample_id, styles):
    """Build ancestry section showing admixture percentages."""
    elements = []
    elements.append(Paragraph(
        f'<font color="{MID_BLUE.hexval()}">8.</font> '
        f'Ancestry Estimation',
        styles["heading1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.8, color=LIGHT_BLUE,
        spaceAfter=3 * mm, spaceBefore=0
    ))

    json_path = ANCESTRY_DIR / "ancestry_results.json" if ANCESTRY_DIR else None
    ancestry_data = None
    if json_path and json_path.exists():
        ancestry_data = json.loads(json_path.read_text(encoding="utf-8")).get(sample_id)

    if ancestry_data:
        props = ancestry_data["proportions"]
        if sum(props.values()) <= 1.01:  # fractions, not percentages
            props = {pop: 100 * value for pop, value in props.items()}
        n_markers = ancestry_data["n_markers"]
        sorted_pops = sorted(props.items(), key=lambda x: -x[1])

        top_pop, top_pct = sorted_pops[0]
        components = [f"{pop} ({pct:.1f}%)" for pop, pct in sorted_pops if pct >= 0.5]

        interp = (
            f"The ancestral composition of {sample_id} was estimated using "
            f"non-negative least squares (NNLS) decomposition of observed "
            f"allele frequencies against continental reference populations "
            f"from the 1000 Genomes Project, using "
            f"{n_markers:,} ancestry-informative markers (AIMs). "
            f"The predominant component is <b>{top_pop} ({top_pct:.1f}%)</b>"
            + (f", followed by {', '.join(components[1:])}." if components[1:] else ".")
        )
        elements.append(Paragraph(interp, styles["body"]))
        elements.append(Spacer(1, 3 * mm))

        headers = ["Ancestral Category", "Proportion (%)"]
        rows = [[pop, f"{pct:.1f}%"] for pop, pct in sorted_pops]
        t = build_clinical_table(headers, rows, styles)
        elements.append(t)
        elements.append(Spacer(1, 2 * mm))

        pie_path = ANCESTRY_DIR / f"{sample_id}_ancestry_pie.png"
        if pie_path.exists():
            elements.append(Spacer(1, 2 * mm))
            usable_w = PAGE_W - 2 * MARGIN
            img_w = usable_w * 0.65
            img_h = img_w * 0.78
            img = Image(str(pie_path), width=img_w, height=img_h)
            img.hAlign = "CENTER"
            elements.append(img)
            elements.append(Spacer(1, 2 * mm))

        elements.append(Paragraph(
            f"<i>Estimation based on {n_markers:,} ancestry-informative markers "
            f"(AIMs) with known population frequencies from the 1000 Genomes "
            f"Project. Method: non-negative least squares (NNLS).</i>",
            styles["small"]
        ))
    else:
        elements.append(Paragraph(
            "No ancestry data available for this sample.",
            styles["body"]
        ))

    elements.append(Spacer(1, 2 * mm))
    return elements


# ── Limitations section ─────────────────────────────────────────────────

def _build_limitations_section(styles):
    """Build limitations section in English."""
    elements = []
    elements.append(Paragraph(
        f'<font color="{MID_BLUE.hexval()}">9.</font> Limitations',
        styles["heading1"]
    ))
    elements.append(HRFlowable(
        width="100%", thickness=0.8, color=LIGHT_BLUE,
        spaceAfter=3 * mm, spaceBefore=0
    ))

    limitations = [
        (
            "Exome coverage",
            "Whole exome sequencing (WES) captures approximately 1-2% of the "
            "genome, corresponding to protein-coding regions. Variants in deep "
            "intronic, intergenic, regulatory, or non-coding DNA regions are "
            "not detected by this methodology. Large structural variants "
            "(deletions, duplications, inversions) and repeat expansions are "
            "also not reliably detected by WES."
        ),
        (
            "Variant classification",
            "Pathogenicity classifications are derived from ClinVar and "
            "reflect the consensus of submitting laboratories at the time "
            "of annotation. These classifications may change as new evidence "
            "accumulates. Variants of uncertain significance (VUS) should "
            "not be interpreted as pathogenic or benign."
        ),
        (
            "Pharmacogenomics",
            "Pharmacogenomic star alleles are inferred from individual "
            "variants (SNVs) and do not include copy number analysis (CNV), "
            "which is particularly relevant for CYP2D6. Metaboliser phenotype "
            "assignment requires clinical validation through certified "
            "pharmacogenomic assays before modifying any prescription."
        ),
        (
            "Ancestry estimation",
            "Ancestry is estimated by correlating allele frequencies with "
            "continental reference populations (1000 Genomes, gnomAD). This "
            "method provides a continental-level approximation but does not "
            "replace a formal principal component analysis (PCA) with a dense "
            "reference panel such as the Simons Genome Diversity Project. "
            "Low variant overlap between WES and genomic reference panels "
            "limits subcontinental resolution."
        ),
        (
            "Fitness and nutrition traits",
            "Genotype-phenotype associations for nutrition and fitness traits "
            "are based on observational studies with generally modest effect "
            "sizes. These findings should not be used as the sole basis for "
            "dietary or exercise recommendations. Evidence grades (A, B, C) "
            "reflect the level of replication in the literature, not the "
            "magnitude of the effect."
        ),
        (
            "Homozygosity and consanguinity",
            "A high ratio of homozygous to heterozygous calls may be due "
            "to population structure, consanguinity, or missed heterozygous "
            "calls. A formal analysis with whole-genome data and inbreeding "
            "coefficients (F-statistics) would be required to distinguish "
            "between these causes."
        ),
        (
            "Clinical validation",
            "This report is generated for research purposes and has not been "
            "validated according to accredited clinical laboratory standards "
            "(ISO 15189). All variants with potential clinical relevance must "
            "be confirmed by Sanger sequencing or another independent "
            "methodology in a certified laboratory before making medical "
            "decisions."
        ),
    ]

    for title, text in limitations:
        elements.append(Paragraph(
            f"\u2022  <b>{title}</b>: {text}",
            styles["bullet"]
        ))
        elements.append(Spacer(1, 1.5 * mm))

    elements.append(Spacer(1, 2 * mm))
    return elements


# ── Section rendering ───────────────────────────────────────────────────

def clean_md_text(text):
    """Convert markdown bold/italic to reportlab tags, leaving star alleles (*4/*17) alone."""
    text = pdf_text(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*/])\*(?=[^\s\d*])([^*]+?)(?<=[^\s])\*(?![\w*])", r"<i>\1</i>", text)
    return text.replace("\u2014", " - ").replace("\u2013", "-")


def render_section(section, styles):
    """Convert a parsed section into reportlab flowables (English)."""
    elements = []
    heading = section["heading"]
    body = section["body"]

    num_match = re.match(r"(\d+)\.\s+(.*)", heading)
    if num_match:
        num, title = num_match.groups()
        h_text = f'<font color="{MID_BLUE.hexval()}">{num}.</font> {pdf_text(title)}'
    else:
        h_text = pdf_text(heading)

    elements.append(Paragraph(h_text, styles["heading1"]))
    elements.append(HRFlowable(
        width="100%", thickness=0.8, color=LIGHT_BLUE,
        spaceAfter=3 * mm, spaceBefore=0
    ))

    parts = extract_tables_and_text(body)

    for kind, content in parts:
        if kind == "table":
            headers, rows = parse_table(content)
            if headers and rows:
                max_rows = len(rows) if any(t in section["heading"] for t in FULL_TABLE_SECTIONS) else MAX_ROWS
                total_rows = len(rows)
                truncated = False
                if len(rows) > max_rows:
                    rows = rows[:max_rows]
                    truncated = True

                t = build_clinical_table(headers, rows, styles)
                elements.append(t)
                if truncated:
                    elements.append(Paragraph(
                        f"<i>(showing the first {max_rows} of {total_rows} rows; "
                        f"the rest are in the source markdown report)</i>",
                        styles["small"]
                    ))
                elements.append(Spacer(1, 3 * mm))

        elif kind == "text":
            lines = content.split("\n")
            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue

                if stripped.startswith("### "):
                    sub = stripped[4:].replace("**", "")
                    elements.append(Paragraph(pdf_text(sub), styles["heading2"]))

                elif stripped.startswith("- "):
                    bullet_text = clean_md_text(stripped[2:])
                    elements.append(Paragraph(
                        f"\u2022  {bullet_text}", styles["bullet"]
                    ))

                elif "Disclaimer" in stripped or "not a clinical" in stripped.lower():
                    en_text = (
                        "This report is generated for research and educational "
                        "purposes only. It is not a clinical diagnostic report "
                        "and should not be used for making medical decisions "
                        "without consulting a qualified healthcare professional. "
                        "Variant classifications reflect ClinVar submissions at "
                        "the time of annotation and may change as evidence "
                        "accumulates."
                    )
                    elements.append(Paragraph(en_text, styles["disclaimer"]))

                elif stripped.startswith("*Report prepared"):
                    elements.append(Spacer(1, 2 * mm))
                    sig = stripped.strip("*")
                    elements.append(Paragraph(
                        clean_md_text(sig), styles["small"]
                    ))

                elif stripped.startswith("**") and stripped.endswith("**"):
                    elements.append(Paragraph(
                        clean_md_text(stripped), styles["body_bold"]
                    ))

                else:
                    cleaned = clean_md_text(stripped)
                    if cleaned and not stripped.startswith("|") and not stripped.startswith("---"):
                        elements.append(Paragraph(cleaned, styles["body"]))

    return elements


# ── Build PDF (English) ─────────────────────────────────────────────────

def build_sample_pdf_en(md_path, output_path):
    """Generate an English clinical PDF from a WES markdown report."""
    _require_reportlab()
    report = parse_markdown_report(md_path)
    sample_id = report["sample_id"] or md_path.stem.split("_")[0]
    report["sample_id"] = sample_id
    check_identity(md_path, sample_id)
    if not report["sections"]:
        raise ValueError("no numbered sections (## 1. Exome Summary ...) found: this is not a WES markdown report")
    styles = build_styles()

    doc = BaseDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=75 * mm,
        bottomMargin=18 * mm,
        title=f"WES Clinical Report - {sample_id}",
        author=PREPARED_BY or f"ClawBio {SKILL_NAME}",
        subject="Whole Exome Sequencing Clinical Report",
    )
    doc._sample_id = sample_id
    cover = cover_metadata(report)
    if not report["metadata"].get("Reference"):
        cover.append("Genome build not stated")
    doc._cover_line = "  |  ".join(cover)
    project = report["metadata"].get("Project", "")
    doc._project = f"Project {project}" if project else ""

    frame_cover = Frame(
        MARGIN, 18 * mm,
        PAGE_W - 2 * MARGIN, PAGE_H - 75 * mm - 18 * mm,
        id="cover_frame"
    )
    frame_body = Frame(
        MARGIN, 18 * mm,
        PAGE_W - 2 * MARGIN, PAGE_H - 28 * mm - 18 * mm,
        id="body_frame"
    )

    doc.addPageTemplates([
        PageTemplate(id="cover", frames=frame_cover, onPage=first_page_header_en),
        PageTemplate(id="body", frames=frame_body, onPage=header_footer_en),
    ])

    elements = []
    elements.append(NextPageTemplate("body"))

    # KPI cards
    if report["sections"]:
        kpis = extract_exome_kpis((find_section(report, "Exome Summary") or {"body": ""})["body"])
        if kpis:
            elements.append(Spacer(1, 2 * mm))
            elements.append(build_kpi_row(kpis, styles))
            elements.append(Spacer(1, 4 * mm))

    # Interpretive paragraph
    interp = build_interpretation_paragraph(report, styles)
    elements.extend(interp)

    # Render all sections
    for section in report["sections"]:
        section_elements = render_section(section, styles)
        elements.extend(section_elements)
        elements.append(Spacer(1, 2 * mm))

    # Section 8: Ancestry
    elements.extend(_build_ancestry_section(sample_id, styles))

    # Section 9: Limitations
    elements.extend(_build_limitations_section(styles))

    # Final disclaimer
    elements.append(Spacer(1, 6 * mm))
    elements.append(HRFlowable(width="100%", thickness=1, color=ACCENT_RED,
                               spaceAfter=3 * mm))

    disclaimer_en = (
        "IMPORTANT NOTICE: This report is generated for research and "
        "educational purposes only. It is not a clinical diagnostic report, "
        "has not been validated for clinical use, and should not be used for "
        "making medical decisions without consulting a qualified healthcare "
        "professional and performing appropriate confirmatory testing. Variant "
        "classifications reflect ClinVar submissions at the time of annotation "
        "and may change as evidence accumulates. Pharmacogenomic predictions "
        "require clinical validation before modifying drug prescriptions."
    )
    elements.append(Paragraph(disclaimer_en, styles["disclaimer"]))

    elements.append(Paragraph(
        "ClawBio is a research and educational tool. It is not a medical device and does not provide clinical "
        "diagnoses. Consult a healthcare professional before making any medical decisions.",
        styles["disclaimer"]
    ))
    prepared = f"Report prepared by {PREPARED_BY} with" if PREPARED_BY else "Report generated by"
    elements.append(Paragraph(pdf_text(
        f"{prepared} ClawBio {SKILL_NAME} v{skill_version(__file__)} on {datetime.now().strftime('%d %B %Y')}. "
        f"Source file: {md_path.name}."), styles["small"]))

    doc.build(elements)
    return output_path


# ── CLI ─────────────────────────────────────────────────────────────────

def _build_argparser():
    import argparse
    parser = argparse.ArgumentParser(description=TXT["description"])
    parser.add_argument("--input", help="One WES markdown report")
    parser.add_argument("--report-dir", help="Folder of <Sample>_WES_Report.md files")
    parser.add_argument("--output-dir", "--output", dest="output_dir", help="Output folder for the PDFs")
    parser.add_argument("--samples", help="Comma-separated samples from --report-dir (default: all of them)")
    parser.add_argument("--logo-left", help="Left institutional logo (JPG/PNG)")
    parser.add_argument("--logo-right", help="Right institutional logo (JPG/PNG)")
    parser.add_argument("--ancestry-dir", help="Folder with ancestry_results.json, for section 8")
    parser.add_argument("--prepared-by", default="", help="Name to print as the person who prepared the report")
    parser.add_argument("--demo", action="store_true",
                        help="Run with the bundled synthetic report (examples/demo_WES_Report.md)")
    return parser


def main():
    import shlex
    import traceback

    from clawbio.common.report import write_result_json
    from clawbio.common.reproducibility import (
        ReproCommand, ReproPath, write_checksums, write_environment_yml,
        write_portable_commands_sh,
    )

    parser = _build_argparser()
    args = parser.parse_args()
    if not args.output_dir:
        parser.error("--output is required")
    if not (args.demo or args.input or args.report_dir):
        parser.error("give --input <report.md>, --report-dir <folder> or --demo")
    for flag, value in (("--logo-left", args.logo_left), ("--logo-right", args.logo_right),
                        ("--ancestry-dir", args.ancestry_dir)):
        if value and not Path(value).exists():
            parser.error(f"{flag}: {value} not found")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _mod = sys.modules[__name__]
    _mod.LOGO_LEFT, _mod.LOGO_RIGHT = args.logo_left, args.logo_right
    _mod.ANCESTRY_DIR = Path(args.ancestry_dir) if args.ancestry_dir else None
    _mod.PREPARED_BY = args.prepared_by

    suffix = "_WES_Report"
    if args.demo:
        files = {"demo": Path(__file__).resolve().parent / "examples" / "demo_WES_Report.md"}
    elif args.input:
        files = {Path(args.input).stem.removesuffix(suffix): Path(args.input)}
    else:
        report_dir = Path(args.report_dir)
        names = ([s.strip() for s in args.samples.split(",") if s.strip()] if args.samples
                 else [p.stem.removesuffix(suffix) for p in sorted(report_dir.glob(f"*{suffix}.md"))])
        files = {name: report_dir / f"{name}{suffix}.md" for name in names}

    generated, results = [], []
    for name, md_file in files.items():
        entry = {"sample": name, "source": md_file.name}
        results.append(entry)
        pdf_file = output_dir / f"{name}{PDF_SUFFIX}.pdf"
        try:
            if not md_file.is_file():
                raise FileNotFoundError(f"{md_file.name} not found")
            build_sample_pdf_en(md_file, pdf_file)
            entry.update(status="ok", pdf=pdf_file.name, **summarise_report(parse_markdown_report(md_file)))
            generated.append(pdf_file)
            print(f"  OK       {name}: {pdf_file}")
            for warning in entry["warnings"]:
                print(f"  WARNING  {name}: {warning}")
        except Exception as e:
            entry.update(status="error", error=str(e))
            print(f"  FAILED   {name}: {e}", file=sys.stderr)
            if not isinstance(e, (ValueError, FileNotFoundError, ImportError)):
                traceback.print_exc()

    failed = len(results) - len(generated)
    print(f"Generated {len(generated)}/{len(results)} PDF reports")
    status = "ok" if generated and not failed else "partial" if generated else "error"
    result_path = write_result_json(
        output_dir, skill=SKILL_NAME, version=skill_version(__file__), status=status, ok=status == "ok",
        summary={"reports_requested": len(results), "reports_generated": len(generated), "reports_failed": failed},
        data={"samples": results},
    )

    if args.demo:
        replay = ["--demo"]
    elif args.input:
        replay = ["--input", ReproPath(Path(args.input).resolve())]
    else:
        replay = ["--report-dir", ReproPath(Path(args.report_dir).resolve()),
                  "--samples", shlex.quote(",".join(files))]
    for flag, value in (("--logo-left", args.logo_left), ("--logo-right", args.logo_right),
                        ("--ancestry-dir", args.ancestry_dir)):
        if value:
            replay += [flag, ReproPath(Path(value).resolve())]
    if args.prepared_by:
        replay += ["--prepared-by", shlex.quote(args.prepared_by)]
    commands_path = write_portable_commands_sh(
        output_dir,
        ReproCommand(
            script_path=Path("skills") / SKILL_NAME / Path(__file__).name,
            args=[*replay, "--output", ReproPath(output_dir, anchor="output_dir")],
        ),
        repo_root=Path(__file__).resolve().parents[2],
    )
    environment_path = write_environment_yml(output_dir, f"clawbio-{SKILL_NAME}", ["reportlab>=4.0"])
    # last: covers the PDFs and the files above
    write_checksums([*generated, result_path, commands_path, environment_path], output_dir, anchor=output_dir)
    if status != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()

"""drug-photo has no script: SKILL.md tells the agent how to read a photo and which pharmgx-reporter command to run.
These tests hold SKILL.md to what that command really does, and to facts from outside the code."""

import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent
ROOT = SKILL.parent.parent
REPORTER = SKILL.parent / "pharmgx-reporter" / "pharmgx_reporter.py"
sys.path.insert(0, str(REPORTER.parent))
import pharmgx_reporter as pgx  # noqa: E402

TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
# CYP2C19 panel, GRCh37 positions from dbSNP; rs4244285 A is *2 (no function): CPIC clopidogrel 2022, PMC9287492, Table 1.
CYP2C19 = {"rs4244285": ("10", 96541616, "AA"), "rs4986893": ("10", 96540410, "GG"),
           "rs12248560": ("10", 96521657, "CC"), "rs28399504": ("10", 96522463, "AA")}


def genotype(path, snps):
    path.write_text("# rsid\tchromosome\tposition\tgenotype\n"
                    + "".join(f"{r}\t{c}\t{p}\t{g}\n" for r, (c, p, g) in snps.items()), encoding="utf-8")
    return path


def look_up(*args):
    return subprocess.run([sys.executable, str(REPORTER), *map(str, args)], capture_output=True, text=True, timeout=60)


def supported():
    block = TEXT.split("| Gene | Drugs |")[1].split("\n\n")[0]
    rows = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", block, re.M)
    return {drug: gene for gene, drugs in rows if not gene.startswith("-") for drug in drugs.split(", ")}


def test_supported_table_is_the_scripts_table():
    """0.1.0 said 51 drugs, and listed genes by example only."""
    real = {k.lower(): v.get("gene") or "CYP2C9 + VKORC1" for k, v in pgx.GUIDELINES.items()}
    assert supported() == real and f"{len(real)} drugs." in TEXT


def test_every_generic_name_resolves_to_itself():
    """The workflow relies on this: with the full generic name there is no guessing."""
    assert [d for d in supported() if (pgx.resolve_drug_name(d) or "").lower() != d] == []


def test_poor_metaboliser_card(tmp_path):
    """CYP2C19 *2/*2 is a poor metaboliser, and CPIC says avoid clopidogrel if possible after ACS or PCI
    (PMC9287492, Tables 1 and 2). SKILL.md shows this card."""
    out = look_up("--input", genotype(tmp_path / "g.txt", CYP2C19), "--drug", "clopidogrel", "--dose", "75mg").stdout
    card = TEXT.split("From a synthetic genotype with CYP2C19 rs4244285 AA:")[1].split("```")[1]
    for line in filter(str.strip, card.splitlines()):
        assert line in out, line


def test_untested_gene_gives_no_answer(tmp_path):
    """Without the *2 position the gene is not read. The card must not say standard dosing."""
    snps = {k: v for k, v in CYP2C19.items() if k != "rs4244285"}
    out = look_up("--input", genotype(tmp_path / "g.txt", snps), "--drug", "clopidogrel").stdout
    assert "INSUFFICIENT DATA" in out and "STANDARD" not in out


# Active ingredients: Lasix is furosemide (drugs.com/pro/lasix.html), Lodine is etodolac (drugs.com/pro/lodine.html).
CONFUSED = {"Lasix": "furosemide", "Lodine": "etodolac", "Tylenol": "acetaminophen", "Pitavastatin": "pitavastatin"}


@pytest.mark.parametrize("name,ingredient", CONFUSED.items())
def test_confusable_names_are_warned_about(name, ingredient):
    """None of these ingredients is in the table, so no card for them can be right. The skill must name each one."""
    assert ingredient not in supported() and f"`{name}`" in TEXT


@pytest.mark.parametrize("name", CONFUSED)
@pytest.mark.xfail(reason="pharmgx-reporter resolve_drug_name guesses near spellings and parts of names", strict=False)
def test_confusable_names_are_not_resolved(name):
    """The fault itself, in pharmgx-reporter. When it is fixed there, drop the warning in SKILL.md."""
    assert pgx.resolve_drug_name(name) is None


def test_dose_is_not_checked(tmp_path):
    """SKILL.md says so. If the script starts to check doses, that text must change."""
    snps = {**CYP2C19, "rs4244285": ("10", 96541616, "GG")}
    out = look_up("--input", genotype(tmp_path / "g.txt", snps), "--drug", "clopidogrel", "--dose", "9000mg").stdout
    assert ("9000mg" in out) and "It is **not** checked" in TEXT


def commands():
    code = "\n".join(re.findall(r"```bash\n(.*?)```", TEXT, re.S))
    return [c for c in code.splitlines() if c.startswith("python ")]


@pytest.mark.parametrize("command", commands())
def test_documented_commands_run_and_write_nothing(command, tmp_path):
    path = genotype(tmp_path / "g.txt", CYP2C19)
    argv = shlex.split(command.replace("/path/to/genotype.txt", str(path)))
    done = subprocess.run([sys.executable, str(ROOT / argv[1]), *argv[2:]], capture_output=True, text=True,
                          timeout=90, cwd=tmp_path)
    assert done.returncode == 0 and "Identified:" in done.stdout, done.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["g.txt"]


def test_demo_is_only_shown_as_a_demo():
    """0.1.0 told the agent to run `--demo --drug Plavix` on a user's photo, which prints the donor's genotype under
    "YOUR GENETIC PROFILE"."""
    outside = TEXT.replace(TEXT.split("## Demo")[1].split("\n## ")[0], "")
    assert not re.search(r"^python .*--demo", outside, re.M)
    assert "Never use `--demo` in its place" in TEXT


def test_photo_index_matches_the_folder():
    folder = SKILL / "demo-images"
    listed = set(re.findall(r"^\| (\S+\.jpg)", (folder / "INDEX.md").read_text(encoding="utf-8"), re.M))
    assert listed == {p.name for p in folder.glob("*.jpg")}

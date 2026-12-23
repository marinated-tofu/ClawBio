"""Known answers for phylogenetics-builder.

- The demo alignment was simulated (HKY, 1,500 sites) along the tree in TRUE_SPLITS, so the right topology is known.
- Support values belong to branches, not to nodes (Czech, Huerta-Cepas and Stamatakis 2017, Mol Biol Evol 34:1535-1542,
  doi:10.1093/molbev/msx055): rooting must keep each value on the split it was measured for.
- UFBoot support is read against 95, the standard bootstrap against 70 (IQ-TREE documentation, FAQ).
- RAxML-NG writes unequal-frequency models with "uf" and accepts +F for empirical frequencies (RAxML-NG model table).
"""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
from io import StringIO
from pathlib import Path

import pytest
from Bio import Phylo
from hypothesis import given, settings, strategies as st

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "phylogenetics_builder.py"
spec = importlib.util.spec_from_file_location("phylo_known", SCRIPT)
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)
needs_iqtree = pytest.mark.skipif(not (shutil.which("iqtree2") or shutil.which("iqtree")), reason="IQ-TREE not installed")
needs_mafft = pytest.mark.skipif(not shutil.which("mafft"), reason="MAFFT not installed")

RODENTS = {"Mus_musculus", "Rattus_norvegicus"}
TRUE_SPLITS = [
    {"Pan_troglodytes", "Pan_paniscus"},
    {"Pan_troglodytes", "Pan_paniscus", "Homo_sapiens"},
    {"Pan_troglodytes", "Pan_paniscus", "Homo_sapiens", "Gorilla_gorilla"},
    {"Pan_troglodytes", "Pan_paniscus", "Homo_sapiens", "Gorilla_gorilla", "Pongo_pygmaeus"},
    {"Pan_troglodytes", "Pan_paniscus", "Homo_sapiens", "Gorilla_gorilla", "Pongo_pygmaeus", "Nomascus_leucogenys"},
    {"Macaca_mulatta", "Papio_anubis"},
    RODENTS | {"Lemur_catta"},
    RODENTS,
    RODENTS | {"Lemur_catta", "Callithrix_jacchus"},
]


TAXA = frozenset(line[1:].strip() for line in (SKILL / "demo_alignment.fasta").read_text().splitlines() if line.startswith(">"))
# A split has two sides; keep the smaller one, and the first in order when both hold half of the taxa.
TRUTH = {min(frozenset(s), TAXA - s, key=lambda x: (len(x), sorted(x))) for s in TRUE_SPLITS}


def run(*args, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, env=env)


def splits(newick):
    """{smaller side of each internal branch: its label}"""
    tree = Phylo.read(StringIO(newick), "newick")
    every = frozenset(t.name for t in tree.get_terminals())
    out = {}
    for clade in tree.find_clades(terminal=False):
        side = frozenset(t.name for t in clade.get_terminals())
        if clade is tree.root or len(side) in (1, len(every) - 1):
            continue
        key = min(side, every - side, key=lambda s: (len(s), sorted(s)))
        out[key] = clade.confidence if clade.confidence is not None else clade.name
    return out


def path(newick, a, b):
    return Phylo.read(StringIO(newick), "newick").distance(a, b)


T = "(A:1,B:2,((C:1,D:1)91:1,(E:1,(F:1,G:4)73:1)88:1)99:1);"


@pytest.mark.parametrize("outgroup,expected", [("A", {"A"}), ("F,G", {"F", "G"}), ("C,D", {"C", "D"})])
def test_outgroup_rooting_makes_two_sides_and_keeps_support_on_its_split(outgroup, expected):
    rooted = pb.root_outgroup(T, outgroup.split(","))
    root = Phylo.read(StringIO(rooted), "newick").root
    sides = [{t.name for t in c.get_terminals()} for c in root.clades]
    assert len(sides) == 2 and expected in sides
    assert splits(rooted) == splits(T)
    assert path(rooted, "A", "G") == pytest.approx(path(T, "A", "G"))


def test_an_outgroup_that_is_not_one_group_is_refused():
    with pytest.raises(ValueError, match="not one group"):
        pb.root_outgroup(T, ["A", "F"])
    with pytest.raises(ValueError, match="Zebra"):
        pb.root_outgroup(T, ["Zebra"])


def test_midpoint_is_half_of_the_longest_path():
    """Longest path B to G: 2 + 1 + 1 + 1 + 4 = 9, so both sit 4.5 from the root."""
    rooted = pb.root_midpoint(T)
    tree = Phylo.read(StringIO(rooted), "newick")
    assert tree.distance("B") == pytest.approx(4.5) and tree.distance("G") == pytest.approx(4.5)
    assert len(tree.root.clades) == 2 and splits(rooted) == splits(T)


@st.composite
def trees(draw):
    r = random.Random(draw(st.integers(0, 10**6)))
    nodes = [f"t{i}:{r.randint(1, 9)}" for i in range(draw(st.integers(4, 10)))]
    while len(nodes) > 3:
        r.shuffle(nodes)
        a, b = nodes.pop(), nodes.pop()
        nodes.append(f"({a},{b}){r.randint(1, 100)}:{r.randint(1, 9)}")
    return "(" + ",".join(nodes) + ");"


@given(trees())
@settings(max_examples=150, deadline=None)
def test_rooting_never_changes_splits_support_or_distances(newick):
    names = [t.name for t in Phylo.read(StringIO(newick), "newick").get_terminals()]
    for rooted in (pb.root_midpoint(newick), pb.root_outgroup(newick, [names[0]])):
        assert splits(rooted) == splits(newick)
        for a, b in zip(names, names[1:]):
            assert path(rooted, a, b) == pytest.approx(path(newick, a, b))


def test_support_is_blank_where_there_is_none():
    """Tips and the root once got support 100, and a branch without a value too."""
    rows = {r["node"]: r for r in pb.newick_to_table("(A:1,B:1,(C:1,D:1)62.9:1,(E:1,F:1):1);")}
    assert rows["A"]["support"] is None
    values = [r["support"] for r in rows.values() if r["support"] is not None]
    assert values == [62.9]


def test_three_support_values_are_kept_apart():
    row = [r for r in pb.newick_to_table("(A:1,B:1,(C:1,D:1)80.5/0.85/97:1);") if r["support"] is not None][0]
    assert (row["alrt"], row["abayes"], row["support"]) == (80.5, 0.85, 97)


@pytest.mark.parametrize("iqtree,raxml", [
    ("TIM3+F+G4", "TIM3uf+F+G4"), ("TIM3e+G4", "TIM3+G4"), ("TVMe+I+G4", "TVMef+I+G4"), ("TVM+F+R3", "TVM+F+R3"),
    ("TNe+G4", "TN93ef+G4"), ("TN+F+G4", "TN93+F+G4"), ("K3Pu+F", "K81uf+F"), ("K2P+I", "K80+I"), ("GTR+F+G4", "GTR+F+G4"),
    ("TPM2u+F+ASC", "TPM2uf+F+ASC_LEWIS"), ("LG+F+G4", "LG+F+G4"),
])
def test_model_names_for_raxml_ng(iqtree, raxml):
    assert pb.adapt_model_for_engine(iqtree, "raxml-ng") == raxml


def test_no_model_in_the_log_is_an_error(tmp_path):
    (tmp_path / "x.iqtree").write_text("nothing\n")
    with pytest.raises(ValueError, match="no best-fit model"):
        pb.parse_iqtree_model(tmp_path / "x.iqtree")


def test_demo_without_programs_shows_the_saved_iqtree_result(tmp_path):
    env = {**os.environ, "PATH": "/nonexistent"}
    done = run("--demo", "--output", tmp_path, env=env)
    assert done.returncode == 0, done.stderr
    assert TRUTH == set(splits((tmp_path / "phylo_tree.nwk").read_text()))
    report = (tmp_path / "report.md").read_text()
    assert "not computed in this run" in report


@needs_iqtree
def test_demo_recovers_the_tree_it_was_simulated_on(tmp_path):
    assert run("--demo", "--output", tmp_path).returncode == 0
    got = splits((tmp_path / "phylo_tree.nwk").read_text())
    assert set(got) == TRUTH
    assert min(got.values()) >= 95
    assert json.loads((tmp_path / "result.json").read_text())["run_mode"] == "live"


@needs_iqtree
def test_outgroup_run_is_really_rooted_and_can_be_replayed(tmp_path):
    out = tmp_path / "my run"
    done = run("--input", SKILL / "demo_alignment.fasta", "--aligned", "--model", "HKY+F", "--outgroup", ",".join(RODENTS), "--output", out)
    assert done.returncode == 0, done.stderr
    root = Phylo.read(out / "phylo_tree.nwk", "newick").root
    assert RODENTS in [{t.name for t in c.get_terminals()} for c in root.clades]
    lines = json.loads((out / "result.json").read_text())["chat_summary_lines"]
    assert not any("ModelFinder" in line for line in lines), "the user chose the model"
    sh = (out / "reproducibility" / "commands.sh").read_text()
    assert "--outgroup" in sh and f"'{out}'" in sh


@needs_iqtree
def test_names_with_spaces_stay_apart_and_come_back(tmp_path):
    """IQ-TREE cuts names at the first space, so 'Homo sapiens' and 'Homo erectus' collided."""
    text = (SKILL / "demo_alignment.fasta").read_text().replace("Pan_troglodytes", "Pan troglodytes").replace("Pan_paniscus", "Pan paniscus (bonobo)")
    f = tmp_path / "x.fasta"
    f.write_text(text)
    done = run("--input", f, "--aligned", "--model", "HKY+F", "--outgroup", "Mus_musculus,Rattus_norvegicus", "--output", tmp_path / "o")
    assert done.returncode == 0, done.stderr
    names = {t.name for t in Phylo.read(tmp_path / "o" / "phylo_tree.nwk", "newick").get_terminals()}
    assert {"Pan_troglodytes", "Pan_paniscus_bonobo"} <= names
    assert "Pan paniscus (bonobo)" in (tmp_path / "o" / "tables" / "taxon_names.csv").read_text()


@pytest.mark.parametrize("args,why", [
    (["--outgroup", "Zebra"], "Zebra"), (["--bootstrap", "ufboot", "--three"], "4 sequences"),
])
def test_impossible_requests_stop_before_the_run(tmp_path, args, why):
    f = SKILL / "demo_alignment.fasta"
    if "--three" in args:
        args = args[:-1]
        f = tmp_path / "three.fasta"
        f.write_text(">a\nACGTACGT\n>b\nACGAACGT\n>c\nACGTACCT\n")
    done = run("--input", f, "--aligned", "--output", tmp_path / "o", *args)
    assert done.returncode == 1 and why in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "o" / "report.md").exists()


@needs_iqtree
def test_identical_sequences_and_weak_branches_are_reported(tmp_path):
    r = random.Random(1)
    base = r.choices("ACGT", k=300)

    def mutate(k):
        s = base[:]
        for i in r.sample(range(300), k):
            s[i] = r.choice("ACGT")
        return "".join(s)
    same = mutate(6)
    f = tmp_path / "x.fasta"
    f.write_text(f">one\n{same}\n>twin\n{same}\n" + "".join(f">t{i}\n{mutate(9)}\n" for i in range(5)))
    assert run("--input", f, "--aligned", "--model", "JC", "--output", tmp_path / "o").returncode == 0
    report = (tmp_path / "o" / "report.md").read_text()
    assert "one = twin" in report
    weak = [row for row in csv.DictReader(open(tmp_path / "o" / "tables" / "branch_support.csv")) if row["support"] and float(row["support"]) < 95]
    assert f"{len(weak)} of" in report and "below 95" in report


@needs_iqtree
@needs_mafft
def test_unaligned_input_gives_the_same_tree(tmp_path):
    """Gaps are made by deleting stretches; the splits must not change."""
    r = random.Random(4)
    f = tmp_path / "raw.fasta"
    out = []
    for block in (SKILL / "demo_alignment.fasta").read_text().split(">")[1:]:
        name, seq = block.split("\n", 1)
        seq, i = seq.replace("\n", ""), r.randint(100, 1300)
        out.append(f">{name}\n{seq[:i]}{seq[i + r.randint(3, 12):]}\n")
    f.write_text("".join(out))
    assert run("--input", f, "--model", "HKY+F", "--output", tmp_path / "o").returncode == 0
    assert set(splits((tmp_path / "o" / "phylo_tree.nwk").read_text())) == TRUTH

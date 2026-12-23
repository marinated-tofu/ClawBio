#!/usr/bin/env python3
"""Rebuild the AIMs panel and validation genotypes from a local ezancestry clone.

    git clone https://github.com/arvkevi/ezancestry
    python skills/genome-compare/reference/build_aims_panel.py --ezancestry ezancestry \
      --output skills/genome-compare/reference

See PROVENANCE.md. This writes reference data; it is not part of a skill run.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

_args = argparse.ArgumentParser(description=__doc__)
_args.add_argument("--ezancestry", required=True, help="path to an ezancestry clone")
_args.add_argument("--output", required=True, help="folder to write the panel and validation files to")
_opts = _args.parse_args()
EZ = Path(_opts.ezancestry)
OUT = Path(_opts.output)
K=["afr","eur","eas","sas","amr"]
rows={}; G={}; sets={}
for name,panel in (("Kidd2014","kidd"),("Kosoy2009","seldin")):
    for line in open(EZ/f"data/aisnps/{panel}.aisnp.1kg.vcf"):
        if line.startswith("##"): continue
        p=line.rstrip("\n").split("\t")
        if line[0]=="#": samples=p[9:]; continue
        info=dict(x.split("=",1) for x in p[7].split(";") if "=" in x)
        if "," in p[4]: continue
        rows.setdefault(p[2], dict(rsid=p[2], chrom=p[0], pos_grch37=int(p[1]), ref=p[3], alt=p[4],
                                   **{k: round(float(info[k.upper()+"_AF"]),4) for k in K}, panels=[]))
        if name not in rows[p[2]]["panels"]: rows[p[2]]["panels"].append(name)
        G[p[2]]=np.array([sum(c=="1" for c in x.split(":")[0]) for x in p[9:]])
markers=sorted(rows.values(), key=lambda r:(int(r["chrom"]), r["pos_grch37"]))
panel=dict(meta=dict(
    description="Ancestry-informative SNPs with 1000 Genomes Phase 3 superpopulation allele frequencies",
    populations=[k.upper() for k in K],
    population_labels={"AFR":"African","EUR":"European","EAS":"East Asian","SAS":"South Asian","AMR":"Admixed American"},
    marker_sets={"Kidd2014":"55 AISNPs, Kidd et al. 2014, PMID 24508742",
                 "Kosoy2009":"128 AISNPs, Kosoy et al. 2009 (Seldin lab), PMID 18683858"},
    frequency_source="1000 Genomes Project Phase 3 (release 20130502) *_AF INFO fields, as extracted per marker in arvkevi/ezancestry commit 02eb9fce (MIT), data/aisnps/{kidd,seldin}.aisnp.1kg.vcf",
    build="GRCh37 (positions and ref/alt from the same VCF)",
    retrieved="2026-12-23",
    note="Frequencies are for the ALT allele on the plus strand. A/T and C/G markers are kept but skipped at run time because their strand cannot be resolved from a genotype call alone."),
    markers=markers)
out=OUT/"aims_panel_1kg.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(panel, indent=1)+"\n")
# validation genotypes: 2 samples per superpopulation
meta=pd.read_csv(EZ/"data/aisnps/seldin.1kG.csv")[["sample","population","superpopulation"]].set_index("sample").loc[samples]
# Two samples from each continental group, from populations that are not themselves admixed
# (plus PEL and MXL, the least admixed American populations), so the label is a fair answer.
pick=[]
for pops in (["YRI","ESN"],["GBR","TSI"],["CHB","JPT"],["GIH","ITU"],["PEL","MXL"]):
    for pop in pops: pick.append(meta[meta.population==pop].index[0])
idx={s:i for i,s in enumerate(samples)}
val=pd.DataFrame({"rsid":[m["rsid"] for m in markers], "ref":[m["ref"] for m in markers], "alt":[m["alt"] for m in markers]})
for s in pick:
    val[s]=[["".join([m["ref"]]*2), m["ref"]+m["alt"], "".join([m["alt"]]*2)][G[m["rsid"]][idx[s]]] for m in markers]
val.to_csv(OUT/"validation_1kg_genotypes.csv", index=False)
(OUT/"validation_1kg_labels.json").write_text(json.dumps(
    {s: {"population": meta.loc[s,"population"], "superpopulation": meta.loc[s,"superpopulation"]} for s in pick}, indent=1)+"\n")
print(len(markers), sum(len(m["panels"])==2 for m in markers), pick)
print(json.dumps(markers[0]))

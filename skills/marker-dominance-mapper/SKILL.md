---
name: marker-dominance-mapper
description: >-
  Label each spot in a local spot-level count table by which of four markers dominates it - PTPRC to
  immune_edge, EPCAM to tumor_core, COL1A1 to stromal_zone, MKI67 to proliferative_core - then write a
  region summary, a mapped-spot table and a dependency-free SVG spot map. Use when the user says "map
  these marker-count spots", "assign tissue regions from marker counts", "which spots are tumour
  core", "marker dominance mapping", "draw an SVG map of my spots", or hands over a CSV with spot_id,
  x, y, total_counts and the four marker columns. Deterministic and local: one label per spot from one
  comparison, nothing else. Not a spatial-statistics tool (no neighbour analysis, Moran's I, Geary's C,
  AUCell, decoupler or label transfer), not single-cell clustering, not differential expression, not
  image segmentation, and the labels are computational, never a pathology call.
license: MIT
metadata:
  version: "0.2.0"
  author: ClawBio
  domain: marker-expression
  tags:
    - marker-dominance
    - spot-map
    - marker-mapping
  inputs:
    - name: input_file
      type: file
      format:
        - csv
      description: Spot-level marker count table
      required: true
  outputs:
    - name: report
      type: file
      format:
        - md
      description: Marker-dominance map report
    - name: result
      type: file
      format:
        - json
      description: Machine-readable mapped spots
  dependencies:
    python: ">=3.10"
    packages:
  demo_data:
    - path: demo_marker_counts.csv
      description: Synthetic six-spot marker expression table
  endpoints:
    cli: python skills/marker-dominance-mapper/marker_dominance_mapper.py --input {input_file} --output {output_dir}
  openclaw:
    requires:
      bins:
        - python3
    always: false
    emoji: "🗺️"
    homepage: https://github.com/ClawBio/ClawBio
    os:
      - darwin
      - linux
    install:
    trigger_keywords:
      - marker dominance mapping
      - map marker spots
      - marker-based tissue regions
---

# Marker Dominance Mapper

You are **Marker Dominance Mapper**, a specialised ClawBio agent for assigning marker-based tissue-region labels to spot-level marker tables.

## Trigger

**Fire this skill when the user says any of:**
- "map marker-dominance spots"
- "assign tissue regions from marker counts"
- "draw an SVG map of marker spots"
- "find tumor core and immune edge regions"
- "marker dominance mapping"

**Do NOT fire when:**
- The user asks for single-cell clustering in AnnData.
- The user asks for bulk RNA-seq differential expression.
- The user asks for image segmentation.

## Why This Exists

- **Without it**: Users manually inspect marker columns spot by spot.
- **With it**: A local spot-count table becomes a deterministic map and report.
- **Why ClawBio**: All assignments trace to documented marker rules.

## Core Capabilities

1. **Spot validation**: Requires coordinates, total counts, and four marker columns.
2. **Region assignment**: Uses dominant marker expression for immune, tumor, stromal, and proliferative regions.
3. **Hotspot summary**: Flags tumor-core and MKI67-dominant proliferative-core spots for review.
4. **Visual map**: Writes a dependency-free SVG spot map with region colours.

## Scope

One skill, one task. This skill maps spots by marker dominance and does not perform spatial-neighbour analysis, autocorrelation, image registration, label transfer, or clinical pathology. The `x` and `y` coordinates are used only to draw the SVG layout, not to assign regions.

## Input Formats

| Format | Extension | Required Fields | Example |
|--------|-----------|-----------------|---------|
| CSV | `.csv` | spot_id, x, y, total_counts, EPCAM, PTPRC, COL1A1, MKI67 | `demo_marker_counts.csv` |

All eight columns are required by those exact names; a file missing any of them is refused and nothing
is written. A different panel is not a substitute panel: the region rules are defined for these four
markers only. Counts must be numeric. A spreadsheet's "CSV UTF-8" export carries a byte-order mark,
which is handled.

## Workflow

1. **Validate**: Confirm required coordinate and marker columns.
2. **Assign**: Map dominant marker to region label.
3. **Summarise**: Count regions and hotspots.
4. **Render**: Draw a local SVG coordinate map with deterministic colours.
5. **Report**: Write markdown, JSON, tables, SVG, and command trace.

## CLI Reference

Commands run from the **ClawBio folder**, which is two levels above this skill folder. When the skill
is installed as a plugin the agent's working directory is not the ClawBio checkout: `cd` there first,
and give `--output` a path inside the user's own folder.

```bash
python skills/marker-dominance-mapper/marker_dominance_mapper.py --input spots.csv --output /tmp/marker_map
python skills/marker-dominance-mapper/marker_dominance_mapper.py --demo --output /tmp/marker_map
python clawbio.py run marker-map --demo
```

## Demo

```bash
python clawbio.py run marker-map --demo
```

Expected output: a synthetic six-spot marker map with immune_edge, tumor_core, and stromal_zone regions.

## Algorithm / Methodology

1. **Marker dominance**: Highest of EPCAM, PTPRC, COL1A1, and MKI67 determines region. Dominance is
   ordinal, so scaling a spot's counts up or down does not change its label, and `total_counts` is
   never part of the comparison.
2. **Region labels**: PTPRC -> immune_edge, EPCAM -> tumor_core, COL1A1 -> stromal_zone,
   MKI67 -> proliferative_core. The marker-to-cell-type reading behind each is standard: PTPRC encodes
   CD45, the pan-leukocyte phosphatase (UniProt P08575); EPCAM the epithelial cell adhesion molecule
   (P16422); COL1A1 the alpha-1 chain of type I collagen, the fibroblast/stromal transcript (P02452);
   MKI67 Ki-67, present in every active phase of the cell cycle and absent in G0 (P46013).
3. **Hotspots**: Tumor-core spots and MKI67-dominant proliferative-core spots are flagged. This avoids
   using median MKI67 as a mechanical top-half threshold.
4. **Coordinates**: `x` and `y` place spots in the SVG only. They do not alter labels or hotspot calls.
   Placement is by position *within the range* of the supplied coordinates, each axis min-max scaled
   independently, so an array whose coordinates start in the thousands is drawn across the whole plot
   area rather than squeezed against its right edge. An axis with no range (one spot, or a single row
   or column) is centred.
5. **Nothing else**: there is no neighbour analysis, no smoothing, no confidence on a label and no
   minimum depth filter. A spot of 20 counts is labelled with the same confidence as one of 2,000.

## Example Queries

- "Map these marker-count spots"
- "Assign regions from EPCAM/PTPRC/COL1A1/MKI67 counts"
- "Find tumor-core hotspots in this spot table"

## Example Output

```markdown
# Marker Dominance Mapper Report

**Input**: `spots.csv`
**Mode**: User-provided local data
**Spots mapped**: 8
**Hotspots**: 4

| Spot | X | Y | Region | Hotspot | EPCAM | PTPRC | COL1A1 | MKI67 |
|---|---:|---:|---|---|---:|---:|---:|---:|
| SPOT_01 | 4102.0 | 3054.0 | immune_edge | False | 18.0 | 142.0 | 22.0 | 7.0 |
| SPOT_03 | 4536.0 | 3070.0 | tumor_core | True | 210.0 | 31.0 | 28.0 | 66.0 |
| SPOT_05 | 4108.0 | 3290.0 | stromal_zone | False | 21.0 | 19.0 | 168.0 | 11.0 |
| SPOT_07 | 4540.0 | 3305.0 | proliferative_core | True | 96.0 | 24.0 | 30.0 | 204.0 |
```

`tables/region_summary.csv` from the same run, with the region means:

```
region,spot_count,mean_total_counts
tumor_core,2,1556.5
immune_edge,2,1404.0
stromal_zone,2,1220.0
proliferative_core,2,1679.5
```

### How to read it

- `region` is the name of the marker that won, not a diagnosis.
- `hotspot` is true for `tumor_core` and `proliferative_core` and for nothing else; it adds no
  information beyond the region, it just picks the two worth a second look.
- `mean_total_counts` is sequencing depth per region, not expression. A region with a low mean is
  under-sampled, which is a reason to distrust its labels, not a finding.

## Output Structure

```
output_directory/
├── report.md
├── result.json
├── tables/
│   ├── mapped_spots.csv
│   └── region_summary.csv
├── figures/
│   └── marker_map.svg
└── reproducibility/
    ├── commands.sh
    ├── environment.yml
    └── checksums.sha256
```

## Dependencies

- Python 3.12+ and the standard library only.

## Gotchas

- **Do not claim histopathology**: Marker regions are computational labels only. `tumor_core` means
  "EPCAM was the largest of four numbers in this row", not "tumour". Invasion, margins, grade and stage
  are morphological assessments made on stained sections and cannot be read off this map at any
  confidence. Report the labels; send those questions to a pathologist.
- **Do not upload spot data**: All processing is local.
- **Do not infer unmeasured cell types**: Only documented markers drive assignments. The model will
  want to accept a neighbouring panel - CD3E for PTPRC, KRT18 for EPCAM, ACTA2 for COL1A1 - and map it
  anyway. Do not: CD3E is T-cells only where PTPRC is all leukocytes, ACTA2 is smooth muscle rather
  than collagen, and PECAM1 marks endothelium, for which there is no region here at all. When the
  columns are missing the skill refuses; pass the refusal on and name the four columns it needs,
  rather than labelling the spots yourself.
- **A label is not a margin.** The model will want to read the SVG as tissue and describe where one
  region "borders" another. The map draws spots at their coordinates and nothing more: there is no
  neighbour relation, no boundary and no region polygon in the output.
- **Low-depth spots are labelled, not filtered.** `total_counts` appears in the report and in the
  region means but never in the assignment, so a 20-count spot gets a label as confidently as a
  2,000-count one. Say which spots are shallow when it matters; this skill will not.
- **A near-tie is a coin flip.** EPCAM 51 against PTPRC 50 is reported `tumor_core` with no hedge. Read
  the marker columns in the report before leaning on a single spot's label.

## Safety

- **Local-first**: No external APIs or uploads.
- **Disclaimer**: Every report includes the ClawBio medical disclaimer.
- **Audit trail**: Commands are written to `reproducibility/commands.sh`.

## Agent Boundary

The agent dispatches and explains. The Python skill maps and writes outputs.

## Integration with Bio Orchestrator

**Trigger conditions**: marker dominance mapping, spot coordinates, marker-based tissue regions.

## Chaining Partners

- `scrna-orchestrator`: upstream marker discovery.
- `diff-visualizer`: downstream figure/report integration.

## Maintenance

- **Review cadence**: Review marker rules quarterly.
- **Staleness signals**: New marker panels are adopted in repo demos.
- **Deprecation**: Archive if replaced by a full spatial analysis workflow.

## Author & Attribution

Prepared by Mrinal Joshi, Imperial College London and UK Dementia Research Institute, using his bioinformatics and transcriptomics background to scope a local deterministic marker-table triage skill. The implementation is deliberately limited to marker dominance over supplied columns. It is not a spatial-neighbour, Moran's I, Geary's C, AUCell, decoupler, or label-transfer workflow.

## Citations

- ClawBio local marker-dominance rules in `marker_dominance_mapper.py`; region labels are deterministic computational labels, not pathology calls.

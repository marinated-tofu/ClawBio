import ClawBio.VariantPrioritizer.Classify

/-!
# The screen, in Lean

A mirror of `screen`'s ranking and counting in
`skills/clinical-variant-prioritizer/prioritize.py`:

    findings.sort(key=lambda f: (f["priority"], f["gene"]))

`List.mergeSort` is defined by well-founded recursion and does not reduce in the
kernel, so the sort is hand-rolled here as an insertion sort, the way
`Marker`'s `_median` is. A gene is modelled as a `Nat` rather than a `String`,
because the only thing `screen` does with it is compare two of them, and Lean's
String comparison would not reduce either.

A locus whose genotype resolves on neither strand is dropped before this point,
with `not_tested` incremented, so nothing here can be ranked that was not
scored.
-/

namespace ClawBio.VariantPrioritizer

/-- One ranked row of the report: the category `classify` gave it and the gene
name the sort breaks ties on, as an index into the panel's gene names in the
order `sorted()` would put them. -/
structure Finding where
  category : Category
  gene : Nat
  deriving DecidableEq, Repr

/-- `(f["priority"], f["gene"])`, as the pair the sort compares. -/
def Finding.key (f : Finding) : Nat × Nat := (rank f.category, f.gene)

def keyLe (x y : Nat × Nat) : Bool :=
  x.1 < y.1 || (x.1 == y.1 && x.2 ≤ y.2)

/-- Insert into an already-sorted list, after every element whose key is not
greater. Python's `list.sort` is stable, and inserting *after* equal keys is what
makes this insertion sort stable too. -/
def insert (f : Finding) : List Finding → List Finding
  | [] => [f]
  | g :: rest =>
    if keyLe g.key f.key then g :: insert f rest else f :: g :: rest

/-- `findings.sort(key=...)`. -/
def sortFindings : List Finding → List Finding
  | [] => []
  | f :: rest => insert f (sortFindings rest)

/-- Whether a list is in the order the report prints it. -/
def isSorted : List Finding → Bool
  | [] => true
  | [_] => true
  | f :: g :: rest => keyLe f.key g.key && isSorted (g :: rest)

/-! ## The counts

`screen` keeps one counter per category and derives `loci_carried` from five of
the six. `loci_tested` is the length of the findings list.
-/

def countOf (l : List Finding) (c : Category) : Nat :=
  (l.filter fun f => f.category == c).length

/-- `loci_carried`: every category but `reference`. -/
def lociCarried (l : List Finding) : Nat :=
  (allCategories.filterMap fun c =>
    if c == Category.reference then none else some (countOf l c)).sum

def lociTested (l : List Finding) : Nat := l.length

/-- `build_headline`'s lead: whether an actionable finding is present. -/
def actionableFindingPresent (l : List Finding) : Bool :=
  0 < countOf l Category.actionable + countOf l Category.affected

/-! ## The input space

Every list of four findings over the six categories, with the four genes in
ascending order, and every list of three findings over the six categories with
the three genes in each of their six orders. The first pins the category
ordering, the second the gene tie-break; together 1,296 + 1,296 = 2,592 lists.
-/

def genePerms : List (List Nat) :=
  [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]

def triples : List (List Category) :=
  allCategories.flatMap fun a =>
    allCategories.flatMap fun b => allCategories.map fun c => [a, b, c]

def quads : List (List Category) :=
  allCategories.flatMap fun a =>
    allCategories.flatMap fun b =>
      allCategories.flatMap fun c => allCategories.map fun d => [a, b, c, d]

def allScreenInputs : List (List Finding) :=
  (quads.map fun cs => (cs.zip [0, 1, 2, 3]).map fun (c, g) => ⟨c, g⟩)
    ++ (triples.flatMap fun cs =>
          genePerms.map fun gs => (cs.zip gs).map fun (c, g) => ⟨c, g⟩)

end ClawBio.VariantPrioritizer

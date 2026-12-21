---- MODULE Monotone ----
(***************************************************************************)
(* Why the ClinGen CNV classifier is monotone, for every score, not only    *)
(* the ones combine.tla.ts enumerates. Proved with tlapm (npx tla tlapm).   *)
(*                                                                         *)
(* combine.tla.ts checks "more evidence in one direction never moves the    *)
(* result the other way" over the boundary values of each input. That       *)
(* leaves a gap: it says nothing about totals those inputs cannot reach.    *)
(* The two theorems below close it. Together with the model's check that    *)
(* each kind of evidence only ever adds points, they give monotonicity for  *)
(* every total, including any that a future section or point value makes    *)
(* reachable.                                                              *)
(*                                                                         *)
(* Points are in hundredths so the arithmetic stays on integers, as in      *)
(* combine.impl.ts: 99 is ClinGen's 0.99 threshold.                        *)
(***************************************************************************)
EXTENDS Integers, TLAPS

Pathogenic       == 99
LikelyPathogenic == 90
LikelyBenign     == -90
Benign           == -99

\* classify_score, as a rank: 4 Pathogenic, 3 Likely pathogenic,
\* 2 Variant of uncertain significance, 1 Likely benign, 0 Benign.
Rank(total) ==
  IF total >= Pathogenic THEN 4
  ELSE IF total >= LikelyPathogenic THEN 3
  ELSE IF total > LikelyBenign THEN 2
  ELSE IF total > Benign THEN 1
  ELSE 0

\* A higher total is never a weaker classification. This is what makes
\* "more evidence never weakens the call" follow from "this evidence adds
\* points", for any point value, not just the ones in the table today.
THEOREM RankIsMonotone ==
  \A x, y \in Int : x <= y => Rank(x) <= Rank(y)
  BY DEF Rank, Pathogenic, LikelyPathogenic, LikelyBenign, Benign

\* The five tiers are exactly the values Rank takes, so no total falls
\* through the thresholds into something that isn't a tier.
THEOREM RankIsATier ==
  \A x \in Int : Rank(x) \in 0..4
  BY DEF Rank, Pathogenic, LikelyPathogenic, LikelyBenign, Benign

(***************************************************************************)
(* The ceiling on a benign-region call. Section 2F is -100 and suppresses   *)
(* Section 3, so the only points that can follow are the Section 4 clamp    *)
(* (at most 90) and de novo (45). 35 is short of Likely pathogenic, so a    *)
(* CNV wholly inside an established benign region cannot be called          *)
(* pathogenic however much other evidence is piled on.                      *)
(***************************************************************************)
CaseCap      == 90
DeNovoPoints == 45

THEOREM BenignRegionCannotReachPathogenic ==
  \A case \in -CaseCap..CaseCap : \A inh \in {0, DeNovoPoints} :
    Rank(-100 + case + inh) <= 2
  BY DEF Rank, Pathogenic, LikelyPathogenic, LikelyBenign, Benign, CaseCap, DeNovoPoints
====

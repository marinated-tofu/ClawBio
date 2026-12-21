---- MODULE DpydConservative ----
(***************************************************************************)
(* Why pharmgx-reporter's DPYD call never under-calls, for any number of  *)
(* variant alleles. Proved for all inputs with tlapm (npx tla tlapm).      *)
(*                                                                         *)
(* call_diplotype keeps the two lowest-function alleles it sees ("no       *)
(* function first") and CPIC presumes they are on different gene copies.   *)
(* Activity values are in half units so they stay integers:                *)
(*   0 = no function, 1 = decreased function (0.5), 2 = normal (1.0).      *)
(* The activity score of a diplotype is the sum of its two alleles, 0..4.  *)
(*                                                                         *)
(* LowestTwo: the two smallest values of a sorted list give the smallest   *)
(* sum of any two distinct positions, so no other pairing of the observed  *)
(* alleles has a lower score than the one the code reports.                *)
(* Monotone: CPIC's score-to-phenotype map never gets better as the score  *)
(* drops. Together: whatever the true phase, the reported phenotype is at  *)
(* least as severe as the true one, so the report can over-call but never  *)
(* under-call.                                                             *)
(***************************************************************************)
EXTENDS Integers, TLAPS

\* CPIC DPYD: score 0 to 0.5 is Poor, 1 to 1.5 Intermediate, 2 Normal.
Phen(as) == IF as <= 1 THEN 0 ELSE IF as <= 3 THEN 1 ELSE 2  \* 0 PM, 1 IM, 2 NM

Sorted(s, n) == \A i, j \in 1..n : i <= j => s[i] <= s[j]

THEOREM LowestTwo ==
  \A n \in Nat : \A s \in [1..n -> Int] :
    n >= 2 /\ Sorted(s, n) =>
      \A i, j \in 1..n : i < j => s[1] + s[2] <= s[i] + s[j]
<1> SUFFICES ASSUME NEW n \in Nat, NEW s \in [1..n -> Int],
                    n >= 2, Sorted(s, n),
                    NEW i \in 1..n, NEW j \in 1..n, i < j
             PROVE  s[1] + s[2] <= s[i] + s[j]
  OBVIOUS
<1>1. s[1] <= s[i]
  BY DEF Sorted
<1>2. 2 <= j
  OBVIOUS
<1>3. s[2] <= s[j]
  BY <1>2 DEF Sorted
<1>4. QED
  BY <1>1, <1>3

THEOREM Monotone ==
  \A x, y \in 0..4 : x <= y => Phen(x) <= Phen(y)
  BY DEF Phen

\* A lone variant allele pairs with a normal copy (Normal/x), score x + 2.
\* Adding a second variant allele can only lower the score or keep it.
THEOREM SecondAlleleNeverHelps ==
  \A a, b \in 0..2 : Phen(a + b) <= Phen(a + 2)
  BY DEF Phen
====

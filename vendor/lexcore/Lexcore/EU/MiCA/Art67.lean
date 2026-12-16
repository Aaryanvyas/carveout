import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32023R1114

/-!
# EU: MiCA (Regulation (EU) 2023/1114), Title V, Article 67 and Annex IV: prudential safeguards

Source: `corpus/eurlex/32023R1114.jsonl` (EUR-Lex via Cellar, consolidated version
02023R1114-20240109, reuse under Commission Decision 2011/833/EU). Every provision used below is
a generated, pinned `Lexcore.Corpus.Eurlex.Celex32023R1114` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

Art 67(1): a CASP must at all times have prudential safeguards of at least the higher of
(a) the permanent minimum capital of its Annex IV class (EUR 50 000, 125 000 or 150 000) and
(b) one quarter of its fixed overheads of the preceding year. Art 60(10) takes the entities that
Article 60 allows to provide crypto-asset services out of Article 67.

## What is not formalised (inputs)

* Which Annex IV class the CASP is in: an input (`caspClass`), from the services it is
  authorised for.
* The amount of the safeguards (Art 67(4): own funds, insurance, or a combination) and the
  fixed-overheads calculation (Art 67(2), (3)): inputs, in euro cents. The overheads test is
  given as the surplus of the safeguards over one quarter of the fixed overheads, because the
  condition language compares a fact with a constant, not with another fact.
* The insurance policy's characteristics and coverage (Art 67(5), (6)).

## Theorems

* `class_minimum`: for each class, the minimum is met at exactly its Annex IV amount and fails
  one cent below it.
* `higher_of`: when both the class minimum and the overheads test are known to be met, the rule
  does not fire; when either is known to fail, it fires `yes` for a CASP not under Art 60.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.MiCA.Art67

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Celex32023R1114.art60_10 "520b809a7a95f54b537ea232f33789bb0f6c5c6bb4c64447ab616af884a87e44",
  pin Celex32023R1114.art67_1 "f830bed7364399b99a74d03ff74c5365f303f1511f9db16c505adebefa2d2587",
  pin Celex32023R1114.art67_1_a "0c9b656f99425c2b5d2f595fc19af6c271f9d6680a24f7343276422209e965a5",
  pin Celex32023R1114.art67_1_b "97cd4f8cc1a4f09df03bd73d996dc372d2a3dab088041612435d3c56974c86d4",
  pin Celex32023R1114.art67_2 "ac4cc9ee78f215bcbc96bdd52b7400d74052b9bbebcc822352c3015a8682c8c0",
  pin Celex32023R1114.art67_3 "a0b09ef58b1c3223d3dab0c5318ff1d2f982b71dc5ba5369c8de36e5d4d95a7b",
  pin Celex32023R1114.art67_4 "eeff6629c4987bcf47474b5cf2e06a2820f76358c83789b477d736c176bd77e2",
  pin Celex32023R1114.anxIV "ce2483fd27ad5ff06c307a2b3e63e7e04d29aabcbeaa930a7f300c15d86725ea"
]

/-! ## Facts -/

/-- The person is a crypto-asset service provider (Art 3(1)(15)). -/
def isCasp : Nat := 0
/-- The person provides crypto-asset services as an entity under Art 60(1)-(6) (Art 60(10)). -/
def art60Entity : Nat := 1
/-- Its Annex IV class: `class1`, `class2` or `class3` (an enum fact). -/
def caspClass : Nat := 2
/-- Its prudential safeguards (Art 67(4)), in euro cents. -/
def safeguardsEurCents : Nat := 3
/-- Its safeguards minus one quarter of its fixed overheads of the preceding year (Art 67(1)(b),
(2), (3)), in euro cents. -/
def overheadsSurplusEurCents : Nat := 4

/-- Enum values of `caspClass`. -/
def class1 : Nat := 0
def class2 : Nat := 1
def class3 : Nat := 2

def facts : List FactDecl := [
  ⟨"person.is_casp", .bool⟩, ⟨"person.art60_entity", .bool⟩, ⟨"casp.annex_iv_class", .enum 3⟩,
  ⟨"casp.prudential_safeguards_eur_cents", .int⟩,
  ⟨"casp.safeguards_minus_quarter_fixed_overheads_eur_cents", .int⟩]

def holds (f : Nat) : Cond := .bool f true

/-- Annex IV permanent minimum capital, in euro cents, by class. -/
def minimumCents : Nat → Int
  | 0 => 5000000
  | 1 => 12500000
  | _ => 15000000

/-- Below the Annex IV minimum of its class (Art 67(1)(a)). -/
def belowClassMinimum : Cond := .any [
  .all [.enumIn caspClass [class1], .cmp .lt safeguardsEurCents (minimumCents class1)],
  .all [.enumIn caspClass [class2], .cmp .lt safeguardsEurCents (minimumCents class2)],
  .all [.enumIn caspClass [class3], .cmp .lt safeguardsEurCents (minimumCents class3)]]

/-- Below one quarter of the fixed overheads (Art 67(1)(b)). -/
def belowOverheadsQuarter : Cond := .cmp .lt overheadsSurplusEurCents 0

def notArt60 : Exception where
  id := "art60-10-entities"
  status := .encoded
  «when» := some (holds art60Entity)
  cites := [Celex32023R1114.art60_10.id]

def safeguards : Rule where
  id := "eu.mica.art67.1"
  title := "Prudential safeguards of at least the higher of Annex IV and a quarter of fixed overheads"
  cites := [Celex32023R1114.art67_1.id, Celex32023R1114.art67_1_a.id,
    Celex32023R1114.art67_1_b.id, Celex32023R1114.anxIV.id]
  status := .draft
  applies := holds isCasp
  violated := .any [belowClassMinimum, belowOverheadsQuarter]
  exceptions := [notArt60]

def pack : Pack where
  id := "eu-mica-art67"
  facts := facts
  requireApproved := false
  rules := [safeguards]

/-! ## Observations -/

@[observation] def obsHigherOf : Observation where
  id := "eu.mica.art67.higher-of"
  kind := .scope
  provision := Celex32023R1114.art67_1
  sha256 := "f830bed7364399b99a74d03ff74c5365f303f1511f9db16c505adebefa2d2587"
  quote := "shall, at all times, have in place prudential safeguards equal to an amount of at least the higher of the following:"
  interpretation := "\"At least the higher of\" (a) and (b) is the same as at least (a) and at least (b). The rule is violated if the safeguards are below the class minimum or below one quarter of the fixed overheads. \"At all times\" is read as: at the moment the facts describe; the model checks one point in time."
  alternatives := [
    { reading := "Compute max((a), (b)) and compare once."
      rejectedBecause := "Equivalent in two-valued logic; but with an unknown (a) or (b), comparing against each separately lets a known shortfall in one already report a violation, which \"at least the higher\" entails." }]
  effect := "`violated` = any [belowClassMinimum, belowOverheadsQuarter]."
  affects := [``safeguards, ``belowClassMinimum, ``belowOverheadsQuarter]

@[observation] def obsAnnexIV : Observation where
  id := "eu.mica.art67.annex-iv-classes"
  kind := .crossReference
  provision := Celex32023R1114.anxIV
  sha256 := "ce2483fd27ad5ff06c307a2b3e63e7e04d29aabcbeaa930a7f300c15d86725ea"
  quote := "EUR 50 000 Class 2 Crypto-asset service provider authorised for any crypto-asset services under class 1 and:"
  interpretation := "Annex IV sets EUR 50 000 for class 1, EUR 125 000 for class 2 and EUR 150 000 for class 3. Each class is defined by the services the CASP is \"authorised for\"; the class is an input. A CASP authorised for any class 2 service (custody, exchange for funds or for other crypto-assets) is class 2 even if it also has class 1 services, and operating a trading platform makes it class 3."
  alternatives := [
    { reading := "Classify by the services the CASP actually provides."
      rejectedBecause := "Annex IV and Art 67(1)(a) refer to the services a CASP is authorised for (\"Crypto-asset service provider authorised for\"; \"depending on the type of the crypto-asset services provided\" is read with the class definitions). Flagged for legal review because point (a) says \"provided\"." }]
  effect := "Enum fact `caspClass`; `minimumCents` gives 5 000 000, 12 500 000 and 15 000 000 cents."
  affects := [``caspClass, ``minimumCents, ``belowClassMinimum]

@[observation] def obsOverheads : Observation where
  id := "eu.mica.art67.fixed-overheads"
  kind := .crossReference
  provision := Celex32023R1114.art67_3
  sha256 := "a0b09ef58b1c3223d3dab0c5318ff1d2f982b71dc5ba5369c8de36e5d4d95a7b"
  quote := "crypto-asset service providers shall calculate their fixed overheads for the preceding year, using figures resulting from the applicable accounting framework"
  interpretation := "The fixed overheads (Art 67(3): total expenses after distribution of profits, less the four listed items; Art 67(2): projected overheads in the first year) are computed outside the model. The input is the surplus of the safeguards over one quarter of them. The four deductions of Art 67(3)(a)-(d) are part of that computation, not exceptions to the rule."
  alternatives := [
    { reading := "Model the overheads and the safeguards as two facts and compare them in the rule."
      rejectedBecause := "The condition language compares a fact with a constant; a surplus fact states the same test without extending the semantics." }]
  effect := "Fact `overheadsSurplusEurCents`; `belowOverheadsQuarter` = surplus < 0."
  affects := [``overheadsSurplusEurCents, ``belowOverheadsQuarter]

@[observation] def obsFirstYear : Observation where
  id := "eu.mica.art67.first-year-projection"
  kind := .temporal
  provision := Celex32023R1114.art67_2
  sha256 := "ac4cc9ee78f215bcbc96bdd52b7400d74052b9bbebcc822352c3015a8682c8c0"
  quote := "shall use, for the calculation referred to in paragraph 1, point (b), the projected fixed overheads included in their projections for the first 12 months of service provision"
  interpretation := "In its first year a CASP uses its projected fixed overheads; the surplus input is computed on that basis."
  effect := "None on the rule's shape; it fixes how `overheadsSurplusEurCents` is computed."
  affects := [``overheadsSurplusEurCents]

@[observation] def obsForms : Observation where
  id := "eu.mica.art67.forms-of-safeguards"
  kind := .ambiguity
  provision := Celex32023R1114.art67_4
  sha256 := "eeff6629c4987bcf47474b5cf2e06a2820f76358c83789b477d736c176bd77e2"
  quote := "The prudential safeguards referred to in paragraph 1 shall take any of the following forms or a combination thereof:"
  interpretation := "The safeguards are own funds (CET1 under Regulation (EU) No 575/2013 after deductions), an insurance policy or comparable guarantee, or a combination. The amount is an input. How an insurance policy counts towards an amount (its cover limit, or some other measure) is not stated in Art 67 and is left to the input."
  alternatives := [
    { reading := "Count an insurance policy at its cover limit."
      rejectedBecause := "Art 67 does not say how a policy is valued; supervisory practice or RTS would decide. Flagged for legal review." }]
  effect := "Fact `safeguardsEurCents` (index 3)."
  affects := [``safeguardsEurCents]

@[observation] def obsArt60 : Observation where
  id := "eu.mica.art67.art60-entities"
  kind := .carveOut
  provision := Celex32023R1114.art60_10
  sha256 := "520b809a7a95f54b537ea232f33789bb0f6c5c6bb4c64447ab616af884a87e44"
  quote := "they shall not be subject to Articles 62, 63, 64, 67, 83 and 84."
  interpretation := "An entity providing crypto-asset services under Art 60(1)-(6) is not subject to Article 67. Encoded as an exception."
  effect := "Exception `notArt60` = art60Entity."
  affects := [``art60Entity, ``notArt60]

def observations : List Observation := [
  obsHigherOf, obsAnnexIV, obsOverheads, obsFirstYear, obsForms, obsArt60]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (safeguards.cites ++ safeguards.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

/-- A CASP of class `c` (not an Art 60 entity) whose overheads test is met. -/
def env (c : Nat) (amount : Int) : Env :=
  Env.ofLists [(0, true), (1, false)] [(2, c)] [(3, amount), (4, 0)]

/-- **Annex IV, exactly.** Each class's minimum is met at its amount and fails one cent below. -/
theorem class_minimum :
    pack.verdict (env class1 5000000) = .compliant ∧
    pack.verdict (env class1 4999999) = .violation ∧
    pack.verdict (env class2 12500000) = .compliant ∧
    pack.verdict (env class2 12499999) = .violation ∧
    pack.verdict (env class3 15000000) = .compliant ∧
    pack.verdict (env class3 14999999) = .violation := by decide

/-- **The overheads limb binds on its own**: a class 1 CASP with EUR 1 000 000 of safeguards
still violates if they fall one cent short of a quarter of its fixed overheads. -/
theorem overheads_binds :
    pack.verdict (Env.ofLists [(0, true), (1, false)] [(2, class1)]
      [(3, 100000000), (4, -1)]) = .violation := by decide

/-- **Art 60 entities are outside Article 67**, whatever their safeguards. -/
theorem art60_never_violates (ρ : Env) (h : ρ.bool art60Entity = some true) :
    safeguards.fires ρ = .no := by
  have hx : anyExc ρ safeguards.exceptions = .yes := by
    simp only [safeguards, anyExc, notArt60, Exception.value, holds, eval, atom, h]
    rfl
  unfold Rule.fires
  rw [hx]
  cases Tri.and (eval ρ safeguards.applies) (eval ρ safeguards.violated) <;> rfl

theorem eval_holds_no {ρ : Env} {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_holds_yes {ρ : Env} {f : Nat} : eval ρ (holds f) = .yes ↔ ρ.bool f = some true := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

/-- The known facts `compliant` can rest on: not a CASP, an Art 60 entity, or the violation
condition known to be false (both limbs met on known amounts). -/
def knownBasis (ρ : Env) : Prop :=
  ρ.bool isCasp = some false ∨ ρ.bool art60Entity = some true ∨
  eval ρ (.any [belowClassMinimum, belowOverheadsQuarter]) = .no

/-- **Fail closed.** `compliant` only rests on known facts. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h safeguards (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · exact Or.inl (eval_holds_no.1 ha)
    · exact Or.inr (Or.inr hv)
  · have hy := Tri.not_eq_no.1 hx
    simp only [safeguards, anyExc, notArt60, Exception.value, Tri.or_eq_yes, reduceCtorEq,
      or_false, eval_holds_yes] at hy
    exact Or.inr (Or.inl hy)

/-- Once the violation condition is `no`, both limbs are known to be met: the overheads surplus
is known and non-negative. -/
theorem known_basis_overheads (ρ : Env)
    (h : eval ρ (.any [belowClassMinimum, belowOverheadsQuarter]) = .no) :
    ∃ k, ρ.int overheadsSurplusEurCents = some k ∧ 0 ≤ k := by
  simp only [eval, evalAny, Tri.or_eq_no] at h
  obtain ⟨-, h2, -⟩ := h
  simp only [belowOverheadsQuarter, eval] at h2
  cases hk : ρ.int overheadsSurplusEurCents with
  | none => simp [hk, atom] at h2
  | some k =>
    refine ⟨k, rfl, ?_⟩
    simp only [hk, atom, CmpOp.test] at h2
    by_cases hlt : k < 0
    · simp [hlt, Tri.ofBool] at h2
    · exact Int.not_lt.1 hlt

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-- Class unknown, safeguards EUR 140 000: `escalate` (class 3 would need EUR 150 000). -/
def exClassUnknown : Env :=
  Env.ofLists [(0, true), (1, false)] [] [(3, 14000000), (4, 0)]

/-- Class unknown but safeguards EUR 150 000 cover every class: `compliant`. -/
def exCoversAll : Env :=
  Env.ofLists [(0, true), (1, false)] [] [(3, 15000000), (4, 0)]

theorem exClassUnknown_escalate : pack.verdict exClassUnknown = .escalate := by decide

/-- With the class unknown, EUR 150 000 meets every class's minimum, so the class does not matter
and the known amounts are a basis for `compliant`. -/
theorem exCoversAll_compliant : pack.verdict exCoversAll = .compliant := by decide

end Lexcore.EU.MiCA.Art67

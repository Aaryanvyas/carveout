import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Egov.Fiea_art29
import Lexcore.Corpus.Egov.Fiea_art33_2

/-!
# Japan: Financial Instruments and Exchange Act (金融商品取引法), Article 29

Registration (登録) of financial instruments business.

Sources: `corpus/egov/323AC0000000025-article-29.jsonl` and
`corpus/egov/323AC0000000025-article-33-2.jsonl` (e-Gov law API v2, Digital Agency; version in
force from 2026-11-30; PDL1.0). Only the Japanese text has legal effect. It is the text pinned and
cited here; English in this file is a working rendering, not a translation of record.

## What is formalised

* **The registration requirement**, Art. 29: financial instruments business (金融商品取引業) may
  be conducted only by a person registered by the Prime Minister (内閣総理大臣の登録を受けた者).
* **Other routes are marked, not encoded.** A financial institution registers under Art. 33-2
  instead, and the Act has other routes that are not pinned. A person who relies on one gets
  `escalate`, never `compliant`, from this model.

Not formalised: the definition of financial instruments business (Art. 2(8)), the scope of a
registration, delegation to the FSA, and the penalties.

## Theorems

* `registered_never_violates`: a registered person does not contravene Art. 29.
* `other_route_never_clears`: the marked route can never make the rule not fire.
* `compliant_has_known_basis`: `compliant` means known not to conduct the business, or known to
  be registered; `nothing_known_escalates`; `compliant_stable`.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`, `citations_authoritative`.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.JP.FIEA.Art29

open Lexcore
open Lexcore.Corpus.Egov

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Fiea_art29.art29_1 "a4af72f8513c3ef4795b6b130de42ee27a0290ae4537459ddb635de5c75ea44b",
  pin Fiea_art33_2.art33_2_1 "cabe82a34e2a9cf4ea39ed93c833d85ae783f5bb8f8667a66d71a40cc4507a12"
]

/-! ## Facts

About one person. Every fact is three-valued and has no default. -/

/-- The person conducts financial instruments business (金融商品取引業, defined in Art. 2(8)). -/
def conductsBusiness : Nat := 0
/-- The person is registered by the Prime Minister under Art. 29 for that business. -/
def registered : Nat := 1
/-- The person relies on a route other than Art. 29 registration (such as registration of a
financial institution under Art. 33-2). -/
def otherRoute : Nat := 2

def facts : List FactDecl := [
  ⟨"person.conducts_financial_instruments_business", .bool⟩,
  ⟨"person.registered_art29", .bool⟩,
  ⟨"person.relies_on_other_route", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def fails (f : Nat) : Cond := .bool f false

/-! ## The rule -/

/-- Routes outside Art. 29 that the corpus does not encode: known to exist, so they escalate. -/
def otherRoutes : Exception where
  id := "art29-other-routes"
  status := .marked
  «when» := some (holds otherRoute)
  reason := "Financial institutions register under Art. 33-2 rather than Art. 29 for the acts it lists; how Art. 33-2 and other routes relate to Art. 29 (through Art. 2(8) and Art. 33) is not pinned."
  cites := [Fiea_art33_2.art33_2_1.id]

/-- Art. 29. -/
def rule : Rule where
  id := "jp.fiea.art29"
  title := "Registration of financial instruments business"
  cites := [Fiea_art29.art29_1.id]
  status := .draft
  applies := holds conductsBusiness
  violated := fails registered
  exceptions := [otherRoutes]

def pack : Pack where
  id := "jp-fiea-art29"
  facts := facts
  requireApproved := false
  rules := [rule]

/-! ## Observations -/

@[observation] def obsBusiness : Observation where
  id := "jp.fiea.art29.financial-instruments-business"
  kind := .definitionDependency
  provision := Fiea_art29.art29_1
  sha256 := "a4af72f8513c3ef4795b6b130de42ee27a0290ae4537459ddb635de5c75ea44b"
  quote := "金融商品取引業は"
  interpretation := "\"Financial instruments business\" (金融商品取引業) is defined in Art. 2(8), with its own exclusions; Art. 2(8) is not pinned. Whether the person conducts it is the input fact `conductsBusiness`."
  alternatives := [
    { reading := "Model the acts listed in Art. 2(8) as separate facts."
      rejectedBecause := "Art. 2(8) is not in the corpus, and its exclusions refer to Cabinet Orders; one fact keeps the dependency visible." }]
  effect := "`rule.applies` is `conductsBusiness`."
  affects := [``conductsBusiness, ``rule]

@[observation] def obsRegistration : Observation where
  id := "jp.fiea.art29.registration"
  kind := .scope
  provision := Fiea_art29.art29_1
  sha256 := "a4af72f8513c3ef4795b6b130de42ee27a0290ae4537459ddb635de5c75ea44b"
  quote := "内閣総理大臣の登録を受けた者でなければ、行うことができない"
  interpretation := "\"Only a person registered by the Prime Minister may conduct it\": the rule is violated when the person conducts the business and is known not to be registered. Registration is read as registration covering the business conducted; the kinds of business a registration covers, and the delegation of the Prime Minister's powers to the FSA, are not modelled."
  alternatives := [
    { reading := "Treat any Art. 29 registration as enough, whatever business it covers."
      rejectedBecause := "The Act registers a person for kinds of business; the model leaves that judgement to the input fact rather than assume either way." }]
  effect := "`rule.violated` is `registered` known false."
  affects := [``registered, ``rule]

@[observation] def obsOtherRoutes : Observation where
  id := "jp.fiea.art29.other-routes"
  kind := .carveOut
  provision := Fiea_art33_2.art33_2_1
  sha256 := "cabe82a34e2a9cf4ea39ed93c833d85ae783f5bb8f8667a66d71a40cc4507a12"
  quote := "金融機関は、次に掲げる行為のいずれかを業として行おうとするとき"
  interpretation := "A financial institution (金融機関) that intends to conduct the acts Art. 33-2 lists registers under Art. 33-2, not Art. 29. Art. 29 has no express carve-out in its words, and the route by which Art. 33-2 (with Art. 33) and other provisions of the Act take a person outside Art. 29 is not pinned. The model therefore marks these routes: a person who relies on one gets `escalate`."
  alternatives := [
    { reading := "Encode Art. 33-2 registration as an exception that clears Art. 29."
      rejectedBecause := "That would assert a legal relation between the two articles that the pinned text does not show; marking it fails closed." },
    { reading := "Leave other routes out."
      rejectedBecause := "A registered financial institution would then be reported as violating Art. 29." }]
  effect := "Exception `otherRoutes` (marked, `when` = `otherRoute`)."
  affects := [``otherRoutes, ``otherRoute]

@[observation] def obsPenalty : Observation where
  id := "jp.fiea.art29.penalty"
  kind := .scope
  provision := Fiea_art29.art29_1
  sha256 := "a4af72f8513c3ef4795b6b130de42ee27a0290ae4537459ddb635de5c75ea44b"
  quote := "行うことができない"
  interpretation := "The model reports a contravention of Art. 29. The criminal penalties for unregistered business are elsewhere in the Act and are not pinned or modelled."
  effect := "None on the verdict."
  affects := [``rule]

@[observation] def obsLanguage : Observation where
  id := "jp.fiea.art29.language"
  kind := .translation
  provision := Fiea_art29.art29_1
  sha256 := "a4af72f8513c3ef4795b6b130de42ee27a0290ae4537459ddb635de5c75ea44b"
  quote := "金融商品取引業は、内閣総理大臣の登録を受けた者でなければ、行うことができない。"
  interpretation := "Only the Japanese text has legal effect, and the model reads it directly. The \"でなければ...できない\" form (\"may not ... unless\") is a prohibition with a single condition, registration. The carve-out marker detector reads English only, so it records no markers for this provision; the routes outside Art. 29 are handled in `obsOtherRoutes`."
  alternatives := [
    { reading := "Read the Japanese Law Translation English text."
      rejectedBecause := "It is not authoritative and not pinned; it may lag behind amendments." }]
  effect := "None beyond the reading above."
  affects := [``rule]

def observations : List Observation :=
  [obsBusiness, obsRegistration, obsOtherRoutes, obsPenalty, obsLanguage]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem citations_authoritative : allAuthoritative citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (rule.cites ++ rule.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

theorem eval_bool_no {ρ : Env} {f : Nat} {v : Bool} :
    eval ρ (.bool f v) = .no ↔ ρ.bool f = some (!v) := by
  simp only [eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> cases v <;> simp [atom, Tri.ofBool]

/-- The marked route is never `yes`: it cannot clear the rule. -/
theorem otherRoutes_not_yes (ρ : Env) : otherRoutes.value ρ ≠ .yes := by
  simp only [otherRoutes, Exception.value]
  cases eval ρ (holds otherRoute) <;> decide

theorem anyExc_not_yes (ρ : Env) : anyExc ρ rule.exceptions ≠ .yes := by
  intro h
  obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 h
  simp only [rule, List.mem_cons, List.not_mem_nil, or_false] at he
  subst he
  exact otherRoutes_not_yes ρ hy

/-- **A registered person does not contravene Art. 29.** -/
theorem registered_never_violates (ρ : Env) (h : ρ.bool registered = some true) :
    rule.fires ρ = .no := by
  unfold Rule.fires
  have hv : eval ρ rule.violated = .no := eval_bool_no.2 h
  rw [hv]
  cases eval ρ rule.applies <;> cases (anyExc ρ rule.exceptions).not <;> rfl

/-- **The other routes never clear the rule**: with the business conducted and registration known
absent, the rule does not come out `no`, whatever is known about other routes. -/
theorem other_route_never_clears (ρ : Env) (hb : ρ.bool conductsBusiness = some true)
    (hr : ρ.bool registered = some false) : rule.fires ρ ≠ .no := by
  unfold Rule.fires
  intro h
  rcases Tri.and_eq_no.1 h with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp [rule, holds, eval, atom, hb, Tri.ofBool] at ha
    · simp [rule, fails, eval, atom, hr, Tri.ofBool] at hv
  · exact anyExc_not_yes ρ (Tri.not_eq_no.1 hx)

/-- **Fail closed.** `compliant` means known not to conduct the business, or known registered. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) :
    ρ.bool conductsBusiness = some false ∨ ρ.bool registered = some true := by
  have hf := compliant_all_rules_no pack ρ h rule (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · exact Or.inl (eval_bool_no.1 ha)
    · exact Or.inr (eval_bool_no.1 hv)
  · exact absurd (Tri.not_eq_no.1 hx) (anyExc_not_yes ρ)

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- Unregistered, no other route: `violation`. -/
def exUnregistered : Env := Env.ofLists [(0, true), (1, false), (2, false)] [] []
/-- A bank relying on Art. 33-2 registration: `escalate`. -/
def exBank : Env := Env.ofLists [(0, true), (1, false), (2, true)] [] []
/-- Registered under Art. 29: `compliant`. -/
def exRegistered : Env := Env.ofLists [(0, true), (1, true)] [] []

theorem exUnregistered_violation : pack.verdict exUnregistered = .violation := by decide
theorem exBank_escalate : pack.verdict exBank = .escalate := by decide
theorem exRegistered_compliant : pack.verdict exRegistered = .compliant := by decide

end Lexcore.JP.FIEA.Art29

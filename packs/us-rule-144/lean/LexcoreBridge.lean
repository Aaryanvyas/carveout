import CarveoutPack.Pack
import Lexcore.US.CFR17.Rule144Conditions

/-!
# lexcore bridge for `us-rule-144` (hand-written; checked on every export)

`carveout.lean.export` copies this file to `CarveoutPack/LexcoreBridge.lean` of the pack's Lean
project, next to the generated `CarveoutPack.Pack` and the vendored lexcore library. It ties the
pack to lexcore's formalisation of the same rule:

* `Lexcore.US.CFR17.Rule144Conditions`: every condition of the Rule 144 safe harbour, with
  pinned citations and an observation for each interpretive choice. Its rule ids, fact names and
  fact indices are this pack's.
* `Lexcore.US.CFR17.Rule144`: lexcore's (b)(1) model for non-affiliates, which
  `Rule144Conditions` is proved to agree with (`refines_b1`, `b1_available_clears`).

## Theorems

* `decision_eq`: for **every** input, the pack without the approval gate makes exactly lexcore's
  decision (verdict, findings in order, unapproved rules). Proved rule by rule (`fires_*`; the
  pack's extra `excluded` exceptions, which only record handled exception markers, evaluate to
  `no` and drop out) and then by `Lexcore.Pack.decision_congr`.
* `agrees`: the bridge contract every certificate of this pack uses (see `carveout.lean.certify`).
* `harbour_implies_b1`: a sale this pack passes (non-affiliate, not an estate, coherent input) has
  the safe harbour in lexcore's (b)(1) model.
* `b1_harbour_clears`: when lexcore's (b)(1) model finds the harbour available, this pack's
  (c), (d) and (i) rules do not fire.

If the pack or lexcore's model changes so that they disagree, `lake build` of this file fails, and
so do the pack's Lean tests and certificates.
-/

namespace CarveoutPack.LexcoreBridge

open Lexcore CarveoutPack
open Lexcore.US.CFR17.Rule144Conditions (or_no)

/-- lexcore's formalisation this pack is checked against. -/
abbrev lexcorePack : Pack := Lexcore.US.CFR17.Rule144Conditions.pack

/-- lexcore's verdict on the pack's input: the fact indices are the same, so no translation. -/
def lexcoreVerdict (ρ : Env) : Verdict := lexcorePack.verdict ρ

namespace Lx
export Lexcore.US.CFR17.Rule144Conditions (evasion currentInfo holding volume manner form144
  shell b1iOneYear nonAffiliateEstate f3iiDebt i1iExcepted i2Cured rules)
end Lx

/-! ## Rule by rule -/

theorem fires_prelim (ρ : Env) :
    R.«us.144.prelim.evasion_scheme».fires ρ = Lx.evasion.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.prelim.evasion_scheme», Lx.evasion,
    or_no]
  rfl

theorem fires_c (ρ : Env) :
    R.«us.144.c.current_public_information».fires ρ = Lx.currentInfo.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.c.current_public_information»,
    Lx.currentInfo, Lx.b1iOneYear, or_no]
  rfl

theorem fires_d (ρ : Env) : R.«us.144.d.holding_period».fires ρ = Lx.holding.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.d.holding_period», Lx.holding,
    Lx.nonAffiliateEstate]
  rfl

theorem fires_e (ρ : Env) : R.«us.144.e.volume_limit».fires ρ = Lx.volume.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.e.volume_limit», Lx.volume, or_no]
  rfl

theorem fires_f (ρ : Env) : R.«us.144.f.manner_of_sale».fires ρ = Lx.manner.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.f.manner_of_sale», Lx.manner,
    Lx.nonAffiliateEstate, Lx.f3iiDebt]
  rfl

theorem fires_h (ρ : Env) : R.«us.144.h.form_144_not_filed».fires ρ = Lx.form144.fires ρ := by
  simp only [Rule.fires, anyExc, R.«us.144.h.form_144_not_filed», Lx.form144]
  rfl

theorem fires_i (ρ : Env) : R.«us.144.i.shell_company».fires ρ = Lx.shell.fires ρ := by
  simp only [Rule.fires, anyExc, Exception.value, R.«us.144.i.shell_company», Lx.shell,
    Lx.i1iExcepted, Lx.i2Cured, or_no]
  rfl

theorem summaries (ρ : Env) :
    ({ pack with requireApproved := false }).rules.map (Rule.summary ρ) =
      lexcorePack.rules.map (Rule.summary ρ) := by
  simp only [pack, lexcorePack, Lexcore.US.CFR17.Rule144Conditions.pack, Lx.rules, List.map_cons,
    List.map_nil, Rule.summary, fires_prelim, fires_c, fires_d, fires_e, fires_f, fires_h, fires_i]
  rfl

/-! ## The pack is lexcore's model -/

/-- **Same decision on every input.** Without the approval gate (every bundled rule is draft),
the pack decides exactly as lexcore's `Rule144Conditions`. -/
theorem decision_eq (ρ : Env) :
    ({ pack with requireApproved := false }).decision ρ = lexcorePack.decision ρ :=
  Pack.decision_congr rfl rfl (summaries ρ)

/-- The bridge contract (used by every certificate of this pack). Here it holds on every input,
in scope or not. -/
theorem agrees (ρ : Env) (_h : eval ρ pack.scope = .yes) :
    ({ pack with requireApproved := false }).verdict ρ = lexcoreVerdict ρ :=
  congrArg Decision.verdict (decision_eq ρ)

/-! ## Against lexcore's (b)(1) model -/

open Lexcore.US.CFR17 in
/-- **A pass here is a (b)(1) pass in lexcore.** If the pack finds the harbour available (with or
without the approval gate) for a coherent input about a non-affiliate who is not an estate,
lexcore's (b)(1) model `Rule144` finds it available too, on the translated facts. -/
theorem harbour_implies_b1 (ρ : Env)
    (hc : ({ pack with requireApproved := false }).verdict ρ = .compliant)
    (ha : ρ.bool F.«seller.affiliate» = some false)
    (hcap : ρ.enum F.«seller.capacity» = some V.«seller.capacity».other.toNat)
    (hcoh : Rule144Conditions.Coherent ρ) :
    Rule144.pack.verdict (Rule144Conditions.toB1 ρ) = .compliant :=
  Rule144Conditions.refines_b1 ρ
    ((agrees ρ (compliant_scope_yes ({ pack with requireApproved := false }) ρ hc)).symm.trans hc)
    ha hcap hcoh

open Lexcore.US.CFR17 in
/-- **lexcore's (b)(1) harbour clears the pack's (c), (d) and (i) rules.** -/
theorem b1_harbour_clears (ρ : Env)
    (h : Rule144.pack.verdict (Rule144Conditions.toB1 ρ) = .compliant) :
    R.«us.144.c.current_public_information».fires ρ = .no ∧
      R.«us.144.d.holding_period».fires ρ = .no ∧
      R.«us.144.i.shell_company».fires ρ = .no := by
  obtain ⟨h1, h2, h3⟩ := Rule144Conditions.b1_available_clears ρ h
  exact ⟨(fires_c ρ).trans h1, (fires_d ρ).trans h2, (fires_i ρ).trans h3⟩

/-- The gated pack's `compliant` is the ungated one's (`Lexcore.Pack.compliant_ungated`), so
`harbour_implies_b1` also covers `carveout check` with `--require-approved`. -/
theorem harbour_implies_b1_gated (ρ : Env) (hc : pack.verdict ρ = .compliant)
    (ha : ρ.bool F.«seller.affiliate» = some false)
    (hcap : ρ.enum F.«seller.capacity» = some V.«seller.capacity».other.toNat)
    (hcoh : Lexcore.US.CFR17.Rule144Conditions.Coherent ρ) :
    Lexcore.US.CFR17.Rule144.pack.verdict (Lexcore.US.CFR17.Rule144Conditions.toB1 ρ) =
      .compliant :=
  harbour_implies_b1 ρ (Pack.compliant_ungated hc) ha hcap hcoh

end CarveoutPack.LexcoreBridge

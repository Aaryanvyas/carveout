import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Ecfr.CFR17_230_144

/-!
# US: 17 CFR 230.144 (Rule 144), the safe harbour for resales by non-affiliates

Source: `corpus/ecfr/17-CFR-230.144.jsonl` (eCFR, as of 2022-07-11, public domain). Every provision
used is a generated, pinned `Lexcore.Corpus.Ecfr.CFR17_230_144` definition; `citations` pins
their hashes.

## What is formalised

Rule 144(b)(1): a person who is not an affiliate of the issuer (now, or in the preceding three
months) and who sells restricted securities for their own account is deemed not to be an
underwriter if

* the issuer is a reporting issuer (for at least 90 days): the current public information
  condition of 144(c)(1) and the holding period of 144(d) (six months, 144(d)(1)(i)) are met, but
  144(c)(1) stops applying once one year has passed (the last sentence of 144(b)(1)(i));
* otherwise: the holding period of 144(d) is one year (144(d)(1)(ii)).

Paragraph (i) (issuers with no or nominal operations) is taken as one input fact. Affiliates
(144(b)(2)) and the other conditions of the rule are not formalised here: for them the model is
`notApplicable`.

The model's verdicts mean: `compliant` = the safe harbour is available on the known facts;
`violation` = it is definitely not available (which does not by itself make the resale
unlawful); `escalate` = it depends on facts that are not known.

## Theorems

* `one_year_suffices`: in scope, one year of holding is enough, whatever is known about the
  issuer's reporting status or public information.
* `compliant_has_known_basis` (fail closed): `compliant` only ever rests on known facts.
* `short_holding_never_harbour`: under six months, the harbour is never available.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: provenance, as in
  `Lexcore.UK.FSMA.S21`.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.US.CFR17.Rule144

open Lexcore
open Lexcore.Corpus.Ecfr

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin CFR17_230_144.s230_144_a_1 "bd8c41dfb15929c7e94ff4e958d56edc2ede22e9aec5c54b35d030e3b77cd750",
  pin CFR17_230_144.s230_144_a_3 "eba592240424d679a3404c79581c6258622f60fb3cf8f87f84f14d3a2d1f9c5e",
  pin CFR17_230_144.s230_144_b "d054d0a89ddba52c7a815792fcf0c4b6029a0b5414b43f27da98bf7d0206fcbb",
  pin CFR17_230_144.s230_144_b_1_i "fa57ef620ce2c2dafbd4d6f496d94a3bc5f6c7f853a434f94977c6cc0b814358",
  pin CFR17_230_144.s230_144_b_1_ii "e365764e82e47f6cb8428153b603253e80f54f4177c8908e33455d45f8ec3cc0",
  pin CFR17_230_144.s230_144_b_2 "bd2138d5ecb2037cf06eee2487f35d5c9223a4511fd31dd5255c292094cb8f9b",
  pin CFR17_230_144.s230_144_c_1 "bb1561430660a58f8a17130ef33dcaa479aba566cf712e72d76d5150231f4bdf",
  pin CFR17_230_144.s230_144_d_1_i "3ff0c7a3b99d12d06ed92dae46ff569415fa777614bfa6bd72314ad8a760acae",
  pin CFR17_230_144.s230_144_d_1_ii "33c4230fe968093feef0bbfbaf787b88766b51e09d82829ff6e1b88d33b781cc",
  pin CFR17_230_144.s230_144_d_1_iii "0589671c0afb9cdbbf2c232d1ee7c8aaad49563dc1340af497cf5cea1f1ac833",
  pin CFR17_230_144.s230_144_i_1 "44af6fab96036a8828cefd61b6d0ed5eed28acc06f972000ae48338992aeb015",
  pin CFR17_230_144.s230_144_i_2 "74af5002ff43ab1931dce697787ec8ac741892fb02cc6a17ab50072b0be24da2"
]

/-! ## Facts -/

/-- The securities sold are restricted securities (144(a)(3)). -/
def restrictedSecurities : Nat := 0
/-- The seller is not an affiliate of the issuer at the time of the sale and has not been one
during the preceding three months (144(b)(1)). -/
def nonAffiliate : Nat := 1
/-- The seller sells for their own account (144(b)(1)). -/
def ownAccount : Nat := 2
/-- The issuer is, and has been for at least 90 days before the sale, subject to the reporting
requirements of section 13 or 15(d) of the Exchange Act. -/
def reportingIssuer : Nat := 3
/-- The current public information condition of 144(c)(1) is met. -/
def currentPublicInfo : Nat := 4
/-- Paragraph (i) makes the section unavailable for these securities (issuer within (i)(1), not
restored by (i)(2)). -/
def shellIssuerExcluded : Nat := 5
/-- Integer fact: whole months elapsed in the holding period of 144(d) at the resale. -/
def monthsHeld : Nat := 0

def facts : List FactDecl := [
  ⟨"securities.restricted", .bool⟩, ⟨"seller.non_affiliate_now_and_3_months", .bool⟩,
  ⟨"seller.own_account", .bool⟩, ⟨"issuer.reporting_90_days", .bool⟩,
  ⟨"issuer.current_public_information", .bool⟩, ⟨"issuer.excluded_by_paragraph_i", .bool⟩,
  ⟨"holding.months", .int⟩]

def holds (f : Nat) : Cond := .bool f true
def fails (f : Nat) : Cond := .bool f false
/-- At least `n` whole months held. -/
def heldAtLeast (n : Int) : Cond := .cmp .ge monthsHeld n

/-! ## The safe harbour -/

/-- Who and what 144(b)(1) covers: restricted securities, sold by a non-affiliate for their own
account, of an issuer paragraph (i) does not exclude. -/
def scope : Cond := .all [holds restrictedSecurities, holds nonAffiliate, holds ownAccount,
  fails shellIssuerExcluded]

/-- 144(b)(1)(i)/(ii) with 144(c)(1) and 144(d)(1): one year of holding, or (reporting issuer,
six months, and current public information). -/
def harbour : Cond := .any [heldAtLeast 12,
  .all [holds reportingIssuer, heldAtLeast 6, holds currentPublicInfo]]

/-- The model's one rule: the safe harbour is not available. -/
def unavailable : Rule where
  id := "us.144.b1.safe_harbour_unavailable"
  title := "Rule 144(b)(1) safe harbour not available to a non-affiliate"
  cites := [CFR17_230_144.s230_144_b_1_i.id, CFR17_230_144.s230_144_b_1_ii.id,
    CFR17_230_144.s230_144_c_1.id, CFR17_230_144.s230_144_d_1_i.id,
    CFR17_230_144.s230_144_d_1_ii.id]
  status := .draft
  applies := .all []
  violated := .not harbour

def pack : Pack where
  id := "us-rule-144-b1"
  facts := facts
  scope := scope
  requireApproved := false
  rules := [unavailable]

/-! ## Observations -/

@[observation] def obsKleeneForm : Observation where
  id := "us.cfr17.rule144.one-year-either-way"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_b_1_i
  sha256 := "fa57ef620ce2c2dafbd4d6f496d94a3bc5f6c7f853a434f94977c6cc0b814358"
  quote := "The requirements of paragraph (c)(1) of this section shall not apply to restricted securities sold for the account of a person who is not an affiliate of the issuer at the time of the sale and has not been an affiliate during the preceding three months, provided a period of one year has elapsed"
  interpretation := "After one year, (c)(1) no longer applies to a reporting issuer's securities, and one year is the non-reporting holding period too. So the harbour is: one year held, or (reporting issuer, six months held, current public information). Written that way, one year suffices even when the reporting status is unknown."
  alternatives := [
    { reading := "Write the two branches of 144(b)(1)(i) and (ii) separately: (reporting and its conditions) or (not reporting and one year)."
      rejectedBecause := "Equivalent in two-valued logic, but under three-valued logic an unknown reporting status would make both branches unknown, so a seller who has held for a year would be escalated although the text makes the reporting status irrelevant." }]
  effect := "`harbour` = any [held at least 12 months, all [reporting issuer, held at least 6 months, current public information]]."
  affects := [``harbour]

@[observation] def obsHoldingMonths : Observation where
  id := "us.cfr17.rule144.holding-period-months"
  kind := .temporal
  provision := CFR17_230_144.s230_144_d_1_i
  sha256 := "3ff0c7a3b99d12d06ed92dae46ff569415fa777614bfa6bd72314ad8a760acae"
  quote := "a minimum of six months must elapse between the later of the date of the acquisition of the securities from the issuer, or from an affiliate of the issuer, and any resale"
  interpretation := "The holding period is an input in whole months elapsed, counted from the later of the acquisition from the issuer and from an affiliate. \"Six months\" is `monthsHeld ≥ 6` and \"one year\" (144(d)(1)(ii)) is `monthsHeld ≥ 12`."
  alternatives := [
    { reading := "Count days (for example 182 or 183 days for six months)."
      rejectedBecause := "The rule speaks of months and a year, not days; a day count would fix a boundary the text does not state. Whether a partial month counts is left to whoever supplies `monthsHeld`." }]
  effect := "Integer fact `monthsHeld` (int index 0), compared with 6 and 12."
  affects := [``monthsHeld, ``heldAtLeast, ``harbour]

@[observation] def obsHoldingStart : Observation where
  id := "us.cfr17.rule144.holding-period-start"
  kind := .definitionDependency
  provision := CFR17_230_144.s230_144_d_1_iii
  sha256 := "0589671c0afb9cdbbf2c232d1ee7c8aaad49563dc1340af497cf5cea1f1ac833"
  quote := "the holding period shall not begin until the full purchase price or other consideration is paid or given"
  interpretation := "When the holding period starts (144(d)(1)(iii), and the tacking rules of 144(d)(3)) is folded into the input `monthsHeld`; the model does not compute it from dates."
  effect := "`monthsHeld` must already reflect 144(d)(1)(iii) and 144(d)(3)."
  affects := [``monthsHeld]

@[observation] def obsReporting : Observation where
  id := "us.cfr17.rule144.reporting-issuer"
  kind := .crossReference
  provision := CFR17_230_144.s230_144_c_1
  sha256 := "bb1561430660a58f8a17130ef33dcaa479aba566cf712e72d76d5150231f4bdf"
  quote := "subject to the reporting requirements of section 13 or 15(d) of the Exchange Act and has:"
  interpretation := "Reporting status (section 13 or 15(d) of the Exchange Act, for at least 90 days) and whether the issuer has filed what 144(c)(1) lists are input facts; the Exchange Act is not in the corpus."
  effect := "Facts `reportingIssuer` and `currentPublicInfo`."
  affects := [``reportingIssuer, ``currentPublicInfo]

@[observation] def obsNonAffiliate : Observation where
  id := "us.cfr17.rule144.non-affiliate"
  kind := .definitionDependency
  provision := CFR17_230_144.s230_144_a_1
  sha256 := "bd8c41dfb15929c7e94ff4e958d56edc2ede22e9aec5c54b35d030e3b77cd750"
  quote := "An affiliate of an issuer is a person that directly, or indirectly through one or more intermediaries, controls, or is controlled by, or is under common control with, such issuer."
  interpretation := "Control is a question of fact outside the model. `nonAffiliate` is true only if the seller is not an affiliate at the time of the sale and was not one during the preceding three months, as 144(b)(1) requires."
  effect := "Fact `nonAffiliate` (scope)."
  affects := [``nonAffiliate, ``scope]

@[observation] def obsAffiliatesOutOfScope : Observation where
  id := "us.cfr17.rule144.affiliates-out-of-scope"
  kind := .scope
  provision := CFR17_230_144.s230_144_b_2
  sha256 := "bd2138d5ecb2037cf06eee2487f35d5c9223a4511fd31dd5255c292094cb8f9b"
  quote := "shall be deemed not to be an underwriter of those securities within the meaning of section 2(a)(11) of the Act if all of the conditions of this section are met."
  interpretation := "Sales by or for affiliates (144(b)(2)) need all the conditions of the rule (volume, manner of sale, notice), which this module does not formalise. For them the model is `notApplicable`, never `compliant`."
  alternatives := [
    { reading := "Treat affiliates like non-affiliates."
      rejectedBecause := "144(b)(2) requires all the conditions of the section, not only (c) and (d)." }]
  effect := "`scope` requires `nonAffiliate`; an affiliate makes the verdict `notApplicable`."
  affects := [``scope]

@[observation] def obsParagraphI : Observation where
  id := "us.cfr17.rule144.shell-issuers"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_i_1
  sha256 := "44af6fab96036a8828cefd61b6d0ed5eed28acc06f972000ae48338992aeb015"
  quote := "This section is not available for the resale of securities initially issued by an issuer defined below:"
  interpretation := "Paragraph (i) (with the (i)(2) exception that restores the rule after a former shell issuer files Form 10 information) is one input fact. If it excludes the securities, the model is `notApplicable`: 144(b) is \"subject to paragraph (i)\"."
  effect := "`scope` requires `shellIssuerExcluded` to be false."
  affects := [``shellIssuerExcluded, ``scope]

@[observation] def obsVerdictMeaning : Observation where
  id := "us.cfr17.rule144.meaning-of-verdicts"
  kind := .scope
  provision := CFR17_230_144.s230_144_b_1_ii
  sha256 := "e365764e82e47f6cb8428153b603253e80f54f4177c8908e33455d45f8ec3cc0"
  quote := "shall be deemed not to be an underwriter of those securities within the meaning of section 2(a)(11) of the Act if the condition of paragraph (d) of this section is met."
  interpretation := "Rule 144 is a safe harbour: it deems a person not to be an underwriter. `compliant` means the harbour is available; `violation` means it is not, which does not make the resale unlawful (another exemption may apply)."
  alternatives := [
    { reading := "Read `violation` as an unlawful resale."
      rejectedBecause := "The text only says when a person is deemed not to be an underwriter; it does not prohibit anything." }]
  effect := "The rule is phrased as `unavailable` (the harbour is not available)."
  affects := [``unavailable]

@[observation] def obsShellCure : Observation where
  id := "us.cfr17.rule144.shell-cure"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_i_2
  sha256 := "74af5002ff43ab1931dce697787ec8ac741892fb02cc6a17ab50072b0be24da2"
  quote := "Notwithstanding paragraph (i)(1)"
  interpretation := "(i)(2) restores the rule for a former shell issuer that reports, has filed its reports for 12 months (other than Form 8-K reports) and filed Form 10 information at least one year ago; the sale is then \"subject to the requirements of this section\", which this module applies through its other conditions. All of (i) is the one input `shellIssuerExcluded`; `Lexcore.US.CFR17.Rule144Conditions` encodes (i)(2) as exception `i2Cured` and computes the input from it."
  effect := "None beyond fact `shellIssuerExcluded`."
  affects := [``shellIssuerExcluded, ``scope]

def observations : List Observation := [
  obsKleeneForm, obsHoldingMonths, obsHoldingStart, obsReporting, obsNonAffiliate,
  obsAffiliatesOutOfScope, obsParagraphI, obsVerdictMeaning,
  obsShellCure]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned : citesOnly citations unavailable.cites = true := by decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

theorem eval_holds_yes {ρ : Env} {f : Nat} : eval ρ (holds f) = .yes ↔ ρ.bool f = some true := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_fails_yes {ρ : Env} {f : Nat} : eval ρ (fails f) = .yes ↔ ρ.bool f = some false := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_held_yes {ρ : Env} {n : Int} :
    eval ρ (heldAtLeast n) = .yes ↔ ∃ k, ρ.int monthsHeld = some k ∧ n ≤ k := by
  simp only [heldAtLeast, eval]
  cases h : ρ.int monthsHeld with
  | none => simp [atom]
  | some k =>
    by_cases hk : n ≤ k
    · simp [atom, Tri.ofBool, CmpOp.test, hk]
    · simp [atom, Tri.ofBool, CmpOp.test, hk]

theorem eval_held_no {ρ : Env} {n : Int} :
    eval ρ (heldAtLeast n) = .no ↔ ∃ k, ρ.int monthsHeld = some k ∧ k < n := by
  simp only [heldAtLeast, eval]
  cases h : ρ.int monthsHeld with
  | none => simp [atom]
  | some k =>
    by_cases hk : n ≤ k
    · simp [atom, Tri.ofBool, CmpOp.test, hk]
    · simp [atom, Tri.ofBool, CmpOp.test, hk]; omega

/-- The scope facts, known. -/
def inScope (ρ : Env) : Prop :=
  ρ.bool restrictedSecurities = some true ∧ ρ.bool nonAffiliate = some true ∧
    ρ.bool ownAccount = some true ∧ ρ.bool shellIssuerExcluded = some false

theorem eval_scope_yes {ρ : Env} : eval ρ scope = .yes ↔ inScope ρ := by
  simp only [scope, eval, evalAll, Tri.and_eq_yes, eval_holds_yes, eval_fails_yes, inScope,
    and_true]

theorem verdict_of_fires (ρ : Env) (hs : inScope ρ) :
    pack.verdict ρ = match unavailable.fires ρ with
      | .yes => .violation
      | .unknown => .escalate
      | .no => .compliant := by
  have h := eval_scope_yes.2 hs
  rw [verdict_of_scope_yes pack ρ h]
  cases hf : unavailable.fires ρ <;> simp [pack, hf, Pack.binding, Pack.blocks]

theorem fires_eq (ρ : Env) : unavailable.fires ρ = (eval ρ harbour).not := by
  simp only [Rule.fires, unavailable, eval, evalAll, anyExc]
  cases eval ρ harbour <;> rfl

/-- **One year suffices.** In scope, a seller who has held for a year has the safe harbour,
whatever is known about the issuer's reporting status or current public information. -/
theorem one_year_suffices (ρ : Env) (hs : inScope ρ) (k : Int) (hk : ρ.int monthsHeld = some k)
    (h12 : 12 ≤ k) : pack.verdict ρ = .compliant := by
  have hh : eval ρ harbour = .yes := by
    simp only [harbour, eval, evalAny, Tri.or_eq_yes]
    exact Or.inl (eval_held_yes.2 ⟨k, hk, h12⟩)
  rw [verdict_of_fires ρ hs, fires_eq, hh]
  rfl

/-- **Under six months, never.** In scope, a holding period known to be under six months means
the harbour is not available. -/
theorem short_holding_never_harbour (ρ : Env) (hs : inScope ρ) (k : Int)
    (hk : ρ.int monthsHeld = some k) (h6 : k < 6) : pack.verdict ρ = .violation := by
  have hh : eval ρ harbour = .no := by
    simp only [harbour, eval, evalAny, evalAll, Tri.or_eq_no, Tri.and_eq_no, reduceCtorEq,
      or_false, and_true]
    exact ⟨eval_held_no.2 ⟨k, hk, by omega⟩, Or.inr (Or.inl (eval_held_no.2 ⟨k, hk, h6⟩))⟩
  rw [verdict_of_fires ρ hs, fires_eq, hh]
  rfl

/-- **Fail closed.** `compliant` only ever rests on known facts: the scope facts, and either a
known holding period of a year, or a known reporting issuer with current public information and
a known holding period of six months. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) :
    inScope ρ ∧ ∃ k, ρ.int monthsHeld = some k ∧
      (12 ≤ k ∨ (6 ≤ k ∧ ρ.bool reportingIssuer = some true ∧
        ρ.bool currentPublicInfo = some true)) := by
  have hs := eval_scope_yes.1 (compliant_scope_yes pack ρ h)
  refine ⟨hs, ?_⟩
  have hf := compliant_all_rules_no pack ρ h unavailable (by simp [pack])
  rw [fires_eq, Tri.not_eq_no] at hf
  simp only [harbour, eval, evalAny, evalAll, Tri.or_eq_yes, Tri.and_eq_yes, reduceCtorEq,
    or_false, and_true] at hf
  rcases hf with h12 | ⟨hr, h6, hc⟩
  · obtain ⟨k, hk, hle⟩ := eval_held_yes.1 h12
    exact ⟨k, hk, Or.inl hle⟩
  · obtain ⟨k, hk, hle⟩ := eval_held_yes.1 h6
    exact ⟨k, hk, Or.inr ⟨hle, eval_holds_yes.1 hr, eval_holds_yes.1 hc⟩⟩

/-- An affiliate is outside the model: `notApplicable`, never `compliant`. -/
theorem affiliate_not_applicable (ρ : Env) (h : ρ.bool nonAffiliate = some false) :
    pack.verdict ρ = .notApplicable := by
  apply verdict_of_scope_no
  have : eval ρ (holds nonAffiliate) = .no := by
    simp only [holds, eval, h, atom, Tri.ofBool]; rfl
  simp only [pack, scope, eval, evalAll, Tri.and_eq_no, this, true_or, or_true]

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-! ## Worked examples -/

/-- A non-affiliate, reporting issuer with current information, five months held:
not available. -/
def exFiveMonths : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, true), (4, true), (5, false)] [] [(0, 5)]

/-- The same at seven months, but nothing known about current public information: escalate. -/
def exSevenMonthsInfoUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, true), (5, false)] [] [(0, 7)]

/-- Thirteen months, reporting status unknown: available. -/
def exThirteenMonths : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (5, false)] [] [(0, 13)]

theorem exFiveMonths_unavailable : pack.verdict exFiveMonths = .violation := by decide
theorem exSevenMonths_escalate : pack.verdict exSevenMonthsInfoUnknown = .escalate := by decide
theorem exThirteenMonths_available : pack.verdict exThirteenMonths = .compliant := by decide

end Lexcore.US.CFR17.Rule144

import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.JusticeCA.B_1_01_s413_en
import Lexcore.Corpus.JusticeCA.B_1_01_art413_fr

/-!
# Canada: Bank Act (S.C. 1991, c. 46), section 413 (restriction on deposit taking)

Sources: `corpus/justice-ca/eng-acts-B-1.01-section-413.jsonl` and
`corpus/justice-ca/fra-lois-B-1.01-article-413.jsonl` (Department of Justice Canada,
`justicecanada/laws-lois-xml`, consolidation point in time 2026-10-16, Open Government Licence –
Canada; reproduced under the Reproduction of Federal Law Order, not an official version). The
English and French texts are equally authoritative and both are pinned; the rule cites the
English text and an observation records the reading of the French.

## What is formalised

* **The prohibition**, s413(1): a bank shall not accept deposits in Canada unless one of three
  conditions holds.
* **Its three permitted routes**, s413(1)(a)-(c): the bank is a member institution of the Canada
  Deposit Insurance Corporation (a); it is authorised under s26.03(1) of the CDIC Act to accept
  deposits without being a member (b); or the order approving its commencement of business
  authorises it to accept deposits solely in accordance with s413(3) (c).

Not formalised: the continuing duty in s413(3) of a bank under (1)(b) or (1)(c) to keep its
deposits under $150,000 at or below 1% of its deposits payable in Canada (the formula compares
two amounts, which the condition language cannot do), and s413(4)-(6), which serve that duty.
The definition of "bank" (s2 and Schedules I and II) is not pinned; it is an input fact.

## Theorems

* `permitted_never_violates`: if any of the routes in s413(1)(a)-(c) is known to hold, the
  prohibition does not fire and the verdict is `compliant`.
* `compliant_has_known_basis` (fail closed): `compliant` rests only on known, decisive facts;
  `nothing_known_escalates` is the extreme case; `compliant_stable`: more facts never undo it.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`, `citations_authoritative`:
  provenance, as in every module; both language versions are pinned as authoritative.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.CA.BankAct.S413

open Lexcore
open Lexcore.Corpus.JusticeCA

/-! ## Pinned citations -/

/-- Every provision this module rests on, with the hash read when it was written. -/
@[citations] def citations : List Pin := [
  pin B_1_01_s413_en.s413_1 "fec017f6806dbc75bac38675db429eb491b7dde935d690eee7a0a40b212a62a7",
  pin B_1_01_s413_en.s413_1_a "73f74d072be5ea748093fb7ecdf19f254936ee364c7395c540541512a1eac37e",
  pin B_1_01_s413_en.s413_1_b "d79d0eb3c60a091b00a026ee4d53e5ea963bb91ccfe880bc00f7e0df638dbdba",
  pin B_1_01_s413_en.s413_1_c "3e04918bb51bb7612ad2eaef11c69e5c8725c7a1e68ed45daf89124f57ac9da7",
  pin B_1_01_s413_en.s413_3 "58137e1248d52192495b8e9a2d28f9afd5d82f8c0a1a73c17f771624a814efa6",
  pin B_1_01_s413_en.s413_5 "b9214049edb008a992bbdd4ca21f5ebe81b0041b249d298e1156a39fe6044866",
  pin B_1_01_art413_fr.art413_1 "7b071f2cbf0ed12621ead0ed1abdc4b964c808eddb9a6148596ce61b82e40f14",
  pin B_1_01_art413_fr.art413_1_b "22f0b60bbed1523e9b7d19c421e77e148514c49d960598d687ca779e3a09e20f"
]

/-! ## Facts

Every fact is three-valued (`Env.bool f = none` means unknown) and has no default. -/

/-- The entity is a bank within the meaning of the Bank Act (s413(1); defined in s2). -/
def isBank : Nat := 0
/-- It accepts deposits (s413(1)). -/
def acceptsDeposits : Nat := 1
/-- It does so in Canada (s413(1)). -/
def inCanada : Nat := 2
/-- It is a member institution within the meaning of s2 of the CDIC Act (s413(1)(a)). -/
def cdicMember : Nat := 3
/-- It is authorised under s26.03(1) of the CDIC Act to accept deposits without being a member
institution (s413(1)(b)). -/
def authorisedNonMember : Nat := 4
/-- The order approving the commencement and carrying on of its business authorises it to accept
deposits solely in accordance with s413(3) (s413(1)(c)). -/
def orderAuthorisesSmallDeposits : Nat := 5

def facts : List FactDecl := [
  ⟨"entity.is_bank", .bool⟩, ⟨"entity.accepts_deposits", .bool⟩,
  ⟨"deposits.in_canada", .bool⟩, ⟨"entity.cdic_member_institution", .bool⟩,
  ⟨"entity.cdic_26_03_authorisation", .bool⟩, ⟨"entity.order_authorises_413_3_deposits", .bool⟩]

/-- `f` is true. -/
def holds (f : Nat) : Cond := .bool f true

/-! ## The prohibition and its permitted routes -/

/-- s413(1): the rule is addressed to a bank. -/
def applies : Cond := holds isBank

/-- The prohibited act: accepting deposits in Canada. -/
def violated : Cond := .all [holds acceptsDeposits, holds inCanada]

/-- s413(1)(a): the bank is a CDIC member institution. -/
def memberInstitution : Exception where
  id := "s413-1-a-cdic-member"
  status := .encoded
  «when» := some (holds cdicMember)
  cites := [B_1_01_s413_en.s413_1_a.id]

/-- s413(1)(b): authorised under s26.03(1) of the CDIC Act without being a member. -/
def cdicAuthorisation : Exception where
  id := "s413-1-b-cdic-authorisation"
  status := .encoded
  «when» := some (holds authorisedNonMember)
  cites := [B_1_01_s413_en.s413_1_b.id]

/-- s413(1)(c): the order approving its business authorises deposits solely under s413(3). -/
def smallDepositOrder : Exception where
  id := "s413-1-c-order"
  status := .encoded
  «when» := some (holds orderAuthorisesSmallDeposits)
  cites := [B_1_01_s413_en.s413_1_c.id]

/-- The s413(1) restriction with its three permitted routes. -/
def restriction : Rule where
  id := "ca.bank-act.s413.1"
  title := "Restriction on deposit taking"
  cites := [B_1_01_s413_en.s413_1.id]
  status := .draft
  applies := applies
  violated := violated
  exceptions := [memberInstitution, cdicAuthorisation, smallDepositOrder]

/-- The formal model: one rule. `requireApproved := false`, as in `Lexcore.UK.FSMA.S21`. -/
def pack : Pack where
  id := "ca-bank-act-s413"
  facts := facts
  requireApproved := false
  rules := [restriction]

/-- A route of s413(1)(a)-(c) is known to hold. -/
def permitted (ρ : Env) : Prop :=
  ρ.bool cdicMember = some true ∨ ρ.bool authorisedNonMember = some true ∨
    ρ.bool orderAuthorisesSmallDeposits = some true

/-! ## Observations -/

@[observation] def obsBank : Observation where
  id := "ca.bank-act.s413.bank"
  kind := .definitionDependency
  provision := B_1_01_s413_en.s413_1
  sha256 := "fec017f6806dbc75bac38675db429eb491b7dde935d690eee7a0a40b212a62a7"
  quote := "A bank shall not accept deposits in Canada unless"
  interpretation := "\"Bank\" is the defined term of the Bank Act (section 2, by reference to the banks listed in its Schedules). The definition is not pinned in this module; whether the entity is a bank is the input fact `isBank`."
  alternatives := [
    { reading := "Read \"bank\" as any deposit-taking institution."
      rejectedBecause := "\"Bank\" is a defined term of the Act; s413 restricts banks so defined, not deposit takers in general (other federal and provincial statutes govern those)." }]
  effect := "Fact `isBank` (index 0) is the whole of `applies`; with it unknown the rule escalates unless a permitted route is known."
  affects := [``isBank, ``applies]

@[observation] def obsDeposit : Observation where
  id := "ca.bank-act.s413.deposit-undefined-in-1"
  kind := .ambiguity
  provision := B_1_01_s413_en.s413_5
  sha256 := "b9214049edb008a992bbdd4ca21f5ebe81b0041b249d298e1156a39fe6044866"
  quote := "For the purpose of subsection (3), deposit has the meaning"
  interpretation := "s413(5) defines \"deposit\" only for subsection (3), and its exclusion of prescribed deposits applies only there. In s413(1) \"deposits\" keeps its ordinary meaning; whether the bank accepts deposits is the input fact `acceptsDeposits`."
  alternatives := [
    { reading := "Apply the s413(5) meaning (the CDIC Act schedule, less prescribed deposits) to s413(1) as well."
      rejectedBecause := "The text limits the definition: \"For the purpose of subsection (3)\"." }]
  effect := "Fact `acceptsDeposits` (index 1) is an input, not derived from the CDIC Act schedule; the \"does not include prescribed deposits\" carve-out of s413(5) does not touch the rule."
  affects := [``acceptsDeposits, ``violated]

@[observation] def obsPrescribedDeposits : Observation where
  id := "ca.bank-act.s413.5-prescribed-deposits"
  kind := .scope
  provision := B_1_01_s413_en.s413_5
  sha256 := "b9214049edb008a992bbdd4ca21f5ebe81b0041b249d298e1156a39fe6044866"
  quote := "but does not include prescribed deposits"
  interpretation := "The exclusion of prescribed deposits is part of the s413(5) definition, which applies \"For the purpose of subsection (3)\" only. Subsection (3) (the deposit ratio duty) is not a rule of this model (see `obsRatioDuty`), so the exclusion is not an exception the model must handle; s413(1) is unaffected (see `obsDeposit`)."
  alternatives := [
    { reading := "Treat prescribed deposits as an exception to s413(1)."
      rejectedBecause := "The definition, and its exclusion, is limited by its words to subsection (3)." }]
  effect := "None on the verdict."
  affects := [``acceptsDeposits]

@[observation] def obsInCanada : Observation where
  id := "ca.bank-act.s413.in-canada"
  kind := .scope
  provision := B_1_01_s413_en.s413_1
  sha256 := "fec017f6806dbc75bac38675db429eb491b7dde935d690eee7a0a40b212a62a7"
  quote := "accept deposits in Canada"
  interpretation := "The prohibition covers deposits accepted in Canada. Where a deposit is accepted is an input fact; the model has no test for it."
  alternatives := [
    { reading := "Treat any deposit by a Canadian resident as accepted in Canada."
      rejectedBecause := "The text locates the acceptance (\"accept deposits in Canada\"), not the depositor." }]
  effect := "`violated` requires both `acceptsDeposits` and `inCanada`."
  affects := [``inCanada, ``violated]

@[observation] def obsMember : Observation where
  id := "ca.bank-act.s413.cdic-member"
  kind := .carveOut
  provision := B_1_01_s413_en.s413_1_a
  sha256 := "73f74d072be5ea748093fb7ecdf19f254936ee364c7395c540541512a1eac37e"
  quote := "it is a member institution, as defined in section 2 of the Canada Deposit Insurance Corporation Act;"
  interpretation := "The \"unless\" of s413(1) introduces three alternative conditions, each encoded as an exception. (a) holds when the bank is a CDIC member institution; membership is decided under the CDIC Act, which is not in the corpus, so it is the input fact `cdicMember`."
  effect := "Exception `memberInstitution`; when `cdicMember` is known true the rule cannot fire (`permitted_never_violates`)."
  affects := [``memberInstitution, ``cdicMember]

@[observation] def obsCdicAuthorisation : Observation where
  id := "ca.bank-act.s413.cdic-26-03-authorisation"
  kind := .crossReference
  provision := B_1_01_s413_en.s413_1_b
  sha256 := "d79d0eb3c60a091b00a026ee4d53e5ea963bb91ccfe880bc00f7e0df638dbdba"
  quote := "it has been authorized under subsection 26.03(1) of that Act to accept deposits without being a member institution"
  interpretation := "(b) holds when an authorisation under s26.03(1) of the CDIC Act exists. Whether one was given is the input fact `authorisedNonMember`; the CDIC Act is not formalised."
  effect := "Exception `cdicAuthorisation`."
  affects := [``cdicAuthorisation, ``authorisedNonMember]

@[observation] def obsOrder : Observation where
  id := "ca.bank-act.s413.order-and-ratio-duty"
  kind := .scope
  provision := B_1_01_s413_en.s413_1_c
  sha256 := "3e04918bb51bb7612ad2eaef11c69e5c8725c7a1e68ed45daf89124f57ac9da7"
  quote := "the order approving the commencement and carrying on of business by the bank authorizes it to accept deposits solely in accordance with subsection (3)."
  interpretation := "(c) is read as a condition on the content of the bank's order, and encoded as the fact `orderAuthorisesSmallDeposits`. Whether the bank then keeps within subsection (3) is a separate duty of s413(3), which this model does not formalise."
  alternatives := [
    { reading := "Make (c) hold only while the bank also meets the s413(3) ratio."
      rejectedBecause := "(1)(c) speaks of what the order authorises; s413(3) imposes its own duty (\"shall ensure\") on banks under (1)(b) or (c), so a breach of the ratio is a breach of (3), not an unpermitted acceptance under (1)." }]
  effect := "Exception `smallDepositOrder`; s413(3) is out of scope (see `obsRatioDuty`)."
  affects := [``smallDepositOrder, ``orderAuthorisesSmallDeposits]

@[observation] def obsRatioDuty : Observation where
  id := "ca.bank-act.s413.ratio-duty-not-modelled"
  kind := .scope
  provision := B_1_01_s413_en.s413_3
  sha256 := "58137e1248d52192495b8e9a2d28f9afd5d82f8c0a1a73c17f771624a814efa6"
  quote := "A bank referred to in paragraph (1)(b) or (c) shall ensure that"
  interpretation := "The s413(3) duty (deposits under $150,000, summed over the preceding 30 days, at most 1% of all deposits payable in Canada) is not formalised. It compares two amounts, and the condition language compares a fact with a constant only."
  effect := "None on `restriction`; a consumer that needs s413(3) must check it separately."
  affects := [``restriction]

@[observation] def obsFrench : Observation where
  id := "ca.bank-act.s413.bilingual-reading"
  kind := .translation
  provision := B_1_01_art413_fr.art413_1
  sha256 := "7b071f2cbf0ed12621ead0ed1abdc4b964c808eddb9a6148596ce61b82e40f14"
  quote := "Il est interdit à la banque d’accepter des dépôts au Canada, sauf :"
  interpretation := "Both language versions are authoritative. The French (\"Il est interdit ... sauf\") states the same prohibition with the same three exceptions as the English (\"shall not ... unless\"); the model follows both. The corpus marker detector reads English only, so the French carve-outs are accounted for through the English provisions."
  alternatives := [
    { reading := "Read the English text alone."
      rejectedBecause := "English and French federal statutes are equally authoritative; a reading must hold for both versions." }]
  effect := "None beyond the English reading: `restriction` and its exceptions are unchanged."
  affects := [``restriction]

@[observation] def obsFrenchB : Observation where
  id := "ca.bank-act.s413.bilingual-1-b"
  kind := .translation
  provision := B_1_01_art413_fr.art413_1_b
  sha256 := "22f0b60bbed1523e9b7d19c421e77e148514c49d960598d687ca779e3a09e20f"
  quote := "si, n’étant pas une institution membre, elle a été autorisée à le faire au titre du paragraphe 26.03(1) de cette loi;"
  interpretation := "The French (b) (\"n’étant pas une institution membre\", not being a member institution) agrees with the English (\"without being a member institution\"): the authorisation route is for non-members. A member is already covered by (a), so the model does not require non-membership in (b)."
  alternatives := [
    { reading := "Add \"not a member institution\" as a condition of exception (b)."
      rejectedBecause := "Members are permitted by (a) anyway, so the extra condition could only turn a permitted case into an escalation; both versions describe the authorisation, not a further requirement." }]
  effect := "Exception `cdicAuthorisation` depends on `authorisedNonMember` only."
  affects := [``cdicAuthorisation]

/-- All observations of this module, in reading order. -/
def observations : List Observation := [
  obsBank, obsDeposit, obsPrescribedDeposits, obsInCanada, obsMember, obsCdicAuthorisation, obsOrder, obsRatioDuty,
  obsFrench, obsFrenchB]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

/-- Both language versions are pinned as authoritative texts. -/
theorem citations_authoritative : allAuthoritative citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (restriction.cites ++ restriction.exceptions.flatMap (·.cites)) = true := by
  decide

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

theorem eval_holds_no {ρ : Env} {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem anyExc_yes_of_permitted {ρ : Env} (h : permitted ρ) :
    anyExc ρ restriction.exceptions = .yes := by
  rw [anyExc_eq_yes_iff]
  rcases h with h | h | h
  · exact ⟨memberInstitution, by simp [restriction],
      by simp only [memberInstitution, Exception.value, eval_holds_yes.2 h]⟩
  · exact ⟨cdicAuthorisation, by simp [restriction],
      by simp only [cdicAuthorisation, Exception.value, eval_holds_yes.2 h]⟩
  · exact ⟨smallDepositOrder, by simp [restriction],
      by simp only [smallDepositOrder, Exception.value, eval_holds_yes.2 h]⟩

/-- **A permitted bank never violates.** If any route of s413(1)(a)-(c) is known to hold, the
prohibition does not fire and the verdict is `compliant`, whatever else is unknown. -/
theorem permitted_never_violates (ρ : Env) (h : permitted ρ) :
    restriction.fires ρ = .no ∧ pack.verdict ρ = .compliant := by
  have hf : restriction.fires ρ = .no := by
    unfold Rule.fires
    rw [anyExc_yes_of_permitted h]
    cases Tri.and (eval ρ restriction.applies) (eval ρ restriction.violated) <;> rfl
  refine ⟨hf, (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩⟩
  intro r hr
  simp only [pack, List.mem_singleton] at hr
  subst hr
  exact ⟨hf, by simp [Pack.blocks, pack]⟩

/-- The facts that can make the model answer `compliant`, each *known*: the entity is known not
to be a bank, known not to accept deposits, known not to accept them in Canada, or known to be
permitted. -/
def knownBasis (ρ : Env) : Prop :=
  ρ.bool isBank = some false ∨ ρ.bool acceptsDeposits = some false ∨
    ρ.bool inCanada = some false ∨ permitted ρ

/-- **Fail closed.** `compliant` only ever rests on known facts that the text makes decisive. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h restriction (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · exact Or.inl (eval_holds_no.1 ha)
    · simp only [restriction, violated, eval, evalAll, Tri.and_eq_no, eval_holds_no,
        reduceCtorEq, or_false] at hv
      rcases hv with h1 | h1
      · exact Or.inr (Or.inl h1)
      · exact Or.inr (Or.inr (Or.inl h1))
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    refine Or.inr (Or.inr (Or.inr ?_))
    simp only [restriction, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl
    · simp only [memberInstitution, Exception.value, eval_holds_yes] at hy
      exact Or.inl hy
    · simp only [cdicAuthorisation, Exception.value, eval_holds_yes] at hy
      exact Or.inr (Or.inl hy)
    · simp only [smallDepositOrder, Exception.value, eval_holds_yes] at hy
      exact Or.inr (Or.inr hy)

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples (the model is not vacuous) -/

/-- A bank that is not a CDIC member, has no s26.03 authorisation and no (c) order takes
deposits in Canada: `violation`. -/
def exUnpermitted : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, false)] [] []

/-- The same bank, its CDIC membership unknown: `escalate`, not `compliant`. -/
def exMembershipUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (4, false), (5, false)] [] []

/-- A CDIC member institution, nothing else known: `compliant`. -/
def exMember : Env := Env.ofLists [(3, true)] [] []

theorem exUnpermitted_violation : pack.verdict exUnpermitted = .violation := by decide
theorem exMembershipUnknown_escalate : pack.verdict exMembershipUnknown = .escalate := by decide
theorem exMember_compliant : pack.verdict exMember = .compliant := by decide

end Lexcore.CA.BankAct.S413

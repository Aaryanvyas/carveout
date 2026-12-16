import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.LegislationUK.Ukpga_2000_8_s21

/-!
# UK: Financial Services and Markets Act 2000, section 21 (restrictions on financial promotion)

Source: `corpus/legislation-uk/ukpga-2000-8-section-21.jsonl` (legislation.gov.uk, as of
2026-07-15, OGL-3.0). Every provision used below is a generated, pinned
`Lexcore.Corpus.LegislationUK.Ukpga_2000_8_s21` definition; `citations` pins their hashes.

## What is formalised

* **The restriction**, s21(1): a person ("A") must not, in the course of business, communicate an
  invitation or inducement to engage in investment activity (s21(1)(a)) or claims management
  activity (s21(1)(b)), limited territorially by s21(3) for communications originating outside
  the United Kingdom.
* **The main exemption route**, s21(2): the restriction does not apply if A is an authorised
  person (s21(2)(a)), or if the content is approved by an authorised person (s21(2)(b)) whose
  approval is one s21(2A) permits.
* **Treasury-order exemptions**, s21(5)/(6): taken as one input fact. Articles 48, 50 and 50A
  of the Financial Promotion Order 2005 are formalised in `Lexcore.UK.FPO.Investors`, which adds
  them to this rule and supplies the input from them; the Order's other exemptions are not
  encoded.

All of it is one `Lexcore.Rule` in a one-rule `Lexcore.Pack`, so the generic theorems of
`Lexcore.Theorems` (fail-closed monotonicity and the verdict characterisations) apply to it.
Each interpretive choice is an `@[observation]` below; `#observations Lexcore.UK.FSMA.S21` prints
them.

## Theorems

* `exempt_never_violates`: if an exemption route is known to apply, the restriction does not fire
  and the verdict is `compliant`, whatever else is unknown.
* `compliant_has_known_basis` (fail closed): `compliant` only ever rests on facts that are known
  and that the text makes decisive. Unknown facts never yield `compliant`; `nothing_known_escalates`
  is the extreme case.
* `compliant_stable`: learning more facts never turns `compliant` into anything else.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: the module cites only pinned
  provisions whose hashes match the generated corpus, and every observation is pinned and well
  formed. If the corpus is re-pinned, these `decide` proofs fail and `lake build` fails.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.UK.FSMA.S21

open Lexcore
open Lexcore.Corpus.LegislationUK

/-! ## Pinned citations -/

/-- Every provision this module rests on, with the hash read when it was written. -/
@[citations] def citations : List Pin := [
  pin Ukpga_2000_8_s21.s21_1 "1c6a6803549c0b3aca88a9b47345508ecf2ed070cb6fd8c6b93913582186f866",
  pin Ukpga_2000_8_s21.s21_1_a "953b49651e5b2ba9b8b902a81664293a929644b706d4c760a6ad7ce3e50e20f1",
  pin Ukpga_2000_8_s21.s21_1_b "0e75c71de0054f1808dfb86aa3e8693c04168462da26f145111cf3c2c925b591",
  pin Ukpga_2000_8_s21.s21_2 "eb66d42d05e9d0cc61f25f2554295185f0a47c274409a6a42569caecbcc46593",
  pin Ukpga_2000_8_s21.s21_2_a "426264ec69d83d46beb753772101a1805af1de11dbb19670dc45ca009daf4f94",
  pin Ukpga_2000_8_s21.s21_2_b "3c7bee1b9230ad2bc68d1ba21a4b0775afdacae36cd2ba26c8aeaa8a5441de66",
  pin Ukpga_2000_8_s21.s21_2A "d12adaaa00c9707cf2cecbb339f4a4238e7c9eb9fcb7cfdbb959cc3d71c2fdcd",
  pin Ukpga_2000_8_s21.s21_3 "e45adcda6376975cbae854827e6b22a0449691a6b7b778be3aef63f28bd212d2",
  pin Ukpga_2000_8_s21.s21_4 "40ab00d1ac9420297848a5e0ee23ba0eb884fbb2162d2be93c8c1f02d418f523",
  pin Ukpga_2000_8_s21.s21_5 "e94e8f5768009d6c402094fc56277c0ec9eb2c10f213134444cceb6efc2a46c3",
  pin Ukpga_2000_8_s21.s21_6 "e42ef32cfb0213aafe0840c33bcd6fe06d75f3d503c2f3a99b8186e5acdeb7e5",
  pin Ukpga_2000_8_s21.s21_7 "76518bce54445f51030539f994e4070b454ff7742d7348242a0b6fd1a8891ff0",
  pin Ukpga_2000_8_s21.s21_8 "9c0d749c529f222aa1407f1bfb3b3ae0a574b0c5a9050ab9946e89eb03490445",
  pin Ukpga_2000_8_s21.s21_10A "2ba76ca5038ec700d8ab7c44161f158c25996f0df44a239987e5b96b566803ae",
  pin Ukpga_2000_8_s21.s21_13 "89fc243df02b806fa2f2b5732c5b790d16fea6ad16a4a8b8f5a86377baf0c120"
]

/-! ## Facts

Every fact is three-valued (`Env.bool f = none` means unknown) and has no default. -/

/-- A communicates (or causes to be communicated, s21(13)) the communication. -/
def communicates : Nat := 0
/-- A does so in the course of business (s21(1), s21(4)). -/
def inCourseOfBusiness : Nat := 1
/-- It is an invitation or inducement to engage in investment activity (s21(1)(a), s21(8)). -/
def inducesInvestmentActivity : Nat := 2
/-- It is an invitation or inducement to engage in claims management activity (s21(1)(b),
s21(10A)). -/
def inducesClaimsManagement : Nat := 3
/-- The communication originates outside the United Kingdom (s21(3)). -/
def originatesOutsideUK : Nat := 4
/-- The communication is capable of having an effect in the United Kingdom (s21(3)). -/
def capableOfEffectInUK : Nat := 5
/-- A is an authorised person (s21(2)(a)). -/
def communicatorAuthorised : Nat := 6
/-- The content is approved for the purposes of s21 by an authorised person (s21(2)(b)). -/
def contentApproved : Nat := 7
/-- That approval is one s21(2A) permits (s55NA permission, or an s55NB exemption). -/
def approvalPermitted : Nat := 8
/-- An exemption in an order made under s21(5) applies to the communication. -/
def treasuryOrderExemption : Nat := 9

def facts : List FactDecl := [
  ⟨"comm.communicates", .bool⟩, ⟨"comm.in_course_of_business", .bool⟩,
  ⟨"comm.induces_investment_activity", .bool⟩, ⟨"comm.induces_claims_management", .bool⟩,
  ⟨"comm.originates_outside_uk", .bool⟩, ⟨"comm.capable_of_effect_in_uk", .bool⟩,
  ⟨"communicator.is_authorised", .bool⟩, ⟨"approval.content_approved", .bool⟩,
  ⟨"approval.permitted_by_s21_2A", .bool⟩, ⟨"exemption.treasury_order_applies", .bool⟩]

/-- `f` is true. -/
def holds (f : Nat) : Cond := .bool f true

/-- `f` is false. -/
def fails (f : Nat) : Cond := .bool f false

/-! ## The restriction and its exemptions -/

/-- s21(1) as limited by s21(3): the communication is of the kind s21(1) restricts, and the
territorial condition is met. -/
def applies : Cond := .all [
  .any [holds inducesInvestmentActivity, holds inducesClaimsManagement],
  .any [fails originatesOutsideUK, holds capableOfEffectInUK]]

/-- The prohibited act: A communicates it, in the course of business. -/
def violated : Cond := .all [holds communicates, holds inCourseOfBusiness]

/-- s21(2)(a): A is an authorised person. -/
def authorisedPerson : Exception where
  id := "s21-2-a-authorised-person"
  status := .encoded
  «when» := some (holds communicatorAuthorised)
  cites := [Ukpga_2000_8_s21.s21_2.id, Ukpga_2000_8_s21.s21_2_a.id]

/-- s21(2)(b) with s21(2A): the content is approved by an authorised person, and the approval is
one s21(2A) permits. -/
def approvedContent : Exception where
  id := "s21-2-b-approved-content"
  status := .encoded
  «when» := some (.all [holds contentApproved, holds approvalPermitted])
  cites := [Ukpga_2000_8_s21.s21_2.id, Ukpga_2000_8_s21.s21_2_b.id, Ukpga_2000_8_s21.s21_2A.id]

/-- s21(5)/(6): an exemption in a Treasury order applies (an input; see the observation). -/
def treasuryOrder : Exception where
  id := "s21-5-treasury-order"
  status := .encoded
  «when» := some (holds treasuryOrderExemption)
  cites := [Ukpga_2000_8_s21.s21_5.id, Ukpga_2000_8_s21.s21_6.id]

/-- The s21(1) restriction with its exemption routes. -/
def restriction : Rule where
  id := "uk.fsma.s21.1"
  title := "Restriction on financial promotion"
  cites := [Ukpga_2000_8_s21.s21_1.id, Ukpga_2000_8_s21.s21_1_a.id,
    Ukpga_2000_8_s21.s21_1_b.id, Ukpga_2000_8_s21.s21_3.id]
  status := .draft
  applies := applies
  violated := violated
  exceptions := [authorisedPerson, approvedContent, treasuryOrder]

/-- The formal model: one rule. `requireApproved := false` because the model states what the
text says; whether a consumer may rely on it is the consumer's governance, not the text's. -/
def pack : Pack where
  id := "uk-fsma-s21"
  facts := facts
  requireApproved := false
  rules := [restriction]

/-- The main exemption route of s21(2), as a proposition about known facts. -/
def exemptByS21_2 (ρ : Env) : Prop :=
  ρ.bool communicatorAuthorised = some true ∨
    (ρ.bool contentApproved = some true ∧ ρ.bool approvalPermitted = some true)

/-- Any exemption route the model knows: s21(2), or a Treasury-order exemption (s21(5)). -/
def exempt (ρ : Env) : Prop :=
  exemptByS21_2 ρ ∨ ρ.bool treasuryOrderExemption = some true

/-! ## Observations -/

@[observation] def obsCourseOfBusiness : Observation where
  id := "uk.fsma.s21.course-of-business"
  kind := .discretion
  provision := Ukpga_2000_8_s21.s21_4
  sha256 := "40ab00d1ac9420297848a5e0ee23ba0eb884fbb2162d2be93c8c1f02d418f523"
  quote := "The Treasury may by order specify circumstances in which a person is to be regarded for the purposes of subsection (1) as—"
  interpretation := "Whether A acts in the course of business is an input fact. The Treasury's power under s21(4) to deem a person to be, or not to be, acting in the course of business is not applied here; an order made under it would be a separate formalisation feeding this fact."
  alternatives := [
    { reading := "Treat every communication by a firm or a person paid for it as in the course of business."
      rejectedBecause := "s21(4) gives the boundary to Treasury orders; a fixed test in the model would contradict any order made under it." }]
  effect := "Fact `inCourseOfBusiness` (index 1); unknown makes the rule escalate unless an exemption is known."
  affects := [``inCourseOfBusiness, ``violated]

@[observation] def obsCommunicate : Observation where
  id := "uk.fsma.s21.communicate-includes-causing"
  kind := .definitionDependency
  provision := Ukpga_2000_8_s21.s21_13
  sha256 := "89fc243df02b806fa2f2b5732c5b790d16fea6ad16a4a8b8f5a86377baf0c120"
  quote := "“Communicate” includes causing a communication to be made."
  interpretation := "The fact `communicates` is true when A makes the communication or causes it to be made."
  alternatives := [
    { reading := "Only the person who transmits the communication communicates it."
      rejectedBecause := "s21(13) extends \"communicate\" to causing a communication to be made." }]
  effect := "Fact `communicates` (index 0) is defined to include causing; the model has no separate fact for the transmitting person."
  affects := [``communicates, ``violated]

@[observation] def obsInvitationOrInducement : Observation where
  id := "uk.fsma.s21.invitation-or-inducement"
  kind := .ambiguity
  provision := Ukpga_2000_8_s21.s21_1
  sha256 := "1c6a6803549c0b3aca88a9b47345508ecf2ed070cb6fd8c6b93913582186f866"
  quote := "communicate an invitation or inducement to"
  interpretation := "\"Invitation or inducement\" is not defined in s21. It is an input fact decided outside the model; the model encodes no test for it."
  alternatives := [
    { reading := "Encode a test (for example: the communication contains a call to action or a means of response)."
      rejectedBecause := "Nothing in s21 states such a test; encoding one would put words into the provision." },
    { reading := "Treat any communication that mentions an investment as an inducement."
      rejectedBecause := "Over-inclusive: the text requires an invitation or inducement to engage in the activity, not a mention of it." }]
  effect := "Facts `inducesInvestmentActivity` and `inducesClaimsManagement` (indices 2 and 3) carry the whole question."
  affects := [``inducesInvestmentActivity, ``inducesClaimsManagement, ``applies]

@[observation] def obsInvestmentActivity : Observation where
  id := "uk.fsma.s21.engaging-in-investment-activity"
  kind := .definitionDependency
  provision := Ukpga_2000_8_s21.s21_8
  sha256 := "9c0d749c529f222aa1407f1bfb3b3ae0a574b0c5a9050ab9946e89eb03490445"
  quote := "“Engaging in investment activity” means—"
  interpretation := "The definition in s21(8), with \"controlled activity\" and \"controlled investment\" in s21(9)-(10) specified by Treasury order, is folded into the input fact; the specified kinds of activity and investment are not enumerated here."
  alternatives := [
    { reading := "Enumerate the controlled activities and investments in this module."
      rejectedBecause := "They are specified in a Treasury order (s21(15)), not in s21; they belong to a formalisation of that order." }]
  effect := "Fact `inducesInvestmentActivity` (index 2) means: an invitation or inducement to do what s21(8) defines, as specified under s21(9)-(10)."
  affects := [``inducesInvestmentActivity]

@[observation] def obsClaimsManagement : Observation where
  id := "uk.fsma.s21.claims-management-limb"
  kind := .scope
  provision := Ukpga_2000_8_s21.s21_10A
  sha256 := "2ba76ca5038ec700d8ab7c44161f158c25996f0df44a239987e5b96b566803ae"
  quote := "“Engaging in claims management activity” means entering into or offering to enter into an agreement the making or performance of which by either party constitutes a controlled claims management activity."
  interpretation := "The s21(1)(b) limb is modelled alongside s21(1)(a) as an alternative trigger, with its definition folded into an input fact like the investment limb."
  alternatives := [
    { reading := "Leave s21(1)(b) out of scope."
      rejectedBecause := "The restriction in s21(1) covers both limbs; dropping one would let a claims management promotion read as outside s21." }]
  effect := "`applies` is true if either inducement fact is true; `inducesClaimsManagement` is index 3."
  affects := [``inducesClaimsManagement, ``applies]

@[observation] def obsTerritorial : Observation where
  id := "uk.fsma.s21.territorial-limit"
  kind := .scope
  provision := Ukpga_2000_8_s21.s21_3
  sha256 := "e45adcda6376975cbae854827e6b22a0449691a6b7b778be3aef63f28bd212d2"
  quote := "In the case of a communication originating outside the United Kingdom, subsection (1) applies only if the communication is capable of having an effect in the United Kingdom."
  interpretation := "s21(3) limits when s21(1) applies: for a communication originating outside the UK, s21(1) applies only if it is capable of having an effect in the UK. It is part of `applies`, not an exception."
  alternatives := [
    { reading := "Model s21(3) as an exemption (an exception that disapplies the rule)."
      rejectedBecause := "The text says s21(1) \"applies only if\": it limits the rule's application rather than carving a case out of it. The difference matters for which facts must be known: an overseas communication needs `capableOfEffectInUK` known either way." }]
  effect := "`applies` requires: not `originatesOutsideUK`, or `capableOfEffectInUK`."
  affects := [``originatesOutsideUK, ``capableOfEffectInUK, ``applies]

@[observation] def obsRepealOfS21_3 : Observation where
  id := "uk.fsma.s21.repeal-power-s21-3"
  kind := .temporal
  provision := Ukpga_2000_8_s21.s21_7
  sha256 := "76518bce54445f51030539f994e4070b454ff7742d7348242a0b6fd1a8891ff0"
  quote := "The Treasury may by order repeal subsection (3)."
  interpretation := "The model is the text as of the pinned date (2026-07-15), with s21(3) in force. If s21(3) is repealed, the corpus text changes, the pin of s21(3) fails, and the module must be revised."
  effect := "None at the pinned date; the pin on s21(3) is what forces a review if it is repealed."
  affects := [``applies]

@[observation] def obsAuthorisedPerson : Observation where
  id := "uk.fsma.s21.authorised-person"
  kind := .carveOut
  provision := Ukpga_2000_8_s21.s21_2_a
  sha256 := "426264ec69d83d46beb753772101a1805af1de11dbb19670dc45ca009daf4f94"
  quote := "A is an authorised person; or"
  interpretation := "s21(1) does not apply when the communicator A is an authorised person. Encoded as an exception whose condition is the fact `communicatorAuthorised`. The exemption is about A, not about the approver or the recipient."
  effect := "Exception `authorisedPerson`; when `communicatorAuthorised` is known true the rule cannot fire (`exempt_never_violates`)."
  affects := [``authorisedPerson, ``communicatorAuthorised]

@[observation] def obsApproval : Observation where
  id := "uk.fsma.s21.approval-gateway"
  kind := .crossReference
  provision := Ukpga_2000_8_s21.s21_2A
  sha256 := "d12adaaa00c9707cf2cecbb339f4a4238e7c9eb9fcb7cfdbb959cc3d71c2fdcd"
  quote := "The content of a communication may be approved for the purposes of this section by an authorised person only if the giving of the approval—"
  interpretation := "An approval counts for s21(2)(b) only if s21(2A) is met. s21(2A) refers to s55NA (approval with FCA permission) and to regulations under s55NB; neither is in the corpus, so whether the approval is permitted is the input fact `approvalPermitted`."
  alternatives := [
    { reading := "Treat any approval by an authorised person as enough (s21(2)(b) alone)."
      rejectedBecause := "s21(2A) says the content \"may be approved ... only if\" its conditions are met; ignoring it would accept approvals the Act does not recognise." }]
  effect := "Exception `approvedContent` requires both `contentApproved` and `approvalPermitted`."
  affects := [``approvedContent, ``contentApproved, ``approvalPermitted]

@[observation] def obsTreasuryOrder : Observation where
  id := "uk.fsma.s21.treasury-order-exemptions"
  kind := .crossReference
  provision := Ukpga_2000_8_s21.s21_5
  sha256 := "e94e8f5768009d6c402094fc56277c0ec9eb2c10f213134444cceb6efc2a46c3"
  quote := "The Treasury may by order specify circumstances (which may include compliance with financial promotion rules) in which subsection (1) does not apply."
  interpretation := "Exemptions made by Treasury order (s21(5), (6)) are one input fact: an exemption in such an order applies. Their content (the Financial Promotion Order 2005, corpus doc uksi/2005/1529) is a separate formalisation."
  alternatives := [
    { reading := "Mark the Treasury-order exemptions as known but not encoded, so the rule could never report a definite violation."
      rejectedBecause := "That would make the model unable to say anything definite about a communication no order exempts; an explicit input keeps the model decisive when the answer is known and escalates when it is not." }]
  effect := "Exception `treasuryOrder`; `treasuryOrderExemption` unknown makes a communication within s21(1) escalate rather than violate."
  affects := [``treasuryOrder, ``treasuryOrderExemption]

@[observation] def obsApprovalLimb : Observation where
  id := "uk.fsma.s21.approved-content-limb"
  kind := .carveOut
  provision := Ukpga_2000_8_s21.s21_2_b
  sha256 := "3c7bee1b9230ad2bc68d1ba21a4b0775afdacae36cd2ba26c8aeaa8a5441de66"
  quote := "the content of the communication is approved for the purposes of this section by an authorised person."
  interpretation := "s21(2)(b) is the second exemption route: the content is approved by an authorised person. It is encoded together with s21(2A) (see `uk.fsma.s21.approval-gateway`): the approval counts only if s21(2A) permits it."
  effect := "Exception `approvedContent` = all [contentApproved, approvalPermitted]."
  affects := [``approvedContent, ``contentApproved]

@[observation] def obsOrderContent : Observation where
  id := "uk.fsma.s21.order-content"
  kind := .scope
  provision := Ukpga_2000_8_s21.s21_6
  sha256 := "e42ef32cfb0213aafe0840c33bcd6fe06d75f3d503c2f3a99b8186e5acdeb7e5"
  quote := "An order under subsection (5) may, in particular, provide that subsection (1) does not apply in relation to communications—"
  interpretation := "s21(6) lists what an order under s21(5) may provide; it is a power, not itself an exemption. The exemptions are in the order. This module takes them as the input `treasuryOrderExemption`; `Lexcore.UK.FPO.Investors` encodes articles 48, 50 and 50A of the Financial Promotion Order 2005 and supplies that input from them."
  effect := "None beyond exception `treasuryOrder`."
  affects := [``treasuryOrder, ``treasuryOrderExemption]

/-- All observations of this module, in reading order. -/
def observations : List Observation := [
  obsCommunicate, obsCourseOfBusiness, obsInvitationOrInducement, obsInvestmentActivity,
  obsClaimsManagement, obsTerritorial, obsRepealOfS21_3, obsAuthorisedPerson, obsApproval,
  obsTreasuryOrder,
  obsApprovalLimb, obsOrderContent]

/-! ## Provenance theorems -/

/-- Every citation's literal hash matches the generated corpus. -/
theorem citations_pinned : allPinned citations = true := by decide

/-- The rule and its exceptions cite only pinned provisions. -/
theorem rule_cites_only_pinned :
    citesOnly citations (restriction.cites ++ restriction.exceptions.flatMap (·.cites)) = true := by
  decide

/-- Every observation is pinned (its hash matches the corpus), well formed, and rests on a cited
provision. -/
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

theorem eval_fails_no {ρ : Env} {f : Nat} : eval ρ (fails f) = .no ↔ ρ.bool f = some true := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem anyExc_yes_of_exempt {ρ : Env} (h : exempt ρ) :
    anyExc ρ restriction.exceptions = .yes := by
  rw [anyExc_eq_yes_iff]
  rcases h with (h | ⟨h1, h2⟩) | h
  · exact ⟨authorisedPerson, by simp [restriction],
      by simp only [authorisedPerson, Exception.value, eval_holds_yes.2 h]⟩
  · refine ⟨approvedContent, by simp [restriction], ?_⟩
    simp only [approvedContent, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2]
    rfl
  · exact ⟨treasuryOrder, by simp [restriction],
      by simp only [treasuryOrder, Exception.value, eval_holds_yes.2 h]⟩

/-- **An exempt communication never violates.** If an exemption route is known to apply, the
restriction does not fire and the verdict is `compliant`, whatever else is unknown. -/
theorem exempt_never_violates (ρ : Env) (h : exempt ρ) :
    restriction.fires ρ = .no ∧ pack.verdict ρ = .compliant := by
  have hf : restriction.fires ρ = .no := by
    unfold Rule.fires
    rw [anyExc_yes_of_exempt h]
    cases Tri.and (eval ρ restriction.applies) (eval ρ restriction.violated) <;> rfl
  refine ⟨hf, (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩⟩
  intro r hr
  simp only [pack, List.mem_singleton] at hr
  subst hr
  exact ⟨hf, by simp [Pack.blocks, pack]⟩

/-- The facts that can make the model answer `compliant`, each *known*: the communication is
known not to be of a restricted kind, known to fall outside s21(3), known not to be communicated
in the course of business, or known to be exempt. -/
def knownBasis (ρ : Env) : Prop :=
  (ρ.bool inducesInvestmentActivity = some false ∧ ρ.bool inducesClaimsManagement = some false) ∨
  (ρ.bool originatesOutsideUK = some true ∧ ρ.bool capableOfEffectInUK = some false) ∨
  ρ.bool communicates = some false ∨ ρ.bool inCourseOfBusiness = some false ∨
  exempt ρ

/-- **Fail closed.** `compliant` only ever rests on known facts that the text makes decisive.
An unknown fact can never be the reason for `compliant`. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h restriction (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp only [restriction, applies, eval, evalAll, evalAny, Tri.and_eq_no,
        Tri.or_eq_no, eval_holds_no, eval_fails_no, reduceCtorEq, or_false] at ha
      rcases ha with ⟨h1, h2, -⟩ | ⟨h1, h2, -⟩
      · exact Or.inl ⟨h1, h2⟩
      · exact Or.inr (Or.inl ⟨h1, h2⟩)
    · simp only [restriction, violated, eval, evalAll, Tri.and_eq_no, eval_holds_no,
        reduceCtorEq, or_false] at hv
      rcases hv with h1 | h1
      · exact Or.inr (Or.inr (Or.inl h1))
      · exact Or.inr (Or.inr (Or.inr (Or.inl h1)))
  · have hx := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    obtain ⟨e, he, hy⟩ := hx
    refine Or.inr (Or.inr (Or.inr (Or.inr ?_)))
    simp only [restriction, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl
    · simp only [authorisedPerson, Exception.value, eval_holds_yes] at hy
      exact Or.inl (Or.inl hy)
    · simp only [approvedContent, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inl (Or.inr ⟨hy.1, hy.2.1⟩)
    · simp only [treasuryOrder, Exception.value, eval_holds_yes] at hy
      exact Or.inr hy

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples (the model is not vacuous) -/

/-- An unauthorised firm in the UK communicates an unapproved inducement to invest, no order
exempts it: `violation`. -/
def exUnauthorised : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, false),
    (7, false), (8, false), (9, false)] [] []

/-- The same, except that nothing is known about exemptions: `escalate`, not `compliant`. -/
def exExemptionsUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true)] [] []

/-- The same communication made by an authorised person, nothing else known: `compliant`. -/
def exAuthorised : Env := Env.ofLists [(6, true)] [] []

theorem exUnauthorised_violation : pack.verdict exUnauthorised = .violation := by decide
theorem exExemptionsUnknown_escalate : pack.verdict exExemptionsUnknown = .escalate := by decide
theorem exAuthorised_compliant : pack.verdict exAuthorised = .compliant := by decide

end Lexcore.UK.FSMA.S21

import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.LegislationUK.Uksi_2005_1529
import Lexcore.UK.FSMA.S21

/-!
# UK: Financial Promotion Order 2005, articles 48, 50 and 50A (investor exemptions)

Source: `corpus/legislation-uk/uksi-2005-1529.jsonl` (legislation.gov.uk, as of 2026-07-15,
OGL-3.0). Every provision used below is a generated, pinned
`Lexcore.Corpus.LegislationUK.Uksi_2005_1529` definition; `citations` pins their hashes.

## What is formalised

Three exemptions from the financial promotion restriction (FSMA s21(1)), made under s21(5):

* **Art 48, high net worth individuals**: a non-real time or solicited real time communication
  (48(1)(a)) to an individual the communicator believes on reasonable grounds to be a high net
  worth individual (48(1)(b), defined in 48(2)), relating only to the unlisted-company
  investments of 48(8) (48(1)(c)), with the warning of 48(4)-(6) and the indication of 48(7).
* **Art 50, certified sophisticated investors**: a communication made to a certified
  sophisticated investor (50(1), 50(4)) that does not invite dealing with the certifying
  authorised person (50(2)(b)), relates only to the certified description of investment
  (50(2)(c)), and carries the indication of 50(3).
* **Art 50A, self-certified sophisticated investors**: a communication to an individual the
  communicator believes on reasonable grounds to be a self-certified sophisticated investor
  (50A(3)(a), defined in 50A(1)), relating only to the investments of 50A(8) (50A(3)(b)), with
  the warning of 50A(4)-(6) and the indication of 50A(7).

## How it plugs into s21

`Lexcore.UK.FSMA.S21` takes "an exemption in a Treasury order applies" as one input fact
(`treasuryOrderExemption`, index 9). This module keeps the s21 facts at indices 0-9 and adds the
article facts from index 10, and builds `pack`: the s21 restriction with the three articles as
further exceptions. So:

* `fpo_exempt_never_violates`: if any of the three articles is known to apply, the s21
  restriction does not fire and the verdict is `compliant`.
* `fpo_supplies_s21_input`: the same communication is `compliant` under the s21 module once its
  input `treasuryOrderExemption` is set from the articles (`withFpo`). Each article is a
  sufficient condition for that input, never a necessary one: other FPO articles are not encoded,
  so `withFpo` leaves the input unknown when the articles do not apply.
* `s21_compliant_stays_compliant`: anything the s21 module calls `compliant`, this pack does too.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.

## What is not formalised

* The other exemptions of the Order (arts 12-73 apart from these three), which remain the s21
  input `treasuryOrderExemption`.
* The Schedule 5 statements: their form and the income, asset and experience conditions in them
  are not segmented in the pinned corpus, so the definitions in 48(2) and 50A(1) enter only through
  the belief facts.
* The wording of the warnings and indications (48(5)-(7), 50(3), 50A(5)-(7)), the definitions of
  real time and solicited communications (arts 7 and 8), and the business-day calendar: each is
  folded into an input fact.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.UK.FPO.Investors

open Lexcore
open Lexcore.Corpus.LegislationUK
open Lexcore.UK.FSMA.S21 (holds fails eval_holds_yes eval_holds_no eval_fails_no)

/-! ## Pinned citations -/

/-- Every FPO provision this module rests on, with the hash read when it was written. The s21
provisions are pinned (and their markers accounted for) in `Lexcore.UK.FSMA.S21`. -/
@[citations] def citations : List Pin := [
  pin Uksi_2005_1529.art48_1 "aa14d823d25b4a8d8d66999fde95b89b321dc507e7a160f147a945b671aa5b53",
  pin Uksi_2005_1529.art48_1_a "70e9317dd6dc4a8b26215147b8e2f6dc70017b1f8a9d1a428e5dc6c7791dc98b",
  pin Uksi_2005_1529.art48_1_b "65ac5c33a50a1294417e3233aa08c280aebe765850f94cf8de0c230e830f5edd",
  pin Uksi_2005_1529.art48_1_c "285a5eeacb6b0ce7f7b272574f12697dbb0fcb82da6eb6de7d807ca068e932d3",
  pin Uksi_2005_1529.art48_2 "ee09218f44f83dd8e50ce7bc79714f1b56b66a26bbf2a07fed1433cd4102e84b",
  pin Uksi_2005_1529.art48_2_a "9886f68cf4df2861f1360deeea413ebd4a43cc73567efae73d3839a1c8f5f8b6",
  pin Uksi_2005_1529.art48_2_b "ab77e23a43d199e01f93ed2473cb9df89c76064ca66c5334a09cc64fa59ef1ab",
  pin Uksi_2005_1529.art48_3 "29450a583af62cd234eb2c6a67a9c72434d7d6ae6701a9715d2df35ce6df3f44",
  pin Uksi_2005_1529.art48_4 "b9663c302beb87b6207b215d03680e78f7342e9cddf23d000d766aab379c8102",
  pin Uksi_2005_1529.art48_4_a "c3cd66520971be3a63a6d795652da025d2cae50c86714204489082ed346f3f93",
  pin Uksi_2005_1529.art48_4_b "ba56bf30e07314bec167a9a68e20c0816a15a8656e0f3d04f8ee5bcc2cc65f40",
  pin Uksi_2005_1529.art48_5 "0b889bfb34f2025870779760aa1b1e01ef59745a965c02cf1bab5e2ea9d57e15",
  pin Uksi_2005_1529.art48_5A "6e5e9d6f2a37161093e1e90c4165d9ac56c43122695395f95533fadaea02916c",
  pin Uksi_2005_1529.art48_6 "e324b10d7f2fd941790eb6c5f39a3ed1c8569d7b7cf97fd5181e52bd402546b2",
  pin Uksi_2005_1529.art48_7 "fd58eb4f7bbb22c8c063b80c07ae3278b8a8d918caecb8875302b283b16243b2",
  pin Uksi_2005_1529.art48_7_a "a7be9cc65921984a889b084a802516758cc0d444ed04ae93ddc175660317b8da",
  pin Uksi_2005_1529.art48_8 "afb030d20435120e901321ba1148968780b055aed53ad2266ba916500d9a74af",
  pin Uksi_2005_1529.art48_9 "f75b61680bdecd6388cb8231c32d676e5c8e562100e9f060fb8544b09975742f",
  pin Uksi_2005_1529.art50 "05500b2ba408753a3cf728cf639e638f5bfa9af3d0f0a87c929c0c729eefb74b",
  pin Uksi_2005_1529.art50_1 "4536ae90519d4e51e52c73e9507cc63f1003cebd0984d9019846715ff6d93143",
  pin Uksi_2005_1529.art50_1_a "e6f97395dfd690d09d2cd2c5bc48adfaf3f02505f98b0792207c40e1c9ed3a5a",
  pin Uksi_2005_1529.art50_1_b "928b8de1877e491079065033ce3f50d961194460dbbf785d972d2eb17470a90b",
  pin Uksi_2005_1529.art50_1A "5872c9ed4dd839fc69902d53ac9f3d220e1714bd79be55859277c0bb5c3bb622",
  pin Uksi_2005_1529.art50_2 "c1ef6b7bd8d42798ba20b38e92f65c584e5fe7aaf66f2de67d64e4753d1f87aa",
  pin Uksi_2005_1529.art50_2_a "e30c50d2c3b35ed4f6e12c5b19bcc2972d71f07044c865606a1ba238a2822886",
  pin Uksi_2005_1529.art50_2_b "4021295701aace29b39011dedbe8b381dd287c04415ba6852b7c18a2a331f125",
  pin Uksi_2005_1529.art50_2_c "a20d67145232827f20d434bb5ceb1961a0ce5cba555a23de082df4499ded24b8",
  pin Uksi_2005_1529.art50_3 "fd58eb4f7bbb22c8c063b80c07ae3278b8a8d918caecb8875302b283b16243b2",
  pin Uksi_2005_1529.art50_3_c "46c3927085b14ea10b938cbbdc9001b532461464c18321c9f79a52540d3e4972",
  pin Uksi_2005_1529.art50_4 "6f5039fbecac2c0fad8f19d2bad811590232c4f5baeef8a0cd9d0ab1c0030d5e",
  pin Uksi_2005_1529.art_50A_1 "752b7cbd04b163c2adb1e1decb952145f4e6d950ef4a90faa1410acabce01d62",
  pin Uksi_2005_1529.art_50A_3 "aa14d823d25b4a8d8d66999fde95b89b321dc507e7a160f147a945b671aa5b53",
  pin Uksi_2005_1529.art_50A_3_a "c0bb1225f5695a8e43e3520d79c6ad99b0bf42e6237d73645278555fd17bd838",
  pin Uksi_2005_1529.art_50A_3_b "285a5eeacb6b0ce7f7b272574f12697dbb0fcb82da6eb6de7d807ca068e932d3",
  pin Uksi_2005_1529.art_50A_4 "936cba176202592b28f2862baab9086e0a46b2bb47f9eef9a790ef96c84651a8",
  pin Uksi_2005_1529.art_50A_5 "0b889bfb34f2025870779760aa1b1e01ef59745a965c02cf1bab5e2ea9d57e15",
  pin Uksi_2005_1529.art_50A_5A "84d9528b0aede5e4c705cd7d82399f6e06f6b6ea748d0a0e9c1147e69a49bc92",
  pin Uksi_2005_1529.art_50A_6 "e324b10d7f2fd941790eb6c5f39a3ed1c8569d7b7cf97fd5181e52bd402546b2",
  pin Uksi_2005_1529.art_50A_7 "fd58eb4f7bbb22c8c063b80c07ae3278b8a8d918caecb8875302b283b16243b2",
  pin Uksi_2005_1529.art_50A_8 "afb030d20435120e901321ba1148968780b055aed53ad2266ba916500d9a74af",
  pin Uksi_2005_1529.art_50A_8_b "d60bc7382bcc2777f0a313b5dce74f745addb87839e5760503aa52eb95b4c99b",
  pin Uksi_2005_1529.sch5_paragraph_1 "64cedeb625140911b28ccd02638fe6cf06744a224513aa5ffd0d3d05321a9b80",
  pin Uksi_2005_1529.sch5_paragraph_2 "3a6a4d84638ec50bca3e0d0860037dd7a1af9fdf4271262319f363bf7e978b91"
]

/-- The s21 citations and the FPO citations: everything the combined pack rests on. -/
def allCitations : List Pin := Lexcore.UK.FSMA.S21.citations ++ citations

/-! ## Facts

Indices 0-9 are the s21 facts of `Lexcore.UK.FSMA.S21`, unchanged. The article facts follow.
Every fact is three-valued and has no default. -/

/-- 48(1)(a): a non-real time communication or a solicited real time communication. -/
def nonRealTimeOrSolicited : Nat := 10
/-- 48(1)(b): made to an individual whom the communicator believes on reasonable grounds to be a
high net worth individual (48(2)). -/
def believesHighNetWorth : Nat := 11
/-- 48(1)(c) and 50A(3)(b): relates only to investments within 48(8) / 50A(8). -/
def onlyListedInvestments : Nat := 12
/-- 48(4) / 50A(4), first limb: accompanied by the warning and information of (5), (5A), (6). -/
def warningAccompanies : Nat := 13
/-- 48(4) / 50A(4): because of the nature of the communication, the first limb is not
reasonably practicable. -/
def warningImpracticable : Nat := 14
/-- 48(4)(a) / 50A(4)(a): the oral warning at the beginning of the communication was given. -/
def oralWarningGiven : Nat := 15
/-- 48(4)(b) / 50A(4)(b): the written warning and information were sent within two business
days (48(9) / 50A(9)). -/
def writtenWarningSent : Nat := 16
/-- 48(7)(a)-(c): accompanied by the high net worth indication. -/
def indicationHighNetWorth : Nat := 17
/-- 50(1)(a): the recipient holds a certificate signed by an authorised person for the
description of investment. -/
def holdsCertificate : Nat := 18
/-- 50(4): the certificate is current (signed and dated not more than three years before the
communication). -/
def certificateCurrent : Nat := 19
/-- 50(1)(b): the recipient signed the statement within the twelve months ending with the day of
the communication. -/
def signedStatement50 : Nat := 20
/-- 50(2)(b): the communication invites or induces the recipient to engage in investment activity
with the person who signed the certificate. -/
def invitesDealingWithCertifier : Nat := 21
/-- 50(2)(c): relates only to a description of investment for which the investor is certified. -/
def onlyCertifiedDescription : Nat := 22
/-- 50(3)(a)-(e): accompanied by the certified sophisticated investor indication. -/
def indicationCertified : Nat := 23
/-- 50A(3)(a): made to an individual whom the communicator believes on reasonable grounds to be a
self-certified sophisticated investor (50A(1)). -/
def believesSelfCertified : Nat := 24
/-- 50A(7)(a)-(c): accompanied by the self-certified sophisticated investor indication. -/
def indicationSelfCertified : Nat := 25

def fpoFacts : List FactDecl := [
  ⟨"comm.non_real_time_or_solicited", .bool⟩, ⟨"recipient.believed_high_net_worth", .bool⟩,
  ⟨"comm.only_unlisted_company_investments", .bool⟩, ⟨"comm.warning_accompanies", .bool⟩,
  ⟨"comm.warning_impracticable", .bool⟩, ⟨"comm.oral_warning_given", .bool⟩,
  ⟨"comm.written_warning_sent_within_two_business_days", .bool⟩,
  ⟨"comm.indication_high_net_worth", .bool⟩, ⟨"recipient.holds_certificate", .bool⟩,
  ⟨"recipient.certificate_current", .bool⟩, ⟨"recipient.signed_statement_art50", .bool⟩,
  ⟨"comm.invites_dealing_with_certifier", .bool⟩, ⟨"comm.only_certified_description", .bool⟩,
  ⟨"comm.indication_certified", .bool⟩, ⟨"recipient.believed_self_certified", .bool⟩,
  ⟨"comm.indication_self_certified", .bool⟩]

/-! ## The three exemptions -/

/-- 48(4) and 50A(4): the warning accompanies the communication or, where that is not reasonably
practicable, the oral warning is given and the written warning is sent. -/
def warningRequirement : Cond := .any [
  holds warningAccompanies,
  .all [holds warningImpracticable, holds oralWarningGiven, holds writtenWarningSent]]

/-- Art 48(1), with the requirements of 48(4) and 48(7). -/
def art48 : Cond := .all [
  holds nonRealTimeOrSolicited, holds believesHighNetWorth, holds onlyListedInvestments,
  warningRequirement, holds indicationHighNetWorth]

/-- Art 50(2), with 50(1), 50(4) and the requirements of 50(3). -/
def art50 : Cond := .all [
  holds holdsCertificate, holds certificateCurrent, holds signedStatement50,
  fails invitesDealingWithCertifier, holds onlyCertifiedDescription, holds indicationCertified]

/-- Art 50A(3), with the requirements of 50A(4) and 50A(7). -/
def art50A : Cond := .all [
  holds believesSelfCertified, holds onlyListedInvestments, warningRequirement,
  holds indicationSelfCertified]

def highNetWorth : Exception where
  id := "fpo-art48-high-net-worth"
  status := .encoded
  «when» := some art48
  cites := [Uksi_2005_1529.art48_1.id, Uksi_2005_1529.art48_4.id, Uksi_2005_1529.art48_7.id]

def certifiedSophisticated : Exception where
  id := "fpo-art50-certified-sophisticated"
  status := .encoded
  «when» := some art50
  cites := [Uksi_2005_1529.art50_1.id, Uksi_2005_1529.art50_2.id, Uksi_2005_1529.art50_3.id,
    Uksi_2005_1529.art50_4.id]

def selfCertifiedSophisticated : Exception where
  id := "fpo-art50A-self-certified-sophisticated"
  status := .encoded
  «when» := some art50A
  cites := [Uksi_2005_1529.art_50A_3.id, Uksi_2005_1529.art_50A_4.id,
    Uksi_2005_1529.art_50A_7.id]

/-- The s21(1) restriction, with its own exemption routes and the three FPO articles. -/
def restriction : Rule :=
  { Lexcore.UK.FSMA.S21.restriction with
    id := "uk.fsma.s21.1+fpo.48-50-50A"
    exceptions := Lexcore.UK.FSMA.S21.restriction.exceptions ++
      [highNetWorth, certifiedSophisticated, selfCertifiedSophisticated] }

def pack : Pack where
  id := "uk-fsma-s21-fpo-investors"
  facts := Lexcore.UK.FSMA.S21.facts ++ fpoFacts
  requireApproved := false
  rules := [restriction]

/-- One of the three articles is known to apply. -/
def fpoExempt (ρ : Env) : Prop :=
  eval ρ art48 = .yes ∨ eval ρ art50 = .yes ∨ eval ρ art50A = .yes

/-- The s21 input `treasuryOrderExemption` supplied from the articles: set to true when one of
them is known to apply, otherwise left as it was. -/
def withFpo (ρ : Env) : Env :=
  { ρ with bool := fun f =>
      if f = Lexcore.UK.FSMA.S21.treasuryOrderExemption ∧
          (eval ρ art48 = .yes ∨ eval ρ art50 = .yes ∨ eval ρ art50A = .yes)
        then some true else ρ.bool f }

/-! ## Observations -/

@[observation] def obsReasonableBelief : Observation where
  id := "uk.fpo.art48.reasonable-belief"
  kind := .ambiguity
  provision := Uksi_2005_1529.art48_1_b
  sha256 := "65ac5c33a50a1294417e3233aa08c280aebe765850f94cf8de0c230e830f5edd"
  quote := "believes on reasonable grounds to be a"
  interpretation := "Arts 48(1)(b) and 50A(3)(a) turn on the communicator's belief on reasonable grounds, not on the recipient's actual status. The facts `believesHighNetWorth` and `believesSelfCertified` are that belief; whether the grounds are reasonable is decided outside the model."
  alternatives := [
    { reading := "Require the recipient actually to be a high net worth individual (a signed statement under 48(2))."
      rejectedBecause := "The text exempts a communication to an individual the communicator believes on reasonable grounds to be one; actual status is evidence for the belief, not the condition." }]
  effect := "Facts 11 and 24 carry the belief; the definitions in 48(2) and 50A(1) are not separately encoded."
  affects := [``believesHighNetWorth, ``believesSelfCertified, ``art48, ``art50A]

@[observation] def obsOmittedWord : Observation where
  id := "uk.fpo.art48.omitted-word"
  kind := .temporal
  provision := Uksi_2005_1529.art48_1_b
  sha256 := "65ac5c33a50a1294417e3233aa08c280aebe765850f94cf8de0c230e830f5edd"
  quote := "to be a ... high net worth individual, and"
  interpretation := "The \"...\" is legislation.gov.uk's mark for words repealed by amendment. The model reads the text as it stands: the term is \"high net worth individual\" as defined in 48(2), with no certification requirement."
  alternatives := [
    { reading := "Read the omitted words back in (a certified high net worth individual)."
      rejectedBecause := "Repealed words are not part of the law at the pinned date; the pin on 48(1)(b) forces a review if the text changes again." }]
  effect := "No certificate fact for art 48; the statement route of 48(2) is folded into the belief fact."
  affects := [``believesHighNetWorth, ``art48]

@[observation] def obsStatementConditions : Observation where
  id := "uk.fpo.sch5.statement-conditions"
  kind := .definitionDependency
  provision := Uksi_2005_1529.sch5_paragraph_1
  sha256 := "64cedeb625140911b28ccd02638fe6cf06744a224513aa5ffd0d3d05321a9b80"
  quote := "must be in the following form and contain the following information"
  interpretation := "The form of the high net worth and self-certified sophisticated investor statements (Schedule 5 Parts 1 and 2), and with it the income, asset and experience conditions, sits in the statement itself, which the pinned corpus does not segment. The conditions are not encoded; they enter only through the belief facts."
  alternatives := [
    { reading := "Encode the monetary thresholds of the Schedule 5 statements as integer facts."
      rejectedBecause := "Their text is not in the pinned corpus as a provision, so any figure would be quoted from memory, which the corpus rules forbid." }]
  effect := "No threshold facts; a later segmentation of Schedule 5 would let the definitions in 48(2) and 50A(1) be encoded."
  affects := [``believesHighNetWorth, ``believesSelfCertified]

@[observation] def obsNonRealTime : Observation where
  id := "uk.fpo.art48.non-real-time-or-solicited"
  kind := .definitionDependency
  provision := Uksi_2005_1529.art48_1_a
  sha256 := "70e9317dd6dc4a8b26215147b8e2f6dc70017b1f8a9d1a428e5dc6c7791dc98b"
  quote := "is a non-real time communication or a solicited real time communication;"
  interpretation := "Whether a communication is non-real time or solicited real time (defined in arts 7 and 8 of the Order) is one input fact. Art 50 and art 50A have no such condition, so an unsolicited real time communication can still be exempt under them."
  alternatives := [
    { reading := "Apply the non-real time condition to all three exemptions."
      rejectedBecause := "Only 48(1)(a) states it; 50(2) and 50A(3) list their conditions without it." }]
  effect := "Fact 10 is a conjunct of `art48` only."
  affects := [``nonRealTimeOrSolicited, ``art48]

@[observation] def obsWarningRoute : Observation where
  id := "uk.fpo.art48.warning-route"
  kind := .ambiguity
  provision := Uksi_2005_1529.art48_4
  sha256 := "b9663c302beb87b6207b215d03680e78f7342e9cddf23d000d766aab379c8102"
  quote := "or where, because of the nature of the communication, this is not reasonably practicable,—"
  interpretation := "48(4) is met by the accompanying warning, or, where that is not reasonably practicable, by both the oral warning of 48(4)(a) and the written warning of 48(4)(b). The form and content requirements of 48(5), (5A) and (6) are folded into the warning facts; impracticability is an input fact."
  alternatives := [
    { reading := "Accept the oral and written route whether or not the accompanying warning was practicable."
      rejectedBecause := "The text makes the second route available only \"where ... this is not reasonably practicable\"." },
    { reading := "Encode each of 48(5A)(a)-(c) and 48(6)(a)-(h) as its own fact."
      rejectedBecause := "Possible, but they are all conjuncts of one requirement with no alternatives; splitting them adds facts without changing any verdict. A consumer may compute the warning facts from them." }]
  effect := "`warningRequirement` = accompanies, or (impracticable and oral and written)."
  affects := [``warningRequirement, ``warningAccompanies, ``warningImpracticable,
    ``oralWarningGiven, ``writtenWarningSent]

@[observation] def obsSharedWarning : Observation where
  id := "uk.fpo.art50A.shared-warning"
  kind := .crossReference
  provision := Uksi_2005_1529.art_50A_5
  sha256 := "0b889bfb34f2025870779760aa1b1e01ef59745a965c02cf1bab5e2ea9d57e15"
  quote := "The warning must be in the following terms—"
  interpretation := "The warning terms of 50A(5) and 48(5), the presentation rules of 50A(6) and 48(6), and the qualifying investments of 50A(8) and 48(8) are textually identical (equal hashes, checked by `shared_text`), so one set of warning facts and one investment fact serve both articles. 50A(5A) is worded slightly differently from 48(5A) (\"In addition to the warning in paragraph (5)\") but requires the same information."
  alternatives := [
    { reading := "Separate facts for each article."
      rejectedBecause := "The facts describe one communication; identical requirements would get identical values, and the hash check fails if the texts ever diverge." }]
  effect := "`warningRequirement` and `onlyListedInvestments` are shared by `art48` and `art50A`."
  affects := [``warningRequirement, ``onlyListedInvestments, ``art50A]

@[observation] def obsScheduleTypo : Observation where
  id := "uk.fpo.art50A.schedule-l"
  kind := .ambiguity
  provision := Uksi_2005_1529.art_50A_8_b
  sha256 := "d60bc7382bcc2777f0a313b5dce74f745addb87839e5760503aa52eb95b4c99b"
  quote := "paragraph 15 of Schedule l being"
  interpretation := "The pinned text of 50A(8)(b) reads \"Schedule l\" (letter l); it is read as Schedule 1, as in 48(8)(b). This is why 50A(8)(b) and 48(8)(b) have different hashes while the rest of paragraph (8) matches."
  alternatives := [
    { reading := "Treat \"Schedule l\" as a reference to some other schedule."
      rejectedBecause := "The Order has no Schedule \"l\"; the parallel text of 48(8)(b) and the rest of 50A(8) refer to Schedule 1." }]
  effect := "One investment fact for both articles."
  affects := [``onlyListedInvestments]

@[observation] def obsInvestmentsOnly : Observation where
  id := "uk.fpo.art48.qualifying-investments"
  kind := .carveOut
  provision := Uksi_2005_1529.art48_8
  sha256 := "afb030d20435120e901321ba1148968780b055aed53ad2266ba916500d9a74af"
  quote := "provided in each case that it is an investment under the terms of which the investor cannot incur a liability or obligation to pay or contribute more than he commits by way of investment."
  interpretation := "\"Relates only to\" investments within paragraph (8), including the proviso on liability, is one input fact; the kinds in 48(8)(a)-(g) (unlisted company shares, debt, alternative finance bonds, warrants and certificates, funds, options, futures and contracts for differences over them) are not enumerated as facts."
  alternatives := [
    { reading := "An enum fact for the investment kind, with the proviso as a separate fact."
      rejectedBecause := "\"Relates only to one or more investments\" is a property of the whole communication, which may relate to several investments; a single kind would not capture it." }]
  effect := "Fact 12 (`onlyListedInvestments`; the name means: only investments listed in paragraph (8))."
  affects := [``onlyListedInvestments, ``art48, ``art50A]

@[observation] def obsCertifiedStatus : Observation where
  id := "uk.fpo.art50.actual-status"
  kind := .scope
  provision := Uksi_2005_1529.art50_2_a
  sha256 := "e30c50d2c3b35ed4f6e12c5b19bcc2972d71f07044c865606a1ba238a2822886"
  quote := "is made to a certified sophisticated investor;"
  interpretation := "Unlike arts 48 and 50A, art 50 requires that the recipient actually is a certified sophisticated investor: a current certificate (50(1)(a), 50(4)) and a statement signed within twelve months (50(1)(b)). Each is a fact; there is no belief fact."
  alternatives := [
    { reading := "Accept a reasonable belief that the recipient is certified, as in arts 48 and 50A."
      rejectedBecause := "50(2)(a) has no belief wording." }]
  effect := "`art50` requires facts 18, 19 and 20 to be true."
  affects := [``holdsCertificate, ``certificateCurrent, ``signedStatement50, ``art50]

@[observation] def obsCertificateCurrent : Observation where
  id := "uk.fpo.art50.certificate-current"
  kind := .temporal
  provision := Uksi_2005_1529.art50_4
  sha256 := "6f5039fbecac2c0fad8f19d2bad811590232c4f5baeef8a0cd9d0ab1c0030d5e"
  quote := "a certificate is current if it is signed and dated not more than three years before the date on which the communication is made."
  interpretation := "Whether the certificate is current is one input fact, computed by the consumer from the certificate date and the communication date by calendar years. The model has no date arithmetic for it."
  alternatives := [
    { reading := "An integer fact for the certificate's age in days, compared with 1095."
      rejectedBecause := "\"Three years\" is calendar years; a fixed day count would be wrong across a leap day." }]
  effect := "Fact 19."
  affects := [``certificateCurrent, ``art50]

@[observation] def obsStatementDefect : Observation where
  id := "uk.fpo.art50.statement-defects"
  kind := .carveOut
  provision := Uksi_2005_1529.art50_1A
  sha256 := "5872c9ed4dd839fc69902d53ac9f3d220e1714bd79be55859277c0bb5c3bb622"
  quote := "is not affected by a defect in the wording of the statement, provided that the defect does not alter the statement's meaning."
  interpretation := "A statement with a wording defect that does not alter its meaning still counts (50(1A); likewise 48(3) and 50A(2) for form and wording). The tolerance is folded into the statement facts: `signedStatement50` is true for such a statement."
  effect := "No separate defect fact."
  affects := [``signedStatement50, ``believesHighNetWorth, ``believesSelfCertified]

@[observation] def obsCertifierDealing : Observation where
  id := "uk.fpo.art50.no-dealing-with-certifier"
  kind := .carveOut
  provision := Uksi_2005_1529.art50_2_b
  sha256 := "4021295701aace29b39011dedbe8b381dd287c04415ba6852b7c18a2a331f125"
  quote := "does not invite or induce the recipient to engage in investment activity with the person who has signed the certificate"
  interpretation := "The exemption is lost if the communication invites dealing with the authorised person who signed the certificate. Encoded as the fact `invitesDealingWithCertifier` being known false."
  effect := "`art50` requires fact 21 to be false; unknown leaves the exemption unknown."
  affects := [``invitesDealingWithCertifier, ``art50]

@[observation] def obsIndications : Observation where
  id := "uk.fpo.indications"
  kind := .scope
  provision := Uksi_2005_1529.art50_3_c
  sha256 := "46c3927085b14ea10b938cbbdc9001b532461464c18321c9f79a52540d3e4972"
  quote := "that the content of the communication has not been approved by an authorised person"
  interpretation := "The indications required by 48(7), 50(3) and 50A(7) are each one fact (all limbs present). The model does not check their wording; whether a given text gives each indication is decided outside the model. The exemption words inside them (\"exempt from the general restriction\", \"unless this exemption or any other exemption applies\") are part of what the indication must say, not exceptions the model must apply."
  effect := "Facts 17, 23 and 25."
  affects := [``indicationHighNetWorth, ``indicationCertified, ``indicationSelfCertified]

@[observation] def obsPlugIn : Observation where
  id := "uk.fpo.plugs-into-s21-5"
  kind := .crossReference
  provision := Uksi_2005_1529.art48_1
  sha256 := "aa14d823d25b4a8d8d66999fde95b89b321dc507e7a160f147a945b671aa5b53"
  quote := "the financial promotion restriction does not apply to any communication which—"
  interpretation := "Each article is an exemption from the s21(1) restriction, made under s21(5). They are added as exceptions to the s21 rule; the s21 input `treasuryOrderExemption` is kept for every other FPO exemption. The articles are sufficient for that input, never necessary: when none applies, the input stays as given, so an unknown input still escalates."
  alternatives := [
    { reading := "Set `treasuryOrderExemption` to false when none of the three articles applies."
      rejectedBecause := "The Order has many other exemptions; concluding that none applies from these three would fail open." }]
  effect := "`pack` = s21 rule with three more exceptions; `withFpo` supplies the s21 input."
  affects := [``restriction, ``withFpo]

@[observation] def obsArt50Chapeau : Observation where
  id := "uk.fpo.art50.exemption"
  kind := .carveOut
  provision := Uksi_2005_1529.art50_2
  sha256 := "c1ef6b7bd8d42798ba20b38e92f65c584e5fe7aaf66f2de67d64e4753d1f87aa"
  quote := "If the requirements of paragraph (3) are met, the financial promotion restriction does not apply to any communication which—"
  interpretation := "Art 50(2) is an exemption from s21(1) whose limbs (a)-(c) are cumulative, on condition of the indication in 50(3). Each limb is a conjunct of `art50`: (a) through the certificate and statement facts, (b) as `invitesDealingWithCertifier` false, (c) as `onlyCertifiedDescription`."
  effect := "Exception `certifiedSophisticated` = `art50`."
  affects := [``art50, ``certifiedSophisticated, ``onlyCertifiedDescription]

@[observation] def obsArt50AChapeau : Observation where
  id := "uk.fpo.art50A.exemption"
  kind := .carveOut
  provision := Uksi_2005_1529.art_50A_3
  sha256 := "aa14d823d25b4a8d8d66999fde95b89b321dc507e7a160f147a945b671aa5b53"
  quote := "If the requirements of paragraphs (4) and (7) are met, the financial promotion restriction does not apply to any communication which—"
  interpretation := "Art 50A(3) is an exemption from s21(1) whose limbs (a) (reasonable belief that the recipient is a self-certified sophisticated investor) and (b) (only investments within 50A(8)) are cumulative, on condition of the warning of 50A(4) and the indication of 50A(7). Each is a conjunct of `art50A`; the belief is read as in `uk.fpo.art48.reasonable-belief`."
  effect := "Exception `selfCertifiedSophisticated` = `art50A`."
  affects := [``art50A, ``selfCertifiedSophisticated, ``believesSelfCertified]

@[observation] def obsArt50AProviso : Observation where
  id := "uk.fpo.art50A.qualifying-investments"
  kind := .carveOut
  provision := Uksi_2005_1529.art_50A_8
  sha256 := "afb030d20435120e901321ba1148968780b055aed53ad2266ba916500d9a74af"
  quote := "provided in each case that it is an investment under the terms of which the investor cannot incur a liability or obligation to pay or contribute more than he commits by way of investment."
  interpretation := "The proviso to 50A(8), identical to that of 48(8), limits the qualifying investments to those where the investor's liability is limited to the amount committed. It is folded into the shared fact `onlyListedInvestments` (see `uk.fpo.art48.qualifying-investments`)."
  effect := "Fact 12."
  affects := [``onlyListedInvestments, ``art50A]

@[observation] def obsArt48Defects : Observation where
  id := "uk.fpo.art48.statement-defects"
  kind := .carveOut
  provision := Uksi_2005_1529.art48_3
  sha256 := "29450a583af62cd234eb2c6a67a9c72434d7d6ae6701a9715d2df35ce6df3f44"
  quote := "provided that the defect does not alter the statement's meaning and that the words shown in bold type in Part I of Schedule 5 are so shown in the statement"
  interpretation := "A high net worth statement with a defect of form or wording still counts if the defect does not alter its meaning and the bold words are shown in bold (48(3); 50A(2) is the same for Part II). The tolerance and its proviso are folded into the belief fact, which already rests on the statement."
  effect := "No separate defect fact."
  affects := [``believesHighNetWorth]

@[observation] def obsBusinessDay : Observation where
  id := "uk.fpo.art48.business-day"
  kind := .scope
  provision := Uksi_2005_1529.art48_9
  sha256 := "f75b61680bdecd6388cb8231c32d676e5c8e562100e9f060fb8544b09975742f"
  quote := "except a Saturday, a Sunday, Christmas Day, Good Friday or a day which is a bank holiday"
  interpretation := "The days excluded from \"business day\" (48(9), 50A(9)) are applied by the consumer when computing whether the written warning was sent within two business days. The model has no calendar."
  effect := "Fact `writtenWarningSent` (16)."
  affects := [``writtenWarningSent]

@[observation] def obsIndicationWords : Observation where
  id := "uk.fpo.art48.indication-words"
  kind := .scope
  provision := Uksi_2005_1529.art48_7
  sha256 := "fd58eb4f7bbb22c8c063b80c07ae3278b8a8d918caecb8875302b283b16243b2"
  quote := "the communication is accompanied by an indication—"
  interpretation := "48(7)(a) requires the communication to say that it is exempt from s21 on the ground that it is made to a high net worth individual. The exemption words are the content of that indication, not an exception the model must apply; the indication is the fact `indicationHighNetWorth` (see `uk.fpo.indications`)."
  effect := "Fact 17."
  affects := [``indicationHighNetWorth]

/-- All observations of this module, in reading order. -/
def observations : List Observation := [
  obsPlugIn, obsNonRealTime, obsReasonableBelief, obsOmittedWord, obsStatementConditions,
  obsInvestmentsOnly, obsWarningRoute, obsSharedWarning, obsScheduleTypo, obsIndications,
  obsCertifiedStatus, obsCertificateCurrent, obsStatementDefect, obsCertifierDealing,
  obsArt50Chapeau, obsArt50AChapeau, obsArt50AProviso, obsArt48Defects, obsBusinessDay,
  obsIndicationWords]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned allCitations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly allCitations (restriction.cites ++ restriction.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-- The warning terms, presentation rules and qualifying investments of arts 48 and 50A are the
same text (by hash), except 50A(8)(b). If they ever diverge, this fails and the shared facts
must be split. -/
theorem shared_text :
    Uksi_2005_1529.art48_5.sha256 = Uksi_2005_1529.art_50A_5.sha256 ∧
    Uksi_2005_1529.art48_6.sha256 = Uksi_2005_1529.art_50A_6.sha256 ∧
    Uksi_2005_1529.art48_8.sha256 = Uksi_2005_1529.art_50A_8.sha256 ∧
    Uksi_2005_1529.art48_1_c.sha256 = Uksi_2005_1529.art_50A_3_b.sha256 ∧
    Uksi_2005_1529.art48_8_b.sha256 ≠ Uksi_2005_1529.art_50A_8_b.sha256 := by
  decide

/-! ## Semantic theorems -/

theorem anyExc_yes_of_fpo {ρ : Env} (h : fpoExempt ρ) :
    anyExc ρ restriction.exceptions = .yes := by
  rw [anyExc_eq_yes_iff]
  rcases h with h | h | h
  · exact ⟨highNetWorth, by simp [restriction], by simpa [highNetWorth, Exception.value] using h⟩
  · exact ⟨certifiedSophisticated, by simp [restriction],
      by simpa [certifiedSophisticated, Exception.value] using h⟩
  · exact ⟨selfCertifiedSophisticated, by simp [restriction],
      by simpa [selfCertifiedSophisticated, Exception.value] using h⟩

theorem compliant_of_anyExc {ρ : Env} (h : anyExc ρ restriction.exceptions = .yes) :
    restriction.fires ρ = .no ∧ pack.verdict ρ = .compliant := by
  have hf : restriction.fires ρ = .no := by
    unfold Rule.fires
    rw [h]
    cases Tri.and (eval ρ restriction.applies) (eval ρ restriction.violated) <;> rfl
  refine ⟨hf, (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩⟩
  intro r hr
  simp only [pack, List.mem_singleton] at hr
  subst hr
  exact ⟨hf, by simp [Pack.blocks, pack]⟩

/-- **An FPO-exempt communication never violates.** If art 48, 50 or 50A is known to apply, the
s21 restriction does not fire and the verdict is `compliant`, whatever else is unknown. -/
theorem fpo_exempt_never_violates (ρ : Env) (h : fpoExempt ρ) :
    restriction.fires ρ = .no ∧ pack.verdict ρ = .compliant :=
  compliant_of_anyExc (anyExc_yes_of_fpo h)

/-- The s21 exemption routes still work in the combined pack. -/
theorem s21_exempt_never_violates (ρ : Env) (h : Lexcore.UK.FSMA.S21.exempt ρ) :
    restriction.fires ρ = .no ∧ pack.verdict ρ = .compliant := by
  apply compliant_of_anyExc
  have := Lexcore.UK.FSMA.S21.anyExc_yes_of_exempt h
  rw [anyExc_eq_yes_iff] at this ⊢
  obtain ⟨e, he, hy⟩ := this
  exact ⟨e, by simp only [restriction, List.mem_append]; exact Or.inl he, hy⟩

/-- **The articles supply the s21 input.** If one of them is known to apply, the s21 module
itself answers `compliant` once its input `treasuryOrderExemption` is set from them. -/
theorem fpo_supplies_s21_input (ρ : Env) (h : fpoExempt ρ) :
    Lexcore.UK.FSMA.S21.pack.verdict (withFpo ρ) = .compliant := by
  apply (Lexcore.UK.FSMA.S21.exempt_never_violates (withFpo ρ) _).2
  refine Or.inr ?_
  simp only [withFpo, Lexcore.UK.FSMA.S21.treasuryOrderExemption, true_and]
  split
  · rfl
  · exact absurd h ‹_›

/-- `withFpo` only adds knowledge: it refines the input, so it never turns a definite s21
answer into a different one (`compliant_refine`). -/
theorem withFpo_refines (ρ : Env) (h9 : ρ.bool Lexcore.UK.FSMA.S21.treasuryOrderExemption ≠
    some false) : (withFpo ρ).Refines ρ := by
  refine ⟨?_, fun _ _ h => h, fun _ _ h => h, fun _ _ h _ => h⟩
  intro f b hb
  simp only [withFpo]
  split
  · rename_i hc
    obtain ⟨rfl, -⟩ := hc
    cases b
    · exact absurd hb h9
    · rfl
  · exact hb

/-- Anything the s21 module alone calls `compliant`, the combined pack calls `compliant`. -/
theorem s21_compliant_stays_compliant (ρ : Env)
    (h : Lexcore.UK.FSMA.S21.pack.verdict ρ = .compliant) : pack.verdict ρ = .compliant := by
  have hb := Lexcore.UK.FSMA.S21.compliant_has_known_basis ρ h
  have hf := compliant_all_rules_no _ ρ h Lexcore.UK.FSMA.S21.restriction
    (by simp [Lexcore.UK.FSMA.S21.pack])
  have hf' : restriction.fires ρ = .no := by
    unfold Rule.fires at hf ⊢
    rcases Tri.and_eq_no.1 hf with hav | hx
    · exact Tri.and_eq_no.2 (Or.inl hav)
    · refine Tri.and_eq_no.2 (Or.inr ?_)
      have hx := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
      obtain ⟨e, he, hy⟩ := hx
      have : anyExc ρ restriction.exceptions = .yes :=
        anyExc_eq_yes_iff.2 ⟨e, by simp only [restriction, List.mem_append]; exact Or.inl he, hy⟩
      rw [this]; rfl
  clear hb
  refine (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩
  intro r hr
  simp only [pack, List.mem_singleton] at hr
  subst hr
  exact ⟨hf', by simp [Pack.blocks, pack]⟩

/-- What can make the combined pack answer `compliant`, each *known*: an s21 basis, or one of the
three articles known to apply. -/
def knownBasis (ρ : Env) : Prop :=
  Lexcore.UK.FSMA.S21.knownBasis ρ ∨ fpoExempt ρ

/-- **Fail closed.** `compliant` only ever rests on known facts that the text makes decisive. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h restriction (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · -- applies or violated is known false: the s21 basis, via the s21 rule (same conditions).
    refine Or.inl ?_
    have hs : Lexcore.UK.FSMA.S21.restriction.fires ρ = .no := by
      unfold Rule.fires
      exact Tri.and_eq_no.2 (Or.inl hav)
    have hc : Lexcore.UK.FSMA.S21.pack.verdict ρ = .compliant := by
      refine (verdict_compliant_iff _ ρ).2 ⟨rfl, ?_⟩
      intro r hr
      simp only [Lexcore.UK.FSMA.S21.pack, List.mem_singleton] at hr
      subst hr
      exact ⟨hs, by simp [Pack.blocks, Lexcore.UK.FSMA.S21.pack]⟩
    exact Lexcore.UK.FSMA.S21.compliant_has_known_basis ρ hc
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    simp only [restriction, List.mem_append, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with he | rfl | rfl | rfl
    · refine Or.inl ?_
      have hs : Lexcore.UK.FSMA.S21.restriction.fires ρ = .no := by
        unfold Rule.fires
        refine Tri.and_eq_no.2 (Or.inr ?_)
        rw [anyExc_eq_yes_iff.2 ⟨e, he, hy⟩]; rfl
      have hc : Lexcore.UK.FSMA.S21.pack.verdict ρ = .compliant := by
        refine (verdict_compliant_iff _ ρ).2 ⟨rfl, ?_⟩
        intro r hr
        simp only [Lexcore.UK.FSMA.S21.pack, List.mem_singleton] at hr
        subst hr
        exact ⟨hs, by simp [Pack.blocks, Lexcore.UK.FSMA.S21.pack]⟩
      exact Lexcore.UK.FSMA.S21.compliant_has_known_basis ρ hc
    · exact Or.inr (Or.inl (by simpa [highNetWorth, Exception.value] using hy))
    · exact Or.inr (Or.inr (Or.inl (by simpa [certifiedSophisticated, Exception.value] using hy)))
    · exact Or.inr (Or.inr (Or.inr (by simpa [selfCertifiedSophisticated, Exception.value] using hy)))

/-- With nothing known, the combined pack escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-- **Art 50(2)(b).** A communication that invites dealing with the certifying authorised person
is never exempt under art 50, whatever else is known. -/
theorem certifier_dealing_defeats_art50 (ρ : Env) (h : ρ.bool invitesDealingWithCertifier = some true) :
    eval ρ art50 = .no := by
  change evalAll ρ _ = .no
  simp only [evalAll, Tri.and_eq_no]
  right; right; right; left
  exact eval_fails_no.2 h

/-- **Art 48(4).** Without the accompanying warning, the oral-and-written route is open only
where the accompanying warning is not reasonably practicable. -/
theorem warning_needs_impracticability (ρ : Env) (h1 : ρ.bool warningAccompanies = some false)
    (h2 : ρ.bool warningImpracticable = some false) : eval ρ warningRequirement = .no := by
  change evalAny ρ _ = .no
  simp only [evalAny, Tri.or_eq_no, eval_holds_no.2 h1, true_and]
  constructor
  · change evalAll ρ _ = .no
    simp only [evalAll, Tri.and_eq_no, eval_holds_no.2 h2, true_or]
  · trivial

/-- **Art 48(1)(a).** An unsolicited real time communication is never exempt under art 48, but
may still be under art 50A, which has no such condition. -/
theorem unsolicited_real_time_not_art48 (ρ : Env) (h : ρ.bool nonRealTimeOrSolicited = some false) :
    eval ρ art48 = .no := by
  change evalAll ρ _ = .no
  simp only [evalAll, Tri.and_eq_no, eval_holds_no.2 h, true_or]

/-! ## Worked examples (the model is not vacuous) -/

/-- An unauthorised UK firm sends an unapproved promotion of unlisted shares (non-real time) to a
believed high net worth individual, with the warning and the indication. The s21 input is not
supplied. -/
def exHighNetWorth : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, false),
    (7, false), (10, true), (11, true), (12, true), (13, true), (17, true)] [] []

/-- The same, but the indication of 48(7) is missing and nothing else is known about
exemptions. -/
def exNoIndication : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, false),
    (7, false), (10, true), (11, true), (12, true), (13, true), (17, false)] [] []

/-- A real time, unsolicited call to a believed self-certified sophisticated investor about
unlisted shares; the accompanying warning was impracticable, the oral warning was given and the
written one sent; the indication was given. -/
def exSelfCertifiedCall : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, false),
    (7, false), (10, false), (12, true), (13, false), (14, true), (15, true), (16, true),
    (24, true), (25, true)] [] []

/-- A promotion to a certified sophisticated investor that invites dealing with the certifier,
no other exemption known, and the s21 input known false: `violation`. -/
def exCertifierDealing : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, false),
    (7, false), (9, false), (10, false), (11, false), (13, false), (14, false), (18, true),
    (19, true), (20, true), (21, true), (22, true), (23, true), (24, false)] [] []

theorem exHighNetWorth_compliant : pack.verdict exHighNetWorth = .compliant := by decide
theorem exHighNetWorth_s21_alone_escalates :
    Lexcore.UK.FSMA.S21.pack.verdict exHighNetWorth = .escalate := by decide
theorem exNoIndication_escalate : pack.verdict exNoIndication = .escalate := by decide
theorem exSelfCertifiedCall_compliant : pack.verdict exSelfCertifiedCall = .compliant := by decide
theorem exCertifierDealing_violation : pack.verdict exCertifierDealing = .violation := by decide

end Lexcore.UK.FPO.Investors

import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Hkel.Cap571_s114_en
import Lexcore.Corpus.Hkel.Cap571_s114_zh

/-!
# Hong Kong: Securities and Futures Ordinance (Cap. 571), section 114

Restriction on carrying on business in regulated activities, etc.

Sources: `corpus/hkel/en-cap571-section-114.jsonl` and `corpus/hkel/zh-Hant-cap571-section-114.jsonl`
(Department of Justice, Hong Kong e-Legislation, via DATA.GOV.HK; version of 2026-11-16;
DATA.GOV.HK Terms and Conditions of Use; not a verified copy). The English and Chinese texts are
equally authentic and both are pinned; the rules cite the English text, and observations record
the reading of the Chinese.

## What is formalised

* **The business restriction**, s114(1): no person shall carry on a business in a regulated
  activity, or hold himself out as doing so; disapplied by s114(2) for corporations licensed
  under s116 or s117, authorized financial institutions registered under s119 and persons
  authorized under s95(2), each for the regulated activity concerned; and the Type 8 carve-outs
  of s114(5) and (6) as one input.
* **The function restriction**, s114(3): no person shall perform a regulated function in relation
  to a regulated activity carried on as a business, or hold himself out as doing so; disapplied
  by s114(4) for licensed representatives, relevant individuals of registered institutions and
  employees of persons authorized under s95(2).

Not formalised: what a "regulated activity" is (Schedule 5), the meaning of carrying on a
business and holding out, the evidential presumption of s114(7), and the offences of s114(8)
and (9).

## Theorems

* `exempt1_never_violates`, `exempt3_never_violates`: a known exemption means the restriction does
  not fire.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`, `citations_authoritative`.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.HK.SFO.S114

open Lexcore
open Lexcore.Corpus.Hkel

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Cap571_s114_en.s114_1 "523a87cc818f9568da082f2c6d8aba672d82f13ac41cb4b2403d0499d9d04917",
  pin Cap571_s114_en.s114_1_a "af15d128eb012b9ab2982dc4cbec5face87a714aee651da9c69d267ef3a2e95d",
  pin Cap571_s114_en.s114_1_b "7dffb27940898f73aaa66aac69c0768d9b35014e56335683e36476a03275d924",
  pin Cap571_s114_en.s114_2 "1c7174199f9203d257af7f0069c3c9404c1b466f26502058035143d6c11cdb06",
  pin Cap571_s114_en.s114_2_a "e5642b242c28fd55edef163a0009d0836530af7ceb35f277ecec0b1527698cdd",
  pin Cap571_s114_en.s114_2_b "ded7decc6f4819530d9eeae0b4bca44eff18b0b87655b6350efb1d8a39a651fd",
  pin Cap571_s114_en.s114_2_c "f0f844929032f7c88fad5e514a5a278df4228cffdbe209f4808d9b0642853d61",
  pin Cap571_s114_en.s114_3 "919195b338c0846f3dbed3b92c9cf6b6d7c27650eda1588273b416dace8e1def",
  pin Cap571_s114_en.s114_3_a "4f3290507404e71a1bfcba3e13b0f6598630c8501e9edec07083d711ee418bdd",
  pin Cap571_s114_en.s114_3_b "a3534cc03985ab4571b95da0cca905f5ac3c2cb41bfc6c5cda84f81bd28b32d5",
  pin Cap571_s114_en.s114_4 "03a910baa76aec5cd6dc123f07168bb39de9310beb23d74761e4ca05cc4fce0f",
  pin Cap571_s114_en.s114_4_a "1a14fda10e69c8743aa7478f0055ab55aa16e2772fc80aba9e2ba244490626da",
  pin Cap571_s114_en.s114_4_b "cd79f32f922a863d1caaf19509606751e64c1313341c2173ec8fa2932833065d",
  pin Cap571_s114_en.s114_4_b_i "7a500d67689b4ebb0dfef8ec1a297f900a02ced3b80141c7de62e74e03ec92b8",
  pin Cap571_s114_en.s114_4_b_ii "b19b80ea8c9c8203b6ce7d780281ccb1570cb9e6c41a215b463794963a1bcbc3",
  pin Cap571_s114_en.s114_4_c "62447b83f073c65a8f951aa78edbb8e4496d90b36585400c30fd13ecae8bb1c8",
  pin Cap571_s114_en.s114_5 "2f6eedfa23253e7b267b02b9327c7a9d9e370881af7561bd38fc615ff4c574da",
  pin Cap571_s114_en.s114_6 "4ae76be1e65b8f328a0b0588bc7e63dd5d9a12d62044968c690c603a18edb4d1",
  pin Cap571_s114_en.s114_7 "f65d1c7d7cc79465dae744cb922c9e253d82e5d5c0cdb8d60a3c8f7a903350f4",
  pin Cap571_s114_en.s114_8 "3f99f8e8cedab2ac9a4ef182d0decb1ed7b0a2beec4e75bd781aadb7acfe2b2a",
  pin Cap571_s114_zh.s114_1 "eb4bfa481c05fa83d5e32e864f3ff2ee4993a21971f91b166e3d3f7a7f32c597",
  pin Cap571_s114_zh.s114_4 "30addbb88b3695a46e93a18a1966780203fa787138956ff40beaa7f98a78cb93"
]

/-! ## Facts

About one person and one regulated activity. Every fact is three-valued and has no default. -/

/-- The activity is a regulated activity (one of the types in Schedule 5). -/
def regulatedActivity : Nat := 0
/-- s114(1)(a): the person carries on a business in the regulated activity. -/
def carriesOnBusiness : Nat := 1
/-- s114(1)(b): the person holds himself out as carrying on such a business. -/
def holdsOutBusiness : Nat := 2
/-- s114(2)(a): a corporation licensed under s116 or s117 for the regulated activity. -/
def licensedCorporation : Nat := 3
/-- s114(2)(b): an authorized financial institution registered under s119 for it. -/
def registeredInstitution : Nat := 4
/-- s114(2)(c): a person authorized under s95(2) for it. -/
def authorised95 : Nat := 5
/-- s114(5)/(6): the only reason the person would contravene s114(1) in relation to Type 8 regulated
activity is conduct s114(5) or (6) covers. -/
def type8CarveOut : Nat := 6
/-- s114(3): the regulated activity is carried on as a business (by anyone). -/
def carriedOnAsBusiness : Nat := 7
/-- s114(3)(a): the person performs a regulated function in relation to it. -/
def performsFunction : Nat := 8
/-- s114(3)(b): the person holds himself out as performing such function. -/
def holdsOutFunction : Nat := 9
/-- s114(4)(a): a licensed representative carrying on for his principal a regulated activity for
which the representative is licensed. -/
def licensedRepresentative : Nat := 10
/-- s114(4)(b)(i): an individual carrying on for a registered institution a regulated activity
for which it is registered. -/
def actsForRegisteredInstitution : Nat := 11
/-- s114(4)(b)(ii): whose name is entered in the Monetary Authority's register as engaged by the
registered institution in respect of that activity. -/
def onHkmaRegister : Nat := 12
/-- s114(4)(c): an employee of a person authorized under s95(2), performing a regulated function
in relation to the activity for which that person is authorized. -/
def employeeOf95 : Nat := 13

def facts : List FactDecl := [
  ⟨"activity.is_regulated_activity", .bool⟩, ⟨"person.carries_on_business_in_ra", .bool⟩,
  ⟨"person.holds_out_business_in_ra", .bool⟩, ⟨"person.licensed_corporation_s116_117", .bool⟩,
  ⟨"person.registered_institution_s119", .bool⟩, ⟨"person.authorized_s95_2", .bool⟩,
  ⟨"person.type8_carve_out_s114_5_6", .bool⟩, ⟨"activity.carried_on_as_business", .bool⟩,
  ⟨"person.performs_regulated_function", .bool⟩, ⟨"person.holds_out_regulated_function", .bool⟩,
  ⟨"person.licensed_representative_for_principal", .bool⟩,
  ⟨"person.acts_for_registered_institution", .bool⟩, ⟨"person.on_hkma_register_s20", .bool⟩,
  ⟨"person.employee_of_s95_2_person", .bool⟩]

def holds (f : Nat) : Cond := .bool f true

/-! ## The two restrictions -/

def licensedCorp : Exception where
  id := "s114-2-a-licensed-corporation"
  status := .encoded
  «when» := some (holds licensedCorporation)
  cites := [Cap571_s114_en.s114_2.id, Cap571_s114_en.s114_2_a.id]

def registeredAI : Exception where
  id := "s114-2-b-registered-institution"
  status := .encoded
  «when» := some (holds registeredInstitution)
  cites := [Cap571_s114_en.s114_2.id, Cap571_s114_en.s114_2_b.id]

def authorisedPerson : Exception where
  id := "s114-2-c-authorized-s95-2"
  status := .encoded
  «when» := some (holds authorised95)
  cites := [Cap571_s114_en.s114_2.id, Cap571_s114_en.s114_2_c.id]

def type8 : Exception where
  id := "s114-5-6-type-8"
  status := .encoded
  «when» := some (holds type8CarveOut)
  cites := [Cap571_s114_en.s114_5.id, Cap571_s114_en.s114_6.id]

/-- s114(1) with s114(2), (5) and (6). -/
def businessRestriction : Rule where
  id := "hk.sfo.s114.1"
  title := "Restriction on carrying on business in regulated activities"
  cites := [Cap571_s114_en.s114_1.id, Cap571_s114_en.s114_1_a.id, Cap571_s114_en.s114_1_b.id]
  status := .draft
  applies := holds regulatedActivity
  violated := .any [holds carriesOnBusiness, holds holdsOutBusiness]
  exceptions := [licensedCorp, registeredAI, authorisedPerson, type8]

def licensedRep : Exception where
  id := "s114-4-a-licensed-representative"
  status := .encoded
  «when» := some (holds licensedRepresentative)
  cites := [Cap571_s114_en.s114_4.id, Cap571_s114_en.s114_4_a.id]

def relevantIndividual : Exception where
  id := "s114-4-b-relevant-individual"
  status := .encoded
  «when» := some (.all [holds actsForRegisteredInstitution, holds onHkmaRegister])
  cites := [Cap571_s114_en.s114_4.id, Cap571_s114_en.s114_4_b.id,
    Cap571_s114_en.s114_4_b_i.id, Cap571_s114_en.s114_4_b_ii.id]

def employee95 : Exception where
  id := "s114-4-c-employee-of-s95-2-person"
  status := .encoded
  «when» := some (holds employeeOf95)
  cites := [Cap571_s114_en.s114_4.id, Cap571_s114_en.s114_4_c.id]

/-- s114(3) with s114(4). -/
def functionRestriction : Rule where
  id := "hk.sfo.s114.3"
  title := "Restriction on performing regulated functions"
  cites := [Cap571_s114_en.s114_3.id, Cap571_s114_en.s114_3_a.id, Cap571_s114_en.s114_3_b.id]
  status := .draft
  applies := .all [holds regulatedActivity, holds carriedOnAsBusiness]
  violated := .any [holds performsFunction, holds holdsOutFunction]
  exceptions := [licensedRep, relevantIndividual, employee95]

def pack : Pack where
  id := "hk-sfo-s114"
  facts := facts
  requireApproved := false
  rules := [businessRestriction, functionRestriction]

/-- A route out of s114(1) is known. -/
def exempt1 (ρ : Env) : Prop :=
  ρ.bool licensedCorporation = some true ∨ ρ.bool registeredInstitution = some true ∨
    ρ.bool authorised95 = some true ∨ ρ.bool type8CarveOut = some true

/-- A route out of s114(3) is known. -/
def exempt3 (ρ : Env) : Prop :=
  ρ.bool licensedRepresentative = some true ∨
    (ρ.bool actsForRegisteredInstitution = some true ∧ ρ.bool onHkmaRegister = some true) ∨
    ρ.bool employeeOf95 = some true

/-! ## Observations -/

@[observation] def obsRegulatedActivity : Observation where
  id := "hk.sfo.s114.regulated-activity"
  kind := .definitionDependency
  provision := Cap571_s114_en.s114_1_a
  sha256 := "af15d128eb012b9ab2982dc4cbec5face87a714aee651da9c69d267ef3a2e95d"
  quote := "carry on a business in a regulated activity; or"
  interpretation := "\"Regulated activity\" is a defined term (the types listed in Schedule 5 to the Ordinance), which is not pinned. The model is evaluated for one regulated activity at a time, and whether the activity is one is the input fact `regulatedActivity`; the exemptions are read \"for the regulated activity\" concerned."
  alternatives := [
    { reading := "Evaluate all of a person's activities at once."
      rejectedBecause := "s114(2) exempts a person \"for the regulated activity\" it is licensed, registered or authorized for; the answer differs activity by activity." }]
  effect := "Fact `regulatedActivity` (index 0) in both rules' `applies`."
  affects := [``regulatedActivity, ``businessRestriction, ``functionRestriction]

@[observation] def obsBusinessAndHoldingOut : Observation where
  id := "hk.sfo.s114.business-and-holding-out"
  kind := .ambiguity
  provision := Cap571_s114_en.s114_1_b
  sha256 := "7dffb27940898f73aaa66aac69c0768d9b35014e56335683e36476a03275d924"
  quote := "hold himself out as carrying on a business in a regulated activity."
  interpretation := "Carrying on a business (s114(1)(a)) and holding oneself out as doing so (s114(1)(b)) are alternative prohibited acts, each an input fact; the model has no test for either."
  alternatives := [
    { reading := "Treat holding out as evidence of carrying on business rather than a separate act."
      rejectedBecause := "The text lists them as separate limbs joined by \"or\": holding out is prohibited even with no business carried on." }]
  effect := "`businessRestriction.violated` is `carriesOnBusiness` or `holdsOutBusiness`."
  affects := [``carriesOnBusiness, ``holdsOutBusiness, ``businessRestriction]

@[observation] def obsSubjectTo : Observation where
  id := "hk.sfo.s114.subject-to-2-5-6"
  kind := .carveOut
  provision := Cap571_s114_en.s114_1
  sha256 := "523a87cc818f9568da082f2c6d8aba672d82f13ac41cb4b2403d0499d9d04917"
  quote := "Subject to subsections (2), (5) and (6), no person shall—"
  interpretation := "The proviso names every carve-out from s114(1): s114(2) (three exempt classes, encoded separately) and s114(5)/(6) (Type 8, one input)."
  effect := "Exceptions `licensedCorp`, `registeredAI`, `authorisedPerson`, `type8` of `businessRestriction`."
  affects := [``businessRestriction]

@[observation] def obsExempt2 : Observation where
  id := "hk.sfo.s114.2-exempt-classes"
  kind := .carveOut
  provision := Cap571_s114_en.s114_2
  sha256 := "1c7174199f9203d257af7f0069c3c9404c1b466f26502058035143d6c11cdb06"
  quote := "Subsection (1) shall not apply to—"
  interpretation := "Each class of s114(2) is an encoded exception whose condition is one input fact: licensed under s116 or s117 ((a)), registered under s119 ((b)), authorized under s95(2) ((c)), each for the regulated activity in question. The licensing provisions themselves are not formalised."
  effect := "Exceptions `licensedCorp`, `registeredAI`, `authorisedPerson`; any one known true stops s114(1) firing (`exempt1_never_violates`)."
  affects := [``licensedCorp, ``registeredAI, ``authorisedPerson, ``licensedCorporation,
    ``registeredInstitution, ``authorised95]

@[observation] def obsLicensing : Observation where
  id := "hk.sfo.s114.2-a-licensing-cross-reference"
  kind := .crossReference
  provision := Cap571_s114_en.s114_2_a
  sha256 := "e5642b242c28fd55edef163a0009d0836530af7ceb35f277ecec0b1527698cdd"
  quote := "a corporation licensed under section 116 or 117 for the regulated activity;"
  interpretation := "Whether a licence under s116 or s117 covers the activity is decided under those sections (and the SFC's register), not here; it is the input fact `licensedCorporation`."
  effect := "Fact `licensedCorporation` (index 3)."
  affects := [``licensedCorporation]

@[observation] def obsType8 : Observation where
  id := "hk.sfo.s114.5-6-type-8"
  kind := .carveOut
  provision := Cap571_s114_en.s114_6
  sha256 := "4ae76be1e65b8f328a0b0588bc7e63dd5d9a12d62044968c690c603a18edb4d1"
  quote := "A person shall not be regarded as contravening subsection (1) in relation to Type 8 regulated activity by reason only of providing financial accommodation if he reasonably believes"
  interpretation := "s114(5) (activities in Part 3 of Schedule 5) and s114(6) (financial accommodation with a reasonable belief about its use) are one input fact, `type8CarveOut`: the only reason the person would contravene s114(1) for Type 8 regulated activity is conduct those subsections cover. The reasonable belief is an input, and the presumption of s114(7) is not modelled."
  alternatives := [
    { reading := "Encode the reasonable-belief test of s114(6) as separate facts (financial accommodation provided; belief held; belief reasonable)."
      rejectedBecause := "\"By reason only of\" makes the carve-out depend on the absence of any other ground of contravention, which the model cannot see; folding it into one fact keeps that judgement explicit and outside the model." }]
  effect := "Exception `type8` of `businessRestriction`."
  affects := [``type8CarveOut, ``type8]

@[observation] def obsType8Part3 : Observation where
  id := "hk.sfo.s114.5-schedule-5-part-3"
  kind := .crossReference
  provision := Cap571_s114_en.s114_5
  sha256 := "2f6eedfa23253e7b267b02b9327c7a9d9e370881af7561bd38fc615ff4c574da"
  quote := "by reason only of carrying on one or more of the activities specified in Part 3 of Schedule 5."
  interpretation := "The activities in Part 3 of Schedule 5 are not pinned; whether the person's Type 8 conduct is within them is part of `type8CarveOut`."
  effect := "Part of fact `type8CarveOut`."
  affects := [``type8CarveOut]

@[observation] def obsPresumption : Observation where
  id := "hk.sfo.s114.7-presumption"
  kind := .scope
  provision := Cap571_s114_en.s114_7
  sha256 := "f65d1c7d7cc79465dae744cb922c9e253d82e5d5c0cdb8d60a3c8f7a903350f4"
  quote := "that person shall be presumed, unless the contrary is proved, to have reasonably believed"
  interpretation := "s114(7) is a rule of proof in proceedings (a written confirmation raises a rebuttable presumption of the s114(6) belief). The model takes the belief as part of an input fact and does not model proof."
  effect := "None on the model."
  affects := [``type8CarveOut]

@[observation] def obsOffence : Observation where
  id := "hk.sfo.s114.8-offence"
  kind := .scope
  provision := Cap571_s114_en.s114_8
  sha256 := "3f99f8e8cedab2ac9a4ef182d0decb1ed7b0a2beec4e75bd781aadb7acfe2b2a"
  quote := "A person who, without reasonable excuse, contravenes subsection (1) commits an offence"
  interpretation := "The model reports a contravention of s114(1) or (3). Whether it is an offence (which allows a reasonable excuse) and the penalties of s114(8) and (9) are not modelled."
  alternatives := [
    { reading := "Add \"reasonable excuse\" as an exception to the restriction."
      rejectedBecause := "The excuse qualifies the offence in s114(8), not the prohibition in s114(1); a person with an excuse still contravenes s114(1)." }]
  effect := "None on the verdict."
  affects := [``businessRestriction]

@[observation] def obsFunctionRestriction : Observation where
  id := "hk.sfo.s114.3-regulated-function"
  kind := .definitionDependency
  provision := Cap571_s114_en.s114_3_a
  sha256 := "4f3290507404e71a1bfcba3e13b0f6598630c8501e9edec07083d711ee418bdd"
  quote := "perform any regulated function in relation to a regulated activity carried on as a business; or"
  interpretation := "\"Regulated function\" is a defined term of the Ordinance, not pinned. s114(3) applies when the regulated activity is carried on as a business (by anyone, typically the principal); performing a regulated function, or holding out as doing so, is the prohibited act. All are input facts."
  effect := "`functionRestriction.applies` needs `regulatedActivity` and `carriedOnAsBusiness`; `violated` is `performsFunction` or `holdsOutFunction`."
  affects := [``carriedOnAsBusiness, ``performsFunction, ``holdsOutFunction, ``functionRestriction]

@[observation] def obsWithoutPrejudice : Observation where
  id := "hk.sfo.s114.3-without-prejudice"
  kind := .scope
  provision := Cap571_s114_en.s114_3
  sha256 := "919195b338c0846f3dbed3b92c9cf6b6d7c27650eda1588273b416dace8e1def"
  quote := "Without prejudice to subsection (1) but subject to subsection (4), no person shall—"
  interpretation := "s114(3) is a second, independent rule: \"without prejudice to subsection (1)\" means both can apply to the same person. It is subject to s114(4) only, so the s114(2) classes do not disapply it."
  alternatives := [
    { reading := "Let the s114(2) exemptions also disapply s114(3)."
      rejectedBecause := "s114(3) is \"subject to subsection (4)\" alone; s114(2) disapplies \"Subsection (1)\"." }]
  effect := "Two rules in the pack; `functionRestriction` has only the s114(4) exceptions."
  affects := [``functionRestriction]

@[observation] def obsExempt4 : Observation where
  id := "hk.sfo.s114.4-exempt-individuals"
  kind := .carveOut
  provision := Cap571_s114_en.s114_4
  sha256 := "03a910baa76aec5cd6dc123f07168bb39de9310beb23d74761e4ca05cc4fce0f"
  quote := "Subsection (3) shall not apply to—"
  interpretation := "s114(4)(a) (licensed representative acting for his principal within his licence), (b) (an individual acting for a registered institution within its registration and entered in the Monetary Authority's register for it; both limbs required) and (c) (an employee of a person authorized under s95(2), within that authorization) are encoded exceptions."
  effect := "Exceptions `licensedRep`, `relevantIndividual`, `employee95`."
  affects := [``licensedRep, ``relevantIndividual, ``employee95]

@[observation] def obsHkmaRegister : Observation where
  id := "hk.sfo.s114.4-b-ii-hkma-register"
  kind := .crossReference
  provision := Cap571_s114_en.s114_4_b_ii
  sha256 := "b19b80ea8c9c8203b6ce7d780281ccb1570cb9e6c41a215b463794963a1bcbc3"
  quote := "whose name is entered in the register maintained by the Monetary Authority under section 20 of the Banking Ordinance"
  interpretation := "Entry in the register kept under s20 of the Banking Ordinance (Cap. 155), which is not in the corpus, is the input fact `onHkmaRegister`."
  effect := "Fact `onHkmaRegister` (index 12), required with `actsForRegisteredInstitution`."
  affects := [``onHkmaRegister, ``relevantIndividual]

@[observation] def obsChinese1 : Observation where
  id := "hk.sfo.s114.bilingual-1"
  kind := .translation
  provision := Cap571_s114_zh.s114_1
  sha256 := "eb4bfa481c05fa83d5e32e864f3ff2ee4993a21971f91b166e3d3f7a7f32c597"
  quote := "除第(2)、(5)及(6)款另有規定外，任何人不得"
  interpretation := "The Chinese text (\"Save as otherwise provided in subsections (2), (5) and (6), no person shall\") states the same restriction with the same carve-outs as the English \"Subject to subsections (2), (5) and (6), no person shall\". The model follows both; the marker detector does not read Chinese, so the Chinese carve-outs are accounted for through the English provisions."
  alternatives := [
    { reading := "Read the English text alone."
      rejectedBecause := "Both texts are equally authentic (Official Languages Ordinance, Cap. 5); a reading must hold for both." }]
  effect := "None beyond the English reading."
  affects := [``businessRestriction]

@[observation] def obsChinese4 : Observation where
  id := "hk.sfo.s114.bilingual-4"
  kind := .translation
  provision := Cap571_s114_zh.s114_4
  sha256 := "30addbb88b3695a46e93a18a1966780203fa787138956ff40beaa7f98a78cb93"
  quote := "第(3)款 ——"
  interpretation := "The Chinese s114(4) distributes \"does not apply to\" (不適用於) into each paragraph (\"第(3)款 —— (a) ... 不適用於該代表\") where the English has one lead-in, \"Subsection (3) shall not apply to—\". The structure differs; the content (three classes to which s114(3) does not apply) is the same, and the model follows it."
  alternatives := [
    { reading := "Treat each Chinese paragraph as a separate disapplication with its own scope."
      rejectedBecause := "Each paragraph disapplies the same subsection (3) for one class of person, which is what the English lead-in does for all three." }]
  effect := "None beyond the English reading."
  affects := [``functionRestriction]

def observations : List Observation := [
  obsRegulatedActivity, obsBusinessAndHoldingOut, obsSubjectTo, obsExempt2, obsLicensing,
  obsType8, obsType8Part3, obsPresumption, obsOffence, obsFunctionRestriction,
  obsWithoutPrejudice, obsExempt4, obsHkmaRegister, obsChinese1, obsChinese4]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem citations_authoritative : allAuthoritative citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (pack.rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites))
      = true := by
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

theorem fires_no_of_anyExc {ρ : Env} {r : Rule} (h : anyExc ρ r.exceptions = .yes) :
    r.fires ρ = .no := by
  unfold Rule.fires
  rw [h]
  cases Tri.and (eval ρ r.applies) (eval ρ r.violated) <;> rfl

/-- **s114(2), (5), (6): a known exemption means s114(1) does not fire.** -/
theorem exempt1_never_violates (ρ : Env) (h : exempt1 ρ) : businessRestriction.fires ρ = .no := by
  apply fires_no_of_anyExc
  rw [anyExc_eq_yes_iff]
  rcases h with h | h | h | h
  · exact ⟨licensedCorp, by simp [businessRestriction],
      by simp only [licensedCorp, Exception.value, eval_holds_yes.2 h]⟩
  · exact ⟨registeredAI, by simp [businessRestriction],
      by simp only [registeredAI, Exception.value, eval_holds_yes.2 h]⟩
  · exact ⟨authorisedPerson, by simp [businessRestriction],
      by simp only [authorisedPerson, Exception.value, eval_holds_yes.2 h]⟩
  · exact ⟨type8, by simp [businessRestriction],
      by simp only [type8, Exception.value, eval_holds_yes.2 h]⟩

/-- **s114(4): a known exemption means s114(3) does not fire.** -/
theorem exempt3_never_violates (ρ : Env) (h : exempt3 ρ) : functionRestriction.fires ρ = .no := by
  apply fires_no_of_anyExc
  rw [anyExc_eq_yes_iff]
  rcases h with h | ⟨h1, h2⟩ | h
  · exact ⟨licensedRep, by simp [functionRestriction],
      by simp only [licensedRep, Exception.value, eval_holds_yes.2 h]⟩
  · refine ⟨relevantIndividual, by simp [functionRestriction], ?_⟩
    simp only [relevantIndividual, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2]
    rfl
  · exact ⟨employee95, by simp [functionRestriction],
      by simp only [employee95, Exception.value, eval_holds_yes.2 h]⟩

/-- Exempt from both restrictions: `compliant`, whatever else is unknown. -/
theorem exempt_both_compliant (ρ : Env) (h1 : exempt1 ρ) (h3 : exempt3 ρ) :
    pack.verdict ρ = .compliant := by
  refine (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩
  intro r hr
  simp only [pack, List.mem_cons, List.not_mem_nil, or_false] at hr
  rcases hr with rfl | rfl
  · exact ⟨exempt1_never_violates ρ h1, by simp [Pack.blocks, pack]⟩
  · exact ⟨exempt3_never_violates ρ h3, by simp [Pack.blocks, pack]⟩

/-- What can make s114(1) not fire, each known. -/
def basis1 (ρ : Env) : Prop :=
  ρ.bool regulatedActivity = some false ∨
    (ρ.bool carriesOnBusiness = some false ∧ ρ.bool holdsOutBusiness = some false) ∨ exempt1 ρ

/-- What can make s114(3) not fire, each known. -/
def basis3 (ρ : Env) : Prop :=
  ρ.bool regulatedActivity = some false ∨ ρ.bool carriedOnAsBusiness = some false ∨
    (ρ.bool performsFunction = some false ∧ ρ.bool holdsOutFunction = some false) ∨ exempt3 ρ

theorem basis1_of_no (ρ : Env) (hf : businessRestriction.fires ρ = .no) : basis1 ρ := by
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · exact Or.inl (eval_holds_no.1 ha)
    · simp only [businessRestriction, eval, evalAny, Tri.or_eq_no, eval_holds_no] at hv
      exact Or.inr (Or.inl ⟨hv.1, hv.2.1⟩)
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    refine Or.inr (Or.inr ?_)
    simp only [businessRestriction, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl | rfl
    · exact Or.inl (eval_holds_yes.1 (by simpa only [licensedCorp, Exception.value] using hy))
    · exact Or.inr (Or.inl (eval_holds_yes.1 (by simpa only [registeredAI, Exception.value] using hy)))
    · exact Or.inr (Or.inr (Or.inl
        (eval_holds_yes.1 (by simpa only [authorisedPerson, Exception.value] using hy))))
    · exact Or.inr (Or.inr (Or.inr (eval_holds_yes.1 (by simpa only [type8, Exception.value] using hy))))

theorem basis3_of_no (ρ : Env) (hf : functionRestriction.fires ρ = .no) : basis3 ρ := by
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp only [functionRestriction, eval, evalAll, Tri.and_eq_no, eval_holds_no,
        reduceCtorEq, or_false] at ha
      rcases ha with h | h
      · exact Or.inl h
      · exact Or.inr (Or.inl h)
    · simp only [functionRestriction, eval, evalAny, Tri.or_eq_no, eval_holds_no] at hv
      exact Or.inr (Or.inr (Or.inl ⟨hv.1, hv.2.1⟩))
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    refine Or.inr (Or.inr (Or.inr ?_))
    simp only [functionRestriction, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl
    · exact Or.inl (eval_holds_yes.1 (by simpa only [licensedRep, Exception.value] using hy))
    · simp only [relevantIndividual, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inr (Or.inl ⟨hy.1, hy.2.1⟩)
    · exact Or.inr (Or.inr (eval_holds_yes.1 (by simpa only [employee95, Exception.value] using hy)))

/-- **Fail closed.** `compliant` rests on known, decisive facts for both restrictions. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) :
    basis1 ρ ∧ basis3 ρ :=
  ⟨basis1_of_no ρ (compliant_all_rules_no pack ρ h businessRestriction (by simp [pack])),
    basis3_of_no ρ (compliant_all_rules_no pack ρ h functionRestriction (by simp [pack]))⟩

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- An unlicensed firm carrying on a business in a regulated activity, no exemption; it performs
no regulated function itself: `violation`. -/
def exUnlicensedFirm : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, false), (6, false),
    (7, true), (8, false), (9, false)] [] []

/-- An individual performing a regulated function for a licensed corporation, his own licence
status unknown: `escalate`. -/
def exRepUnknown : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (7, true), (8, true), (11, false), (13, false)]
    [] []

/-- A licensed representative doing the same: `compliant`. -/
def exLicensedRep : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (7, true), (8, true), (10, true)] [] []

theorem exUnlicensedFirm_violation : pack.verdict exUnlicensedFirm = .violation := by decide
theorem exRepUnknown_escalate : pack.verdict exRepUnknown = .escalate := by decide
theorem exLicensedRep_compliant : pack.verdict exLicensedRep = .compliant := by decide

end Lexcore.HK.SFO.S114

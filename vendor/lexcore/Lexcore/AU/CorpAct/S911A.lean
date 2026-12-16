import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.LegislationAU.C2004A00818_s911A

/-!
# Australia: Corporations Act 2001, section 911A (need for an Australian financial services licence)

Source: `corpus/legislation-au/C2004A00818-section-911A.jsonl` (Federal Register of Legislation,
compilation in force from 2026-12-04, CC BY 4.0; "Sourced from the Federal Register of
Legislation", see `NOTICE`). Every provision used below is a generated, pinned
`Lexcore.Corpus.LegislationAU.C2004A00818_s911A` definition; `citations` pins their hashes.

## What is formalised

* **The licensing requirement**, s911A(1): a person who carries on a financial services business
  in this jurisdiction must hold an Australian financial services licence covering the provision
  of the financial services. The model reads it one financial service at a time.
* **The exemptions of s911A(2)**, three of them encoded condition by condition: the authorised
  representative route ((2)(a)), APRA-regulated bodies serving wholesale clients only ((2)(g)) and
  services to related bodies corporate only ((2)(i)). The other paragraphs of s911A(2) are one
  input fact.
* **The limits on every exemption**, s911A(4) (operation of a registered scheme, traditional
  trustee company services) and s911A(4A) (superannuation trustee services).

Not formalised: the content of "financial service", "financial services business" and "carry on
... in this jurisdiction" (sections 761A, 766A and 911D, not pinned); the conditions attached
to exemptions under s911A(5) and (5A); the duration rule of s911A(3); the offence and civil
penalty consequences (Note 2 to (1), s911A(5B)).

## Theorems

* `exempt_never_violates`: a known exemption, with both limits known not to bite, means the
  requirement does not fire and the verdict is `compliant`.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `limit_blocks_exemption`: if s911A(4) applies, no exemption can make an unlicensed service
  compliant (a worked consequence of the limits).
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.AU.CorpAct.S911A

open Lexcore
open Lexcore.Corpus.LegislationAU

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin C2004A00818_s911A.s_911A_1 "dae4edabde0fd87ee54184d39b45c697a5e6b97d77e62e9c35703468473e3d88",
  pin C2004A00818_s911A.s_911A_1_note_2 "0e2729cdf6aa2e93880358a32f56c460551c6fdddeeb642eb56997c319981245",
  pin C2004A00818_s911A.s_911A_2 "ec13506cfcdd6f761d2e1cf19cc50089df8d0446be8c8925e66b63d23ea8aea8",
  pin C2004A00818_s911A.s_911A_2_a "e5b764dc8d2d54daeb32eb7284dfcabc550b8a6f43bef0235f9776479349a342",
  pin C2004A00818_s911A.s_911A_2_g "bbfdf66ad4ef1eb38451405d374779d86e7aca926ffc0f35c36f824d69dfa3b5",
  pin C2004A00818_s911A.s_911A_2_g_i "945b882fdc50d48c44ba896ff46f8c55d20b10e75a552119c9f8ca3374312926",
  pin C2004A00818_s911A.s_911A_2_g_ii "27069f371cd9f742d3aba11400b979b404a8a5096d415fe31e77a27bf0f66ad2",
  pin C2004A00818_s911A.s_911A_2_g_iii "a801088fb160d679316117df977fa6c2a9d5af000388abd5c091a16d79b3aa47",
  pin C2004A00818_s911A.s_911A_2_i "60f02f1cce25829463040d2a59b98a8ea4247c1d9b42c1578feb5dccb882a11f",
  pin C2004A00818_s911A.s_911A_2_k "4f3e6ab56daab82a409d1beb1bd55110363f202d2ef81a791a6c801ee92ee645",
  pin C2004A00818_s911A.s_911A_2_l "2f0d1d15e69e2157cd0e1822d0d3d45345e9f034b6110d3bf986d0877e497c92",
  pin C2004A00818_s911A.s_911A_2_note_1 "e8157270d808159124ed2ddd0d777e6982145d01f5ef01592a6edec4fd89167d",
  pin C2004A00818_s911A.s_911A_4 "ebf31cca6352a98a3d11da5049a400f5b9b31ba7577e6ed72a491cd7013dd502",
  pin C2004A00818_s911A.s_911A_4A "72027597ac665d62a5c03b6efa41a484ede2f65813a598818da10505ec1ef258",
  pin C2004A00818_s911A.s_911A_5B "72ec8f5d4a75ccfe3cf0d48aa03607c7950536852162ddea6f477f7e819b795c"
]

/-! ## Facts

About one financial service provided by the person. Every fact is three-valued and has no
default. -/

/-- The person carries on a financial services business (s911A(1)). -/
def carriesOnBusiness : Nat := 0
/-- It does so in this jurisdiction (s911A(1)). -/
def inJurisdiction : Nat := 1
/-- The person holds an AFS licence covering the provision of this service (s911A(1)). -/
def licensed : Nat := 2
/-- (2)(a): the person provides the service as representative of a second person who carries on a
financial services business and who holds a covering licence or is exempt under s911A(2). -/
def representative : Nat := 3
/-- (2)(g)(i): the person is a body regulated by APRA. -/
def apraBody : Nat := 4
/-- (2)(g)(ii): APRA has regulatory or supervisory responsibilities in relation to the service. -/
def apraResponsible : Nat := 5
/-- (2)(g)(iii): the service is provided only to wholesale clients. -/
def wholesaleOnly : Nat := 6
/-- (2)(i): the person provides the service only to related bodies corporate of the person. -/
def relatedBodiesOnly : Nat := 7
/-- Another paragraph of s911A(2) ((b)-(f), (ga), (h), (j), (k) or (l)) applies. -/
def otherExemption : Nat := 8
/-- s911A(4): the service is the operation of a registered scheme or a traditional trustee
company service. -/
def limit4 : Nat := 9
/-- s911A(4A): the service is a superannuation trustee service and the exemption relied on does
not expressly cover one. -/
def limit4A : Nat := 10

def facts : List FactDecl := [
  ⟨"person.carries_on_fs_business", .bool⟩, ⟨"business.in_this_jurisdiction", .bool⟩,
  ⟨"person.holds_covering_afsl", .bool⟩, ⟨"service.as_representative_2a", .bool⟩,
  ⟨"person.apra_regulated_2g_i", .bool⟩, ⟨"service.apra_responsibility_2g_ii", .bool⟩,
  ⟨"service.wholesale_only", .bool⟩, ⟨"service.related_bodies_only_2i", .bool⟩,
  ⟨"service.other_911A_2_exemption", .bool⟩, ⟨"service.excluded_by_911A_4", .bool⟩,
  ⟨"service.super_trustee_not_covered_4A", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def fails (f : Nat) : Cond := .bool f false

/-! ## The requirement and its exemptions -/

/-- s911A(1): a person carrying on a financial services business in this jurisdiction. -/
def applies : Cond := .all [holds carriesOnBusiness, holds inJurisdiction]

/-- The breach: the service is not covered by an AFS licence the person holds. -/
def violated : Cond := fails licensed

/-- s911A(4) and (4A) both known not to apply: an exemption under s911A(2) is available. -/
def limitsClear : Cond := .all [fails limit4, fails limit4A]

def representativeExemption : Exception where
  id := "s911A-2-a-representative"
  status := .encoded
  «when» := some (.all [holds representative, limitsClear])
  cites := [C2004A00818_s911A.s_911A_2.id, C2004A00818_s911A.s_911A_2_a.id,
    C2004A00818_s911A.s_911A_4.id, C2004A00818_s911A.s_911A_4A.id]

def apraWholesaleExemption : Exception where
  id := "s911A-2-g-apra-wholesale"
  status := .encoded
  «when» := some (.all [holds apraBody, holds apraResponsible, holds wholesaleOnly, limitsClear])
  cites := [C2004A00818_s911A.s_911A_2.id, C2004A00818_s911A.s_911A_2_g.id,
    C2004A00818_s911A.s_911A_2_g_i.id, C2004A00818_s911A.s_911A_2_g_ii.id,
    C2004A00818_s911A.s_911A_2_g_iii.id, C2004A00818_s911A.s_911A_4.id,
    C2004A00818_s911A.s_911A_4A.id]

def relatedBodiesExemption : Exception where
  id := "s911A-2-i-related-bodies"
  status := .encoded
  «when» := some (.all [holds relatedBodiesOnly, limitsClear])
  cites := [C2004A00818_s911A.s_911A_2.id, C2004A00818_s911A.s_911A_2_i.id,
    C2004A00818_s911A.s_911A_4.id, C2004A00818_s911A.s_911A_4A.id]

def otherExemptions : Exception where
  id := "s911A-2-other-paragraphs"
  status := .encoded
  «when» := some (.all [holds otherExemption, limitsClear])
  cites := [C2004A00818_s911A.s_911A_2.id, C2004A00818_s911A.s_911A_2_k.id,
    C2004A00818_s911A.s_911A_2_l.id, C2004A00818_s911A.s_911A_4.id,
    C2004A00818_s911A.s_911A_4A.id]

def requirement : Rule where
  id := "au.corporations-act.s911A.1"
  title := "Need for an Australian financial services licence"
  cites := [C2004A00818_s911A.s_911A_1.id]
  status := .draft
  applies := applies
  violated := violated
  exceptions := [representativeExemption, apraWholesaleExemption, relatedBodiesExemption,
    otherExemptions]

def pack : Pack where
  id := "au-corporations-act-s911A"
  facts := facts
  requireApproved := false
  rules := [requirement]

/-- Some route of s911A(2) is known to hold. -/
def route (ρ : Env) : Prop :=
  ρ.bool representative = some true ∨
    (ρ.bool apraBody = some true ∧ ρ.bool apraResponsible = some true ∧
      ρ.bool wholesaleOnly = some true) ∨
    ρ.bool relatedBodiesOnly = some true ∨ ρ.bool otherExemption = some true

/-- An exemption is known to be available: a route holds and both limits are known not to bite. -/
def exempt (ρ : Env) : Prop :=
  route ρ ∧ ρ.bool limit4 = some false ∧ ρ.bool limit4A = some false

/-! ## Observations -/

@[observation] def obsPerService : Observation where
  id := "au.corporations-act.s911A.per-service"
  kind := .scope
  provision := C2004A00818_s911A.s_911A_2
  sha256 := "ec13506cfcdd6f761d2e1cf19cc50089df8d0446be8c8925e66b63d23ea8aea8"
  quote := "a person is exempt from the requirement to hold an Australian financial services licence for a financial service they provide"
  interpretation := "The requirement attaches to a business, but the exemptions in s911A(2) and the licence's coverage attach to each financial service. The model evaluates one financial service at a time: is this service covered by the person's licence, or exempt?"
  alternatives := [
    { reading := "Evaluate the business as a whole: violation if any service is unlicensed and unexempt."
      rejectedBecause := "The text exempts \"a financial service they provide\"; a whole-business answer is the conjunction of per-service answers, which a consumer can compute from this model." }]
  effect := "Every fact except `carriesOnBusiness` and `inJurisdiction` is about the one service under evaluation."
  affects := [``licensed, ``violated, ``requirement]

@[observation] def obsBusiness : Observation where
  id := "au.corporations-act.s911A.carries-on-business"
  kind := .definitionDependency
  provision := C2004A00818_s911A.s_911A_1
  sha256 := "dae4edabde0fd87ee54184d39b45c697a5e6b97d77e62e9c35703468473e3d88"
  quote := "a person who carries on a financial services business in this jurisdiction"
  interpretation := "\"Financial services business\" and carrying it on \"in this jurisdiction\" are defined elsewhere in the Act (Chapter 7 definitions and its extended meaning of carrying on a business in this jurisdiction), which this module does not pin. Both are input facts."
  alternatives := [
    { reading := "Treat any provision of a financial service to a person in Australia as carrying on a business here."
      rejectedBecause := "The text conditions the requirement on carrying on a business in this jurisdiction, a concept the Act defines; a single provision of a service is not necessarily carrying on a business." }]
  effect := "Facts `carriesOnBusiness` and `inJurisdiction` (indices 0 and 1) make up `applies`."
  affects := [``carriesOnBusiness, ``inJurisdiction, ``applies]

@[observation] def obsSubjectTo : Observation where
  id := "au.corporations-act.s911A.subject-to-this-section"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_1
  sha256 := "dae4edabde0fd87ee54184d39b45c697a5e6b97d77e62e9c35703468473e3d88"
  quote := "Subject to this section"
  interpretation := "The \"subject to this section\" proviso points to the exemptions of s911A(2) as limited by s911A(3), (4), (4A), (5) and (5A). They are modelled as exceptions of the one rule, each conditioned on the limits of (4) and (4A)."
  effect := "Exceptions `representativeExemption`, `apraWholesaleExemption`, `relatedBodiesExemption`, `otherExemptions`."
  affects := [``requirement]

@[observation] def obsLicenceCoverage : Observation where
  id := "au.corporations-act.s911A.licence-covering-service"
  kind := .ambiguity
  provision := C2004A00818_s911A.s_911A_1
  sha256 := "dae4edabde0fd87ee54184d39b45c697a5e6b97d77e62e9c35703468473e3d88"
  quote := "must hold an Australian financial services licence covering the provision of the financial services"
  interpretation := "The requirement is met for a service only if the licence held covers that service (its authorisations). Whether it does is the input fact `licensed`."
  alternatives := [
    { reading := "Holding any AFS licence meets the requirement."
      rejectedBecause := "The text requires a licence \"covering the provision of the financial services\"." }]
  effect := "`violated` is `licensed` known false."
  affects := [``licensed, ``violated]

@[observation] def obsRepresentative : Observation where
  id := "au.corporations-act.s911A.2-a-representative"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_2_a
  sha256 := "e5b764dc8d2d54daeb32eb7284dfcabc550b8a6f43bef0235f9776479349a342"
  quote := "the person provides the service as representative of a second person who carries on a financial services business and who:"
  interpretation := "(2)(a) with its two limbs ((i) the principal holds a covering licence, (ii) the principal is itself exempt under s911A(2)) is one input fact, `representative`. \"Representative\" is a defined term of the Act, not pinned here."
  effect := "Exception `representativeExemption` (with the (4)/(4A) limits)."
  affects := [``representative, ``representativeExemption]

@[observation] def obsApra : Observation where
  id := "au.corporations-act.s911A.2-g-apra-wholesale"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_2_g
  sha256 := "bbfdf66ad4ef1eb38451405d374779d86e7aca926ffc0f35c36f824d69dfa3b5"
  quote := "all of the following apply:"
  interpretation := "(2)(g) is encoded condition by condition: an APRA-regulated body ((g)(i)), a service within APRA's responsibilities ((g)(ii)) and wholesale clients only ((g)(iii)). All three must be known true."
  effect := "Exception `apraWholesaleExemption`; any one of the three known false rules it out."
  affects := [``apraBody, ``apraResponsible, ``wholesaleOnly, ``apraWholesaleExemption]

@[observation] def obsWholesale : Observation where
  id := "au.corporations-act.s911A.wholesale-client"
  kind := .definitionDependency
  provision := C2004A00818_s911A.s_911A_2_g_iii
  sha256 := "a801088fb160d679316117df977fa6c2a9d5af000388abd5c091a16d79b3aa47"
  quote := "the service is provided only to wholesale clients;"
  interpretation := "\"Wholesale client\" is defined by the Act (as the complement of \"retail client\"), which this module does not pin. Whether every client of the service is a wholesale client is the input fact `wholesaleOnly`."
  effect := "Fact `wholesaleOnly` (index 6)."
  affects := [``wholesaleOnly]

@[observation] def obsRelated : Observation where
  id := "au.corporations-act.s911A.2-i-related-bodies"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_2_i
  sha256 := "60f02f1cce25829463040d2a59b98a8ea4247c1d9b42c1578feb5dccb882a11f"
  quote := "the person provides the service only to related bodies corporate of the person;"
  interpretation := "(2)(i) is the input fact `relatedBodiesOnly`; \"related body corporate\" is a defined term of the Act, not pinned here."
  effect := "Exception `relatedBodiesExemption`."
  affects := [``relatedBodiesOnly, ``relatedBodiesExemption]

@[observation] def obsOthers : Observation where
  id := "au.corporations-act.s911A.2-other-paragraphs"
  kind := .crossReference
  provision := C2004A00818_s911A.s_911A_2_k
  sha256 := "4f3e6ab56daab82a409d1beb1bd55110363f202d2ef81a791a6c801ee92ee645"
  quote := "the provision of the service is covered by an exemption prescribed in regulations made for the purposes of this paragraph;"
  interpretation := "The remaining paragraphs of s911A(2) ((b) to (f), (ga), (h), (j), and the regulation and ASIC exemptions of (k) and (l)) are one input fact, `otherExemption`. (k) and (l) depend on instruments outside the corpus."
  alternatives := [
    { reading := "Mark them as known but unencoded (`marked`), so the rule could never report a definite violation."
      rejectedBecause := "That would leave the model unable to report any unlicensed service as a violation; an explicit input keeps it decisive when the answer is known and makes it escalate when it is not." }]
  effect := "Exception `otherExemptions`; with `otherExemption` unknown an unlicensed service escalates."
  affects := [``otherExemption, ``otherExemptions]

@[observation] def obsAsicExemption : Observation where
  id := "au.corporations-act.s911A.2-l-asic-exemption"
  kind := .discretion
  provision := C2004A00818_s911A.s_911A_2_l
  sha256 := "2f0d1d15e69e2157cd0e1822d0d3d45345e9f034b6110d3bf986d0877e497c92"
  quote := "the provision of the service is covered by an exemption specified by ASIC in writing and published in the Gazette."
  interpretation := "ASIC decides what it exempts; the model takes the outcome as part of `otherExemption` and cannot check it."
  effect := "Part of fact `otherExemption`."
  affects := [``otherExemption]

@[observation] def obsLimit4 : Observation where
  id := "au.corporations-act.s911A.4-limits"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_4
  sha256 := "ebf31cca6352a98a3d11da5049a400f5b9b31ba7577e6ed72a491cd7013dd502"
  quote := "A person is not exempt under any paragraph of subsection (2) for a financial service they provide if the service is:"
  interpretation := "s911A(4) removes every s911A(2) exemption for the operation of a registered scheme or a traditional trustee company service. Each encoded exemption therefore requires `limit4` known false."
  alternatives := [
    { reading := "Model (4) as a separate rule that fires when an excluded service relies on an exemption."
      rejectedBecause := "(4) does not impose a duty; it says the person \"is not exempt\", so it belongs in the condition of each exemption." }]
  effect := "`limitsClear` requires `limit4` false; see `limit_blocks_exemption`."
  affects := [``limit4, ``limitsClear]

@[observation] def obsLimit4A : Observation where
  id := "au.corporations-act.s911A.4A-super-trustee"
  kind := .carveOut
  provision := C2004A00818_s911A.s_911A_4A
  sha256 := "72027597ac665d62a5c03b6efa41a484ede2f65813a598818da10505ec1ef258"
  quote := "A person is not exempt under any paragraph of subsection (2) for a superannuation trustee service unless the exemption expressly covers a superannuation trustee service."
  interpretation := "s911A(4A) is one input fact, `limit4A`: the service is a superannuation trustee service and the exemption relied on does not expressly cover one. Its \"unless\" is folded into that fact; (2)(ga), which expressly covers such a service, is part of `otherExemption`."
  alternatives := [
    { reading := "Split (4A) into \"is a superannuation trustee service\" and, per exemption, \"expressly covers it\"."
      rejectedBecause := "Only (2)(ga) of the paragraphs encoded or grouped here names superannuation trustee services; a per-exemption split would add facts without changing any verdict the model can reach." }]
  effect := "`limitsClear` requires `limit4A` false."
  affects := [``limit4A, ``limitsClear]

@[observation] def obsEvidentialBurden : Observation where
  id := "au.corporations-act.s911A.evidential-burden"
  kind := .scope
  provision := C2004A00818_s911A.s_911A_2_note_1
  sha256 := "e8157270d808159124ed2ddd0d777e6982145d01f5ef01592a6edec4fd89167d"
  quote := "A defendant bears an evidential burden in relation to the matters in this subsection."
  interpretation := "The burden of raising an exemption in proceedings is procedural and outside the model, which needs exemption facts to be known before it says `compliant` anyway (fail closed)."
  effect := "None: unknown exemption facts already escalate."
  affects := [``requirement]

@[observation] def obsConsequences : Observation where
  id := "au.corporations-act.s911A.offence-and-civil-penalty"
  kind := .scope
  provision := C2004A00818_s911A.s_911A_5B
  sha256 := "72ec8f5d4a75ccfe3cf0d48aa03607c7950536852162ddea6f477f7e819b795c"
  quote := "A person contravenes this subsection if the person contravenes subsection (1)."
  interpretation := "The model reports a contravention of s911A(1). Its consequences, an offence (Note 2 to (1), s1311(1)) and a civil penalty provision (s911A(5B)), are not modelled."
  effect := "None on the verdict."
  affects := [``requirement]

@[observation] def obsOffenceNote : Observation where
  id := "au.corporations-act.s911A.offence-note"
  kind := .crossReference
  provision := C2004A00818_s911A.s_911A_1_note_2
  sha256 := "0e2729cdf6aa2e93880358a32f56c460551c6fdddeeb642eb56997c319981245"
  quote := "Failure to comply with this subsection is an offence (see subsection 1311(1))."
  interpretation := "The note points to the general offence provision; the model does not formalise criminal liability."
  effect := "None on the verdict."
  affects := [``requirement]

def observations : List Observation := [
  obsPerService, obsBusiness, obsSubjectTo, obsLicenceCoverage, obsRepresentative, obsApra,
  obsWholesale, obsRelated, obsOthers, obsAsicExemption, obsLimit4, obsLimit4A,
  obsEvidentialBurden, obsConsequences, obsOffenceNote]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (requirement.cites ++ requirement.exceptions.flatMap (·.cites)) = true := by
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

theorem eval_fails_yes {ρ : Env} {f : Nat} : eval ρ (fails f) = .yes ↔ ρ.bool f = some false := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_fails_no {ρ : Env} {f : Nat} : eval ρ (fails f) = .no ↔ ρ.bool f = some true := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem limitsClear_yes {ρ : Env} :
    eval ρ limitsClear = .yes ↔ ρ.bool limit4 = some false ∧ ρ.bool limit4A = some false := by
  simp only [limitsClear, eval, evalAll, Tri.and_eq_yes, eval_fails_yes]
  constructor
  · rintro ⟨h1, h2, -⟩; exact ⟨h1, h2⟩
  · rintro ⟨h1, h2⟩; exact ⟨h1, h2, trivial⟩

theorem anyExc_yes_of_exempt {ρ : Env} (h : exempt ρ) :
    anyExc ρ requirement.exceptions = .yes := by
  obtain ⟨hr, h4, h4A⟩ := h
  have hl : eval ρ limitsClear = .yes := limitsClear_yes.2 ⟨h4, h4A⟩
  rw [anyExc_eq_yes_iff]
  rcases hr with h | ⟨h1, h2, h3⟩ | h | h
  · refine ⟨representativeExemption, by simp [requirement], ?_⟩
    simp only [representativeExemption, Exception.value, eval, evalAll, eval_holds_yes.2 h, hl]
    rfl
  · refine ⟨apraWholesaleExemption, by simp [requirement], ?_⟩
    simp only [apraWholesaleExemption, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2, eval_holds_yes.2 h3, hl]
    rfl
  · refine ⟨relatedBodiesExemption, by simp [requirement], ?_⟩
    simp only [relatedBodiesExemption, Exception.value, eval, evalAll, eval_holds_yes.2 h, hl]
    rfl
  · refine ⟨otherExemptions, by simp [requirement], ?_⟩
    simp only [otherExemptions, Exception.value, eval, evalAll, eval_holds_yes.2 h, hl]
    rfl

/-- **An exempt service never violates.** -/
theorem exempt_never_violates (ρ : Env) (h : exempt ρ) :
    requirement.fires ρ = .no ∧ pack.verdict ρ = .compliant := by
  have hf : requirement.fires ρ = .no := by
    unfold Rule.fires
    rw [anyExc_yes_of_exempt h]
    cases Tri.and (eval ρ requirement.applies) (eval ρ requirement.violated) <;> rfl
  refine ⟨hf, (verdict_compliant_iff pack ρ).2 ⟨rfl, ?_⟩⟩
  intro r hr
  simp only [pack, List.mem_singleton] at hr
  subst hr
  exact ⟨hf, by simp [Pack.blocks, pack]⟩

/-- Every exception requires both limits known not to bite. -/
theorem exception_needs_limitsClear {ρ : Env} {e : Exception} (he : e ∈ requirement.exceptions)
    (hy : e.value ρ = .yes) : ρ.bool limit4 = some false ∧ ρ.bool limit4A = some false := by
  simp only [requirement, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl <;>
  · simp only [representativeExemption, apraWholesaleExemption, relatedBodiesExemption,
      otherExemptions, Exception.value, eval, evalAll, Tri.and_eq_yes] at hy
    exact limitsClear_yes.1 (by simp_all)

/-- **s911A(4) blocks every exemption.** If the service is known to be one s911A(4) names, the
model never answers `compliant` for a person carrying on a business here without a covering
licence. -/
theorem limit_blocks_exemption (ρ : Env) (h4 : ρ.bool limit4 = some true)
    (hb : ρ.bool carriesOnBusiness = some true) (hj : ρ.bool inJurisdiction = some true)
    (hl : ρ.bool licensed = some false) : pack.verdict ρ ≠ .compliant := by
  intro hc
  have hf := compliant_all_rules_no pack ρ hc requirement (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp only [requirement, applies, eval, evalAll, Tri.and_eq_no, eval_holds_no, hb, hj,
        reduceCtorEq, or_false, or_self] at ha
      cases ha
    · simp only [requirement, violated, eval_fails_no, hl] at hv
      cases hv
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    have := (exception_needs_limitsClear he hy).1
    rw [h4] at this
    cases this

/-- The facts that can make the model answer `compliant`, each known. -/
def knownBasis (ρ : Env) : Prop :=
  ρ.bool carriesOnBusiness = some false ∨ ρ.bool inJurisdiction = some false ∨
    ρ.bool licensed = some true ∨ exempt ρ

/-- **Fail closed.** -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h requirement (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp only [requirement, applies, eval, evalAll, Tri.and_eq_no, eval_holds_no,
        reduceCtorEq, or_false] at ha
      rcases ha with h1 | h1
      · exact Or.inl h1
      · exact Or.inr (Or.inl h1)
    · exact Or.inr (Or.inr (Or.inl (eval_fails_no.1 hv)))
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    have hlim := exception_needs_limitsClear he hy
    refine Or.inr (Or.inr (Or.inr ⟨?_, hlim⟩))
    simp only [requirement, List.mem_cons, List.not_mem_nil, or_false] at he
    rcases he with rfl | rfl | rfl | rfl
    · simp only [representativeExemption, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inl hy.1
    · simp only [apraWholesaleExemption, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inr (Or.inl ⟨hy.1, hy.2.1, hy.2.2.1⟩)
    · simp only [relatedBodiesExemption, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inr (Or.inr (Or.inl hy.1))
    · simp only [otherExemptions, Exception.value, eval, evalAll, Tri.and_eq_yes,
        eval_holds_yes] at hy
      exact Or.inr (Or.inr (Or.inr hy.1))

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- An unlicensed business in Australia, no exemption: `violation`. -/
def exUnlicensed : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (3, false), (4, false), (5, false), (6, false),
    (7, false), (8, false), (9, false), (10, false)] [] []

/-- Unlicensed, a related-bodies-only service, but the (4)/(4A) limits unknown: `escalate`. -/
def exLimitsUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (7, true)] [] []

/-- The same service with both limits known not to apply: `compliant`. -/
def exRelatedBodies : Env :=
  Env.ofLists [(0, true), (1, true), (2, false), (7, true), (9, false), (10, false)] [] []

/-- A licensee whose licence covers the service: `compliant`. -/
def exLicensed : Env := Env.ofLists [(2, true)] [] []

theorem exUnlicensed_violation : pack.verdict exUnlicensed = .violation := by decide
theorem exLimitsUnknown_escalate : pack.verdict exLimitsUnknown = .escalate := by decide
theorem exRelatedBodies_compliant : pack.verdict exRelatedBodies = .compliant := by decide
theorem exLicensed_compliant : pack.verdict exLicensed = .compliant := by decide

end Lexcore.AU.CorpAct.S911A

import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32023R1114

/-!
# EU: MiCA (Regulation (EU) 2023/1114), Title V, Article 59: who may provide crypto-asset services

Source: `corpus/eurlex/32023R1114.jsonl` (EUR-Lex via Cellar, consolidated version
02023R1114-20240109, reuse under Commission Decision 2011/833/EU). Every provision used below is
a generated, pinned `Lexcore.Corpus.Eurlex.Celex32023R1114` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

* **The authorisation requirement**, Art 59(1): a person must not provide crypto-asset services
  within the Union unless it is authorised as a crypto-asset service provider (CASP) under
  Article 63 (point (a), with the legal-form condition of Art 59(3)) or is an entity that
  Article 60 allows to provide them (point (b)).
* **Reverse solicitation**, Art 61(1)-(2): the requirement does not apply to a third-country firm
  serving a client in the Union at the client's own exclusive initiative; solicitation in the
  Union defeats it, whatever a contract says.
* **The CASP transitional regime**, Art 143(3): firms that provided services under applicable law
  before 30 December 2024 may continue until 1 July 2026, or until authorisation is granted or
  refused, whichever is sooner, unless their Member State disapplied or shortened the regime.
* **The name restriction**, Art 59(5): a person that is not a CASP must not use a name or
  marketing suggesting that it is one.

## What is not formalised (inputs or out of scope)

* What counts as a crypto-asset service (Art 3(1)(16), ten services) and the scope of MiCA
  (Art 2): one input fact.
* The authorisation procedure (Articles 62 and 63) and the Article 60 notification conditions:
  input facts.
* The CASP's continuing duties (Art 59(2) seat and management, 59(4) conditions of
  authorisation, Articles 66 to 85): separate obligations. Article 67 (prudential safeguards) is
  in `Lexcore.EU.MiCA.Art67`. See issue #7 for the rest of Title V.

## Theorems

* `exempt_never_violates`: if an exemption route is known to apply, the authorisation rule does
  not fire.
* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `transitional_ends`: from 1 July 2026 the Art 143(3) regime never exempts, whatever else holds.
* `solicitation_defeats_reverse_solicitation`: a third-country firm that solicits in the Union
  never gets the Art 61 exemption.
* `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.MiCA.Art59

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Celex32023R1114.art3_1_15 "1aa5f2a8cd122e97e11dc581bb2741564e6a2544a1734690e4213de2c578be86",
  pin Celex32023R1114.art3_1_16 "6c99704a7b7b66f611640d5bc3d8c0ad7f253290c9f78428d360f5b6f4023e05",
  pin Celex32023R1114.art59_1 "4e4ff2a7982eff59b81d32da8670a66d4af0d0e7f1cc559855a17b7389453c77",
  pin Celex32023R1114.art59_1_a "0b2c97d3fbe24a32d2a2b8bf0169bcd2f60613b2b41a404d5947c3af802e31d4",
  pin Celex32023R1114.art59_1_b "9e4200da371b554500b68ff03835fa4bd18bbaef9233688a5bf1129cf4b6ff4d",
  pin Celex32023R1114.art59_3 "460fb3b72a4461be42ec7bb7123aa777154d8c96cbae9dbbfc03da92a871c8a6",
  pin Celex32023R1114.art59_5 "ba5d8602a9562820a31cc54b2eb719dcd6bec21562e5a02b09ae70b7f0b16aba",
  pin Celex32023R1114.art60_1 "ad7f29ad3c54ccd3d963fb2cd4c3885b864b030b3c726d566310f964d594201c",
  pin Celex32023R1114.art61_1 "421229a767a1af03fa37be2f27cd6159820f01dc5e24f5f86d0ce06ca2f162f5",
  pin Celex32023R1114.art61_2 "67ccfa457bb8b0145466f57b24d0490aac008b1461b5610603cc9aa472bafc2f",
  pin Celex32023R1114.art61_3 "971a35ac61c7cdd519c8d9508d375eaea70d3fedbf1d31b21d4cc0e10587a8b6",
  pin Celex32023R1114.art143_3 "7ce1b4adb6400efdc2f6b034efdeca5a82eed320bd5f508fd0a8f22a483462db"
]

/-! ## Facts -/

/-- The activity is a crypto-asset service (Art 3(1)(16)) relating to a crypto-asset within MiCA. -/
def isCryptoAssetService : Nat := 0
/-- It is provided within the Union (Art 59(1)). -/
def withinUnion : Nat := 1
/-- The person provides it. -/
def provides : Nat := 2
/-- The person is a legal person or other undertaking authorised as a CASP under Article 63 for
this service (Art 59(1)(a)), meeting Art 59(3) if it is not a legal person. -/
def authorisedArt63 : Nat := 3
/-- The person is one of the entities listed in Art 59(1)(b) and Article 60 allows it to provide
this service (Art 60(1)-(7) notification). -/
def art60Entitled : Nat := 4
/-- The person is a third-country firm (Art 61(1)). -/
def thirdCountryFirm : Nat := 5
/-- A client established or situated in the Union initiated this service at its own exclusive
initiative (Art 61(1), (2)). -/
def clientOwnInitiative : Nat := 6
/-- The firm, or anyone acting on its behalf or with close links to it, solicits clients or
prospective clients in the Union (Art 61(1) second subparagraph). -/
def firmSolicits : Nat := 7
/-- The person provided its services in accordance with applicable law before 30 December 2024
(Art 143(3)). -/
def providedBefore2025 : Nat := 8
/-- The date of the service, as `YYYYMMDD`. -/
def serviceDateYmd : Nat := 9
/-- The person's Member State has not disapplied the transitional regime, and any shorter duration
it set has not ended at that date (Art 143(3) second subparagraph). -/
def memberStateRegimeRunning : Nat := 10
/-- Authorisation under Article 63 has been granted or refused (Art 143(3)). -/
def art63Decided : Nat := 11
/-- The person is a crypto-asset service provider (Art 3(1)(15)). -/
def isCasp : Nat := 12
/-- The person uses a name or corporate name, issues marketing communications or undertakes any
other process suggesting that it is a CASP or likely to create confusion in that respect
(Art 59(5)). -/
def suggestsCasp : Nat := 13

def facts : List FactDecl := [
  ⟨"activity.is_crypto_asset_service", .bool⟩, ⟨"activity.within_union", .bool⟩,
  ⟨"person.provides", .bool⟩, ⟨"person.authorised_art63", .bool⟩,
  ⟨"person.art60_entitled", .bool⟩, ⟨"person.third_country_firm", .bool⟩,
  ⟨"client.own_exclusive_initiative", .bool⟩, ⟨"firm.solicits_in_union", .bool⟩,
  ⟨"transitional.provided_before_2024_12_30", .bool⟩, ⟨"service.date_ymd", .int⟩,
  ⟨"transitional.member_state_regime_running", .bool⟩, ⟨"transitional.art63_decided", .bool⟩,
  ⟨"person.is_casp", .bool⟩, ⟨"person.suggests_casp", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def fails (f : Nat) : Cond := .bool f false

/-- 1 July 2026, as `YYYYMMDD`: the latest end of the Art 143(3) regime. -/
def transitionalEnd : Int := 20260701

/-! ## Rule 1: the authorisation requirement (Art 59(1)) -/

def applies : Cond := .all [holds isCryptoAssetService, holds withinUnion]
def violated : Cond := holds provides

def authorisedCasp : Exception where
  id := "art59-1-a-authorised-casp"
  status := .encoded
  «when» := some (holds authorisedArt63)
  cites := [Celex32023R1114.art59_1_a.id, Celex32023R1114.art59_3.id]

def art60Entity : Exception where
  id := "art59-1-b-art60-entity"
  status := .encoded
  «when» := some (holds art60Entitled)
  cites := [Celex32023R1114.art59_1_b.id, Celex32023R1114.art60_1.id]

def reverseSolicitation : Exception where
  id := "art61-reverse-solicitation"
  status := .encoded
  «when» := some (.all [holds thirdCountryFirm, holds clientOwnInitiative, fails firmSolicits])
  cites := [Celex32023R1114.art61_1.id, Celex32023R1114.art61_2.id]

def transitional : Exception where
  id := "art143-3-transitional-casp"
  status := .encoded
  «when» := some (.all [holds providedBefore2025, .cmp .lt serviceDateYmd transitionalEnd,
    holds memberStateRegimeRunning, fails art63Decided])
  cites := [Celex32023R1114.art143_3.id]

def authorisation : Rule where
  id := "eu.mica.art59.1"
  title := "Authorisation to provide crypto-asset services"
  cites := [Celex32023R1114.art59_1.id, Celex32023R1114.art3_1_16.id]
  status := .draft
  applies := applies
  violated := violated
  exceptions := [authorisedCasp, art60Entity, reverseSolicitation, transitional]

/-! ## Rule 2: the name restriction (Art 59(5)) -/

def nameRestriction : Rule where
  id := "eu.mica.art59.5"
  title := "No name or marketing suggesting CASP status"
  cites := [Celex32023R1114.art59_5.id, Celex32023R1114.art3_1_15.id]
  status := .draft
  applies := fails isCasp
  violated := holds suggestsCasp

def pack : Pack where
  id := "eu-mica-art59"
  facts := facts
  requireApproved := false
  rules := [authorisation, nameRestriction]

/-- Some exemption route from Art 59(1) is known to apply. -/
def exempt (ρ : Env) : Prop :=
  ρ.bool authorisedArt63 = some true ∨ ρ.bool art60Entitled = some true ∨
  (ρ.bool thirdCountryFirm = some true ∧ ρ.bool clientOwnInitiative = some true ∧
    ρ.bool firmSolicits = some false) ∨
  (ρ.bool providedBefore2025 = some true ∧
    (∃ d, ρ.int serviceDateYmd = some d ∧ d < transitionalEnd) ∧
    ρ.bool memberStateRegimeRunning = some true ∧ ρ.bool art63Decided = some false)

/-! ## Observations -/

@[observation] def obsService : Observation where
  id := "eu.mica.art59.crypto-asset-service"
  kind := .definitionDependency
  provision := Celex32023R1114.art3_1_16
  sha256 := "6c99704a7b7b66f611640d5bc3d8c0ad7f253290c9f78428d360f5b6f4023e05"
  quote := "‘crypto-asset service’ means any of the following services and activities relating to any crypto-asset:"
  interpretation := "Whether the activity is one of the ten services in Art 3(1)(16), each with its own definition in Art 3(1)(17)-(26), and whether the crypto-asset is within MiCA (Art 2), is one input fact."
  alternatives := [
    { reading := "Enumerate the ten services as an enum fact."
      rejectedBecause := "The restriction treats them alike; an enum would add facts without changing any verdict here. Art67 does distinguish them (Annex IV classes) and models the class." }]
  effect := "Fact `isCryptoAssetService` (index 0), part of `applies`."
  affects := [``isCryptoAssetService, ``applies]

@[observation] def obsProfessional : Observation where
  id := "eu.mica.art59.professional-basis"
  kind := .ambiguity
  provision := Celex32023R1114.art3_1_15
  sha256 := "1aa5f2a8cd122e97e11dc581bb2741564e6a2544a1734690e4213de2c578be86"
  quote := "whose occupation or business is the provision of one or more crypto-asset services to clients on a professional basis"
  interpretation := "Art 59(1) restricts any person that provides crypto-asset services; the \"professional basis\" element sits in the definition of a CASP, not in Art 59(1). The model takes `provides` as provision in the course of an occupation or business, on a professional basis, so that a private person's one-off act is not reported. This is a reading, flagged for legal review."
  alternatives := [
    { reading := "Any provision, even occasional and non-professional, triggers Art 59(1)."
      rejectedBecause := "Art 59(1) requires the provider to be a CASP or an Art 60 entity; a CASP is by definition a business providing services on a professional basis, which implies the restriction is aimed at professional provision. Recital and ESMA guidance would decide; not encoded." }]
  effect := "Fact `provides` (index 2) is the professional provision of the service."
  affects := [``provides, ``violated]

@[observation] def obsRestriction : Observation where
  id := "eu.mica.art59.restriction"
  kind := .scope
  provision := Celex32023R1114.art59_1
  sha256 := "4e4ff2a7982eff59b81d32da8670a66d4af0d0e7f1cc559855a17b7389453c77"
  quote := "A person shall not provide crypto-asset services, within the Union, unless that person is:"
  interpretation := "The rule applies to a crypto-asset service within the Union; the restricted act is providing it. Points (a) and (b) are exceptions. Where a service counts as provided \"within the Union\" (for example to clients in the Union from outside it) is an input fact; Art 61 shows that services to Union clients are in principle within it."
  alternatives := [
    { reading := "\"Within the Union\" means only services by firms established in the Union."
      rejectedBecause := "Art 61 exempts third-country firms serving Union clients at the client's initiative; that exemption would be pointless if third-country firms were outside Art 59(1) anyway." }]
  effect := "`applies` = all [isCryptoAssetService, withinUnion]; `violated` = provides."
  affects := [``withinUnion, ``applies, ``violated]

@[observation] def obsAuthorised : Observation where
  id := "eu.mica.art59.authorised-casp"
  kind := .carveOut
  provision := Celex32023R1114.art59_1_a
  sha256 := "0b2c97d3fbe24a32d2a2b8bf0169bcd2f60613b2b41a404d5947c3af802e31d4"
  quote := "a legal person or other undertaking that has been authorised as crypto-asset service provider in accordance with Article 63; or"
  interpretation := "One input fact: the person is authorised under Article 63 for the service in question (Art 59(6): authorisations specify the services). For an undertaking that is not a legal person, Art 59(3) is folded in: the fact is false unless its legal form gives equivalent protection and it is under equivalent prudential supervision."
  alternatives := [
    { reading := "Any CASP authorisation suffices, whatever services it covers."
      rejectedBecause := "Art 59(6) says authorisations specify the services, and Art 59(8) requires an extension to add services; a CASP providing an unlisted service is not authorised for it." }]
  effect := "Exception `authorisedCasp` = authorisedArt63."
  affects := [``authorisedArt63, ``authorisedCasp]

@[observation] def obsLegalForm : Observation where
  id := "eu.mica.art59.other-undertakings-legal-form"
  kind := .carveOut
  provision := Celex32023R1114.art59_3
  sha256 := "460fb3b72a4461be42ec7bb7123aa777154d8c96cbae9dbbfc03da92a871c8a6"
  quote := "other undertakings that are not legal persons shall only provide crypto-asset services if their legal form ensures a level of protection for third parties’ interests equivalent to that afforded by legal persons"
  interpretation := "Art 59(3) narrows point (a) for undertakings that are not legal persons; it is part of the fact `authorisedArt63`."
  effect := "No separate fact."
  affects := [``authorisedArt63]

@[observation] def obsArt60 : Observation where
  id := "eu.mica.art59.art60-entities"
  kind := .crossReference
  provision := Celex32023R1114.art59_1_b
  sha256 := "9e4200da371b554500b68ff03835fa4bd18bbaef9233688a5bf1129cf4b6ff4d"
  quote := "that is allowed to provide crypto-asset services pursuant to Article 60."
  interpretation := "Point (b) is one input fact: the person is one of the listed entities and Article 60 allows it to provide this service. Article 60 limits each kind of entity to certain services (for example Art 60(2): a CSD only custody and administration) and requires a notification at least 40 working days before first provision; those conditions are applied outside the model."
  alternatives := [
    { reading := "Being a credit institution, CSD, investment firm and so on is enough."
      rejectedBecause := "The point requires the entity to be \"allowed to provide crypto-asset services pursuant to Article 60\", and Article 60 makes that conditional on the notification and the service." }]
  effect := "Exception `art60Entity` = art60Entitled."
  affects := [``art60Entitled, ``art60Entity]

@[observation] def obsReverseSolicitation : Observation where
  id := "eu.mica.art59.reverse-solicitation"
  kind := .carveOut
  provision := Celex32023R1114.art61_1
  sha256 := "421229a767a1af03fa37be2f27cd6159820f01dc5e24f5f86d0ce06ca2f162f5"
  quote := "it shall not be deemed to be a service provided on the client’s own exclusive initiative"
  interpretation := "The exemption needs a third-country firm, a Union client's own exclusive initiative, and no solicitation in the Union by the firm or anyone acting for it or closely linked to it. Solicitation defeats the exemption whatever the means of communication and notwithstanding any contractual clause or disclaimer, so a contract term saying the client took the initiative is not evidence of `clientOwnInitiative`. Intragroup relationships are reserved (\"Without prejudice to intragroup relationships\") and not modelled: such a relationship is an input to `firmSolicits`."
  alternatives := [
    { reading := "Solicitation defeats the exemption only for the clients solicited."
      rejectedBecause := "The text says that where a firm \"solicits clients or prospective clients in the Union\" the service \"shall not be deemed\" to be on the client's initiative; it does not confine the effect to the solicited client. Flagged for legal review." }]
  effect := "Exception `reverseSolicitation` = all [thirdCountryFirm, clientOwnInitiative, not firmSolicits]."
  affects := [``thirdCountryFirm, ``clientOwnInitiative, ``firmSolicits, ``reverseSolicitation]

@[observation] def obsNewTypes : Observation where
  id := "eu.mica.art59.reverse-solicitation-new-types"
  kind := .scope
  provision := Celex32023R1114.art61_2
  sha256 := "67ccfa457bb8b0145466f57b24d0490aac008b1461b5610603cc9aa472bafc2f"
  quote := "shall not entitle a third‐country firm to market new types of crypto-assets or crypto-asset services to that client."
  interpretation := "The model assesses one service to one client. A service of a new type that the firm marketed to the client is not one the client initiated; the input `clientOwnInitiative` must then be false."
  alternatives := [
    { reading := "Model Art 61(2) as a separate prohibition on marketing new types."
      rejectedBecause := "Art 61(2) limits what the exemption covers (\"shall not entitle\"); outside it, Art 59(1) already applies." }]
  effect := "No separate fact; it constrains `clientOwnInitiative`."
  affects := [``clientOwnInitiative]

@[observation] def obsEsmaGuidelines : Observation where
  id := "eu.mica.art59.esma-solicitation-guidelines"
  kind := .discretion
  provision := Celex32023R1114.art61_3
  sha256 := "971a35ac61c7cdd519c8d9508d375eaea70d3fedbf1d31b21d4cc0e10587a8b6"
  quote := "to specify the situations in which a third-country firm is deemed to solicit clients established or situated in the Union"
  interpretation := "ESMA's guidelines specify when a third-country firm solicits. They are not in the corpus; `firmSolicits` is decided outside the model, with them."
  effect := "Fact `firmSolicits` (index 7) is an input."
  affects := [``firmSolicits]

@[observation] def obsTransitional : Observation where
  id := "eu.mica.art59.transitional-art143-3"
  kind := .temporal
  provision := Celex32023R1114.art143_3
  sha256 := "7ce1b4adb6400efdc2f6b034efdeca5a82eed320bd5f508fd0a8f22a483462db"
  quote := "may continue to do so until 1 July 2026 or until they are granted or refused an authorisation pursuant to Article 63, whichever is sooner."
  interpretation := "A firm that provided its services under applicable law before 30 December 2024 is outside Art 59(1) for a service dated before 1 July 2026, while its Member State's regime runs and before its authorisation is granted or refused. \"Until 1 July 2026\" is read as excluding 1 July 2026 itself. The Member State option to disapply or shorten the regime is the input `memberStateRegimeRunning`. As of the corpus date (2026-12) the regime has ended everywhere."
  alternatives := [
    { reading := "The regime still covers services on 1 July 2026."
      rejectedBecause := "\"Until\" a date ordinarily ends the period at the start of that date; the inclusive reading is possible and is flagged for legal review." },
    { reading := "The regime covers only the services the firm provided before 30 December 2024."
      rejectedBecause := "\"Continue to do so\" refers back to providing \"their services\"; the model asks the user to treat a new kind of service as outside `providedBefore2025`, which is the narrower reading's effect." }]
  effect := "Exception `transitional` = all [providedBefore2025, serviceDateYmd < 20260701, memberStateRegimeRunning, not art63Decided]."
  affects := [``providedBefore2025, ``serviceDateYmd, ``memberStateRegimeRunning, ``art63Decided,
    ``transitional, ``transitionalEnd]

@[observation] def obsMemberStateOption : Observation where
  id := "eu.mica.art59.transitional-member-state-option"
  kind := .discretion
  provision := Celex32023R1114.art143_3
  sha256 := "7ce1b4adb6400efdc2f6b034efdeca5a82eed320bd5f508fd0a8f22a483462db"
  quote := "Member States may decide not to apply the transitional regime for crypto-asset service providers provided for in the first subparagraph or to reduce its duration"
  interpretation := "Each Member State's choice (notified to the Commission and ESMA) is an input: `memberStateRegimeRunning` is true only if that State applied the regime and its duration has not ended at the service date."
  effect := "Fact `memberStateRegimeRunning` (index 10)."
  affects := [``memberStateRegimeRunning]

@[observation] def obsName : Observation where
  id := "eu.mica.art59.name-restriction"
  kind := .ambiguity
  provision := Celex32023R1114.art59_5
  sha256 := "ba5d8602a9562820a31cc54b2eb719dcd6bec21562e5a02b09ae70b7f0b16aba"
  quote := "or undertake any other process suggesting that it is a crypto-asset service provider or that is likely to create confusion in that respect."
  interpretation := "A separate rule: a person that is not a CASP must not use a name, corporate name, marketing communication or other process suggesting it is one or likely to confuse. Whether a name or communication suggests CASP status or is likely to confuse is an input fact."
  alternatives := [
    { reading := "Test only the person's name and corporate name."
      rejectedBecause := "The text adds marketing communications and \"any other process\"." },
    { reading := "Art 60 entities are not CASPs and so are caught when they describe their crypto services."
      rejectedBecause := "A CASP is defined as a business \"allowed to provide crypto-asset services in accordance with Article 59\", which includes point (b); the model's `isCasp` is true for an Art 60 entity. Flagged for legal review." }]
  effect := "Rule `nameRestriction`: applies = not isCasp; violated = suggestsCasp."
  affects := [``isCasp, ``suggestsCasp, ``nameRestriction]

@[observation] def obsTransitionalCarve : Observation where
  id := "eu.mica.art59.art143-3-carve-out"
  kind := .carveOut
  provision := Celex32023R1114.art143_3
  sha256 := "7ce1b4adb6400efdc2f6b034efdeca5a82eed320bd5f508fd0a8f22a483462db"
  quote := "may continue to do so until 1 July 2026 or until they are granted or refused an authorisation pursuant to Article 63, whichever is sooner."
  interpretation := "Art 143(3) is an exception to Art 59(1), encoded as `transitional`. The reference date of 30 December 2024 is `providedBefore2025`, the end date and the Article 63 decision are its other conjuncts, and the Member State option (\"is less strict than this Regulation\" is that State's assessment) is `memberStateRegimeRunning`. The dates and the option are recorded in `eu.mica.art59.transitional-art143-3` and `eu.mica.art59.transitional-member-state-option`."
  effect := "Exception `transitional`."
  affects := [``transitional]

def observations : List Observation := [
  obsService, obsProfessional, obsRestriction, obsAuthorised, obsLegalForm, obsArt60,
  obsReverseSolicitation, obsNewTypes, obsEsmaGuidelines, obsTransitional, obsMemberStateOption,
  obsName,
  obsTransitionalCarve]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (pack.rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites))
      = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

section atoms
variable {ρ : Env}

theorem eval_holds_yes {f : Nat} : eval ρ (holds f) = .yes ↔ ρ.bool f = some true := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_holds_no {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_fails_yes {f : Nat} : eval ρ (fails f) = .yes ↔ ρ.bool f = some false := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_fails_no {f : Nat} : eval ρ (fails f) = .no ↔ ρ.bool f = some true := by
  simp only [fails, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_lt_yes {f : Nat} {n : Int} :
    eval ρ (.cmp .lt f n) = .yes ↔ ∃ k, ρ.int f = some k ∧ k < n := by
  simp only [eval]
  cases h : ρ.int f with
  | none => simp [atom]
  | some k => by_cases hk : k < n <;> simp [atom, Tri.ofBool, CmpOp.test, hk]

end atoms

theorem anyExc_yes_of_exempt {ρ : Env} (h : exempt ρ) :
    anyExc ρ authorisation.exceptions = .yes := by
  rw [anyExc_eq_yes_iff]
  rcases h with h1 | h1 | ⟨h1, h2, h3⟩ | ⟨h1, h2, h3, h4⟩
  · exact ⟨authorisedCasp, by simp [authorisation],
      by simp only [authorisedCasp, Exception.value, eval_holds_yes.2 h1]⟩
  · exact ⟨art60Entity, by simp [authorisation],
      by simp only [art60Entity, Exception.value, eval_holds_yes.2 h1]⟩
  · refine ⟨reverseSolicitation, by simp [authorisation], ?_⟩
    simp only [reverseSolicitation, Exception.value]
    change evalAll ρ _ = .yes
    simp only [evalAll, eval_holds_yes.2 h1, eval_holds_yes.2 h2, eval_fails_yes.2 h3]; rfl
  · refine ⟨transitional, by simp [authorisation], ?_⟩
    simp only [transitional, Exception.value]
    change evalAll ρ _ = .yes
    simp only [evalAll, eval_holds_yes.2 h1, eval_lt_yes.2 h2, eval_holds_yes.2 h3,
      eval_fails_yes.2 h4]; rfl

/-- **An exempt provider never violates Art 59(1).** -/
theorem exempt_never_violates (ρ : Env) (h : exempt ρ) : authorisation.fires ρ = .no := by
  unfold Rule.fires
  rw [anyExc_yes_of_exempt h]
  cases Tri.and (eval ρ authorisation.applies) (eval ρ authorisation.violated) <;> rfl

theorem exception_yes {ρ : Env} {e : Exception} (he : e ∈ authorisation.exceptions)
    (hy : e.value ρ = .yes) : exempt ρ := by
  simp only [authorisation, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl
  · simp only [authorisedCasp, Exception.value, eval_holds_yes] at hy
    exact Or.inl hy
  · simp only [art60Entity, Exception.value, eval_holds_yes] at hy
    exact Or.inr (Or.inl hy)
  · simp only [reverseSolicitation, Exception.value] at hy
    change evalAll ρ _ = .yes at hy
    simp only [evalAll, Tri.and_eq_yes] at hy
    exact Or.inr (Or.inr (Or.inl
      ⟨eval_holds_yes.1 hy.1, eval_holds_yes.1 hy.2.1, eval_fails_yes.1 hy.2.2.1⟩))
  · simp only [transitional, Exception.value] at hy
    change evalAll ρ _ = .yes at hy
    simp only [evalAll, Tri.and_eq_yes] at hy
    exact Or.inr (Or.inr (Or.inr ⟨eval_holds_yes.1 hy.1, eval_lt_yes.1 hy.2.1,
      eval_holds_yes.1 hy.2.2.1, eval_fails_yes.1 hy.2.2.2.1⟩))

/-- The known facts `compliant` can rest on: for Art 59(1), not a crypto-asset service, not
within the Union, not provided, or exempt; and for Art 59(5), the person is a CASP or does not
suggest that it is one. -/
def knownBasis (ρ : Env) : Prop :=
  (ρ.bool isCryptoAssetService = some false ∨ ρ.bool withinUnion = some false ∨
    ρ.bool provides = some false ∨ exempt ρ) ∧
  (ρ.bool isCasp = some true ∨ ρ.bool suggestsCasp = some false)

/-- **Fail closed.** `compliant` only ever rests on known facts that the text makes decisive. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h authorisation (by simp [pack])
  have hg := compliant_all_rules_no pack ρ h nameRestriction (by simp [pack])
  refine ⟨?_, ?_⟩
  · unfold Rule.fires at hf
    rcases Tri.and_eq_no.1 hf with hav | hx
    · rcases Tri.and_eq_no.1 hav with ha | hv
      · simp only [authorisation, applies, eval, evalAll, Tri.and_eq_no, eval_holds_no,
          reduceCtorEq, or_false] at ha
        rcases ha with h1 | h1
        · exact Or.inl h1
        · exact Or.inr (Or.inl h1)
      · simp only [authorisation, violated, eval_holds_no] at hv
        exact Or.inr (Or.inr (Or.inl hv))
    · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
      exact Or.inr (Or.inr (Or.inr (exception_yes he hy)))
  · unfold Rule.fires at hg
    simp only [nameRestriction, anyExc, Tri.not, Tri.and_eq_no, eval_fails_no, eval_holds_no,
      reduceCtorEq, or_false] at hg
    exact hg

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-- **The transitional regime has ended.** For a service dated on or after 1 July 2026 the
Art 143(3) exception is never `yes`, whatever else is known. -/
theorem transitional_ends (ρ : Env) (d : Int) (hd : ρ.int serviceDateYmd = some d)
    (h : transitionalEnd ≤ d) : transitional.value ρ ≠ .yes := by
  intro hy
  simp only [transitional, Exception.value] at hy
  change evalAll ρ _ = .yes at hy
  simp only [evalAll, Tri.and_eq_yes] at hy
  obtain ⟨k, hk, hlt⟩ := eval_lt_yes.1 hy.2.1
  rw [hd] at hk
  cases hk
  exact absurd hlt (Int.not_lt.2 h)

/-- **Solicitation defeats reverse solicitation.** A firm known to solicit in the Union never
gets the Art 61 exemption. -/
theorem solicitation_defeats_reverse_solicitation (ρ : Env)
    (h : ρ.bool firmSolicits = some true) : reverseSolicitation.value ρ = .no := by
  simp only [reverseSolicitation, Exception.value]
  change evalAll ρ _ = .no
  have h3 : eval ρ (fails firmSolicits) = .no := eval_fails_no.2 h
  simp only [evalAll, h3]
  cases eval ρ (holds thirdCountryFirm) <;> cases eval ρ (holds clientOwnInitiative) <;> rfl

/-! ## Worked examples -/

/-- An unauthorised exchange in the Union, after the transitional regime: `violation`. -/
def exUnauthorised : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, false), (8, true),
    (10, true), (11, false), (12, false), (13, false)] [] [(9, 20261216)]

/-- The same exchange in March 2026, its Member State's regime still running: no Art 59(1)
finding, and the name rule is satisfied: `compliant`. -/
def exTransitional : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (8, true), (10, true), (11, false), (12, false),
    (13, false)] [] [(9, 20260315)]

/-- A third-country firm serving a Union client who approached it, solicitation unknown:
`escalate`. -/
def exReverseUnknown : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, true), (6, true),
    (8, false), (12, false), (13, false)] [] []

/-- An unauthorised person calling itself a crypto-asset service provider, providing nothing:
`violation` of Art 59(5). -/
def exName : Env := Env.ofLists [(2, false), (12, false), (13, true)] [] []

theorem exUnauthorised_violation : pack.verdict exUnauthorised = .violation := by decide
theorem exTransitional_compliant : pack.verdict exTransitional = .compliant := by decide
theorem exReverseUnknown_escalate : pack.verdict exReverseUnknown = .escalate := by decide
theorem exName_violation : pack.verdict exName = .violation := by decide

end Lexcore.EU.MiCA.Art59

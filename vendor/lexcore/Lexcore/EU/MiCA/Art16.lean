import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32023R1114

/-!
# EU: MiCA (Regulation (EU) 2023/1114), Title III, Article 16: who may offer an asset-referenced token

Source: `corpus/eurlex/32023R1114.jsonl` (EUR-Lex via Cellar, consolidated version
02023R1114-20240109, reuse under Commission Decision 2011/833/EU). Every provision used below is
a generated, pinned `Lexcore.Corpus.Eurlex.Celex32023R1114` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

* **The restriction**, Art 16(1) first subparagraph: a person must not make an offer to the
  public, or seek the admission to trading, of an asset-referenced token (ART) within the Union,
  unless it is the issuer and is either authorised under Article 21 (point (a)) or a credit
  institution that complies with Article 17 (point (b)).
* **Issuer consent**, Art 16(1) second subparagraph: other persons may offer or seek admission
  with the issuer's written consent.
* **The two exemptions of Art 16(2)**: small issuers (12-month average outstanding value never
  above EUR 5 000 000, issuer not linked to a network of exempt issuers) and offers addressed
  solely to, and tokens holdable only by, qualified investors.
* **The transitional regimes of Art 143(4) and (5)** for issuers that issued ARTs under
  applicable law before 30 June 2024.

## What is not formalised (inputs or out of scope)

* The definition of an ART (Art 3(1)(6)) and the scope of MiCA (Art 2): one input fact.
* What Article 21 authorisation and Article 17 compliance require (white paper approval,
  notification): input facts. Articles 18 to 21 and 17(1)(a)-(b) are not encoded here.
* The consequential duties: Articles 27, 29 and 40 for consenting offerors, and the white paper
  and notification duty of Art 16(2) final subparagraph. They are separate obligations.
* Titles III's other chapters (Articles 22 to 47: reporting, conduct, reserve of assets,
  recovery and redemption, significant ARTs). See issue #7 for the list.

## Theorems

* `exempt_never_violates`: if any exemption route is known to apply, the restriction does not
  fire and the verdict is `compliant`, whatever else is unknown.
* `compliant_has_known_basis` (fail closed): `compliant` only rests on known facts that the text
  makes decisive; `nothing_known_escalates` is the extreme case.
* `compliant_stable`: learning more facts never turns `compliant` into anything else.
* `small_issuer_threshold`: the Art 16(2)(a) limit is inclusive at EUR 5 000 000 and fails one
  cent above it.
* `citations_pinned`, `rule_cites_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.MiCA.Art16

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

/-- Every provision this module rests on, with the hash read when it was written. -/
@[citations] def citations : List Pin := [
  pin Celex32023R1114.art3_1_6 "c342a543c57c6ecf9e481e8f3a82524cc4329341955ef9fa3974245d6cb8d58a",
  pin Celex32023R1114.art16_1 "f653387220e491bd24eb56150878c7c73d3fcea6aeef392e7d7f3c230666ed60",
  pin Celex32023R1114.art16_1_a "3386288cfb9f6260973588d8265d63617b919545310e11dc9a7303ddf7f3dd7a",
  pin Celex32023R1114.art16_1_b "0bf10b9bc6906db11f029cc7eb561bfa2cfae5a09a43030c888afe85805c6d0f",
  pin Celex32023R1114.art16_2 "ddcbddbb10104355effdeff9285e531cf8c88e7a5eb457afbc4aff281aca3a55",
  pin Celex32023R1114.art16_2_a "97d3f83d1bb5ce44e22925a9118200e67210032037866b834e2c073ce21e3df7",
  pin Celex32023R1114.art16_2_b "489c31f5bf588a45d1466194b0086a702ad5b17e1263e9a16da1062fb170d27a",
  pin Celex32023R1114.art17_1 "4e374ca475da17b9672230c69d64eaf605fd374b1a132720cf84dc90786d234e",
  pin Celex32023R1114.art17_4 "69e424eb519c5dbc082ff9f5e2800f273d9ee6ee17825c83752e5a54778150cb",
  pin Celex32023R1114.art143_4 "011767bc3792012e39ba52ece49ac127d7bd4b4871cc61d074a04be923bd3b52",
  pin Celex32023R1114.art143_5 "0e56099856cd8ac444097f84d68da34ae30d174d26f2b6576fd5870d5a0bf036"
]

/-! ## Facts

Every fact is three-valued (unknown when absent) and has no default. Money is in euro cents. -/

/-- The crypto-asset is an asset-referenced token within the scope of MiCA (Art 3(1)(6), Art 2). -/
def isArt : Nat := 0
/-- The offer to the public, or the admission to trading sought, is within the Union (Art 16(1)). -/
def withinUnion : Nat := 1
/-- The person makes an offer to the public of the ART, or seeks its admission to trading. -/
def offersOrSeeksAdmission : Nat := 2
/-- The person is the issuer of the ART (Art 16(1)). -/
def isIssuer : Nat := 3
/-- The person is a legal person or other undertaking established in the Union and authorised
under Article 21 by its home competent authority (Art 16(1)(a), with Art 16(1) third
subparagraph for undertakings that are not legal persons). -/
def authorisedArt21 : Nat := 4
/-- The person is a credit institution that complies with Article 17 (Art 16(1)(b), Art 17(1)). -/
def creditInstitutionArt17 : Nat := 5
/-- The person has the written consent of the issuer (Art 16(1) second subparagraph). -/
def issuerWrittenConsent : Nat := 6
/-- The highest 12-month average outstanding value of the ART issued by the issuer, calculated
at the end of each calendar day, in euro cents (Art 16(2)(a)). -/
def avgOutstandingEurCents : Nat := 7
/-- The issuer is linked to a network of other exempt issuers (Art 16(2)(a)). -/
def linkedToExemptNetwork : Nat := 8
/-- The offer to the public is addressed solely to qualified investors (Art 16(2)(b)). -/
def addressedSolelyToQIs : Nat := 9
/-- The ART can only be held by qualified investors (Art 16(2)(b)). -/
def heldOnlyByQIs : Nat := 10
/-- The person is an issuer, other than a credit institution, that issued the ART in accordance
with applicable law before 30 June 2024 and applied for authorisation before 30 July 2024
(Art 143(4)). -/
def transitional143_4 : Nat := 11
/-- That authorisation under Article 21 has been granted or refused (Art 143(4)). -/
def art21Decided : Nat := 12
/-- The person is a credit institution that issued the ART in accordance with applicable law
before 30 June 2024 and notified its competent authority under Art 17(1) before 30 July 2024
(Art 143(5)). -/
def transitional143_5 : Nat := 13
/-- That crypto-asset white paper has been approved or has failed to be approved under Article
17 (Art 143(5)). -/
def art17Decided : Nat := 14

def facts : List FactDecl := [
  ⟨"token.is_asset_referenced_token", .bool⟩, ⟨"offer.within_union", .bool⟩,
  ⟨"person.offers_or_seeks_admission", .bool⟩, ⟨"person.is_issuer", .bool⟩,
  ⟨"person.authorised_art21", .bool⟩, ⟨"person.credit_institution_complying_art17", .bool⟩,
  ⟨"person.issuer_written_consent", .bool⟩, ⟨"issuer.avg_outstanding_12m_eur_cents", .int⟩,
  ⟨"issuer.linked_to_exempt_network", .bool⟩, ⟨"offer.solely_to_qualified_investors", .bool⟩,
  ⟨"token.held_only_by_qualified_investors", .bool⟩, ⟨"transitional.art143_4_eligible", .bool⟩,
  ⟨"transitional.art21_decided", .bool⟩, ⟨"transitional.art143_5_eligible", .bool⟩,
  ⟨"transitional.art17_white_paper_decided", .bool⟩]

/-- `f` is true. -/
def holds (f : Nat) : Cond := .bool f true

/-- `f` is false. -/
def fails (f : Nat) : Cond := .bool f false

/-- EUR 5 000 000 in cents: the Art 16(2)(a) limit. -/
def smallIssuerLimitCents : Int := 500000000

/-! ## The restriction and its exemptions -/

/-- Art 16(1): an ART, within the Union. -/
def applies : Cond := .all [holds isArt, holds withinUnion]

/-- The restricted act: an offer to the public, or seeking admission to trading. -/
def violated : Cond := holds offersOrSeeksAdmission

/-- Art 16(1)(a): the issuer, authorised under Article 21. -/
def authorisedIssuer : Exception where
  id := "art16-1-a-authorised-issuer"
  status := .encoded
  «when» := some (.all [holds isIssuer, holds authorisedArt21])
  cites := [Celex32023R1114.art16_1.id, Celex32023R1114.art16_1_a.id]

/-- Art 16(1)(b) with Art 17(1): the issuer, a credit institution that complies with Article 17. -/
def creditInstitution : Exception where
  id := "art16-1-b-credit-institution"
  status := .encoded
  «when» := some (.all [holds isIssuer, holds creditInstitutionArt17])
  cites := [Celex32023R1114.art16_1.id, Celex32023R1114.art16_1_b.id, Celex32023R1114.art17_1.id]

/-- Art 16(1) second subparagraph: another person, with the issuer's written consent. -/
def issuerConsent : Exception where
  id := "art16-1-consent-of-issuer"
  status := .encoded
  «when» := some (holds issuerWrittenConsent)
  cites := [Celex32023R1114.art16_1.id]

/-- Art 16(2)(a): small issuer. -/
def smallIssuer : Exception where
  id := "art16-2-a-small-issuer"
  status := .encoded
  «when» := some (.all [.cmp .le avgOutstandingEurCents smallIssuerLimitCents,
    fails linkedToExemptNetwork])
  cites := [Celex32023R1114.art16_2.id, Celex32023R1114.art16_2_a.id]

/-- Art 16(2)(b): qualified investors only. -/
def qualifiedInvestors : Exception where
  id := "art16-2-b-qualified-investors"
  status := .encoded
  «when» := some (.all [holds addressedSolelyToQIs, holds heldOnlyByQIs])
  cites := [Celex32023R1114.art16_2.id, Celex32023R1114.art16_2_b.id]

/-- Art 143(4): transitional regime for issuers other than credit institutions. -/
def transitionalIssuer : Exception where
  id := "art143-4-transitional-issuer"
  status := .encoded
  «when» := some (.all [holds transitional143_4, fails art21Decided])
  cites := [Celex32023R1114.art143_4.id]

/-- Art 143(5): transitional regime for credit institutions. -/
def transitionalCreditInstitution : Exception where
  id := "art143-5-transitional-credit-institution"
  status := .encoded
  «when» := some (.all [holds transitional143_5, fails art17Decided])
  cites := [Celex32023R1114.art143_5.id]

/-- The Art 16(1) restriction with its exemption routes. -/
def restriction : Rule where
  id := "eu.mica.art16.1"
  title := "Offer to the public or admission to trading of an asset-referenced token"
  cites := [Celex32023R1114.art16_1.id, Celex32023R1114.art3_1_6.id]
  status := .draft
  applies := applies
  violated := violated
  exceptions := [authorisedIssuer, creditInstitution, issuerConsent, smallIssuer,
    qualifiedInvestors, transitionalIssuer, transitionalCreditInstitution]

/-- The formal model: one rule. `requireApproved := false`, as in `Lexcore.UK.FSMA.S21`. -/
def pack : Pack where
  id := "eu-mica-art16"
  facts := facts
  requireApproved := false
  rules := [restriction]

/-- Some exemption route is known to apply. -/
def exempt (ρ : Env) : Prop :=
  (ρ.bool isIssuer = some true ∧ ρ.bool authorisedArt21 = some true) ∨
  (ρ.bool isIssuer = some true ∧ ρ.bool creditInstitutionArt17 = some true) ∨
  ρ.bool issuerWrittenConsent = some true ∨
  ((∃ k, ρ.int avgOutstandingEurCents = some k ∧ k ≤ smallIssuerLimitCents) ∧
    ρ.bool linkedToExemptNetwork = some false) ∨
  (ρ.bool addressedSolelyToQIs = some true ∧ ρ.bool heldOnlyByQIs = some true) ∨
  (ρ.bool transitional143_4 = some true ∧ ρ.bool art21Decided = some false) ∨
  (ρ.bool transitional143_5 = some true ∧ ρ.bool art17Decided = some false)

/-! ## Observations -/

@[observation] def obsArtDefinition : Observation where
  id := "eu.mica.art16.asset-referenced-token"
  kind := .definitionDependency
  provision := Celex32023R1114.art3_1_6
  sha256 := "c342a543c57c6ecf9e481e8f3a82524cc4329341955ef9fa3974245d6cb8d58a"
  quote := "a type of crypto-asset that is not an electronic money token and that purports to maintain a stable value by referencing another value or right or a combination thereof"
  interpretation := "Whether the crypto-asset is an ART, and whether it is within MiCA at all (the exclusions of Art 2), is one input fact. The model does not classify tokens."
  alternatives := [
    { reading := "Encode the Art 3(1)(6) test as facts (stable value purpose, reference to another value or right, not an e-money token)."
      rejectedBecause := "\"Purports to maintain a stable value\" is a question of fact and presentation that the text does not reduce to observable conditions; splitting it would suggest a precision the definition does not have." }]
  effect := "Fact `isArt` (index 0) is part of `applies`; unknown makes the rule escalate unless an exemption is known."
  affects := [``isArt, ``applies]

@[observation] def obsRestriction : Observation where
  id := "eu.mica.art16.restriction"
  kind := .scope
  provision := Celex32023R1114.art16_1
  sha256 := "f653387220e491bd24eb56150878c7c73d3fcea6aeef392e7d7f3c230666ed60"
  quote := "A person shall not make an offer to the public, or seek the admission to trading, of an asset-referenced token, within the Union, unless that person is the issuer of that asset-referenced token and is:"
  interpretation := "The restriction binds any person, not only issuers. It applies to an ART within the Union; the restricted act is an offer to the public or seeking admission to trading. The \"unless\" limb is two exceptions, each requiring the person to be the issuer and to meet point (a) or point (b)."
  alternatives := [
    { reading := "Read \"within the Union\" as a condition on the person (established in the Union) rather than on the offer or admission."
      rejectedBecause := "The phrase follows the offer and the admission in the sentence; establishment in the Union is a separate requirement of point (a) (\"established in the Union\")." }]
  effect := "`applies` = all [isArt, withinUnion]; `violated` = offersOrSeeksAdmission; exceptions `authorisedIssuer` and `creditInstitution` both require `isIssuer`."
  affects := [``withinUnion, ``offersOrSeeksAdmission, ``applies, ``violated, ``authorisedIssuer,
    ``creditInstitution]

@[observation] def obsAuthorised : Observation where
  id := "eu.mica.art16.authorised-issuer"
  kind := .carveOut
  provision := Celex32023R1114.art16_1_a
  sha256 := "3386288cfb9f6260973588d8265d63617b919545310e11dc9a7303ddf7f3dd7a"
  quote := "a legal person or other undertaking that is established in the Union and has been authorised in accordance with Article 21 by the competent authority of its home Member State"
  interpretation := "Point (a) is one input fact: the person is established in the Union and authorised under Article 21 (whose procedure, Articles 18 to 21, is not encoded). For an undertaking that is not a legal person, the fact also covers the third subparagraph of Art 16(1): its legal form gives equivalent protection and it is under equivalent prudential supervision."
  alternatives := [
    { reading := "Separate facts for establishment, authorisation and the legal-form condition."
      rejectedBecause := "Authorisation under Article 21 is granted only to an applicant that meets them; the text makes the three cumulative, so one fact loses no verdict, and the model keeps the competent authority's assessment outside." }]
  effect := "Exception `authorisedIssuer` = all [isIssuer, authorisedArt21]."
  affects := [``authorisedArt21, ``authorisedIssuer]

@[observation] def obsLegalForm : Observation where
  id := "eu.mica.art16.other-undertakings-legal-form"
  kind := .carveOut
  provision := Celex32023R1114.art16_1
  sha256 := "f653387220e491bd24eb56150878c7c73d3fcea6aeef392e7d7f3c230666ed60"
  quote := "other undertakings may issue asset-referenced tokens only if their legal form ensures a level of protection for third parties’ interests equivalent to that afforded by legal persons"
  interpretation := "The proviso limits point (a) for undertakings that are not legal persons. It is folded into `authorisedArt21`: such an undertaking satisfies point (a) only if the proviso is met."
  alternatives := [
    { reading := "Model the proviso as a separate rule that an unqualified undertaking breaches by issuing."
      rejectedBecause := "The text attaches the proviso to point (a) (\"For the purposes of point (a) of the first subparagraph\"); it narrows the authorisation route rather than creating a second prohibition." }]
  effect := "No separate fact; `authorisedArt21` is false for an undertaking that fails the proviso."
  affects := [``authorisedArt21]

@[observation] def obsCreditInstitution : Observation where
  id := "eu.mica.art16.credit-institution"
  kind := .crossReference
  provision := Celex32023R1114.art16_1_b
  sha256 := "0bf10b9bc6906db11f029cc7eb561bfa2cfae5a09a43030c888afe85805c6d0f"
  quote := "a credit institution that complies with Article 17."
  interpretation := "Point (b) is one input fact: the person is a credit institution and complies with Article 17 (an approved white paper and a notification at least 90 working days before first issue, Art 17(1)(a)-(b)). What Article 17 requires is not encoded."
  alternatives := [
    { reading := "Encode Art 17(1)(a) and (b) as facts here."
      rejectedBecause := "Article 17 is its own set of procedural conditions (with RTS under Art 17(8)); it belongs to a separate formalisation that would feed this fact." }]
  effect := "Exception `creditInstitution` = all [isIssuer, creditInstitutionArt17]."
  affects := [``creditInstitutionArt17, ``creditInstitution]

@[observation] def obsArt17_4 : Observation where
  id := "eu.mica.art16.credit-institutions-not-subject-to-art16"
  kind := .ambiguity
  provision := Celex32023R1114.art17_4
  sha256 := "69e424eb519c5dbc082ff9f5e2800f273d9ee6ee17825c83752e5a54778150cb"
  quote := "A credit institution that issues asset-referenced tokens, including significant asset-referenced tokens, shall not be subject to Articles 16, 18, 20, 21, 24, 35, 41 and 42."
  interpretation := "Art 17(4) and Art 16(1)(b) overlap: a credit institution issuer is outside Article 16, but Art 17(1) permits an offer of its ART only \"if\" it meets Art 17(1)(a)-(b). The model reaches the same place through Art 16(1)(b): a credit institution issuer is exempt exactly when it complies with Article 17. A credit institution that does not comply with Article 17 is reported under this rule, though the duty it breaches is, on this reading, Art 17(1)."
  alternatives := [
    { reading := "A credit institution issuer is wholly outside the model (scope `no`), whatever its compliance with Article 17."
      rejectedBecause := "Art 17(1) still conditions the offer (\"may be offered to the public or admitted to trading if the credit institution\"); dropping credit institutions would report `notApplicable` for an offer Art 17(1) does not permit." }]
  effect := "No extra fact; `creditInstitution` carries both readings. Flagged for legal review."
  affects := [``creditInstitution]

@[observation] def obsConsent : Observation where
  id := "eu.mica.art16.consent-of-issuer"
  kind := .ambiguity
  provision := Celex32023R1114.art16_1
  sha256 := "f653387220e491bd24eb56150878c7c73d3fcea6aeef392e7d7f3c230666ed60"
  quote := "Notwithstanding the first subparagraph, upon the written consent of the issuer of an asset-referenced token, other persons may offer to the public or seek the admission to trading of that asset-referenced token."
  interpretation := "A person other than the issuer is outside the restriction when it has the issuer's written consent. The model does not also require the consenting issuer to be authorised: the text does not say so. The duty of such persons to comply with Articles 27, 29 and 40 is a separate obligation, not a condition of the consent route, and is not encoded."
  alternatives := [
    { reading := "The consent route is available only if the issuer itself is authorised under Article 21 or is a credit institution complying with Article 17."
      rejectedBecause := "Not in the words of the subparagraph. It may follow from the scheme of Title III (an issuer that is not authorised cannot lawfully offer, so arguably cannot license others); flagged for legal review rather than encoded." },
    { reading := "Compliance with Articles 27, 29 and 40 is a condition of the consent route."
      rejectedBecause := "The text states it as a separate sentence (\"Those persons shall comply with\"), not as a proviso on the permission." }]
  effect := "Exception `issuerConsent` = issuerWrittenConsent."
  affects := [``issuerWrittenConsent, ``issuerConsent]

@[observation] def obsSmallIssuer : Observation where
  id := "eu.mica.art16.small-issuer"
  kind := .carveOut
  provision := Celex32023R1114.art16_2_a
  sha256 := "97d3f83d1bb5ce44e22925a9118200e67210032037866b834e2c073ce21e3df7"
  quote := "over a period of 12 months, calculated at the end of each calendar day, the average outstanding value of the asset-referenced token issued by an issuer never exceeds EUR 5 000 000"
  interpretation := "The exemption holds when the highest 12-month average outstanding value, computed daily, is at most EUR 5 000 000 (inclusive: \"never exceeds\"), and the issuer is not linked to a network of other exempt issuers. The input is that maximum, in euro cents; converting another official currency to its \"equivalent amount\" and computing the rolling average are done outside the model."
  alternatives := [
    { reading := "Test only the current 12-month average."
      rejectedBecause := "The text says \"never exceeds\": a single day above the limit within the period defeats the exemption." },
    { reading := "Treat the limit as exclusive (below EUR 5 000 000)."
      rejectedBecause := "\"Never exceeds\" admits a value equal to the limit." }]
  effect := "Exception `smallIssuer` = all [avgOutstandingEurCents ≤ 500 000 000, not linkedToExemptNetwork]."
  affects := [``avgOutstandingEurCents, ``linkedToExemptNetwork, ``smallIssuer,
    ``smallIssuerLimitCents]

@[observation] def obsNetwork : Observation where
  id := "eu.mica.art16.network-of-exempt-issuers"
  kind := .ambiguity
  provision := Celex32023R1114.art16_2_a
  sha256 := "97d3f83d1bb5ce44e22925a9118200e67210032037866b834e2c073ce21e3df7"
  quote := "the issuer is not linked to a network of other exempt issuers"
  interpretation := "\"Linked to a network of other exempt issuers\" is not defined in MiCA. It is an input fact."
  alternatives := [
    { reading := "Read \"linked\" as \"in the same group\" (the consolidation sense of group)."
      rejectedBecause := "MiCA uses \"group\" and \"close links\" elsewhere; it chose a different, undefined phrase here, so importing either definition would add words." }]
  effect := "Fact `linkedToExemptNetwork` (index 8)."
  affects := [``linkedToExemptNetwork, ``smallIssuer]

@[observation] def obsQualifiedInvestors : Observation where
  id := "eu.mica.art16.qualified-investors"
  kind := .carveOut
  provision := Celex32023R1114.art16_2_b
  sha256 := "489c31f5bf588a45d1466194b0086a702ad5b17e1263e9a16da1062fb170d27a"
  quote := "the offer to the public of the asset-referenced token is addressed solely to qualified investors and the asset-referenced token can only be held by such qualified investors."
  interpretation := "Two cumulative facts: the offer is addressed solely to qualified investors, and the token can only be held by them. \"Qualified investors\" is the Art 3(1)(30) definition (by reference to Directive 2014/65/EU), applied outside the model."
  alternatives := [
    { reading := "The exemption also covers seeking admission to trading addressed to qualified investors."
      rejectedBecause := "Point (b) speaks only of \"the offer to the public\"; it still disapplies all of paragraph 1, so the model applies it to the restriction as a whole, but the fact asks about the offer." }]
  effect := "Exception `qualifiedInvestors` = all [addressedSolelyToQIs, heldOnlyByQIs]."
  affects := [``addressedSolelyToQIs, ``heldOnlyByQIs, ``qualifiedInvestors]

@[observation] def obsWhitePaperDuty : Observation where
  id := "eu.mica.art16.exempt-issuer-white-paper"
  kind := .scope
  provision := Celex32023R1114.art16_2
  sha256 := "ddcbddbb10104355effdeff9285e531cf8c88e7a5eb457afbc4aff281aca3a55"
  quote := "Where this paragraph applies, issuers of asset-referenced tokens shall draw up a crypto-asset white paper as provided for in Article 19 and notify that crypto-asset white paper"
  interpretation := "An issuer exempt under Art 16(2) must still draw up and notify a white paper. That is a separate duty; it is not a condition of the exemption and is not encoded here."
  alternatives := [
    { reading := "Make the white paper and its notification a condition of the Art 16(2) exemption."
      rejectedBecause := "The paragraph first disapplies paragraph 1 (\"Paragraph 1 shall not apply where\") and then imposes the duty on issuers to whom it applies; the duty presupposes the exemption rather than conditioning it." }]
  effect := "None on the restriction; a separate rule would be needed for the white paper duty."
  affects := [``smallIssuer, ``qualifiedInvestors]

@[observation] def obsTransitional : Observation where
  id := "eu.mica.art16.transitional-art143-4"
  kind := .temporal
  provision := Celex32023R1114.art143_4
  sha256 := "011767bc3792012e39ba52ece49ac127d7bd4b4871cc61d074a04be923bd3b52"
  quote := "may continue to do so until they are granted or refused an authorisation pursuant to Article 21, provided that they apply for authorisation before 30 July 2024."
  interpretation := "An issuer (not a credit institution) that issued the ART under applicable law before 30 June 2024 and applied before 30 July 2024 is outside the restriction until its Article 21 authorisation is granted or refused. \"Continue to do so\" is read as continuing to offer and to seek admission of the ART it issued. The dates are folded into the eligibility fact; the end of the regime is the fact `art21Decided`."
  alternatives := [
    { reading := "\"Continue to do so\" covers only issuing, not offering to the public or seeking admission."
      rejectedBecause := "Issuing an ART to the public is ordinarily an offer to the public; reading the regime as not covering the offer would leave it without effect for the conduct Art 16(1) restricts. Flagged for legal review." }]
  effect := "Exception `transitionalIssuer` = all [transitional143_4, not art21Decided]."
  affects := [``transitional143_4, ``art21Decided, ``transitionalIssuer]

@[observation] def obsTransitionalCI : Observation where
  id := "eu.mica.art16.transitional-art143-5"
  kind := .temporal
  provision := Celex32023R1114.art143_5
  sha256 := "0e56099856cd8ac444097f84d68da34ae30d174d26f2b6576fd5870d5a0bf036"
  quote := "may continue to do so until the crypto-asset white paper has been approved or has failed to be approved pursuant to Article 17"
  interpretation := "The credit-institution counterpart of Art 143(4): eligibility (issued under applicable law before 30 June 2024, notified before 30 July 2024) is one fact; the regime ends when the white paper is approved or fails to be approved."
  effect := "Exception `transitionalCreditInstitution` = all [transitional143_5, not art17Decided]."
  affects := [``transitional143_5, ``art17Decided, ``transitionalCreditInstitution]

@[observation] def obsArt17_4Carve : Observation where
  id := "eu.mica.art16.art17-4-carve-out"
  kind := .carveOut
  provision := Celex32023R1114.art17_4
  sha256 := "69e424eb519c5dbc082ff9f5e2800f273d9ee6ee17825c83752e5a54778150cb"
  quote := "shall not be subject to Articles 16, 18, 20, 21, 24, 35, 41 and 42."
  interpretation := "The Art 17(4) carve-out from Article 16 is handled by exception `creditInstitution` (Art 16(1)(b) with Art 17); `eu.mica.art16.credit-institutions-not-subject-to-art16` records why it is not a separate scope exclusion. The other articles it lists are outside this module."
  effect := "Exception `creditInstitution`."
  affects := [``creditInstitution]

@[observation] def obsTransitionalCarve : Observation where
  id := "eu.mica.art16.art143-4-carve-out"
  kind := .carveOut
  provision := Celex32023R1114.art143_4
  sha256 := "011767bc3792012e39ba52ece49ac127d7bd4b4871cc61d074a04be923bd3b52"
  quote := "provided that they apply for authorisation before 30 July 2024."
  interpretation := "Art 143(4) is an exception to Art 16(1). Its limits are each part of the encoding: \"other than credit institutions\", issuance before 30 June 2024 and the proviso (application before 30 July 2024) are folded into `transitional143_4`; the end of the regime is `art21Decided`."
  effect := "Exception `transitionalIssuer`."
  affects := [``transitionalIssuer, ``transitional143_4]

@[observation] def obsTransitionalCICarve : Observation where
  id := "eu.mica.art16.art143-5-carve-out"
  kind := .carveOut
  provision := Celex32023R1114.art143_5
  sha256 := "0e56099856cd8ac444097f84d68da34ae30d174d26f2b6576fd5870d5a0bf036"
  quote := "provided that they notify their competent authority pursuant to paragraph 1 of that Article before 30 July 2024."
  interpretation := "Art 143(5) is an exception to Art 16(1) for credit institutions. Issuance before 30 June 2024 and the proviso (notification under Art 17(1) before 30 July 2024) are folded into `transitional143_5`; the end of the regime is `art17Decided`."
  effect := "Exception `transitionalCreditInstitution`."
  affects := [``transitionalCreditInstitution, ``transitional143_5]

/-- All observations of this module, in reading order. -/
def observations : List Observation := [
  obsArtDefinition, obsRestriction, obsAuthorised, obsLegalForm, obsCreditInstitution, obsArt17_4,
  obsConsent, obsSmallIssuer, obsNetwork, obsQualifiedInvestors, obsWhitePaperDuty,
  obsTransitional, obsTransitionalCI,
  obsArt17_4Carve, obsTransitionalCarve, obsTransitionalCICarve]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned :
    citesOnly citations (restriction.cites ++ restriction.exceptions.flatMap (·.cites)) = true := by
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

theorem eval_le_yes {f : Nat} {n : Int} :
    eval ρ (.cmp .le f n) = .yes ↔ ∃ k, ρ.int f = some k ∧ k ≤ n := by
  simp only [eval]
  cases h : ρ.int f with
  | none => simp [atom]
  | some k => by_cases hk : k ≤ n <;> simp [atom, Tri.ofBool, CmpOp.test, hk]

end atoms

theorem anyExc_yes_of_exempt {ρ : Env} (h : exempt ρ) :
    anyExc ρ restriction.exceptions = .yes := by
  rw [anyExc_eq_yes_iff]
  rcases h with ⟨h1, h2⟩ | ⟨h1, h2⟩ | h1 | ⟨h1, h2⟩ | ⟨h1, h2⟩ | ⟨h1, h2⟩ | ⟨h1, h2⟩
  · refine ⟨authorisedIssuer, by simp [restriction], ?_⟩
    simp only [authorisedIssuer, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2]; rfl
  · refine ⟨creditInstitution, by simp [restriction], ?_⟩
    simp only [creditInstitution, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2]; rfl
  · exact ⟨issuerConsent, by simp [restriction],
      by simp only [issuerConsent, Exception.value, eval_holds_yes.2 h1]⟩
  · refine ⟨smallIssuer, by simp [restriction], ?_⟩
    simp only [smallIssuer, Exception.value]
    change evalAll ρ _ = .yes
    simp only [evalAll, eval_le_yes.2 h1, eval_fails_yes.2 h2]; rfl
  · refine ⟨qualifiedInvestors, by simp [restriction], ?_⟩
    simp only [qualifiedInvestors, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_holds_yes.2 h2]; rfl
  · refine ⟨transitionalIssuer, by simp [restriction], ?_⟩
    simp only [transitionalIssuer, Exception.value, eval, evalAll, eval_holds_yes.2 h1,
      eval_fails_yes.2 h2]; rfl
  · refine ⟨transitionalCreditInstitution, by simp [restriction], ?_⟩
    simp only [transitionalCreditInstitution, Exception.value, eval, evalAll,
      eval_holds_yes.2 h1, eval_fails_yes.2 h2]; rfl

/-- **An exempt offer never violates.** If any exemption route is known to apply, the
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

/-- The facts that can make the model answer `compliant`, each known: not an ART, not within the
Union, no offer or admission sought, or an exemption route. -/
def knownBasis (ρ : Env) : Prop :=
  ρ.bool isArt = some false ∨ ρ.bool withinUnion = some false ∨
  ρ.bool offersOrSeeksAdmission = some false ∨ exempt ρ

theorem exception_yes {ρ : Env} {e : Exception} (he : e ∈ restriction.exceptions)
    (hy : e.value ρ = .yes) : exempt ρ := by
  simp only [restriction, List.mem_cons, List.not_mem_nil, or_false] at he
  rcases he with rfl | rfl | rfl | rfl | rfl | rfl | rfl
  · simp only [authorisedIssuer, Exception.value, eval, evalAll, Tri.and_eq_yes,
      eval_holds_yes] at hy
    exact Or.inl ⟨hy.1, hy.2.1⟩
  · simp only [creditInstitution, Exception.value, eval, evalAll, Tri.and_eq_yes,
      eval_holds_yes] at hy
    exact Or.inr (Or.inl ⟨hy.1, hy.2.1⟩)
  · simp only [issuerConsent, Exception.value, eval_holds_yes] at hy
    exact Or.inr (Or.inr (Or.inl hy))
  · simp only [smallIssuer, Exception.value] at hy
    change evalAll ρ _ = .yes at hy
    simp only [evalAll, Tri.and_eq_yes] at hy
    exact Or.inr (Or.inr (Or.inr (Or.inl
      ⟨eval_le_yes.1 hy.1, eval_fails_yes.1 hy.2.1⟩)))
  · simp only [qualifiedInvestors, Exception.value, eval, evalAll, Tri.and_eq_yes,
      eval_holds_yes] at hy
    exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl ⟨hy.1, hy.2.1⟩))))
  · simp only [transitionalIssuer, Exception.value, eval, evalAll, Tri.and_eq_yes] at hy
    exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl
      ⟨eval_holds_yes.1 hy.1, eval_fails_yes.1 hy.2.1⟩)))))
  · simp only [transitionalCreditInstitution, Exception.value, eval, evalAll,
      Tri.and_eq_yes] at hy
    exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr
      ⟨eval_holds_yes.1 hy.1, eval_fails_yes.1 hy.2.1⟩)))))

/-- **Fail closed.** `compliant` only ever rests on known facts that the text makes decisive. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) : knownBasis ρ := by
  have hf := compliant_all_rules_no pack ρ h restriction (by simp [pack])
  unfold Rule.fires at hf
  rcases Tri.and_eq_no.1 hf with hav | hx
  · rcases Tri.and_eq_no.1 hav with ha | hv
    · simp only [restriction, applies, eval, evalAll, Tri.and_eq_no, eval_holds_no,
        reduceCtorEq, or_false] at ha
      rcases ha with h1 | h1
      · exact Or.inl h1
      · exact Or.inr (Or.inl h1)
    · simp only [restriction, violated, eval_holds_no] at hv
      exact Or.inr (Or.inr (Or.inl hv))
  · obtain ⟨e, he, hy⟩ := anyExc_eq_yes_iff.1 (Tri.not_eq_no.1 hx)
    exact Or.inr (Or.inr (Or.inr (exception_yes he hy)))

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples (the model is not vacuous) -/

/-- An unauthorised non-issuer offers an ART to the public in the Union without consent; no
exemption applies: `violation`. -/
def exUnauthorised : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (4, false), (5, false), (6, false),
    (8, false), (9, false), (10, false), (11, false), (13, false)] [] [(7, 900000000)]

/-- Average outstanding value exactly EUR 5 000 000, not linked to a network: exempt. -/
def exAtLimit : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (8, false)] [] [(7, 500000000)]

/-- One cent above the limit, nothing else known: `escalate` (other routes are unknown). -/
def exAboveLimit : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (8, false)] [] [(7, 500000001)]

/-- An authorised issuer: `compliant`. -/
def exAuthorisedIssuer : Env := Env.ofLists [(3, true), (4, true)] [] []

theorem exUnauthorised_violation : pack.verdict exUnauthorised = .violation := by decide
theorem exAtLimit_compliant : pack.verdict exAtLimit = .compliant := by decide
theorem exAboveLimit_escalate : pack.verdict exAboveLimit = .escalate := by decide
theorem exAuthorisedIssuer_compliant : pack.verdict exAuthorisedIssuer = .compliant := by decide

/-- The Art 16(2)(a) limit is inclusive at EUR 5 000 000 and fails one cent above it. -/
theorem small_issuer_threshold :
    smallIssuer.value (Env.ofLists [(8, false)] [] [(7, 500000000)]) = .yes ∧
    smallIssuer.value (Env.ofLists [(8, false)] [] [(7, 500000001)]) = .no := by decide

end Lexcore.EU.MiCA.Art16

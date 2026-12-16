import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Ecfr.CFR17_230_502
import Lexcore.Corpus.Ecfr.CFR17_230_504
import Lexcore.Corpus.Ecfr.CFR17_230_508

/-!
# US: 17 CFR 230.504 (Rule 504), with 230.508: the exemption for offerings up to $10,000,000

Sources: `corpus/ecfr/17-CFR-230.504.jsonl` (eCFR, as of 2021-03-15), `17-CFR-230.502.jsonl`
(as of 2021-03-15) and `17-CFR-230.508.jsonl` (as of 2017-05-23), public domain. Every provision
used is a generated, pinned `Lexcore.Corpus.Ecfr` definition; `citations` pins their hashes.

## What is formalised

Whether the Rule 504 exemption is available for an offer or sale to one purchaser, as one rule
per reason it can fail. A rule *fires* when the exemption is unavailable for the reason it
names, so `compliant` = available on the known facts, `violation` = definitely unavailable,
`escalate` = it depends on unknown facts (as in `Lexcore.US.CFR17.Rule144Conditions`).

| rule | text |
|---|---|
| `us.504.a.ineligible_issuer` | (a)(1)-(3): reporting companies, investment companies, blank-check companies |
| `us.504.b2.aggregate_limit` | (b)(2): $10,000,000 less sales in the prior 12 months and during the offering |
| `us.504.b3.bad_actor` | (b)(3): disqualification under 230.506(d) |
| `us.504.b1.integration` | (b)(1) with 230.502(a) |
| `us.504.b1.general_solicitation` | (b)(1) with 230.502(c), unless a (b)(1)(i)-(iii) state route |
| `us.504.b1.resale_limits` | (b)(1) with 230.502(d), unless a (b)(1)(i)-(iii) state route |

230.508 (insignificant deviations) is an exception to the integration and resale rules. It can
never save a general-solicitation or aggregate-limit failure: 508(a)(2) deems those significant.

## What is not formalised (inputs)

The definitions of 230.501, the integration analysis of 230.152, what general solicitation and
reasonable care under 502(c)-(d) require, the 230.506(d) disqualification events, and the
contents of the state-law routes in (b)(1)(i)-(iii). Rule 504 conditions only the exemption; the
duty to file Form D (230.503) is not encoded.

## Theorems

* `aggregate_limit_exact`: $10,000,000 including prior sales is within the limit; one cent more
  is not.
* `deviation_never_saves_limit_or_solicitation`: 508 is not an exception to (b)(2) or 502(c).
* `state_route_clears_502cd`: a (b)(1)(i)-(iii) route clears 502(c) and 502(d).
* `compliant_needs_eligible_issuer`, `compliant_needs_known_limit`, `compliant_needs_no_bad_actor`
  (fail closed), `nothing_known_escalates`, `compliant_stable`.
* `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.US.CFR17.Rule504

open Lexcore
open Lexcore.Corpus.Ecfr

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin CFR17_230_504.s230_504_a "54a19da60cd88063a6d2d0cac1ed0afb17ab12c17f944469b7ba0bfee5f7cd7d",
  pin CFR17_230_504.s230_504_a_1 "633a504f03c49f9d88623d06a08c29437b3e01b2dbc45865f631c8edc64a6389",
  pin CFR17_230_504.s230_504_a_2 "b9a454be4da6053824474ed149b816cb6fa9fc78aa223df6c1582cb25096356d",
  pin CFR17_230_504.s230_504_a_3 "8400bdfd397ffbc439ced993b764d333f2e8af20a818fc463e02b35b537952ae",
  pin CFR17_230_504.s230_504_b_1 "b638f88e1e660469a9822c8f9310e8e44b7aa7cfaf8570a2ce7cc84754aae020",
  pin CFR17_230_504.s230_504_b_1_i "c6c593bdb04cca72ee2270e8d9e8a3f4e2818faac0c91cdfacb2faa56662a50f",
  pin CFR17_230_504.s230_504_b_1_ii "c22f626f5d7a7a00f757e2ee5dfb70be636ac9e981d213a5fe9cd99c35fec93f",
  pin CFR17_230_504.s230_504_b_1_iii "0713572e03290a459bdddfc42d7ec2ccaf429d49dbf729865d6f29b5f6f1085d",
  pin CFR17_230_504.s230_504_b_2 "c30b0bb0b0a882c31703284ce2ac8dabf0a50e21cee85581976b87fcc967abbb",
  pin CFR17_230_504.s230_504_b_2_instruction "632d91b9bcf832aa316db4666b52f59e56233a16bc16e7ca177eb47a5a78b4ad",
  pin CFR17_230_504.s230_504_b_3 "5d39266c176bc4690fb9c3fb868a41e74643b2cf3968505555a5d0564626f255",
  pin CFR17_230_502.s230_502_a "eeaa6e9103b39ccf67e9797c8d57558d001f201146b00b572f44bb274a007662",
  pin CFR17_230_502.s230_502_c "935e26bc059c74f83ecd8271554d9ee5db3d8ca85e7049174f160ec059494a52",
  pin CFR17_230_502.s230_502_d "6b2cf76cc7e41acb71a7ed11cedc376c1885ce025bd9b4339997217be0d5405d",
  pin CFR17_230_508.s230_508_a "166edfe647aebf7eb2e6ec5c8638fd57e8f8c99d3e60c6ff2a6fbf65e47fd3ce",
  pin CFR17_230_508.s230_508_a_1 "dc9f7b60e26600b5b5ca8f42b8ebb53e3ab789afd7a957a79336c82f790538ee",
  pin CFR17_230_508.s230_508_a_2 "7176d308a70cd9d4cfb28a7e2a89d2c54c3c20405a7ba4d8f2b2ec6b4eb4f4fb",
  pin CFR17_230_508.s230_508_a_3 "b189be40ba0f06b32666fd1078bfb415a5aee6f6115b17a2b1bf74c160423ab6",
  pin CFR17_230_508.s230_508_b "a70310aee81098e20b14ae7a7c822756d652fe772d87ecc9e5c6f5d5d266ed0e"
]

/-! ## Facts -/

/-- The issuer relies on Rule 504 for the offer or sale. -/
def reliesOn504 : Nat := 0
/-- The issuer is subject to the reporting requirements of section 13 or 15(d) ((a)(1)). -/
def issuerReporting : Nat := 1
/-- The issuer is an investment company ((a)(2)). -/
def investmentCompany : Nat := 2
/-- The issuer is a development stage company with no specific business plan or purpose, or
whose plan is a merger or acquisition with an unidentified company ((a)(3)). -/
def blankCheck : Nat := 3
/-- The aggregate offering price of this offering (230.501(c)) plus that of all securities sold
within the 12 months before its start and during it under 230.504 or in violation of section
5(a), in US cents ((b)(2)). -/
def aggregateCents : Nat := 4
/-- The issuer would be subject to disqualification under 230.506(d) ((b)(3)). -/
def badActor : Nat := 5
/-- The offering is not integrated with another offering so as to defeat the exemption
(230.502(a), 230.152). -/
def meets502a : Nat := 6
/-- No general solicitation or general advertising by the issuer or anyone on its behalf
(230.502(c)). -/
def meets502c : Nat := 7
/-- The resale limitations and reasonable care of 230.502(d) are met. -/
def meets502d : Nat := 8
/-- The offer or sale is made under one of the state routes of (b)(1)(i)-(iii). -/
def stateRoute : Nat := 9
/-- 230.508(a)(1): the failure did not pertain to a requirement directly intended to protect this
purchaser. -/
def notProtective : Nat := 10
/-- 230.508(a)(2): the failure was insignificant to the offering as a whole. -/
def insignificant : Nat := 11
/-- 230.508(a)(3): a good faith and reasonable attempt was made to comply. -/
def goodFaith : Nat := 12

def facts : List FactDecl := [
  ⟨"offering.relies_on_rule_504", .bool⟩, ⟨"issuer.reporting", .bool⟩,
  ⟨"issuer.investment_company", .bool⟩, ⟨"issuer.blank_check", .bool⟩,
  ⟨"offering.aggregate_with_prior_12m_usd_cents", .int⟩, ⟨"issuer.disqualified_506d", .bool⟩,
  ⟨"offering.meets_502a", .bool⟩, ⟨"offering.meets_502c", .bool⟩,
  ⟨"offering.meets_502d", .bool⟩, ⟨"offering.state_route_b1", .bool⟩,
  ⟨"deviation.not_directly_protective", .bool⟩, ⟨"deviation.insignificant", .bool⟩,
  ⟨"deviation.good_faith_attempt", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def notHolds (f : Nat) : Cond := .not (.bool f true)

/-- $10,000,000 in cents. -/
def limitCents : Int := 1000000000

/-- Every rule applies whenever the pack's scope does. -/
def always : Cond := .all []

/-! ## Rules -/

def scope : Cond := holds reliesOn504

/-- 230.508(a): an insignificant deviation does not lose the exemption for this purchaser. -/
def deviation508 : Exception where
  id := "508-insignificant-deviation"
  status := .encoded
  «when» := some (.all [holds notProtective, holds insignificant, holds goodFaith])
  cites := [CFR17_230_508.s230_508_a.id, CFR17_230_508.s230_508_a_1.id,
    CFR17_230_508.s230_508_a_2.id, CFR17_230_508.s230_508_a_3.id]

/-- (b)(1)(i)-(iii): 502(c) and 502(d) do not apply. -/
def stateRouteExc : Exception where
  id := "b1-state-route"
  status := .encoded
  «when» := some (holds stateRoute)
  cites := [CFR17_230_504.s230_504_b_1.id, CFR17_230_504.s230_504_b_1_i.id,
    CFR17_230_504.s230_504_b_1_ii.id, CFR17_230_504.s230_504_b_1_iii.id]

def ineligibleIssuer : Rule where
  id := "us.504.a.ineligible_issuer"
  title := "Rule 504 unavailable: reporting company, investment company or blank-check company"
  cites := [CFR17_230_504.s230_504_a.id, CFR17_230_504.s230_504_a_1.id,
    CFR17_230_504.s230_504_a_2.id, CFR17_230_504.s230_504_a_3.id]
  status := .draft
  applies := always
  violated := .any [holds issuerReporting, holds investmentCompany, holds blankCheck]

def aggregateLimit : Rule where
  id := "us.504.b2.aggregate_limit"
  title := "Rule 504 unavailable: aggregate offering price over $10,000,000 with prior 12 months"
  cites := [CFR17_230_504.s230_504_b_2.id, CFR17_230_504.s230_504_b_2_instruction.id]
  status := .draft
  applies := always
  violated := .cmp .gt aggregateCents limitCents

def badActorRule : Rule where
  id := "us.504.b3.bad_actor"
  title := "Rule 504 unavailable: issuer disqualified under 230.506(d)"
  cites := [CFR17_230_504.s230_504_b_3.id]
  status := .draft
  applies := always
  violated := holds badActor

def integration : Rule where
  id := "us.504.b1.integration"
  title := "Rule 504 unavailable: 230.502(a) not met"
  cites := [CFR17_230_504.s230_504_b_1.id, CFR17_230_502.s230_502_a.id]
  status := .draft
  applies := always
  violated := notHolds meets502a
  exceptions := [deviation508]

def solicitation : Rule where
  id := "us.504.b1.general_solicitation"
  title := "Rule 504 unavailable: general solicitation (230.502(c)) outside a state route"
  cites := [CFR17_230_504.s230_504_b_1.id, CFR17_230_502.s230_502_c.id]
  status := .draft
  applies := always
  violated := notHolds meets502c
  exceptions := [stateRouteExc]

def resale : Rule where
  id := "us.504.b1.resale_limits"
  title := "Rule 504 unavailable: 230.502(d) not met outside a state route"
  cites := [CFR17_230_504.s230_504_b_1.id, CFR17_230_502.s230_502_d.id]
  status := .draft
  applies := always
  violated := notHolds meets502d
  exceptions := [stateRouteExc, deviation508]

def rules : List Rule :=
  [ineligibleIssuer, aggregateLimit, badActorRule, integration, solicitation, resale]

def pack : Pack where
  id := "us-rule-504"
  facts := facts
  scope := scope
  requireApproved := false
  rules := rules

/-! ## Observations -/

@[observation] def obsMeaning : Observation where
  id := "us.cfr17.rule504.availability"
  kind := .scope
  provision := CFR17_230_504.s230_504_a
  sha256 := "54a19da60cd88063a6d2d0cac1ed0afb17ab12c17f944469b7ba0bfee5f7cd7d"
  quote := "Offers and sales of securities that satisfy the conditions in paragraph (b) of this § 230.504 by an issuer that is not:"
  interpretation := "Rule 504 is an exemption from section 5, not a prohibition. Each rule fires when the exemption is unavailable for the reason it names; `compliant` means available on the known facts. The model assesses one offer or sale (to one purchaser), because 230.508 and the (b)(2) instruction work transaction by transaction."
  alternatives := [
    { reading := "Assess the offering as a whole."
      rejectedBecause := "230.508(a) saves the exemption \"for any offer or sale to a particular individual or entity\", and the (b)(2) instruction keeps it for earlier sales when a later one breaks the limit; a whole-offering verdict could not express either." }]
  effect := "Pack scope = reliesOn504; six rules, each read as \"unavailable because\"."
  affects := [``pack, ``scope, ``rules]

@[observation] def obsOperativeWords : Observation where
  id := "us.cfr17.rule504.operative-words-in-a3"
  kind := .scope
  provision := CFR17_230_504.s230_504_a_3
  sha256 := "8400bdfd397ffbc439ced993b764d333f2e8af20a818fc463e02b35b537952ae"
  quote := "shall be exempt from the provision of section 5 of the Act under section 3(b) of the Act."
  interpretation := "The eCFR prints the operative words of paragraph (a) after its last item, so the segmenter pinned them inside (a)(3). The model reads them as completing paragraph (a) for all three items, not as part of the blank-check item."
  alternatives := [
    { reading := "Read the words as belonging to (a)(3) only."
      rejectedBecause := "Grammatically they complete the sentence that (a) opens (\"Offers and sales ... by an issuer that is not: ... shall be exempt\"); (a)(3) is a noun phrase in that list." }]
  effect := "None on the rules; it explains why (a)(3) carries an exemption marker."
  affects := [``ineligibleIssuer]

@[observation] def obsIneligible : Observation where
  id := "us.cfr17.rule504.ineligible-issuers"
  kind := .carveOut
  provision := CFR17_230_504.s230_504_a_3
  sha256 := "8400bdfd397ffbc439ced993b764d333f2e8af20a818fc463e02b35b537952ae"
  quote := "A development stage company that either has no specific business plan or purpose or has indicated that its business plan is to engage in a merger or acquisition with an unidentified company or companies, or other entity or person"
  interpretation := "The three excluded kinds of issuer ((a)(1) reporting, (a)(2) investment company, (a)(3) blank check) are input facts; any one known true makes the exemption unavailable."
  effect := "Rule `ineligibleIssuer`: violated = any [issuerReporting, investmentCompany, blankCheck]."
  affects := [``issuerReporting, ``investmentCompany, ``blankCheck, ``ineligibleIssuer]

@[observation] def obsLimit : Observation where
  id := "us.cfr17.rule504.aggregate-limit"
  kind := .ambiguity
  provision := CFR17_230_504.s230_504_b_2
  sha256 := "c30b0bb0b0a882c31703284ce2ac8dabf0a50e21cee85581976b87fcc967abbb"
  quote := "shall not exceed $10,000,000, less the aggregate offering price for all securities sold within the 12 months before the start of and during the offering"
  interpretation := "\"Shall not exceed $10,000,000, less\" the prior and concurrent sales is read as: this offering's aggregate offering price plus those sales is at most $10,000,000 (inclusive). The input is that sum in cents; the 230.501(c) definition and the 12-month look-back are applied outside the model."
  alternatives := [
    { reading := "Count only the securities sold under 230.504, not those sold in violation of section 5(a)."
      rejectedBecause := "The text deducts sales \"under this § 230.504 or in violation of section 5(a)\"; both are in the sum." },
    { reading := "Treat $10,000,000 as an exclusive limit."
      rejectedBecause := "\"Shall not exceed\" admits a sum equal to the limit." }]
  effect := "Rule `aggregateLimit`: violated = aggregateCents > 1 000 000 000."
  affects := [``aggregateCents, ``limitCents, ``aggregateLimit]

@[observation] def obsLimitPerTransaction : Observation where
  id := "us.cfr17.rule504.limit-per-transaction"
  kind := .scope
  provision := CFR17_230_504.s230_504_b_2_instruction
  sha256 := "632d91b9bcf832aa316db4666b52f59e56233a16bc16e7ca177eb47a5a78b4ad"
  quote := "it does not affect the availability of this § 230.504 for the other transactions considered in applying such limitation."
  interpretation := "A sale that breaks the limit loses the exemption for itself only. The model assesses one transaction, so the sum for an earlier transaction does not include later sales."
  effect := "`aggregateCents` is computed as of the transaction assessed."
  affects := [``aggregateCents]

@[observation] def obsBadActor : Observation where
  id := "us.cfr17.rule504.bad-actor"
  kind := .crossReference
  provision := CFR17_230_504.s230_504_b_3
  sha256 := "5d39266c176bc4690fb9c3fb868a41e74643b2cf3968505555a5d0564626f255"
  quote := "No exemption under this section shall be available for the securities of any issuer if such issuer would be subject to disqualification under § 230.506(d) on or after January 20, 2017"
  interpretation := "Whether the issuer would be disqualified under 230.506(d) (with its own exceptions and the January 20, 2017 date) is an input fact. The disclosure of earlier events under 230.506(e) is a separate duty, not a condition of availability, and is not encoded."
  alternatives := [
    { reading := "Failure to disclose pre-2017 bad-actor events makes the exemption unavailable."
      rejectedBecause := "The proviso says disclosure \"shall be required\"; it does not say the exemption is unavailable without it." }]
  effect := "Rule `badActorRule`: violated = badActor."
  affects := [``badActor, ``badActorRule]

@[observation] def obs502 : Observation where
  id := "us.cfr17.rule504.conditions-of-502"
  kind := .crossReference
  provision := CFR17_230_504.s230_504_b_1
  sha256 := "b638f88e1e660469a9822c8f9310e8e44b7aa7cfaf8570a2ce7cc84754aae020"
  quote := "offers and sales must satisfy the terms and conditions of §§ 230.501 and 230.502 (a), (c) and (d), except that the provisions of § 230.502 (c) and (d) will not apply"
  interpretation := "The 230.502 conditions are three input facts (integration, no general solicitation, resale limits). 230.501 supplies definitions only and is applied in computing the facts. The (b)(1)(i)-(iii) state routes are one input fact; when it holds, 502(c) and 502(d) do not apply."
  alternatives := [
    { reading := "Encode the three state routes as separate facts."
      rejectedBecause := "They have the same effect here (disapplying 502(c) and (d)); their content is state law, outside the corpus." }]
  effect := "Rules `integration`, `solicitation`, `resale`; exception `stateRouteExc` on the last two."
  affects := [``meets502a, ``meets502c, ``meets502d, ``stateRoute, ``stateRouteExc, ``integration,
    ``solicitation, ``resale]

@[observation] def obsAccredited : Observation where
  id := "us.cfr17.rule504.state-route-accredited"
  kind := .carveOut
  provision := CFR17_230_504.s230_504_b_1_iii
  sha256 := "0713572e03290a459bdddfc42d7ec2ccaf429d49dbf729865d6f29b5f6f1085d"
  quote := "so long as sales are made only to “accredited investors” as defined in § 230.501(a)."
  interpretation := "The third state route requires sales only to accredited investors; that requirement is part of the input `stateRoute`, which is false if any sale under that route is to a non-accredited investor."
  effect := "No separate fact."
  affects := [``stateRoute]

@[observation] def obs508 : Observation where
  id := "us.cfr17.rule504.insignificant-deviations"
  kind := .ambiguity
  provision := CFR17_230_508.s230_508_a
  sha256 := "166edfe647aebf7eb2e6ec5c8638fd57e8f8c99d3e60c6ff2a6fbf65e47fd3ce"
  quote := "will not result in the loss of the exemption from the requirements of section 5 of the Act for any offer or sale to a particular individual or entity, if the person relying on the exemption shows:"
  interpretation := "230.508 is an exception to the integration (502(a)) and resale (502(d)) rules: the three 508(a) facts together save the exemption for this purchaser. It is not attached to the issuer-eligibility rule ((a)) or the bad-actor rule ((b)(3)): those say for which issuers \"no exemption ... shall be available\", which the model reads as not being a term or condition the relying person can deviate from."
  alternatives := [
    { reading := "230.508 applies to every term, condition or requirement of 230.504, including (a) and (b)(3)."
      rejectedBecause := "Possible on the words (\"a term, condition or requirement of § 230.504\"); the model takes the narrower reading so that it never reports an ineligible issuer's offering as available. Flagged for legal review." }]
  effect := "Exception `deviation508` on `integration` and `resale`."
  affects := [``deviation508, ``notProtective, ``insignificant, ``goodFaith, ``integration, ``resale]

@[observation] def obs508Significant : Observation where
  id := "us.cfr17.rule504.deemed-significant"
  kind := .carveOut
  provision := CFR17_230_508.s230_508_a_2
  sha256 := "7176d308a70cd9d4cfb28a7e2a89d2c54c3c20405a7ba4d8f2b2ec6b4eb4f4fb"
  quote := "any failure to comply with paragraph (c) of § 230.502, paragraph (b)(2) of § 230.504 and paragraph (b)(2)(i) of § 230.506 shall be deemed to be significant to the offering as a whole"
  interpretation := "A general-solicitation failure (502(c)) or an aggregate-limit failure (504(b)(2)) is deemed significant, so 508 can never save it. The model does not attach `deviation508` to those rules."
  effect := "`solicitation` and `aggregateLimit` have no 508 exception (`deviation_never_saves_limit_or_solicitation`)."
  affects := [``solicitation, ``aggregateLimit]

@[observation] def obs508Actionable : Observation where
  id := "us.cfr17.rule504.deviation-still-actionable"
  kind := .scope
  provision := CFR17_230_508.s230_508_b
  sha256 := "a70310aee81098e20b14ae7a7c822756d652fe772d87ecc9e5c6f5d5d266ed0e"
  quote := "the failure to comply shall nonetheless be actionable by the Commission under section 20 of the Act."
  interpretation := "When 508 saves the exemption, the failure is still actionable by the Commission. The model answers only whether the exemption is available; `compliant` does not mean the deviation is lawful."
  effect := "None on the rules; it limits what `compliant` means."
  affects := [``deviation508]

@[observation] def obs502Except : Observation where
  id := "us.cfr17.rule504.502c-d-except"
  kind := .crossReference
  provision := CFR17_230_502.s230_502_c
  sha256 := "935e26bc059c74f83ecd8271554d9ee5db3d8ca85e7049174f160ec059494a52"
  quote := "Except as provided in § 230.504(b)(1) or § 230.506(c)"
  interpretation := "The exceptions in 502(c) and 502(d) for 504(b)(1) are the state-registration routes of 504(b)(1)(i)-(iii), encoded once as `stateRouteExc` on `solicitation` and `resale`. The 506(c) exception in 502(c) concerns Rule 506, which this module does not formalise."
  effect := "Exception `stateRouteExc` on `solicitation` and `resale`."
  affects := [``stateRouteExc, ``solicitation, ``resale]

@[observation] def obs502dExcept : Observation where
  id := "us.cfr17.rule504.502d-except"
  kind := .crossReference
  provision := CFR17_230_502.s230_502_d
  sha256 := "6b2cf76cc7e41acb71a7ed11cedc376c1885ce025bd9b4339997217be0d5405d"
  quote := "Except as provided in § 230.504(b)(1), securities acquired in a transaction under Regulation D"
  interpretation := "The resale limitation of 502(d) gives way to 504(b)(1) in the same way as 502(c): an offering under a 504(b)(1) state route is outside it. Encoded by `stateRouteExc` on `resale` (see `us.cfr17.rule504.502c-d-except`)."
  effect := "Exception `stateRouteExc` on `resale`."
  affects := [``stateRouteExc, ``resale]

@[observation] def obs508Conditions : Observation where
  id := "us.cfr17.rule504.508-conditions"
  kind := .carveOut
  provision := CFR17_230_508.s230_508_a
  sha256 := "166edfe647aebf7eb2e6ec5c8638fd57e8f8c99d3e60c6ff2a6fbf65e47fd3ce"
  quote := "if the person relying on the exemption shows:"
  interpretation := "508(a)(1)-(3) are the three conditions the relying person must show: the failure did not concern a requirement meant to protect that purchaser, it was insignificant to the offering as a whole, and a good faith and reasonable attempt was made to comply. Each is a fact; `deviation508` needs all three."
  effect := "Exception `deviation508` = all [notProtective, insignificant, goodFaith]."
  affects := [``deviation508, ``notProtective, ``insignificant, ``goodFaith]

def observations : List Observation := [
  obsMeaning, obsOperativeWords, obsIneligible, obsLimit, obsLimitPerTransaction, obsBadActor,
  obs502, obsAccredited, obs508, obs508Significant, obs508Actionable,
  obs502Except, obs502dExcept, obs508Conditions]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites))
      = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

/-- An in-scope issuer with only the aggregate known. -/
def withAggregate (k : Int) : Env := Env.ofLists [(0, true)] [] [(4, k)]

/-- **(b)(2), exactly.** $10,000,000 is within the limit; one cent more is not. -/
theorem aggregate_limit_exact :
    aggregateLimit.fires (withAggregate 1000000000) = .no ∧
    aggregateLimit.fires (withAggregate 1000000001) = .yes := by decide

/-- **230.508(a)(2).** Neither the aggregate-limit rule nor the general-solicitation rule has the
508 exception. -/
theorem deviation_never_saves_limit_or_solicitation :
    deviation508.id ∉ aggregateLimit.exceptions.map (·.id) ∧
    deviation508.id ∉ solicitation.exceptions.map (·.id) := by decide

/-- **A state route clears 502(c) and 502(d).** -/
theorem state_route_clears_502cd (ρ : Env) (h : ρ.bool stateRoute = some true) :
    solicitation.fires ρ = .no ∧ resale.fires ρ = .no := by
  have hs : stateRouteExc.value ρ = .yes := by
    simp only [stateRouteExc, Exception.value, holds, eval, atom, h]; rfl
  have h1 : anyExc ρ solicitation.exceptions = .yes :=
    anyExc_eq_yes_iff.2 ⟨stateRouteExc, by simp [solicitation], hs⟩
  have h2 : anyExc ρ resale.exceptions = .yes :=
    anyExc_eq_yes_iff.2 ⟨stateRouteExc, by simp [resale], hs⟩
  constructor
  · unfold Rule.fires; rw [h1]
    cases Tri.and (eval ρ solicitation.applies) (eval ρ solicitation.violated) <;> rfl
  · unfold Rule.fires; rw [h2]
    cases Tri.and (eval ρ resale.applies) (eval ρ resale.violated) <;> rfl

theorem fires_no_of_compliant {ρ : Env} (h : pack.verdict ρ = .compliant) {r : Rule}
    (hr : r ∈ rules) : r.fires ρ = .no :=
  compliant_all_rules_no pack ρ h r hr

theorem eval_holds_no {ρ : Env} {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

/-- Facts of a rule with `always` and no exceptions: `fires = no` iff `violated = no`. -/
theorem violated_no_of_fires_no {ρ : Env} {r : Rule} (ha : r.applies = always)
    (he : r.exceptions = []) (h : r.fires ρ = .no) : eval ρ r.violated = .no := by
  unfold Rule.fires at h
  rw [ha, he] at h
  simp only [always, eval, evalAll, anyExc, Tri.not] at h
  cases hv : eval ρ r.violated <;> simp_all [Tri.and]

/-- **Fail closed: eligibility.** `compliant` needs the issuer known not to be any of the
(a)(1)-(3) kinds. -/
theorem compliant_needs_eligible_issuer (ρ : Env) (h : pack.verdict ρ = .compliant) :
    ρ.bool issuerReporting = some false ∧ ρ.bool investmentCompany = some false ∧
      ρ.bool blankCheck = some false := by
  have hv := violated_no_of_fires_no rfl rfl (fires_no_of_compliant h (r := ineligibleIssuer)
    (by simp [rules]))
  simp only [ineligibleIssuer, eval, evalAny, Tri.or_eq_no, eval_holds_no] at hv
  exact ⟨hv.1, hv.2.1, hv.2.2.1⟩

/-- **Fail closed: the limit.** `compliant` needs the aggregate known and within the limit. -/
theorem compliant_needs_known_limit (ρ : Env) (h : pack.verdict ρ = .compliant) :
    ∃ k, ρ.int aggregateCents = some k ∧ k ≤ limitCents := by
  have hv := violated_no_of_fires_no rfl rfl (fires_no_of_compliant h (r := aggregateLimit)
    (by simp [rules]))
  simp only [aggregateLimit, eval] at hv
  cases hk : ρ.int aggregateCents with
  | none => simp [hk, atom] at hv
  | some k =>
    refine ⟨k, rfl, ?_⟩
    simp only [hk, atom, CmpOp.test] at hv
    by_cases hlt : limitCents < k
    · simp [hlt, Tri.ofBool] at hv
    · exact Int.not_lt.1 hlt

/-- **Fail closed: bad actors.** `compliant` needs the issuer known not to be disqualified. -/
theorem compliant_needs_no_bad_actor (ρ : Env) (h : pack.verdict ρ = .compliant) :
    ρ.bool badActor = some false := by
  have hv := violated_no_of_fires_no rfl rfl (fires_no_of_compliant h (r := badActorRule)
    (by simp [rules]))
  exact eval_holds_no.1 hv

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- A private non-reporting operating company raising $4,000,000 with no prior sales, no general
solicitation, 502(a) and (d) met, no bad actor: available. -/
def exAvailable : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (3, false), (5, false), (6, true), (7, true),
    (8, true)] [] [(4, 400000000)]

/-- The same, after $7,000,000 sold under 504 in the prior 12 months: unavailable. -/
def exOverLimit : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (3, false), (5, false), (6, true), (7, true),
    (8, true)] [] [(4, 1100000000)]

/-- General solicitation, but registered and sold under a (b)(1)(i) state route: available. -/
def exStateRoute : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (3, false), (5, false), (6, true), (7, false),
    (8, false), (9, true)] [] [(4, 400000000)]

/-- Bad-actor status unknown: `escalate`. -/
def exBadActorUnknown : Env :=
  Env.ofLists [(0, true), (1, false), (2, false), (3, false), (6, true), (7, true), (8, true)]
    [] [(4, 400000000)]

theorem exAvailable_compliant : pack.verdict exAvailable = .compliant := by decide
theorem exOverLimit_violation : pack.verdict exOverLimit = .violation := by decide
theorem exStateRoute_compliant : pack.verdict exStateRoute = .compliant := by decide
theorem exBadActorUnknown_escalate : pack.verdict exBadActorUnknown = .escalate := by decide

end Lexcore.US.CFR17.Rule504

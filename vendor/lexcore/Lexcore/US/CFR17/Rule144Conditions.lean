import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Ecfr.CFR17_230_144
import Lexcore.US.CFR17.Rule144

/-!
# US: 17 CFR 230.144 (Rule 144), every condition of the safe harbour

Source: `corpus/ecfr/17-CFR-230.144.jsonl` (eCFR, as of 2022-07-11, public domain). Every
provision used is a generated, pinned `Lexcore.Corpus.Ecfr.CFR17_230_144` definition;
`citations` pins their hashes.

`Lexcore.US.CFR17.Rule144` formalises 144(b)(1) for non-affiliates only. This module covers the
whole safe harbour, for affiliates (144(b)(2): "all of the conditions of this section") and
non-affiliates (144(b)(1): (c)(1) and (d)), as one rule per condition:

| rule | text | who it binds |
|---|---|---|
| `us.144.prelim.evasion_scheme` | Preliminary Note: plan or scheme to evade | everyone |
| `us.144.c.current_public_information` | (c)(1)/(c)(2), with the (b)(1)(i) one-year relief | affiliates; non-affiliates of a reporting issuer |
| `us.144.d.holding_period` | (d)(1)(i)/(ii), with the (d)(3)(vii) estate carve-out | restricted securities |
| `us.144.e.volume_limit` | (e)(1)/(e)(2) | affiliates |
| `us.144.f.manner_of_sale` | (f)(1)/(f)(2), with the (f)(3) carve-outs | affiliates |
| `us.144.h.form_144_not_filed` | (h)(1)-(h)(3) | affiliates |
| `us.144.i.shell_company` | (i)(1), with the (i)(1)(i) exceptions and the (i)(2) cure | everyone |

A rule *fires* when the safe harbour is not available for the reason it names, so the verdicts mean
what they mean in `Rule144`: `compliant` = the safe harbour is available on the known facts;
`violation` = it is definitely not (which does not by itself make the resale unlawful: Rule 144 is
not exclusive); `escalate` = it depends on facts that are not known.

The rule ids and fact names are the ones carveout's `us-rule-144` pack uses (with the same fact
indices), so a consumer can prove its own encoding equal to this one.

## Theorems

* `refines_b1`: for a non-affiliate (not an estate) of a coherent input, `compliant` here implies
  `compliant` in the (b)(1) model `Rule144`, on the facts `toB1` translates.
* `b1_available_clears`: when the (b)(1) model finds the harbour available, the (c), (d) and (i)
  rules here do not fire.
* `non_affiliate_clears_e_f_h`, `debt_clears_manner`, `form144_thresholds` and
  `volume_equity_limit`: conditions (e), (f) and (h) bind affiliates only, (f) does not apply to
  debt securities, and the Form 144 thresholds are exclusive to the unit and the cent.
* `compliant_stable`, `nothing_known_escalates`, worked examples, and the provenance theorems
  `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.US.CFR17.Rule144Conditions

open Lexcore
open Lexcore.Corpus.Ecfr

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin CFR17_230_144.s230_144_preliminary_note "378cd561cf676c6e6e29730181327c57671ab578873ac3d8eb3b6dd3f8785ca1",
  pin CFR17_230_144.s230_144_a_1 "bd8c41dfb15929c7e94ff4e958d56edc2ede22e9aec5c54b35d030e3b77cd750",
  pin CFR17_230_144.s230_144_a_3 "eba592240424d679a3404c79581c6258622f60fb3cf8f87f84f14d3a2d1f9c5e",
  pin CFR17_230_144.s230_144_a_4 "f5f32c7505acbab6024efdcc7468b84b9560726f0ad8125c57e9510ddbeffd9a",
  pin CFR17_230_144.s230_144_b_1_i "fa57ef620ce2c2dafbd4d6f496d94a3bc5f6c7f853a434f94977c6cc0b814358",
  pin CFR17_230_144.s230_144_b_1_ii "e365764e82e47f6cb8428153b603253e80f54f4177c8908e33455d45f8ec3cc0",
  pin CFR17_230_144.s230_144_b_2 "bd2138d5ecb2037cf06eee2487f35d5c9223a4511fd31dd5255c292094cb8f9b",
  pin CFR17_230_144.s230_144_c "5d5a233765ad40c76fc11946af59d03cab70b760473b84825b496713593b9c2b",
  pin CFR17_230_144.s230_144_c_1 "bb1561430660a58f8a17130ef33dcaa479aba566cf712e72d76d5150231f4bdf",
  pin CFR17_230_144.s230_144_c_1_i "3b80971e298e4c3d4c155ca12976cbf429e0f2ea1e161526e0eefc59287f3207",
  pin CFR17_230_144.s230_144_c_1_ii "f4e2f2dcce7d5d9bd52e020d50154f0b52fe5855a8dc555cafd6638a467942b7",
  pin CFR17_230_144.s230_144_c_2 "e241692e6fe3027b2a1617ac4c7978ce4d2b1a330f22bd6894c0c22535d3d684",
  pin CFR17_230_144.s230_144_d_1_i "3ff0c7a3b99d12d06ed92dae46ff569415fa777614bfa6bd72314ad8a760acae",
  pin CFR17_230_144.s230_144_d_1_ii "33c4230fe968093feef0bbfbaf787b88766b51e09d82829ff6e1b88d33b781cc",
  pin CFR17_230_144.s230_144_d_3_vii "f66c887c46e43612824cd383f1c1f9b1f995323a7cbd4999363adc395214478b",
  pin CFR17_230_144.s230_144_d_3_vii_note "e06542413432963bb41046ecd476d1fd4a1c59ffae9eac6d34af3d17e0d3121f",
  pin CFR17_230_144.s230_144_e "027751c94a58328f41a376b52361eb65e3c06e1959efe1b54aa05ed6a9f659e2",
  pin CFR17_230_144.s230_144_e_1 "9466f7f8050b414f142a2f5c5b2cb33077991624cda06b536367829ca6f9d24e",
  pin CFR17_230_144.s230_144_e_1_i "4761df51fbf2fcb072e4e533ab1db381470d6ff7daf9b1657665ad63368072ce",
  pin CFR17_230_144.s230_144_e_1_ii "84a60dcac961b36afdd2a7b076bb20db60b54203d5b584a49bcb11898146aaff",
  pin CFR17_230_144.s230_144_e_1_iii "da39cbed70535bab26b2f8c934072c54588c8fedca687fc66da4334aef515e16",
  pin CFR17_230_144.s230_144_e_2 "2e3d93c5639092ae5412a4fcf689307d60e1fc4b15f92ca0ef15a7fe1ac9f9d2",
  pin CFR17_230_144.s230_144_f_1 "07c32215a2959c1b36b0691eef934141f95f379f421bab35c05b43f8ebb3ec5e",
  pin CFR17_230_144.s230_144_f_1_i "ab8b87d09b0ae47f1e479e7775ef5544c0e960f959ca40fbbcd87e1caeefba70",
  pin CFR17_230_144.s230_144_f_1_ii "68afa946501c20224ff0309be5dce8e12f9972771b98f7cbf7f97869423d5141",
  pin CFR17_230_144.s230_144_f_1_iii "952e6f5f7e2fde7bc3de6006c3ad810bfdbb72961379b86ca805b0ac9aaea840",
  pin CFR17_230_144.s230_144_f_2 "041f10ab809dfcb6cc1dc3f571b77c527cad4b1955c5aa5cce9b334448ecfc3c",
  pin CFR17_230_144.s230_144_f_2_i "b6d4e441413528c7e00ac9ece9e058aab6fd8403d05fa47d7d016397bcba1b5d",
  pin CFR17_230_144.s230_144_f_2_ii "18037a6049c8715892bbae0166107468ed53b9c6e8c728baba0aadb0f276a513",
  pin CFR17_230_144.s230_144_f_3 "a86b1c5e6903ca4562df65774962d5632453a03bf375cb41cf7a3dc031f33af4",
  pin CFR17_230_144.s230_144_f_3_i "1a2c7e5b64a6374f3e9adb7e66a0c29b75a82c723c4afc2721cbc86d7b44745f",
  pin CFR17_230_144.s230_144_f_3_ii "55405aba3292cb74c47da8f1092103b6e1ca417337bf627d32f3032ffe708543",
  pin CFR17_230_144.s230_144_h_1 "203bae2c4979535b794fa4df4b188e09687f5e9a048c600805cd1e28b9acac99",
  pin CFR17_230_144.s230_144_h_2 "e7ef383f5a55669ea39f6d59912a7b739d378c0de2d977842620b6602d7d43ba",
  pin CFR17_230_144.s230_144_h_3 "1a0108650057f84e6cea66a1cffa62dd046b23f7777a6478e4bd7bc8e9e1edba",
  pin CFR17_230_144.s230_144_i_1 "44af6fab96036a8828cefd61b6d0ed5eed28acc06f972000ae48338992aeb015",
  pin CFR17_230_144.s230_144_i_1_i "dbd843ee9b676582126da6a2be3ebe9d01b458ca0d9d29e0ec3e216b4a4c606a",
  pin CFR17_230_144.s230_144_i_1_i_A "709b0a29c563e6df705d6b981937d6c198fe52c5aa249bacb86a8fc966b22235",
  pin CFR17_230_144.s230_144_i_1_i_B "d89bf3146c692ac6f8d078a06a8943c30d272d9fda1661ec3f83f6b7b2ded11d",
  pin CFR17_230_144.s230_144_i_1_i_B_1 "98030eac3546ea12f786aeb3a2c926c9e8a783f76843a653dee10f3eadfb44fd",
  pin CFR17_230_144.s230_144_i_1_i_B_2 "63f20c066ea37b0779164cc11686c2fbb841f4e077f96c820c2ac335500b1d60",
  pin CFR17_230_144.s230_144_i_1_i_B_3 "21db8553b22f7dfe895c4d755875bfaf10ec8e756137eace2ea718f8acf39094",
  pin CFR17_230_144.s230_144_i_1_ii "b16c42e377bd36259de78f53f702cf68645724e14e53bd227a01fe9a25b9b036",
  pin CFR17_230_144.s230_144_i_2 "74af5002ff43ab1931dce697787ec8ac741892fb02cc6a17ab50072b0be24da2",
  pin CFR17_230_144.s230_144_i_3 "1fd44e65f0d573bfa95f1000b7d1203a08d1399e6f46cdcee832df34bafe4e64"
]

/-! ## Facts

Indices are global across the three kinds (bool, enum, int), in declaration order. -/

/-- The seller relies on Rule 144 for the proposed resale. -/
def reliesOnRule144 : Nat := 0
/-- The person for whose account the securities are sold is an affiliate of the issuer, or was one
during the 90 days before the sale (144(b)(2)); false means not an affiliate now and not during the
preceding three months (144(b)(1)). -/
def sellerAffiliate : Nat := 1
/-- The securities are restricted securities (144(a)(3)). -/
def securitiesRestricted : Nat := 2
/-- The securities are debt securities (144(a)(4)). -/
def securitiesDebt : Nat := 3
/-- Enum: the estate of a deceased person or a beneficiary of it (0), or any other seller (1). -/
def sellerCapacity : Nat := 4
/-- The issuer is, and has been for at least 90 days, subject to section 13 or 15(d) reporting. -/
def issuerReporting90d : Nat := 5
/-- The issuer is subject to section 13 or 15(d) reporting. -/
def issuerReporting : Nat := 6
/-- The issuer filed every required report in the last 12 months other than Form 8-K (144(c)(1)(i)). -/
def filedReports12m : Nat := 7
/-- The issuer submitted every required Interactive Data File in the last 12 months (144(c)(1)(ii)). -/
def xbrlSubmitted12m : Nat := 8
/-- For a non-reporting issuer, the 144(c)(2) information is publicly available. -/
def nonreportingInfoPublic : Nat := 9
/-- Integer: whole months of the 144(d) holding period elapsed at the resale. -/
def holdingMonths : Nat := 10
/-- The sale exceeds the 144(e)(1) volume limit (with the 144(e)(3) rules). -/
def volumeExceedsE1 : Nat := 11
/-- The sale exceeds the 144(e)(2) limit for debt securities. -/
def volumeExceedsE2 : Nat := 12
/-- Enum: brokers' transactions (0), with a market maker (1), riskless principal (2), other (3). -/
def saleManner : Nat := 13
/-- The seller solicited orders to buy (144(f)(2)(i)). -/
def sellerSolicited : Nat := 14
/-- The seller paid someone other than the executing broker or dealer (144(f)(2)(ii)). -/
def sellerPaidOther : Nat := 15
/-- Integer: units to be sold in reliance on the rule in the three months including this sale. -/
def form144Units : Nat := 16
/-- Integer: their aggregate sale price, in US cents. -/
def form144PriceCents : Nat := 17
/-- A Form 144 notice was filed as 144(h) requires. -/
def form144Filed : Nat := 18
/-- Enum: the issuer never was (0), is (1) or was (2) an issuer described in 144(i)(1)(i). -/
def shellStatus : Nat := 19
/-- In its shell period the issuer was a business combination related shell company or an
asset-backed issuer (144(i)(1)(i)). -/
def shellExceptedType : Nat := 20
/-- The issuer has filed current Form 10 information (144(i)(2), (i)(3)). -/
def form10Filed : Nat := 21
/-- Integer: whole months since that Form 10 information was filed. -/
def monthsSinceForm10 : Nat := 22
/-- The sale is part of a plan or scheme to evade registration (Preliminary Note). -/
def evasionPlan : Nat := 23

def facts : List FactDecl := [
  ⟨"sale.relies_on_rule_144", .bool⟩, ⟨"seller.affiliate", .bool⟩,
  ⟨"securities.restricted", .bool⟩, ⟨"securities.debt", .bool⟩,
  ⟨"seller.capacity", .enum 2⟩, ⟨"issuer.reporting_90d", .bool⟩,
  ⟨"issuer.reporting", .bool⟩, ⟨"issuer.filed_reports_12m", .bool⟩,
  ⟨"issuer.xbrl_submitted_12m", .bool⟩, ⟨"issuer.nonreporting_info_public", .bool⟩,
  ⟨"holding.full_months_elapsed", .int⟩, ⟨"volume.exceeds_e1", .bool⟩,
  ⟨"volume.exceeds_e2", .bool⟩, ⟨"sale.manner", .enum 4⟩,
  ⟨"sale.seller_solicited", .bool⟩, ⟨"sale.seller_paid_other_than_executing_bd", .bool⟩,
  ⟨"form144.units_3m", .int⟩, ⟨"form144.aggregate_price_3m_usd_cents", .int⟩,
  ⟨"form144.filed", .bool⟩, ⟨"issuer.shell_status", .enum 3⟩,
  ⟨"issuer.shell_excepted_type", .bool⟩, ⟨"issuer.form10_information_filed", .bool⟩,
  ⟨"issuer.months_since_form10_information", .int⟩, ⟨"sale.part_of_evasion_plan", .bool⟩]

/-- `f` is true. -/
def holds (f : Nat) : Cond := .bool f true
/-- `f` is not true (Kleene negation of `holds f`). -/
def notHolds (f : Nat) : Cond := .not (.bool f true)

/-- Enum values. -/
def estate : Nat := 0
def brokersTransaction : Nat := 0
def marketMaker : Nat := 1
def risklessPrincipal : Nat := 2
def currentShell : Nat := 1
def formerShell : Nat := 2

/-! ## Scope and rules -/

/-- Who Rule 144 matters for: (b)(1) restricted securities, or (b)(2) any securities sold for the
account of an affiliate; and only if the seller relies on the rule. -/
def scope : Cond := .all [holds reliesOnRule144, .any [holds securitiesRestricted, holds sellerAffiliate]]

/-- Preliminary Note: a plan or scheme to evade registration. -/
def evasion : Rule where
  id := "us.144.prelim.evasion_scheme"
  title := "Safe harbour unavailable: sale is part of a plan or scheme to evade registration"
  cites := [CFR17_230_144.s230_144_preliminary_note.id]
  status := .draft
  applies := holds reliesOnRule144
  violated := holds evasionPlan

/-- The (b)(1)(i) one-year relief from (c)(1) for non-affiliates. -/
def b1iOneYear : Exception where
  id := "b1i-non-affiliate-one-year"
  status := .encoded
  «when» := some (.all [notHolds sellerAffiliate, .cmp .ge holdingMonths 12])

/-- 144(c): adequate current public information. -/
def currentInfo : Rule where
  id := "us.144.c.current_public_information"
  title := "Safe harbour unavailable: adequate current public information about the issuer is not available"
  cites := [CFR17_230_144.s230_144_c.id, CFR17_230_144.s230_144_c_1.id,
    CFR17_230_144.s230_144_c_1_i.id, CFR17_230_144.s230_144_c_1_ii.id,
    CFR17_230_144.s230_144_c_2.id, CFR17_230_144.s230_144_b_1_i.id]
  status := .draft
  applies := .any [holds sellerAffiliate, holds issuerReporting90d]
  violated := .not (.any [
    .all [holds issuerReporting90d, holds filedReports12m, holds xbrlSubmitted12m],
    .all [notHolds issuerReporting, holds nonreportingInfoPublic]])
  exceptions := [b1iOneYear]

/-- (d)(3)(vii) and its Note, and (f)(3)(i): a non-affiliate estate or estate beneficiary. -/
def nonAffiliateEstate (id : String) (cites : List String) : Exception where
  id := id
  status := .encoded
  «when» := some (.all [.enumIn sellerCapacity [estate], notHolds sellerAffiliate])
  cites := cites

/-- 144(d): the holding period, six months (reporting issuer) or one year. -/
def holding : Rule where
  id := "us.144.d.holding_period"
  title := "Safe harbour unavailable: restricted securities sold before the six-month (reporting) or one-year (non-reporting) holding period"
  cites := [CFR17_230_144.s230_144_d_1_i.id, CFR17_230_144.s230_144_d_1_ii.id]
  status := .draft
  applies := holds securitiesRestricted
  violated := .any [.cmp .lt holdingMonths 6, .all [notHolds issuerReporting90d, .cmp .lt holdingMonths 12]]
  exceptions := [nonAffiliateEstate "d3vii-non-affiliate-estate"
    [CFR17_230_144.s230_144_d_3_vii.id, CFR17_230_144.s230_144_d_3_vii_note.id]]

/-- 144(e): the volume limit, for affiliates. -/
def volume : Rule where
  id := "us.144.e.volume_limit"
  title := "Safe harbour unavailable: affiliate's sales in three months exceed the volume limit"
  cites := [CFR17_230_144.s230_144_e.id, CFR17_230_144.s230_144_e_1.id,
    CFR17_230_144.s230_144_e_1_i.id, CFR17_230_144.s230_144_e_1_ii.id,
    CFR17_230_144.s230_144_e_1_iii.id, CFR17_230_144.s230_144_e_2.id]
  status := .draft
  applies := holds sellerAffiliate
  violated := .any [.all [notHolds securitiesDebt, holds volumeExceedsE1],
    .all [holds securitiesDebt, holds volumeExceedsE2]]

/-- (f)(3)(ii): (f) does not apply to debt securities. -/
def f3iiDebt : Exception where
  id := "f3ii-debt-securities"
  status := .encoded
  «when» := some (holds securitiesDebt)
  cites := [CFR17_230_144.s230_144_f_3_ii.id]

/-- 144(f): manner of sale, for affiliates. -/
def manner : Rule where
  id := "us.144.f.manner_of_sale"
  title := "Safe harbour unavailable: affiliate's sale not made in a permitted manner, or with solicitation or outside payments"
  cites := [CFR17_230_144.s230_144_f_1.id, CFR17_230_144.s230_144_f_1_i.id,
    CFR17_230_144.s230_144_f_1_ii.id, CFR17_230_144.s230_144_f_1_iii.id,
    CFR17_230_144.s230_144_f_2.id, CFR17_230_144.s230_144_f_2_i.id,
    CFR17_230_144.s230_144_f_2_ii.id, CFR17_230_144.s230_144_f_3.id]
  status := .draft
  applies := holds sellerAffiliate
  violated := .any [.not (.enumIn saleManner [brokersTransaction, marketMaker, risklessPrincipal]),
    holds sellerSolicited, holds sellerPaidOther]
  exceptions := [nonAffiliateEstate "f3i-non-affiliate-estate" [CFR17_230_144.s230_144_f_3_i.id],
    f3iiDebt]

/-- 144(h): Form 144 notice above 5,000 units or USD 50,000 in three months, for affiliates. -/
def form144 : Rule where
  id := "us.144.h.form_144_not_filed"
  title := "Safe harbour unavailable: affiliate selling over 5,000 units or $50,000 in three months without filing Form 144"
  cites := [CFR17_230_144.s230_144_h_1.id, CFR17_230_144.s230_144_h_2.id,
    CFR17_230_144.s230_144_h_3.id]
  status := .draft
  applies := holds sellerAffiliate
  violated := .all [.any [.cmp .gt form144Units 5000, .cmp .gt form144PriceCents 5000000],
    notHolds form144Filed]

/-- (i)(1)(i): business combination related shell companies and asset-backed issuers. -/
def i1iExcepted : Exception where
  id := "i1i-business-combination-shell-or-abs"
  status := .encoded
  «when» := some (holds shellExceptedType)

/-- (i)(2): the former-shell cure, one year after Form 10 information. -/
def i2Cured : Exception where
  id := "i2-former-shell-cured"
  status := .encoded
  «when» := some (.all [.enumIn shellStatus [formerShell], holds issuerReporting,
    holds filedReports12m, holds form10Filed, .cmp .ge monthsSinceForm10 12])
  cites := [CFR17_230_144.s230_144_i_2.id, CFR17_230_144.s230_144_i_3.id]

/-- 144(i): unavailable for securities of current or former shell companies. -/
def shell : Rule where
  id := "us.144.i.shell_company"
  title := "Safe harbour unavailable: securities of a current or former shell company"
  cites := [CFR17_230_144.s230_144_i_1.id, CFR17_230_144.s230_144_i_1_i.id,
    CFR17_230_144.s230_144_i_1_i_A.id, CFR17_230_144.s230_144_i_1_i_B.id,
    CFR17_230_144.s230_144_i_1_i_B_1.id, CFR17_230_144.s230_144_i_1_i_B_2.id,
    CFR17_230_144.s230_144_i_1_i_B_3.id, CFR17_230_144.s230_144_i_1_ii.id]
  status := .draft
  applies := holds reliesOnRule144
  violated := .enumIn shellStatus [currentShell, formerShell]
  exceptions := [i1iExcepted, i2Cured]

def rules : List Rule := [evasion, currentInfo, holding, volume, manner, form144, shell]

/-- The formal model. `requireApproved := false`: the model states what the text says. -/
def pack : Pack where
  id := "us-rule-144-conditions"
  facts := facts
  scope := scope
  requireApproved := false
  rules := rules

/-! ## Translation to the (b)(1) model -/

/-- A three-valued truth value as an optional boolean fact. -/
def Tri.toOpt : Tri → Option Bool
  | .yes => some true
  | .no => some false
  | .unknown => none

/-- Paragraph (i) makes the section unavailable: the shell rule's condition holds and none of its
exceptions does. -/
def shellExcluded (ρ : Env) : Tri :=
  Tri.and (eval ρ shell.violated) (anyExc ρ shell.exceptions).not

/-- The facts of `Lexcore.US.CFR17.Rule144` (the (b)(1) model), read off this model's facts.
`ownAccount` is `true`: every fact here describes a sale for the account of the seller. -/
def toB1 (ρ : Env) : Env where
  bool f := match f with
    | 0 => ρ.bool securitiesRestricted
    | 1 => (ρ.bool sellerAffiliate).map (!·)
    | 2 => some true
    | 3 => ρ.bool issuerReporting90d
    | 4 => Tri.toOpt (eval ρ (.all [holds filedReports12m, holds xbrlSubmitted12m]))
    | 5 => Tri.toOpt (shellExcluded ρ)
    | _ => none
  enum _ := none
  int f := match f with
    | 0 => ρ.int holdingMonths
    | _ => none

/-- A coherent input: an issuer that has reported for 90 days is a reporting issuer. -/
def Coherent (ρ : Env) : Prop :=
  ρ.bool issuerReporting90d = some true → ρ.bool issuerReporting = some true

/-! ## Observations -/

@[observation] def obsScope : Observation where
  id := "us.cfr17.rule144.conditions.scope"
  kind := .scope
  provision := CFR17_230_144.s230_144_b_2
  sha256 := "bd2138d5ecb2037cf06eee2487f35d5c9223a4511fd31dd5255c292094cb8f9b"
  quote := "shall be deemed not to be an underwriter of those securities within the meaning of section 2(a)(11) of the Act if all of the conditions of this section are met."
  interpretation := "The model covers both routes into the safe harbour: (b)(1) for restricted securities sold by a non-affiliate, who must meet (c)(1) and (d), and (b)(2) for any securities sold for the account of an affiliate, who must meet every condition. Each condition is a rule that fires when the harbour is unavailable for that reason; each rule's `applies` says whom the condition binds. Scope: the seller relies on Rule 144, and the securities are restricted or the seller is an affiliate."
  alternatives := [
    { reading := "Two separate packs, one per route."
      rejectedBecause := "The conditions overlap ((c), (d) and (i) bind both routes); one pack keeps each condition in one place, and `applies` selects the route." }]
  effect := "`scope` = all [reliesOnRule144, any [securitiesRestricted, sellerAffiliate]]; verdicts read as in `Rule144` (`violation` = harbour unavailable)."
  affects := [``scope, ``pack]

@[observation] def obsAffiliateLookback : Observation where
  id := "us.cfr17.rule144.conditions.affiliate-lookback"
  kind := .ambiguity
  provision := CFR17_230_144.s230_144_b_2
  sha256 := "bd2138d5ecb2037cf06eee2487f35d5c9223a4511fd31dd5255c292094cb8f9b"
  quote := "or any person who was an affiliate at any time during the 90 days immediately before the sale"
  interpretation := "One fact, `sellerAffiliate`: true for an affiliate or a person who was one in the 90 days before the sale ((b)(2)); false for a person who is not an affiliate and has not been one in the preceding three months ((b)(1)). A person who ceased to be an affiliate in the gap between the two look-backs is left unknown, so the check escalates."
  alternatives := [
    { reading := "Two facts, one per look-back."
      rejectedBecause := "A person in the gap would then be in neither route, and the model would have to invent an answer the text does not give; unknown escalates instead." }]
  effect := "Fact `sellerAffiliate` (index 1)."
  affects := [``sellerAffiliate]

@[observation] def obsCurrentInfo : Observation where
  id := "us.cfr17.rule144.conditions.current-public-information"
  kind := .crossReference
  provision := CFR17_230_144.s230_144_c
  sha256 := "5d5a233765ad40c76fc11946af59d03cab70b760473b84825b496713593b9c2b"
  quote := "Adequate current public information with respect to the issuer of the securities must be available."
  interpretation := "(c) binds affiliates ((b)(2)) and non-affiliates of a reporting issuer ((b)(1)(i)); (b)(1)(ii) non-affiliates of a non-reporting issuer need only (d). It is met by (c)(1) (a 90-day reporting issuer that filed its reports and Interactive Data Files for 12 months) or by (c)(2) (a non-reporting issuer whose 15c2-11 information is public). What the Exchange Act and 15c2-11 require is input. An issuer reporting for fewer than 90 days meets neither paragraph as written."
  effect := "`currentInfo.applies` = any [sellerAffiliate, issuerReporting90d]; `violated` = not (any [(c)(1), (c)(2)])."
  affects := [``currentInfo, ``filedReports12m, ``xbrlSubmitted12m, ``nonreportingInfoPublic]

@[observation] def obsOneYear : Observation where
  id := "us.cfr17.rule144.conditions.one-year-relief"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_b_1_i
  sha256 := "fa57ef620ce2c2dafbd4d6f496d94a3bc5f6c7f853a434f94977c6cc0b814358"
  quote := "The requirements of paragraph (c)(1) of this section shall not apply to restricted securities sold for the account of a person who is not an affiliate of the issuer at the time of the sale and has not been an affiliate during the preceding three months, provided a period of one year has elapsed"
  interpretation := "An exception to the (c) rule: a non-affiliate who has held for at least twelve months need not meet (c)(1). This is the reading `Rule144` records as `us.cfr17.rule144.one-year-either-way`."
  effect := "Exception `b1iOneYear` of `currentInfo`: all [not sellerAffiliate, holdingMonths ≥ 12]."
  affects := [``b1iOneYear]

@[observation] def obsHolding : Observation where
  id := "us.cfr17.rule144.conditions.holding-period"
  kind := .temporal
  provision := CFR17_230_144.s230_144_d_1_i
  sha256 := "3ff0c7a3b99d12d06ed92dae46ff569415fa777614bfa6bd72314ad8a760acae"
  quote := "a minimum of six months must elapse between the later of the date of the acquisition of the securities from the issuer, or from an affiliate of the issuer, and any resale"
  interpretation := "The holding period is whole months elapsed, as in `Rule144` (`us.cfr17.rule144.holding-period-months`), with (d)(1)(iii), (d)(2) and the (d)(3) tacking rules folded into the input. It is breached when under six months are held, or when the issuer is not a 90-day reporting issuer and under one year is held."
  alternatives := [
    { reading := "(reporting issuer and under six months) or (not a reporting issuer and under one year)."
      rejectedBecause := "Equivalent in two-valued logic, but with the reporting status unknown it could not decide a sale under six months, which the text makes a breach either way." }]
  effect := "`holding.violated` = any [holdingMonths < 6, all [not issuerReporting90d, holdingMonths < 12]]."
  affects := [``holding, ``holdingMonths]

@[observation] def obsEstates : Observation where
  id := "us.cfr17.rule144.conditions.non-affiliate-estates"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_d_3_vii
  sha256 := "f66c887c46e43612824cd383f1c1f9b1f995323a7cbd4999363adc395214478b"
  quote := "no holding period is required if the estate is not an affiliate of the issuer or if the securities are sold by a beneficiary of the estate who is not such an affiliate"
  interpretation := "A non-affiliate estate or estate beneficiary needs no holding period ((d)(3)(vii) and its Note) and is outside (f) ((f)(3)(i)). (c) and (h) still apply, as the Note says; (h) binds affiliates only in this model, so for them only (c) remains. `Rule144` (the (b)(1) model) has no such carve-out, which is why `refines_b1` assumes the seller is not an estate."
  effect := "Exceptions `nonAffiliateEstate` of `holding` and `manner`: all [sellerCapacity = estate, not sellerAffiliate]."
  affects := [``nonAffiliateEstate, ``sellerCapacity]

@[observation] def obsVolume : Observation where
  id := "us.cfr17.rule144.conditions.volume-limit-inputs"
  kind := .definitionDependency
  provision := CFR17_230_144.s230_144_e_1
  sha256 := "9466f7f8050b414f142a2f5c5b2cb33077991624cda06b536367829ca6f9d24e"
  quote := "the amount of securities sold, together with all sales of securities of the same class sold for the account of such person within the preceding three months, shall not exceed the greatest of:"
  interpretation := "Whether the sale exceeds the (e)(1) limit (the greatest of 1% of the class, and the two four-week average trading volumes) or the (e)(2) debt limit, computed with the (e)(3) aggregation rules, is an input; the model does not compute volumes."
  effect := "Facts `volumeExceedsE1` and `volumeExceedsE2`; `volume.violated` picks one by `securitiesDebt`."
  affects := [``volume, ``volumeExceedsE1, ``volumeExceedsE2]

@[observation] def obsManner : Observation where
  id := "us.cfr17.rule144.conditions.manner-of-sale"
  kind := .definitionDependency
  provision := CFR17_230_144.s230_144_f_1
  sha256 := "07c32215a2959c1b36b0691eef934141f95f379f421bab35c05b43f8ebb3ec5e"
  quote := "The securities shall be sold in one of the following manners:"
  interpretation := "The manner of sale is an enum of the three (f)(1) manners and `other`; whether a transaction is a brokers' transaction ((g)) or a riskless principal transaction ((f)(1)(iii)(A)-(C)) is decided by whoever supplies it. (f)(2)(i) solicitation and (f)(2)(ii) payments to others are separate facts. (f)(3) exempts non-affiliate estates and debt securities."
  effect := "`manner.violated` = any [saleManner ∉ (f)(1), sellerSolicited, sellerPaidOther], with exceptions for (f)(3)(i) and (f)(3)(ii)."
  affects := [``manner, ``saleManner, ``f3iiDebt]

@[observation] def obsForm144 : Observation where
  id := "us.cfr17.rule144.conditions.form-144-thresholds"
  kind := .ambiguity
  provision := CFR17_230_144.s230_144_h_1
  sha256 := "203bae2c4979535b794fa4df4b188e09687f5e9a048c600805cd1e28b9acac99"
  quote := "exceeds 5,000 shares or other units or has an aggregate sale price in excess of $50,000"
  interpretation := "\"During any period of three months\" is read as the three months that include this sale; the amounts are inputs (units, and price in US cents) compared strictly with 5,000 units and 5,000,000 cents. Whether the notice was filed as (h)(1) or (h)(2) and (h)(3) require is one fact. (h)(1) covers 90-day reporting issuers and (h)(2) non-reporting ones; an issuer reporting for fewer than 90 days falls in neither as written, which the fact leaves to the person supplying it."
  alternatives := [
    { reading := "Check every rolling three-month window around the sale."
      rejectedBecause := "The notice is filed for the sale being made; the window that matters is the one that includes it." }]
  effect := "`form144.violated` = all [any [form144Units > 5000, form144PriceCents > 5000000], not form144Filed]."
  affects := [``form144, ``form144Units, ``form144PriceCents, ``form144Filed]

@[observation] def obsShell : Observation where
  id := "us.cfr17.rule144.conditions.shell-issuers"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_i_2
  sha256 := "74af5002ff43ab1931dce697787ec8ac741892fb02cc6a17ab50072b0be24da2"
  quote := "Notwithstanding paragraph (i)(1), if the issuer of the securities previously had been an issuer described in paragraph (i)(1)(i) but has ceased to be an issuer described in paragraph (i)(1)(i)"
  interpretation := "Paragraph (i) is a rule: the harbour is unavailable for securities of a current or former shell issuer, except one (i)(1)(i) itself excludes (business combination related shell companies, asset-backed issuers) and a former shell cured under (i)(2) (reporting, its reports filed for 12 months, Form 10 information filed at least twelve months ago). `Rule144` takes all of this as the one fact `shellIssuerExcluded`; `toB1` computes that fact from this rule."
  effect := "Rule `shell` with exceptions `i1iExcepted` and `i2Cured`; `shellExcluded` for the translation."
  affects := [``shell, ``i1iExcepted, ``i2Cured, ``shellExcluded]

@[observation] def obsEvasion : Observation where
  id := "us.cfr17.rule144.conditions.evasion-scheme"
  kind := .discretion
  provision := CFR17_230_144.s230_144_preliminary_note
  sha256 := "378cd561cf676c6e6e29730181327c57671ab578873ac3d8eb3b6dd3f8785ca1"
  quote := "is part of a plan or scheme to evade the registration requirements of the Act"
  interpretation := "Whether a sale is part of a plan or scheme to evade registration is a judgement the model cannot make; it is an input, and when true the harbour is unavailable even if every other condition is met."
  effect := "Rule `evasion`: fires on `evasionPlan`."
  affects := [``evasion, ``evasionPlan]

@[observation] def obsOwnAccount : Observation where
  id := "us.cfr17.rule144.conditions.own-account"
  kind := .definitionDependency
  provision := CFR17_230_144.s230_144_b_1_i
  sha256 := "fa57ef620ce2c2dafbd4d6f496d94a3bc5f6c7f853a434f94977c6cc0b814358"
  quote := "who sells restricted securities of the issuer for his or her own account"
  interpretation := "Every fact of this model describes the sale for the account of one person, the seller; so in the translation to the (b)(1) model the seller sells for their own account."
  effect := "`toB1` sets `Rule144.ownAccount` to true."
  affects := [``toB1]

@[observation] def obsPreliminaryNote : Observation where
  id := "us.cfr17.rule144.conditions.preliminary-note"
  kind := .scope
  provision := CFR17_230_144.s230_144_preliminary_note
  sha256 := "378cd561cf676c6e6e29730181327c57671ab578873ac3d8eb3b6dd3f8785ca1"
  quote := "Certain basic principles are essential to an understanding of the registration requirements"
  interpretation := "The Preliminary Note explains the background: a sale must be registered unless an exemption applies, section 4(1) exempts transactions by a person \"other than an issuer, underwriter, or dealer\", and Rule 144 is a safe harbor from the definition of underwriter. Its \"unless\", \"other than\" and \"however\" clauses state that background, not further conditions, and fix what the verdicts mean (as in `Rule144`). The one operative limit in the Note, the plan or scheme to evade registration, is rule `evasion` (see `us.cfr17.rule144.conditions.evasion-scheme`)."
  effect := "None beyond rule `evasion`."
  affects := [``evasion]

@[observation] def obsB1ii : Observation where
  id := "us.cfr17.rule144.conditions.b1ii-non-reporting"
  kind := .scope
  provision := CFR17_230_144.s230_144_b_1_ii
  sha256 := "e365764e82e47f6cb8428153b603253e80f54f4177c8908e33455d45f8ec3cc0"
  quote := "If the issuer of the securities is not, or has not been for a period of at least 90 days immediately before the sale, subject to the reporting requirements"
  interpretation := "(b)(1)(ii) is the safe harbour for a non-affiliate of a non-reporting issuer, on condition (d) only. Its exemption marker is the harbour itself, not an exception to a condition. It is encoded by the scope of the conditions: `currentInfo` applies to a non-affiliate only when the issuer has reported for 90 days, and `holding` requires one year when it has not."
  effect := "`currentInfo.applies` = any [sellerAffiliate, issuerReporting90d]."
  affects := [``currentInfo, ``holding, ``issuerReporting90d]

@[observation] def obsVolumeExcept : Observation where
  id := "us.cfr17.rule144.conditions.volume-except"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_e
  sha256 := "027751c94a58328f41a376b52361eb65e3c06e1959efe1b54aa05ed6a9f659e2"
  quote := "Except as hereinafter provided"
  interpretation := "\"Except as hereinafter provided\" points to the rest of (e): the debt-securities limit of (e)(2), encoded as the alternative `volumeExceedsE2` for debt, and the aggregation rules, folded into the volume facts. The \"regardless of whether those securities are restricted\" clauses of (e)(1) and (e)(2) widen the limit to all affiliate sales, which the model does by applying `volume` to every affiliate. The \"if no such notice is required\" date in (e)(1)(ii) is part of computing the limit and is folded into `volumeExceedsE1`."
  effect := "Rule `volume`: debt uses `volumeExceedsE2`, other securities `volumeExceedsE1`; no restricted-securities condition."
  affects := [``volume, ``volumeExceedsE1, ``volumeExceedsE2]

@[observation] def obsPaidOther : Observation where
  id := "us.cfr17.rule144.conditions.executing-broker-paid"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_f_2_ii
  sha256 := "18037a6049c8715892bbae0166107468ed53b9c6e8c728baba0aadb0f276a513"
  quote := "other than the broker or dealer who executes the order to sell the securities"
  interpretation := "Payment to the broker or dealer who executes the order is outside (f)(2)(ii). The exclusion is part of the fact: `sellerPaidOther` is true only for a payment to someone else."
  effect := "Fact `sellerPaidOther`."
  affects := [``sellerPaidOther, ``manner]

@[observation] def obsMannerExclusions : Observation where
  id := "us.cfr17.rule144.conditions.manner-exclusions"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_f_3
  sha256 := "a86b1c5e6903ca4562df65774962d5632453a03bf375cb41cf7a3dc031f33af4"
  quote := "Paragraph (f) of this section shall not apply to:"
  interpretation := "(f)(3)(i) (a non-affiliate estate or beneficiary) and (f)(3)(ii) (debt securities) are exceptions to rule `manner`. Because `manner` applies only to affiliates, the (f)(3)(i) exception cannot change a verdict; it is kept so the rule mirrors the text."
  effect := "Exceptions `f3i-non-affiliate-estate` and `f3iiDebt` on `manner` (`debt_clears_manner`)."
  affects := [``manner, ``f3iiDebt]

@[observation] def obsShellDefinition : Observation where
  id := "us.cfr17.rule144.conditions.shell-definition"
  kind := .carveOut
  provision := CFR17_230_144.s230_144_i_1
  sha256 := "44af6fab96036a8828cefd61b6d0ed5eed28acc06f972000ae48338992aeb015"
  quote := "This section is not available for the resale of securities initially issued by an issuer defined below:"
  interpretation := "(i)(1) is rule `shell`. Its sub-paragraphs define the issuers caught: (i)(1)(i)(A) and (B)(1)-(3) (no or nominal operations, and no or nominal assets, cash only, or cash and nominal assets) describe a shell, and (i)(1)(ii) a former one; their markers are limbs of the definition, folded into the enum `shellStatus`. The \"other than a business combination related shell company ... or an asset-backed issuer\" exclusion in (i)(1)(i) is exception `i1iExcepted`."
  effect := "Rule `shell`: fires on `shellStatus` current or former, unless `i1iExcepted` or `i2Cured`."
  affects := [``shell, ``shellStatus, ``i1iExcepted]

def observations : List Observation := [
  obsScope, obsAffiliateLookback, obsCurrentInfo, obsOneYear, obsHolding, obsEstates, obsVolume,
  obsManner, obsForm144, obsShell, obsEvasion, obsOwnAccount,
  obsPreliminaryNote, obsB1ii, obsVolumeExcept, obsPaidOther, obsMannerExclusions, obsShellDefinition]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Agreement with the (b)(1) model `Lexcore.US.CFR17.Rule144` -/

section atoms
variable {ρ : Env}

theorem eval_all (cs : List Cond) : eval ρ (.all cs) = evalAll ρ cs := by simp [eval]
theorem eval_any (cs : List Cond) : eval ρ (.any cs) = evalAny ρ cs := by simp [eval]
theorem eval_not (c : Cond) : eval ρ (.not c) = (eval ρ c).not := by simp [eval]
theorem evalAll_nil : evalAll ρ [] = .yes := by simp [evalAll]
theorem evalAll_cons (c : Cond) (cs : List Cond) :
    evalAll ρ (c :: cs) = Tri.and (eval ρ c) (evalAll ρ cs) := by simp [evalAll]
theorem evalAny_nil : evalAny ρ [] = .no := by simp [evalAny]
theorem evalAny_cons (c : Cond) (cs : List Cond) :
    evalAny ρ (c :: cs) = Tri.or (eval ρ c) (evalAny ρ cs) := by simp [evalAny]

theorem eval_bool_yes {f : Nat} : eval ρ (.bool f true) = .yes ↔ ρ.bool f = some true := by
  simp only [eval]; cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_bool_no {f : Nat} : eval ρ (.bool f true) = .no ↔ ρ.bool f = some false := by
  simp only [eval]; cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

theorem eval_cmp_yes {op : CmpOp} {f : Nat} {n : Int} :
    eval ρ (.cmp op f n) = .yes ↔ ∃ k, ρ.int f = some k ∧ op.test k n = true := by
  simp only [eval]; cases h : ρ.int f with
  | none => simp [atom]
  | some k => cases ht : op.test k n <;> simp [atom, Tri.ofBool, ht]

theorem eval_cmp_no {op : CmpOp} {f : Nat} {n : Int} :
    eval ρ (.cmp op f n) = .no ↔ ∃ k, ρ.int f = some k ∧ op.test k n = false := by
  simp only [eval]; cases h : ρ.int f with
  | none => simp [atom]
  | some k => cases ht : op.test k n <;> simp [atom, Tri.ofBool, ht]

theorem eval_enumIn_yes {f : Nat} {vs : List Nat} :
    eval ρ (.enumIn f vs) = .yes ↔ ∃ k, ρ.enum f = some k ∧ vs.contains k = true := by
  simp only [eval]; cases h : ρ.enum f with
  | none => simp [atom]
  | some k => cases ht : vs.contains k <;> simp only [atom, ht, Tri.ofBool] <;> simpa using ht

theorem eval_enumIn_no {f : Nat} {vs : List Nat} :
    eval ρ (.enumIn f vs) = .no ↔ ∃ k, ρ.enum f = some k ∧ vs.contains k = false := by
  simp only [eval]; cases h : ρ.enum f with
  | none => simp [atom]
  | some k => cases ht : vs.contains k <;> simp only [atom, ht, Tri.ofBool] <;> simpa using ht

end atoms

section tri
variable (x : Tri)
theorem yes_and : Tri.and .yes x = x := by cases x <;> rfl
theorem no_and : Tri.and .no x = .no := by cases x <;> rfl
theorem and_yes : Tri.and x .yes = x := by cases x <;> rfl
theorem and_no : Tri.and x .no = .no := by cases x <;> rfl
theorem no_or : Tri.or .no x = x := by cases x <;> rfl
theorem yes_or : Tri.or .yes x = .yes := by cases x <;> rfl
theorem or_no : Tri.or x .no = x := by cases x <;> rfl
theorem or_yes : Tri.or x .yes = .yes := by cases x <;> rfl
theorem not_yes : Tri.not .yes = .no := rfl
theorem not_no : Tri.not .no = .yes := rfl
end tri

theorem toOpt_yes {t : Tri} : Tri.toOpt t = some true ↔ t = .yes := by cases t <;> simp [Tri.toOpt]
theorem toOpt_no {t : Tri} : Tri.toOpt t = some false ↔ t = .no := by cases t <;> simp [Tri.toOpt]

/-- **Agreement with the (b)(1) model.** For a coherent input about a non-affiliate seller who
is not an estate, `compliant` here (the harbour is available under every condition) implies
`compliant` in `Lexcore.US.CFR17.Rule144` on the translated facts. -/
theorem refines_b1 (ρ : Env) (hc : pack.verdict ρ = .compliant)
    (ha : ρ.bool sellerAffiliate = some false) (hcap : ρ.enum sellerCapacity = some 1)
    (hcoh : Coherent ρ) : Rule144.pack.verdict (toB1 ρ) = .compliant := by
  have hs := compliant_scope_yes pack ρ hc
  have hr := compliant_all_rules_no pack ρ hc
  have hC := hr currentInfo (by simp [pack, rules])
  have hD := hr holding (by simp [pack, rules])
  have hI := hr shell (by simp [pack, rules])
  simp only [pack, scope, holds, eval_all, eval_any, evalAll_cons, evalAll_nil, evalAny_cons,
    evalAny_nil, Tri.and_eq_yes, Tri.or_eq_yes, eval_bool_yes, ha, reduceCtorEq, or_false,
    and_true] at hs
  obtain ⟨hrel, hres⟩ := hs
  have hR : ρ.bool securitiesRestricted = some true := by simpa using hres
  have eR : eval ρ (holds securitiesRestricted) = .yes := eval_bool_yes.2 hR
  have eRel : eval ρ (holds reliesOnRule144) = .yes := eval_bool_yes.2 hrel
  have eA : eval ρ (holds sellerAffiliate) = .no := eval_bool_no.2 ha
  have eCap : eval ρ (.enumIn sellerCapacity [estate]) = .no := eval_enumIn_no.2 ⟨1, hcap, rfl⟩
  -- (d): the holding period is met
  simp only [Rule.fires, holding, nonAffiliateEstate, anyExc, Exception.value, eval_all, eval_any,
    eval_not, evalAll_cons, evalAll_nil, evalAny_cons, evalAny_nil, notHolds, eR, eCap, yes_and,
    no_and, and_yes, or_no, not_no, Tri.or_eq_no,
    Tri.and_eq_no, Tri.not_eq_no, eval_bool_yes, eval_cmp_no] at hD
  obtain ⟨⟨k, hk, hk6⟩, hD2⟩ := hD
  simp only [CmpOp.test, decide_eq_false_iff_not] at hk6
  -- (i): paragraph (i) does not exclude the securities
  have hx : shellExcluded ρ = .no := by
    unfold shellExcluded
    simp only [Rule.fires] at hI
    rw [show shell.applies = holds reliesOnRule144 from rfl, eRel, yes_and] at hI
    exact hI
  have hin : Rule144.inScope (toB1 ρ) := by
    refine ⟨hR, ?_, rfl, ?_⟩
    · show (ρ.bool sellerAffiliate).map (!·) = some true
      rw [ha]; rfl
    · show Tri.toOpt (shellExcluded ρ) = some false
      rw [hx]; rfl
  have hmonths : (toB1 ρ).int Rule144.monthsHeld = some k := hk
  have year : 12 ≤ k → eval (toB1 ρ) Rule144.harbour = .yes := fun h12 => by
    simp only [Rule144.harbour, eval, evalAny, Tri.or_eq_yes]
    exact Or.inl (Rule144.eval_held_yes.2 ⟨k, hmonths, h12⟩)
  have hh : eval (toB1 ρ) Rule144.harbour = .yes := by
    by_cases h12 : 12 ≤ k
    · exact year h12
    have hrep90 : ρ.bool issuerReporting90d = some true := by
      rcases hD2 with h | ⟨k', hk', hk12⟩
      · exact h
      · rw [hk] at hk'; cases hk'
        simp [CmpOp.test] at hk12; omega
    -- (c): current public information under (c)(1)
    have eR90 : eval ρ (holds issuerReporting90d) = .yes := eval_bool_yes.2 hrep90
    have eGe : eval ρ (.cmp .ge holdingMonths 12) = .no :=
      eval_cmp_no.2 ⟨k, hk, by simp [CmpOp.test]; omega⟩
    simp only [Rule.fires, currentInfo, b1iOneYear, anyExc, Exception.value, eval_all, eval_any,
      eval_not, evalAll_cons, evalAll_nil, evalAny_cons, evalAny_nil, notHolds, eA, eR90, eGe,
      yes_and, and_yes, and_no, or_no, or_yes, not_no,
      Tri.not_eq_no, Tri.or_eq_yes, Tri.and_eq_yes, Tri.not_eq_yes, 
      eval_bool_no] at hC
    rcases hC with ⟨hf, hxb⟩ | ⟨hrep, -⟩
    · simp only [Rule144.harbour, eval, evalAny, evalAll, Tri.or_eq_yes, Tri.and_eq_yes]
      refine Or.inr (Or.inl ⟨Rule144.eval_holds_yes.2 hrep90,
        Rule144.eval_held_yes.2 ⟨k, hmonths, by omega⟩, Rule144.eval_holds_yes.2 ?_, trivial⟩)
      show Tri.toOpt (eval ρ (.all [holds filedReports12m, holds xbrlSubmitted12m])) = some true
      rw [eval_all, evalAll_cons, evalAll_cons, evalAll_nil, hf, hxb]
      rfl
    · rw [hcoh hrep90] at hrep; cases hrep
  rw [Rule144.verdict_of_fires _ hin, Rule144.fires_eq, hh]
  rfl

theorem and_and_no {a b c : Tri} (h : Tri.and b c = .no) : Tri.and (Tri.and a b) c = .no := by
  rcases Tri.and_eq_no.1 h with h | h
  · rw [h, and_no, no_and]
  · rw [h, and_no]

/-- **The (b)(1) harbour clears (c), (d) and (i).** When the (b)(1) model finds the safe harbour
available on the translated facts, the current-information, holding-period and shell rules of
this model do not fire. -/
theorem b1_available_clears (ρ : Env) (h : Rule144.pack.verdict (toB1 ρ) = .compliant) :
    currentInfo.fires ρ = .no ∧ holding.fires ρ = .no ∧ shell.fires ρ = .no := by
  obtain ⟨⟨-, hna, -, hsh⟩, k, hk, hbasis⟩ := Rule144.compliant_has_known_basis _ h
  have hk' : ρ.int holdingMonths = some k := hk
  have ha : ρ.bool sellerAffiliate = some false := by
    have : (ρ.bool sellerAffiliate).map (!·) = some true := hna
    cases h' : ρ.bool sellerAffiliate with
    | none => rw [h'] at this; cases this
    | some b => rw [h'] at this; cases b <;> simp_all
  have hx : shellExcluded ρ = .no := toOpt_no.1 hsh
  have eA : eval ρ (holds sellerAffiliate) = .no := eval_bool_no.2 ha
  have eAb : eval ρ (.bool sellerAffiliate true) = .no := eval_bool_no.2 ha
  have e6 : eval ρ (.cmp .lt holdingMonths 6) = .no := by
    refine eval_cmp_no.2 ⟨k, hk', ?_⟩
    simp only [CmpOp.test, decide_eq_false_iff_not]; omega
  refine ⟨?_, ?_, and_and_no hx⟩
  · rcases hbasis with h12 | ⟨-, hrep, hinfo⟩
    · have eGe : eval ρ (.cmp .ge holdingMonths 12) = .yes :=
        eval_cmp_yes.2 ⟨k, hk', by simp [CmpOp.test]; omega⟩
      simp only [Rule.fires, currentInfo, b1iOneYear, anyExc, Exception.value, eval_all,
        evalAll_cons, evalAll_nil, eval_not, notHolds, eAb, eGe, not_no, and_yes,
        not_yes, and_no, or_no]
    · have eR90 : eval ρ (holds issuerReporting90d) = .yes := eval_bool_yes.2 hrep
      have hinfo' : eval ρ (.all [holds filedReports12m, holds xbrlSubmitted12m]) = .yes :=
        toOpt_yes.1 hinfo
      simp only [eval_all, evalAll_cons, evalAll_nil, Tri.and_eq_yes] at hinfo'
      obtain ⟨hf, hxb, -⟩ := hinfo'
      simp only [Rule.fires, currentInfo, eval_all, eval_any, eval_not, evalAll_cons, evalAll_nil,
        evalAny_cons, eR90, hf, hxb, yes_and, yes_or, not_yes, and_no, no_and]
  · have hv : eval ρ holding.violated = .no := by
      rcases hbasis with h12 | ⟨-, hrep, -⟩
      · have e12 : eval ρ (.cmp .lt holdingMonths 12) = .no :=
          eval_cmp_no.2 ⟨k, hk', by simp [CmpOp.test]; omega⟩
        simp only [holding, eval_any, eval_all, evalAll_cons, evalAll_nil, evalAny_cons,
          evalAny_nil, e6, e12, and_no, no_and, or_no]
      · have eR90 : eval ρ (.bool issuerReporting90d true) = .yes := eval_bool_yes.2 hrep
        simp only [holding, eval_any, eval_all, evalAll_cons, evalAll_nil, evalAny_cons,
          evalAny_nil, eval_not, notHolds, e6, eR90, not_yes, no_and, or_no]
    simp only [Rule.fires, hv, and_no, no_and]

/-! ## Worked examples -/

/-- An affiliate of a 90-day reporting issuer (current information), restricted securities held
eight months, 3,000 units sold through a broker, no solicitation, never a shell: available. -/
def exAffiliateOk : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (5, true), (6, true), (7, true),
    (8, true), (11, false), (14, false), (15, false), (18, false), (23, false)]
    [(4, 1), (13, 0), (19, 0)] [(10, 8), (16, 3000), (17, 1500000)]

/-- The same affiliate selling 6,000 units without a Form 144: unavailable. -/
def exAffiliateNoForm144 : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (3, false), (5, true), (6, true), (7, true),
    (8, true), (11, false), (14, false), (15, false), (18, false), (23, false)]
    [(4, 1), (13, 0), (19, 0)] [(10, 8), (16, 6000), (17, 3000000)]

/-- A non-affiliate estate selling restricted securities of a former shell, never cured: the
estate needs no holding period, but (i) still makes the harbour unavailable. -/
def exEstateShell : Env :=
  Env.ofLists [(0, true), (1, false), (2, true), (5, true), (6, true), (7, true), (8, true),
    (20, false), (21, false), (23, false)] [(4, 0), (19, 2)] [(10, 0)]

theorem exAffiliateOk_available : pack.verdict exAffiliateOk = .compliant := by decide
theorem exAffiliateNoForm144_unavailable : pack.verdict exAffiliateNoForm144 = .violation := by
  decide
theorem exEstateShell_unavailable : pack.verdict exEstateShell = .violation := by decide

/-! ## Conditions (e), (f) and (h) on their own (issue #4) -/

/-- **(e), (f) and (h) bind affiliates only.** For a seller known not to be an affiliate, the
volume, manner-of-sale and Form 144 rules never fire, whatever else is unknown. -/
theorem non_affiliate_clears_e_f_h (ρ : Env) (h : ρ.bool sellerAffiliate = some false) :
    volume.fires ρ = .no ∧ manner.fires ρ = .no ∧ form144.fires ρ = .no := by
  have ha : eval ρ (holds sellerAffiliate) = .no := eval_bool_no.2 h
  refine ⟨?_, ?_, ?_⟩ <;>
    simp only [Rule.fires, volume, manner, form144, ha, no_and]

/-- **(f)(3)(ii): no manner-of-sale condition for debt securities.** -/
theorem debt_clears_manner (ρ : Env) (h : ρ.bool securitiesDebt = some true) :
    manner.fires ρ = .no := by
  have hx : anyExc ρ manner.exceptions = .yes := by
    rw [anyExc_eq_yes_iff]
    exact ⟨f3iiDebt, by simp [manner], by
      simp only [f3iiDebt, Exception.value, holds, eval, atom, h]; rfl⟩
  simp only [Rule.fires, hx, not_yes, and_no]

/-- An affiliate's sale of `units` units for `cents` US cents in three months, no Form 144 filed,
nothing else known. -/
def exNoForm144 (units cents : Int) : Env :=
  Env.ofLists [(1, true), (18, false)] [] [(16, units), (17, cents)]

/-- **(h): the thresholds are exclusive.** Exactly 5,000 units and USD 50,000 need no Form 144;
one more unit, or one more cent, does. -/
theorem form144_thresholds :
    form144.fires (exNoForm144 5000 5000000) = .no ∧
    form144.fires (exNoForm144 5001 5000000) = .yes ∧
    form144.fires (exNoForm144 5000 5000001) = .yes := by decide

/-- **(e): the debt and equity limits are separate.** An affiliate's equity sale that exceeds
the (e)(1) limit fires the volume rule even if the (e)(2) debt limit is unknown. -/
theorem volume_equity_limit :
    volume.fires (Env.ofLists [(1, true), (3, false), (11, true)] [] []) = .yes := by decide

end Lexcore.US.CFR17.Rule144Conditions

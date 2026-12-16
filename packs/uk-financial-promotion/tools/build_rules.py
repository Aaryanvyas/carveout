"""Build ``rules/fsma-s21.yaml`` for the uk-financial-promotion pack.

The FPO is too large to keep citations and marker handles in sync by hand: every exception entry
cites *every* corpus provision of the article(s) it covers and handles *every* exception marker in
them, so a re-ingest that adds, removes or re-ids a marker shows up here. The rule logic (the
``when`` conditions, reasons and statuses) lives in this file; the YAML is generated from it.

    uv run python packs/uk-financial-promotion/tools/build_rules.py          # rewrite the YAML
    uv run python packs/uk-financial-promotion/tools/build_rules.py --check  # exit 1 if stale

tests/packs/uk/test_uk_financial_promotion.py runs ``--check`` semantics.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PACK_DIR = Path(__file__).resolve().parents[1]
REPO = PACK_DIR.parents[1]
FSMA = REPO / "vendor" / "lexcore" / "corpus" / "legislation-uk" / "ukpga-2000-8-section-21.jsonl"
FPO = REPO / "vendor" / "lexcore" / "corpus" / "legislation-uk" / "uksi-2005-1529.jsonl"
OUT = PACK_DIR / "rules" / "fsma-s21.yaml"

S21 = "legislation-uk:ukpga/2000/8/section/21"
FPO_PREFIX = "legislation-uk:uksi/2005/1529/"

R1 = "uk.fsma.s21.financial_promotion_restriction"
CLAIMED = "fpo.unencoded_exemption_claimed"

NRT_OR_SOLICITED = {"in": ["comm.form", ["non_real_time", "solicited_real_time"]]}
WARNING_GIVEN = {
    "any": [
        "fpo.warning.accompanies_communication",
        {
            "all": [
                "fpo.warning.not_reasonably_practicable",
                "fpo.warning.oral_warning_at_start",
                {"le": ["fpo.warning.business_days_to_written_warning", 2]},
            ]
        },
    ]
}


def _load(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


# ---------------------------------------------------------------------------------------------
# Provision selection
# ---------------------------------------------------------------------------------------------

FPO_ROWS = _load(FPO)
S21_ROWS = {p["id"]: p for p in _load(FSMA)}


def art(*numbers: str, where=None) -> list[dict[str, Any]]:
    """All FPO provisions of the given articles (document order), optionally filtered."""
    keys = {f"article/{n}" for n in numbers}
    out = [p for p in FPO_ROWS if p["path"][0] in keys]
    if where is not None:
        out = [p for p in out if where(p["path"][1:])]
    if not out:
        raise SystemExit(f"no provisions for articles {numbers}")
    return out


def s21(*subs: str) -> list[dict[str, Any]]:
    out = []
    for s in subs:
        pid = f"{S21}{s}"
        if pid not in S21_ROWS:
            raise SystemExit(f"{pid} not in corpus")
        out.append(S21_ROWS[pid])
    return out


def markers(provs: list[dict[str, Any]]) -> list[str]:
    return [f"{p['id']}#{m['marker_id']}" for p in provs for m in p["exception_markers"]]


# ---------------------------------------------------------------------------------------------
# Exception entries
# ---------------------------------------------------------------------------------------------


class Ex:
    def __init__(
        self,
        id: str,
        status: str,
        provs: list[dict[str, Any]],
        *,
        when: Any = None,
        reason: str,
        extra_handles: list[str] = (),
    ):
        self.id, self.status, self.provs = id, status, provs
        self.when, self.reason = when, reason
        self.extra_handles = list(extra_handles)

    @property
    def cites(self) -> list[str]:
        return [p["id"] for p in self.provs]

    @property
    def handles(self) -> list[str]:
        return markers(self.provs) + self.extra_handles


# --- s21 itself (rule 1) ---------------------------------------------------------------------

S21_EXCEPTIONS = [
    Ex(
        "s21-2a-authorised-person",
        "encoded",
        s21("(2)", "(2)(a)"),
        when="communicator.is_authorised",
        reason="s21(2)(a): the restriction does not apply if A is an authorised person.",
    ),
    Ex(
        "s21-2b-approved-content",
        "encoded",
        s21("(2)(b)", "(2A)", "(2A)(a)", "(2A)(b)"),
        when={
            "all": [
                "approval.content_approved_by_authorised_person",
                {
                    "any": [
                        "approval.approver_has_s55na_permission",
                        "approval.within_s55nb_exemption",
                    ]
                },
            ]
        },
        reason="s21(2)(b) approval by an authorised person, which counts only if giving it is "
        "permitted under s55NA or within a s55NB exemption (s21(2A), the approval gateway).",
    ),
    Ex(
        "s21-3-overseas-without-uk-effect",
        "encoded",
        s21("(3)"),
        when={"all": ["comm.originates_outside_uk", {"not": "comm.capable_of_effect_in_uk"}]},
        reason="s21(3): a communication originating outside the UK is caught only if it is "
        "capable of having an effect in the UK.",
    ),
]

# --- FPO articles encoded on rule 1 --------------------------------------------------------------

# Arts 48(1)(b) and 50A(3)(a): the communicator need only *believe on reasonable grounds* that
# the recipient is a certified high net worth individual / self-certified sophisticated investor.
# The encoded entries test the statement itself (48(2), 50A(1)), which is narrower; the belief
# limb is a separate marked entry (BELIEF_LIMBS) that cites the paragraph granting it.
BELIEF_LIMB = {"48": ("(1)", "(b)"), "50A": ("(3)", "(a)")}


def _not_belief_limb(article: str):
    return lambda rest: tuple(rest) != BELIEF_LIMB[article]


ENCODED = [
    Ex(
        "fpo-art-12-overseas-recipients",
        "encoded",
        art("12"),
        when={
            "all": [
                {
                    "any": [
                        "fpo.a12.made_only_to_recipients_outside_uk",
                        "fpo.a12.directed_only_at_persons_outside_uk",
                        {
                            "all": [
                                {"not": "comm.originates_outside_uk"},
                                "fpo.a12.cond_a_indication_directed_outside_uk",
                                "fpo.a12.cond_b_indication_not_to_be_acted_on_in_uk",
                                "fpo.a12.cond_c_not_referred_to_from_uk_communication",
                                "fpo.a12.cond_d_systems_prevent_uk_engagement",
                            ]
                        },
                        {
                            "all": [
                                "comm.originates_outside_uk",
                                "fpo.a12.cond_c_not_referred_to_from_uk_communication",
                                "fpo.a12.cond_d_systems_prevent_uk_engagement",
                            ]
                        },
                    ]
                },
                {
                    "any": [
                        NRT_OR_SOLICITED,
                        {
                            "all": [
                                "comm.originates_outside_uk",
                                "fpo.a12.business_carried_on_only_outside_uk",
                            ]
                        },
                    ]
                },
            ]
        },
        reason="Art 12(1)(a)/(b) with the deemed cases of 12(3)(a)-(b) and the 12(2) limit on "
        "unsolicited real time communications. 12(3)(c), (5), (6) feed the "
        "fpo.a12.directed_only_at_persons_outside_uk judgement; 12(7) is revoked; 12(8) "
        "(claims management) is outside the pack scope.",
    ),
    Ex(
        "fpo-art-13-customers",
        "encoded",
        art("13"),
        when="fpo.a13.customer_to_supplier",
        reason="Art 13: communications from customers and potential customers to one supplier.",
    ),
    Ex(
        "fpo-art-14-follow-up",
        "encoded",
        art("14"),
        when={
            "all": [
                "fpo.a14.first_comm_exempt_by_indications",
                NRT_OR_SOLICITED,
                "fpo.a14.same_person_as_first",
                "fpo.a14.to_recipient_of_first",
                "fpo.a14.same_activity_and_investment",
                {"lt": ["fpo.a14.months_since_first_received", 12]},
            ]
        },
        reason="Art 14(1)-(3): follow-up communications within 12 months; 14(4) (who remains "
        "responsible) and 14(5) (transition) do not change whether the exemption applies.",
    ),
    Ex(
        "fpo-art-15-introductions",
        "encoded",
        art("15"),
        when={
            "all": [
                "fpo.a15.introduction_to_authorised_or_exempt_person",
                {"not": "fpo.a15.introducee_carries_on_excluded_activity"},
                {"not": "fpo.a15.introducer_connected_to_introducee"},
                {"not": "fpo.a15.reward_from_other_than_recipient"},
                "fpo.a15.recipient_not_seeking_advice",
            ]
        },
        reason="Art 15(1), (1A) carve-out for credit broking, P2P lending, certain consumer "
        "credit and claims management introducees, and the 15(2) conditions. The 'except' "
        "markers on 'exempt person'/'exempt agreements' are detector false positives "
        "(defined terms).",
    ),
    Ex(
        "fpo-art-16-1-exempt-persons",
        "encoded",
        art("16", where=lambda rest: not rest or rest[0] == "(1)"),
        when={
            "all": [
                NRT_OR_SOLICITED,
                "fpo.a16.made_by_exempt_person",
                "fpo.a16.for_exempt_business",
            ]
        },
        reason="Art 16(1) only; 16(1A) and 16(2) (appointed representatives) are a separate marked "
        "entry. 'except' markers on 'exempt person' are detector false positives.",
    ),
    Ex(
        "fpo-art-17-generic",
        "encoded",
        art("17"),
        when={"not": "fpo.a17.identifies_provider_or_activity_person"},
        reason="Art 17: generic promotions that identify no provider or person carrying on the "
        "activity.",
    ),
    Ex(
        "fpo-art-17a-caused-by-unauthorised",
        "encoded",
        art("17A"),
        when={
            "all": [
                "fpo.a17a.caused_by_unauthorised_made_by_authorised",
                {
                    "any": [
                        "fpo.a17a.authorised_person_prepared_content",
                        {"in": ["comm.form", ["solicited_real_time", "unsolicited_real_time"]]},
                    ]
                },
            ]
        },
        reason="Art 17A: communications an unauthorised person causes an authorised person to "
        "make, where the authorised person prepared the content or it is real time.",
    ),
    Ex(
        "fpo-art-19-investment-professionals",
        "encoded",
        art("19"),
        when={
            "any": [
                "fpo.a19.made_only_to_investment_professionals",
                "fpo.a19.directed_only_at_investment_professionals",
                {
                    "all": [
                        "fpo.a19.cond_a_indication_professional_experience",
                        "fpo.a19.cond_b_indication_others_should_not_rely",
                        "fpo.a19.cond_c_systems_prevent_others",
                    ]
                },
            ]
        },
        reason="Art 19(1)-(6); 19(7) (claims management) is outside the pack scope; the 'except' "
        "markers in 19(5)(b) are detector false positives ('exempt person').",
    ),
    Ex(
        "fpo-art-28-one-off",
        "encoded",
        art("28"),
        when={
            "all": [
                NRT_OR_SOLICITED,
                {
                    "any": [
                        "fpo.a28.one_off",
                        {
                            "all": [
                                "fpo.a28.cond_a_single_recipient_or_group",
                                "fpo.a28.cond_b_tailored_to_recipient",
                                "fpo.a28.cond_c_not_marketing_campaign",
                            ]
                        },
                    ]
                },
            ]
        },
        reason="Art 28: one off non-real time or solicited real time communications, with the "
        "28(2)-(3) deemed case.",
    ),
    Ex(
        "fpo-art-45-group-companies",
        "encoded",
        art("45"),
        when="fpo.a45.intra_group_body_corporate",
        reason="Art 45: communications between bodies corporate in the same group.",
    ),
    Ex(
        "fpo-art-47-disseminators",
        "encoded",
        art("47"),
        when="fpo.a47.made_only_to_publication_disseminators",
        reason="Art 47: communications to persons in the business of disseminating information.",
    ),
    Ex(
        "fpo-art-48-certified-hnw-individuals",
        "encoded",
        art("48", where=_not_belief_limb("48")),
        when={
            "all": [
                NRT_OR_SOLICITED,
                "fpo.a48.statement_complies_sch5_part1",
                "fpo.a48.statement_indicates_hnw",
                {"lt": ["fpo.a48.statement_months_since_signed", 12]},
                "fpo.para8_investments_only",
                {"not": "comm.relates_to_qualifying_cryptoasset"},
                WARNING_GIVEN,
                "fpo.a48.indications_present",
            ]
        },
        reason="Art 48(1)-(9). The not-a-qualifying-cryptoasset conjunct restates that 48(8) "
        "lists no qualifying cryptoasset (Sch 1 para 26F), so inconsistent facts cannot "
        "open the exemption. 48(3) defects are folded into the statement fact; the 48(9) "
        "business day definition into fpo.warning.business_days_to_written_warning.",
    ),
    Ex(
        "fpo-art-49-hnw-companies",
        "encoded",
        art("49"),
        when={
            "any": [
                "fpo.a49.made_only_to_hnw_entities",
                "fpo.a49.directed_only_at_hnw_entities",
                {
                    "all": [
                        "fpo.a49.cond_a_indication_description_and_availability",
                        "fpo.a49.cond_b_indication_others_should_not_act",
                        "fpo.a49.cond_c_systems_prevent_others",
                    ]
                },
                {
                    "all": [
                        "fpo.a49.made_to_single_recipient",
                        {
                            "any": [
                                {
                                    "all": [
                                        {"eq": ["fpo.a49.recipient_kind", "body_corporate"]},
                                        {
                                            "any": [
                                                {
                                                    "ge": [
                                                        "fpo.a49.recipient_capital_or_net_assets_pence",
                                                        500_000_000,
                                                    ]
                                                },
                                                {
                                                    "all": [
                                                        "fpo.a49.recipient_large_membership",
                                                        {
                                                            "ge": [
                                                                "fpo.a49.recipient_capital_or_net_assets_pence",
                                                                50_000_000,
                                                            ]
                                                        },
                                                    ]
                                                },
                                            ]
                                        },
                                    ]
                                },
                                {
                                    "all": [
                                        {
                                            "eq": [
                                                "fpo.a49.recipient_kind",
                                                "unincorporated_association_or_partnership",
                                            ]
                                        },
                                        {
                                            "ge": [
                                                "fpo.a49.recipient_capital_or_net_assets_pence",
                                                500_000_000,
                                            ]
                                        },
                                    ]
                                },
                                {
                                    "all": [
                                        {
                                            "eq": [
                                                "fpo.a49.recipient_kind",
                                                "high_value_trust_trustee",
                                            ]
                                        },
                                        {"ge": ["fpo.a49.trust_value_pence", 1_000_000_000]},
                                    ]
                                },
                            ]
                        },
                    ]
                },
            ]
        },
        reason="Art 49(1)-(7): thresholds GBP 500,000 / 5 million (2)(a)-(b) and 10 million "
        "(6) in pence. 49(8) (claims management) is outside the pack scope. The corpus "
        "text of art 49 has no qualifying cryptoasset restriction.",
    ),
    Ex(
        "fpo-art-50-certified-sophisticated",
        "encoded",
        art("50"),
        when={
            "all": [
                "fpo.a50.certificate_by_authorised_person",
                "fpo.a50.certificate_current",
                "fpo.a50.statement_signed_in_prescribed_terms",
                {"lt": ["fpo.a50.statement_months_since_signed", 12]},
                {"not": "fpo.a50.invites_engagement_with_certifier"},
                "fpo.a50.relates_only_to_certified_description",
                "fpo.a50.indications_present",
            ]
        },
        reason="Art 50(1)-(4). The 'except'/'unless'/'does not apply' markers inside the quoted "
        "statement and the 50(3)(a), (c) indications are detector false positives "
        "(prescribed wording, not carve-outs).",
    ),
    Ex(
        "fpo-art-50a-self-certified-sophisticated",
        "encoded",
        art("50A", where=_not_belief_limb("50A")),
        when={
            "all": [
                "fpo.a50a.statement_complies_sch5_part2",
                "fpo.a50a.statement_indicates_sophisticated",
                {"lt": ["fpo.a50a.statement_months_since_signed", 12]},
                "fpo.para8_investments_only",
                {"not": "comm.relates_to_qualifying_cryptoasset"},
                WARNING_GIVEN,
                "fpo.a50a.indications_present",
            ]
        },
        reason="Art 50A(1)-(9), as for art 48 (no form restriction: 50A(3) has none).",
    ),
    Ex(
        "fpo-art-51-associations",
        "encoded",
        art("51"),
        when={
            "all": [
                NRT_OR_SOLICITED,
                "fpo.a51.to_hnw_or_sophisticated_association",
                "fpo.a51.no_liability_beyond_commitment",
                {"not": "comm.relates_to_qualifying_cryptoasset"},
            ]
        },
        reason="Art 51(1), with the 51(2) qualifying cryptoasset carve-out.",
    ),
    Ex(
        "fpo-art-62-sale-of-body-corporate",
        "encoded",
        art("62"),
        when={
            "all": [
                "fpo.a62.communicator_eligible",
                "fpo.a62.share_deal_not_oeic",
                {
                    "any": [
                        {
                            "all": [
                                {"ge": ["fpo.a62.resulting_voting_shares_bps", 5000]},
                                "fpo.a62.all_parties_eligible",
                            ]
                        },
                        "fpo.a62.object_is_day_to_day_control",
                    ]
                },
            ]
        },
        reason="Art 62(1)-(5), including the 62(2)(a) open-ended investment company carve-out.",
    ),
    Ex(
        "fpo-art-69-admitted-securities",
        "encoded",
        art("69"),
        when={
            "all": [
                NRT_OR_SOLICITED,
                "fpo.a69.issuer_body_corporate_not_oeic",
                "fpo.a69.relates_only_to_group_relevant_investments",
                "fpo.a69.group_investments_on_relevant_market",
                {"not": "fpo.a69.is_or_includes_invitation"},
                {"not": "fpo.a69.inducement_re_other_investments"},
                {
                    "any": [
                        {"not": "fpo.a69.refers_to_past_price_or_yield"},
                        "fpo.a69.past_performance_warning",
                    ]
                },
            ]
        },
        reason="Art 69(1)-(5), including the OEIC, other-issuer and past-performance carve-outs.",
    ),
    Ex(
        "fpo-art-70-listing-and-prospectus-documents",
        "encoded",
        art("70", where=lambda rest: rest[:2] != ["(1)", "(e)"]),
        when={
            "all": [
                {"eq": ["comm.form", "non_real_time"]},
                "fpo.a70.in_listing_or_prospectus_document",
                {"not": "fpo.a70.is_poatr_advertisement"},
            ]
        },
        reason="Art 70(1)(a)-(d), excluding POATR advertisements; 70(1A) is revoked. 70(1)(e) "
        "(qualifying cryptoasset disclosure documents) is a separate marked entry.",
    ),
    Ex(
        "fpo-art-71-prospectus-material",
        "encoded",
        art("71"),
        when={
            "all": [
                {"eq": ["comm.form", "non_real_time"]},
                "fpo.a71.relates_to_prospectus",
                "fpo.a71.only_permitted_contents",
            ]
        },
        reason="Art 71; the 'does not apply' marker in 71(1)(d) ('is not yet available') is a "
        "detector false positive.",
    ),
    Ex(
        "fpo-art-73za-cryptoasset-registered-persons",
        "encoded",
        art("73ZA"),
        when={
            "all": [
                "comm.relates_only_to_qualifying_cryptoassets",
                {
                    "any": [
                        "fpo.a73za.by_registered_person",
                        {
                            "all": [
                                "fpo.a73za.on_behalf_of_registered_person",
                                {"eq": ["comm.form", "non_real_time"]},
                                "fpo.a73za.registered_person_prepared_content",
                            ]
                        },
                    ]
                },
                {"not": "fpo.a73za.in_breach_of_55l_or_137s"},
                "fpo.a73za.registered_person_is_exchange_or_wallet_provider",
                "fpo.a73za.registered_person_on_fca_register",
                {"not": "fpo.a73za.registered_person_is_authorised"},
            ]
        },
        reason="Art 73ZA(1)-(3): MLR-registered cryptoasset businesses, with the 73ZA(2) "
        "breach carve-out.",
    ),
]

# --- excluded ---------------------------------------------------------------------------------

EXCLUDED = [
    Ex(
        "fpo-part-v-deposits-and-relevant-insurance",
        "excluded",
        art("21", "22", "23", "24", "25", "26"),
        reason="FPO Part V (arts 21-26) exempts only communications about deposits (Sch 1 para 1) "
        "and relevant insurance activity (art 11(2)); the pack scope excludes both "
        "(comm.subject_matter).",
    ),
    Ex(
        "fpo-art-72b-72c-work-related-insurance",
        "excluded",
        art("72B", "72C"),
        reason="Arts 72B-72C concern work-related insurance (Sch 1 para 2), outside the pack "
        "scope (comm.subject_matter excludes all insurance).",
    ),
    Ex(
        "fpo-revoked-articles",
        "excluded",
        art("20B", "20C", "36"),
        reason="Arts 20B, 20C and 36 are revoked; the corpus text is an omission marker.",
    ),
    Ex(
        "fpo-part-vii-claims-management",
        "excluded",
        art("73A", "73B", "73C", "73D", "73E", "73F", "73G", "73H", "73I", "73J"),
        reason="FPO Part VII (arts 73A-73J) exempts only communications about controlled claims "
        "management activity (s21(1)(b)), outside the pack scope.",
    ),
]

# --- marked -------------------------------------------------------------------------------------

_M = "Not yet encoded: "
UNSOLICITED_RT = {"eq": ["comm.form", "unsolicited_real_time"]}
FROM_OUTSIDE_UK = "comm.originates_outside_uk"

# Necessary conditions of some marked articles that existing facts can already decide. A marked
# exception's `when` is `fpo.unencoded_exemption_claimed` AND these: when it is definitely no,
# the article cannot apply (marked value no); otherwise the article stays unknown (SPEC:
# marked = when AND unknown).
NECESSARY: dict[str, list[Any]] = {
    "fpo-art-28a-one-off-unsolicited": [UNSOLICITED_RT],  # 28A(1)
    "fpo-art-30-overseas-solicited-real-time":  # 30(1)
    [{"eq": ["comm.form", "solicited_real_time"]}, FROM_OUTSIDE_UK],
    "fpo-art-31-overseas-previously-overseas-customers":  # 31(1)
    [{"eq": ["comm.form", "non_real_time"]}, FROM_OUTSIDE_UK],
    "fpo-art-32-overseas-unsolicited-previous-customers": [UNSOLICITED_RT, FROM_OUTSIDE_UK],
    "fpo-art-33-overseas-unsolicited-knowledgeable": [UNSOLICITED_RT, FROM_OUTSIDE_UK],
    "fpo-art-55-professions-real-time":  # 55(1)
    [{"in": ["comm.form", ["solicited_real_time", "unsolicited_real_time"]]}],
    "fpo-art-55a-professions-non-real-time": [{"eq": ["comm.form", "non_real_time"]}],
    "fpo-art-61-sale-of-goods-and-services":  # 61(2), 61(3)(e)
    [NRT_OR_SOLICITED, {"not": "comm.relates_to_qualifying_cryptoasset"}],
    "fpo-art-70-1e-cryptoasset-disclosure-documents":  # 70(1)
    [{"eq": ["comm.form", "non_real_time"]}],
}

MARKED_SPEC: list[tuple[str, list[dict[str, Any]], str]] = [
    (
        "fpo-art-16-1a-2-appointed-representatives",
        art("16", where=lambda rest: bool(rest) and rest[0] in ("(1A)", "(2)")),
        _M + "art 16(1A), (2) appointed representatives: needs s39 appointed representative "
        "status, the principal's acceptance of responsibility and whether the communication "
        "would comply with s137R financial promotion rules if made by the principal.",
    ),
    (
        "fpo-art-18-mere-conduits",
        art("18"),
        _M + "art 18 needs facts on the conduit's principal purpose, who devised the content and "
        "editorial control (18(2)-(3)); 18(4) keeps the restriction for whoever caused the "
        "communication; 18(5) excludes electronic commerce communications.",
    ),
    (
        "fpo-art-18a-electronic-commerce-conduits",
        art("18A"),
        _M + "art 18A depends on mere conduit, caching and hosting categories under the Electronic "
        "Commerce (EC Directive) Regulations 2002.",
    ),
    (
        "fpo-art-20-journalists",
        art("20"),
        _M + "art 20 needs journalist-devised content in a qualifying publication (RAO art 54 "
        "certificate) and, where 20(3)-(4) disclosure is required, one of the 20(2) "
        "conditions.",
    ),
    (
        "fpo-art-20a-director-broadcasts",
        art("20A"),
        _M + "art 20A needs the qualifying service, the speaker's role in the undertaking and the "
        "conditions on the investments promoted.",
    ),
    (
        "fpo-art-28a-one-off-unsolicited",
        art("28A"),
        _M + "art 28A needs the 28A(2) conditions (belief that the recipient understands the risks "
        "and would expect to be contacted).",
    ),
    (
        "fpo-art-28b-real-time-introductions",
        art("28B"),
        _M + "art 28B real time introductions: multi-condition regime (28B(2)).",
    ),
    (
        "fpo-art-29-enactments",
        art("29"),
        _M + "art 29 communications required or authorised by enactments other than FSMA, subject "
        "to its 29(2) carve-outs.",
    ),
    (
        "fpo-art-30-overseas-solicited-real-time",
        art("30"),
        _M + "art 30 needs overseas communicator status and relevant investment activities.",
    ),
    (
        "fpo-art-31-overseas-previously-overseas-customers",
        art("31"),
        _M + "art 31 needs overseas communicator status and the previously overseas customer test.",
    ),
    (
        "fpo-art-32-overseas-unsolicited-previous-customers",
        art("32"),
        _M + "art 32 needs the previously overseas customer test and the 32(2)-(3) requirements.",
    ),
    (
        "fpo-art-33-overseas-unsolicited-knowledgeable",
        art("33"),
        _M + "art 33 needs the knowledgeable customer test and the 33(2)-(4) requirements.",
    ),
    (
        "fpo-art-34-governments-central-banks",
        art("34"),
        _M
        + "art 34 needs the issuer's identity and the 34(b)(ii) local-authority regulated credit "
        "agreement carve-out.",
    ),
    ("fpo-art-35-registered-societies", art("35"), _M + "art 35 registered society conditions."),
    (
        "fpo-art-37-financial-markets",
        art("37"),
        _M + "art 37 financial markets: depends on market status and the purpose of the "
        "communication.",
    ),
    (
        "fpo-art-38-placing-promotional-material",
        art("38"),
        _M + "art 38 communications to persons in the business of placing promotional material.",
    ),
    (
        "fpo-art-39-joint-enterprises",
        art("39"),
        _M + "art 39 joint enterprise participators (with its own carve-outs).",
    ),
    (
        "fpo-art-40-recognised-scheme-participants",
        art("40"),
        _M + "art 40 operators of recognised collective investment schemes.",
    ),
    (
        "fpo-art-41-bearer-market-rules",
        art("41"),
        _M + "art 41 bearer instruments: promotions required or permitted by market rules.",
    ),
    (
        "fpo-art-42-bearer-existing-holders",
        art("42"),
        _M + "art 42 bearer instruments: promotions to existing holders.",
    ),
    (
        "fpo-art-43-members-and-creditors",
        art("43"),
        _M + "art 43 members and creditors of certain bodies corporate (relevant investments of A "
        "or its group).",
    ),
    (
        "fpo-art-44-oeic-members-and-creditors",
        art("44"),
        _M + "art 44 members and creditors of open-ended investment companies.",
    ),
    (
        "fpo-art-46-qualifying-credit-to-bodies-corporate",
        art("46"),
        _M + "art 46 credit (Sch 1 paras 10-10BB) to bodies corporate.",
    ),
    (
        "fpo-art-46a-business-purpose-credit",
        art("46A"),
        _M + "art 46A P2P lending (Sch 1 para 4C) for business purposes, with its conditions and "
        "indications.",
    ),
    (
        "fpo-art-52-common-interest-group",
        art("52"),
        _M + "art 52 common interest group of a company: group membership and the prescribed "
        "indications and warnings.",
    ),
    (
        "fpo-art-53-settlors-trustees-personal-representatives",
        art("53"),
        _M + "art 53 communications between settlors, trustees and personal representatives.",
    ),
    (
        "fpo-art-54-beneficiaries",
        art("54"),
        _M + "art 54 communications to beneficiaries about a trust fund or estate.",
    ),
    (
        "fpo-art-55-professions-real-time",
        art("55"),
        _M + "art 55 real time communications by members of professions (excluded activities).",
    ),
    (
        "fpo-art-55a-professions-non-real-time",
        art("55A"),
        _M + "art 55A non-real time communications by members of professions, with prescribed "
        "content.",
    ),
    (
        "fpo-art-55b-insolvency-practitioners",
        art("55B"),
        _M + "art 55B insolvency practitioners acting as such.",
    ),
    (
        "fpo-art-56-parliamentary-commissioner-remedy",
        art("56"),
        _M + "art 56 remedies following a Parliamentary Commissioner report.",
    ),
    (
        "fpo-art-57-advertisers-in-publications",
        art("57"),
        _M + "art 57 persons receiving a publication because they advertised in it.",
    ),
    (
        "fpo-art-58-premises-management-companies",
        art("58"),
        _M + "art 58 interests in premises run by management companies.",
    ),
    (
        "fpo-art-59-annual-accounts",
        art("59"),
        _M + "art 59 annual accounts and directors' reports, with the 59(2)-(5) requirements.",
    ),
    (
        "fpo-art-60-employee-share-schemes",
        art("60"),
        _M + "art 60 employee share schemes (investments listed in 60(1)).",
    ),
    (
        "fpo-art-61-sale-of-goods-and-services",
        art("61"),
        _M + "art 61 sale of goods and supply of services; 61(3) disapplies it for qualifying "
        "insurance, collective investment scheme units, relevant credit, consumer hire and "
        "qualifying cryptoassets.",
    ),
    (
        "fpo-art-63-66-takeovers-of-relevant-unlisted-companies",
        art("63", "64", "65", "66"),
        _M + "arts 63-66 takeovers of relevant unlisted companies (ten-year unlisted test, offer "
        "conditions, warrants and application forms).",
    ),
    (
        "fpo-art-67-market-rules",
        art("67"),
        _M + "art 67 promotions required or permitted by market rules.",
    ),
    (
        "fpo-art-68-admission-to-markets",
        art("68"),
        _M + "art 68 promotions in connection with admission to certain UK and EEA markets.",
    ),
    (
        "fpo-art-70-1e-cryptoasset-disclosure-documents",
        art("70", where=lambda rest: rest[:2] == ["(1)", "(e)"]),
        _M + "art 70(1)(e) cites the FSMA 2000 (Cryptoassets) Regulations 2026; the corpus keeps "
        "prospective wording alongside in-force wording and gives no commencement status, so "
        "whether this limb is in force cannot be decided from the corpus.",
    ),
    (
        "fpo-art-72-employer-pension-products",
        art("72"),
        _M + "art 72 group personal / stakeholder pension communications by employers (72(2)).",
    ),
    (
        "fpo-art-72a-third-party-pension-products",
        art("72A"),
        _M + "art 72A pension communications to employees by third parties (72A(2)).",
    ),
    (
        "fpo-art-72d-employer-staff-mortgages",
        art("72D"),
        _M + "art 72D staff mortgage communications by employers (72D(2)).",
    ),
    (
        "fpo-art-72e-third-party-staff-mortgages",
        art("72E"),
        _M + "art 72E staff mortgage communications by third parties (72E(2)).",
    ),
    (
        "fpo-art-72f-exempt-staff-loans",
        art("72F"),
        _M + "art 72F exempt staff loans offered to employees.",
    ),
    ("fpo-art-73-advice-centres", art("73"), _M + "art 73 advice centres (73(2) requirements)."),
    (
        "fpo-art-73zb-berne-swiss-suppliers",
        art("73ZB"),
        _M + "art 73ZB registered Swiss suppliers under the Berne Financial Services Agreement "
        "(register entry covers services, clients and instruments).",
    ),
]

# s21(5)-(6) are the powers under which the FPO is made; its exemptions (encoded, marked and
# excluded entries alike) are what those markers point to. The marked entries carry them.
S21_5_6_MARKERS = markers(s21("(5)", "(6)", "(6)(a)", "(6)(b)", "(6)(c)", "(6)(d)"))


def _marked_when(ex_id: str) -> Any:
    extra = NECESSARY.get(ex_id, [])
    return {"all": [CLAIMED, *extra]} if extra else CLAIMED


MARKED = [
    Ex(i, "marked", provs, when=_marked_when(i), reason=r, extra_handles=S21_5_6_MARKERS)
    for i, provs, r in MARKED_SPEC
]

# The reasonable-belief limbs of arts 48 and 50A (see BELIEF_LIMB): pending only when an unencoded
# exemption is claimed and every other condition of the article that the facts can decide holds,
# so they never block a decision the statement facts already make.
BELIEF_LIMBS = [
    Ex(
        "fpo-art-48-1b-reasonable-belief-hnw",
        "marked",
        art("48", where=lambda rest: tuple(rest) == BELIEF_LIMB["48"]),
        when={
            "all": [
                CLAIMED,
                NRT_OR_SOLICITED,
                "fpo.para8_investments_only",
                {"not": "comm.relates_to_qualifying_cryptoasset"},
                WARNING_GIVEN,
                "fpo.a48.indications_present",
            ]
        },
        reason=_M + "art 48(1)(b) reasonable-belief limb: the exemption also covers an individual "
        "the communicator believes on reasonable grounds to be a certified high net "
        "worth individual; fpo-art-48-certified-hnw-individuals tests the 48(2) "
        "statement itself, which is narrower.",
    ),
    Ex(
        "fpo-art-50a-3a-reasonable-belief-sophisticated",
        "marked",
        art("50A", where=lambda rest: tuple(rest) == BELIEF_LIMB["50A"]),
        when={
            "all": [
                CLAIMED,
                "fpo.para8_investments_only",
                {"not": "comm.relates_to_qualifying_cryptoasset"},
                WARNING_GIVEN,
                "fpo.a50a.indications_present",
            ]
        },
        reason=_M + "art 50A(3)(a) reasonable-belief limb: the exemption also covers an "
        "individual the communicator believes on reasonable grounds to be a "
        "self-certified sophisticated investor; "
        "fpo-art-50a-self-certified-sophisticated tests the 50A(1) statement itself, "
        "which is narrower.",
    ),
]
MARKED += BELIEF_LIMBS
assert set(NECESSARY) <= {e.id for e in MARKED}


# ---------------------------------------------------------------------------------------------
# YAML emission
# ---------------------------------------------------------------------------------------------


def _scalar(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    return v if all(c.isalnum() or c in "._" for c in v) else json.dumps(v)


def _flow(c: Any) -> str | None:
    """Single-line rendering of leaf conditions; None if the condition needs a block."""
    if isinstance(c, str):
        return _scalar(c)
    ((op, arg),) = c.items()
    if op == "not" and isinstance(arg, str):
        return f"{{not: {_scalar(arg)}}}"
    if op == "in":
        return f"{{in: [{arg[0]}, [{', '.join(_scalar(v) for v in arg[1])}]]}}"
    if op in ("eq", "ge", "gt", "le", "lt"):
        return f"{{{op}: [{arg[0]}, {_scalar(arg[1])}]}}"
    return None


def _block(c: Any, indent: int) -> list[str]:
    """Lines for a condition as a mapping value at ``indent``."""
    pad = " " * indent
    flat = _flow(c)
    if flat is not None:
        return [pad + flat]
    ((op, arg),) = c.items()
    if op == "not":
        return [pad + "not:", *_block(arg, indent + 2)]
    lines = [pad + f"{op}:"]
    for x in arg:
        sub = _block(x, indent + 4)
        lines.append(pad + "  - " + sub[0].lstrip())
        lines.extend(sub[1:])
    return lines


def _wrap(text: str, indent: int, width: int = 99) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) + indent > width:
            lines.append(" " * indent + cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        lines.append(" " * indent + cur)
    return lines


def _ex_lines(ex: Ex) -> list[str]:
    out = [f"    - id: {ex.id}", f"      status: {ex.status}"]
    out.append("      cites:" + (" []" if not ex.cites else ""))
    out += [f"        - {json.dumps(c)}" for c in ex.cites]
    out.append("      handles:" + (" []" if not ex.handles else ""))
    out += [f"        - {json.dumps(h)}" for h in ex.handles]
    if ex.when is not None:
        flat = _flow(ex.when)
        if flat is not None:
            out.append(f"      when: {flat}")
        else:
            out.append("      when:")
            out += _block(ex.when, 8)
    out.append("      reason: >")
    out += _wrap(ex.reason, 8)
    return out


HEADER = f"""\
# GENERATED by packs/uk-financial-promotion/tools/build_rules.py from the corpus. Do not edit by
# hand: change the generator and re-run it (a test fails when this file is stale).
#
# One rule, {R1}: s21(1)(a) with the s21(2)/(2A) gateways, s21(3), every FPO article this pack
# encodes (`encoded`), every FPO article it does not yet encode (`marked`, each with a `when`:
# {CLAIMED} AND whatever necessary conditions existing facts can decide), and the
# out-of-scope or revoked articles (`excluded`). A marked exception is `when AND unknown`: when an
# unencoded exemption is claimed or may apply the rule escalates naming the articles; when
# {CLAIMED} is false every marked article is ruled out and a breach is a definite violation.
# Every exception cites all corpus provisions of its article(s) and handles all their markers
# (lint L1 checks the markers of exception citations too).
"""


def render() -> str:
    lines = [HEADER.rstrip("\n"), ""]
    r1_cites = s21(
        "(1)",
        "(1)(a)",
        "(2)",
        "(2)(a)",
        "(2)(b)",
        "(2A)",
        "(2A)(a)",
        "(2A)(b)",
        "(3)",
        "(5)",
        "(6)",
        "(6)(a)",
        "(6)(b)",
        "(6)(c)",
        "(6)(d)",
        "(8)",
        "(8)(a)",
        "(8)(b)",
        "(13)",
        "(14)",
    )
    lines += [
        f"- id: {R1}",
        "  title: Invitation or inducement to engage in investment activity communicated in the "
        "course of business by an unauthorised person without valid approval or an FPO exemption",
        "  cites:",
        *[f"    - {json.dumps(p['id'])}" for p in r1_cites],
        "  status: draft",
        "  review: {by: null, at: null, notes: null}",
        "  notes: >",
        *_wrap(
            "s21(1)(b) (claims management) is outside the pack scope. s21(4), (7), (9)-(12A) "
            "and (15) are definitional or enabling powers with no runtime effect; (11)-(12) "
            "markers concern FSMA Sch 2, which the definitions of controlled activity and "
            "investment already reflect in FPO Sch 1.",
            4,
        ),
        "  applies: comm.in_course_of_business",
        "  violated: comm.is_invitation_or_inducement",
        "  exceptions:",
    ]
    for ex in [*S21_EXCEPTIONS, *ENCODED, *MARKED, *EXCLUDED]:
        lines += _ex_lines(ex)
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    if "--check" in argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(f"{OUT} is stale; re-run {Path(__file__).name}", file=sys.stderr)
            return 1
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""EU MiCA packs: citations into the verbatim corpus, exception coverage, golden-scenario coverage,
and the Art 4(2) exemption edges checked directly against the engine."""

from __future__ import annotations

from functools import cache

import pytest

from carveout.dsl import load_pack as _load_pack
from carveout.engine import check, evaluate_rule, normalise_facts
from carveout.lint import lint_pack, pack_report
from carveout.model import Tri, Verdict

from ...conftest import PACKS

EU_PACKS = ["eu-mica-crypto", "eu-mica-casp", "eu-mica-market-abuse"]
MICA = "eurlex:32023R1114:"
FP_PREFIX = "detector false positive:"


@cache
def load(name: str):
    return _load_pack(PACKS / name)


def all_cites(pack):
    for r in pack.rules:
        for c in r.cites:
            yield r.id, "rule", c
        for ex in r.exceptions:
            for c in ex.cites:
                yield r.id, f"exception {ex.id}", c
    for c in pack.scope_cites:
        yield "<scope>", "scope", c


@pytest.mark.parametrize("name", EU_PACKS)
def test_lints_clean_and_all_draft(name):
    pack = load(name)
    assert lint_pack(pack) == []
    assert {r.status for r in pack.rules} == {"draft"}


@pytest.mark.parametrize("name", EU_PACKS)
def test_cites_resolve_into_verbatim_mica_and_are_not_recitals(name):
    pack = load(name)
    corpus = pack.corpus_index
    assert pack.corpus == ["eurlex/32023R1114"]
    for rid, where, c in all_cites(pack):
        assert c.startswith(MICA), (rid, where, c)
        prov = corpus.get(c)
        assert prov is not None, (rid, where, c)
        assert prov.kind == "rule", (rid, where, c, prov.kind)  # never a recital or definition
        assert prov.licence == "EUR-Lex-reuse" and prov.text, c


@pytest.mark.parametrize("name", EU_PACKS)
def test_every_cited_marker_is_handled(name):
    report = pack_report(load(name), run_scenarios=False)
    assert report["unhandled_markers"] == []
    assert all(m["status"] in ("encoded", "marked", "excluded") for m in report["markers"])


@pytest.mark.parametrize("name", EU_PACKS)
def test_facts_are_namespaced_and_documented(name):
    pack = load(name)
    for fact, spec in pack.facts.items():
        assert "." in fact, fact
        assert (spec.doc or "").strip(), fact


@pytest.mark.parametrize("name", EU_PACKS)
def test_excluded_exceptions_are_justified(name):
    for r in load(name).rules:
        for ex in r.exceptions:
            if ex.status == "excluded":
                reason = (ex.reason or "").strip()
                assert reason, (r.id, ex.id)
                # Either a detector false positive or a carve-out that belongs to another rule.
                assert reason.startswith(FP_PREFIX) or "Not a carve-out from this rule" in reason, (
                    r.id,
                    ex.id,
                )


@pytest.mark.parametrize("name", EU_PACKS)
def test_every_rule_has_golden_violation_escalate_and_no_fire_scenarios(name):
    """Each rule fires as a violation in some scenario, escalates in some scenario, and in some
    scenario applies but does not fire (evaluated with require_approved=False)."""
    pack = load(name)
    seen: dict[str, set[str]] = {r.id: set() for r in pack.rules}
    for sc in pack.scenarios:
        if sc.require_approved:
            continue
        for kind_rule, kind in sc.expect.findings.items():
            seen[kind_rule].add(kind)
        facts = normalise_facts(pack, sc.facts)
        for r in pack.rules:
            res = evaluate_rule(r, facts)
            if res.applies is Tri.YES and res.fires is Tri.NO:
                seen[r.id].add("no_fire")
    missing = {
        rid: {"violation", "escalate", "no_fire"} - s
        for rid, s in seen.items()
        if {"violation", "escalate", "no_fire"} - s
    }
    # A rule with a marked exception can never produce a violation, only escalate.
    marked = {r.id for r in pack.rules if any(ex.status == "marked" for ex in r.exceptions)}
    for rid in marked:
        if missing.get(rid) == {"violation"}:
            del missing[rid]
    assert missing == {}


# --------------------------------------------------------------------------- citation fixes


def test_suitability_is_art81_not_art72():
    casp = load("eu-mica-casp")
    suitability = casp.rule("eu.mica.art81.1.suitability_not_assessed")
    assert suitability.cites == [MICA + "art81(1)"]
    corpus = casp.corpus_index
    assert "conflicts of interest" in corpus.get(MICA + "art72").heading
    assert "advice" in corpus.get(MICA + "art81").heading.lower()
    for pack in map(load, EU_PACKS):
        for rid, _where, c in all_cites(pack):
            # Art 72 (conflicts), Art 67 (prudential) and Art 60 (financial entities) were
            # mis-cited by the fixture-era pack for suitability, client information and
            # authorisation.
            assert not c.startswith((MICA + "art72", MICA + "art67", MICA + "art60")), (rid, c)


def test_authorisation_is_art59():
    rule = load("eu-mica-casp").rule("eu.mica.art59.1.unauthorised_service")
    assert MICA + "art59(1)" in rule.cites


# --------------------------------------------------------------------------- Art 4(2) edges

NO_WHITE_PAPER_OFFER = {
    "offer.public_offer_in_union": True,
    "admission.sought_in_union": False,
    "product.kind": "crypto_asset_other",
    "product.unique_non_fungible": False,
    "actor.excluded_by_art2_2": False,
    "white_paper.drawn_up": False,
    "white_paper.notified": False,
    "white_paper.published": False,
    "white_paper.existing_published_per_art9": False,
    "offer.max_offerees_in_one_member_state": 5000,
    "offer.offerees_acting_on_own_account": True,
    "offer.consideration_first_12m_eur_cents": 500_000_000,
    "offer.addressed_solely_to_qualified_investors": False,
    "product.holdable_only_by_qualified_investors": False,
    "offer.purchasers_pay_consideration": True,
    "product.automatic_validation_reward": False,
    "product.is_utility_token": False,
    "product.use_limited_to_merchant_network": False,
    "offer.admission_intention_made_known": False,
    "offer.is_subsequent_offer": False,
    "transition.offer_ended_before_2024_12_30": False,
    "transition.admitted_before_2024_12_30": False,
}
WP_RULE = "eu.mica.art4.1bcd.white_paper_missing"


def fires(overrides: dict) -> Tri:
    pack = load("eu-mica-crypto")
    facts = normalise_facts(pack, {**NO_WHITE_PAPER_OFFER, **overrides})
    return evaluate_rule(pack.rule(WP_RULE), facts).fires


@pytest.mark.parametrize(
    "overrides,expected",
    [
        ({}, Tri.YES),
        ({"offer.max_offerees_in_one_member_state": 149}, Tri.NO),
        ({"offer.max_offerees_in_one_member_state": 150}, Tri.YES),  # not "fewer than 150"
        (
            {
                "offer.max_offerees_in_one_member_state": 149,
                "offer.offerees_acting_on_own_account": False,
            },
            Tri.YES,
        ),
        ({"offer.max_offerees_in_one_member_state": None}, Tri.UNKNOWN),
        ({"offer.consideration_first_12m_eur_cents": 100_000_000}, Tri.NO),  # EUR 1 000 000.00
        ({"offer.consideration_first_12m_eur_cents": 100_000_001}, Tri.YES),
        (
            {
                "offer.addressed_solely_to_qualified_investors": True,
                "product.holdable_only_by_qualified_investors": True,
            },
            Tri.NO,
        ),
        ({"offer.addressed_solely_to_qualified_investors": True}, Tri.YES),
        # Art 4(4): intention to seek admission made known defeats every exemption.
        (
            {
                "offer.max_offerees_in_one_member_state": 149,
                "offer.admission_intention_made_known": True,
            },
            Tri.YES,
        ),
        # Art 4(8): a white paper drawn up voluntarily brings the Title back.
        ({"offer.consideration_first_12m_eur_cents": 1, "white_paper.drawn_up": True}, Tri.YES),
        # Art 4(3)(a): free (and the deeming in the second subparagraph).
        (
            {
                "offer.purchasers_pay_consideration": False,
                "offer.personal_data_required": False,
                "offer.offeror_receives_fees_or_benefits": False,
            },
            Tri.NO,
        ),
        (
            {
                "offer.purchasers_pay_consideration": False,
                "offer.personal_data_required": True,
                "offer.offeror_receives_fees_or_benefits": False,
            },
            Tri.YES,
        ),
        ({"offer.purchasers_pay_consideration": False}, Tri.UNKNOWN),
    ],
)
def test_art4_exemption_edges(overrides, expected):
    assert fires(overrides) is expected


def test_marked_art7_1d_carve_out_escalates_and_is_named():
    pack = load("eu-mica-crypto")
    d = check(
        pack,
        {
            **NO_WHITE_PAPER_OFFER,
            "offer.max_offerees_in_one_member_state": 149,
            "promo.is_marketing_communication": True,
            "promo.is_market_sounding": False,
        },
        require_approved=False,
    )
    assert d.verdict is Verdict.ESCALATE and not d.is_compliant()
    by_rule = {f.rule: f for f in d.findings}
    assert WP_RULE not in by_rule  # exempt under Art 4(2)(a)
    f = by_rule["eu.mica.art7.1d.white_paper_not_stated_published"]
    assert f.kind == "escalate" and f.unknown_facts == []
    assert f.marked_exceptions == ["art4-2-exempt-offer-without-white-paper"]


def test_findings_cite_pinned_verbatim_hashes():
    pack = load("eu-mica-crypto")
    d = check(pack, {**NO_WHITE_PAPER_OFFER}, require_approved=False)
    assert d.verdict is Verdict.VIOLATION
    for f in d.findings:
        for c in f.cites:
            assert c.sha256 == pack.corpus_index.get(c.id).sha256

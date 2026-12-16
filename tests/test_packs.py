"""Every shipped pack lints clean; every scenario passes; audit bug fixes hold."""

from functools import cache

import pytest

from carveout.dsl import PackError, list_packs, pack_from_data
from carveout.dsl import load_pack as _load_pack
from carveout.engine import InputError, check, evaluate_rule
from carveout.lint import lint_pack
from carveout.model import Tri, Verdict

from .conftest import PACKS


@cache
def load_pack(path):
    """Packs are not mutated by checks, so load each once per session."""
    return _load_pack(path)


PACK_DIRS = sorted(d for d in PACKS.iterdir() if (d / "pack.yaml").is_file())
SCENARIOS = [
    pytest.param(d, i, id=f"{d.name}:{sc.name}")
    for d in PACK_DIRS
    for i, sc in enumerate(load_pack(d).scenarios)
]


@pytest.mark.parametrize("pack_dir", PACK_DIRS, ids=lambda d: d.name)
def test_pack_lints_clean(pack_dir):
    issues = lint_pack(load_pack(pack_dir))
    assert issues == [], "\n".join(str(i) for i in issues)


@pytest.mark.parametrize("pack_dir", PACK_DIRS, ids=lambda d: d.name)
def test_pack_rules_are_all_draft(pack_dir):
    """Nobody has done legal review yet."""
    assert {r.status for r in load_pack(pack_dir).rules} == {"draft"}


@pytest.mark.parametrize("pack_dir,idx", SCENARIOS)
def test_scenario(pack_dir, idx):
    pack = load_pack(pack_dir)
    sc = pack.scenarios[idx]
    d = check(pack, sc.facts, require_approved=sc.require_approved)
    assert d.verdict.value == sc.expect.verdict, d.reasons
    assert {f.rule: f.kind for f in d.findings} == sc.expect.findings


@pytest.mark.parametrize("pack_dir,idx", SCENARIOS)
def test_scenario_under_default_require_approved_never_passes(pack_dir, idx):
    """All rules are draft, so with require_approved=True (the default) nothing is compliant or a
    violation: the verdict is escalate (or not_applicable when scope is definitely not met)."""
    pack = load_pack(pack_dir)
    sc = pack.scenarios[idx]
    d = check(pack, sc.facts)
    expected = Verdict.NOT_APPLICABLE if sc.expect.verdict == "not_applicable" else Verdict.ESCALATE
    assert d.verdict is expected
    assert not d.is_compliant()


def test_list_packs_finds_shipped_packs():
    names = {d.name for d in list_packs()}
    assert {d.name for d in PACK_DIRS} <= names


# --------------------------------------------------------------------------- UK audit fixes

NOVICE = {
    "promo.targets_gb": True,
    "client.in_gb": True,
    "product.kind": "qualifying_cryptoasset",
    "promo.direct_offer": True,
    "client.category": "retail_uncategorised",
    "client.first_investment": True,
    "promo.headline_warning_present": False,
    "promo.warning_text_compliant": False,
    "promo.incentive_offered": True,
    "promo.incentive_contingent_on_investment": True,
    "promo.fair_clear_not_misleading": False,
    "client.personalised_warning_shown": False,
    "client.personalised_warning_acknowledged": False,
    "client.hours_since_personalised_warning": 0,
    "client.appropriateness_assessed": False,
    "client.appropriateness_passed": False,
    "promo.communicator_authorised": False,
    "promo.approved_by_authorised_person": False,
    "promo.compliance_record_retained": False,
    "promo.approval_traceable_to_smf16": False,
}


def without(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def test_bug_a_no_jurisdiction_escalates(uk_pack):
    d = check(uk_pack, without(NOVICE, "promo.targets_gb", "client.in_gb"), require_approved=False)
    assert d.verdict is Verdict.ESCALATE and not d.is_compliant()
    assert d.scope_unknown_facts == ["client.in_gb", "promo.targets_gb"]
    # Not targeted and client known to be abroad -> definitely out of scope.
    d = check(uk_pack, {**NOVICE, "promo.targets_gb": False, "client.in_gb": False})
    assert d.verdict is Verdict.NOT_APPLICABLE and not d.is_compliant()


def test_bug_b_uk_targeting_without_residency_finds_violations(uk_pack):
    d = check(uk_pack, without(NOVICE, "client.in_gb"), require_approved=False)
    assert d.verdict is Verdict.VIOLATION
    assert sum(f.kind == "violation" for f in d.findings) == 9


def test_bug_c_single_client_category(uk_pack):
    assert "client.is_retail" not in uk_pack.facts
    with pytest.raises(InputError):
        check(uk_pack, {**NOVICE, "client.is_retail": True})
    pro = {**NOVICE, "client.category": "professional"}
    retail_only = [
        "uk.cobs.4.12.4R.uncategorised_retail",
        "uk.cobs.4.12A.21R.personalised_warning",
        "uk.cobs.4.12B.appropriateness_not_assessed",
        "uk.cobs.4.12B.appropriateness_failed",
        "uk.cobs.22.6.2R.cooling_off",
    ]
    for rid in retail_only:
        assert evaluate_rule(uk_pack.rule(rid), pro).applies is Tri.NO, rid
    fired = {f.rule for f in check(uk_pack, pro, require_approved=False).findings}
    assert fired.isdisjoint(retail_only)


def test_bug_d_product_gate(uk_pack):
    sec = {**NOVICE, "product.kind": "security"}
    r = uk_pack.rule("uk.cobs.4.12A.13R.missing_warning")
    assert evaluate_rule(r, sec).applies is Tri.NO
    assert evaluate_rule(r, sec).fires is Tri.NO
    for rule in uk_pack.rules:  # every UK rule is gated on product.kind
        assert evaluate_rule(rule, sec).fires is Tri.NO, rule.id
    d = check(uk_pack, sec, require_approved=False)
    assert d.verdict is Verdict.NOT_APPLICABLE and not d.is_compliant()


def test_bug_e_no_fact_defaults(uk_pack):
    compliant_but_unjudged = {
        **NOVICE,
        "client.category": "retail_certified_hnw",
        "client.first_investment": False,
        "client.categorisation_expired": False,
        "promo.headline_warning_present": True,
        "promo.warning_text_compliant": True,
        "promo.incentive_offered": False,
        "client.personalised_warning_shown": True,
        "client.personalised_warning_acknowledged": True,
        "client.appropriateness_assessed": True,
        "client.appropriateness_passed": True,
        "promo.communicator_authorised": True,
        "promo.compliance_record_retained": True,
        "promo.approval_traceable_to_smf16": True,
    }
    del compliant_but_unjudged["promo.fair_clear_not_misleading"]
    d = check(uk_pack, compliant_but_unjudged, require_approved=False)
    assert d.verdict is Verdict.ESCALATE
    (f,) = d.findings
    assert f.rule == "uk.cobs.4.5A.3R.not_fair_clear"
    assert f.unknown_facts == ["promo.fair_clear_not_misleading"]
    with pytest.raises(PackError):  # the schema has no way to declare a default
        pack_from_data(
            {
                "pack": "p",
                "version": "0",
                "title": "t",
                "facts": {"x": {"type": "bool", "default": True}},
            }
        )


def test_fpo_exemptions_are_delegated_and_escalate_when_unknown(uk_pack):
    d = check(uk_pack, NOVICE, require_approved=False)
    (f,) = [f for f in d.findings if f.rule == "uk.perg.8.37.unauthorised_communicator"]
    assert f.kind == "escalate" and f.escalated_packs == ["uk-financial-promotion"]
    # The marked not_applicable carve-out is pending too: its `when` is unknown.
    assert f.marked_exceptions == ["outside-uk-financial-promotion-scope"]
    sub = d.sub_decisions["uk-financial-promotion"]
    assert sub.verdict is Verdict.ESCALATE
    rec = d.to_record()["sub_decisions"]["uk-financial-promotion"]
    assert rec["decision_id"] == sub.decision_id and rec["verdict"] == "escalate"


def test_uk_finding_cites_are_pinned(uk_pack):
    d = check(uk_pack, NOVICE, require_approved=False)
    for f in d.findings:
        for c in f.cites:
            assert c.sha256 == uk_pack.corpus_index.get(c.id).sha256


# Audit bug f (MiCA citations) moved to tests/packs/eu/test_eu_mica_packs.py: the pack now cites
# the verbatim corpus, where suitability is Art 81 (Art 72 is conflicts of interest).


def test_every_marked_or_excluded_exception_has_a_reason():
    for d in PACK_DIRS:
        for r in load_pack(d).rules:
            for ex in r.exceptions:
                if ex.status != "encoded":
                    assert (ex.reason or "").strip(), (d.name, r.id, ex.id)

"""uk-financial-promotion: pack-specific checks.

Lint L1 checks the markers of every provision a rule cites, its exceptions' included (the first
test restates that for this pack). These tests add: every FPO exemption article is accounted for
exactly once, the generated rules file is in sync with its generator, and the marked articles
(marked exceptions with `when`) escalate without blocking definite findings.
"""

from __future__ import annotations

import importlib.util
import random
from collections import Counter
from functools import cache

from carveout.dsl import load_pack
from carveout.engine import check, evaluate_rule
from carveout.model import Tri, Verdict

from ...conftest import PACKS

PACK_DIR = PACKS / "uk-financial-promotion"
R1 = "uk.fsma.s21.financial_promotion_restriction"
FPO = "legislation-uk:uksi/2005/1529/"

# FPO articles 12-73J that are not exemptions in their own right: art 27 (and 73A, which the
# Part VII exclusion cites anyway) only say which activities a Part's exemptions apply to.
APPLICATION_ARTICLES = {"article/27"}


@cache
def pack():
    return load_pack(PACK_DIR)


def _build_rules_module():
    path = PACK_DIR / "tools" / "build_rules.py"
    spec = importlib.util.spec_from_file_location("uk_fp_build_rules", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_generated_rules_file_is_up_to_date():
    mod = _build_rules_module()
    current = (PACK_DIR / "rules" / "fsma-s21.yaml").read_text(encoding="utf-8")
    assert current == mod.render(), "re-run packs/uk-financial-promotion/tools/build_rules.py"


def test_every_marker_of_every_cited_provision_is_handled_by_the_rule():
    """L1 over exception-entry citations (also enforced by lint since L1 uses all_cites)."""
    corpus = pack().corpus_index
    unhandled = []
    for rule in pack().rules:
        handled = {h for ex in rule.exceptions for h in ex.handles}
        for pid in rule.all_cites():
            prov = corpus.get(pid)
            assert prov is not None, pid
            unhandled += [f"{rule.id}: {r}" for r in prov.marker_refs() if r not in handled]
    assert unhandled == []


def test_each_marker_is_handled_by_an_entry_citing_its_provision():
    for rule in pack().rules:
        for ex in rule.exceptions:
            for h in ex.handles:
                pid = h.rpartition("#")[0]
                assert pid in ex.cites or pid in rule.cites, (rule.id, ex.id, h)


def test_every_fpo_exemption_article_is_accounted_for_exactly_once():
    """Arts 12-73J: every provision is cited by exactly one exception entry in the pack."""
    corpus = pack().corpus_index
    articles: list[str] = []
    for pid, prov in corpus.provisions.items():
        if pid.startswith(FPO + "article/") and prov.path[0] not in articles:
            articles.append(prov.path[0])
    exemption_articles = articles[articles.index("article/12") : articles.index("article/74")]
    wanted = {
        pid
        for pid, prov in corpus.provisions.items()
        if prov.path[0] in exemption_articles and prov.path[0] not in APPLICATION_ARTICLES
    }
    cited = Counter(
        c for r in pack().rules for ex in r.exceptions for c in ex.cites if c.startswith(FPO)
    )
    assert sorted(wanted - set(cited)) == []
    assert sorted(set(cited) - wanted) == []
    assert [c for c, n in cited.items() if n > 1] == []


def test_one_rule_with_every_status_and_every_marked_entry_has_when():
    (r1,) = pack().rules
    assert r1.id == R1
    assert {ex.status for ex in r1.exceptions} == {"encoded", "marked", "excluded"}
    marked = [ex for ex in r1.exceptions if ex.status == "marked"]
    assert len(marked) == 49  # 47 unencoded articles + the art 48(1)(b), 50A(3)(a) belief limbs
    for ex in marked:  # every marked article is gated by the claimed fact
        assert ex.when is not None and "fpo.unencoded_exemption_claimed" in ex.when.facts()
    assert "fpo.unencoded_exemption_claimed" in pack().facts


def _random_facts(rng: random.Random) -> dict:
    facts = {}
    for name, spec in pack().facts.items():
        if rng.random() < 0.3:
            continue  # unknown
        if spec.type == "bool":
            facts[name] = rng.random() < 0.5
        elif spec.type == "enum":
            facts[name] = rng.choice(spec.values)
        else:
            facts[name] = rng.choice(
                [0, 1, 2, 3, 11, 12, 13, 5000, 50_000_000, 500_000_000, 1_000_000_000]
            )
    return facts


def test_claimed_unencoded_exemption_never_yields_a_definite_violation():
    """With an unencoded exemption claimed (or unknown), the marked articles stay unknown
    (marked = when AND unknown): the rule is never yes."""
    rng = random.Random(1529)
    r1 = pack().rule(R1)
    for _ in range(300):
        for claimed in (True, None):
            facts = _random_facts(rng)
            facts.pop("fpo.unencoded_exemption_claimed", None)
            if claimed is not None:
                facts["fpo.unencoded_exemption_claimed"] = claimed
            assert evaluate_rule(r1, facts).fires is not Tri.YES


def test_not_claimed_rules_every_marked_article_out():
    rng = random.Random(21)
    r1 = pack().rule(R1)
    for _ in range(200):
        facts = _random_facts(rng) | {"fpo.unencoded_exemption_claimed": False}
        res = evaluate_rule(r1, facts)
        assert res.marked_exceptions == []
        assert all(res.exceptions[ex.id] is Tri.NO for ex in r1.exceptions if ex.status == "marked")


def test_marked_escalation_names_the_unencoded_articles():
    sc = next(s for s in pack().scenarios if s.name.startswith("marked FPO exemption claimed"))
    d = check(pack(), sc.facts, require_approved=False)
    assert d.verdict is Verdict.ESCALATE
    (finding,) = d.findings
    assert finding.rule == R1
    assert "fpo-art-20-journalists" in finding.marked_exceptions
    # the base communication is non-real time: art 70(1)(e) stays possible, art 28A
    # (unsolicited real time only) is ruled out by its `when`.
    assert "fpo-art-70-1e-cryptoasset-disclosure-documents" in finding.marked_exceptions
    assert "fpo-art-28a-one-off-unsolicited" not in finding.marked_exceptions
    assert finding.kind == "escalate"


def test_twelve_month_boundary_is_exclusive():
    """Statements must be signed within the 12 months ending with the communication day."""
    base = next(s for s in pack().scenarios if s.name.startswith("art 50A self-certified")).facts
    for months, verdict in [
        (0, Verdict.COMPLIANT),
        (11, Verdict.COMPLIANT),
        (12, Verdict.VIOLATION),
        (24, Verdict.VIOLATION),
    ]:
        facts = base | {"fpo.a50a.statement_months_since_signed": months}
        assert check(pack(), facts, require_approved=False).verdict is verdict, months


def test_cryptoasset_restrictions():
    """Arts 48, 50A (para (8) lists) and 51(2) close to qualifying cryptoassets; 49 does not;
    73ZA is open only to registered cryptoasset businesses."""
    by_name = {s.name: s for s in pack().scenarios}
    crypto = {
        "comm.relates_to_qualifying_cryptoasset": True,
        "comm.relates_only_to_qualifying_cryptoassets": True,
    }
    for prefix, verdict in [
        ("art 48 certified HNW", Verdict.VIOLATION),
        ("art 50A self-certified", Verdict.VIOLATION),
        ("art 51 promotion", Verdict.VIOLATION),
        ("art 49 body corporate", Verdict.COMPLIANT),
    ]:
        sc = next(s for n, s in by_name.items() if n.startswith(prefix))
        assert check(pack(), sc.facts, require_approved=False).verdict is Verdict.COMPLIANT
        d = check(pack(), sc.facts | crypto, require_approved=False)
        assert d.verdict is verdict, prefix

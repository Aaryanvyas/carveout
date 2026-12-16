"""Fail-closed properties.

Replacing known facts with unknown (forgetting information) must never move a decision towards
compliant: compliant with less information implies compliant with more. Equivalently, if the full
facts give violation, escalate or not_applicable, no erasure of facts gives compliant; and a
violation never becomes compliant.
"""

from functools import cache

from hypothesis import given, settings
from hypothesis import strategies as st

from carveout.dsl import load_pack
from carveout.engine import check, eval_condition
from carveout.model import AllOf, AnyOf, Cmp, Eq, FactRef, In, Not, Tri, Verdict
from carveout.provenance import text_sha256

from .conftest import PACKS, make_pack

BOOLS = ["a", "b", "c"]
ENUM_VALUES = ["x", "y", "z"]

leaves = st.one_of(
    st.sampled_from(BOOLS).map(FactRef),
    st.sampled_from(BOOLS).flatmap(lambda f: st.booleans().map(lambda v: Eq(f, v))),
    st.sampled_from(ENUM_VALUES).map(lambda v: Eq("k", v)),
    st.lists(st.sampled_from(ENUM_VALUES), min_size=1, max_size=3, unique=True).map(
        lambda vs: In("k", tuple(vs))
    ),
    st.tuples(st.sampled_from(["ge", "gt", "le", "lt"]), st.integers(-3, 3)).map(
        lambda t: Cmp(t[0], "n", t[1])
    ),
)
conditions = st.recursive(
    leaves,
    lambda kids: st.one_of(
        kids.map(Not),
        st.lists(kids, max_size=3).map(lambda cs: AllOf(tuple(cs))),
        st.lists(kids, max_size=3).map(lambda cs: AnyOf(tuple(cs))),
    ),
    max_leaves=8,
)
full_facts = st.fixed_dictionaries(
    {
        "a": st.booleans(),
        "b": st.booleans(),
        "c": st.booleans(),
        "k": st.sampled_from(ENUM_VALUES),
        "n": st.integers(-4, 4),
    }
)


def erase(facts, mask):
    return {k: v for (k, v), keep in zip(sorted(facts.items()), mask, strict=True) if keep}


masks = st.lists(st.booleans(), min_size=5, max_size=5)


@given(conditions, full_facts, masks)
@settings(max_examples=400)
def test_kleene_monotone_in_information(cond, facts, mask):
    """A condition that is yes/no on partial facts keeps that value on any completion."""
    partial = eval_condition(cond, erase(facts, mask))
    full = eval_condition(cond, facts)
    assert partial is Tri.UNKNOWN or partial is full


exceptions = st.lists(
    st.one_of(
        conditions.map(lambda c: {"status": "encoded", "when": c.to_raw()}),
        st.just({"status": "marked", "reason": "not yet encoded"}),
        st.just({"status": "excluded", "reason": "out of scope"}),
    ),
    max_size=2,
)
H = text_sha256("Some provision text.")
rules = st.lists(
    st.tuples(conditions, conditions, exceptions, st.booleans()),
    min_size=1,
    max_size=3,
)


def build(rule_specs, scope):
    out = []
    for i, (app, vio, exs, appr) in enumerate(rule_specs):
        r = {
            "id": f"r{i}",
            "title": "t",
            "cites": ["t:1"],
            "applies": app.to_raw(),
            "violated": vio.to_raw(),
            "exceptions": [{"id": f"e{j}", **e} for j, e in enumerate(exs)],
        }
        if appr:
            r.update(
                status="approved", review={"by": "x", "at": "2026-01-01"}, cited_sha256={"t:1": H}
            )
        out.append(r)
    return make_pack(out, scope=scope.to_raw() if scope is not None else None)


@given(rules, st.one_of(st.none(), conditions), full_facts, masks, st.booleans())
@settings(max_examples=300, deadline=None)
def test_erasing_facts_never_produces_compliant(rule_specs, scope, facts, mask, require_approved):
    pack = build(rule_specs, scope)
    full = check(pack, facts, require_approved=require_approved)
    partial = check(pack, erase(facts, mask), require_approved=require_approved)
    if partial.verdict is Verdict.COMPLIANT:
        assert full.verdict is Verdict.COMPLIANT
    if full.verdict is Verdict.VIOLATION:
        assert partial.verdict is not Verdict.COMPLIANT
    if full.verdict in (Verdict.ESCALATE, Verdict.NOT_APPLICABLE):
        assert partial.verdict is not Verdict.COMPLIANT


@given(rules, full_facts)
@settings(max_examples=150, deadline=None)
def test_marking_an_exception_never_produces_compliant(rule_specs, facts):
    """Replacing an encoded exception by a marked one (we know less) is also fail-closed."""
    pack = build(rule_specs, None)
    before = check(pack, facts, require_approved=False)
    for r in pack.rules:
        for i, ex in enumerate(r.exceptions):
            r.exceptions[i] = ex.model_copy(
                update={"status": "marked", "when": None, "reason": "r"}
            )
    pack.invalidate_caches()
    after = check(pack, facts, require_approved=False)
    if after.verdict is Verdict.COMPLIANT:
        assert before.verdict is Verdict.COMPLIANT


@cache
def _shipped():
    out = []
    for d in sorted(PACKS.iterdir()):
        if (d / "pack.yaml").is_file():
            p = load_pack(d)
            out += [(p, sc) for sc in p.scenarios]
    return out


@given(st.data())
@settings(max_examples=200, deadline=None)
def test_shipped_scenarios_fail_closed_under_erasure(data):
    pack, sc = data.draw(st.sampled_from(_shipped()))
    keys = sorted(sc.facts)
    drop = data.draw(st.sets(st.sampled_from(keys)) if keys else st.just(set()))
    ra = data.draw(st.booleans())
    full = check(pack, sc.facts, require_approved=ra)
    partial = check(pack, {k: v for k, v in sc.facts.items() if k not in drop}, require_approved=ra)
    if partial.verdict is Verdict.COMPLIANT:
        assert full.verdict is Verdict.COMPLIANT

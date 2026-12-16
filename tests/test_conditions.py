import pytest

from carveout.engine import eval_condition, unknown_causes
from carveout.model import (
    AllOf,
    AnyOf,
    Cmp,
    ConditionError,
    Eq,
    FactRef,
    In,
    Not,
    Tri,
    parse_condition,
)

Y, N, U = Tri.YES, Tri.NO, Tri.UNKNOWN


def test_parse_every_form():
    raw = {
        "all": [
            "a",
            {"not": "b"},
            {"any": [{"eq": ["k", "x"]}, {"in": ["k", ["y", "z"]]}]},
            {"ge": ["n", 1]},
            {"gt": ["n", 0]},
            {"le": ["n", 9]},
            {"lt": ["n", 10]},
        ]
    }
    c = parse_condition(raw)
    assert isinstance(c, AllOf)
    assert c.conds[0] == FactRef("a")
    assert c.conds[1] == Not(FactRef("b"))
    assert c.conds[2] == AnyOf((Eq("k", "x"), In("k", ("y", "z"))))
    assert c.conds[3] == Cmp("ge", "n", 1)
    assert c.to_raw() == raw
    assert parse_condition(c.to_raw()) == c
    assert c.facts() == {"a", "b", "k", "n"}


@pytest.mark.parametrize(
    "raw",
    [
        None,
        3,
        "",
        " ",
        [],
        {"a": 1, "b": 2},
        {"nope": "a"},
        {"all": "a"},
        {"any": {"x": 1}},
        {"eq": ["k"]},
        {"eq": "k"},
        {"eq": [1, "x"]},
        {"eq": ["k", [1]]},
        {"in": ["k", "x"]},
        {"in": ["k", []]},
        {"in": ["k", [{"a": 1}]]},
        {"ge": ["n", 1.5]},
        {"lt": ["n", True]},
        {"gt": ["n", "3"]},
    ],
)
def test_parse_errors(raw):
    with pytest.raises(ConditionError):
        parse_condition(raw)


def test_render():
    c = parse_condition(
        {
            "all": [
                "a",
                {"not": {"any": ["b", "c"]}},
                {"ge": ["n", 3]},
                {"in": ["k", ["x", "y"]]},
                {"eq": ["a", True]},
            ]
        }
    )
    assert c.render() == "a AND NOT (b OR c) AND n >= 3 AND k IN {x, y} AND a = true"
    assert AllOf(()).render() == "TRUE" and AnyOf(()).render() == "FALSE"


@pytest.mark.parametrize(
    "facts,expected",
    [({"a": True}, Y), ({"a": False}, N), ({}, U)],
)
def test_fact_ref(facts, expected):
    assert eval_condition(FactRef("a"), facts) is expected


def test_not_all_any():
    assert eval_condition(Not(FactRef("a")), {"a": True}) is N
    assert eval_condition(Not(FactRef("a")), {}) is U
    all_ = parse_condition({"all": ["a", "b"]})
    any_ = parse_condition({"any": ["a", "b"]})
    assert eval_condition(all_, {"a": True}) is U
    assert eval_condition(all_, {"a": False}) is N  # false dominates unknown
    assert eval_condition(any_, {"a": True}) is Y  # true dominates unknown
    assert eval_condition(any_, {"a": False}) is U
    assert eval_condition(AllOf(()), {}) is Y and eval_condition(AnyOf(()), {}) is N


def test_eq_in():
    assert eval_condition(Eq("k", "x"), {"k": "x"}) is Y
    assert eval_condition(Eq("k", "x"), {"k": "y"}) is N
    assert eval_condition(Eq("k", "x"), {}) is U
    assert eval_condition(In("k", ("x", "y")), {"k": "y"}) is Y
    assert eval_condition(In("k", ("x", "y")), {"k": "z"}) is N
    assert eval_condition(In("k", ("x",)), {}) is U
    assert eval_condition(Eq("a", False), {"a": False}) is Y


def test_bools_and_ints_not_conflated():
    assert eval_condition(Eq("n", 1), {"n": True}) is N
    assert eval_condition(Eq("a", True), {"a": 1}) is N
    assert eval_condition(In("n", (0,)), {"n": False}) is N


@pytest.mark.parametrize(
    "op,v,expected",
    [
        ("ge", 5, Y),
        ("ge", 6, N),
        ("gt", 4, Y),
        ("gt", 5, N),
        ("le", 5, Y),
        ("le", 4, N),
        ("lt", 6, Y),
        ("lt", 5, N),
    ],
)
def test_cmp(op, v, expected):
    assert eval_condition(Cmp(op, "n", v), {"n": 5}) is expected
    assert eval_condition(Cmp(op, "n", v), {}) is U


def test_type_errors_at_runtime():
    with pytest.raises(TypeError):
        eval_condition(FactRef("k"), {"k": "x"})
    with pytest.raises(TypeError):
        eval_condition(Cmp("ge", "n", 1), {"n": True})
    with pytest.raises(TypeError):
        eval_condition("a", {})  # type: ignore[arg-type]


def test_unknown_causes_only_relevant_facts():
    c = parse_condition({"all": ["a", {"any": ["b", "c"]}]})
    assert unknown_causes(c, {"b": True}) == {"a"}  # any(...) is yes, so c is irrelevant
    assert unknown_causes(c, {"a": True}) == {"b", "c"}
    assert unknown_causes(c, {"a": False}) == set()  # value is no, nothing unknown matters
    assert unknown_causes(Not(Eq("k", "x")), {}) == {"k"}
    with pytest.raises(TypeError):
        unknown_causes(object(), {})  # type: ignore[arg-type]

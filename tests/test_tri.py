import itertools

import pytest

from carveout.model import Tri

Y, N, U = Tri.YES, Tri.NO, Tri.UNKNOWN
ALL = [Y, U, N]


@pytest.mark.parametrize(
    "a,b,conj,disj",
    [
        (Y, Y, Y, Y),
        (Y, U, U, Y),
        (Y, N, N, Y),
        (U, Y, U, Y),
        (U, U, U, U),
        (U, N, N, U),
        (N, Y, N, Y),
        (N, U, N, U),
        (N, N, N, N),
    ],
)
def test_kleene_tables(a, b, conj, disj):
    assert (a & b) is conj
    assert (a | b) is disj


def test_negation():
    assert ~Y is N and ~N is Y and ~U is U


@pytest.mark.parametrize("a,b", list(itertools.product(ALL, ALL)))
def test_de_morgan_and_commutativity(a, b):
    assert ~(a & b) is (~a | ~b)
    assert ~(a | b) is (~a & ~b)
    assert (a & b) is (b & a) and (a | b) is (b | a)


def test_identities_and_empty():
    assert Tri.all_of([]) is Y and Tri.any_of([]) is N
    assert Tri.all_of([Y, U, Y]) is U and Tri.all_of([U, N]) is N
    assert Tri.any_of([N, U]) is U and Tri.any_of([U, Y]) is Y


def test_of():
    assert Tri.of(True) is Y and Tri.of(False) is N and Tri.of(None) is U


@pytest.mark.parametrize("t", ALL)
def test_no_truthiness(t):
    with pytest.raises(TypeError):
        bool(t)
    with pytest.raises(TypeError):
        if t:
            pass


def test_str():
    assert str(U) == "unknown"

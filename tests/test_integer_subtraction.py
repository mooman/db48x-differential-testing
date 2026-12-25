import pytest
from hypothesis import given, settings, example, strategies as st
from comparators import integer_comparator
from db48x import DB48XBin, DB48XError

PRECISION = 102

def subtract_assert(values, sim):
    (n1, n2) = values
    p: str = str(int(n1) - int(n2))
    d: str = sim.run(f"{n1} {n2} -")
    assert integer_comparator(p, d)

@st.composite
def near_equals(draw):
    # Python's int is arbitrary-precision
    value: int = draw(st.integers())
    diff: int = draw(st.integers(min_value=1, max_value=9))

    return (f"{value}", f"{value - diff}")

@st.composite
def cascading_borrows(draw):
    n: int = 10**draw(st.integers(min_value=10, max_value=PRECISION-1))
    offset: int = draw(st.integers(min_value=0, max_value=9))
    
    return (f"{n + offset}", f"{n - 1}")

# From commit 421e371, mostly for regression testing
# There's probably a better way to construct this though
@st.composite
def sign_flips(draw):
    sign: str = draw(st.sampled_from(["", "-"]))
    head: int = draw(st.integers(min_value=10, max_value=10**5))
    tail_length: int = draw(st.integers(min_value=3, max_value=12))
    tail: int = draw(st.integers(min_value=0, max_value=(10**tail_length - 1)))
    padded_tail: str = str(tail).rjust(tail_length, "0")
    offset: int = draw(st.integers(min_value=1, max_value=9))
    return (f"{sign}{head}{padded_tail}", f"{sign}{head + offset}{padded_tail}")

@given(near_equals())
@example(values=("-18446744073709551607", "-18446744073709551616")).via(
    "discovered failure"
)
def test_near_equal_subtraction(values):
    sim = DB48XBin(prec=PRECISION)
    subtract_assert(values, sim)

@given(cascading_borrows())
def test_cascading_borrows(values):
    sim = DB48XBin(prec=PRECISION)
    subtract_assert(values, sim)

@given(sign_flips())
def test_sign_flipping_cancellation(values):
    sim = DB48XBin(prec=PRECISION)
    subtract_assert(values, sim)

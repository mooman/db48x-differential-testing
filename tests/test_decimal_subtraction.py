import pytest
from hypothesis import given, settings, example, strategies as st
from decimal import Decimal, getcontext
from db48x import DB48XBin, DB48XError
from cases.subtraction import DECIMAL_SUBTRACTION_CASES

PRECISION = 50

def decimal_comparator(a: str, b: str) -> bool:
    return Decimal(a) == Decimal(b)

def subtract_assert(values, sim):
    (n1, n2) = values
    m: str = str(Decimal(n1) - Decimal(n2))
    d: str = sim.run(f"{n1} {n2} -")
    assert decimal_comparator(m, d)

@st.composite
def near_equals(draw):
    sign: str = draw(st.sampled_from(["", "-"]))
    # Python's int is arbitrary-precision
    mantissa: int = draw(st.integers(min_value=10, max_value=(10**PRECISION - 1)))
    exponent: int = draw(st.integers(min_value=-50, max_value=50))
    diff: int = draw(st.integers(min_value=1, max_value=9))

    # Has to construct tuples here with ".E" because of a possible bug in db48x
    # parsing code when numbers exceed 2**64.
    return (f"{sign}{mantissa}.E{exponent}", f"{sign}{mantissa - diff}.E{exponent}")

@st.composite
def cascading_borrows(draw):
    n: int = 10**draw(st.integers(min_value=10, max_value=PRECISION-1))
    offset: int = draw(st.integers(min_value=0, max_value=9))
    
    return (f"{n + offset}.E0", f"{n - 1}.E0")

# From commit 421e371, mostly for regression testing
# There's probably a better way to construct this though
@st.composite
def sign_flips(draw):
    sign: str = draw(st.sampled_from(["", "-"]))
    head: int = draw(st.integers(min_value=10, max_value=10**5))
    tail_length: int = draw(st.integers(min_value=3, max_value=12))
    tail: int = draw(st.integers(min_value=0, max_value=(10**tail_length - 1)))
    padded_tail: str = str(tail).rjust(tail_length, "0")
    exponent: int = draw(st.integers(min_value=-50, max_value=50))
    offset: int = draw(st.integers(min_value=1, max_value=9))
    return (f"{sign}{head}{padded_tail}.E{exponent}", f"{sign}{head + offset}{padded_tail}.E{exponent}")

@given(near_equals())
def test_near_equal_subtraction(values):
    sim = DB48XBin(prec=PRECISION)
    getcontext().prec = PRECISION
    subtract_assert(values, sim)

@given(cascading_borrows())
def test_cascading_borrows(values):
    sim = DB48XBin(prec=PRECISION)
    getcontext().prec = PRECISION
    subtract_assert(values, sim)

# From commit 421e371
@example(("0.123456", "0.124456"))
@example(("0.500001", "0.600001"))
@example(("1.123456", "2.123456"))
@example(("0.123456789", "0.124456789"))
@example(("1.875", "2.875"))
@example(("-0.123456", "-0.124456"))
@example(("1000001.E0", "1010001.E0"))
@given(sign_flips())
def test_sign_flipping_cancellation(values):
    sim = DB48XBin(prec=PRECISION)
    getcontext().prec = PRECISION
    subtract_assert(values, sim)

@pytest.mark.parametrize('n1,n2,precision', DECIMAL_SUBTRACTION_CASES)
def test_specific_decimal_subtraction(n1, n2, precision):
    sim = DB48XBin(prec=precision)
    getcontext().prec = precision
    subtract_assert((n1, n2), sim)
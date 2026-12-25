import pytest
from hypothesis import given, settings, example, strategies as st
from comparators import integer_comparator, decimal_comparator
from decimal import Decimal, localcontext
from db48x import DB48XBin, DB48XError

PRECISION = 102

def add_assert(values, sim):
    (n1, n2) = values
    p: str = str(Decimal(n1) - Decimal(n2))
    d: str = sim.run(f"{n1} {n2} -")
    assert decimal_comparator(p, d)

@given(st.integers())
@example(n=1_000_000_000_000_000_001).xfail(
    raises=AssertionError
).via("discovered failure")
def test_integer_to_decimal_conversion(n):
    sim = DB48XBin(prec=PRECISION)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        add_assert((n, "0.5"), sim)
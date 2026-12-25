import pytest
from hypothesis import given, settings, example, strategies as st
from decimal import Decimal, ROUND_DOWN, localcontext
from comparators import decimal_comparator
from db48x import DB48XBin, DB48XError
# from cases.subtraction import DECIMAL_SUBTRACTION_CASES

# Multiples of 3
PRECISION = 102

def divide_assert(values, sim):
    (n1, n2) = values
    m: str = str(Decimal(n1) / Decimal(n2))
    d: str = sim.run(f"{n1} {n2} /")
    assert decimal_comparator(m, d)

@given(
    st.decimals(allow_nan=False, allow_infinity=False),
    st.decimals(allow_nan=False, allow_infinity=False).filter(lambda n: n != 0)
)
#@example(n=Decimal("18446744073709552"), d=Decimal("3")).via("discovered failure")
def test_divide(n, d):
    sim = DB48XBin(prec=PRECISION)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        # to tolerate db48x rounding issues for now
        ctx.rounding = ROUND_DOWN
        divide_assert((n, d), sim)
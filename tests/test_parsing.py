from hypothesis import given, example, strategies as st
from decimal import Decimal, getcontext
from db48x import DB48XBin, DB48XError

PRECISION = 50

def decimal_comparator(a: str, b: str) -> bool:
    return Decimal(a) == Decimal(b)

# This a parser bug, keeping this example here to check regression
# But for now, we are expecting it to fail.
@example('18446744073709551616E0').xfail(
    raises=DB48XError,
    reason="Invalid digit for base"
)
@given(
    st.integers().map(str) |
    st.decimals(allow_nan=False, allow_infinity=False, min_value=(10**-PRECISION - 1), max_value=(10**PRECISION - 1)).map(str)
)
def test_number_parsing(n):
    sim = DB48XBin(prec=PRECISION)
    d: str = sim.run(n)
    assert decimal_comparator(n, d)
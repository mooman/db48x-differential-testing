from hypothesis import given, example, strategies as st
from comparators import decimal_comparator
from db48x import DB48XBin, DB48XError

PRECISION = 50

# This a parser bug, keeping this example here to check regression
# But for now, we are expecting it to fail.
@example('18446744073709551616E0').xfail(
    raises=DB48XError,
    reason="Issue #1957: Bad bignum parsing"
)
@given(
    st.integers().map(str) |
    st.decimals(allow_nan=False, allow_infinity=False, min_value=-(10**PRECISION - 1), max_value=(10**PRECISION - 1)).map(str)
)
def test_number_parsing(n):
    sim = DB48XBin(prec=PRECISION)
    d: str = sim.run(n)

    # This is just to see if db48x parses random numbers
    # fine and results is equal to ref's
    assert decimal_comparator(n, d)
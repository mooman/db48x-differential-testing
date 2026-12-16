import subprocess
from hypothesis import given, settings, strategies as st
from mpmath import mp, mpf
from decimal import *

# These prefixes are just db48x commands to get the output format we can use
# to compare answers with mpmath
PREFIX = ("ClassicExponent NoTrailingDecimal ImproperFractions BigFractions "
          "0 MantissaSpacing 0 FractionSpacing NumericalResults "
          "50 Precision 50 Sig ")

PRECISION = 50
TOLERANCE = 15

mp.dps = PRECISION
getcontext().prec = PRECISION

def db48x(rpl: str) -> str:
    res = subprocess.run(
        ['./db48x', '-Z', '-H', '-E', PREFIX + rpl],
        capture_output=True, text=True
    )
    return res.stdout.strip()

def decimal_comparator(a: str, b: str) -> bool:
    return Decimal(a) == Decimal(b)

@st.composite
def near_equals(draw):
    sign: str = '-' if draw(st.booleans()) else ''
    mantissa: int = draw(st.integers(min_value=0, max_value=9))
    fractional: int = draw(st.integers(min_value=(9*10**24)))
    diff: int = draw(st.integers(min_value=1, max_value=9))
    return (f"{sign}{mantissa}.{fractional}", f"{sign}{mantissa}.{fractional - diff}")

@settings(deadline=500)
@given(near_equals())
def test_catastrophic_cancellation(values):
    (n1, n2) = values
    m: str = str(Decimal(n1) - Decimal(n2))
    d: str = db48x(f"{n1} {n2} -")
    assert decimal_comparator(m, d)
import os
import re
import subprocess
from hypothesis import given, settings, example, strategies as st
from mpmath import mp, mpf
from decimal import Decimal, getcontext

# These prefixes are just db48x commands to get the output format we can use
# to compare answers with mpmath
PREFIX = ("ClassicExponent NoTrailingDecimal ImproperFractions BigFractions "
          "0 MantissaSpacing 0 FractionSpacing NumericalResults "
          "40 Precision 40 Sig ")

PRECISION = 40
TOLERANCE = 15

mp.dps = PRECISION
getcontext().prec = PRECISION

class DB48XError(Exception):
    """Custom error for db48x runner."""

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

# TODO: extract this to a shared lib
def db48x(rpl: str) -> str:
    """Runs db48x command raising error and returning output."""

    cmd = os.environ["DB48X_BIN"]
    res = subprocess.run(
        [str(cmd), '-Z', '-H', '-E', PREFIX + rpl],
        capture_output=True, text=True,
        # Seems to be needed on my NVIDIA machine
        # Headless mode without sound
        env={**os.environ, "LIBVA_DRIVER_NAME": "none"}
    )

    # Raise db48x error as RuntimeError
    err = res.stderr.strip()
    if err:
        # db48x has a common pattern for outputing error
        # we parse for that pattern here.
        pattern = re.compile(r"errors: Error \[(.*?)\]")
        messages = pattern.findall(err)
        if messages:
            raise DB48XError(messages[0])

    # Otherwise, return its results
    return res.stdout.strip()

def decimal_comparator(a: str, b: str) -> bool:
    return Decimal(a) == Decimal(b)

def subtract_assert(values):
    (n1, n2) = values
    m: str = str(Decimal(n1) - Decimal(n2))
    d: str = db48x(f"{n1} {n2} -")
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
    subtract_assert(values)

@given(cascading_borrows())
def test_cascading_borrows(values):
    subtract_assert(values)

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
    subtract_assert(values)

# This a parser bug, keeping this example here to check regression
# But for now, we are expecting it to fail.
@example('18446744073709551616E0').xfail(
    raises=DB48XError,
    reason="Invalid digit for base"
)
@given(st.integers().map(str))
def test_number_parsing(n):
    d: str = db48x(n)
    assert decimal_comparator(d, n)

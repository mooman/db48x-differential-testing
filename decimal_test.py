import os
import re
import subprocess
import pytest
from hypothesis import given, settings, example, strategies as st
from mpmath import mp, mpf
from decimal import Decimal, getcontext

PRECISION = 50
TOLERANCE = 15

# These prefixes are just db48x commands to get the output format we can use
# to compare answers with mpmath
PREFIX = ("ClassicExponent NoTrailingDecimal ImproperFractions BigFractions "
          "0 MantissaSpacing 0 FractionSpacing NumericalResults "
          f"{PRECISION} Precision {PRECISION} Sig ")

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
@given(st.integers().map(str) | st.decimals(allow_nan=False, allow_infinity=False).map(str))
def test_number_parsing(n):
    d: str = db48x(n)
    assert decimal_comparator(n, d)

# Basic cases from Python testing
SUBTRACTION_CASES = [
    ('0', '0'),
    ('1', '1'),
    ('1', '2'),
    ('2', '1'),
    ('2', '2'),
    ('3', '2'),
    ('2', '3'),
    ('-0', '0'),
    ('-1', '1'),
    ('-1', '2'),
    ('-2', '1'),
    ('-2', '2'),
    ('-3', '2'),
    ('-2', '3'),
    ('0', '-0'),
    ('1', '-1'),
    ('1', '-2'),
    ('2', '-1'),
    ('2', '-2'),
    ('3', '-2'),
    ('2', '-3'),
    ('11', '1'),
    ('10', '1'),
    ('9', '1'),
    ('0', '1'),
    ('-9', '1'),
    ('-10', '1'),
    ('-11', '1'),
    ('5.75', '3.3'),
    ('5', '-3'),
    ('-5', '-3'),
    ('-7', '2.5'),
    ('0.7', '0.3'),
    ('1.3', '0.3'),
    ('1.25', '1.25'),
    ('1.23456789', '1.00000000'),
    ('1.23456789', '1.00000089'),
    ('00.0', '0.0'),
    ('00.0', '0.00'),
    ('0.00', '00.0'),
    ('3', '.3'),
    ('3.', '.3'),
    ('3.0', '.3'),
    ('3.00', '.3'),
    ('3', '3'),
    ('3', '+3'),
    ('3', '-3'),
    ('3', '0.3'),
    ('3.', '0.3'),
    ('3.0', '0.3'),
    ('3.00', '0.3'),
    ('3', '3.0'),
    ('3', '+3.0'),
    ('3', '-3.0'),
    ('10.23456784', '10.23456789'),
    ('10.23456785', '10.23456789'),
    ('10.23456786', '10.23456789'),
    ('10.23456787', '10.23456789'),
    ('10.23456788', '10.23456789'),
    ('10.23456789', '10.23456789'),
    ('10.23456790', '10.23456789'),
    ('10.23456791', '10.23456789'),
    ('10.23456792', '10.23456789'),
    ('10.23456793', '10.23456789'),
    ('10.23456794', '10.23456789'),
    ('10.23456781', '10.23456786'),
    ('10.23456782', '10.23456786'),
    ('10.23456783', '10.23456786'),
    ('10.23456784', '10.23456786'),
    ('10.23456785', '10.23456786'),
    ('10.23456786', '10.23456786'),
    ('10.23456787', '10.23456786'),
    ('10.23456788', '10.23456786'),
    ('10.23456789', '10.23456786'),
    ('10.23456790', '10.23456786'),
    ('10.23456791', '10.23456786'),
    ('1', '0.999999999'),
    ('0.999999999', '1'),
    ('-10.23456780', '-10.23456786'),
    ('-10.23456790', '-10.23456786'),
    ('-10.23456791', '-10.23456786'),
    ('12345678900000', '9999999999999'),
    ('9999999999999', '12345678900000'),
    ('0', '.1'),
    ('00', '.97983'),
    ('0', '.9'),
    ('0', '0.102'),
    ('0', '.4'),
    ('0', '.307'),
    ('0', '.43822'),
    ('0', '.911'),
    ('.0', '.02'),
    ('00', '.392'),
    ('0', '.26'),
    ('0', '0.51'),
    ('0', '.2234'),
    ('0', '.2'),
    ('.0', '.0008'),
    ('0.0', '-.1'),
    ('0.00', '-.97983'),
    ('0.0', '-.9'),
    ('0.0', '-0.102'),
    ('0.0', '-.4'),
    ('0.0', '-.307'),
    ('0.0', '-.43822'),
    ('0.0', '-.911'),
    ('0.0', '-.02'),
    ('0.00', '-.392'),
    ('0.0', '-.26'),
    ('0.0', '-0.51'),
    ('0.0', '-.2234'),
    ('0.0', '-.2'),
    ('0.0', '-.0008'),
    ('0', '-.1'),
    ('00', '-.97983'),
    ('0', '-.9'),
    ('0', '-0.102'),
    ('0', '-.4'),
    ('0', '-.307'),
    ('0', '-.43822'),
    ('0', '-.911'),
    ('.0', '-.02'),
    ('00', '-.392'),
    ('0', '-.26'),
    ('0', '-0.51'),
    ('0', '-.2234'),
    ('0', '-.2'),
    ('.0', '-.0008'),
    ('-56267E-12', '0'),
    ('-56267E-11', '0'),
    ('-56267E-10', '0'),
    ('-56267E-9', '0'),
    ('-56267E-8', '0'),
    ('-56267E-7', '0'),
    ('-56267E-6', '0'),
    ('-56267E-5', '0'),
    ('-56267E-2', '0'),
    ('-56267E-1', '0'),
    ('-56267E-0', '0'),
    ('0', '-56267E-12'),
    ('0', '-56267E-11'),
    ('0', '-56267E-10'),
    ('0', '-56267E-9'),
    ('0', '-56267E-8'),
    ('0', '-56267E-7'),
    ('0', '-56267E-6'),
    ('0', '-56267E-5'),
    ('0', '-56267E-2'),
    ('0', '-56267E-1'),
    ('0', '-56267E-0'),
    ('1.23456789', '1.00000011'),
    ('0.9998', '0.0000'),
    ('0.9998', '0.0001'),
    ('0.9998', '0.0002'),
    ('0.9998', '0.0003'),
    ('0.9998', '-0.0000'),
    ('0.9998', '-0.0001'),
    ('0.9998', '-0.0002'),
    ('0.9998', '-0.0003'),
    ('10000e+9', '7'),
    ('10000e+9', '70'),
    ('10000e+9', '700'),
    ('10000e+9', '7000'),
    ('10000e+9', '70000'),
    ('10000e+9', '700000'),
    ('7', '10000e+9'),
    ('70', '10000e+9'),
    ('700', '10000e+9'),
    ('7000', '10000e+9'),
    ('70000', '10000e+9'),
    ('700000', '10000e+9'),
    ('1', '0.0001'),
    ('1', '0.00001'),
    ('1', '0.000001'),
    ('1', '0'),
    ('1', '0.'),
    ('1', '.0'),
    ('1', '0.0'),
    ('0.', '1'),
    ('.0', '1'),
    ('0.0', '1'),
    ('-103519362', '-51897955.3'),
    ('159579.444', '89827.5229'),
    ('133.123456', '33.1234565'),
    ('133.123456', '33.1234564'),
    ('133.123456', '43.1234560'),
    ('133.123456', '43.1234561'),
    ('133.123456', '43.1234566'),
    ('101.123456', '91.1234566'),
    ('101.123456', '99.1234566'),
    ('11', '2'),
    ('101', '2'),
    ('101', '2.1'),
    ('101', '92.01'),
    ('101', '2.01'),
    ('101', '92.006'),
    ('101', '2.001'),
    ('101', '92.001'),
    ('101', '92.0006'),
    ('101', '2.0001'),
    ('101', '92.0001'),
    ('101', '92.00006'),
    ('101', '2.00001'),
    ('101', '92.00001'),
    ('101', '92.000006'),
    ('101', '2.000001'),
    ('101', '92.000001'),
    ('101', '92.0000006'),
    ('101', '2.0000001'),
    ('101', '92.0000001'),
    ('101', '92.00000006'),
    ('-56267E-4', '0'),
    ('-56267E-3', '0'),
    ('-5E-10', '0'),
    ('-5E-7', '0'),
    ('-5E-6', '0'),
    ('-5E-5', '0'),
    ('-5E-4', '0'),
    ('-5E-1', '0'),
    ('-5E0', '0'),
    ('-5E1', '0'),
    ('-5E5', '0'),
    ('-5E8', '0'),
    ('0', '-56267E-4'),
    ('0', '-56267E-3'),
    ('0', '-5E-10'),
    ('0', '-5E-7'),
    ('0', '-5E-6'),
    ('0', '-5E-5'),
    ('0', '-5E-4'),
    ('0', '-5E-1'),
    ('0', '-5E0'),
    ('0', '-5E1'),
    ('0', '-5E5'),
    ('0', '-5E8'),
    ('1E+12', '1'),
    ('1E+12', '-1.11'),
    ('1.11', '-1E+12'),
    ('-1', '-1E+12'),
    ('7E+12', '1'),
    ('7E+12', '-1.11'),
    ('1.11', '-7E+12'),
    ('-1', '-7E+12'),
    ('0.444444444444444', '-0.555555555555555'),
    ('0.444444444444444', '-0.555555555555554'),
    ('0.444444444444444', '-0.555555555555553'),
    ('0.444444444444444', '-0.555555555555552'),
    ('0.444444444444444', '-0.555555555555551'),
    ('0.444444444444444', '-0.555555555555550'),
    ('123456789', '0'),
    ('123456789', '1'),
    ('0', '123456789'),
    ('1', '123456789'),
    ('123456789', '123456788.1'),
    ('123456789', '123456788.9'),
    ('123456789', '123456789.1'),
    ('123456789', '123456789.5'),
    ('123456789', '123456789.9'),
    ('123456788', '123456787.1'),
    ('123456788', '123456787.9'),
    ('123456788', '123456788.1'),
    ('123456788', '123456788.5'),
    ('123456788', '123456788.9'),
    ('2.E-3', '1.002'),
    ('2.0E-3', '1.002'),
    ('2.00E-3', '1.0020'),
    ('2.000E-3', '1.00200'),
    ('2.0000E-3', '1.002000'),
    ('2.00000E-3', '1.0020000'),
    ('2.000000E-3', '1.00200000'),
    ('2.0000000E-3', '1.002000000'),
    ('0', '1.00E-999'),
    ('0', '-1.00E-999'),
    ('0.1E-999', '0.1E-999'),
    ('0.10E-999', '0.1E-999'),
    ('130E-2', '120E-2'),
    ('130E-2', '12E-1'),
    ('130E-2', '1E0'),
    ('1E2', '1E4'),
]

@pytest.mark.parametrize('n1,n2', SUBTRACTION_CASES)
def test_specific_decimal_subtraction(n1,n2):
    subtract_assert((n1, n2))
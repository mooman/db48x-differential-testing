from decimal import Decimal

def decimal_comparator(a: str, b: str) -> bool:
    return Decimal(a) == Decimal(b)

def integer_comparator(a: str, b: str) -> bool:
    return int(a) == int(b)
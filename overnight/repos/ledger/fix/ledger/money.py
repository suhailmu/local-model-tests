from decimal import Decimal, ROUND_HALF_UP, localcontext


def convert(amount, rate):
    with localcontext() as c:
        c.prec = 60
        return int((Decimal(amount) * Decimal(rate)).quantize(Decimal(1), rounding=ROUND_HALF_UP))

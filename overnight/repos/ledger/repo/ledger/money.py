def convert(amount, rate):
    """Convert an integer amount of minor units with a decimal-string rate."""
    return round(amount * float(rate))

from .money import convert


class Ledger:
    def __init__(self, rates):
        self.rates = rates
        self.postings = []

    def post(self, account, amount, currency):
        if not isinstance(amount, int):
            raise TypeError("amount must be an integer of minor units")
        self.postings.append((account, amount, currency))

    def balance(self, account, currency, on):
        total = 0
        for acc, amount, cur in self.postings:
            if acc == account:
                total += convert(amount, self.rates.get(cur, currency, on))
        return total

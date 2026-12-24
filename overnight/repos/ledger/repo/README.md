# ledger
Amounts are integers in minor units (cents). `Ledger.balance(account, currency, on)` converts every posting with the rate **of the day `on`** and rounds **each posting** half up (away from zero for negative amounts) to a full cent, then adds. Rates are decimal strings, for example "1.085".

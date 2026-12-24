"""Python oracle for e2-invoice-bugs (exact integer money), with switches for partial or wrong fixes.
float_money=True reproduces the old program's double arithmetic and printf("%.2f") (Python floats are
IEEE doubles and format with the same correct rounding of the binary value as libc printf)."""
import math

VARIANTS = {
    "unfixed (the shipped program)": {"string_tiers": True, "float_money": True, "skip_empty": True},
    "tiers-and-empty-fixed-only": {"float_money": True},
    "tiers-and-rounding-fixed-only": {"skip_empty": True},
    "rounding-and-empty-fixed-only": {"string_tiers": True},
    "double-lines-rounded-with-llround": {"float_line_round": True},
    "exact-but-total-from-unrounded": {"round_total_only": True},
    "exact-but-each-tier-rounded": {"round_per_tier": True},
    "exact-half-even": {"half_even": True},
    "empty-means-no-customer-lines": {"skip_no_lines": True},
}


def price_e4(s):
    whole, _, frac = s.partition(".")
    return int(whole) * 10000 + int((frac + "0000")[:4])


def tiers_sorted(tiers, string_tiers):
    keys = sorted(tiers, key=(lambda k: k) if string_tiers else (lambda k: int(k)))
    return [(int(k), tiers[k]) for k in keys]


def solve(text, string_tiers=False, float_money=False, skip_empty=False, float_line_round=False,
          round_total_only=False, round_per_tier=False, half_even=False, skip_no_lines=False):
    month = ""
    prices = {}          # product -> {"tiers": {limit_str: price_str}, "over": price_str}
    customers = []
    index = {}
    for raw in text.split("\n"):
        line = raw[:-1] if raw.endswith("\r") else raw
        parts = line.split()
        if not parts or parts[0].startswith("#"):
            continue
        kind = parts[0]
        if kind == "MONTH":
            month = parts[1]
        elif kind == "PRICE":
            product, limit, price = parts[1], parts[2], parts[3]
            pl = prices.setdefault(product, {"tiers": {}, "over": "0"})
            if limit == "*":
                pl["over"] = price
            else:
                pl["tiers"][limit] = price
        elif kind == "CUSTOMER":
            cid = parts[1]
            name = line.split(None, 2)[2] if len(line.split(None, 2)) > 2 else ""
            index[cid] = len(customers)
            customers.append({"id": cid, "name": name, "used": {}})
        elif kind == "USE":
            date, cid, product, qty = parts[1], parts[2], parts[3], int(parts[4])
            if date[:7] != month or cid not in index or product not in prices:
                continue
            u = customers[index[cid]]["used"]
            u[product] = u.get(product, 0) + qty

    def round_e4(v):  # 1/10000 dollar -> cents, half up (or half even)
        q, r = divmod(v, 100)
        if r > 50 or (r == 50 and (not half_even or q % 2 == 1)):
            q += 1
        return q

    out = []
    for c in customers:
        if skip_empty and not c["used"]:
            continue
        if skip_no_lines and not any(c["used"].values()):
            continue
        out.append(f"INVOICE {c['id']} {c['name']} {month}")
        ftotal = 0.0
        total_c = 0
        total_e4 = 0
        for product in sorted(c["used"]):
            q = c["used"][product]
            if q == 0:
                continue
            pl = prices[product]
            tiers = tiers_sorted(pl["tiers"], string_tiers)
            if float_money or float_line_round:
                cost, prev = 0.0, 0
                for up, p in tiers:
                    if q <= prev:
                        break
                    cost += (min(q, up) - prev) * float(p)
                    prev = up
                if q > prev:
                    cost += (q - prev) * float(pl["over"])
                if float_money:
                    out.append(f"  {product} {q} {cost:.2f}")
                    ftotal += cost
                else:
                    cents = math.floor(cost * 100 + 0.5)
                    out.append(f"  {product} {q} {cents // 100}.{cents % 100:02d}")
                    total_c += cents
                continue
            cost, prev, cents_tiers = 0, 0, 0
            for up, p in tiers:
                if q <= prev:
                    break
                part = (min(q, up) - prev) * price_e4(p)
                cost += part
                cents_tiers += round_e4(part)
                prev = up
            if q > prev:
                part = (q - prev) * price_e4(pl["over"])
                cost += part
                cents_tiers += round_e4(part)
            cents = cents_tiers if round_per_tier else round_e4(cost)
            out.append(f"  {product} {q} {cents // 100}.{cents % 100:02d}")
            total_c += cents
            total_e4 += cost
        if float_money:
            out.append(f"  TOTAL {ftotal:.2f}")
        else:
            t = round_e4(total_e4) if round_total_only else total_c
            out.append(f"  TOTAL {t // 100}.{t % 100:02d}")
    return "\n".join(out) + ("\n" if out else "")

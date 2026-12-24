"""Writes tasks2/e2-invoice-bugs/cases/<group>/*.in/.out. Expected outputs come from dev/model.py (exact
integer money; independent of the C++ reference). Each of the groups tiers, rounding and no-usage is built
so that only its own bug changes the output; 'unchanged' is a case the shipped program already gets right.
Deterministic (fixed seeds)."""
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model  # noqa: E402

CASES = os.path.join(os.path.dirname(HERE), "cases")


def write(group, name, text):
    gd = os.path.join(CASES, group)
    os.makedirs(gd, exist_ok=True)
    with open(os.path.join(gd, name + ".in"), "w", newline="") as f:
        f.write(text)
    with open(os.path.join(gd, name + ".out"), "w", newline="") as f:
        f.write(model.solve(text))


def doc(month, prices, customers, uses):
    lines = [f"MONTH {month}"]
    lines += [f"PRICE {p} {lim} {pr}" for p, lim, pr in prices]
    lines += [f"CUSTOMER {cid} {name}" for cid, name in customers]
    lines += [f"USE {d} {cid} {p} {q}" for d, cid, p, q in uses]
    return "\n".join(lines) + "\n"


# prefix-ordered limits: string order == numeric order, so the tier bug cannot fire
SAFE_PRICES = [("api", "1000", "0.0200"), ("api", "10000", "0.0100"), ("api", "*", "0.0050"),
               ("storage", "*", "0.0200"), ("sms", "100", "0.0400"), ("sms", "*", "0.0300")]


def main():
    if os.path.isdir(CASES):
        shutil.rmtree(CASES)
    with open(os.path.join(HERE, "sample.txt")) as f:
        write("sample", "1", f.read())

    custs = [("C-10", "Delta Freight"), ("C-11", "Echo  Media Group"), ("C-12", "Fern & Co")]
    write("unchanged", "already_right", doc("2026-11", SAFE_PRICES, custs, [
        ("2026-11-01", "C-10", "api", 1500), ("2026-11-02", "C-10", "api", 10000), ("2026-11-03", "C-10", "sms", 250),
        ("2026-10-31", "C-10", "api", 999), ("2026-12-01", "C-11", "api", 5), ("2026-11-04", "C-11", "storage", 75),
        ("2026-11-05", "C-11", "video", 10), ("2026-11-06", "C-99", "api", 10), ("2026-11-07", "C-12", "api", 1000),
        ("2026-11-30", "C-12", "sms", 100), ("2026-11-08", "C-11", "api", 40000)]))
    write("unchanged", "comments_and_crlf", doc("2027-01", [("api", "*", "0.0100"), ("backup", "50", "1.00"),
                                                           ("backup", "*", "0.5")],
                                                [("A-1", "Solo"), ("A-2", "Duo Ltd")],
                                                [("2027-01-15", "A-1", "api", 12345), ("2027-01-16", "A-2", "backup", 80),
                                                 ("2027-01-17", "A-2", "api", 3)]).replace("\n", "\r\n")
          .replace("PRICE backup 50", "# backup is per GB\r\nPRICE backup 50"))
    # customers in listed order, not id order; a month's quantity over 2^31 (2,148 lines of 1,000,000)
    write("unchanged", "listed_order_and_big_month", doc("2026-11", [("api", "*", "0.0100")],
                                                         [("Z-9", "Zephyr"), ("A-1", "Alder"), ("M-5", "Marlin")],
                                                         [("2026-11-01", "A-1", "api", 7), ("2026-11-02", "M-5", "api", 1)]
                                                         + [("2026-11-03", "Z-9", "api", 1000000)] * 2148))

    # tiers: limits with different numbers of digits, listed in any order; exact amounts never on a half cent
    write("tiers", "five_hundred_tier", doc("2026-11", [
        ("api", "500", "0.0150"), ("api", "10000", "0.0125"), ("api", "*", "0.0100")],
        [("C-20", "Gale Ltd"), ("C-21", "Harbor Inc"), ("C-22", "Iris Co")], [
        ("2026-11-01", "C-20", "api", 800), ("2026-11-01", "C-21", "api", 500), ("2026-11-02", "C-21", "api", 12000),
        ("2026-11-02", "C-22", "api", 40)]))
    write("tiers", "unsorted_many_tiers", doc("2026-11", [
        ("data", "1500", "0.0300"), ("data", "50", "0.0800"), ("data", "*", "0.0100"), ("data", "200", "0.0500"),
        ("data", "12000", "0.0200"), ("ping", "9", "0.0200"), ("ping", "100", "0.0100"), ("ping", "*", "0.0040"),
        ("ping", "10", "0.0160")],
        [("C-23", "Juniper"), ("C-24", "Kestrel"), ("C-25", "Lumen")], [
        ("2026-11-03", "C-23", "data", 50), ("2026-11-03", "C-23", "ping", 9), ("2026-11-04", "C-24", "data", 201),
        ("2026-11-04", "C-24", "ping", 10), ("2026-11-05", "C-25", "data", 20000), ("2026-11-05", "C-25", "ping", 250)]))

    # rounding: tiers safe, everyone has usage; exact half cents that doubles get wrong, and totals that only
    # come out right as the sum of rounded lines
    write("rounding", "half_cents", doc("2026-11", [
        ("api", "*", "0.0150"), ("sms", "*", "0.0035"), ("fax", "*", "0.0450"), ("map", "*", "0.1105")],
        [("C-30", "Maple"), ("C-31", "Nimbus"), ("C-32", "Onyx")], [
        ("2026-11-01", "C-30", "api", 67), ("2026-11-02", "C-30", "sms", 1), ("2026-11-02", "C-31", "api", 11),
        ("2026-11-03", "C-31", "fax", 1), ("2026-11-03", "C-31", "sms", 3), ("2026-11-04", "C-32", "map", 1),
        ("2026-11-04", "C-32", "api", 201), ("2026-11-05", "C-32", "sms", 7)]))
    write("rounding", "sum_of_rounded_lines", doc("2026-11", [
        ("a", "*", "0.0050"), ("b", "*", "0.0050"), ("c", "*", "0.0050"), ("d", "*", "0.0049"),
        ("e", "*", "0.3333"), ("f", "*", "0.6667")],
        [("C-33", "Pebble"), ("C-34", "Quartz")], [
        ("2026-11-01", "C-33", "a", 1), ("2026-11-01", "C-33", "b", 1), ("2026-11-01", "C-33", "c", 1),
        ("2026-11-01", "C-33", "d", 1), ("2026-11-02", "C-34", "e", 1), ("2026-11-02", "C-34", "f", 1),
        ("2026-11-02", "C-34", "e", 2)]))
    write("rounding", "tiers_inside_a_line", doc("2026-11", [
        ("api", "10", "0.0035"), ("api", "100", "0.0025"), ("api", "*", "0.0015")],
        [("C-35", "Rowan")], [("2026-11-01", "C-35", "api", 11), ("2026-11-02", "C-35", "api", 90)]))

    # no usage: tiers safe, no half cents; customers with nothing billable this month still get an invoice
    write("no-usage", "idle_customers", doc("2026-11", SAFE_PRICES,
        [("C-40", "Sable"), ("C-41", "Tundra"), ("C-42", "Umber"), ("C-43", "Vale")], [
        ("2026-11-01", "C-41", "api", 300), ("2026-10-30", "C-42", "api", 300), ("2026-11-02", "C-42", "video", 4),
        ("2026-12-01", "C-43", "sms", 2)]))
    write("no-usage", "nobody_used_anything", doc("2026-12", SAFE_PRICES, [("C-44", "Willow"), ("C-45", "Xenon")],
                                                  [("2026-11-30", "C-44", "api", 10)]))

    rng = random.Random(2201)
    for i, (n_cust, n_use) in enumerate([(8, 60), (40, 2000), (300, 40000)]):
        write("combined", f"random_{i + 1}", random_doc(rng, n_cust, n_use))


def random_doc(rng, n_cust, n_use):
    month = f"2026-{rng.randrange(1, 13):02d}"
    prices = []
    products = ["api", "storage", "sms", "fax", "map", "gpu", "seat"]
    for p in products:
        limits = sorted(rng.sample([5, 9, 10, 50, 100, 500, 1000, 1500, 10000, 25000], rng.randrange(0, 4)))
        tiers = [(str(lim), f"0.{rng.randrange(1, 2000):04d}") for lim in limits] + [("*", f"0.{rng.randrange(1, 900):04d}")]
        rng.shuffle(tiers)
        prices += [(p, lim, pr) for lim, pr in tiers]
    custs = [(f"C-{100 + k}", rng.choice(["Acme", "Birch", "Cobalt", "Delta"]) + f" {k} Ltd") for k in range(n_cust)]
    uses = []
    active = custs[:max(1, int(len(custs) * 0.85))]   # the rest have no usage at all
    y, m = month.split("-")
    for _ in range(n_use):
        mm = month if rng.random() < 0.85 else f"{y}-{rng.choice(['01', '06', '12'])}"
        cid = rng.choice(active)[0] if rng.random() < 0.97 else "C-999"
        prod = rng.choice(products) if rng.random() < 0.97 else "video"
        q = rng.choice([rng.randrange(1, 200), rng.randrange(1, 5000), rng.randrange(1, 300000)])
        uses.append((f"{mm}-{rng.randrange(1, 29):02d}", cid, prod, q))
    listed = custs[:]
    rng.shuffle(listed)   # invoices follow the listed order, not the id order
    return doc(month, prices, listed, uses)


if __name__ == "__main__":
    main()

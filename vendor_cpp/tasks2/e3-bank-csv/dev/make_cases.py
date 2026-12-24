"""Writes tasks2/e3-bank-csv/cases/<group>/*.in/.out (the committed groups), or with --large the generated
group cases/large. Expected outputs come from dev/model.py (independent of the C++ reference).
Deterministic (fixed seeds). Inputs are written as raw bytes (BOM and line endings exactly as built)."""
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model  # noqa: E402

CASES = os.path.join(os.path.dirname(HERE), "cases")
BOM = "﻿"


def write(group, name, text):
    gd = os.path.join(CASES, group)
    os.makedirs(gd, exist_ok=True)
    with open(os.path.join(gd, name + ".in"), "wb") as f:
        f.write(text.encode("utf-8"))
    with open(os.path.join(gd, name + ".out"), "wb") as f:
        f.write(model.solve(text).encode("utf-8"))


def q(s):
    """Quote a field the way Excel does: only when needed."""
    if any(c in s for c in ',"\r\n'):
        return '"' + s.replace('"', '""') + '"'
    return s


def csv(header, rows, eol="\r\n", quote_all=False, final_eol=True, bom=False):
    lines = [",".join((('"' + h.replace('"', '""') + '"') if quote_all else q(h)) for h in header)]
    for r in rows:
        lines.append(",".join((('"' + v.replace('"', '""') + '"') if quote_all else q(v)) for v in r))
    text = eol.join(lines) + (eol if final_eol else "")
    return (BOM if bom else "") + text


H = ["Date", "Description", "Amount", "Category", "Status", "Balance"]


def rows_basic():
    return [
        ["2026-11-02", "TESCO STORES 3297", "-45.10", "Groceries", "Posted", "954.90"],
        ["2026-11-03", "COSTA COFFEE", "-3.80", "Eating out", "Posted", "951.10"],
        ["2026-11-04", "REFUND TESCO", "12.00", "Groceries", "Posted", "963.10"],
        ["2026-11-05", "WATER BILL", "-30.00", "Bills", "Posted", "933.10"],
    ]


def reorder(header, rows, order):
    idx = [header.index(c) for c in order]
    return order, [[r[k] for k in idx] for r in rows]


def main():
    large = "--large" in sys.argv
    if large:
        gd = os.path.join(CASES, "large")
        if os.path.isdir(gd):
            shutil.rmtree(gd)
        rng = random.Random(3301)
        write("large", "statement_200k", random_csv(rng, 200000, big=True))
        write("large", "statement_120k_lf", random_csv(rng, 120000, big=False, eol="\n"))
        return
    for g in os.listdir(CASES) if os.path.isdir(CASES) else []:
        if g != "large":
            shutil.rmtree(os.path.join(CASES, g))
    with open(os.path.join(HERE, "sample.csv"), newline="") as f:
        write("sample", "1", f.read())

    # quotes: commas, doubled quotes, empty quoted fields, quoted numbers and statuses
    write("quotes", "commas_and_doubled_quotes", csv(H, [
        ["2026-11-02", 'The "Corner" Shop, Leeds', "-12.40", 'Kids "Fun" Fund', "Posted", "1.00"],
        ["2026-11-02", "A, B, C, D", "-1.10", "Shops, misc", "Posted", "1.00"],
        ["2026-11-03", '"quoted"', "-2.00", 'Kids "Fun" Fund', "Posted", "1.00"],
        ["2026-11-03", 'He said ""hi""', "-0.50", "Shops, misc", "Posted", "1.00"],
    ]))
    write("quotes", "everything_quoted", csv(H, [
        ["2026-11-02", "TESCO", "-45.10", "Groceries", "Posted", "954.90"],
        ["2026-11-02", "", "-5.00", "", "Posted", "949.90"],
        ["2026-11-03", "SHELL", "-60.00", "Fuel", "Pending", "889.90"],
        ["2026-11-03", "BP", "-55.55", "Fuel", "Posted", "894.35"],
    ], quote_all=True))

    # line-breaks inside quoted fields: LF, CRLF, blank lines, a break at the very end of the field
    write("line-breaks", "notes_with_breaks", csv(H, [
        ["2026-11-02", "Transfer from J SMITH\nRef: rent share", "650.00", "Income", "Posted", "1"],
        ["2026-11-03", "Line one\r\nLine two\r\n", "-10.00", "Gifts", "Posted", "1"],
        ["2026-11-04", "Para one\n\nPara two\n\n\nend", "-20.00", "Gifts", "Posted", "1"],
        ["2026-11-05", "\r\n\r\nstarts blank", "-1.00", "Gifts", "Posted", "1"],
        ["2026-11-06", "plain", "5.00", "Income", "Posted", "1"],
    ]))
    write("line-breaks", "break_in_category", csv(H, [
        ["2026-11-02", "Shop", "-3.00", "Groceries", "Posted", "1"],
        ["2026-11-03", "Pay\nslip", "100.00", "Income", "Posted", "1,000.00"],
        ["2026-11-04", "Shop\n,\"x\"", "-4.00", "Groceries", "Pending", "1"],
    ], eol="\n"))

    # line endings and blank lines outside quotes
    write("endings", "lf_only", csv(H, rows_basic(), eol="\n"))
    write("endings", "crlf_no_final_newline", csv(H, rows_basic(), final_eol=False))
    write("endings", "trailing_blank_lines", csv(H, rows_basic()) + "\r\n\r\n\r\n")
    write("endings", "mixed_endings", "Date,Description,Amount,Category,Status\r\n"
          "2026-11-02,A,-1.00,X,Posted\n2026-11-03,B,-2.00,Y,Posted\r\n\n2026-11-04,C,-3.00,X,Posted\r\n")

    # BOM in front of the header's first name, where that column matters
    for first in ["Amount", "Category", "Status"]:
        order = [first] + [c for c in H if c != first]
        hdr, rows = reorder(H, rows_basic() + [["2026-11-06", "TESCO", "-9.00", "Groceries", "Pending", "1"]],
                            order)
        write("bom", f"bom_then_{first.lower()}", csv(hdr, rows, bom=True))

    # columns: other orders, extra columns with quoted commas, quoted header names
    hdr = ["Account", "Status", "Category", "Reference", "Amount", "Date", "Description", "Balance"]
    rows = [["12-34-56 1234", "Posted", "Groceries", "REF, 1", "-45.10", "2026-11-02", "TESCO", "1,000.00"],
            ["12-34-56 1234", "Pending", "Groceries", "REF 2", "-5.10", "2026-11-02", "TESCO", "1,000.00"],
            ["12-34-56 1234", "Posted", "Fuel", "", "-30.00", "2026-11-03", "SHELL", "970.00"]]
    write("columns", "reordered_with_extras", csv(hdr, rows))
    hdr2 = ["Description", "Category", "Date", "Status", "Amount"]
    rows2 = [["COFFEE", "Eating out", "2026-11-02", "Posted", "-2.50"],
             ["SALARY", "Income", "2026-11-03", "Posted", "2,000.00"]]
    write("columns", "quoted_header_names", csv(hdr2, rows2, quote_all=True))
    write("columns", "status_first_amount_last", csv(*reorder(
        H, rows_basic(), ["Status", "Category", "Balance", "Description", "Date", "Amount"])))

    # amounts: thousands separators, negatives under a dollar, zero totals, totals over 2^31 cents
    write("amounts", "separators_and_signs", csv(H, [
        ["2026-11-02", "BIG", "-1,234.56", "Transfers", "Posted", "1"],
        ["2026-11-02", "BIGGER", "12,345,678.90", "Transfers", "Posted", "1"],
        ["2026-11-03", "SMALL", "-0.05", "Fees", "Posted", "1"],
        ["2026-11-03", "ZERO", "0.00", "Adjustments", "Posted", "1"],
        ["2026-11-04", "BACK", "1,234.56", "Transfers", "Posted", "1"],
        ["2026-11-04", "UNDO", "0.05", "Refunds", "Posted", "1"],
    ]))
    write("amounts", "category_nets_to_zero", csv(H, [
        ["2026-11-02", "OUT", "-19.99", "Transfers", "Posted", "1"],
        ["2026-11-03", "IN", "19.99", "Transfers", "Posted", "1"],
        ["2026-11-04", "FEE", "-0.99", "Fees", "Posted", "1"],
    ]))
    write("amounts", "over_int32_cents", csv(H, [
        ["2026-11-02", "HOUSE SALE", "9,999,999.99", "Property", "Posted", "1"],
        ["2026-11-03", "HOUSE SALE 2", "9,999,999.99", "Property", "Posted", "1"],
        ["2026-11-04", "HOUSE SALE 3", "9,999,999.99", "Property", "Posted", "1"],
        ["2026-11-05", "PURCHASE", "-8,500,000.00", "Property", "Posted", "1"],
    ]))

    # categories: empty -> Uncategorized, byte order (capitals first, non-ASCII last), case kept distinct
    write("categories", "uncategorized_and_order", csv(H, [
        ["2026-11-02", "A", "-1.00", "groceries", "Posted", "1"],
        ["2026-11-02", "B", "-2.00", "Groceries", "Posted", "1"],
        ["2026-11-03", "C", "-3.00", "", "Posted", "1"],
        ["2026-11-03", "D", "-4.00", "Épicerie", "Posted", "1"],
        ["2026-11-04", "E", "-5.00", "Zoo", "Posted", "1"],
        ["2026-11-04", "F", "-6.00", "", "Posted", "1"],
        ["2026-11-05", "G", "-7.00", "apples", "Posted", "1"],
        ["2026-11-05", "H", "-8.00", "Bills", "Posted", "1"],
    ]))
    write("categories", "pending_never_creates_a_line", csv(H, [
        ["2026-11-02", "A", "-1.00", "Groceries", "Posted", "1"],
        ["2026-11-02", "B", "-2.00", "", "Pending", "1"],
        ["2026-11-03", "C", "-3.00", "Travel", "Pending", "1"],
    ]))
    write("categories", "other_statuses_count", csv(H, [
        ["2026-11-02", "A", "-1.00", "Groceries", "Settled", "1"],
        ["2026-11-02", "B", "-2.00", "Groceries", "", "1"],
        ["2026-11-03", "C", "-3.00", "Travel", "Cleared", "1"],
        ["2026-11-03", "D", "-4.00", "Travel", "Pending", "1"],
        ["2026-11-04", "E", "-5.00", "Travel", "Posted", "1"],
    ]))
    write("categories", "all_pending", csv(H, [
        ["2026-11-02", "A", "-1.00", "Groceries", "Pending", "1"],
        ["2026-11-02", "B", "-2.00", "Fuel", "Pending", "1"],
    ]))


def random_csv(rng, n, big, eol="\r\n"):
    cats = ["Groceries", "Eating out", "Bills, utilities", "Transport", "Income", 'Kids "Fun" Fund', "eBay",
            "Housing", "Shopping", "Health", "Gifts", "Épicerie", "Fees", "Transfers", ""]
    descs = ["TESCO STORES 3297", "AMAZON MKTPLACE, LUXEMBOURG", "Joe's \"Best\" Pizza", "Transfer\nRef: x",
             "SHELL 0042", "RENT, FLAT 2", "PAYPAL *EBAY", "Notes:\r\n\r\nsplit bill", "TFL TRAVEL"]
    hdr = ["Date", "Description", "Amount", "Category", "Status", "Balance"]
    if big:
        hdr = ["Category", "Date", "Reference", "Description", "Status", "Amount", "Balance"]
    rows = []
    for k in range(n):
        if big and rng.random() < 0.3:
            cents = rng.randrange(-999999999, 999999999)
        else:
            cents = rng.randrange(-30000, 30000)
        sign = "-" if cents < 0 else ""
        a = abs(cents)
        whole = a // 100
        amount = f"{sign}{whole:,}.{a % 100:02d}" if (whole >= 1000 and rng.random() < 0.7) else \
            f"{sign}{whole}.{a % 100:02d}"
        rec = {"Date": f"2026-11-{rng.randrange(1, 31):02d}", "Description": rng.choice(descs),
               "Amount": amount, "Category": rng.choice(cats),
               "Status": rng.choice(["Pending"] * 5 + ["Posted"] * 88 + ["Cleared"] * 5 + [""] * 2),
               "Reference": f"R{k}", "Balance": f"{rng.randrange(0, 10**7):,}.00"}
        rows.append([rec[h] for h in hdr])
    return csv(hdr, rows, eol=eol, bom=big)


if __name__ == "__main__":
    main()

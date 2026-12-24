"""Python oracle for e3-bank-csv, with switches for plausible misreadings (VARIANTS).
Independent of reference/solution.cpp. The input is handled as bytes decoded as UTF-8."""

VARIANTS = {
    "split-on-every-comma": {"naive_split": True},
    "one-record-per-line": {"line_records": True},
    "bom-kept": {"keep_bom": True},
    "fixed-column-order": {"fixed_columns": True},
    "pending-counted": {"count_pending": True},
    "only-posted-counted": {"posted_only": True},
    "empty-category-dropped": {"drop_empty_category": True},
    "thousands-separator-not-handled": {"no_thousands": True},
    "doubled-quotes-kept": {"keep_doubled_quotes": True},
    "blank-line-in-quotes-ends-record": {"blank_line_breaks": True},
    "sort-by-total": {"sort_total": True},
    "case-insensitive-sort": {"casefold_sort": True},
}

NAMES = ["Date", "Description", "Amount", "Category", "Status"]


def parse_csv(text, line_records=False, keep_doubled_quotes=False, blank_line_breaks=False):
    """Records as lists of fields. Quoted fields may hold commas, quotes ("") and line breaks.
    Empty lines outside quotes are not records."""
    if line_records:
        recs = []
        for ln in text.replace("\r\n", "\n").split("\n"):
            if ln == "":
                continue
            recs.append(parse_csv(ln, keep_doubled_quotes=keep_doubled_quotes)[0])
        return recs
    recs, rec, field = [], [], []
    i, n = 0, len(text)
    in_q = False
    at_start = True  # at the start of a field
    while i < n:
        c = text[i]
        if in_q:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field.append('""' if keep_doubled_quotes else '"')
                    i += 2
                    continue
                in_q = False
                i += 1
                continue
            if blank_line_breaks and c == "\n" and i + 1 < n and text[i + 1] in "\r\n":
                in_q = False  # a broken parser that treats an empty line as the end of the record
            field.append(c)
            i += 1
            continue
        if c == '"' and at_start:
            in_q = True
            at_start = False
            i += 1
            continue
        if c == ",":
            rec.append("".join(field))
            field = []
            at_start = True
            i += 1
            continue
        if c in "\r\n":
            if c == "\r" and i + 1 < n and text[i + 1] == "\n":
                i += 1
            i += 1
            if rec or field or not at_start:
                rec.append("".join(field))
                recs.append(rec)
            rec, field, at_start = [], [], True
            continue
        field.append(c)
        at_start = False
        i += 1
    if rec or field or not at_start:
        rec.append("".join(field))
        recs.append(rec)
    return recs


def cents(s, no_thousands=False):
    if no_thousands:
        s = s.split(",")[0] if "," in s else s
        if "." not in s:
            s += ".00"
    neg = s.startswith("-")
    s = s.lstrip("-").replace(",", "")
    whole, frac = s.split(".")
    v = int(whole) * 100 + int(frac)
    return -v if neg else v


def fmt(v):
    sign = "-" if v < 0 else ""
    v = abs(v)
    return f"{sign}{v // 100}.{v % 100:02d}"


def solve(text, naive_split=False, line_records=False, keep_bom=False, fixed_columns=False, float_sum=False,
          count_pending=False, drop_empty_category=False, no_thousands=False, keep_doubled_quotes=False,
          blank_line_breaks=False, sort_total=False, casefold_sort=False, posted_only=False):
    if text.startswith("﻿") and not keep_bom:
        text = text[1:]
    if naive_split:
        recs = [ln.split(",") for ln in text.replace("\r\n", "\n").split("\n") if ln != ""]
    else:
        recs = parse_csv(text, line_records, keep_doubled_quotes, blank_line_breaks)
    header = recs[0]
    if fixed_columns:
        col = {name: k for k, name in enumerate(NAMES)}
    else:
        col = {name: header.index(name) if name in header else -1 for name in NAMES}
    totals, counts, ftotals = {}, {}, {}
    all_n, all_c, all_f = 0, 0, 0.0
    for r in recs[1:]:
        def get(name):
            k = col[name]
            return r[k] if 0 <= k < len(r) else ""
        if get("Status") == "Pending" and not count_pending:
            continue
        if posted_only and get("Status") != "Posted":
            continue
        cat = get("Category")
        if cat == "":
            if drop_empty_category:
                continue
            cat = "Uncategorized"
        try:
            v = cents(get("Amount"), no_thousands)
        except (ValueError, IndexError):
            v = 0
        totals[cat] = totals.get(cat, 0) + v
        ftotals[cat] = ftotals.get(cat, 0.0) + float(get("Amount").replace(",", "") or 0) if float_sum else 0
        counts[cat] = counts.get(cat, 0) + 1
        all_n += 1
        all_c += v
        if float_sum:
            all_f += float(get("Amount").replace(",", "") or 0)
    keys = list(totals)
    if sort_total:
        keys.sort(key=lambda k: (totals[k], k))
    elif casefold_sort:
        keys.sort(key=lambda k: (k.lower(), k))
    else:
        keys.sort(key=lambda k: k.encode("utf-8"))
    out = []
    for k in keys:
        t = fmt(round(ftotals[k] * 100)) if float_sum else fmt(totals[k])
        if float_sum:
            t = f"{ftotals[k]:.2f}"
            if t == "-0.00":
                t = "0.00"
        out.append(f"{k}\t{counts[k]}\t{t}")
    tot = f"{all_f:.2f}" if float_sum else fmt(all_c)
    if tot == "-0.00":
        tot = "0.00"
    out.append(f"TOTAL\t{all_n}\t{tot}")
    return "\n".join(out) + "\n"

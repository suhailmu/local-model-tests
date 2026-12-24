"""Python oracle for e5-speed-up-dedupe: the old program's semantics, literally (scan kept contacts in
order, first match wins), with each kept contact's normalised keys cached (they only change when an
empty field is filled in). VARIANTS are plausible fast rewrites that change the output."""

VARIANTS = {
    "transitive-union": {"union": True},
    "first-index-kept-not-min": {"no_min": True},
    "filled-fields-not-indexed": {"no_fill_index": True},
    "email-match-before-phone": {"email_first": True},
    "fill-when-normalised-empty": {"fill_norm": True},
    "normalised-fields-printed": {"print_norm": True},
    "name-replaced-on-tie": {"name_ge": True},
    "last-match-wins": {"last_match": True},
    "plus-tags-stripped-everywhere": {"plus_everywhere": True},
}


def trim(s):
    return s.strip(" ")


def norm_email(raw, plus_everywhere=False):
    e = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in trim(raw))
    at = e.rfind("@")
    if plus_everywhere and at != -1 and e[at:] != "@gmail.com":
        return e[:at].split("+")[0] + e[at:]
    if at != -1 and e[at:] == "@gmail.com":
        local = []
        for c in e[:at]:
            if c == "+":
                break
            if c != ".":
                local.append(c)
        e = "".join(local) + e[at:]
    return e


def norm_phone(raw):
    d = "".join(c for c in raw if "0" <= c <= "9")
    if len(d) == 11 and d[0] == "1":
        d = d[1:]
    return d if len(d) >= 7 else ""


def solve(text, union=False, no_min=False, no_fill_index=False, email_first=False, fill_norm=False,
          print_norm=False, name_ge=False, last_match=False, plus_everywhere=False):
    kept = []          # [name, email, phone, merged, nemail, nphone]
    by_email, by_phone = {}, {}   # used only by the "fast rewrite" variants
    parent = []
    merged_total = 0
    skipped = 0
    fast = no_min or no_fill_index or email_first

    def put(m, key, i):
        if not key:
            return
        if no_min:
            m.setdefault(key, i)
        else:
            m[key] = min(m.get(key, i), i)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in lines:
        if line.endswith("\r"):
            line = line[:-1]
        if line == "":
            continue
        f = line.split("\t")
        if len(f) != 3:
            skipped += 1
            continue
        name, email, phone = trim(f[0]), trim(f[1]), trim(f[2])
        ce, cp = norm_email(email, plus_everywhere), norm_phone(phone)
        target = None
        if fast:
            ie = by_email.get(ce) if ce else None
            ip = by_phone.get(cp) if cp else None
            if email_first:
                target = ie if ie is not None else ip
            else:
                cands = [x for x in (ie, ip) if x is not None]
                target = min(cands) if cands else None
        else:
            matches = [i for i, k in enumerate(kept) if (ce and ce == k[4]) or (cp and cp == k[5])]
            if matches:
                target = matches[-1] if last_match else matches[0]
                if union:
                    roots = sorted({find(i) for i in matches})
                    for r in roots[1:]:
                        parent[r] = roots[0]
                    target = roots[0]
        if target is None:
            kept.append([name, email, phone, 0, ce, cp])
            parent.append(len(kept) - 1)
            put(by_email, ce, len(kept) - 1)
            put(by_phone, cp, len(kept) - 1)
            continue
        k = kept[target]
        if (k[4] == "" if fill_norm else k[1] == "") and email != "":
            k[1], k[4] = email, ce
            if not no_fill_index:
                put(by_email, ce, target)
        if (k[5] == "" if fill_norm else k[2] == "") and phone != "":
            k[2], k[5] = phone, cp
            if not no_fill_index:
                put(by_phone, cp, target)
        if (len(name) >= len(k[0])) if name_ge else (len(name) > len(k[0])):
            k[0] = name
        k[3] += 1
        merged_total += 1
    out = []
    rows = kept
    if union:
        # a union-find rewrite prints one contact per group: the group's first contact, with all merges
        groups = {}
        for i, k in enumerate(kept):
            r = find(i)
            if r != i:
                groups.setdefault(r, []).append(i)
        rows = []
        for i, k in enumerate(kept):
            if find(i) != i:
                continue
            row = list(k)
            for j in groups.get(i, []):
                row[3] += kept[j][3] + 1
            rows.append(row)
    for k in rows:
        e, p = (k[4], k[5]) if print_norm else (k[1], k[2])
        out.append(f"{k[0]}\t{e}\t{p}\t{k[3]}")
    out.append(f"kept {len(rows)} merged {merged_total + (len(kept) - len(rows))} skipped {skipped}")
    return "\n".join(out) + "\n"

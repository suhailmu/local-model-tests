"""Python oracle for e1-stock-holds: the old program's commands plus HOLD and RELEASE, written from the spec
independently of reference/solution.cpp. VARIANTS are plausible wrong implementations of the feature, or
rewrites that change the old behaviour."""

VARIANTS = {
    "ship-ignores-other-holds": {"ship_ignores_holds": True},
    "own-hold-not-used-by-ship": {"own_hold_unused": True},
    "hold-not-consumed-by-ship": {"hold_not_consumed": True},
    "whole-hold-dropped-on-ship": {"hold_dropped": True},
    "short-ignores-own-hold": {"short_ignores_mine": True},
    "hold-replaces-not-adds": {"hold_replaces": True},
    "release-silent-when-nothing-held": {"release_silent": True},
    "rejected-ship-consumes-hold": {"reject_consumes": True},
    "picks-by-location-name": {"pick_by_name": True},
    "error-lines-skip-blank-lines": {"count_nonblank": True},
    "report-hides-held": {"no_report_held": True},
    "quantities-as-32-bit-int": {"int32": True},
}


class CountBelowHeld(Exception):
    pass


INT32 = [False]


def is_qty(s):
    ok = 0 < len(s) <= 12 and s.isdigit() and s.isascii() and int(s) > 0
    return ok and (not INT32[0] or int(s) <= 2147483647)


def solve(text, ship_ignores_holds=False, own_hold_unused=False, hold_not_consumed=False, hold_dropped=False,
          short_ignores_mine=False, hold_replaces=False, release_silent=False, reject_consumes=False,
          pick_by_name=False, count_nonblank=False, no_report_held=False, check=False, int32=False):
    """check=True raises CountBelowHeld(index of the raw line) if a COUNT leaves less on hand than is held."""
    INT32[0] = int32
    stock = {}   # sku -> {loc: n}
    holds = {}   # order -> {sku: n}
    out = []
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lineno = 0

    def on_hand(sku):
        return sum(stock.get(sku, {}).values())

    def held(sku):
        return sum(h.get(sku, 0) for h in holds.values())

    for index, raw in enumerate(lines):
        line = raw[:-1] if raw.endswith("\r") else raw
        w = line.split()
        if not w:
            if not count_nonblank:
                lineno += 1
            continue
        lineno += 1
        cmd, a = w[0], w[1:]
        if cmd == "RECEIVE" and len(a) == 3 and is_qty(a[1]):
            locs = stock.setdefault(a[0], {})
            locs[a[2]] = locs.get(a[2], 0) + int(a[1])
        elif cmd == "SHIP" and len(a) == 3 and is_qty(a[2]):
            order, sku, q = a[0], a[1], int(a[2])
            mine = holds.get(order, {}).get(sku, 0)
            if own_hold_unused:
                mine_for_check = 0
            else:
                mine_for_check = mine
            avail = on_hand(sku) - (0 if ship_ignores_holds else held(sku))
            if ship_ignores_holds:
                avail = on_hand(sku)
                mine_for_check = 0
            need = max(0, q - mine_for_check)
            if need > avail:
                short = (q - avail) if short_ignores_mine else (need - avail)
                out.append(f"REJECT {order} {sku} short {short}")
                if reject_consumes and mine:
                    del holds[order][sku]
                continue
            locs = stock.setdefault(sku, {})
            if pick_by_name:
                order_locs = sorted(locs)
            else:
                order_locs = sorted(locs, key=lambda k: (-locs[k], k))
            left, taken = q, []
            for loc in order_locs:
                if left == 0:
                    break
                take = min(left, locs[loc])
                if take == 0:
                    continue
                locs[loc] -= take
                left -= take
                taken.append(f"{loc}:{take}")
            out.append(" ".join([f"SHIP {order} {sku}"] + taken))
            if mine and not hold_not_consumed:
                rest = 0 if hold_dropped else mine - min(q, mine)
                if rest:
                    holds[order][sku] = rest
                else:
                    del holds[order][sku]
                    if not holds[order]:
                        del holds[order]
        elif cmd == "MOVE" and len(a) == 4 and is_qty(a[1]):
            sku, q, frm, to = a[0], int(a[1]), a[2], a[3]
            locs = stock.setdefault(sku, {})
            there = locs.get(frm, 0)
            locs.setdefault(frm, 0)
            if there < q:
                out.append(f"REJECT MOVE {sku} {frm} short {q - there}")
            else:
                locs[frm] -= q
                locs[to] = locs.get(to, 0) + q
        elif cmd == "COUNT" and len(a) == 3 and (a[2] == "0" or is_qty(a[2])):
            sku, loc, n = a[0], a[1], int(a[2])
            locs = stock.setdefault(sku, {})
            delta = n - locs.get(loc, 0)
            locs[loc] = n
            if check and on_hand(sku) < held(sku):
                raise CountBelowHeld(index)
            if delta:
                out.append(f"ADJUST {sku} {loc} {'+' if delta > 0 else ''}{delta}")
        elif cmd == "HOLD" and len(a) == 3 and is_qty(a[2]):
            order, sku, q = a[0], a[1], int(a[2])
            avail = on_hand(sku) - held(sku)
            if avail < q:
                out.append(f"REJECT HOLD {order} {sku} short {q - avail}")
            else:
                h = holds.setdefault(order, {})
                h[sku] = q if hold_replaces else h.get(sku, 0) + q
                out.append(f"HELD {order} {sku} {h[sku]}")
        elif cmd == "RELEASE" and len(a) == 1:
            units = sum(holds.pop(a[0], {}).values())
            if units or not release_silent:
                out.append(f"RELEASED {a[0]} {units}")
        elif cmd == "REPORT" and len(a) == 0:
            for sku in sorted(stock):
                total = on_hand(sku)
                if total == 0:
                    continue
                h = held(sku)
                out.append(f"{sku} {total}" + (f" held {h}" if h and not no_report_held else ""))
                for loc in sorted(stock[sku]):
                    if stock[sku][loc]:
                        out.append(f"  {loc} {stock[sku][loc]}")
            out.append("END")
        else:
            out.append(f"ERROR line {lineno}")
    return "\n".join(out) + ("\n" if out else "")

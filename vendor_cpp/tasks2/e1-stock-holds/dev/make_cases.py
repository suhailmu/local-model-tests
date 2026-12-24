"""Writes tasks2/e1-stock-holds/cases/<group>/*.in/.out. Expected outputs come from dev/model.py (written from
the spec, independent of reference/solution.cpp); for the old-behaviour group they must also equal the old
program's output byte for byte (checked here). Deterministic (fixed seeds)."""
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model  # noqa: E402

CASES = os.path.join(os.path.dirname(HERE), "cases")
_old_bin = None


def old_program(text):
    global _old_bin
    if _old_bin is None:
        d = tempfile.mkdtemp()
        _old_bin = os.path.join(d, "old")
        subprocess.run(["clang++", "-std=c++20", "-O2", "-o", _old_bin, os.path.join(HERE, "old_program.cpp")],
                       check=True)
    return subprocess.run([_old_bin], input=text.encode(), capture_output=True, check=True).stdout.decode()


def write(group, name, text):
    gd = os.path.join(CASES, group)
    os.makedirs(gd, exist_ok=True)
    expected = model.solve(text, check=True)
    if group == "old-behaviour":
        assert expected == old_program(text), name
    with open(os.path.join(gd, name + ".in"), "w", newline="") as f:
        f.write(text)
    with open(os.path.join(gd, name + ".out"), "w", newline="") as f:
        f.write(expected)


def doc(*lines, eol="\n"):
    return eol.join(lines) + eol


def main():
    if os.path.isdir(CASES):
        shutil.rmtree(CASES)
    with open(os.path.join(HERE, "sample.txt")) as f:
        write("sample", "1", f.read())

    # old behaviour: only the old commands; the output must not change at all
    write("old-behaviour", "picking_ties_and_report", doc(
        "RECEIVE W-1 10 B7", "RECEIVE W-1 10 A9", "RECEIVE W-1 4 C1", "SHIP S-1 W-1 12", "REPORT",
        "RECEIVE W-2 5 Z1", "SHIP S-2 W-2 5", "REPORT", "SHIP S-3 W-1 99", "SHIP S-4 W-404 1", "REPORT",
        "RECEIVE W-3 3 A1", "RECEIVE W-3 10 B1", "RECEIVE W-3 6 C1", "SHIP S-5 W-3 12", "REPORT"))
    write("old-behaviour", "move_count_errors", doc(
        "RECEIVE P-1 7 L1", "", "MOVE P-1 5 L1 L2", "MOVE P-1 5 L1 L3", "COUNT P-1 L2 9", "COUNT P-1 L1 0",
        "COUNT P-1 L4 3", "COUNT P-1 L4 3", "", "BOGUS line", "SHIP S-9 P-1", "RECEIVE P-1 -3 L1", "RECEIVE P-1 0 L1",
        "RECEIVE P-1 2x L1", "REPORT extra", "COUNT P-1 L2 -1", "  ", "MOVE P-1 2 L2", "report", "REPORT"))
    write("old-behaviour", "big_quantities", doc(
        "RECEIVE B-1 3000000000 A", "RECEIVE B-1 999999999999 B", "RECEIVE B-1 1000000000000 B", "SHIP S-1 B-1 2500000000",
        "COUNT B-1 A 4294967296", "MOVE B-1 4294967297 A C", "REPORT"))
    write("old-behaviour", "crlf_and_moves_to_same_place", doc(
        "RECEIVE K-1 3 A", "MOVE K-1 3 A A", "MOVE K-1 1 A B", "SHIP S-1 K-1 2", "REPORT", "SHIP S-2 K-1 2", "REPORT",
        eol="\r\n"))

    # holds: available = on hand minus everything held; holds add up per order and sku
    write("holds", "hold_and_reject", doc(
        "RECEIVE H-1 50 A", "HOLD O-1 H-1 20", "HOLD O-2 H-1 20", "HOLD O-1 H-1 10", "HOLD O-3 H-1 1",
        "RECEIVE H-1 5 B", "HOLD O-3 H-1 6", "HOLD O-3 H-1 5", "HOLD O-4 H-2 1", "REPORT"))
    write("holds", "big_holds", doc(
        "RECEIVE H-9 3000000000 A", "HOLD O-9 H-9 2500000000", "HOLD O-8 H-9 600000000", "SHIP O-9 H-9 2600000000",
        "REPORT", "RELEASE O-9"))
    write("holds", "report_shows_held_per_sku", doc(
        "RECEIVE H-3 9 A", "RECEIVE H-4 9 A", "RECEIVE H-5 9 B", "HOLD O-5 H-3 2", "HOLD O-6 H-3 3", "HOLD O-5 H-5 9",
        "REPORT", "MOVE H-3 9 A C", "REPORT"))

    # shipping with holds: own hold first, the rest from available; others' holds are protected
    write("ship-holds", "partial_and_remainder", doc(
        "RECEIVE S-1 30 A", "HOLD O-1 S-1 10", "HOLD O-2 S-1 15", "SHIP O-1 S-1 4", "REPORT", "SHIP O-1 S-1 11",
        "REPORT", "SHIP O-3 S-1 1", "SHIP O-2 S-1 15", "REPORT"))
    write("ship-holds", "reject_keeps_hold", doc(
        "RECEIVE S-2 10 A", "RECEIVE S-2 10 B", "HOLD O-1 S-2 8", "HOLD O-2 S-2 10", "SHIP O-1 S-2 11",
        "REPORT", "SHIP O-1 S-2 10", "REPORT", "SHIP O-2 S-2 12", "RECEIVE S-2 5 C", "SHIP O-2 S-2 12", "REPORT"))
    write("ship-holds", "hold_on_other_sku_not_used", doc(
        "RECEIVE S-3 5 A", "RECEIVE S-4 5 A", "HOLD O-1 S-3 5", "HOLD O-2 S-4 5", "SHIP O-1 S-4 1", "SHIP O-2 S-3 1",
        "SHIP O-1 S-3 5", "SHIP O-2 S-4 3", "REPORT"))

    # release: frees every sku of the order; unknown or already released orders release 0
    write("release", "release_frees_stock", doc(
        "RECEIVE R-1 10 A", "RECEIVE R-2 4 A", "HOLD O-1 R-1 6", "HOLD O-1 R-2 4", "SHIP O-2 R-1 5",
        "RELEASE O-1", "SHIP O-2 R-1 5", "RELEASE O-1", "RELEASE O-77", "REPORT"))
    write("release", "release_after_partial_ship", doc(
        "RECEIVE R-3 10 A", "HOLD O-3 R-3 7", "SHIP O-3 R-3 3", "RELEASE O-3", "HOLD O-4 R-3 7", "REPORT"))

    # new commands that are malformed are errors like any other; numbering counts every line
    write("new-errors", "bad_hold_and_release", doc(
        "RECEIVE E-1 5 A", "HOLD O-1 E-1", "HOLD O-1 E-1 0", "", "HOLD O-1 E-1 -2", "HOLD O-1 E-1 two",
        "HOLD O-1 E-1 2 extra", "RELEASE", "RELEASE O-1 O-2", "hold O-1 E-1 2", "HOLD O-1 E-1 2", "RELEASE O-1"))

    rng = random.Random(1101)
    for i, n in enumerate([60, 400, 3000, 20000]):
        write("combined", f"random_{i + 1}", random_doc(rng, n))


def random_doc(rng, n):
    skus = [f"SKU-{k}" for k in range(rng.randrange(2, 8))]
    locs = ["A1", "A2", "B1", "C3", "Z9"]
    orders = [f"O-{k}" for k in range(rng.randrange(2, 12))]
    cmds = []
    for _ in range(n):
        r = rng.random()
        s, o = rng.choice(skus), rng.choice(orders)
        if r < 0.22:
            cmds.append(f"RECEIVE {s} {rng.randrange(1, 40)} {rng.choice(locs)}")
        elif r < 0.42:
            cmds.append(f"SHIP {o} {s} {rng.randrange(1, 30)}")
        elif r < 0.50:
            cmds.append(f"MOVE {s} {rng.randrange(1, 20)} {rng.choice(locs)} {rng.choice(locs)}")
        elif r < 0.56:
            cmds.append(f"COUNT {s} {rng.choice(locs)} {rng.randrange(0, 40)}")
        elif r < 0.76:
            cmds.append(f"HOLD {o} {s} {rng.randrange(1, 25)}")
        elif r < 0.84:
            cmds.append(f"RELEASE {o}")
        elif r < 0.90:
            cmds.append("REPORT")
        elif r < 0.93:
            cmds.append(rng.choice(["", "HOLD O-1", "RELEASE", "SHIP x", "NOPE 1 2", "HOLD O-1 SKU-0 0"]))
        else:
            cmds.append(f"SHIP {o} {s} {rng.randrange(1, 8)}")
    cmds.append("REPORT")
    while True:  # replace any COUNT that would leave less on hand than is held (the spec rules that out)
        try:
            model.solve(doc(*cmds), check=True)
            return doc(*cmds)
        except model.CountBelowHeld as e:
            cmds[e.args[0]] = "REPORT"


if __name__ == "__main__":
    main()

"""Writes tasks2/e5-speed-up-dedupe/cases/<group>/*.in/.out. Committed groups: expected outputs from the
Python oracle dev/model.py (the old program's semantics, literally). With --large INPUTS_ONLY, writes only the
inputs of the generated group cases/large (gen.sh computes their outputs with the C++ reference).
Deterministic (fixed seeds). ASCII only."""
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model  # noqa: E402

CASES = os.path.join(os.path.dirname(HERE), "cases")


def write(group, name, text, with_out=True):
    gd = os.path.join(CASES, group)
    os.makedirs(gd, exist_ok=True)
    with open(os.path.join(gd, name + ".in"), "w", newline="") as f:
        f.write(text)
    if with_out:
        with open(os.path.join(gd, name + ".out"), "w", newline="") as f:
            f.write(model.solve(text))


def rows(*rs, eol="\n"):
    return eol.join("\t".join(r) for r in rs) + eol


FIRST = ["Ana", "Ben", "Chloe", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivan", "Jo", "Kai", "Lena", "Max", "Nia",
         "Omar", "Pia", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Vic", "Wen", "Xan", "Yara", "Zed"]
LAST = ["Smith", "Okafor", "Nguyen", "Garcia", "Kowalski", "Haddad", "Ivanova", "Brown", "Lee", "Rossi"]
DOMAINS = ["gmail.com", "example.org", "acme.co", "mail.net", "GMAIL.COM"]


def person(rng, k):
    first, last = rng.choice(FIRST), rng.choice(LAST)
    dom = rng.choice(DOMAINS[:4])
    email = f"{first.lower()}.{last.lower()}{k}@{dom}"
    phone = f"{rng.randrange(200, 999)}{rng.randrange(200, 999)}{rng.randrange(1000, 9999)}"
    return {"first": first, "last": last, "email": email, "phone": phone}


def email_variant(rng, e):
    local, dom = e.split("@")
    r = rng.random()
    if r < 0.25:
        e = e.upper() if rng.random() < 0.5 else local.capitalize() + "@" + dom
    elif r < 0.45 and dom.lower() == "gmail.com":
        e = local.replace(".", "") + ("+" + rng.choice(["news", "shop", "x"]) if rng.random() < 0.6 else "") + \
            "@" + rng.choice(["gmail.com", "GMail.com"])
    elif r < 0.5 and dom.lower() != "gmail.com":
        e = local.replace(".", "") + "@" + dom      # a different address outside gmail
    elif r < 0.55 and dom.lower() != "gmail.com":
        e = local + "+" + rng.choice(["news", "shop"]) + "@" + dom   # also a different address
    if rng.random() < 0.1:
        e = " " + e + "  "
    return e


def phone_variant(rng, p):
    a, b, c = p[:3], p[3:6], p[6:]
    return rng.choice([p, f"({a}) {b}-{c}", f"+1 {a} {b} {c}", f"{a}.{b}.{c}", f"1{p}", f"{a}-{b}-{c}",
                       f" {a} {b} {c} "])


def junk_phone(rng):
    return rng.choice(["n/a", "ext 12", "12345", "555-1234 x", "-", "000"])


def random_lines(rng, n, pool, link=0.08, malformed=0.01, eol="\n"):
    people = [person(rng, k) for k in range(pool)]
    out = []
    for _ in range(n):
        r = rng.random()
        if r < malformed:
            out.append(rng.choice(["just a name", "a\tb", "a\tb\tc\td", "\t\t\t", ""]))
            continue
        p = people[min(int(rng.paretovariate(1.2)) - 1, pool - 1) if rng.random() < 0.5 else rng.randrange(pool)]
        name = rng.choice([p["first"], p["first"] + " " + p["last"], p["first"][0] + ". " + p["last"],
                           "", p["first"] + " " + p["last"] + " Jr"])
        email = email_variant(rng, p["email"]) if rng.random() < 0.7 else ""
        phone_owner = people[rng.randrange(pool)] if rng.random() < link else p
        rp = rng.random()
        phone = phone_variant(rng, phone_owner["phone"]) if rp < 0.6 else (junk_phone(rng) if rp < 0.68 else "")
        if rng.random() < 0.05:
            name = " " + name + " "
        out.append("\t".join([name, email, phone]))
    return eol.join(out) + eol


def main():
    if "--large" in sys.argv:
        gd = os.path.join(CASES, "large")
        if os.path.isdir(gd):
            shutil.rmtree(gd)
        rng = random.Random(5501)
        write("large", "export_200k_many_dupes", random_lines(rng, 200000, 25000), with_out=False)
        write("large", "export_200k_mostly_unique", random_lines(rng, 200000, 400000, link=0.02, eol="\r\n"),
              with_out=False)
        return
    for g in (os.listdir(CASES) if os.path.isdir(CASES) else []):
        if g != "large":
            shutil.rmtree(os.path.join(CASES, g))
    with open(os.path.join(HERE, "sample.txt"), newline="") as f:
        write("sample", "1", f.read())

    # normalisation quirks, each alone
    write("quirks", "email_case_and_spaces", rows(
        ["Ana Smith", "Ana.Smith@Example.org", ""], ["ana", "  ana.smith@example.ORG ", ""],
        ["A. Smith", "anasmith@example.org", ""], ["Ana", "ana.smith@example.org", "5551234567"]))
    write("quirks", "gmail_dots_and_plus", rows(
        ["Ben Okafor", "ben.okafor@gmail.com", ""], ["Ben", "BenOkafor+shop@GMAIL.com", ""],
        ["B", "b.e.n.o.k.a.f.o.r@gmail.com", ""], ["Ben O", "ben.okafor@googlemail.com", ""],
        ["Ben", "ben+x.y@gmail.com", ""], ["Benny", "ben@gmail.com", ""],
        ["Xia", "xia+one@example.org", ""], ["Xia Lee", "xia@example.org", ""], ["X", "x.i.a@example.org", ""],
        ["Xia L", "XIA+ONE@example.org", ""]))
    write("quirks", "phone_formats", rows(
        ["Chloe", "", "(555) 123-4567"], ["Chloe N", "", "+1 555 123 4567"], ["C", "", "15551234567"],
        ["Chloe", "", "555.123.4567"], ["Dev", "", "1234567"], ["Dev K", "", "11234567"],
        ["Dev", "", "123-4567"], ["Eli", "", "25551234567"], ["Eli", "", "2555123456"]))
    write("quirks", "short_or_junk_phones_never_match", rows(
        ["Fay", "", "12345"], ["Fay", "", "12345"], ["Gus", "", "n/a"], ["Gus", "", "n/a"],
        ["Hana", "", "ext 12"], ["Hana", "", ""], ["Hana", "", ""]))

    # merge order: the FIRST kept contact that matches by either key wins
    write("merge-order", "phone_match_earlier_than_email_match", rows(
        ["Ivan A", "ivan@a.org", ""], ["Ivan B", "", "5550000001"], ["Ivan C", "ivan@a.org", "5550000001"],
        ["Jo A", "", "5550000002"], ["Jo B", "jo@b.org", ""], ["Jo C", "jo@b.org", "5550000002"]))
    write("merge-order", "filled_in_key_on_an_earlier_contact", rows(
        ["Kai A", "", "5550000003"],           # 0: phone only
        ["Kai B", "kai@c.org", ""],            # 1: email only
        ["Kai C", "kai@c.org", "5550000003"],  # matches 0 by phone first: 0 gets kai@c.org
        ["Kai D", "KAI@C.ORG", ""],            # now 0 and 1 both have the email: 0 wins
        ["Lena A", "", "5550000004"], ["Lena B", "", "5550000005"],
        ["Lena C", "lena@d.org", "5550000005"],   # into 1 (Lena B): gets email
        ["Lena D", "lena@d.org", "5550000004"],   # into 0 (Lena A) by phone, lower index than Lena B
        ["Lena E", "lena@d.org", ""]))            # Lena A now has no email... still Lena B? check
    write("merge-order", "not_transitive", rows(
        ["Max A", "max@e.org", ""], ["Max B", "", "5550000006"],
        ["Max C", "max@e.org", "5550000006"],   # joins A only; B stays separate
        ["Max D", "", "5550000006"],            # B (A never got this phone? it did: A's phone was empty)
        ["Nia A", "nia@f.org", "5550000007"], ["Nia B", "nia2@f.org", "5550000008"],
        ["Nia C", "nia@f.org", "5550000008"],   # into A; A keeps its phone
        ["Nia D", "", "5550000008"]))           # into B

    # fill rules: only empty fields are filled (raw empty, not "unusable"); longer names win; counts
    write("fill-rules", "only_empty_fields_filled", rows(
        ["Omar", "omar@g.org", "n/a"], ["Omar Haddad", "omar@g.org", "5550000009"],
        ["O", "", "5550000009"], ["Omar H.", "OMAR@G.ORG", "5550000010"],
        ["Pia", "", ""], ["Pia Rossi", "", ""], ["Pia", "pia@h.org", "5550000011"],
        ["Pia R", "pia@h.org", ""]))
    write("fill-rules", "names_and_counts", rows(
        ["Quinn", "q@i.org", ""], ["Quinn Lee", "q@i.org", ""], ["Quinn Lee", "q@i.org", ""],
        ["Quinn Lea", "q@i.org", ""], ["  Quinn Lee Jr  ", "q@i.org", ""], ["Rosa", "", "5550000012"],
        ["", "", "5550000012"]))

    # malformed lines: wrong field counts are skipped and counted; blank lines and CRLF are not lines
    write("malformed", "skipped_lines", rows(
        ["Sam", "sam@j.org", "5550000013"], ["just a name"], ["a", "b"], ["a", "b", "c", "d"],
        ["Sam S", "sam@j.org", ""], ["", "", "", ""], ["Tara", "", "5550000014"]) + "\nUma\t\t\n")
    write("malformed", "crlf_and_blank_lines",
          "Uma\tuma@k.org\t5550000015\r\n\r\nUma K\tUMA@k.org\t\r\nVic\t\t5550000016\r\n\r\n"
          "bad line\r\nVic V\tvic@l.org\t(555) 000-0016")

    rng = random.Random(5502)
    for i, (n, pool) in enumerate([(400, 60), (3000, 400), (6000, 2500)]):
        write("random", f"random_{i + 1}", random_lines(rng, n, pool, link=0.15, eol="\r\n" if i == 1 else "\n"))


if __name__ == "__main__":
    main()

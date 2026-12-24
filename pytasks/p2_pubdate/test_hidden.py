from solution import normalize_pubdate as f
def test_plain():
    for a,b in {"2026":"2026","2026 Mar":"2026-03","2026 Mar 5":"2026-03-05","2026 03 05":"2026-03-05","2026 march 15":"2026-03-15","2026 DEC":"2026-12"}.items(): assert f(a)==b,a
def test_ranges():
    for a,b in {"2026 Feb-Mar":"2026-02","2025 Dec-2026 Jan":"2025-12","2026 Mar 28-Apr 4":"2026-03-28","2025-2026":"2025","2026 Jan 1-15":"2026-01-01"}.items(): assert f(a)==b,a
def test_seasons():
    for a,b in {"2026 Spring":"2026-03","2026 Winter-Spring":"2026-12","2026 fall":"2026-09","2026 Autumn":"2026-09","2026 Summer":"2026-06"}.items(): assert f(a)==b,a
def test_quarters():
    for a,b in {"2026 1st Quarter":"2026-01","2026 2nd Quarter":"2026-04","2026 3rd Quarter":"2026-07","2026 4th Quarter":"2026-10"}.items(): assert f(a)==b,a
def test_bad():
    for a,b in {"2026 Feb 30":"2026-02","2026 Feb 29":"2026-02","2024 Feb 29":"2024-02-29","  2026   Mar  5 ":"2026-03-05","Mar 2026":None,"":None}.items(): assert f(a)==b,a

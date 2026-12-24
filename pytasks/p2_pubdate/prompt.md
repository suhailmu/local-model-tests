Write a Python function `normalize_pubdate(s: str) -> str | None` (standard library only) that turns PubMed publication-date strings into ISO form with only the precision the string really has.

- "2026" -> "2026"; "2026 Mar" -> "2026-03"; "2026 Mar 5" -> "2026-03-05". Month names may be three-letter, full ("March") or numeric ("2026 03 05"), in any letter case.
- Ranges use the start: "2026 Feb-Mar" -> "2026-02"; "2025 Dec-2026 Jan" -> "2025-12"; "2026 Mar 28-Apr 4" -> "2026-03-28"; "2025-2026" -> "2025".
- Seasons become the first month of the season in the northern hemisphere: Spring 03, Summer 06, Autumn or Fall 09, Winter 12. "2026 Spring" -> "2026-03"; "2026 Winter-Spring" -> "2026-12".
- Quarters: "2026 1st Quarter" -> "2026-01", 2nd -> "2026-04", 3rd -> "2026-07", 4th -> "2026-10".
- An impossible day is dropped: "2026 Feb 30" -> "2026-02".
- Leading and trailing spaces and repeated spaces are ignored. Return None if there is no four-digit year at the start.

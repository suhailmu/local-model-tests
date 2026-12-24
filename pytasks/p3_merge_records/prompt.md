Write a Python function `merge_records(records: list[dict]) -> list[list[int]]` (standard library only) that finds duplicate bibliographic records. Each record may have the keys pmid, doi, title and year; any of them can be missing, None or an empty string.

Two records are the same article if any of these holds:
- They have the same PMID (compare as strings, ignoring surrounding spaces).
- They have the same DOI, ignoring case, surrounding spaces, and a leading "https://doi.org/", "http://dx.doi.org/" or "doi:".
- Their titles are equal after lower-casing, removing accents, and dropping every character that is not a letter or digit; the normalised title has at least 20 characters; and their years differ by at most 1. If either year is missing, the title rule does not apply.

The relation is transitive: if A matches B and B matches C, all three belong together. But two records that both have a PMID and whose PMIDs differ never match each other directly through the title rule.

Return the clusters as lists of record indexes, each sorted ascending, and the clusters sorted by their first index. Include clusters of one. Lists can hold 50,000 records, so do not compare every pair.

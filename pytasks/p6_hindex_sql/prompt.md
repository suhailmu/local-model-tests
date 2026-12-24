Write a Python function `author_stats_sql() -> str` that returns one SQLite query (SQLite 3.45 or later, window functions allowed, no Python post-processing). Schema:

authors(id INTEGER PRIMARY KEY, name TEXT)
papers(id INTEGER PRIMARY KEY, title TEXT, pub_date TEXT)  -- ISO date
authorship(paper_id INTEGER, author_id INTEGER, position INTEGER)  -- position 1 is the first author; the highest position on a paper is the last author
citations(citing_id INTEGER, cited_id INTEGER)  -- may contain duplicate rows and self-citations (a paper citing itself); count each citing paper once and never count a paper citing itself

Return one row for each author with at least 3 papers, with exactly these columns in this order:
name, n_papers, h_index, n_last_author (papers with two or more authors where this author is last), latest_title (title of the newest paper; if dates tie, the one with the higher paper id).

Order by h_index descending, then n_papers descending, then name ascending. An author with no citations has h_index 0.

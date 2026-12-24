Write a Python function `parse_pubmed(xml: str) -> list[dict]` using only the standard library. The input is a PubmedArticleSet document from PubMed's efetch. Return one dict per PubmedArticle, in order, with these keys:

- pmid: str, the article's own PMID.
- title: str. Titles can contain inline markup such as <i>, <sub> and <sup>; keep all of the text and drop the tags.
- abstract: str. Join the AbstractText sections with a single space. If a section has a Label attribute, write it as "LABEL: text". Keep the text inside inline markup. Use "" when there is no abstract.
- doi: str or None, the article's own DOI. Prefer PubmedData's ArticleIdList; otherwise use an ELocationID with EIdType="doi" whose ValidYN is not "N". Articles can list cited references, and those carry their own ArticleId elements; never return a cited article's DOI.
- authors: list[str], "LastName Initials", or the CollectiveName for a group author. Skip any author marked ValidYN="N".
- year: int or None, from Journal/JournalIssue/PubDate: Year if present, otherwise the first four digits of MedlineDate.

Collapse runs of whitespace to one space in title and abstract, and strip the ends.

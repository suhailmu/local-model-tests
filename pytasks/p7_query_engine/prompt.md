Write a Python function `matches(query: str, doc: dict) -> bool` (standard library only) that evaluates a PubMed-style Boolean query against one document: {"title": str, "abstract": str, "mesh": list[str], "year": int}.

- Operators AND, OR and NOT are upper case and binary. "a NOT b" means a and not b. There is no precedence between them: PubMed evaluates strictly left to right, and parentheses change that. Two terms next to each other with no operator mean AND, at the same left-to-right precedence.
- A term is a bare word or a "quoted phrase", optionally followed by a field tag in square brackets, with or without a space before the tag. Tags are case-insensitive: [ti] title; [ab] abstract; [tiab] title or abstract; [mh] MeSH; [dp] publication year. With no tag, a term matches in title, abstract or MeSH.
- Bare words next to each other are separate terms, and a tag applies only to the term right before it.
- Text matching is case-insensitive on whole words: a phrase must match consecutive words, and words are runs of letters and digits, so hyphens and punctuation separate words in both the query and the document. A term ending in * matches any word that starts with it (in a phrase, the * applies to the last word).
- [mh] matches a whole MeSH heading, ignoring case and punctuation in the same way; heart*[mh] matches any heading that begins with those words or that word stem. Untagged terms match words inside headings, as for text.
- [dp] takes a year, 2024[dp], or an inclusive range, 2020:2024[dp].
- Raise ValueError for an empty query, unbalanced parentheses, or an operator with a missing operand.

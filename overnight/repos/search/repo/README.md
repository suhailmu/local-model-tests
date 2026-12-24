# search
`Index.add(doc_id, text)` stores a document; a second `add` with the same ID replaces the first. `Index.search(query)` returns the IDs of the documents that have **all** the words, sorted by score from high to low, then by ID. The score is the total number of times that the query words occur in the document. Words are lower case; everything that is not a letter or a digit separates words. A query without words returns an empty list.

## To do
- Text in double quotes is a phrase: the words must be next to each other, in this order: `"heart failure" drug`. Each occurrence of the phrase adds 1 to the score, not one for each word. Occurrences can overlap: `"a a"` occurs two times in `a a a`.
- A minus sign directly before a word or a phrase excludes documents that have it: `drug -placebo`, `drug -"heart failure"`. It does not change the score. A query that has only exclusions returns an empty list.
- A minus sign inside a word stays a separator (`follow-up` is the two words `follow` and `up`, and both must be present).
- A quotation mark without a partner is ignored. An empty phrase is ignored.

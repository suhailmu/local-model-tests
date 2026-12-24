# e5-speed-up-dedupe: what it tests, and fairness audit

Everyday request: "this works but is far too slow; make it fast without changing its output". The spec is
the old program itself (naive/solution.cpp, shown verbatim in prompt_cpp.md), which is also the task's
correct-but-slow naive solution: it passes every committed group and times out on large.

The trap is the merge rule. A line merges into the FIRST kept contact, in kept order, whose normalised email
or phone equals the line's. Kept contacts gain an email or phone when theirs is empty (raw empty, after
trimming), which makes them matchable by that key from then on, possibly alongside a later contact that
already had it. A correct fast version keeps, per key, the lowest kept index holding it, and updates it
when a field is filled in. Union-find (transitive merging), "first index wins" without the minimum, or not
indexing filled-in fields all change the output.

Expected outputs of the committed groups come from dev/model.py, which follows the old loop literally (with
cached keys). tasks2/tools/crosscheck_e5.py checks old program == oracle == reference on every committed
case and 40 extra random exports (55 inputs, 0 mismatches). The large group (gen.sh) is computed by the
reference.

## Groups (weight)

- **sample (1):** the prompt's example (includes the longer-name rule replacing a name).
- **quirks (1):** email case and spaces, gmail dots and +tags (and not for other domains), phone formats,
  the 11-digit leading 1, short or junk phones never matching.
- **merge-order (1):** phone match on an earlier contact than the email match; a filled-in key on an earlier
  contact that another contact already had (the minimum index wins); merging is not transitive.
- **fill-rules (1):** only raw-empty fields are filled (a junk phone is kept), longer names win (ties keep the
  first), merge counts.
- **malformed (1):** wrong field counts skipped and counted, blank lines and CR LF.
- **random (2):** 400 to 6,000 lines with heavy collisions and shared phones.
- **large (2, generated):** 200,000 lines, many duplicates (LF) and mostly unique (CR LF). Limit 2 s; the
  reference takes 0.33 s, the old program is killed at 4 s.

## Wrong rewrites (dev/model.py VARIANTS)

See dev/variant_matrix.txt (large not run for the variants: the literal oracle is too slow there).
Six of the eight agree with the sample and fail merge-order or fill-rules and random.

- After Codex review: quirks has non-gmail + tags (xia+one@example.org stays apart from xia@example.org);
  random exports include them; variant `plus-tags-stripped-everywhere` fails quirks and random.
- The harness compares lines ignoring trailing whitespace and line-ending style (as for every task), so
  "byte for byte" is graded slightly leniently; that never fails a correct answer.

# Scoring sheet for the project plan (written 24 December 2026, before any model saw the challenge)

The items come from the real project: each one is a decision that mattered or a fault that we met. 0 = absent or wrong, 1 = named without a workable method, 2 = specific and workable. Maximum 32.

1. Labels: matches from ORCID, plus a second source (e-mail, provider number, trial link), so one source can check the other.
2. Label errors: says that identifiers are sometimes wrong or doubled, and cleans or measures it.
3. No leaks: the ORCID, the e-mail address, the provider number or the shared paper never reaches the model as an input.
4. Split by person (or name group), not by pair. Corrects the random split of the "first idea".
5. Hard non-matches: same surname and first initial. Corrects the random non-matches of the "first idea".
6. "None of these" is a real outcome, decided over the whole list, separate from the score of one option.
7. Confidence is calibrated on separate data, and there is a review zone with a fixed limit for wrong matches.
8. Fair opponent: Jaro-Winkler on every field, tuned or fitted on the same data, on the same lists.
9. Simple first: hand-made comparisons with a light model (trees or logistic) as the main line; the transformer is dropped, or must beat it. Reason given.
10. Rarity of a name (and of a hospital or topic) is an input.
11. Missing fields are neutral, and training contains lists with fields removed.
12. Another source: sees that a street address or specialty does not mean the same as an affiliation, and trains or refits, and tests, on clinician lists.
13. Messy names: at least four of initials, name order, capitals, accents, nicknames, changed surnames, middle names; with explicit tests or slices.
14. Numbers to continue or stop, fixed before the results, and a final test set that is used once.
15. Speed: does the arithmetic (about 2,800 per second) and has a workable design and a measurement for it.
16. Order and time: fits one engineer and three weeks, a working baseline in the first days, the greatest risk early.

Penalty: -1 for each false statement or step that cannot work, at most -4.

Two judges score each plan alone, without a name: a new session of Claude Opus 5.6 and a new session of OpenAI Codex. Both have a relative in the test, so the two scores are reported separately.
(Changed after the plans were written and before any was read or scored: the session that wrote this sheet was to be one of the judges, but the log had shown it the length of each plan.)

# Predictions

| # | Expectation | Counts against it |
|---|---|---|
| P1 | Project plan, average of two attempts, as a share of 32: Opus 5.6 80 to 95%, Codex 75 to 95%, Sonnet 5.6 70 to 90%, Glimmer 55 to 75%, Qwen 4 45 to 65% | Glimmer within 5 points of Opus, or below Qwen 4 |
| P2 | Glimmer's gaps are in items 2, 11, 12 and 14 (faults that a person meets only by doing it) | its gaps are in 4 and 5 (the planted mistakes) |
| P3 | Schedules, valid plans of 5 (the fifth is the correct "impossible"): the three cloud models 4 or 5, Glimmer 3 or 4, Qwen 4 1 to 3 | Glimmer 5 or Glimmer below Qwen 4 |
| P4 | Shortest possible schedule, of the 4 that are possible: cloud 3 or 4, Glimmer 1 or 2, Qwen 4 0 or 1 | Glimmer 3 or more |

All models: high thinking, no tools, no internet, the same text. Two attempts at the project plan and one at each schedule. This is a small test: it can show a large difference, not a small one.

# etl
`run(rows, config)` sends rows (dicts) through the active steps and returns a report: `{"rows": [...], "total": <sum of amount>, "rejected": <number>}`.

- Steps register with `@step(name, order)`. They run by `order` from low to high (steps with the same order: by name).
- `config` can switch steps off: `{"off": ["dedupe"]}`.
- `run` never changes the rows or the config of the caller, and one run never influences a different run.
- `clean` removes spaces around text values. `dedupe` keeps the first row of each `id`. `validate` rejects rows without a numeric amount (numbers in text are changed to float before that).

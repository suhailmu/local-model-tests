# Suite E: everyday C++ tasks (tasks2/)

Five single-shot tasks shaped like everyday requests, harder than tasks/ (which every top model aced).
Same format and harness as tasks/ (see TASK_FORMAT.md): run with `--tasks-dir tasks2`.

| Task | Everyday request |
|---|---|
| e1-stock-holds | Add a feature (stock holds) to an existing program without changing anything it already prints |
| e2-invoice-bugs | Fix an invoicer from Finance's bug report (three bugs, none pointed at by line) |
| e3-bank-csv | Totals from a messy Excel-style bank export (quotes, line breaks in fields, BOM, CR LF, column order) |
| e4-library-fines | Turn a librarian's email of interacting rules into a fines report |
| e5-speed-up-dedupe | Make a slow de-duplicator fast without changing its output |

Each task has a Python oracle (dev/model.py) independent of the C++ reference, a case builder
(dev/make_cases.py), a list of plausible wrong readings or partial fixes (dev/model.py VARIANTS, matrix in
dev/variant_matrix.txt), a wrong C++ solution in naive/, and a fairness audit (NOTES.md).

Dev tools (never sent to a model):
- `tools/variant_matrix.py <task_dir> [--skip-generated]`: which hidden groups each wrong reading fails.
- `tools/try_variants.py <task_dir> <input>`: one input through the oracle and every variant.
- `tools/check_samples.py`: each prompt shows exactly the sample case's input and output.
- `tools/crosscheck_e5.py`: e5's old program, oracle and fast reference agree.
- `python3 -I harness/run.py --tasks-dir tasks2 --check-tasks`: references pass, naive solutions fail.
- `tools/run_capped.py [max_repeat]`: paid generation one (repeat, task) at a time under a real spend cap.
- `tools/everyday_table.py [run_id]`: per-arm tables, integrity checks and failed groups (EVERYDAY.md).
- `tools/match_variants.py <task_dir> <binary> [group ...]`: which listed wrong readings a failing answer matches.

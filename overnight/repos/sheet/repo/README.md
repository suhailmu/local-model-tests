# sheet
`Sheet.set(cell, text)` stores the text of a cell, `Sheet.get(cell)` returns its value, `Sheet.text(cell)` returns its text ("" if empty). Cells are `A1` to `ZZ9999`, in upper case. Setting "" empties a cell.

- A text that starts with `=` is a formula. A text that is a number (`12`, `-3.5`) is a number. Any other text is text. An empty cell has the value `None`.
- Formulas have numbers, cells, `+ - * /`, a minus sign in front, and parentheses. Spaces are permitted between all parts. An empty cell counts as 0 in arithmetic. Numbers are Python numbers: `=4/2` is `2.0`.

## To do
**Absolute references.** `$A$1`, `$A1` and `A$1` mean the cell A1. The `$` is important only for `copy`.

**Comparisons.** `< <= > >= = <>` compare two numbers and give 1 or 0. They bind less strongly than `+` and `-`. There is at most one comparison in an expression without parentheses.

**Functions.** `SUM`, `MIN`, `MAX`, `COUNT` take one or more arguments, separated by commas. An argument is an expression or a range (`A1:B3`, the corners in any order). In a range, empty cells and text are ignored. `COUNT` gives the number of numbers. `SUM` of nothing is 0; `MIN` and `MAX` of nothing are 0. `IF(condition, a, b)` calculates only the part that it needs; 0 is false, every other number is true. A range in any other place (also in `IF`) is a `#PARSE!` error. Function names can be in lower case.

**Errors.** `get` never raises an exception for a formula. It returns one of these texts:
- `#PARSE!` the formula is not correct.
- `#NAME?` unknown function (if the rest of the formula is correct).
- `#REF!` the formula contains `#REF!` (see below) and it is needed for the calculation.
- `#VALUE!` a cell with text is used as a number (not in a range).
- `#DIV/0!` division by 0.
- `#CYCLE!` the calculation of the cell needs the cell itself.

If a part of a calculation has an error, the result is that error. If more than one part has an error, the first one from left to right counts. A cell in a range that has an error gives that error; the order in a range is row by row.

**Large sheets.** A chain of 5,000 cells that each use the cell before must work, and also 200 cells that each use the two cells before (`=A1+A2`, `=A2+A3`, ...). `get` must always show the current state after any `set`.

**`insert_row(n)`** moves row n and all rows below it down by one. **`delete_row(n)`** removes row n and moves the rows below it up by one. All formulas change so that they refer to the same cells as before:
- A reference to a deleted cell becomes `#REF!` in the formula text.
- A range grows if the new row is inside it (after its first row, up to and including its last row's old position), and shrinks if one of its rows is deleted. If all of its rows are deleted, the whole range becomes `#REF!`.
- `$` signs stay, and they do not stop the change. All other parts of the text (spaces, upper and lower case, order of corners) stay exactly as they were. Texts that are not formulas do not change.

**`copy(source, target)`** copies the text of a cell. In a formula, each part of a reference without `$` moves by the distance between the two cells; parts with `$` stay. This is also so for the two corners of a range. A reference that would leave the sheet (`A1` to `ZZ9999`) becomes `#REF!`; for a range, the whole range becomes `#REF!`.

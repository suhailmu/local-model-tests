# Protocol
A visit is a dict: `{"no": 1, "target": date, "first": date, "last": date}`. `first` and `last` are the first and last permitted day.

## Version 1 (enrolled before 2026-07-01)
Visits 1 to 4 have their target 28, 56, 84 and 112 days after enrollment. The window is 3 days before and 3 days after the target.

## Version 2 (enrolled on or after 2026-07-01)
- Visits 1 to 5 have their target 14, 28, 56, 84 and 126 days after enrollment.
- The window is 2 days before and 2 days after the target for visits 1 and 2, and 7 days before and 7 days after for the other visits.
- If the target is on a Saturday or a Sunday, the target moves to the next Monday. The window is calculated from the moved target.
- `last` of the final visit is never later than 130 days after enrollment.

## late_visits(enrolled, done, today)
`done` is a dict from the visit number to the date on which it took place. Return the numbers of the visits, in order, that took place after `last`, or that have not taken place although `today` is later than `last`. A visit that took place before `first` is not late. The function works for both versions.

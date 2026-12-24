# cron
`next_runs(expr, tz, after, n)` returns a list with the next `n` run times of a job. `tz` is a name such as "Europe/Paris". `after` is a datetime with a time zone (any zone). Every result is a datetime in the zone `tz` (use `zoneinfo.ZoneInfo`), is strictly later than `after`, and the list is in time order.

## Expression
Five fields, separated by spaces: minute (0-59), hour (0-23), day of month (1-31), month (1-12), day of week (0-7; 0 and 7 are both Sunday).
- A field is a list of parts separated by commas. A part is `*`, a value, or a range `a-b`. `*` and a range can have a step: `*/15`, `10-40/5`. A single value cannot have a step.
- Months can be `JAN` to `DEC`, days of the week `SUN` to `SAT` (SUN is 0), in upper or lower case, also in ranges (`MON-FRI`).
- In the day of month, a part can be `L`: the last day of the month.
- If the day of month and the day of week are **both** restricted (the field does not start with `*`), a day matches when **one or the other** matches. If not, both fields must match.
- Anything else raises `ValueError`: a wrong number of fields, a value outside the limits, a range that ends before it starts, a step of 0, an empty part, an unknown name.

## Clock changes
- The fields describe local wall-clock time in `tz`.
- If the clock goes back, a wall-clock time can occur twice. The job runs only at the first occurrence (`fold=0`).
- If the clock goes forward, some wall-clock times do not exist. If one or more matching times fall in such a gap, the job runs **one time** at the first minute after the gap. If that minute matches the expression too, there is still only one run.

## Limits
- If there is no run in the 10 years after `after` (for example 30 February), raise `ValueError`.
- A call must finish in much less than a second, also for rare dates such as 29 February.

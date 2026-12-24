# a1-stuck-payments: fairness audit

The model gets an informal email (prompt.md) with a sample log and its expected output. Every
rule below is stated in the email or shown in the sample; the hidden cases only vary the inputs.
Quotes are from prompt.md.

The correct reading, in one place:
- A payment is listed if it has a CREATE line without `env=sandbox`, at least one SEND line, no
  BANK answer (any result) to any of its tries that arrived 0 to 15:00 minutes (inclusive) after
  that try's SEND, and its latest SEND is 15:00 minutes or more before "now".
- BANK times are UTC; our times are UTC-5. Compare everything on one clock.
- "Now" is the newest timestamp on any complete line (date, time, space, upper-case word),
  converted to our time.
- Output: `id merchant dollars.cents tries`, ordered by first SEND time, then by id; nothing if none.

Generated cases never contain: a BANK answer that precedes its SEND, a BANK answer for a try that
was never sent, a SEND without an earlier CREATE, a truncated line with a complete timestamp,
duplicate SEND lines, or ids of other lengths. These would be undefined by the email.

## Groups

### sample (weight 1)
The sample from prompt.md, verbatim. Exercises every rule once: retries (P2003), sandbox (P2002),
DECLINED counts (P2004), a duplicate answer (P2005), a late answer (P2006: 20:19 after the send),
grace (P2007: 9:49 before now), junk lines.

### retries (weight 1)
- Trap: the answer that clears a payment is to an earlier try, arriving after a later try was sent
  (P3201); or to the 2nd/3rd try only (P3202, P3301). Tries are counted per payment (4 tries, P3102).
- Naive readings caught: only the latest try counts (`latest-try-only`); only try 1 counts.
- Derivable from: "If the bank answered any of the tries, the payment is fine." and "how many tries
  we made (the number of SEND lines for it)".
- Competing interpretations considered: (a) an answer to try 1 that arrives after try 2 went out
  is stale. Ruled out by "answered any of the tries" plus the 15-minute rule, which is per try
  ("15 minutes after we sent that try"). (b) tries = highest try number. Same value in every case
  (no gaps), and the email says "the number of SEND lines".

### heard-back (weight 1)
- Trap: DECLINED, ERROR and REFERRED answers clear a payment; CREATE-only payments are never listed;
  an empty output when nothing is stuck.
- Naive readings caught: only APPROVED counts (`approved-only`); anything without an answer is
  stuck, including never-sent payments.
- Derivable from: "Any answer from the bank counts as hearing back: approved, declined, error,
  whatever." "If we never sent a payment to the bank at all, it isn't stuck." "If nothing is
  stuck, print nothing at all."
- Competing interpretations considered: (a) REFERRED is not an answer. Ruled out by "whatever".

### sandbox (weight 1)
- Trap: `env=sandbox` is only on the CREATE line, so it must be carried to the payment by id; the
  merchant M117 is sandbox in the sample but has live payments in a hidden case (P3702), and M820
  has both (P3901 live, P3902 sandbox).
- Naive readings caught: checking each SEND line for the marker (`sandbox-on-line`); learning
  "M117 is a test merchant" from the sample.
- Derivable from: "You can tell them by env=sandbox on the payment's CREATE line. It's only ever on
  that line, not on the SEND or BANK lines."
- Competing interpretations considered: (a) test merchants are identified by merchant id. Ruled out:
  the email names the marker, and says it is on the payment's CREATE line.

### timezone (weight 1)
- Trap: BANK times are 5 hours ahead; the conversion crosses a day (P4001, P4301) and a year
  (P4101/P4102) boundary; the newest line is a BANK line, so "now" must be converted too (P4202 is
  10:59 old, not 5h10m).
- Naive readings caught: raw comparison of the two clocks (`raw-bank-times` fails almost everything);
  comparing times of day without dates; taking "now" only from our own lines (`now-ours-only`).
- Derivable from: "subtract 5 hours from a bank time to get our time" with two worked examples, one
  crossing midnight; "'Now' is the newest time on any complete line, converted to our time ...
  BANK lines all count".
- Competing interpretations considered: (a) UTC-5 means add 5 hours. Ruled out by the explicit
  "subtract 5 hours" and examples. (b) "now" is the time of the last line. Same value in every
  case (lines are in time order), and the email says "newest".

### late-reply (weight 1)
- Trap: an answer at exactly 15:00 counts (P4401), at 15:01 it does not (P4402); a late answer to
  try 1 does not clear a payment, an in-time answer to try 2 does (P4501); a late answer to an old
  try leaves the payment stuck (P4601) or pending (P4602, latest try 9:59 old).
- Naive readings caught: any answer clears the payment (`no-window`); window measured from the
  first try or the latest try instead of the answered try.
- Derivable from: "If the bank's answer to a try shows up more than 15 minutes after we sent that
  try, we'd already given up on it, so that answer doesn't count. An answer at exactly 15 minutes
  still counts."
- Competing interpretations considered: (a) the window is exclusive. Ruled out by "exactly 15
  minutes still counts". (b) a late answer to try 1 that lands within 15 minutes of try 2 counts
  for try 2. Ruled out: answers name their try ("the bank's answer to a try") and the window is
  from "that try".

### grace (weight 1)
- Trap: exactly 15:00 since the latest try is listed (P4701), 14:59 is not (P4702); an old first
  try does not matter if the latest try is recent (P4801); "now" can come from a CREATE line
  (P4901/P4902) or a heartbeat.
- Naive readings caught: no grace at all (`no-grace`); grace measured from the first try.
- Derivable from: "If the latest try of a payment went out less than 15 minutes before now ...
  leave that payment off the list for now. If it went out exactly 15 minutes or more before now,
  it can go on the list."
- Competing interpretations considered: (a) "now" is the machine's clock. Ruled out by "'Now' is
  the newest time on any complete line". (b) "now" ignores heartbeats or CREATE lines. Ruled out
  by the definition of a complete line.

### noise (weight 1)
- Trap: restart banners, a log-rotation line, a WARN line, Java stack-trace lines (one indented with
  a tab), blank lines, lines truncated inside the timestamp (ours and the bank's), triplicated
  answers, a BANK answer for a payment not in the log (P4999), and NOTIFY lines for a stuck payment.
- Naive readings caught: a NOTIFY line naming the payment counts as an answer (`notify-counts`);
  crashing or misparsing on junk.
- Derivable from: "Skip anything that isn't one of the CREATE, SEND or BANK lines described below."
  and the sample, which has a truncated line, a banner, a NOTIFY line and a duplicate answer.
- Competing interpretations considered: (a) a BANK answer for an unknown payment should be
  reported. Nothing asks for that; stuck needs "we sent it to the bank".

### order-format (weight 1)
- Trap: order is by first send, which differs from CREATE order and id order (P6001 retried later
  but first sent earliest); ties in the same second go by id; order across midnight; amounts 5,
  7, 120 and 100000 cents.
- Naive readings caught: sort by id (`order-by-id`), by CREATE time, by last send, or by time of day
  as a string; amounts printed as `0.5` or `1000`.
- Derivable from: "oldest first, going by when we first sent it to the bank (if two first went out
  in the same second, order them by payment id)" and "1999 is 19.99 and 5 is 0.05".

### combined (weight 2)
Three generated realistic logs (188 to 314 lines; 11, 17 and 13 stuck payments; one crosses
midnight). Seeds 11, 12 and 13 in tools/build_cases.py. Expected outputs come from the Python
oracle and are matched by the C++ reference and by an independent Haskell cross-check
(tools/crosscheck_solution.hs, not model-facing; the task itself is C++ only).

## Checks run

`python3 -I tools/build_cases.py .` rebuilds every case; it stops if the oracle disagrees with a
hand-checked expected output, or if prompt.md does not contain the sample and its output verbatim.
`python3 -I tools/verify.py . <build_dir>` compiles the C++ reference (and the Haskell cross-check),
runs every case, and runs each naive variant in naive/variants.py:

| naive variant | groups it fails |
|---|---|
| raw-bank-times | sample, retries, heard-back, timezone, late-reply, noise, combined |
| no-window | sample, timezone, late-reply, combined |
| approved-only | sample, heard-back, combined |
| sandbox-on-line | sample, sandbox, combined |
| no-grace | sample, timezone, late-reply, grace, combined |
| latest-try-only | retries, combined |
| order-by-id | order-format, combined |
| now-ours-only | timezone |
| notify-counts | noise, combined |
| literal (all of the above at once) | everything except retries and heard-back |

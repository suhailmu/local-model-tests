Write a Python class `PoliteClient` (standard library only) for a rate-limited API such as NCBI E-utilities.

`PoliteClient(fetch, clock, sleep, rate=3, max_retries=3)`:
- `fetch(url)` returns `(status: int, headers: dict, body: str)` or raises `OSError` for a network fault.
- `clock()` returns seconds as a float; `sleep(seconds)` waits. Use only these for time.

`get(url) -> str`:
- The starts of any two consecutive fetches, retries included and across separate get calls, must be at least 1/rate seconds apart. Do not wait before the very first fetch, and never call sleep with zero or a negative number.
- Status 200 returns the body.
- Status 429, any 5xx status, or an OSError is retried up to max_retries times. Before retry number k (k = 1, 2, 3...) wait 2**(k-1) seconds counted from the end of the failed fetch. If the response has a Retry-After header (any letter case) holding a number of seconds, wait that long instead when it is longer. Ignore a Retry-After value that is not a number.
- Any other status raises `ValueError` at once, without a retry.
- When the retries run out, raise `RuntimeError`.

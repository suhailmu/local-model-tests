# kv
`Store(path, clock)` is a key-value store in one append-only file. Keys and values are strings. `clock()` returns seconds.

- `put(key, value, ttl=None)`: with `ttl`, the key ends `ttl` seconds after now. At exactly the end time, the key is gone. A `put` without `ttl` removes an earlier end time.
- `get(key)` returns the value or `None`. `delete(key)`. `keys(prefix="")` returns a sorted list of the keys that are there now.
- `begin()` returns a transaction with `put`, `get`, `delete`, `commit` and `rollback`. The changes of a transaction become visible to others only at `commit`, all together. Inside the transaction, `get` shows its own changes. If the process stops before `commit` is complete, no change of that transaction may ever appear. More than one transaction can be open at the same time.
- `snapshot()` returns a read-only view (`get`, `keys`) of the store at that moment. It never changes: later writes, deletes, compaction and the passing of time have no effect on it.
- `compact()` rewrites the file with only the current data. What `get` and `keys` return now or later is the same as without `compact()`. Open transactions continue to work after it.
- When the store opens, it reads all complete records. A record at the end of the file that is not complete, or that has a wrong checksum, comes from a crash: it is ignored, and the store continues to work normally from there.

## File format (`log.py`)
Each record is a header of 8 bytes (length of the body, CRC-32 of the body, both big-endian) and a body in JSON (UTF-8). Records: `["put", tx, key, value, end]`, `["del", tx, key]`, `["commit", tx]`. `tx` is 0 for a write outside a transaction; such a record counts immediately. `end` is a time in seconds or null.

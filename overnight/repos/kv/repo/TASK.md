Users of this small storage engine sent these reports:

1. "After a power failure the store opened and looked correct. We continued to work for a day. At the next start, everything from that day was gone."
2. "Some sessions that should end after an hour are still there weeks later. It happens only on the servers where the nightly `compact()` runs."
3. "The process was killed in the middle of a money transfer. After the restart the balances were correct. Later that day another transfer was made, and after the next restart half of the old transfer appeared."
4. "We make a backup from a snapshot. Sometimes keys are missing that were there when the snapshot was made."
5. "Our colleague in Łódź cannot open a store that worked until yesterday."

Find the cause of each report and correct the program. The rules are in README.md. The file format must stay the same: files that are correct today must open after your change. Do not change the tests.

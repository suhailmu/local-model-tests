# Make the contact de-duplicator fast

Every night a job runs the program below over our CRM's contact export to merge duplicate contacts. Its output is right, and other jobs depend on exactly what it prints, but it has become far too slow: the export is now 200,000 lines and the program runs for hours.

Please make it fast. It must handle 200,000 lines in under 2 seconds (256 MB is plenty of memory; the test limit is 512 MB). Its output must stay exactly the same as the current program's, byte for byte, for every input: same contacts, same order, same fields, same counts.

## Input

One contact per line: name, email and phone, separated by tabs. Any field may be empty. Lines may end in CR LF. Up to 200,000 lines, each under 200 characters. All text is ASCII.

## Example

Input (fields separated by tabs):

```
Ana Smith	ana.smith@example.org	(555) 201-3344
Ben Okafor	ben.okafor@gmail.com	
Ana	ANA.SMITH@example.org	
B. Okafor	benokafor+shop@gmail.com	+1 555 778 9001
Chloe Nguyen		555.778.9001
Dev Patel	dev@acme.co	n/a
wrong line
Dev		555-201-3344
```

Current output (also tab-separated):

```
Ana Smith	ana.smith@example.org	(555) 201-3344	2
Chloe Nguyen	ben.okafor@gmail.com	+1 555 778 9001	2
Dev Patel	dev@acme.co	n/a	0
kept 3 merged 4 skipped 1
```

## What to do

Reply with the complete new program.

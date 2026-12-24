A colleague in payments operations sent the email below. Write the tool she is asking for.

The tool is a command-line program. It reads the whole log from standard input and writes its answer to standard output. Logs can be up to 200,000 lines.

---

**From:** Dana (Payments Ops)
**Subject:** need a stuck-payments checker

Hi,

We keep getting payments that just hang, and I'm tired of finding them by hand. Can you write me a little tool? I'll pipe our payment-service log into it and it should print the payments that are stuck.

Stuck means: we sent it to the bank and never heard back. Any answer from the bank counts as hearing back: approved, declined, error, whatever. We only care about silence. If we never sent a payment to the bank at all, it isn't stuck (that's a different problem, not this one).

Things you need to know about the log:

- When the bank doesn't answer, we retry. A retry has the same payment id with try=2, try=3 and so on. If the bank answered any of the tries, the payment is fine.
- Our side gives up on a try after 15 minutes. If the bank's answer to a try shows up more than 15 minutes after we sent that try, we'd already given up on it, so that answer doesn't count. An answer at exactly 15 minutes still counts.
- The times on our own lines are our server time. Our servers are pinned to UTC-5 all year round, no daylight saving. The BANK lines are copied straight from the bank's feed and their times are UTC (they're the ones with the T and the Z). So subtract 5 hours from a bank time to get our time: 2026-12-03T14:01:58Z is 2026-12-03 09:01:58 our time, and 2026-12-04T02:30:00Z is 2026-12-03 21:30:00 our time.
- The log is a snapshot; it stops whenever I grab it. "Now" is the newest time on any complete line, converted to our time. A complete line is one that starts with a full date and time (ours or the bank's) followed by a space and an upper-case word, so heartbeats, customer-email lines and BANK lines all count, but banners and half-written lines don't. If the latest try of a payment went out less than 15 minutes before now, the bank still has time to answer it, so leave that payment off the list for now. If it went out exactly 15 minutes or more before now, it can go on the list.
- Ignore our test merchants' payments. You can tell them by env=sandbox on the payment's CREATE line. It's only ever on that line, not on the SEND or BANK lines.
- The log has junk in it: restart banners, half-written lines from when the server crashed, the bank sending the same answer twice, and lines about other stuff (heartbeats, emails to customers). Skip anything that isn't one of the CREATE, SEND or BANK lines described below. The CREATE line for a payment always comes before its SEND lines.

The three kinds of line I care about look like this:

```
2026-12-03 09:01:12 CREATE pay=P2001 merchant=M310 amount=4599
2026-12-03 09:01:13 SEND pay=P2001 try=1
2026-12-03T14:01:58Z BANK pay=P2001 try=1 result=APPROVED
```

CREATE lines may end with ` env=sandbox`. Payment ids are always a P and four digits. Amounts are in cents.

What I want printed: one line per stuck payment, oldest first, going by when we first sent it to the bank (if two first went out in the same second, order them by payment id). On each line: the payment id, the merchant, the amount in dollars and cents (the log has cents, so 1999 is 19.99 and 5 is 0.05), and how many tries we made (the number of SEND lines for it), separated by single spaces. If nothing is stuck, print nothing at all.

Here's a chunk of a real log:

```
=== payment-service 4.2.1 started ===
2026-12-03 09:00:00 HEARTBEAT ok
2026-12-03 09:01:12 CREATE pay=P2001 merchant=M310 amount=4599
2026-12-03 09:01:13 SEND pay=P2001 try=1
2026-12-03T14:01:58Z BANK pay=P2001 try=1 result=APPROVED
2026-12-03 09:02:40 CREATE pay=P2002 merchant=M117 amount=1250 env=sandbox
2026-12-03 09:02:41 SEND pay=P2002 try=1
2026-12-03 09:03:05 CREATE pay=P2003 merchant=M310 amount=89900
2026-12-03 09:03:06 SEND pay=P2003 try=1
2026-12-03 09:04:30 CREATE pay=P2004 merchant=M455 amount=2000
2026-12-03 09:04:31 SEND pay=P2004 try=1
2026-12-03T14:05:10Z BANK pay=P2004 try=1 result=DECLINED
2026-12-03 09:05:20 NOTIFY pay=P2004 email=sent
2026-12-03 09:10:00 HEARTBEAT ok
2026-12-03 09:12:15 CREATE pay=P2005 merchant=M117 amount=500
2026-12-03 09:12:16 SEND pay=P2005 try=1
2026-12-03 09:18:06 SEND pay=P2003 try=2
2026-12-03 09:20:00 HEARTBEAT ok
2026-12-03 09:27:16 SEND pay=P2005 try=2
2026-12-03 09:30:00 HEARTBEAT ok
2026-12-03 09:31:40 CREATE pay=P2006 merchant=M455 amount=15075
2026-12-03 09:31:41 SEND pay=P2006 try=1
2026-12-03T14:33:30Z BANK pay=P2005 try=2 result=APPROVED
2026-12-03T14:33:30Z BANK pay=P2005 try=2 result=APPROVED
2026-12-03 09:40:00 HEARTBEAT ok
2026-12-03 09:41:2
=== payment-service 4.2.1 started ===
2026-12-03 09:45:10 CREATE pay=P2007 merchant=M310 amount=3300
2026-12-03 09:45:11 SEND pay=P2007 try=1
2026-12-03 09:50:00 HEARTBEAT ok
2026-12-03T14:52:00Z BANK pay=P2006 try=1 result=APPROVED
2026-12-03 09:55:00 HEARTBEAT ok
```

and what the tool should print for it:

```
P2003 M310 899.00 2
P2006 M455 150.75 1
```

Thanks!
Dana

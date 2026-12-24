# Alarming drops

A pressure sensor on a pipeline records one reading per hour. The readings are a[0], a[1], ..., a[n-1], where a[i] was taken at hour i.

Two readings i and j, with i earlier than j (i < j), form an *alarming pair* when the pressure fell by more than the number of hours between them, that is when

    a[i] - a[j] > j - i

Write a program that reads the readings and prints how many alarming pairs there are.

## Input

- Line 1: n, the number of readings (1 <= n <= 1,000,000).
- Line 2: the n integers a[0] ... a[n-1], separated by single spaces (-1,000,000,000 <= a[i] <= 1,000,000,000).

## Output

One line: the number of alarming pairs.

## Example 1

Input:

```
5
10 3 8 1 7
```

Output:

```
3
```

The alarming pairs are (0, 1), a fall of 7 in 1 hour; (0, 3), a fall of 9 in 3 hours; and (2, 3), a fall of 7 in 1 hour. (0, 2) is not alarming: a fall of 2 in 2 hours is not *more* than 2.

## Example 2

Input:

```
4
9 8 7 6
```

Output:

```
0
```

Each reading is exactly 1 lower per hour, so no fall is more than the hours between.

Your program will be tested on inputs up to the largest n, under the limits below.

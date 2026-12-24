import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest
from cron.schedule import next_runs

U = timezone.utc


def loc(expr, tz, after, n):
    r = next_runs(expr, tz, after, n)
    assert all(x.tzinfo is not None and x.utcoffset() == x.astimezone(ZoneInfo(tz)).utcoffset() for x in r)
    return [x.strftime("%Y-%m-%d %H:%M %z") for x in r]


def test_lists_ranges_steps():
    assert loc("10-40/15,50 8 1 * *", "UTC", datetime(2026, 1, 1, tzinfo=U), 4) == ["2026-01-01 08:10 +0000", "2026-01-01 08:25 +0000", "2026-01-01 08:40 +0000", "2026-01-01 08:50 +0000"]


def test_names_and_sunday():
    a = datetime(2026, 1, 1, tzinfo=U)
    assert loc("0 9 * feb Mon-fri", "UTC", a, 2) == ["2026-02-02 09:00 +0000", "2026-02-03 09:00 +0000"]
    assert loc("0 9 * * 7", "UTC", a, 2) == loc("0 9 * * SUN", "UTC", a, 2) == loc("0 9 * * 0", "UTC", a, 2) == ["2026-01-04 09:00 +0000", "2026-01-11 09:00 +0000"]
    assert loc("0 9 * * 6-7", "UTC", a, 2) == ["2026-01-03 09:00 +0000", "2026-01-04 09:00 +0000"]


def test_either_day_rule():
    assert loc("0 0 13 * FRI", "UTC", datetime(2026, 1, 1, tzinfo=U), 4) == ["2026-01-02 00:00 +0000", "2026-01-09 00:00 +0000", "2026-01-13 00:00 +0000", "2026-01-16 00:00 +0000"]


def test_star_step_is_not_restricted():
    assert loc("0 0 */10 * MON", "UTC", datetime(2026, 1, 1, tzinfo=U), 3) == ["2026-05-11 00:00 +0000", "2026-06-01 00:00 +0000", "2026-08-31 00:00 +0000"]


def test_last_day():
    assert loc("0 12 L * *", "UTC", datetime(2028, 1, 31, 12, 0, tzinfo=U), 3) == ["2028-02-29 12:00 +0000", "2028-03-31 12:00 +0000", "2028-04-30 12:00 +0000"]
    assert loc("0 12 15,L 2 *", "UTC", datetime(2026, 1, 31, tzinfo=U), 2) == ["2026-02-15 12:00 +0000", "2026-02-28 12:00 +0000"]


def test_other_zone_and_strictly_after():
    a = datetime(2026, 7, 1, 7, 0, tzinfo=U)
    assert loc("0 9 * * *", "Europe/Paris", a, 1) == ["2026-07-02 09:00 +0200"]
    assert loc("0 9 * * *", "Europe/Paris", datetime(2026, 7, 1, 6, 59, 59, tzinfo=U), 1) == ["2026-07-01 09:00 +0200"]
    assert loc("0 9 * * *", "Asia/Kolkata", a, 1) == ["2026-07-02 09:00 +0530"]


def test_clock_forward():
    a = datetime(2026, 3, 8, 5, 0, tzinfo=U)
    assert loc("30 2 * * *", "America/New_York", a, 2) == ["2026-03-08 03:00 -0400", "2026-03-09 02:30 -0400"]
    assert loc("*/20 2 * * *", "America/New_York", a, 2) == ["2026-03-08 03:00 -0400", "2026-03-09 02:00 -0400"]
    assert loc("*/30 2,3 * * *", "America/New_York", a, 3) == ["2026-03-08 03:00 -0400", "2026-03-08 03:30 -0400", "2026-03-09 02:00 -0400"]


def test_clock_back():
    a = datetime(2026, 11, 1, 4, 0, tzinfo=U)
    assert loc("30 1 * * *", "America/New_York", a, 2) == ["2026-11-01 01:30 -0400", "2026-11-02 01:30 -0500"]
    assert loc("*/30 * * * *", "America/New_York", datetime(2026, 11, 1, 5, 10, tzinfo=U), 3) == ["2026-11-01 01:30 -0400", "2026-11-01 02:00 -0500", "2026-11-01 02:30 -0500"]


def test_after_is_in_the_second_pass():
    assert loc("45 1 * * *", "America/New_York", datetime(2026, 11, 1, 6, 30, tzinfo=U), 1) == ["2026-11-02 01:45 -0500"]


def test_gap_at_midnight_and_half_hour():
    assert loc("0 0 * * *", "America/Santiago", datetime(2026, 9, 5, 12, 0, tzinfo=U), 2) == ["2026-09-06 01:00 -0300", "2026-09-07 00:00 -0300"]
    assert loc("15 2 * * *", "Australia/Lord_Howe", datetime(2026, 10, 3, 0, 0, tzinfo=U), 2) == ["2026-10-04 02:30 +1100", "2026-10-05 02:15 +1100"]


def test_rare_date_is_fast():
    t = time.time()
    assert loc("0 0 29 2 *", "UTC", datetime(2096, 3, 1, tzinfo=U), 1) == ["2104-02-29 00:00 +0000"]
    assert loc("59 23 29 FEB *", "Europe/Paris", datetime(2026, 3, 1, tzinfo=U), 2) == ["2028-02-29 23:59 +0100", "2032-02-29 23:59 +0100"]
    assert time.time() - t < 3


def test_no_run():
    t = time.time()
    with pytest.raises(ValueError):
        next_runs("0 0 30 2 *", "UTC", datetime(2026, 1, 1, tzinfo=U), 1)
    assert time.time() - t < 3


def test_errors():
    for e in ("* * * *", "* * * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 13 *", "* * * * 8", "30-10 * * * *", "*/0 * * * *", "5/10 * * * *", "1,,2 * * * *", "* * * FOO *", "* * * * L", "a * * * *", "-5 * * * *", "* * * MON *"):
        with pytest.raises(ValueError):
            next_runs(e, "UTC", datetime(2026, 1, 1, tzinfo=U), 1)

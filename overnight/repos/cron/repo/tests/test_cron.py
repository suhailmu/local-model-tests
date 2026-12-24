from datetime import datetime
from zoneinfo import ZoneInfo

from cron.schedule import next_runs

UTC = ZoneInfo("UTC")


def test_every_hour():
    r = next_runs("30 * * * *", "UTC", datetime(2026, 1, 1, 10, 30, tzinfo=UTC), 2)
    assert r == [datetime(2026, 1, 1, 11, 30, tzinfo=UTC), datetime(2026, 1, 1, 12, 30, tzinfo=UTC)]


def test_one_day_of_week():
    r = next_runs("0 9 * * 1", "UTC", datetime(2026, 1, 1, tzinfo=UTC), 1)
    assert r == [datetime(2026, 1, 5, 9, 0, tzinfo=UTC)]

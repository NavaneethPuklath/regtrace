"""Business-day arithmetic. A business day here is Monday to Friday, except Federal Reserve holidays."""
from datetime import date, timedelta
from functools import lru_cache


def _nth(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


@lru_cache(maxsize=None)
def holidays(year):
    last_monday_may = _nth(year, 6, 0, 1) - timedelta(days=7)
    days = {_nth(year, 1, 0, 3), _nth(year, 2, 0, 3), last_monday_may,
            _nth(year, 9, 0, 1), _nth(year, 10, 0, 2), _nth(year, 11, 3, 4)}
    for month, day in ((1, 1), (6, 19), (7, 4), (11, 11), (12, 25)):
        d = date(year, month, day)
        # A Sunday holiday moves to Monday. A Saturday holiday does not move.
        days.add(d + timedelta(days=1) if d.weekday() == 6 else d)
    return frozenset(days)


def is_business_day(d):
    return d.weekday() < 5 and d not in holidays(d.year)


@lru_cache(maxsize=None)
def add_business_days(d, n):
    """The nth business day after d. Day 1 is the first business day after d."""
    while n > 0:
        d += timedelta(days=1)
        n -= is_business_day(d)
    return d


@lru_cache(maxsize=None)
def business_date(d):
    """d itself, or the next business day if d is a weekend or holiday."""
    while not is_business_day(d):
        d += timedelta(days=1)
    return d

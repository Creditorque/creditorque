"""NYSE trading days, monthly decision times and the execution close.

Holidays follow the NYSE rules from 2000 on; one-off closures (2001-09-11..14, 2004-06-11,
2007-01-02, 2012-10-29/30, 2018-12-05, 2025-01-09) are listed explicitly.
"""

from __future__ import annotations

import warnings

import pandas as pd
from pandas.tseries.holiday import (
    AbstractHolidayCalendar,
    GoodFriday,
    Holiday,
    USLaborDay,
    USMartinLutherKingJr,
    USMemorialDay,
    USPresidentsDay,
    USThanksgivingDay,
    nearest_workday,
    sunday_to_monday,
)
from pandas.tseries.offsets import CustomBusinessDay

ET = "America/New_York"
SPECIAL_CLOSURES = pd.to_datetime(
    [
        "2001-09-11",
        "2001-09-12",
        "2001-09-13",
        "2001-09-14",
        "2004-06-11",
        "2007-01-02",
        "2012-10-29",
        "2012-10-30",
        "2018-12-05",
        "2025-01-09",
    ]
)


class NYSEHolidays(AbstractHolidayCalendar):
    rules = [
        # NYSE does not close for New Year's Day on Saturday (no Friday 31 Dec closure).
        Holiday("NewYear", month=1, day=1, observance=sunday_to_monday),
        USMartinLutherKingJr,
        USPresidentsDay,
        GoodFriday,
        USMemorialDay,
        Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
        Holiday("Independence", month=7, day=4, observance=nearest_workday),
        USLaborDay,
        USThanksgivingDay,
        Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]


def _holidays() -> pd.DatetimeIndex:
    hol = NYSEHolidays().holidays("1999-01-01", "2035-12-31")
    return hol.union(SPECIAL_CLOSURES)


TRADING_DAY = CustomBusinessDay(holidays=_holidays())


def trading_days(start, end) -> pd.DatetimeIndex:
    return pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end), freq=TRADING_DAY)


def decision_times(start, end) -> pd.DatetimeIndex:
    """Last trading day of each complete month in [start, end], 21:00 UTC (after the close).

    A month whose last trading day is after ``end`` is not over yet and is left out.
    """
    end = pd.Timestamp(end).tz_localize(None)
    days = trading_days(start, end + pd.offsets.MonthEnd(0)).to_series()
    last = days.groupby(days.dt.to_period("M")).max()
    last = last[last <= end.normalize()]
    return pd.DatetimeIndex(last.values).tz_localize("UTC") + pd.Timedelta(hours=21)


def closes_at(days) -> pd.DatetimeIndex:
    """16:00 ET on each of ``days`` (naive dates), in UTC."""
    d = pd.DatetimeIndex(pd.to_datetime(days)).normalize()
    return (d + pd.Timedelta(hours=16)).tz_localize(ET).tz_convert("UTC")


def close_at(day) -> pd.Timestamp:
    return closes_at([pd.Timestamp(day).tz_localize(None)])[0]


def next_trading_close(t: pd.Timestamp) -> pd.Timestamp:
    """Close of the first trading day strictly after the ET calendar date of ``t``."""
    day = pd.Timestamp(t).tz_convert(ET).tz_localize(None).normalize()
    return close_at(day + TRADING_DAY)


def next_business_morning(days) -> pd.DatetimeIndex:
    """09:00 ET on the trading day after each of ``days``, in UTC (FRED release lag)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", pd.errors.PerformanceWarning)
        d = pd.DatetimeIndex(pd.to_datetime(days)).normalize() + TRADING_DAY
    return (d + pd.Timedelta(hours=9)).tz_localize(ET).tz_convert("UTC")

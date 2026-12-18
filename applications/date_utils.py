"""Utilities for converting between the Jalali and Gregorian calendars."""
from datetime import date

_G_DAYS_IN_MONTH = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    if not 1 <= jm <= 12 or jd < 1:
        raise ValueError("تاریخ شمسی معتبر نیست.")
    if jd > jalali_month_length(jy, jm):
        raise ValueError("روز واردشده برای این ماه معتبر نیست.")

    jy += 1595
    days = (-355668 + 365 * jy + (jy // 33) * 8 + ((jy % 33 + 3) // 4)
            + jd + (jm - 1) * 31 - (jm // 7) * (jm - 7))
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    month_days = [31, 29 if _is_gregorian_leap(gy) else 28, 31, 30, 31, 30,
                  31, 31, 30, 31, 30, 31]
    gm = 1
    for length in month_days:
        if gd <= length:
            break
        gd -= length
        gm += 1
    return date(gy, gm, gd)


def gregorian_to_jalali(g_date: date) -> tuple[int, int, int]:
    gy, gm, gd = g_date.year, g_date.month, g_date.day
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100
            + (gy2 + 399) // 400 + gd + _G_DAYS_IN_MONTH[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def _is_gregorian_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def jalali_month_length(year: int, month: int) -> int:
    if 1 <= month <= 6:
        return 31
    if 7 <= month <= 11:
        return 30
    if month == 12:
        start = jalali_to_gregorian(year, 1, 1)
        next_start = jalali_to_gregorian(year + 1, 1, 1)
        return (next_start - start).days - 336
    raise ValueError("ماه شمسی معتبر نیست.")

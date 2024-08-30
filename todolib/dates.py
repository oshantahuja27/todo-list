import calendar
import re
from datetime import date, timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
REPEATS = ("daily", "weekly", "monthly")


def parse_day(text, today=None):
    today = today or date.today()
    text = text.strip().lower()
    if text == "today":
        return today
    if text in ("tomorrow", "tmr"):
        return today + timedelta(days=1)
    if text[:3] in DAYS and text in (text[:3], calendar.day_name[DAYS.index(text[:3])].lower()):
        # same weekday means next week
        gap = (DAYS.index(text[:3]) - today.weekday() - 1) % 7 + 1
        return today + timedelta(days=gap)
    match = re.fullmatch(r"\+?(\d{1,4})([dw])", text)
    if match:
        count = int(match[1]) * (7 if match[2] == "w" else 1)
        return today + timedelta(days=count)
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(f"cant read date {text}") from None


def next_due(day, repeat):
    if repeat == "daily":
        return day + timedelta(days=1)
    if repeat == "weekly":
        return day + timedelta(days=7)
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    # jan 31 goes to feb end
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def describe(day, today=None):
    gap = (day - (today or date.today())).days
    if gap == 0:
        return "today"
    if gap == 1:
        return "tomorrow"
    if gap == -1:
        return "yesterday"
    if gap < 0:
        return f"{-gap} days late"
    if gap < 7:
        return DAYS[day.weekday()]
    return day.isoformat()

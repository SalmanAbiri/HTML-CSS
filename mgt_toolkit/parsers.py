"""Parsers for values that come from Excel or template headers."""

import re
import pandas as pd

from .config import OP_ALIASES, MONTH_NAMES
from datetime import date, timedelta


def parse_op(name):
    key = re.sub(r"\s+", " ", str(name).strip().lower())
    if key in OP_ALIASES:
        return OP_ALIASES[key]
    for kw in sorted(OP_ALIASES, key=len, reverse=True):
        if kw in key:
            return OP_ALIASES[kw]
    raise ValueError(f"Unknown operation: {name!r}")


def parse_month(value):
    """Return 1-12, or None if value is empty/NaN."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return int(value)

    s = str(value).strip()
    if s == "" or s.lower() in ("nan", "none", "-"):
        return None

    # "February (2)" style
    m = re.search(r"\((\d{1,2})\)", s)
    if m:
        return int(m.group(1))

    # pure numeric
    if s.isdigit():
        return int(s)

    # month name (first 3-5 chars, handles "Apirl" typo)
    name = s.split()[0][:5].lower()
    if name in MONTH_NAMES:
        return MONTH_NAMES[name]

    raise ValueError(f"Cannot parse month: {value!r}")


def parse_day(value):
    """Return day int, or None if empty/NaN."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return int(value)

    s = str(value).strip()
    if s == "" or s.lower() in ("nan", "none", "-"):
        return None
    return int(s)


def parse_amount(value):
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if s in ("", "-", "nan", "None"):
        return None
    return float(s)


def parse_heat_units(value):
    """Return heat-units float, or None if empty/dash."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if s in ("", "-", "nan", "None"):
        return None
    return float(s)


def shift_date(month, day, lag_days, year=2001):
    """
    Shift a (month, day) by `lag_days`. Returns (new_month, new_day).

    Uses a fixed non-leap reference year (2001) so the shift is
    deterministic. Feb 28 + 5 days → Mar 5, etc.
    """
    if lag_days == 0:
        return month, day
    base = date(year, month, day)
    shifted = base + timedelta(days=lag_days)
    return shifted.month, shifted.day

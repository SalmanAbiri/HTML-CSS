"""Parsers for values that come from Excel or template headers."""

import re
import pandas as pd

from .config import OP_ALIASES, MONTH_NAMES


def parse_op(name):
    key = re.sub(r"\s+", " ", str(name).strip().lower())
    if key in OP_ALIASES:
        return OP_ALIASES[key]
    for kw in sorted(OP_ALIASES, key=len, reverse=True):
        if kw in key:
            return OP_ALIASES[kw]
    raise ValueError(f"Unknown operation: {name!r}")


def parse_month(value):
    if isinstance(value, (int, float)) and not pd.isna(value):
        return int(value)
    s = str(value).strip()
    m = re.search(r"\((\d{1,2})\)", s)
    if m:
        return int(m.group(1))
    if s.isdigit():
        return int(s)
    name = s.split()[0][:5].lower()
    if name in MONTH_NAMES:
        return MONTH_NAMES[name]
    raise ValueError(f"Cannot parse month: {value!r}")


def parse_day(value):
    if isinstance(value, (int, float)) and not pd.isna(value):
        return int(value)
    return int(str(value).strip())


def parse_amount(value):
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if s in ("", "-", "nan", "None"):
        return None
    return float(s)

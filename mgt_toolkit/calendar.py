"""calendar.py — Read crop operation calendars from Excel."""

import pandas as pd

from .parsers import parse_month, parse_day, parse_amount, parse_heat_units, parse_op
from .config import normalize_crop_name


def read_crop_calendars(xlsx_path, sheet_name="inoA"):
    df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
    df.columns = [
        str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns
    ]

    required = {"crop", "month", "day", "operation", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Sheet {sheet_name!r} missing columns: {missing}. "
            f"Found: {list(df.columns)}"
        )

    has_heat = "heat_units" in df.columns

    crops = {}
    for idx, r in df.iterrows():
        if pd.isna(r["crop"]) or str(r["crop"]).strip() == "":
            continue

        name = normalize_crop_name(r["crop"])

        heat = None
        if has_heat and not pd.isna(r.get("heat_units")):
            heat = parse_heat_units(r["heat_units"])

        month = parse_month(r["month"])
        day = parse_day(r["day"])

        row = {
            "crop": name,
            "operation": str(r["operation"]).strip(),
            "amount": parse_amount(r["amount"]),
            "source_row": idx,  # <-- keep the Excel row number
        }

        if heat is not None:
            row["heat_units"] = heat
            row["sort_key"] = (0, idx)
        elif month is not None:
            row["month"] = month
            row["day"] = day if day is not None else 1
            # tie-breaker: op code (irrig 2 < fert 3)
            code = parse_op(r["operation"])
            row["sort_key"] = (1, month * 100 + row["day"], code)
        else:
            continue

        crops.setdefault(name, []).append(row)

    for name in crops:
        crops[name].sort(key=lambda x: x["sort_key"])

    return crops

"""Load crop calendars from the Excel workbook."""

import pandas as pd

from .parsers import parse_month, parse_day, parse_amount


def read_crop_calendars(xlsx_path, sheet_name="inoA"):
    """Return {crop_name: [ {month, day, operation, amount}, ... ]}."""
    df = pd.read_excel(xlsx_path, sheet_name=sheet_name)
    df.columns = [str(c).strip().lower() for c in df.columns]

    required = {"crop", "month", "day", "operation", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Sheet {sheet_name!r} missing columns: {missing}. "
            f"Found: {list(df.columns)}"
        )

    crops = {}
    for _, r in df.iterrows():
        if pd.isna(r["crop"]) or str(r["crop"]).strip() == "":
            continue
        name = str(r["crop"]).strip().lower()
        crops.setdefault(name, []).append(
            {
                "crop": name,
                "month": parse_month(r["month"]),
                "day": parse_day(r["day"]),
                "operation": str(r["operation"]).strip(),
                "amount": parse_amount(r["amount"]),
            }
        )

    for name in crops:
        crops[name].sort(key=lambda x: (x["month"], x["day"]))

    return crops

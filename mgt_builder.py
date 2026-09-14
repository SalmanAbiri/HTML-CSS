# mgt_builder.py
"""
Convert a crop calendar Excel file into an ArcSWAT 2012.10_3.19 .mgt file.

Usage (defaults baked in — just press ▶ or run with no args):
    python mgt_builder.py
    python mgt_builder.py calendar_barl.xlsx template_BARL.mgt out.mgt \
        --crop-id 31 --phu 1237.24976 --cn2 81 --fert-id 4 --irr-no 3 --luse-name BARL
"""

import re
import argparse
from pathlib import Path
import pandas as pd

# ---------------------------------------------------------------
# Operation name → SWAT op code
# ---------------------------------------------------------------
OP_ALIASES = {
    "plant": 1,
    "planting": 1,
    "begin growing season": 1,
    "plant/being growing season": 1,
    "being growing season": 1,
    "irrigation": 2,
    "irrigate": 2,
    "irr": 2,
    "fertilizer": 3,
    "fertilizing application": 3,
    "fert": 3,
    "fertilizer application": 3,
    "pesticide": 4,
    "pest": 4,
    "harvest": 5,
    "harvest and kill": 5,
    "kill": 5,
    "tillage": 6,
    "till": 6,
    "grazing": 7,
}

MONTH_NAMES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def parse_op(name: str) -> int:
    key = str(name).strip().lower()
    if key in OP_ALIASES:
        return OP_ALIASES[key]
    for kw, code in OP_ALIASES.items():
        if kw in key:
            return code
    raise ValueError(f"Unknown operation: {name!r}")


def parse_month(value) -> int:
    """Accept '2', 'February (2)', 'Feb (2)', 'feb', 2."""
    # numeric already (Excel may have converted)
    if isinstance(value, (int, float)) and not pd.isna(value):
        return int(value)
    s = str(value).strip()
    # parentheses form: "February (2)"
    m = re.search(r"\((\d{1,2})\)", s)
    if m:
        return int(m.group(1))
    # pure numeric string
    if s.isdigit():
        return int(s)
    # month name
    name = s.split()[0][:3].lower()
    if name in MONTH_NAMES:
        return MONTH_NAMES[name]
    raise ValueError(f"Cannot parse month: {value!r}")


def parse_day(value) -> int:
    if isinstance(value, (int, float)) and not pd.isna(value):
        return int(value)
    return int(str(value).strip())


def parse_amount(value):
    """'-', '', None, NaN → None. Otherwise float."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if s in ("", "-", "nan", "None"):
        return None
    return float(s)


# ---------------------------------------------------------------
# Fixed-column formatters (matched to your BARL .mgt output)
# ---------------------------------------------------------------
def fmt_plant(month, day, crop_id, phu):
    return (
        f" {month:2d} {day:2d}           1 {crop_id:4d}"
        f"{phu:>20.5f}   0.00     0.00000 0.00   0.00  0.00"
    )


def fmt_fert(month, day, fert_id, rate, surface_frac=0.80):
    return (
        f" {month:2d} {day:2d}           3 {fert_id:4d}"
        f"{rate:>20.5f}   {surface_frac:.2f}"
    )


def fmt_irrig(month, day, irr_no, amount, irr_sq=0.0, irr_fr=0.8, irr_ef=0.0, flag=5):
    return (
        f" {month:2d} {day:2d}           2 {irr_no:>8d}"
        f"{amount:>16.5f}   {irr_sq:.2f}     {irr_fr:.5f} {irr_ef:.2f}"
        f"                        {flag}"
    )


def fmt_harvest(month, day, harv_id=0.0):
    return f" {month:2d} {day:2d}           5                  {harv_id:.5f}"


# ---------------------------------------------------------------
# Read Excel calendar
# ---------------------------------------------------------------
def read_calendar(xlsx_path):
    df = pd.read_excel(xlsx_path, sheet_name=0)
    df.columns = [str(c).strip().lower() for c in df.columns]

    required = {"crop", "month", "day", "operation", "amount"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Excel file is missing columns: {missing}. " f"Found: {list(df.columns)}"
        )

    rows = []
    for _, r in df.iterrows():
        # skip empty rows
        if pd.isna(r["crop"]) or str(r["crop"]).strip() == "":
            continue
        rows.append(
            {
                "crop": str(r["crop"]).strip(),
                "month": parse_month(r["month"]),
                "day": parse_day(r["day"]),
                "operation": str(r["operation"]).strip(),
                "amount": parse_amount(r["amount"]),
            }
        )

    rows.sort(key=lambda x: (x["month"], x["day"]))
    return rows


# ---------------------------------------------------------------
# Patch header (NROT, CN2, Luse)
# ---------------------------------------------------------------
def patch_header(header_lines, cfg, nrot):
    out = []
    for line in header_lines:
        if re.search(r"\|\s*NROT", line):
            out.append(f"{nrot:16d}    | NROT: number of years of rotation")
        elif "| CN2:" in line:
            out.append(f"{cfg['cn2']:16.2f}    | CN2: Initial SCS CN II value")
        else:
            out.append(line)
    if cfg.get("luse_name"):
        out[0] = re.sub(r"Luse:\S+", f"Luse:{cfg['luse_name']}", out[0])
    return out


def build_op_line(op_code, month, day, amount, cfg):
    """Dispatch one calendar row → one .mgt operation line."""
    if op_code == 1:  # plant
        return fmt_plant(month, day, cfg["crop_id"], cfg["phu"])
    if op_code == 2:  # irrigation
        amt = amount if amount is not None else 0.0
        return fmt_irrig(month, day, cfg["irr_no"], amt)
    if op_code == 3:  # fertilizer
        amt = amount if amount is not None else 0.0
        return fmt_fert(
            month, day, cfg["fert_id"], amt, cfg.get("fert_surface_frac", 0.80)
        )
    if op_code == 5:  # harvest
        return fmt_harvest(month, day)
    if op_code == 6:  # tillage
        till_id = int(amount) if amount is not None else 1
        return f"  {month:2d} {day:2d}           6 {till_id:4d}"
    raise ValueError(f"Unsupported op code {op_code}")


# ---------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------
def build_mgt(template_path, calendar_rows, cfg, out_path):
    template = Path(template_path).read_text().splitlines()

    nrot_idx = next(
        (i for i, l in enumerate(template) if re.search(r"\|\s*NROT", l)), None
    )
    if nrot_idx is None:
        raise RuntimeError("NROT line not found in template.")

    sched_idx = next(
        (i for i, l in enumerate(template) if "Operation Schedule:" in l), None
    )
    if sched_idx is None:
        raise RuntimeError("'Operation Schedule:' line not found.")

    header = template[: nrot_idx + 1]

    op_lines = []
    for r in calendar_rows:
        code = parse_op(r["operation"])
        op_lines.append(build_op_line(code, r["month"], r["day"], r["amount"], cfg))

    counter = 3 + len(op_lines) + 1

    header = patch_header(header, cfg, nrot=1)

    body = ["Operation Schedule:"] + op_lines + [f"{counter:18d}"]

    result = "\n".join(header + body)

    Path(out_path).write_text(result)
    print(f"[OK] wrote {out_path}  ({len(op_lines)} operations, counter={counter})")


# ---------------------------------------------------------------
# CLI — all args optional with defaults, so ▶ button works
# ---------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Convert crop calendar Excel -> ArcSWAT .mgt file"
    )

    ap.add_argument("calendar_xlsx", nargs="?", default="calendar_barl.xlsx")
    ap.add_argument("template_mgt", nargs="?", default="000050001.mgt")
    ap.add_argument("out_mgt", nargs="?", default="out_00000034.mgt")

    ap.add_argument("--crop-id", type=int, default=31)
    ap.add_argument("--phu", type=float, default=1237.24976)
    ap.add_argument("--cn2", type=float, default=81.0)
    ap.add_argument("--fert-id", type=int, default=4)
    ap.add_argument("--irr-no", type=int, default=3)
    ap.add_argument("--luse-name", default="BARL")
    ap.add_argument("--fert-surface-frac", type=float, default=0.80)

    args = ap.parse_args()

    cfg = {
        "crop_id": args.crop_id,
        "phu": args.phu,
        "cn2": args.cn2,
        "fert_id": args.fert_id,
        "irr_no": args.irr_no,
        "luse_name": args.luse_name,
        "fert_surface_frac": args.fert_surface_frac,
    }

    rows = read_calendar(args.calendar_xlsx)
    build_mgt(args.template_mgt, rows, cfg, args.out_mgt)


if __name__ == "__main__":
    main()

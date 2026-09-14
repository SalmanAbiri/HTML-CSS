# mgt_builder.py
"""
Read crop calendars from data.xlsx (sheet: inoA),
prompt for crop + soil type, compute CN2 from lookup,
and generate an ArcSWAT 2012 .mgt file by patching a template.

Usage:
    python mgt_builder.py                                  # fully interactive
    python mgt_builder.py --crop coffee --soil Be69-3c-3021
    python mgt_builder.py --list                           # show options
"""

import re
import argparse
from pathlib import Path

import pandas as pd

# =================================================================
# CN2 lookup:  (Luse code, Soil code) → CN2
# =================================================================
CN2_LOOKUP = {
    ("BARL", "Be69-3c-3021"): 81,
    ("BARL", "Ge34-3a-3064"): 81,
    ("COFF", "Be69-3c-3021"): 77,
    ("COFF", "Ge34-3a-3064"): 77,
    ("CRDY", "Be69-3c-3021"): 85,
    ("CRDY", "Ge34-3a-3064"): 85,
    ("CRWO", "Be69-3c-3021"): 78,
    ("CRWO", "Ge34-3a-3064"): 78,
    ("FODB", "Be69-3c-3021"): 77,
    ("FODB", "Ge34-3a-3064"): 77,
    ("ORAN", "Be69-3c-3021"): 77,
    ("ORAN", "Ge34-3a-3064"): 77,
    ("RICE", "Bk37-2-3c-3025"): 84,
    ("RICE", "Ge34-3a-3064"): 81,
    ("SOYB", "Bk37-2-3c-3025"): 89,
    ("SOYB", "Ge34-3a-3064"): 85,
    ("SWHT", "Be69-3c-3021"): 81,
    ("SWHT", "Ge34-3a-3064"): 81,
}


# =================================================================
# Crop calendars → Luse code mapping
# =================================================================
CROP_TO_LUSE = {
    "barley": "BARL",
    "coffee": "COFF",
    "orange": "ORAN",
    "rice": "RICE",
    "soybean": "SOYB",
    "spring wheat": "SWHT",
    "tea": "TEAS",  # not in lookup; user must supply --cn2
}


# =================================================================
# Crop-specific plant parameters (CROP_ID, PHU)
# =================================================================
CROP_PARAMS = {
    "barley": {"crop_id": 31, "phu": 1237.24976},
    "coffee": {"crop_id": 104, "phu": 1800.00000},
    "orange": {"crop_id": 109, "phu": 1800.00000},
    "rice": {"crop_id": 33, "phu": 1635.70020},  # verify vs crop.dat
    "soybean": {"crop_id": 33, "phu": 1635.70020},  # verify vs crop.dat
    "spring wheat": {"crop_id": 27, "phu": 1312.24976},
    "tea": {"crop_id": None, "phu": None},
}


# =================================================================
# Operation aliases → SWAT op code
# =================================================================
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
    "harvest and kill": 5,  # annual crops
    "kill": 5,
    "harvest only": 7,  # perennial crops
    "tillage": 6,
    "till": 6,
}

MONTH_NAMES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "apirl": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


# =================================================================
# Parsers
# =================================================================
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


# =================================================================
# Fixed-column formatters (byte-accurate to ArcSWAT 2012.10_3.19)
# =================================================================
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


def fmt_harvest_kill(month, day, harv_id=0.0):
    return f" {month:2d} {day:2d}           5                  {harv_id:.5f}"


def fmt_harvest_only(month, day, harv_id=0, hi=0.55, flag=0.0):
    return f" {month:2d} {day:2d}           7 {harv_id:>8d}" f"{hi:>16.5f}   {flag:.2f}"


def build_op_line(op_code, month, day, amount, cfg):
    if op_code == 1:
        return fmt_plant(month, day, cfg["crop_id"], cfg["phu"])
    if op_code == 2:
        amt = amount if amount is not None else 0.0
        return fmt_irrig(month, day, cfg["irr_no"], amt)
    if op_code == 3:
        return fmt_fert(month, day, cfg["fert_id"], 300.0, 0.80)
    if op_code == 5:
        return fmt_harvest_kill(month, day)
    if op_code == 6:
        till_id = int(amount) if amount is not None else 1
        return f" {month:2d} {day:2d}           6 {till_id:4d}"
    if op_code == 7:
        return fmt_harvest_only(month, day)
    raise ValueError(f"Unsupported op code {op_code}")


# =================================================================
# Excel reader
# =================================================================
def read_crop_calendars(xlsx_path, sheet_name="inoA"):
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


# =================================================================
# Template helpers
# =================================================================
def get_template_counter(template_lines):
    for line in reversed(template_lines):
        s = line.strip()
        if s.isdigit():
            return int(s)
    return 17


def patch_header(header_lines, cfg, nrot):
    """Update NROT, CN2, Luse. CN2 only if cfg provides one."""
    out = []
    for line in header_lines:
        if re.search(r"\|\s*NROT", line):
            out.append(f"{nrot:16d}    | NROT: number of years of rotation")
        elif "| CN2:" in line and cfg.get("cn2") is not None:
            out.append(f"{cfg['cn2']:16.2f}    | CN2: Initial SCS CN II value")
        else:
            out.append(line)
    if cfg.get("luse_name"):
        out[0] = re.sub(r"Luse:\S+", f"Luse:{cfg['luse_name']}", out[0])
    return out


# =================================================================
# Main builder
# =================================================================
def build_mgt(template_path, calendar_rows, cfg, out_path):
    template = Path(template_path).read_text().splitlines()

    nrot_idx = next(
        (i for i, l in enumerate(template) if re.search(r"\|\s*NROT", l)), None
    )
    if nrot_idx is None:
        raise RuntimeError("NROT line not found in template.")

    header = template[: nrot_idx + 1]

    op_lines = []
    for r in calendar_rows:
        code = parse_op(r["operation"])
        op_lines.append(build_op_line(code, r["month"], r["day"], r["amount"], cfg))

    counter = get_template_counter(template)
    header = patch_header(header, cfg, nrot=1)
    body = ["Operation Schedule:"] + op_lines + [f"{counter:18d}"]
    result = "\n".join(header + body)

    Path(out_path).write_text(result)

    cn2_msg = cfg["cn2"] if cfg["cn2"] is not None else "template"
    print(f"[OK] wrote {out_path}")
    print(
        f"     crop={cfg['luse_name']}  CN2={cn2_msg}  "
        f"operations={len(op_lines)}  counter={counter}"
    )


# =================================================================
# Interactive prompts
# =================================================================
def prompt_for_crop(crop_names):
    print("\nAvailable crops:")
    for i, name in enumerate(crop_names, start=1):
        print(f"  {i}. {name}")
    while True:
        c = input("\nWhich crop do you want to use? (number or name): ").strip().lower()
        if c.isdigit():
            idx = int(c) - 1
            if 0 <= idx < len(crop_names):
                return crop_names[idx]
        elif c in crop_names:
            return c
        print("Invalid choice, try again.")


def prompt_for_soil():
    soils = sorted({s for (_, s) in CN2_LOOKUP})
    print("\nAvailable soil types:")
    for i, name in enumerate(soils, start=1):
        print(f"  {i}. {name}")
    while True:
        c = input("\nWhich soil type? (number or exact name): ").strip()
        if c.isdigit():
            idx = int(c) - 1
            if 0 <= idx < len(soils):
                return soils[idx]
        elif c in soils:
            return c
        print("Invalid choice, try again.")


def lookup_cn2(luse_code, soil_code):
    """Return CN2 or None if combination not in table."""
    return CN2_LOOKUP.get((luse_code, soil_code))


# =================================================================
# CLI + main
# =================================================================
def main():
    ap = argparse.ArgumentParser(
        description="Generate ArcSWAT .mgt files from crop calendars + CN2 lookup."
    )

    ap.add_argument("--xlsx", default="data.xlsx")
    ap.add_argument("--sheet", default="inoA")
    ap.add_argument("--template", default="000050001.mgt")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--crop", default=None, help="Crop name (skip prompt)")
    ap.add_argument(
        "--soil", default=None, help="Soil code (skip prompt). E.g. Be69-3c-3021"
    )
    ap.add_argument("--crop-id", type=int, default=None)
    ap.add_argument("--phu", type=float, default=None)
    ap.add_argument(
        "--cn2", type=float, default=None, help="Override CN2 (bypasses lookup)"
    )
    ap.add_argument("--fert-id", type=int, default=4)
    ap.add_argument("--irr-no", type=int, default=3)
    ap.add_argument(
        "--list",
        action="store_true",
        help="List available crops/soils/CN2 combinations and exit",
    )

    args = ap.parse_args()

    # -------- --list mode --------
    if args.list:
        print("CN2 lookup table:")
        for (luse, soil), cn2 in sorted(CN2_LOOKUP.items()):
            print(f"  {luse:5s}  {soil:20s}  CN2 = {cn2}")
        print("\nCrop names in Excel sheet:", args.sheet)
        try:
            crops = read_crop_calendars(args.xlsx, args.sheet)
            for c in crops:
                print(f"  - {c}  (Luse code: {CROP_TO_LUSE.get(c, '??')})")
        except Exception as e:
            print(f"  (could not read: {e})")
        return

    # -------- read crop calendars --------
    crops = read_crop_calendars(args.xlsx, args.sheet)
    if not crops:
        raise SystemExit("No crops found in the Excel sheet.")

    # -------- crop selection --------
    if args.crop:
        crop_name = args.crop.strip().lower()
        if crop_name not in crops:
            raise SystemExit(
                f"Crop {crop_name!r} not in sheet. " f"Available: {list(crops)}"
            )
    else:
        crop_name = prompt_for_crop(list(crops))

    # -------- soil selection --------
    if args.soil:
        soil_code = args.soil.strip()
    else:
        soil_code = prompt_for_soil()

    rows = crops[crop_name]
    luse_code = CROP_TO_LUSE.get(crop_name, crop_name.upper()[:4])

    print(
        f"\nSelected crop : {crop_name}  (Luse {luse_code}, " f"{len(rows)} operations)"
    )
    print(f"Selected soil : {soil_code}")

    # -------- CN2 from lookup --------
    if args.cn2 is not None:
        cn2 = args.cn2
        print(f"CN2           : {cn2}  (manual override)")
    else:
        cn2 = lookup_cn2(luse_code, soil_code)
        if cn2 is not None:
            print(f"CN2           : {cn2}  (from lookup)")
        else:
            print(
                f"CN2           : NOT in lookup for "
                f"({luse_code}, {soil_code}) — will keep template value"
            )

    # -------- CROP_ID / PHU --------
    params = CROP_PARAMS.get(crop_name, {})
    crop_id = args.crop_id if args.crop_id is not None else params.get("crop_id")
    phu = args.phu if args.phu is not None else params.get("phu")

    if crop_id is None or phu is None:
        raise SystemExit(
            f"CROP_ID / PHU not known for {crop_name!r}.\n"
            f"Pass --crop-id and --phu, or add them to CROP_PARAMS."
        )

    cfg = {
        "crop_id": crop_id,
        "phu": phu,
        "cn2": cn2,
        "fert_id": args.fert_id,
        "irr_no": args.irr_no,
        "luse_name": luse_code,
    }

    # -------- output file --------
    out_path = Path(args.out_dir) / f"{crop_name.replace(' ', '_')}.mgt"
    build_mgt(args.template, rows, cfg, out_path)


if __name__ == "__main__":
    main()

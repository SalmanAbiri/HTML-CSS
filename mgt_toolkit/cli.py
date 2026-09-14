"""Interactive prompts + main() entry point."""

import argparse
from pathlib import Path

from .config import (
    CROPS,
    CN2_LOOKUP,
    HRU_LIST,
    DEFAULT_CROP,
    DEFAULT_SOIL,
    DEFAULT_SUBBASIN,
    DEFAULT_HRU_GLOBAL,
    DEFAULT_HRU_IN_SUB,
    DEFAULT_SLOPE,
    CROP_OVERRIDES,
)
from .calendar import read_crop_calendars
from .builder import build_mgt
from .hru import parse_hru_list, summarize_hru_list
from .batch import run_test_batch


# -------------------------------------------------------------
# Small helpers
# -------------------------------------------------------------
def get_available_crops(excel_crops):
    return sorted(set(CROPS.keys()) & set(excel_crops.keys()))


def lookup_cn2(luse_code, soil_code):
    return CN2_LOOKUP.get((luse_code, soil_code))


# -------------------------------------------------------------
# Interactive prompts
# -------------------------------------------------------------
def prompt_for_crop(crop_names, default=None):
    if default is not None and default not in crop_names:
        default = None
    print("\nAvailable crops (hardcoded + present in Excel):")
    for i, name in enumerate(crop_names, start=1):
        p = CROPS[name]
        info = f"Luse={p['luse']}"
        if p["crop_id"] is not None and p["phu"] is not None:
            info += f", CROP_ID={p['crop_id']}, PHU={p['phu']}"
        else:
            info += ", CROP_ID/PHU unknown"
        marker = "  [default]" if name == default else ""
        print(f"  {i}. {name:15s} ({info}){marker}")
    while True:
        prompt = (
            f"\nWhich crop do you want to use? [Enter = {default}]: "
            if default
            else "\nWhich crop do you want to use? (number or name): "
        )
        c = input(prompt).strip().lower()
        if c == "" and default:
            return default
        if c.isdigit():
            idx = int(c) - 1
            if 0 <= idx < len(crop_names):
                return crop_names[idx]
        elif c in crop_names:
            return c
        print("Invalid choice, try again.")


def prompt_for_soil(default=None):
    soils = sorted({s for (_, s) in CN2_LOOKUP})
    if default is not None and default not in soils:
        default = None
    print("\nAvailable soil types:")
    for i, name in enumerate(soils, start=1):
        marker = "  [default]" if name == default else ""
        print(f"  {i}. {name}{marker}")
    while True:
        prompt = (
            f"\nWhich soil type? [Enter = {default}]: "
            if default
            else "\nWhich soil type? (number or exact name): "
        )
        c = input(prompt).strip()
        if c == "" and default:
            return default
        if c.isdigit():
            idx = int(c) - 1
            if 0 <= idx < len(soils):
                return soils[idx]
        elif c in soils:
            return c
        print("Invalid choice, try again.")


def prompt_int(label, default):
    while True:
        c = input(f"{label} [Enter = {default}]: ").strip()
        if c == "":
            return default
        try:
            return int(c)
        except ValueError:
            print("Please enter an integer.")


def prompt_str(label, default):
    c = input(f"{label} [Enter = {default}]: ").strip()
    return c if c else default


# -------------------------------------------------------------
# main()
# -------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Generate ArcSWAT .mgt files from crop calendars + CN2 lookup."
    )
    ap.add_argument("--xlsx", default="data.xlsx")
    ap.add_argument("--sheet", default="inoA")
    ap.add_argument("--template", default="template_BARL.mgt")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--crop", default=None)
    ap.add_argument("--soil", default=None)
    ap.add_argument("--subbasin", type=int, default=None)
    ap.add_argument("--hru-global", type=int, default=None)
    ap.add_argument("--hru-in-sub", type=int, default=None)
    ap.add_argument("--slope", default=None)
    ap.add_argument("--crop-id", type=int, default=None)
    ap.add_argument("--phu", type=float, default=None)
    ap.add_argument("--cn2", type=float, default=None)
    ap.add_argument("--fert-id", type=int, default=4)
    ap.add_argument("--irr-no", type=int, default=3)
    ap.add_argument("--list", action="store_true")
    ap.add_argument(
        "--test",
        action="store_true",
        help="Batch: generate _test.mgt for every HRU in HRU_LIST",
    )
    args = ap.parse_args()

    # -------- --list --------
    if args.list:
        print("HARDCODED CROPS:")
        for name, p in sorted(CROPS.items()):
            print(
                f"  {name:15s}  Luse={p['luse']}  "
                f"CROP_ID={p['crop_id']}  PHU={p['phu']}"
            )
        print("\nCN2 lookup table:")
        for (luse, soil), cn2 in sorted(CN2_LOOKUP.items()):
            print(f"  {luse:5s}  {soil:20s}  CN2 = {cn2}")
        print("\nCrops in Excel sheet:", args.sheet)
        try:
            crops = read_crop_calendars(args.xlsx, args.sheet)
            for c in crops:
                print(f"  - {c}")
        except Exception as e:
            print(f"  (could not read: {e})")
        return

    # -------- --test (batch) --------
    if args.test:
        hrus = parse_hru_list(HRU_LIST)
        if not hrus:
            raise SystemExit("HRU_LIST is empty or could not be parsed.")
        summarize_hru_list(hrus)

        excel_crops = read_crop_calendars(args.xlsx, args.sheet)
        if not excel_crops:
            raise SystemExit("No crops found in Excel sheet.")

        run_test_batch(
            hrus,
            excel_crops,
            CN2_LOOKUP,
            template_path=args.template,
            out_dir=args.out_dir,
            fert_id=args.fert_id,
            irr_no=args.irr_no,
        )
        return

    # -------- single-run mode --------
    excel_crops = read_crop_calendars(args.xlsx, args.sheet)
    if not excel_crops:
        raise SystemExit("No crops found in the Excel sheet.")

    available = get_available_crops(excel_crops)
    if not available:
        raise SystemExit(
            "No crops common between the hardcoded CROPS table " "and the Excel sheet."
        )

    # crop
    if args.crop:
        crop_name = args.crop.strip().lower()
        if crop_name not in CROPS:
            raise SystemExit(
                f"Crop {crop_name!r} not in hardcoded CROPS. "
                f"Available: {list(CROPS)}"
            )
        if crop_name not in excel_crops:
            raise SystemExit(
                f"Crop {crop_name!r} not in Excel sheet. "
                f"Available: {list(excel_crops)}"
            )
    else:
        default_crop = DEFAULT_CROP if DEFAULT_CROP in available else None
        crop_name = prompt_for_crop(available, default=default_crop)

    # soil
    soil_code = (
        args.soil.strip() if args.soil else prompt_for_soil(default=DEFAULT_SOIL)
    )

    # subbasin / HRU / slope
    subbasin = (
        args.subbasin
        if args.subbasin is not None
        else prompt_int("Subbasin number", DEFAULT_SUBBASIN)
    )
    hru_global = (
        args.hru_global
        if args.hru_global is not None
        else prompt_int("Global HRU number (watershed-wide)", DEFAULT_HRU_GLOBAL)
    )
    hru_in_sub = (
        args.hru_in_sub
        if args.hru_in_sub is not None
        else prompt_int("HRU number (inside subbasin)", DEFAULT_HRU_IN_SUB)
    )
    slope = args.slope if args.slope else prompt_str("Slope class", DEFAULT_SLOPE)

    rows = excel_crops[crop_name]
    crop_info = CROPS[crop_name]
    luse_code = crop_info["luse"]

    print(
        f"\nSelected crop    : {crop_name}  (Luse {luse_code}, "
        f"{len(rows)} operations)"
    )
    print(f"Selected soil    : {soil_code}")
    print(f"Subbasin         : {subbasin}")
    print(f"Global HRU       : {hru_global}")
    print(f"HRU in subbasin  : {hru_in_sub}")
    print(f"Slope class      : {slope}")

    # CN2
    if args.cn2 is not None:
        cn2 = args.cn2
        print(f"CN2              : {cn2}  (manual override)")
    else:
        cn2 = lookup_cn2(luse_code, soil_code)
        if cn2 is not None:
            print(f"CN2              : {cn2}  (from lookup)")
        else:
            print(
                f"CN2              : NOT in lookup for "
                f"({luse_code}, {soil_code}) — keep template value"
            )

    crop_id = args.crop_id if args.crop_id is not None else crop_info["crop_id"]
    phu = args.phu if args.phu is not None else crop_info["phu"]

    if crop_id is None or phu is None:
        raise SystemExit(
            f"CROP_ID / PHU not known for {crop_name!r}.\n"
            f"Pass --crop-id and --phu, or add them to CROPS."
        )

    crop_overrides = CROP_OVERRIDES.get(crop_name, {})
    cfg = {
        "crop_id": crop_info["crop_id"],
        "phu": crop_info["phu"],
        "cn2": cn2,
        "fert_id": fert_id,
        "irr_no": irr_no,
        "luse_name": luse,
        "subbasin": h["subbasin"],
        "hru_global": h["hru_global"],
        "hru_in_sub": h["hru_in_sub"],
        "slope": h["slope"],
        "soil": h["soil"],
    }
    # merge per-crop overrides (e.g. orange uses fert_id=2, harvest_hi=0.85)
    cfg.update(CROP_OVERRIDES.get(crop_name, {}))

    out_name = f"{subbasin:05d}{hru_in_sub:04d}.mgt"
    out_path = Path(args.out_dir) / out_name
    build_mgt(args.template, rows, cfg, out_path)

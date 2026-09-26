"""
updater.py — In-place update of existing .mgt files based on JSON orders.

Unlike batch.py (which writes new *_test.mgt files), this module EDITS the
.mgt files in place. Use with caution — always pass dry_run=True first.

Public API:
    update_mgt_files(mgt_folder, orders, dry_run=False, backup=False)
"""

import json
import re
import shutil
from pathlib import Path

from .config import (
    CROPS,
    LUSE_TO_CROP,
    CN2_LOOKUP,
    CROP_OVERRIDES,
    CROP_HEADER_OVERRIDES,
    CROPS_WITHOUT_FERT,
    SUBBASIN_LAG,
)
from .calendar import read_crop_calendars
from .builder import build_mgt
from .hru import parse_hru_list
from .hru_editor import (
    compute_fractions,
    find_hru_file,
    find_sub_file,
    read_hru_fraction,
    read_hru_list_from_sub,
    read_sub_km,
    set_hru_fraction,
    set_luse,
    validate_subbasin_orders,
    validate_fraction_sums,
)


# -----------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------
def filename_from_order(o):
    return f"{o['subbasin']:05d}{o['hru_in_sub']:04d}.mgt"


def read_header(path):
    """Read only the first line of a .mgt file."""
    with open(path, "r") as f:
        return f.readline()


def header_matches(header_line, order):
    m = re.search(
        r"HRU:(\d+)\s+Subbasin:(\d+)\s+HRU:(\d+)\s+"
        r"Luse:(\S+)\s+Soil:\s*(\S+)\s+Slope:\s*(\S+)",
        header_line,
    )
    if not m:
        return False, None

    hru_global = int(m.group(1))
    subbasin = int(m.group(2))
    hru_in_sub = int(m.group(3))
    luse = m.group(4)
    soil = m.group(5)
    slope = m.group(6)

    ok = (
        hru_global == order["global_hru"]
        and subbasin == order["subbasin"]
        and hru_in_sub == order["hru_in_sub"]
    )
    return ok, {
        "luse": luse,
        "soil": soil,
        "slope": slope,
        "hru_global": hru_global,
        "subbasin": subbasin,
        "hru_in_sub": hru_in_sub,
    }


def validate_order(o):
    required = {"global_hru", "subbasin", "hru_in_sub", "new_crop", "new_hru_area"}
    missing = required - set(o.keys())
    if missing:
        raise ValueError(f"Order missing fields: {missing}")
    if o["new_crop"] not in CROPS:
        raise ValueError(
            f"new_crop {o['new_crop']!r} not in CROPS. " f"Available: {list(CROPS)}"
        )


# -----------------------------------------------------------------
# Core update function
# -----------------------------------------------------------------
def update_mgt_files(
    mgt_folder,
    orders,
    dry_run=False,
    backup=False,
    excel_path="data.xlsx",
    excel_sheet="inoA",
    fert_dat_path=None,
    verbose=True,
):
    """
    In-place update of .mgt files (and .hru headers) based on orders.

    Each order must contain:
        global_hru, subbasin, hru_in_sub, new_crop, new_hru_area
    Optional keys:
        new_soil, new_slope, new_cn2
        new_fert, new_fert_rate, new_fert_surface_frac

    Behavior:
        * For each subbasin present in `orders`, ALL its HRUs must appear.
        * Each HRU must have `new_hru_area`, and the sum per subbasin
          must equal SUB_KM (from the .sub file).
        * The .mgt file is regenerated from the Excel calendar.
        * The .hru file's header line (Luse) and HRU_FR line are updated.
        * Fractions are computed so that they sum to EXACTLY 1.0 at
          7-decimal precision (largest HRU absorbs the rounding drift).

    Returns
    -------
    dict with keys:
        updated, skipped, not_found (list), errors (list of tuples)
    """
    mgt_folder = Path(mgt_folder)
    if not mgt_folder.exists():
        raise FileNotFoundError(f"Folder not found: {mgt_folder}")

    # ---- validation: HRU list + area sum per subbasin ----
    ok, validation_errors = validate_subbasin_orders(mgt_folder, orders)
    if not ok:
        print()
        print("=" * 60)
        print("VALIDATION FAILED — aborting, no files were changed")
        for e in validation_errors:
            print(f"  - {e}")
        print("=" * 60)
        return {
            "updated": 0,
            "skipped": 0,
            "not_found": [],
            "errors": [("validation", e) for e in validation_errors],
        }

    # Load crop calendars once
    excel_crops = read_crop_calendars(excel_path, excel_sheet)

    # ---- PRE-COMPUTE FRACTIONS (exact sum = 1.0) ----
    # Group orders by subbasin and compute the fraction for every HRU.
    by_sub = {}
    for o in orders:
        by_sub.setdefault(o["subbasin"], []).append(o)
    fractions_to_write = {}  # {(subbasin, hru_in_sub): fraction}
    for sub, entries in by_sub.items():
        sub_km = read_sub_km(find_sub_file(mgt_folder, sub))
        areas = [(e["hru_in_sub"], e["new_hru_area"]) for e in entries]
        fracs = compute_fractions(areas, sub_km)
        for hru, frac in fracs.items():
            fractions_to_write[(sub, hru)] = frac

    if verbose:
        print(
            f"[PRE] computed fractions for "
            f"{len(fractions_to_write)} HRUs across "
            f"{len(by_sub)} subbasin(s)"
        )
        # quick spot check
        for sub in sorted(by_sub):
            total = sum(fractions_to_write[(sub, e["hru_in_sub"])] for e in by_sub[sub])
            total = round(total, 7)
        print(f"      subbasin {sub}: sum = {total:.7f}")

    result = {"updated": 0, "skipped": 0, "not_found": [], "errors": []}
    touched_subs = set()

    for o in orders:
        try:
            validate_order(o)
        except ValueError as e:
            result["errors"].append((o, str(e)))
            if verbose:
                print(f"[ERROR] invalid order: {e}")
            continue

        fname = filename_from_order(o)
        fpath = mgt_folder / fname

        # ---- locate the .mgt file ----
        if not fpath.exists():
            found = None
            for candidate in mgt_folder.glob("*.mgt"):
                hdr = read_header(candidate)
                ok, _ = header_matches(hdr, o)
                if ok:
                    found = candidate
                    break
            if found is None:
                result["not_found"].append(o)
                if verbose:
                    print(
                        f"[NOT FOUND] {fname} "
                        f"(HRU {o['global_hru']} / Sub {o['subbasin']} / "
                        f"HRU-in-sub {o['hru_in_sub']})"
                    )
                continue
            fpath = found

        # ---- verify header matches ----
        hdr = read_header(fpath)
        ok, info = header_matches(hdr, o)
        if not ok:
            result["errors"].append((o, f"header mismatch in {fpath.name}: {info}"))
            if verbose:
                print(
                    f"[MISMATCH] {fpath.name}: header says "
                    f"HRU {info['hru_global']}/Sub {info['subbasin']}/"
                    f"HRU-in-sub {info['hru_in_sub']}, "
                    f"order says HRU {o['global_hru']}/Sub {o['subbasin']}/"
                    f"HRU-in-sub {o['hru_in_sub']}"
                )
            continue

        # ---- crop ----
        crop_name = o["new_crop"]
        crop_info = CROPS[crop_name]
        luse_code = crop_info["luse"]

        if crop_name not in excel_crops:
            result["errors"].append((o, f"no calendar for {crop_name!r} in Excel"))
            if verbose:
                print(f"[NO CALENDAR] {crop_name!r} not in {excel_path}")
            continue

        # ---- soil / slope ----
        soil = o.get("new_soil") or info.get("soil")
        slope = o.get("new_slope") or info.get("slope")

        # ---- CN2 ----
        if "new_cn2" in o:
            cn2 = o["new_cn2"]
        else:
            cn2 = CN2_LOOKUP.get((luse_code, soil))
            if cn2 is None and not dry_run:
                print(
                    f"  [WARN] no CN2 for ({luse_code}, {soil}); "
                    f"keeping template CN2"
                )

        # ---- fertilizer ----
        if fert_dat_path is None:
            candidate = Path(mgt_folder) / "fert.dat"
            if candidate.exists():
                fert_dat_path = candidate

        crop_gets_fert = crop_name not in CROPS_WITHOUT_FERT

        if not crop_gets_fert:
            if "new_fert" in o and verbose:
                print(
                    f"  [WARN] {fpath.name}: crop {crop_name!r} does not "
                    f"receive fertilizer; ignoring 'new_fert'."
                )
            fert_id = None
            fert_rate = None
            fert_surface_frac = None
        else:
            if "new_fert" in o:
                from .fert_db import resolve_fert

                fert_id = resolve_fert(o["new_fert"], fert_dat_path=fert_dat_path)
            elif "new_fert_id" in o:
                fert_id = int(o["new_fert_id"])
            else:
                fert_id = 4  # default UREA

            fert_rate = o.get("new_fert_rate")
            fert_surface_frac = o.get("new_fert_surface_frac", 0.80)

        # ---- subbasin lag ----
        lag = SUBBASIN_LAG.get(o["subbasin"], 0)

        # ---- assemble cfg ----
        cfg = {
            "crop_id": crop_info["crop_id"],
            "phu": crop_info["phu"],
            "cn2": cn2,
            "fert_id": fert_id,
            "fert_rate": fert_rate,
            "fert_surface_frac": fert_surface_frac,
            "irr_no": 3,
            "luse_name": luse_code,
            "subbasin": o["subbasin"],
            "hru_global": o["global_hru"],
            "hru_in_sub": o["hru_in_sub"],
            "slope": slope,
            "soil": soil,
            "crop_gets_fert": crop_gets_fert,
        }
        cfg.update(CROP_OVERRIDES.get(crop_name, {}))
        cfg["header_overrides"] = CROP_HEADER_OVERRIDES.get(crop_name, {})

        # ---- pre-computed fraction for this HRU ----
        fraction = fractions_to_write[(o["subbasin"], o["hru_in_sub"])]

        # ---- dry run ----
        if dry_run:
            if verbose:
                extras = []
                if crop_gets_fert and fert_id is not None:
                    extras.append(f"fert={o.get('new_fert', fert_id)}")
                    extras.append(f"rate={fert_rate}")
                extras.append(f"area={o['new_hru_area']} km²")
                extras.append(f"HRU_FR={fraction:.7f}")
                suffix = "  [" + ", ".join(extras) + "]"

                print(
                    f"[DRY RUN] {fpath.name}: would change "
                    f"Luse:{info['luse']} → {luse_code}, "
                    f"CN2 → {cn2}, crop_id → {crop_info['crop_id']}{suffix}"
                )
            result["updated"] += 1
            touched_subs.add(o["subbasin"])
            continue

        # ---- backup ----
        if backup:
            shutil.copy2(fpath, fpath.with_suffix(".mgt.bak"))

        # ---- rebuild .mgt ----
        try:
            tmp = fpath.with_suffix(".mgt.tmp")
            build_mgt(
                template_path=fpath,
                calendar_rows=excel_crops[crop_name],
                cfg=cfg,
                out_path=tmp,
                verbose=False,
            )
            tmp.replace(fpath)
            result["updated"] += 1
            touched_subs.add(o["subbasin"])
            if verbose:
                print(
                    f"[OK] {fpath.name}: "
                    f"Luse:{info['luse']} → {luse_code}, "
                    f"CN2 → {cn2}"
                )
        except Exception as e:
            result["errors"].append((o, f"{type(e).__name__}: {e}"))
            if verbose:
                print(f"[FAIL] {fpath.name}: {e}")
            continue

        # ---- update .hru ----
        try:
            hru_path = find_hru_file(mgt_folder, o["subbasin"], o["hru_in_sub"])
            set_luse(hru_path, luse_code, backup=backup)
            set_hru_fraction(hru_path, fraction, backup=backup)
            if verbose:
                print(
                    f"[HRU] {hru_path.name}: "
                    f"Luse → {luse_code}, "
                    f"HRU_FR = {fraction:.7f}"
                )
        except Exception as e:
            result["errors"].append((o, f"HRU edit failed: {e}"))
            if verbose:
                print(f"[HRU-FAIL] {e}")

    # ---- post-run: verify fraction sums with EXACT equality ----
    if not dry_run:
        for sub in sorted(touched_subs):
            sub_path = find_sub_file(mgt_folder, sub)
            files = read_hru_list_from_sub(sub_path)
            total = 0.0
            for fname in files:
                total += read_hru_fraction(mgt_folder / fname)
            total = round(total, 7)
            if total != 1.0:
                print()
                print("=" * 60)
                print(f"[FAIL] Subbasin {sub}: fraction sum = {total}")
                print("      (should be exactly 1.0000000)")
                print("=" * 60)

    # ---- summary ----
    if verbose:
        print()
        print("=" * 60)
        print(f"UPDATE SUMMARY")
        print(f"  updated:      {result['updated']}")
        print(f"  skipped:      {result['skipped']}")
        print(f"  not found:    {len(result['not_found'])}")
        print(f"  errors:       {len(result['errors'])}")
        if dry_run:
            print(f"  (dry run — nothing was written)")
        print("=" * 60)

    return result


# -----------------------------------------------------------------
# JSON convenience
# -----------------------------------------------------------------
def update_from_json(json_path, dry_run=False, backup=False, verbose=True):
    """
    Read a JSON order file and run update_mgt_files().

    All relative paths inside the JSON are resolved relative to the
    JSON file's own directory, NOT the current working directory.
    """
    json_path = Path(json_path).resolve()
    json_dir = json_path.parent

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    mgt_folder = Path(data["mgt_folder"])
    if not mgt_folder.is_absolute():
        mgt_folder = (json_dir / mgt_folder).resolve()

    excel_path = Path(data.get("excel_path", "data.xlsx"))
    if not excel_path.is_absolute():
        excel_path = (json_dir / excel_path).resolve()

    fert_dat_path = data.get("fert_dat_path")
    if fert_dat_path:
        p = Path(fert_dat_path)
        if not p.is_absolute():
            p = (json_dir / p).resolve()
        fert_dat_path = p
    else:
        candidate = mgt_folder / "fert.dat"
        fert_dat_path = candidate if candidate.exists() else None

    if verbose:
        print(f"  orders.json : {json_path}")
        print(f"  mgt_folder  : {mgt_folder}")
        print(f"  excel       : {excel_path}")
        if fert_dat_path:
            print(f"  fert.dat    : {fert_dat_path}")
        print()

    return update_mgt_files(
        mgt_folder=str(mgt_folder),
        orders=data["orders"],
        dry_run=dry_run,
        backup=backup,
        excel_path=str(excel_path),
        excel_sheet=data.get("excel_sheet", "inoA"),
        fert_dat_path=fert_dat_path,
        verbose=verbose,
    )

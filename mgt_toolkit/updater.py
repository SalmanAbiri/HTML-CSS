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
    SUBBASIN_LAG,
)
from .calendar import read_crop_calendars
from .builder import build_mgt
from .hru import parse_hru_list


# -----------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------
def filename_from_order(o):
    """Reconstruct the .mgt filename from subbasin + hru_in_sub."""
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
    """Raise if the order is missing required fields."""
    required = {"global_hru", "subbasin", "hru_in_sub", "new_crop"}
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
    fert_dat_path=None,  # ← ADD
    verbose=True,
):
    """
    In-place update of .mgt files based on a list of orders.

    Parameters
    ----------
    mgt_folder : str or Path
        Folder containing the .mgt files to update.
    orders : list of dict
        Each dict must contain:
            global_hru, subbasin, hru_in_sub, new_crop
        Optional keys:
            new_soil, new_slope, new_cn2, new_fert_id
    dry_run : bool
        If True, don't write. Just report what would change.
    backup : bool
        If True, save <file>.bak alongside before overwriting.
    excel_path : str
        Path to data.xlsx with crop calendars.
    excel_sheet : str
        Sheet name (default 'inoA').

    Returns
    -------
    dict with keys:
        updated, skipped, not_found (list), errors (list of tuples)
    """
    mgt_folder = Path(mgt_folder)
    if not mgt_folder.exists():
        raise FileNotFoundError(f"Folder not found: {mgt_folder}")

    # Load crop calendars once
    excel_crops = read_crop_calendars(excel_path, excel_sheet)

    result = {"updated": 0, "skipped": 0, "not_found": [], "errors": []}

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

        # ---- locate the file ----
        if not fpath.exists():
            # fall back to scanning: search for a file whose header matches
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

        # ---- build config for this order ----
        crop_name = o["new_crop"]
        crop_info = CROPS[crop_name]
        luse_code = crop_info["luse"]

        # Calendar: prefer Excel; fall back to nothing
        if crop_name not in excel_crops:
            result["errors"].append((o, f"no calendar for {crop_name!r} in Excel"))
            if verbose:
                print(f"[NO CALENDAR] {crop_name!r} not in {excel_path}")
            continue

        # Soil / slope: order override wins, else use template values
        soil = o.get("new_soil") or info.get("soil")
        slope = o.get("new_slope") or info.get("slope")

        # CN2: order override, else lookup, else None (= keep template)
        if "new_cn2" in o:
            cn2 = o["new_cn2"]
        else:
            cn2 = CN2_LOOKUP.get((luse_code, soil))
            if cn2 is None and not dry_run:
                print(
                    f"  [WARN] no CN2 for ({luse_code}, {soil}); "
                    f"keeping template CN2"
                )

        # ---- resolve fertilizer ----
        # Determine where fert.dat lives, if not given explicitly
        if fert_dat_path is None:
            # Look for fert.dat alongside the .mgt files
            candidate = Path(mgt_folder) / "fert.dat"
            if candidate.exists():
                fert_dat_path = candidate

        # ---- fertilizer resolution ----
        if "new_fert" in o:
            from .fert_db import resolve_fert

            fert_id = resolve_fert(o["new_fert"], fert_dat_path=fert_dat_path)
        elif "new_fert_id" in o:
            fert_id = int(o["new_fert_id"])
        else:
            fert_id = 4  # default UREA

        fert_rate = o.get("new_fert_rate")  # may be None
        fert_surface_frac = o.get("new_fert_surface_frac", 0.80)

        # Subbasin lag
        lag = SUBBASIN_LAG.get(o["subbasin"], 0)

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
        }
        cfg.update(CROP_OVERRIDES.get(crop_name, {}))
        cfg["header_overrides"] = CROP_HEADER_OVERRIDES.get(crop_name, {})

        # ---- dry run ----
        if dry_run:
            if verbose:
                print(
                    f"[DRY RUN] {fpath.name}: would change "
                    f"Luse:{info['luse']} → {luse_code}, "
                    f"CN2 → {cn2}, crop_id → {crop_info['crop_id']}"
                )
            result["updated"] += 1
            continue

        # ---- backup ----
        if backup:
            bak = fpath.with_suffix(".mgt.bak")
            shutil.copy2(fpath, bak)

        # ---- build new content into memory, then overwrite ----
        try:
            # build_mgt writes to a path; use a temp path then move
            tmp = fpath.with_suffix(".mgt.tmp")
            build_mgt(
                template_path=fpath,  # use the existing file as template
                calendar_rows=excel_crops[crop_name],
                cfg=cfg,
                out_path=tmp,
                verbose=False,
            )
            tmp.replace(fpath)  # atomic overwrite
            result["updated"] += 1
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
    import json
    from pathlib import Path

    json_path = Path(json_path).resolve()
    json_dir = json_path.parent

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    # ---- resolve mgt_folder relative to the JSON ----
    mgt_folder = Path(data["mgt_folder"])
    if not mgt_folder.is_absolute():
        mgt_folder = (json_dir / mgt_folder).resolve()

    # ---- resolve excel_path ----
    excel_path = Path(data.get("excel_path", "data.xlsx"))
    if not excel_path.is_absolute():
        excel_path = (json_dir / excel_path).resolve()

    # ---- resolve fert.dat path (optional) ----
    fert_dat_path = data.get("fert_dat_path")
    if fert_dat_path:
        p = Path(fert_dat_path)
        if not p.is_absolute():
            p = (json_dir / p).resolve()
        fert_dat_path = p
    else:
        # default: look for fert.dat next to the .mgt files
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

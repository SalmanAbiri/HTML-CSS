"""
Read/write .hru and .sub files.

Responsibilities:
    * Locate .hru and .sub files by (subbasin, hru_in_sub)
    * Read/write HRU_FR (line 2 of .hru)
    * Read/write Luse (line 1 of .hru)
    * Read SUB_KM from .sub files
    * Read the HRU file list from .sub files
    * Compute fractions from areas
    * Validate that a batch of orders is self-consistent
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

HRU_FR_RE = re.compile(r"^(\s*[\d.]+)(\s+\|\s*HRU_FR\s*:.*)$")
LUSE_RE = re.compile(r"Luse:(\S+)")
SUB_KM_RE = re.compile(r"^\s*([\d.]+)\s+\|\s*SUB_KM\s*:")
HRU_FILE_RE = re.compile(r"(\d{9}\.hru)")


TOLERANCE_KM2 = 1e-4  # subbasin area sum tolerance
TOLERANCE_FRACTION = 1e-5  # fraction sum tolerance


# ---------------------------------------------------------------------------
# Locate files
# ---------------------------------------------------------------------------


def find_hru_file(txtinout_folder, subbasin, hru_in_sub) -> Path:
    return Path(txtinout_folder) / f"{subbasin:05d}{hru_in_sub:04d}.hru"


def find_sub_file(txtinout_folder, subbasin) -> Path:
    return Path(txtinout_folder) / f"{subbasin:05d}0000.sub"


# ---------------------------------------------------------------------------
# Read .sub
# ---------------------------------------------------------------------------


def read_sub_km(sub_path) -> float:
    for line in Path(sub_path).read_text().splitlines():
        m = SUB_KM_RE.match(line)
        if m:
            return float(m.group(1))
    raise ValueError(f"SUB_KM line not found in {sub_path}")


def read_hru_list_from_sub(sub_path) -> list[str]:
    filenames = []
    seen = set()
    for line in Path(sub_path).read_text().splitlines():
        for m in HRU_FILE_RE.finditer(line):
            fname = m.group(1)
            if fname not in seen:
                seen.add(fname)
                filenames.append(fname)
    return filenames


# ---------------------------------------------------------------------------
# Read .hru
# ---------------------------------------------------------------------------


def read_hru_fraction(hru_path) -> float:
    for line in Path(hru_path).read_text().splitlines():
        m = HRU_FR_RE.match(line)
        if m:
            return float(m.group(1))
    raise ValueError(f"HRU_FR line not found in {hru_path}")


def read_luse(hru_path) -> str:
    first = Path(hru_path).read_text().splitlines()[0]
    m = LUSE_RE.search(first)
    if not m:
        raise ValueError(f"Luse code not found in {hru_path}")
    return m.group(1)


# ---------------------------------------------------------------------------
# Write .hru
# ---------------------------------------------------------------------------


def set_hru_fraction(hru_path, new_fraction, backup=True):
    hru_path = Path(hru_path)
    lines = hru_path.read_text().splitlines()

    for i, line in enumerate(lines):
        m = HRU_FR_RE.match(line)
        if m:
            old = float(m.group(1))
            lines[i] = f"{new_fraction:15.7f}{m.group(2)}"
            if backup:
                shutil.copy2(hru_path, hru_path.with_suffix(".hru.bak"))
            hru_path.write_text("\n".join(lines) + "\n")
            return old, new_fraction

    raise ValueError(f"HRU_FR line not found in {hru_path}")


def set_luse(hru_path, new_code, backup=True):
    hru_path = Path(hru_path)
    lines = hru_path.read_text().splitlines()
    if not lines:
        raise ValueError(f"Empty file: {hru_path}")

    first = lines[0]
    m = LUSE_RE.search(first)
    if not m:
        raise ValueError(f"Luse code not found in {hru_path}")

    old = m.group(1)
    lines[0] = LUSE_RE.sub(f"Luse:{new_code}", first, count=1)
    if backup:
        shutil.copy2(hru_path, hru_path.with_suffix(".hru.bak"))
    hru_path.write_text("\n".join(lines) + "\n")
    return old, new_code


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def validate_subbasin_orders(txtinout_folder, orders) -> tuple[bool, list[str]]:
    """
    Verify that the set of orders can be applied without breaking any
    subbasin's area balance.

    For each subbasin present in `orders`:
        - All HRUs of that subbasin must appear in `orders`
        - Each HRU must have `new_hru_area`
        - Sum of new_hru_area must equal SUB_KM

    Returns (ok, errors).
    """
    txtinout_folder = Path(txtinout_folder)
    errors = []

    # Group orders by subbasin
    by_sub = {}
    for o in orders:
        by_sub.setdefault(o["subbasin"], []).append(o)

    for sub, entries in sorted(by_sub.items()):
        sub_path = find_sub_file(txtinout_folder, sub)
        if not sub_path.exists():
            errors.append(f"Subbasin {sub}: .sub file not found ({sub_path})")
            continue

        # Expected HRUs from the .sub file
        expected_files = read_hru_list_from_sub(sub_path)
        expected_nums = sorted(int(f[5:9]) for f in expected_files)

        # Actual HRUs in orders
        actual_nums = sorted(e["hru_in_sub"] for e in entries)

        if expected_nums != actual_nums:
            missing = set(expected_nums) - set(actual_nums)
            extra = set(actual_nums) - set(expected_nums)
            msg = f"Subbasin {sub}: HRU list mismatch."
            if missing:
                msg += f" Missing: {sorted(missing)}."
            if extra:
                msg += f" Unexpected: {sorted(extra)}."
            errors.append(msg)
            continue

        # Every order must have new_hru_area
        for e in entries:
            if "new_hru_area" not in e:
                errors.append(
                    f"Subbasin {sub}, HRU {e['hru_in_sub']}: "
                    f"missing 'new_hru_area'."
                )

        # Sum check
        total = sum(e.get("new_hru_area", 0.0) for e in entries)
        sub_km = read_sub_km(sub_path)
        if abs(total - sub_km) > TOLERANCE_KM2:
            errors.append(
                f"Subbasin {sub}: area sum = {total:.6f} km², "
                f"SUB_KM = {sub_km:.6f} km², "
                f"diff = {total - sub_km:+.6f} km²"
            )

    return (len(errors) == 0), errors


def validate_fraction_sums(txtinout_folder, subbasins) -> list[str]:
    """
    After writing, re-read every .hru file in the given subbasins
    and verify the fractions sum to 1.0.
    """
    txtinout_folder = Path(txtinout_folder)
    errors = []

    for sub in sorted(subbasins):
        sub_path = find_sub_file(txtinout_folder, sub)
        if not sub_path.exists():
            continue
        files = read_hru_list_from_sub(sub_path)
        total = 0.0
        for fname in files:
            total += read_hru_fraction(txtinout_folder / fname)
        if abs(total - 1.0) > TOLERANCE_FRACTION:
            errors.append(
                f"Subbasin {sub}: sum of HRU_FR = {total:.7f} " f"(expected 1.0)"
            )
    return errors


def compute_fractions(areas, sub_km):
    """
    Compute HRU fractions that sum to exactly 1.0 at 7-decimal precision.

    Parameters
    ----------
    areas : list of (hru_in_sub, area_km2)
    sub_km : float

    Returns
    -------
    dict {hru_in_sub: fraction}, each rounded to 7 dp, sum exactly 1.0
    """
    if not areas:
        return {}

    # Sort by area descending — largest first
    sorted_hru = sorted(areas, key=lambda x: x[1], reverse=True)

    fractions = {}
    total = 0.0
    for hru, area in sorted_hru[1:]:
        f = round(area / sub_km, 7)
        fractions[hru] = f
        total += f

    # Largest absorbs the remainder
    largest_hru = sorted_hru[0][0]
    fractions[largest_hru] = round(1.0 - total, 7)

    # Sanity check
    s = round(sum(fractions.values()), 7)
    if abs(s - 1.0) > 1e-9:
        raise ValueError(
            f"Fraction sum is {s}, not 1.0. "
            f"Check areas for subbasin with SUB_KM={sub_km}."
        )

    return fractions

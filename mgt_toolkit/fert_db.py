"""
Fertilizer database: read fert.dat and provide name → id lookup.
"""

import re
from functools import lru_cache
from pathlib import Path


# Fallback hardcoded table (used if fert.dat not found)
FALLBACK_FERTS = {
    "elem-n":     1,
    "elem-p":     2,
    "anh-nh3":    3,
    "urea":       4,
    # ... (fill from your fert.dat)
}


def normalize_fert_name(name: str) -> str:
    """
    Normalize a fertilizer name for lookup.

    Examples
    --------
    'UREA'      -> 'urea'
    '  Urea  '  -> 'urea'
    '18-46-0'   -> '18-46-00'
    'DAIRY_FR'  -> 'dairy-fr'
    '31-13-00'  -> '31-13-00'
    """
    s = str(name).strip().lower()
    s = re.sub(r"\s+", " ", s)
    s = s.replace("_", "-")

    # If it looks like N-P-K, normalize each segment to 2 digits
    m = re.match(r"^(\d+)-(\d+)-(\d+)$", s)
    if m:
        a, b, c = m.groups()
        s = f"{int(a):02d}-{int(b):02d}-{int(c):02d}"

    return s


def parse_fert_dat(path) -> dict[str, int]:
    """
    Parse a SWAT fert.dat file and return {normalized_name: id}.

    Lines look like:
        1   Elem-N   1.000   0.000   ...
        4     UREA   0.460   0.000   ...
        7 31-13-00   0.310   0.057   ...
        44 DAIRY-FR   0.007   0.005   ...

    We extract field 1 (id) and field 2 (name).
    """
    mapping = {}
    with open(path, "r", encoding="latin-1") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            # split into at most 3 parts: id, name, rest
            parts = s.split(None, 2)
            if len(parts) < 2:
                continue
            try:
                fid = int(parts[0])
            except ValueError:
                continue
            name = parts[1]
            mapping[normalize_fert_name(name)] = fid
    return mapping


@lru_cache(maxsize=1)
def get_fert_map(fert_dat_path=None) -> dict[str, int]:
    """
    Return the fertilizer name → id mapping.

    If fert_dat_path is provided and exists, parse it.
    Otherwise return the fallback table.
    """
    if fert_dat_path and Path(fert_dat_path).exists():
        return parse_fert_dat(fert_dat_path)
    return dict(FALLBACK_FERTS)


def resolve_fert(name: str, fert_dat_path=None) -> int:
    """
    Look up a fertilizer name and return its numeric ID.

    Raises a clear error if the name isn't found, listing valid names.
    """
    key = normalize_fert_name(name)
    mapping = get_fert_map(fert_dat_path)
    if key not in mapping:
        available = ", ".join(sorted(mapping.keys()))
        raise ValueError(
            f"Unknown fertilizer {name!r} (normalized: {key!r}).\n"
            f"Available: {available}"
        )
    return mapping[key]
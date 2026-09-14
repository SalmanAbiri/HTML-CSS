"""Parse and summarize the pasted HRU list."""

import re


def parse_hru_list(text):
    """Return list of dicts: filename, hru_global, subbasin,
    hru_in_sub, luse, soil, slope."""
    hrus = []
    current_filename = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        if re.fullmatch(r"\d{9}\.mgt", line):
            current_filename = line
            continue

        m = re.search(
            r"HRU:(\d+)\s+Subbasin:(\d+)\s+HRU:(\d+)\s+"
            r"Luse:(\S+)\s+Soil:\s*(\S+)\s+Slope:\s*(\S+)",
            line,
        )
        if m and current_filename:
            hrus.append(
                {
                    "filename": current_filename,
                    "hru_global": int(m.group(1)),
                    "subbasin": int(m.group(2)),
                    "hru_in_sub": int(m.group(3)),
                    "luse": m.group(4),
                    "soil": m.group(5),
                    "slope": m.group(6),
                }
            )
            current_filename = None

    return hrus


def summarize_hru_list(hrus):
    """Print counts of crops, soils, slopes, subbasins."""
    crops, soils, slopes, subbasins = {}, {}, {}, {}
    for h in hrus:
        crops[h["luse"]] = crops.get(h["luse"], 0) + 1
        soils[h["soil"]] = soils.get(h["soil"], 0) + 1
        slopes[h["slope"]] = slopes.get(h["slope"], 0) + 1
        subbasins[h["subbasin"]] = subbasins.get(h["subbasin"], 0) + 1

    def _dump(title, d):
        print(f"\n{title}")
        for k in sorted(d, key=lambda x: str(x)):
            print(f"  {str(k):20s}  {d[k]}")

    print("=" * 60)
    print(f"TOTAL HRUs: {len(hrus)}")
    print("=" * 60)
    _dump("Crops (Luse):", crops)
    _dump("Soils:", soils)
    _dump("Slopes:", slopes)
    _dump("Subbasins:", subbasins)
    print("=" * 60)

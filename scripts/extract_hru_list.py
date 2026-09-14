"""
extract_hru_list.py — Read all .mgt files in a folder, parse the first-line
header, and print (or save) a summary table.

Usage:
    python extract_hru_list.py
    python extract_hru_list.py --folder mgt_files
    python extract_hru_list.py --format csv --out hru_list.csv
    python extract_hru_list.py --format raw --out hru_list.txt
    python extract_hru_list.py --format python --out hru_list.py
"""

import argparse
import csv
import re
import sys
from pathlib import Path

# =================================================================
# Parsing
# =================================================================
HEADER_RE = re.compile(
    r"HRU:(\d+)\s+"
    r"Subbasin:(\d+)\s+"
    r"HRU:(\d+)\s+"
    r"Luse:(\S+)\s+"
    r"Soil:\s*(\S+)\s+"
    r"Slope:\s*(\S+)",
)


def parse_mgt_header(line):
    """Return dict of HRU metadata, or None if line doesn't match."""
    m = HEADER_RE.search(line)
    if not m:
        return None
    return {
        "hru_global": int(m.group(1)),
        "subbasin": int(m.group(2)),
        "hru_in_sub": int(m.group(3)),
        "luse": m.group(4),
        "soil": m.group(5),
        "slope": m.group(6),
    }


def read_mgt_folder(folder):
    """Read all .mgt files in `folder`. Returns list of records."""
    folder = Path(folder)
    if not folder.exists():
        sys.exit(f"Folder not found: {folder}")

    records = []
    for path in sorted(folder.glob("*.mgt")):
        try:
            first_line = path.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()[0]
        except (IndexError, OSError) as e:
            print(f"[WARN] {path.name}: could not read first line ({e})")
            continue

        info = parse_mgt_header(first_line)
        if info is None:
            print(f"[WARN] {path.name}: header did not match expected format")
            continue

        info["filename"] = path.name
        records.append(info)

    return records


# =================================================================
# Output formats
# =================================================================
def print_pretty(records):
    """Human-readable table."""
    if not records:
        print("No .mgt files found.")
        return

    # column widths
    w_file = max(len(r["filename"]) for r in records)
    w_luse = max(len(r["luse"]) for r in records)
    w_soil = max(len(r["soil"]) for r in records)
    w_slp = max(len(r["slope"]) for r in records)

    header = (
        f"{'file':<{w_file}}  "
        f"{'HRU':>4}  "
        f"{'Sub':>4}  "
        f"{'HRUinSub':>8}  "
        f"{'Luse':<{w_luse}}  "
        f"{'Soil':<{w_soil}}  "
        f"{'Slope':<{w_slp}}"
    )
    print(header)
    print("-" * len(header))

    for r in records:
        print(
            f"{r['filename']:<{w_file}}  "
            f"{r['hru_global']:>4}  "
            f"{r['subbasin']:>4}  "
            f"{r['hru_in_sub']:>8}  "
            f"{r['luse']:<{w_luse}}  "
            f"{r['soil']:<{w_soil}}  "
            f"{r['slope']:<{w_slp}}"
        )

    print("-" * len(header))
    print(f"Total: {len(records)} HRUs")


def print_block_style(records):
    """Block style — one HRU per paragraph (matches your example)."""
    for r in records:
        print(f"{r['filename']}")
        print(f"  Watershed HRU : {r['hru_global']}")
        print(f"  Subbasin      : {r['subbasin']}")
        print(f"  HRU           : {r['hru_in_sub']}")
        print(f"  crop          : {r['luse']}")
        print(f"  soil          : {r['soil']}")
        print(f"  Slope         : {r['slope']}")
        print()


def save_csv(records, path):
    fields = [
        "filename",
        "hru_global",
        "subbasin",
        "hru_in_sub",
        "luse",
        "soil",
        "slope",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in records:
            writer.writerow(r)
    print(f"[OK] wrote {path}  ({len(records)} rows)")


def save_raw(records, path):
    """Saves lines in the format expected by config.HRU_LIST."""
    with open(path, "w") as f:
        for r in records:
            # filename line
            f.write(f"{r['filename']}\n")
            # header line reconstruction
            f.write(
                f" .mgt file Watershed "
                f"HRU:{r['hru_global']} "
                f"Subbasin:{r['subbasin']} "
                f"HRU:{r['hru_in_sub']} "
                f"Luse:{r['luse']} "
                f"Soil: {r['soil']} "
                f"Slope: {r['slope']} "
                f"6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19\n"
            )
    print(f"[OK] wrote {path}  ({len(records)} HRUs)")


def save_python(records, path):
    """Saves a ready-to-paste Python list of dicts."""
    lines = ["HRU_LIST_DATA = ["]
    for r in records:
        lines.append(
            f'    {{"filename": "{r["filename"]}", '
            f'"hru_global": {r["hru_global"]}, '
            f'"subbasin": {r["subbasin"]}, '
            f'"hru_in_sub": {r["hru_in_sub"]}, '
            f'"luse": "{r["luse"]}", '
            f'"soil": "{r["soil"]}", '
            f'"slope": "{r["slope"]}"}},'
        )
    lines.append("]")
    Path(path).write_text("\n".join(lines) + "\n")
    print(f"[OK] wrote {path}  ({len(records)} HRUs)")


# =================================================================
# CLI
# =================================================================
def main():
    ap = argparse.ArgumentParser(description="Extract HRU header info from .mgt files.")
    ap.add_argument(
        "--folder",
        default="mgt_files",
        help="Folder containing .mgt files (default: mgt_files)",
    )
    ap.add_argument(
        "--format",
        choices=["pretty", "blocks", "csv", "raw", "python"],
        default="pretty",
        help="Output format (default: pretty)",
    )
    ap.add_argument(
        "--out", default=None, help="Output file (required for csv/raw/python)"
    )
    ap.add_argument(
        "--sort",
        choices=["filename", "hru", "subbasin"],
        default="filename",
        help="Sort order (default: filename)",
    )
    args = ap.parse_args()

    records = read_mgt_folder(args.folder)
    if not records:
        sys.exit("No valid .mgt files found.")

    # sort
    if args.sort == "hru":
        records.sort(key=lambda r: r["hru_global"])
    elif args.sort == "subbasin":
        records.sort(key=lambda r: (r["subbasin"], r["hru_in_sub"]))
    else:
        records.sort(key=lambda r: r["filename"])

    # dispatch
    if args.format == "pretty":
        print_pretty(records)
    elif args.format == "blocks":
        print_block_style(records)
    elif args.format == "csv":
        if not args.out:
            sys.exit("--out required for csv format")
        save_csv(records, args.out)
    elif args.format == "raw":
        if not args.out:
            sys.exit("--out required for raw format")
        save_raw(records, args.out)
    elif args.format == "python":
        if not args.out:
            sys.exit("--out required for python format")
        save_python(records, args.out)


if __name__ == "__main__":
    main()

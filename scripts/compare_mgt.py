"""
compare_mgt.py — Compare original .mgt files against generated ones.

Usage:
    python compare_mgt.py
    python compare_mgt.py --input test_input_files --output test_output_files
    python compare_mgt.py --quiet            # only show files with differences
    python compare_mgt.py --verbose          # show full line-by-line diff
    python compare_mgt.py --summary          # only counts, no details
    python compare_mgt.py --report diff.txt  # write differences to a file
    python compare_mgt.py --strict           # compare everything (no ignoring)
"""

import argparse
import difflib
import re
import sys
from pathlib import Path

# =================================================================
# Crops whose plant/fert lines should NOT be ignored
# =================================================================
HEAT_UNIT_CROPS = {"FODB", "CRDY", "CRWO", "URMD"}


# =================================================================
# Helpers
# =================================================================
def pair_files(input_dir, output_dir):
    """Match originals to generated files by HRU number."""
    in_dir = Path(input_dir)
    out_dir = Path(output_dir)

    originals = {}
    for p in in_dir.glob("*.mgt"):
        m = re.fullmatch(r"(\d{9})\.mgt", p.name)
        if m:
            originals[m.group(1)] = p

    pairs = []
    missing_outputs = []
    for key, orig in sorted(originals.items()):
        gen = out_dir / f"{key}_test.mgt"
        if gen.exists():
            pairs.append((orig, gen))
        else:
            missing_outputs.append((key, orig))

    extra_outputs = []
    for p in out_dir.glob("*_test.mgt"):
        m = re.fullmatch(r"(\d{9})_test\.mgt", p.name)
        if m and m.group(1) not in originals:
            extra_outputs.append(p)

    return pairs, missing_outputs, extra_outputs


def read_lines(path):
    """Read file lines, keeping content as-is."""
    return Path(path).read_text().splitlines()


def normalize_ignorable(line):
    """Mask volatile parts (like the header timestamp) before comparing."""
    line = re.sub(r"\d+/\d+/\d+\s+\d+:\d+:\d+\s+[AP]M", "<TIMESTAMP>", line)
    return line


def extract_luse(header_line):
    """Return the Luse code from a .mgt header line, or None."""
    m = re.search(r"Luse:(\S+)", header_line)
    return m.group(1) if m else None


# ---- op-line detectors (used only for month/day crops) ----
OP_PLANT_RE = re.compile(r"^\s*\S+\s+\S+\s+1\s+\S+")
OP_FERT_RE = re.compile(r"^\s*\S+\s+\S+\s+3\s+\S+")


def is_plant_or_fert_line(line):
    """Return True if the line is a plant (op 1) or fertilizer (op 3) line."""
    return bool(OP_PLANT_RE.match(line)) or bool(OP_FERT_RE.match(line))


def mask_lines(lines, ignore_plant_fert):
    """
    Return a copy of `lines` with plant/fert lines blanked out if
    ignore_plant_fert is True. Header timestamp is always masked.
    """
    masked = []
    for l in lines:
        l = normalize_ignorable(l)
        if ignore_plant_fert and is_plant_or_fert_line(l):
            masked.append("<IGNORED-PLANT/FERT>")
        else:
            masked.append(l)
    return masked


def format_diff(original_lines, generated_lines, ctx=3):
    """Return a unified-diff string."""
    diff = difflib.unified_diff(
        original_lines,
        generated_lines,
        fromfile="ORIGINAL",
        tofile="GENERATED",
        lineterm="",
        n=ctx,
    )
    return "\n".join(diff)


# =================================================================
# Per-file comparison
# =================================================================
def compare_file(orig_path, gen_path, verbose=False, strict=False):
    """
    Compare two files.

    Returns (has_diff, report_string).

    Rules:
      - Header timestamp is always ignored.
      - For non-heat-unit crops (BARL, COFF, ORAN, RICE, SOYB, SWHT, TEAS),
        plant and fertilizer lines are ignored too — UNLESS strict=True.
      - For heat-unit crops (FODB, CRDY, CRWO, URMD), all lines are compared.
    """
    orig = read_lines(orig_path)
    gen = read_lines(gen_path)

    if not orig or not gen:
        return True, f"[EMPTY FILE] {orig_path.name} or {gen_path.name}"

    # ---- decide whether to ignore plant/fert ----
    luse = extract_luse(orig[0])
    ignore_plant_fert = (not strict) and (luse not in HEAT_UNIT_CROPS)

    # ---- normalized / masked versions for equality check ----
    orig_m = mask_lines(orig, ignore_plant_fert)
    gen_m = mask_lines(gen, ignore_plant_fert)

    if orig_m == gen_m:
        return False, ""

    # ---- build a human-readable diff ----
    report = []
    report.append("=" * 70)
    report.append(f"DIFF: {orig_path.name}  vs  {gen_path.name}")
    if ignore_plant_fert:
        report.append(f"  (ignoring plant/fert lines — crop Luse={luse})")
    report.append("=" * 70)

    if len(orig) != len(gen):
        report.append(f"  line count: original={len(orig)}  generated={len(gen)}")

    diff = format_diff(orig_m, gen_m, ctx=2 if not verbose else 4)
    if diff:
        report.append(diff)

    return True, "\n".join(report)


# =================================================================
# Main
# =================================================================
def main():
    ap = argparse.ArgumentParser(
        description="Compare original .mgt files against generated _test.mgt files."
    )
    ap.add_argument(
        "--input", default="mgt_files", help="Folder with original .mgt files"
    )
    ap.add_argument(
        "--output", default="test_output_files", help="Folder with *_test.mgt files"
    )
    ap.add_argument("--quiet", action="store_true", help="Only print files that differ")
    ap.add_argument(
        "--verbose", action="store_true", help="Show more context in the diff"
    )
    ap.add_argument(
        "--summary",
        action="store_true",
        help="Only print the summary, no per-file diffs",
    )
    ap.add_argument(
        "--report",
        default=None,
        help="Write all differences to this file " "(e.g. --report diff_report.txt).",
    )
    ap.add_argument(
        "--strict",
        action="store_true",
        help="Compare everything — including plant/fert lines " "for all crops",
    )
    args = ap.parse_args()

    in_dir = Path(args.input)
    out_dir = Path(args.output)

    if not in_dir.exists():
        sys.exit(f"Input folder not found: {in_dir}")
    if not out_dir.exists():
        sys.exit(f"Output folder not found: {out_dir}")

    pairs, missing_out, extra_out = pair_files(in_dir, out_dir)

    buf = []

    def out(line=""):
        buf.append(line)
        if not args.report:
            print(line)

    out(f"Comparing '{in_dir}' vs '{out_dir}'")
    out(f"  matched pairs:        {len(pairs)}")
    if args.strict:
        out(f"  mode:                 STRICT (compare everything)")
    else:
        out(
            f"  mode:                 NORMAL (ignore plant/fert for non-heat-unit crops)"
        )

    if missing_out:
        out(f"  missing in output:    {len(missing_out)}")
        for key, orig in missing_out:
            out(f"      - {orig.name} has no matching *_test.mgt")

    if extra_out:
        out(f"  extra in output:      {len(extra_out)}")
        for p in extra_out:
            out(f"      - {p.name} has no matching original")

    out()

    if not pairs:
        sys.exit("No paired files found.")

    identical = 0
    different = 0
    diffs_reported = []

    for orig, gen in pairs:
        has_diff, report = compare_file(
            orig, gen, verbose=args.verbose, strict=args.strict
        )
        if has_diff:
            different += 1
            diffs_reported.append(report)
        else:
            identical += 1
            if not args.quiet:
                out(f"  [SAME]  {orig.name}  ==  {gen.name}")

    if not args.summary:
        for report in diffs_reported:
            out(report)

    out("=" * 70)
    out("SUMMARY")
    out(f"  identical files:      {identical}")
    out(f"  different files:      {different}")
    out(f"  missing outputs:      {len(missing_out)}")
    out(f"  extra outputs:        {len(extra_out)}")
    out("=" * 70)

    if args.report:
        Path(args.report).write_text("\n".join(buf) + "\n")
        print(f"[OK] wrote report to {args.report}")
        print(f"     ({len(pairs)} pairs compared, {different} with differences)")

    sys.exit(0 if different == 0 and not missing_out and not extra_out else 1)


if __name__ == "__main__":
    main()

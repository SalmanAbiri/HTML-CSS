"""
compare_mgt.py — Compare original .mgt files against generated ones.

Usage:
    python compare_mgt.py
    python compare_mgt.py --input test_input_files --output test_output_files
    python compare_mgt.py --quiet          # only show files with differences
    python compare_mgt.py --verbose        # show full line-by-line diff
    python compare_mgt.py --summary        # only counts, no details
"""

import argparse
import difflib
import re
import sys
from pathlib import Path


# =================================================================
# Helpers
# =================================================================
def pair_files(input_dir, output_dir):
    """
    Match originals to generated files by HRU number.

    Input:  test_input_files/000050001.mgt
    Output: test_output_files/000050001_test.mgt

    Returns list of (original_path, generated_path) tuples.
    """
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

    # any outputs without matching inputs?
    extra_outputs = []
    for p in out_dir.glob("*_test.mgt"):
        m = re.fullmatch(r"(\d{9})_test\.mgt", p.name)
        if m and m.group(1) not in originals:
            extra_outputs.append(p)

    return pairs, missing_outputs, extra_outputs


def read_lines(path):
    """Read file lines, strip trailing newline, keep everything else."""
    return Path(path).read_text().splitlines()


def classify_line(line):
    """Return a short tag describing what a line contains."""
    s = line.strip()
    if not s:
        return "blank"
    if s.startswith("."):
        return "header-0"
    if "| CN2:" in s:
        return "CN2"
    if "| NROT:" in s:
        return "NROT"
    if s == "Operation Schedule:":
        return "sched-header"
    if (
        s.startswith("Operation")
        or s.startswith("Initial")
        or s.startswith("General")
        or s.startswith("Urban")
        or s.startswith("Irrigation")
        or s.startswith("Tile")
    ):
        return "section"
    if re.match(r"^\s*\d+(\.\d+)?\s+\d+", line):
        return "op-line"
    if re.fullmatch(r"\s*\d+\s*", s):
        return "counter"
    return "other"


def normalize_ignorable(line):
    """
    Return a version of the line with volatile parts removed, so
    trivial differences (like the header timestamp) don't count.
    """
    # ignore timestamp in the very first header line
    line = re.sub(r"\d+/\d+/\d+\s+\d+:\d+:\d+\s+[AP]M", "<TIMESTAMP>", line)
    return line


def format_diff(original_lines, generated_lines, ctx=3):
    """Return a unified-diff-like string."""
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
# Main comparison
# =================================================================
def compare_file(orig_path, gen_path, verbose=False):
    """
    Compare two files. Returns (has_diff, report_string).
    Trivial differences (header timestamp) are ignored.
    """
    orig = read_lines(orig_path)
    gen = read_lines(gen_path)

    # normalized copies for the "significant difference" check
    orig_n = [normalize_ignorable(l) for l in orig]
    gen_n = [normalize_ignorable(l) for l in gen]

    if orig_n == gen_n:
        return False, ""

    # build a clean diff
    report = []
    report.append("=" * 70)
    report.append(f"DIFF: {orig_path.name}  vs  {gen_path.name}")
    report.append("=" * 70)

    # if lengths differ, report that first
    if len(orig) != len(gen):
        report.append(f"  line count: original={len(orig)}  generated={len(gen)}")

    diff = format_diff(orig, gen, ctx=2 if not verbose else 4)
    if diff:
        report.append(diff)

    return True, "\n".join(report)


def main():
    ap = argparse.ArgumentParser(
        description="Compare original .mgt files against generated _test.mgt files."
    )
    ap.add_argument(
        "--input", default="test_input_files", help="Folder with original .mgt files"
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
    args = ap.parse_args()

    in_dir = Path(args.input)
    out_dir = Path(args.output)

    if not in_dir.exists():
        sys.exit(f"Input folder not found: {in_dir}")
    if not out_dir.exists():
        sys.exit(f"Output folder not found: {out_dir}")

    pairs, missing_out, extra_out = pair_files(in_dir, out_dir)

    print(f"Comparing '{in_dir}' vs '{out_dir}'")
    print(f"  matched pairs:        {len(pairs)}")

    if missing_out:
        print(f"  missing in output:    {len(missing_out)}")
        for key, orig in missing_out:
            print(f"      - {orig.name} has no matching *_test.mgt")

    if extra_out:
        print(f"  extra in output:      {len(extra_out)}")
        for p in extra_out:
            print(f"      - {p.name} has no matching original")

    print()

    if not pairs:
        sys.exit("No paired files found.")

    identical = 0
    different = 0
    diffs_reported = []

    for orig, gen in pairs:
        has_diff, report = compare_file(orig, gen, verbose=args.verbose)
        if has_diff:
            different += 1
            diffs_reported.append(report)
        else:
            identical += 1
            if not args.quiet:
                print(f"  [SAME]  {orig.name}  ==  {gen.name}")

    # print all diffs (unless --summary)
    if not args.summary:
        for report in diffs_reported:
            print(report)

    print("=" * 70)
    print(f"SUMMARY")
    print(f"  identical files:      {identical}")
    print(f"  different files:      {different}")
    print(f"  missing outputs:      {len(missing_out)}")
    print(f"  extra outputs:        {len(extra_out)}")
    print("=" * 70)

    # exit code: 0 if all identical, 1 otherwise
    sys.exit(0 if different == 0 and not missing_out and not extra_out else 1)


if __name__ == "__main__":
    main()

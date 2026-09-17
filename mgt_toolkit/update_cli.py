"""update_cli.py — Command-line entry point for the .mgt updater."""

import argparse
import sys

from .updater import update_from_json


def main():
    ap = argparse.ArgumentParser(
        description="Update .mgt files in place based on a JSON order file."
    )
    ap.add_argument("orders_json",
                    help="Path to the JSON file with orders")
    ap.add_argument("--dry-run", action="store_true",
                    help="Show what would change without writing")
    ap.add_argument("--backup", action="store_true",
                    help="Save .mgt.bak before overwriting each file")
    ap.add_argument("--quiet", action="store_true",
                    help="Only print the summary")
    args = ap.parse_args()

    result = update_from_json(
        args.orders_json,
        dry_run=args.dry_run,
        backup=args.backup,
        verbose=not args.quiet,
    )

    # exit code: 0 if no errors and all found, 1 otherwise
    ok = (not result["errors"]) and (not result["not_found"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
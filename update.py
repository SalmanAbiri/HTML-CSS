"""update.py — launcher for the .mgt updater.

Usage:
    python update.py orders.json
    python update.py orders.json --dry-run
    python update.py orders.json --backup
"""
from mgt_toolkit.update_cli import main

if __name__ == "__main__":
    main()
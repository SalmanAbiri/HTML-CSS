"""
ArcSWAT 2012 .mgt file generator toolkit.

A Python package that reads crop calendars from Excel, applies them to
ArcSWAT .mgt templates, and produces new .mgt files for scenario runs.

The package is split into small modules — each does one job:

    config.py       →  All hardcoded tables (defaults, crops, CN2, HRU list)
    parsers.py      →  Parse month / day / operation text into numbers
    formatters.py   →  Format .mgt operation lines (fixed columns)
    calendar.py     →  Read crop calendars from data.xlsx (sheet: inoA)
    hru.py          →  Parse & summarize the pasted HRU list
    builder.py      →  Patch a template's header and write a new .mgt file
    batch.py        →  Loop over all HRUs and generate <name>_test.mgt
    cli.py          →  Interactive prompts + argparse entry point
    __main__.py     →  Allows `python -m mgt_toolkit` to work

Top-level entry point: `run.py` in the project folder.
"""

__version__ = "1.0.0"

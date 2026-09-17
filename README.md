# ArcSWAT 2012 .mgt Generator & Updater

A Python toolkit for reading crop calendars, generating ArcSWAT `.mgt`
files, and editing them in place based on external orders (JSON).

## What each file does

| File                 | Purpose                                                             |
| -------------------- | ------------------------------------------------------------------- |
| `config.py`          | All hardcoded data: crops, CN2 lookup, HRU list, per-crop overrides |
| `parsers.py`         | Convert Excel/text values to numbers, codes, months                 |
| `formatters.py`      | Format each `.mgt` operation line with correct columns              |
| `calendar.py`        | Read crop operation calendars from `data.xlsx`                      |
| `hru.py`             | Parse the pasted HRU list from `config.py`                          |
| `builder.py`         | Patch a template's header + write a new `.mgt`                      |
| `batch.py`           | Loop over all HRUs and write `_test.mgt` files                      |
| `updater.py`         | **Edit `.mgt` files in place based on JSON orders**                 |
| `cli.py`             | Interactive prompts + argparse for batch mode                       |
| `update_cli.py`      | CLI for the updater                                                 |
| `make_orders.py`     | Generate JSON orders from `HRU_LIST`                                |
| `make_orders_cli.py` | CLI for the JSON generator                                          |

## Installation

```bash
pip install -r requirements.txt
```

## Basic usage

### Batch mode — write new `_test.mgt` files

```bash
python run.py --test --out-dir test_output_files
```

Reads all HRUs from `HRU_LIST` in `config.py`, writes `_test.mgt` files.
Originals untouched.

### Update mode — edit `.mgt` files in place

```bash
# 1. Generate a JSON order file into inputs/
python make_orders.py --from-config --empty --out inputs\orders.json

# 2. Edit inputs\orders.json — set new_crop for the HRUs you want to change

# 3. Dry run to preview (run from the project root)
python update.py inputs\orders.json --dry-run

# 4. Real run with backup
python update.py inputs\orders.json --backup
```

### Compare original vs generated

```bash
python compare_mgt.py --report diff_report.txt
```

## JSON order file format

```json
{
  "mgt_folder": "inputs/mgt",
  "excel_path": "inputs/data.xlsx",
  "excel_sheet": "inoA",
  "orders": [
    {
      "global_hru": 34,
      "subbasin": 5,
      "hru_in_sub": 1,
      "new_crop": "rice"
    }
  ]
}
```

Optional per-order overrides:

```json
{
  "global_hru": 34,
  "subbasin": 5,
  "hru_in_sub": 1,
  "new_crop": "rice",
  "new_soil": "Bk37-2-3c-3025",
  "new_slope": "0-2",
  "new_cn2": 84,
  "new_fert_id": 4
}
```

## Data sources

| Data                     | Where                                                   |
| ------------------------ | ------------------------------------------------------- |
| Crop operation calendars | `data.xlsx` sheet `inoA`                                |
| CROP_ID, PHU per crop    | `config.py` → `CROPS`                                   |
| CN2 per (crop, soil)     | `config.py` → `CN2_LOOKUP`                              |
| Per-crop overrides       | `config.py` → `CROP_OVERRIDES`, `CROP_HEADER_OVERRIDES` |
| Subbasin lag             | `config.py` → `SUBBASIN_LAG`                            |
| HRU list                 | `config.py` → `HRU_LIST`                                |

## Key concepts

- **Two HRU numbers**: global (`HRU:34`) and local-in-subbasin (`HRU:1`). Filename uses subbasin+local.
- **CN2** depends on (land use, soil), not the crop calendar. Different soils → different CN2.
- **Harvest and Kill** = op 5 (annuals). **Harvest Only** = op 7 (perennials).
- **Heat-unit crops** (FODB, CRDY, CRWO, URMD) use `heat_units` instead of month/day.
- **Counter** at the end of the op block is preserved from the template.

## Known caveats

- CN2 values marked `# calculated` in `CN2_LOOKUP` are averages, not SWAT-sourced.
  Replace them with real values from `soils.mdb` for production runs.
- `header_matches` in `updater.py` needs to extract `soil` and `slope` from the header
  for CN2 lookup to work. If CN2 comes back as `None`, that fix hasn't been applied.

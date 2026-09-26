"""Build a new .mgt file from a template + crop calendar + cfg."""

import re
from pathlib import Path

from .formatters import (
    build_op_line,
    build_op_line_heat,
    fmt_plant_heat,
    fmt_harvest_kill_heat,
)
from .parsers import parse_op, shift_date
from .config import SUBBASIN_LAG


def get_template_counter(template_lines):
    for line in reversed(template_lines):
        s = line.strip()
        if s.isdigit():
            return int(s)
    return 17


def patch_header(header_lines, cfg, nrot):
    """Rewrite the .mgt header: HRU/Subbasin/Slope/Luse/Soil + CN2 + NROT
    + per-crop overrides like IURBAN and URBLU."""
    out = []

    # ---- line 0: HRU / Subbasin / Luse / Soil / Slope ----
    line0 = header_lines[0]
    line0 = re.sub(r"HRU:\d+", f"HRU:{cfg['hru_global']}", line0)
    line0 = re.sub(r"Subbasin:\d+", f"Subbasin:{cfg['subbasin']}", line0)
    line0 = re.sub(r"HRU:\d+(?= Luse)", f"HRU:{cfg['hru_in_sub']}", line0)
    line0 = re.sub(r"Luse:\S+", f"Luse:{cfg['luse_name']}", line0)
    line0 = re.sub(r"Soil:\s*\S+", f"Soil: {cfg['soil']}", line0)
    line0 = re.sub(r"Slope:\s*\S+", f"Slope: {cfg['slope']}", line0)
    out.append(line0)

    # ---- per-crop overrides from cfg ----
    header_overrides = cfg.get("header_overrides", {})

    # ---- other header lines ----
    for line in header_lines[1:]:
        if re.search(r"\|\s*NROT", line):
            out.append(f"{nrot:16d}    | NROT: number of years of rotation")

        elif "| CN2:" in line and cfg.get("cn2") is not None:
            out.append(f"{cfg['cn2']:16.2f}    | CN2: Initial SCS CN II value")

        elif "| IURBAN:" in line and "IURBAN" in header_overrides:
            out.append(
                f"{header_overrides['IURBAN']:16d}    | IURBAN: urban simulation code, 0-none, 1-USGS, 2-buildup/washoff"
            )

        elif "| URBLU:" in line and "URBLU" in header_overrides:
            out.append(f"{header_overrides['URBLU']:16d}    | URBLU: urban land type")

        else:
            out.append(line)

    return out


def build_mgt(template_path, calendar_rows, cfg, out_path, verbose=True):
    template = Path(template_path).read_text().splitlines()

    nrot_idx = next(
        (i for i, l in enumerate(template) if re.search(r"\|\s*NROT", l)), None
    )
    if nrot_idx is None:
        raise RuntimeError("NROT line not found in template.")

    header = template[: nrot_idx + 1]

    # ---- lag for this HRU's subbasin ----
    lag = SUBBASIN_LAG.get(cfg["subbasin"], 0)

    op_lines = []
    for r in calendar_rows:
        if r.get("raw_line"):
            op_lines.append(r["raw_line"])
            continue

        code = parse_op(r["operation"])

        if "heat_units" in r:
            line = build_op_line_heat(code, r["heat_units"], cfg)
            if line is not None:
                op_lines.append(line)
            continue

        # month/day op — apply lag to plant only
        month = r["month"]
        day = r["day"]
        if lag:
            month, day = shift_date(month, day, lag)

        line = build_op_line(code, month, day, r["amount"], cfg)
        if line is not None:
            op_lines.append(line)

    counter = get_template_counter(template)
    header = patch_header(header, cfg, nrot=1)
    body = ["Operation Schedule:"] + op_lines + [f"{counter:18d}"]
    result = "\n".join(header + body)

    Path(out_path).write_text(result)

    if verbose:
        cn2_msg = cfg["cn2"] if cfg["cn2"] is not None else "template"
        print(f"[OK] wrote {out_path}")
        print(
            f"     subbasin={cfg['subbasin']}  HRU={cfg['hru_in_sub']}  "
            f"slope={cfg['slope']}  soil={cfg['soil']}  lag={lag}d"
        )
        print(
            f"     crop={cfg['luse_name']}  CN2={cn2_msg}  "
            f"operations={len(op_lines)}  counter={counter}"
        )

"""Build a new .mgt file from a template + crop calendar + cfg."""

import re
from pathlib import Path

from .parsers import parse_op
from .formatters import (
    build_op_line,
    build_op_line_heat,
    fmt_plant_heat,
    fmt_harvest_kill_heat,
)


def get_template_counter(template_lines):
    for line in reversed(template_lines):
        s = line.strip()
        if s.isdigit():
            return int(s)
    return 17


def patch_header(header_lines, cfg, nrot):
    out = []
    line0 = header_lines[0]
    line0 = re.sub(r"HRU:\d+", f"HRU:{cfg['hru_global']}", line0)
    line0 = re.sub(r"Subbasin:\d+", f"Subbasin:{cfg['subbasin']}", line0)
    line0 = re.sub(r"HRU:\d+(?= Luse)", f"HRU:{cfg['hru_in_sub']}", line0)
    line0 = re.sub(r"Luse:\S+", f"Luse:{cfg['luse_name']}", line0)
    line0 = re.sub(r"Soil:\s*\S+", f"Soil: {cfg['soil']}", line0)
    line0 = re.sub(r"Slope:\s*\S+", f"Slope: {cfg['slope']}", line0)
    out.append(line0)

    for line in header_lines[1:]:
        if re.search(r"\|\s*NROT", line):
            out.append(f"{nrot:16d}    | NROT: number of years of rotation")
        elif "| CN2:" in line and cfg.get("cn2") is not None:
            out.append(f"{cfg['cn2']:16.2f}    | CN2: Initial SCS CN II value")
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

    op_lines = []
    for r in calendar_rows:
        # ---- raw line: use verbatim ----
        if r.get("raw_line"):
            op_lines.append(r["raw_line"])
            continue

        code = parse_op(r["operation"])

        # ---- heat-unit-triggered operation ----
        if "heat_units" in r:
            op_lines.append(build_op_line_heat(code, r["heat_units"], cfg))
            continue

        # ---- normal month/day operation ----
        op_lines.append(build_op_line(code, r["month"], r["day"], r["amount"], cfg))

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
            f"slope={cfg['slope']}  soil={cfg['soil']}"
        )
        print(
            f"     crop={cfg['luse_name']}  CN2={cn2_msg}  "
            f"operations={len(op_lines)}  counter={counter}"
        )

"""Fixed-column formatters for .mgt operation lines."""


def fmt_plant(month, day, crop_id, phu):
    return (
        f" {month:2d} {day:2d}           1 {crop_id:4d}"
        f"{phu:>20.5f}   0.00     0.00000 0.00   0.00  0.00"
    )


def fmt_fert(month, day, fert_id, rate, surface_frac=0.80):
    return (
        f" {month:2d} {day:2d}           3 {fert_id:4d}"
        f"{rate:>20.5f}   {surface_frac:.2f}"
    )


def fmt_irrig(month, day, irr_no, amount, irr_sq=0.0, irr_fr=0.8, irr_ef=0.0, flag=5):
    return (
        f" {month:2d} {day:2d}           2 {irr_no:>8d}"
        f"{amount:>16.5f}   {irr_sq:.2f}     {irr_fr:.5f} {irr_ef:.2f}"
        f"                        {flag}"
    )


def fmt_harvest_kill(month, day, harv_id=0.0):
    return f" {month:2d} {day:2d}           5                  {harv_id:.5f}"


def fmt_harvest_only(month, day, harv_id=0, hi=0.55, flag=0.0):
    return f" {month:2d} {day:2d}           7 {harv_id:>8d}" f"{hi:>16.5f}   {flag:.2f}"


def build_op_line(op_code, month, day, amount, cfg):
    """Dispatch one calendar row → one .mgt operation line.
    Reads per-crop values from cfg: fert_id, harvest_hi, harvest_rate.
    """
    if op_code == 1:
        return fmt_plant(month, day, cfg["crop_id"], cfg["phu"])

    if op_code == 2:
        amt = amount if amount is not None else 0.0
        return fmt_irrig(month, day, cfg["irr_no"], amt)

    if op_code == 3:
        # fert_id is per-crop (defaults to 4)
        fert_id = cfg.get("fert_id", 4)
        fert_rate = cfg.get("fert_rate", 300.0)
        fert_frac = cfg.get("fert_surface_frac", 0.80)
        return fmt_fert(month, day, fert_id, fert_rate, fert_frac)

    if op_code == 5:
        return fmt_harvest_kill(month, day)

    if op_code == 6:
        till_id = int(amount) if amount is not None else 1
        return f" {month:2d} {day:2d}           6 {till_id:4d}"

    if op_code == 7:
        # harvest-only: HI is per-crop (defaults to 0.55)
        hi = cfg.get("harvest_hi", 0.55)
        return fmt_harvest_only(month, day, hi=hi)

    raise ValueError(f"Unsupported op code {op_code}")

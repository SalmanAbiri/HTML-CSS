"""Fixed-column formatters for .mgt operation lines."""


# =================================================================
# Normal (month/day) formatters
# =================================================================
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


# =================================================================
# Heat-unit-triggered formatters (FODB, CRDY, CRWO)
# =================================================================
def fmt_plant_heat(heat_units, crop_id, phu):
    #          0.150  1  131          1800.00000   0.00     0.00000 0.00   0.00  0.00
    return (
        f"{heat_units:>15.3f}  1 {crop_id:>4d}"
        f"{phu:>20.5f}   0.00     0.00000 0.00   0.00  0.00"
    )


def fmt_auto_fert_init_heat(heat_units, field_0=1, field_1=0.75000):
    #          0.010 11    1             0.75000   0.00     0.00000 0.00   0.00
    return (
        f"{heat_units:>15.3f} 11 {field_0:4d}"
        f"             {field_1:>7.5f}   0.00     0.00000 0.00   0.00"
    )


def fmt_harvest_kill_heat(heat_units, harv_id=0.0):
    #          1.200  5                  0.00000
    return f"{heat_units:>15.3f}  5                  {harv_id:.5f}"


# =================================================================
# Dispatchers
# =================================================================
def build_op_line(op_code, month, day, amount, cfg):
    """Dispatch one calendar row → one .mgt operation line (month/day form)."""
    if op_code == 1:
        return fmt_plant(month, day, cfg["crop_id"], cfg["phu"])

    if op_code == 2:
        amt = amount if amount is not None else 0.0
        return fmt_irrig(month, day, cfg["irr_no"], amt)

    if op_code == 3:
        # Skip fertilizer for crops that don't receive it
        if not cfg.get("crop_gets_fert", True):
            return None

        fert_id = cfg.get("fert_id", 4)
        if cfg.get("fert_rate") is not None:
            fert_rate = cfg["fert_rate"]
        elif amount is not None:
            fert_rate = amount
        else:
            fert_rate = 300.0
        fert_frac = cfg.get("fert_surface_frac", 0.80)
        return fmt_fert(month, day, fert_id, fert_rate, fert_frac)

    if op_code == 5:
        return fmt_harvest_kill(month, day)

    if op_code == 6:
        till_id = int(amount) if amount is not None else 1
        return f" {month:2d} {day:2d}           6 {till_id:4d}"

    if op_code == 7:
        hi = cfg.get("harvest_hi", 0.55)
        return fmt_harvest_only(month, day, hi=hi)

    raise ValueError(f"Unsupported op code {op_code}")


def build_op_line_heat(op_code, heat_units, cfg):
    """Dispatch one calendar row → one .mgt operation line (heat-unit form)."""
    if op_code == 1:  # plant
        return fmt_plant_heat(heat_units, cfg["crop_id"], cfg["phu"])

    if op_code == 3:  # fertilizer via heat units (rare)
        if not cfg.get("crop_gets_fert", True):
            return None
        # existing logic... or fall through
        raise ValueError("Fertilizer by heat-units not implemented")

    if op_code == 11:  # auto fertilizing initialize
        return fmt_auto_fert_init_heat(heat_units, field_0=1, field_1=0.75)

    if op_code == 5:  # harvest and kill
        return fmt_harvest_kill_heat(heat_units)

    raise ValueError(f"Unsupported heat-unit op code {op_code}")

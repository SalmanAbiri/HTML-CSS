"""Batch test run: generate <name>_test.mgt for every HRU in HRU_LIST,
using a single shared template file."""

from pathlib import Path

from .config import CROPS, LUSE_TO_CROP, CROP_OVERRIDES, CROP_HEADER_OVERRIDES
from .builder import build_mgt


def lookup_cn2(luse_code, soil_code, cn2_lookup):
    return cn2_lookup.get((luse_code, soil_code))


def run_test_batch(
    hrus,
    excel_crops,
    cn2_lookup,
    template_path="template_BARL.mgt",
    out_dir=".",
    fert_id=4,
    irr_no=3,
    verbose_skips=True,
):
    """
    For each HRU: read its own crop from Luse, build a new .mgt
    from the shared template, write <filename>_test.mgt.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tpl = Path(template_path)
    if not tpl.exists():
        raise FileNotFoundError(
            f"Template not found: {tpl.resolve()}\n"
            f"Put the shared .mgt template here, or pass --template path."
        )

    ok, skipped = 0, 0
    skip_reasons = {}

    for h in hrus:
        luse = h["luse"]
        crop_name = LUSE_TO_CROP.get(luse)

        # ---- resolve crop name from Luse ----
        if crop_name is None:
            reason = f"no crop mapped for Luse {luse}"
            skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
            if verbose_skips:
                print(f"[SKIP] {h['filename']}: {reason}")
            skipped += 1
            continue

        # ---- check Excel calendar exists ----
        if crop_name not in excel_crops:
            reason = f"no calendar for {crop_name!r} in Excel sheet"
            skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
            if verbose_skips:
                print(f"[SKIP] {h['filename']}: {reason}")
            skipped += 1
            continue

        # ---- check CROP_ID / PHU are known ----
        crop_info = CROPS[crop_name]
        if crop_info["crop_id"] is None or crop_info["phu"] is None:
            reason = f"CROP_ID/PHU unknown for {crop_name!r}"
            skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
            if verbose_skips:
                print(f"[SKIP] {h['filename']}: {reason}")
            skipped += 1
            continue

        # ---- CN2 from lookup ----
        cn2 = lookup_cn2(luse, h["soil"], cn2_lookup)

        crop_overrides = CROP_OVERRIDES.get(crop_name, {})
        cfg = {
            "crop_id": crop_info["crop_id"],
            "phu": crop_info["phu"],
            "cn2": cn2,
            "fert_id": fert_id,
            "irr_no": irr_no,
            "luse_name": luse,
            "subbasin": h["subbasin"],
            "hru_global": h["hru_global"],
            "hru_in_sub": h["hru_in_sub"],
            "slope": h["slope"],
            "soil": h["soil"],
        }
        cfg.update(CROP_OVERRIDES.get(crop_name, {}))
        cfg["header_overrides"] = CROP_HEADER_OVERRIDES.get(crop_name, {})

        out_name = h["filename"].replace(".mgt", "_test.mgt")
        out_path = out_dir / out_name

        try:
            build_mgt(tpl, excel_crops[crop_name], cfg, out_path)
            ok += 1
        except Exception as e:
            reason = f"{type(e).__name__}: {e}"
            skip_reasons[reason] = skip_reasons.get(reason, 0) + 1
            print(f"[FAIL] {h['filename']}: {e}")
            skipped += 1

    # ---- summary ----
    print("\n" + "=" * 60)
    print(f"BATCH DONE: {ok} written, {skipped} skipped")
    if skip_reasons:
        print("-" * 60)
        print("Skip / fail reasons:")
        for reason, count in sorted(skip_reasons.items(), key=lambda x: -x[1]):
            print(f"  {count:3d}×  {reason}")
    print("=" * 60)

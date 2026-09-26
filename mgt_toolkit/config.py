"""
Hardcoded configuration: defaults, CN2 lookup, crop table, HRU list.
"""

# =================================================================
# HARDCODED DEFAULTS
# =================================================================
DEFAULT_CROP = "coffee"
DEFAULT_SOIL = "Be69-3c-3021"
DEFAULT_SUBBASIN = 5
DEFAULT_HRU_GLOBAL = 36
DEFAULT_HRU_IN_SUB = 3
DEFAULT_SLOPE = "0-2"

# =================================================================
# Planting lag per subbasin (days)
# Applied to month/day crops only — heat-unit crops are unaffected.
# =================================================================
SUBBASIN_LAG = {
    1: 4,
    2: 3,
    3: 2,
    4: 1,
    5: 0,
    6: 1,
}

# =================================================================
# CN2 lookup:  (Luse code, Soil code) → CN2
# =================================================================
CN2_LOOKUP = {
    # ------------------------------------------------------------
    # BARL — 2 soils, complete
    # ------------------------------------------------------------
    ("BARL", "Be69-3c-3021"): 81,  # SWAT source
    ("BARL", "Ge34-3a-3064"): 81,  # SWAT source
    ("BARL", "Bk37-2-3c-3025"): 81,  # calculated — mean of BARL rows
    # ------------------------------------------------------------
    # COFF — 2 soils, complete
    # ------------------------------------------------------------
    ("COFF", "Be69-3c-3021"): 77,  # SWAT source
    ("COFF", "Ge34-3a-3064"): 77,  # SWAT source
    ("COFF", "Bk37-2-3c-3025"): 77,  # calculated — mean of COFF rows
    # ------------------------------------------------------------
    # CRDY — 2 soils, complete
    # ------------------------------------------------------------
    ("CRDY", "Be69-3c-3021"): 85,  # SWAT source
    ("CRDY", "Ge34-3a-3064"): 85,  # SWAT source
    ("CRDY", "Bk37-2-3c-3025"): 85,  # calculated — mean of CRDY rows
    # ------------------------------------------------------------
    # CRWO — 2 soils, complete
    # ------------------------------------------------------------
    ("CRWO", "Be69-3c-3021"): 78,  # SWAT source
    ("CRWO", "Ge34-3a-3064"): 78,  # SWAT source
    ("CRWO", "Bk37-2-3c-3025"): 78,  # calculated — mean of CRWO rows
    # ------------------------------------------------------------
    # FODB — 2 soils, complete
    # ------------------------------------------------------------
    ("FODB", "Be69-3c-3021"): 77,  # SWAT source
    ("FODB", "Ge34-3a-3064"): 77,  # SWAT source
    ("FODB", "Bk37-2-3c-3025"): 77,  # calculated — mean of FODB rows
    # ------------------------------------------------------------
    # ORAN — 2 soils, complete
    # ------------------------------------------------------------
    ("ORAN", "Be69-3c-3021"): 77,  # SWAT source
    ("ORAN", "Ge34-3a-3064"): 77,  # SWAT source
    ("ORAN", "Bk37-2-3c-3025"): 77,  # calculated — mean of ORAN rows
    # ------------------------------------------------------------
    # RICE — 2 soils, complete
    # ------------------------------------------------------------
    ("RICE", "Bk37-2-3c-3025"): 84,  # SWAT source
    ("RICE", "Ge34-3a-3064"): 81,  # SWAT source
    ("RICE", "Be69-3c-3021"): 82,  # calculated — mean of RICE rows (84, 81)
    # ------------------------------------------------------------
    # SOYB — 2 soils, complete
    # ------------------------------------------------------------
    ("SOYB", "Bk37-2-3c-3025"): 89,  # SWAT source
    ("SOYB", "Ge34-3a-3064"): 85,  # SWAT source
    ("SOYB", "Be69-3c-3021"): 87,  # calculated — mean of SOYB rows (89, 85)
    # ------------------------------------------------------------
    # SWHT — 2 soils, complete
    # ------------------------------------------------------------
    ("SWHT", "Be69-3c-3021"): 81,  # SWAT source
    ("SWHT", "Ge34-3a-3064"): 81,  # SWAT source
    ("SWHT", "Bk37-2-3c-3025"): 81,  # calculated — mean of SWHT rows
    # ------------------------------------------------------------
    # URMD — 1 soil, complete
    # ------------------------------------------------------------
    ("URMD", "Ge34-3a-3064"): 72,  # SWAT source
    ("URMD", "Be69-3c-3021"): 72,  # calculated — only URMD entry
    ("URMD", "Bk37-2-3c-3025"): 72,  # calculated — only URMD entry
}

# =================================================================
# HARDCODED CROP TABLE
# =================================================================
CROPS = {
    "barley": {"luse": "BARL", "crop_id": 31, "phu": 1237.24976},
    "coffee": {"luse": "COFF", "crop_id": 104, "phu": 1800.00000},
    "orange": {"luse": "ORAN", "crop_id": 109, "phu": 1800.00000},
    "rice": {"luse": "RICE", "crop_id": 33, "phu": 1635.70020},
    "soybean": {"luse": "SOYB", "crop_id": 33, "phu": 1635.70020},
    "spring wheat": {"luse": "SWHT", "crop_id": 27, "phu": 1312.24976},
    "tea": {"luse": "TEAS", "crop_id": None, "phu": None},
    "fodder": {"luse": "FODB", "crop_id": 131, "phu": 1800.00000},
    "cropland dry": {"luse": "CRDY", "crop_id": 122, "phu": 1800.00000},
    "cropland woody": {"luse": "CRWO", "crop_id": 126, "phu": 1800.00000},
    "urban medium": {"luse": "URMD", "crop_id": 40, "phu": 1268.00000},  # NEW
}
CROPS_WITHOUT_FERT = {
    "fodder",
    "cropland dry",
    "cropland woody",
    "urban medium",
}

# Reverse lookup:  Luse code → crop name
LUSE_TO_CROP = {v["luse"]: k for k, v in CROPS.items()}

# =================================================================
# Per-crop overrides (anything not in this table uses the global default)
# =================================================================
CROP_OVERRIDES = {
    "orange": {
        "fert_id": 2,  # <-- orange uses FERT_ID 2, not 4
        "harvest_hi": 0.85,  # <-- harvest-only efficiency for orange
    },
    # add more crops here as you discover them
}

# =================================================================
# Per-crop header overrides — for header fields other than CN2
# These are applied in patch_header() when building the .mgt.
# =================================================================
CROP_HEADER_OVERRIDES = {
    "urban medium": {
        "IURBAN": 1,
        "URBLU": 2,
    },
    # add more crops here as needed
}

# =================================================================
# Aliases: whatever you write in the Excel `crop` column → the key
# used in CROPS.  Allows "FODB" or "fodder" to mean the same crop.
# =================================================================
CROP_ALIASES = {
    # Excel "crop" value  →  CROPS key
    "fodb": "fodder",
    "crdy": "cropland dry",
    "crwo": "cropland woody",
    "urmd": "urban medium",
}


def normalize_crop_name(name):
    """Turn whatever appears in Excel into the CROPS key."""
    n = str(name).strip().lower()
    return CROP_ALIASES.get(n, n)


# =================================================================
# Operation aliases → SWAT op code
# =================================================================
OP_ALIASES = {
    "plant": 1,
    "planting": 1,
    "begin growing season": 1,
    "plant/being growing season": 1,
    "being growing season": 1,
    "irrigation": 2,
    "irrigate": 2,
    "irr": 2,
    "fertilizer": 3,
    "fertilizing application": 3,
    "fert": 3,
    "fertilizer application": 3,
    "pesticide": 4,
    "pest": 4,
    "harvest and kill": 5,
    "kill": 5,
    "harvest only": 7,
    "tillage": 6,
    "till": 6,
    "auto fertilizing initialize": 11,
    "auto fertilize initialize": 11,
    "auto fertilizer initialize": 11,
    "auto fert init": 11,
}


MONTH_NAMES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "apirl": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


# =================================================================
# HRU LIST — paste your .mgt headers here (one filename + one
# ".mgt file Watershed HRU:.. Subbasin:.. HRU:.. Luse:.. Soil:.. Slope:.." line each)
# =================================================================
HRU_LIST = """
000010001.mgt
 .mgt file Watershed HRU:1 Subbasin:1 HRU:1 Luse:BARL Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010002.mgt
 .mgt file Watershed HRU:2 Subbasin:1 HRU:2 Luse:COFF Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010003.mgt
 .mgt file Watershed HRU:3 Subbasin:1 HRU:3 Luse:CRDY Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010004.mgt
 .mgt file Watershed HRU:4 Subbasin:1 HRU:4 Luse:CRWO Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010005.mgt
 .mgt file Watershed HRU:5 Subbasin:1 HRU:5 Luse:FODB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010006.mgt
 .mgt file Watershed HRU:6 Subbasin:1 HRU:6 Luse:ORAN Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010007.mgt
 .mgt file Watershed HRU:7 Subbasin:1 HRU:7 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010008.mgt
 .mgt file Watershed HRU:8 Subbasin:1 HRU:8 Luse:SOYB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000010009.mgt
 .mgt file Watershed HRU:9 Subbasin:1 HRU:9 Luse:SWHT Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020001.mgt
 .mgt file Watershed HRU:10 Subbasin:2 HRU:1 Luse:BARL Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020002.mgt
 .mgt file Watershed HRU:11 Subbasin:2 HRU:2 Luse:COFF Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020003.mgt
 .mgt file Watershed HRU:12 Subbasin:2 HRU:3 Luse:CRDY Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020004.mgt
 .mgt file Watershed HRU:13 Subbasin:2 HRU:4 Luse:CRWO Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020005.mgt
 .mgt file Watershed HRU:14 Subbasin:2 HRU:5 Luse:FODB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020006.mgt
 .mgt file Watershed HRU:15 Subbasin:2 HRU:6 Luse:ORAN Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020007.mgt
 .mgt file Watershed HRU:16 Subbasin:2 HRU:7 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020008.mgt
 .mgt file Watershed HRU:17 Subbasin:2 HRU:8 Luse:SOYB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000020009.mgt
 .mgt file Watershed HRU:18 Subbasin:2 HRU:9 Luse:SWHT Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030001.mgt
 .mgt file Watershed HRU:19 Subbasin:3 HRU:1 Luse:BARL Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030002.mgt
 .mgt file Watershed HRU:20 Subbasin:3 HRU:2 Luse:COFF Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030003.mgt
 .mgt file Watershed HRU:21 Subbasin:3 HRU:3 Luse:CRDY Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030004.mgt
 .mgt file Watershed HRU:22 Subbasin:3 HRU:4 Luse:CRWO Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030005.mgt
 .mgt file Watershed HRU:23 Subbasin:3 HRU:5 Luse:FODB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030006.mgt
 .mgt file Watershed HRU:24 Subbasin:3 HRU:6 Luse:ORAN Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030007.mgt
 .mgt file Watershed HRU:25 Subbasin:3 HRU:7 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030008.mgt
 .mgt file Watershed HRU:26 Subbasin:3 HRU:8 Luse:SOYB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000030009.mgt
 .mgt file Watershed HRU:27 Subbasin:3 HRU:9 Luse:SWHT Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040001.mgt
 .mgt file Watershed HRU:28 Subbasin:4 HRU:1 Luse:BARL Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040002.mgt
 .mgt file Watershed HRU:29 Subbasin:4 HRU:2 Luse:CRDY Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040003.mgt
 .mgt file Watershed HRU:30 Subbasin:4 HRU:3 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040004.mgt
 .mgt file Watershed HRU:31 Subbasin:4 HRU:4 Luse:SOYB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040005.mgt
 .mgt file Watershed HRU:32 Subbasin:4 HRU:5 Luse:SWHT Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000040006.mgt
 .mgt file Watershed HRU:33 Subbasin:4 HRU:6 Luse:URMD Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050001.mgt
 .mgt file Watershed HRU:34 Subbasin:5 HRU:1 Luse:BARL Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050002.mgt
 .mgt file Watershed HRU:35 Subbasin:5 HRU:2 Luse:BARL Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050003.mgt
 .mgt file Watershed HRU:36 Subbasin:5 HRU:3 Luse:COFF Soil: Be69-3c-3021 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050004.mgt
 .mgt file Watershed HRU:37 Subbasin:5 HRU:4 Luse:COFF Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050005.mgt
 .mgt file Watershed HRU:38 Subbasin:5 HRU:5 Luse:COFF Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050006.mgt
 .mgt file Watershed HRU:39 Subbasin:5 HRU:6 Luse:CRDY Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050007.mgt
 .mgt file Watershed HRU:40 Subbasin:5 HRU:7 Luse:CRDY Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050008.mgt
 .mgt file Watershed HRU:41 Subbasin:5 HRU:8 Luse:CRWO Soil: Be69-3c-3021 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050009.mgt
 .mgt file Watershed HRU:42 Subbasin:5 HRU:9 Luse:CRWO Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050010.mgt
 .mgt file Watershed HRU:43 Subbasin:5 HRU:10 Luse:CRWO Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050011.mgt
 .mgt file Watershed HRU:44 Subbasin:5 HRU:11 Luse:FODB Soil: Be69-3c-3021 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050012.mgt
 .mgt file Watershed HRU:45 Subbasin:5 HRU:12 Luse:FODB Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050013.mgt
 .mgt file Watershed HRU:46 Subbasin:5 HRU:13 Luse:FODB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050014.mgt
 .mgt file Watershed HRU:47 Subbasin:5 HRU:14 Luse:FODB Soil: Ge34-3a-3064 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050015.mgt
 .mgt file Watershed HRU:48 Subbasin:5 HRU:15 Luse:ORAN Soil: Be69-3c-3021 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050016.mgt
 .mgt file Watershed HRU:49 Subbasin:5 HRU:16 Luse:ORAN Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050017.mgt
 .mgt file Watershed HRU:50 Subbasin:5 HRU:17 Luse:ORAN Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050018.mgt
 .mgt file Watershed HRU:51 Subbasin:5 HRU:18 Luse:RICE Soil: Bk37-2-3c-3025 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050019.mgt
 .mgt file Watershed HRU:52 Subbasin:5 HRU:19 Luse:RICE Soil: Bk37-2-3c-3025 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050020.mgt
 .mgt file Watershed HRU:53 Subbasin:5 HRU:20 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050021.mgt
 .mgt file Watershed HRU:54 Subbasin:5 HRU:21 Luse:SOYB Soil: Bk37-2-3c-3025 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050022.mgt
 .mgt file Watershed HRU:55 Subbasin:5 HRU:22 Luse:SOYB Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050023.mgt
 .mgt file Watershed HRU:56 Subbasin:5 HRU:23 Luse:SWHT Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000050024.mgt
 .mgt file Watershed HRU:57 Subbasin:5 HRU:24 Luse:SWHT Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060001.mgt
 .mgt file Watershed HRU:58 Subbasin:6 HRU:1 Luse:COFF Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060002.mgt
 .mgt file Watershed HRU:59 Subbasin:6 HRU:2 Luse:COFF Soil: Ge34-3a-3064 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060003.mgt
 .mgt file Watershed HRU:60 Subbasin:6 HRU:3 Luse:CRWO Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060004.mgt
 .mgt file Watershed HRU:61 Subbasin:6 HRU:4 Luse:CRWO Soil: Ge34-3a-3064 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060005.mgt
 .mgt file Watershed HRU:62 Subbasin:6 HRU:5 Luse:FODB Soil: Be69-3c-3021 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060006.mgt
 .mgt file Watershed HRU:63 Subbasin:6 HRU:6 Luse:FODB Soil: Be69-3c-3021 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060007.mgt
 .mgt file Watershed HRU:64 Subbasin:6 HRU:7 Luse:FODB Soil: Ge34-3a-3064 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060008.mgt
 .mgt file Watershed HRU:65 Subbasin:6 HRU:8 Luse:ORAN Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060009.mgt
 .mgt file Watershed HRU:66 Subbasin:6 HRU:9 Luse:ORAN Soil: Ge34-3a-3064 Slope: 2-9999 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
000060010.mgt
 .mgt file Watershed HRU:67 Subbasin:6 HRU:10 Luse:RICE Soil: Ge34-3a-3064 Slope: 0-2 6/26/2026 12:00:00 AM ArcSWAT 2012.10_3.19
"""

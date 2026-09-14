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
# CN2 lookup:  (Luse code, Soil code) → CN2
# =================================================================
CN2_LOOKUP = {
    ("BARL", "Be69-3c-3021"): 81,
    ("BARL", "Ge34-3a-3064"): 81,
    ("COFF", "Be69-3c-3021"): 77,
    ("COFF", "Ge34-3a-3064"): 77,
    ("CRDY", "Be69-3c-3021"): 85,
    ("CRDY", "Ge34-3a-3064"): 85,
    ("CRWO", "Be69-3c-3021"): 78,
    ("CRWO", "Ge34-3a-3064"): 78,
    ("FODB", "Be69-3c-3021"): 77,
    ("FODB", "Ge34-3a-3064"): 77,
    ("ORAN", "Be69-3c-3021"): 77,
    ("ORAN", "Ge34-3a-3064"): 77,
    ("RICE", "Bk37-2-3c-3025"): 84,
    ("RICE", "Ge34-3a-3064"): 81,
    ("SOYB", "Bk37-2-3c-3025"): 89,
    ("SOYB", "Ge34-3a-3064"): 85,
    ("SWHT", "Be69-3c-3021"): 81,
    ("SWHT", "Ge34-3a-3064"): 81,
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
    "fodder": {"luse": "FODB", "crop_id": 131, "phu": 1800.00000},  # confirmed
    "cropland dry": {"luse": "CRDY", "crop_id": 122, "phu": 1800.00000},  # need crop_id
    "cropland woody": {
        "luse": "CRWO",
        "crop_id": 126,
        "phu": 1800.00000,
    },  # need crop_id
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
# Aliases: whatever you write in the Excel `crop` column → the key
# used in CROPS.  Allows "FODB" or "fodder" to mean the same crop.
# =================================================================
CROP_ALIASES = {
    # Excel "crop" value  →  CROPS key
    "fodb": "fodder",
    "crdy": "cropland dry",
    "crwo": "cropland woody",
    # add more as needed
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
"""

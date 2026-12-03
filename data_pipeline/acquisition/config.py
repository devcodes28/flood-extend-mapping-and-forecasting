"""Central config for Phase 1. Edit GEE_PROJECT and refine AOI before exporting."""

GEE_PROJECT = "flood-mapping-516609"   # your Google Cloud / GEE project

# Approximate Pamba basin + Kuttanad outlet region: [west, south, east, north].
# REFINE with the real basin polygon (see gee_spatial.py --basin-check).
AOI_BBOX = [76.35, 9.10, 77.25, 9.55]

# Common export grid: UTM 43N covers Kerala, keeps all layers aligned.
EXPORT_CRS = "EPSG:32643"
EXPORT_SCALE = 10  # metres

# Flood events. pre = dry baseline, event = peak inundation window, post = recession.
# Dates are starting guesses; check actual S1/S2 acquisition dates in the printed report.
EVENTS = {
    "2018_aug": {
        "pre":   ("2018-07-01", "2018-08-08"),
        "event": ("2018-08-14", "2018-08-24"),
        "post":  ("2018-09-01", "2018-09-30"),
    },
    "2019_aug": {
        "pre":   ("2019-07-01", "2019-08-05"),
        "event": ("2019-08-08", "2019-08-18"),
        "post":  ("2019-08-25", "2019-09-15"),
    },
    "2021_oct": {
        "pre":   ("2021-09-15", "2021-10-12"),
        "event": ("2021-10-15", "2021-10-25"),
        "post":  ("2021-11-01", "2021-11-20"),
    },
}

# Temporal branch period (check against CWC availability, then adjust).
RAIN_START = "2010-01-01"
RAIN_END = "2023-12-31"
IMD_START_YEAR = 2010
IMD_END_YEAR = 2023

DRIVE_FOLDER = "pamba_flood_raw"

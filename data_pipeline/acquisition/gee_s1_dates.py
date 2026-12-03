import ee
from config import *
from gee_spatial import export, aoi, init

DATES = [
    ("2018-08-09", "DESCENDING"),
    ("2018-08-27", "DESCENDING"),
    ("2018-08-27", "ASCENDING"),
]

init()
region = aoi()
for d, orbit in DATES:
    start = ee.Date(d)
    col = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(region)
           .filterDate(start, start.advance(1, "day"))
           .filter(ee.Filter.eq("instrumentMode", "IW"))
           .filter(ee.Filter.eq("orbitProperties_pass", orbit))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
           .select(["VV", "VH"]))
    n = col.size().getInfo()
    print(d, orbit, n, "scenes")
    if n:
        export(col.mosaic().clip(region).float(),
               f"s1_{d.replace('-', '')}_{orbit[:3].lower()}", region)
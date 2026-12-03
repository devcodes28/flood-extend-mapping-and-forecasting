import ee
from config import *

ee.Initialize(project=GEE_PROJECT)
region = ee.Geometry.Rectangle(AOI_BBOX)
col = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(region)
       .filterDate("2018-07-25", "2018-09-10")
       .filter(ee.Filter.eq("instrumentMode", "IW")))
for orbit in ["ASCENDING", "DESCENDING"]:
    c = col.filter(ee.Filter.eq("orbitProperties_pass", orbit))
    days = c.map(lambda i: ee.Feature(None, {"d": i.date().format("YYYY-MM-dd")})).aggregate_array("d").getInfo()
    print(orbit, sorted(set(days)))
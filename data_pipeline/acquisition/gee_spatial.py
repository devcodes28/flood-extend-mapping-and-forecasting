"""Export spatial-branch rasters from Google Earth Engine to Google Drive.

Usage:
  python data_pipeline/acquisition/gee_spatial.py --auth          # first time only
  python data_pipeline/acquisition/gee_spatial.py --static        # DEM, slope, land cover
  python data_pipeline/acquisition/gee_spatial.py --events        # S1 + S2 for every event in config
  python data_pipeline/acquisition/gee_spatial.py --events --only 2018_aug
"""
import argparse
import ee
from config import *


def init():
    ee.Initialize(project=GEE_PROJECT)


def aoi():
    return ee.Geometry.Rectangle(AOI_BBOX)


def export(img, name, region):
    task = ee.batch.Export.image.toDrive(
        image=img, description=name, fileNamePrefix=name,
        folder=DRIVE_FOLDER, region=region, crs=EXPORT_CRS,
        scale=EXPORT_SCALE, maxPixels=1e10, fileFormat="GeoTIFF",
    )
    task.start()
    print(f"  started: {name}")


# ---------- Static layers ----------
def export_static():
    region = aoi()
    dem = ee.Image("USGS/SRTMGL1_003").resample("bilinear").clip(region)
    slope = ee.Terrain.slope(dem).rename("slope")
    export(dem.rename("elevation").addBands(slope).float(), "static_dem_slope", region)

    # ESA WorldCover: v100 = 2020, v200 = 2021. Classes: 10 tree, 40 crop, 50 built, 80 water...
    lulc = ee.ImageCollection("ESA/WorldCover/v100").first().select("Map").rename("lulc")
    export(lulc.clip(region).toUint8(), "static_lulc_worldcover2020", region)


# ---------- Sentinel-1 ----------
def s1_collection(start, end, region):
    return (ee.ImageCollection("COPERNICUS/S1_GRD")
            .filterBounds(region).filterDate(start, end)
            .filter(ee.Filter.eq("instrumentMode", "IW"))
            .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
            .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
            .select(["VV", "VH"]))


def export_s1(tag, phase, dates, region):
    for orbit in ["ASCENDING", "DESCENDING"]:
        col = s1_collection(*dates, region).filter(ee.Filter.eq("orbitProperties_pass", orbit))
        n = col.size().getInfo()
        if n == 0:
            continue
        acq = col.aggregate_array("system:time_start").getInfo()
        days = sorted({ee.Date(t).format("YYYY-MM-dd").getInfo() for t in acq})
        print(f"  S1 {tag}/{phase}/{orbit}: {n} scenes, dates={days}")
        # Median across scenes of the SAME orbit direction (keeps incidence angle consistent).
        img = col.median().clip(region).float()
        export(img, f"s1_{tag}_{phase}_{orbit[:3].lower()}", region)


# ---------- Sentinel-2 ----------
def s2_masked(start, end, region):
    sr = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
          .filterBounds(region).filterDate(start, end)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 70)))
    if sr.size().getInfo() > 0:
        def mask(i):
            scl = i.select("SCL")
            bad = scl.eq(3).Or(scl.eq(8)).Or(scl.eq(9)).Or(scl.eq(10)).Or(scl.eq(11))
            return i.updateMask(bad.Not())
        return sr.map(mask), "L2A"
    # Fallback: L2A is patchy over India before ~late 2018, so use L1C TOA.
    toa = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
           .filterBounds(region).filterDate(start, end)
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 70)))
    def mask_qa(i):
        qa = i.select("QA60")
        clear = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return i.updateMask(clear)
    return toa.map(mask_qa), "L1C"


def export_s2(tag, phase, dates, region):
    col, level = s2_masked(*dates, region)
    n = col.size().getInfo()
    print(f"  S2 {tag}/{phase}: {n} scenes ({level})")
    if n == 0:
        print("    -> none usable (monsoon cloud). Rely on SAR for this window.")
        return
    bands = ["B2", "B3", "B4", "B8", "B11", "B12"]
    img = col.select(bands).median().clip(region).float()
    export(img, f"s2_{tag}_{phase}_{level.lower()}", region)


def export_events(only=None):
    region = aoi()
    for tag, phases in EVENTS.items():
        if only and tag != only:
            continue
        print(f"Event {tag}")
        for phase, dates in phases.items():
            export_s1(tag, phase, dates, region)
            export_s2(tag, phase, dates, region)


def basin_check():
    """Print the HydroSHEDS level-8 basins intersecting the AOI so you can pick the Pamba polygon."""
    b = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_8").filterBounds(aoi())
    print(b.aggregate_array("HYBAS_ID").getInfo())
    print("Area (km2):", b.aggregate_array("SUB_AREA").getInfo())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--auth", action="store_true")
    p.add_argument("--static", action="store_true")
    p.add_argument("--events", action="store_true")
    p.add_argument("--basin-check", action="store_true")
    p.add_argument("--only", default=None)
    a = p.parse_args()
    if a.auth:
        ee.Authenticate()
    init()
    if a.basin_check:
        basin_check()
    if a.static:
        export_static()
    if a.events:
        export_events(a.only)
    print("Monitor tasks at https://code.earthengine.google.com/tasks")

"""Basin-mean hourly rainfall time series from GEE (ERA5-Land, optionally GPM IMERG).

Exports one CSV per year to Drive (avoids element-count limits).
Usage:
  python data_pipeline/acquisition/gee_rainfall.py --source era5
  python data_pipeline/acquisition/gee_rainfall.py --source imerg
"""
import argparse
import ee
from config import *

SOURCES = {
    # total_precipitation_hourly is in metres per hour -> *1000 for mm/h
    "era5":  dict(col="ECMWF/ERA5_LAND/HOURLY", band="total_precipitation_hourly", mult=1000, scale=11132),
    # IMERG V07 half-hourly, mm/h -> verify the collection ID in the GEE catalog if this errors
    "imerg": dict(col="NASA/GPM_L3/IMERG_V07", band="precipitation", mult=1, scale=11132),
}


def run(source):
    ee.Initialize(project=GEE_PROJECT)
    cfg = SOURCES[source]
    region = ee.Geometry.Rectangle(AOI_BBOX)
    y0, y1 = int(RAIN_START[:4]), int(RAIN_END[:4])
    for year in range(y0, y1 + 1):
        col = (ee.ImageCollection(cfg["col"]).filterDate(f"{year}-01-01", f"{year+1}-01-01")
               .select(cfg["band"]))

        def stat(img):
            m = img.multiply(cfg["mult"]).reduceRegion(
                ee.Reducer.mean(), region, cfg["scale"], maxPixels=1e9).get(cfg["band"])
            return ee.Feature(None, {"time": img.date().format("YYYY-MM-dd HH:mm"), "precip_mm": m})

        fc = col.map(stat)
        ee.batch.Export.table.toDrive(
            collection=fc, description=f"rain_{source}_{year}",
            fileNamePrefix=f"rain_{source}_{year}", folder=DRIVE_FOLDER,
            fileFormat="CSV", selectors=["time", "precip_mm"]).start()
        print("started", source, year)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", choices=SOURCES, default="era5")
    run(p.parse_args().source)

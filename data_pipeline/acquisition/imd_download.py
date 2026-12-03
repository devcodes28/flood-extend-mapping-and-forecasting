"""Download IMD 0.25-degree gridded DAILY rainfall and subset to the AOI.
Daily only: use it as a baseline / validation of ERA5-Land and IMERG, not for sub-daily horizons.
"""
import imdlib as imd
from config import *

OUT = "data/raw/rainfall/imd"

if __name__ == "__main__":
    data = imd.get_data("rain", IMD_START_YEAR, IMD_END_YEAR, fn_format="yearwise", file_dir=OUT)
    ds = data.get_xarray()
    w, s, e, n = AOI_BBOX
    # pad by one grid cell so edge cells are kept
    sub = ds.sel(lon=slice(w - 0.25, e + 0.25), lat=slice(s - 0.25, n + 0.25))
    sub = sub.where(sub.rain != -999.0)
    sub.to_netcdf(f"{OUT}/imd_rain_pamba_{IMD_START_YEAR}_{IMD_END_YEAR}.nc")
    print(sub)

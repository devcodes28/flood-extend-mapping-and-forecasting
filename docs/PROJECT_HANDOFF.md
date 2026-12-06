# Project handoff: Flood Extent Mapping and Discharge Forecasting (Pamba Basin)

**For the next assistant:** you are taking over a student project mid-way. Read this whole file, then continue from
"What to do next". The user is an undergraduate/postgraduate student (CSE, TKM College of Engineering, Kollam, Kerala).
Preferences: plain language, exact Windows PowerShell / Colab commands, small steps, and a clear
**"Git checkpoint"** note whenever something should be committed.

Status date: 6 Dec 2026. Repo: `github.com/devcodes28/flood-extend-mapping-and-forecasting` (private; the folder name
contains the typo "extend", kept on purpose).

---

## 1. Project goal (from the approved proposal)

Decoupled dual-output deep learning framework for the Pamba River Basin (Pathanamthitta, Kerala):

| Branch | Model | Input | Output | Metrics |
|---|---|---|---|---|
| Spatial | U-Net (CNN) | Sentinel-1 SAR, Sentinel-2 optical, SRTM DEM + slope, land cover | pixel-wise flood extent map | IoU, Dice, Precision, Recall |
| Temporal | LSTM | gridded rainfall + gauge discharge history | discharge (m3/s) 6 to 24 h ahead | NSE, RMSE, MAE, R2 |

Rules from the proposal: chronological/leak-free splits, no flattening of spatial and temporal features together,
labels for the spatial branch come from satellite water-thresholding, aim to test generalisation to ungauged
locations. SDGs 9, 11, 13. Software stack named in the proposal: Python, GEE API, TensorFlow/PyTorch (we chose
**PyTorch**), QGIS. Guide: Dr. Anantha Padmanabhan N K.

## 2. Working environment

- **Code is written and committed in VS Code on Windows (PowerShell).** Repo lives under
  `C:\Users\<user>\OneDrive\Documents\Projects\flood-extend-mapping-and-forecasting`. OneDrive can sync/corrupt
  large files and `.git`; moving the repo to e.g. `C:\Projects\` was recommended but is not confirmed done.
- **Heavy work runs in Google Colab** (T4 GPU, free tier; runtime can disconnect at any time). Colab clones the
  private repo with a **read-only fine-grained GitHub token** (entered with `getpass`, never stored), so
  **commits happen only in VS Code**; Colab only does `!git pull`.
- **Everything that must survive a disconnect is stored on Google Drive**:
  - `MyDrive/pamba_flood_raw/` : the 12 raw GeoTIFFs from Earth Engine
  - `MyDrive/pamba_flood_processed/flood_masks/` : label masks + `label_stats.json`
  - `MyDrive/pamba_flood_processed/tiles/` : the training tiles (see section 6)
- GEE Cloud project ID: `flood-mapping-516609` (registered, Earth Engine API enabled, non-commercial/academic).
  `GEE_PROJECT` is set in `data_pipeline/acquisition/config.py`. (A hidden tab character once broke this value.)
- Colab session setup cells (re-run after every reconnect): mount Drive; clone repo with token; `pip install -q rasterio
  geopandas`; symlink Drive rasters into the repo layout (`s1_*` to `data/raw/spatial/sentinel1`, `s2_*` to
  `sentinel2`, `static_dem*` to `dem`, `static_lulc*` to `lulc`); `!git pull`.
- Colab local files (e.g. `docs/figures/*.png`, `docs/data_inventory.csv` written inside Colab) are lost on
  disconnect unless copied to Drive or committed from the laptop.

## 3. Repo layout and what exists

Full folder skeleton was created (data, data_pipeline, ml, models, experiments, backend, database, frontend,
dashboard, notebooks, tests, docs, deployment, qgis). Most folders only contain `.gitkeep`. Data and model files are
git-ignored (`.gitignore` blocks `data/**`, `*.tif`, `*.npy`, `*.nc`, weights).

Implemented and pushed:

| Path | Purpose |
|---|---|
| `data_pipeline/acquisition/config.py` | GEE project, AOI bbox, EPSG:32643, 10 m scale, event windows, rainfall period |
| `.../gee_spatial.py` | `--auth`, `--basin-check`, `--static`, `--events [--only 2018_aug]` exports to Drive |
| `.../gee_s1_dates.py` | exports single-date S1 scenes (9 Aug des, 27 Aug des/asc) |
| `.../list_s1_scenes.py` | prints S1 acquisition dates by orbit |
| `.../gee_rainfall.py` | hourly basin-mean rainfall CSVs (ERA5-Land, IMERG V07) to Drive. **Not run yet** |
| `.../imd_download.py` | IMD daily gridded rainfall via `imdlib`. **Not run yet** |
| `.../inventory.py` | scans `data/raw`, writes `docs/data_inventory.csv` |
| `data_pipeline/preprocessing/spatial/make_flood_masks.py` | speckle filter + change-detection flood labels |
| `data_pipeline/datasets/make_tiles.py` | 256x256 tiles, block-based geographic train/val/test split |
| `docs/cwc_data_request_template.md` | email template for CWC/state discharge data |
| `backend/app/main.py`, `docker-compose.yml`, `database/init/001_extensions.sql` | starter stubs only (FastAPI health route, PostGIS) |

Possibly **not yet committed** (ask the user / check `git status`): the Colab exploration notebook
(`notebooks/01_data_exploration/01_data_check.ipynb`), `docs/data_inventory.csv`, and this file.

## 4. Data acquired (Phase 1, complete for the spatial branch)

AOI box `[76.35, 9.10, 77.25, 9.55]` (lon/lat), approx 4,985 km2. It touches 16 HydroSHEDS level-8 basins (it is **not** the exact
Pamba basin polygon, which is about 2,235 km2; this is accepted for now). All 12 rasters share one grid:
**9914 x 5029 px, EPSG:32643, 10 m, bounds (648160, 1006180, 747300, 1056470)**, verified identical.
Missing pixels are **NaN**. About 1.2% is empty wedge corners from reprojection.

| File | Bands | Notes |
|---|---|---|
| `s1_2018_aug_pre_des` | VV, VH (dB) | July baseline, median of descending 4, 16, 28 Jul |
| `s1_20180809_des` | VV, VH | 9 Aug descending (used only as a control) |
| `s1_2018_aug_event_des` / `_asc` | VV, VH | 21 Aug |
| `s1_20180827_des` / `_asc` | VV, VH | 27 Aug |
| `s1_2018_aug_post_des` | VV, VH | median of descending 2, 14, 26 Sep |
| `s2_2018_aug_{pre,event,post}_l1c` | B2, B3, B4, B8, B11, B12 | **L1C TOA, scale 0-10000**; valid 74.5%, 71.1%, 98.5%; heavy residual cloud/haze (QA60 mask only) |
| `static_dem_slope` | elevation, slope | SRTM 30 m resampled; zeros = sea; some values < -5 m are artefacts |
| `static_lulc_worldcover2020` | class code | ESA WorldCover 2020 (10 tree, 40 crop, 50 built, 80 water, 90 herbaceous wetland...) |

Key scene findings:
- **No Sentinel-1 scene between 10 and 20 Aug 2018** (any orbit), so the **flood peak (about 15-17 Aug) was not imaged**.
  Flood labels describe the **recession stage** (21 and 27 Aug). Lower basin/Kuttanad stayed wet longer; upper
  basin (Pathanamthitta/Aranmula) drained faster and is under-represented.
- Descending has pre-flood baseline dates; ascending does not. **Use descending only for change detection.**
  Slight 2-slice mosaic seam line visible in single-date images.
- September is not a clean "dry" reference (water persisted, Kuttanad polders still dark).
- S2 is poor in monsoon; S1 is the primary input. Better cloud masking (GEE **Cloud Score+**) is possible but not done.
- **2019 and 2021 events were never checked** for S1 coverage (a coverage command was given, output never returned).
  A second-year event would allow a held-out-event test set.

## 5. Labels (Phase 2a, done)

`make_flood_masks.py` (VV only, Lee filter 5x5 on linear power, ENL 4.4). Frozen settings:
**water = VV < -15 dB, change = event - July baseline < -3 dB, slope <= 5 deg, remove features thinner than 3 px and
blobs < 50 px (0.5 ha)**. Label values: **1 flood, 0 dry, 255 ignore**. Ignore = no data, sea (DEM == 0, dilated),
WorldCover water (class 80), or already dark in the July baseline.

| Date | Flood km2 | % of usable |
|---|---|---|
| 9 Aug (control, not for training) | 10.4 | 0.24 |
| 21 Aug | 42.7 | 1.00 |
| 27 Aug | 24.8 | 0.58 |

Usable area 4,276 km2; ignored 710 km2 (sea 485, mapped water 316, dark in July 513, union 643, rest = NaN corners;
only **105 km2 is ignored purely because it was already dark in July**, more than twice the labelled flood area,
mostly Kuttanad paddy polders). Sensitivity: change threshold -2/-4 dB moves flood areas by about 4% (21 Aug 43.3/41.5;
27 Aug 25.3/24.0; control 10.8/9.6), so the **water threshold (`--water-db`), not the change threshold, is the real
knob**. Otsu per image was about -14 to -16 dB for VV. VH is near the noise floor and unreliable for water.

Interpretation and caveats to carry into the report:
- Labels = "open-water inundation newly visible relative to July". They **under-count true flooding** (recession-stage
  images; flooded vegetation/rubber/coconut and urban areas do not go dark in SAR; July-dark polders ignored).
- Control (9 Aug) is roughly 25% of the 21 Aug area at every threshold: probably partly real early flooding after the
  8 Aug rain, partly noise; unresolvable with current data.
- Labels are a rule, not ground truth. A model fed both event and baseline SAR can just relearn the rule
  (circular). Evaluation against an independent reference is needed (Sentinel-2 MNDWI over clear Kuttanad pixels in
  the event composite; Copernicus EMS / ISRO-NRSC 2018 Kerala flood maps if obtainable).

## 6. Tiles (Phase 2b, done; output on Drive)

`make_tiles.py --masks <flood_masks> --out <tiles>`; defaults: tile 256, block 768 px, train stride 128, eval stride
256, keep 30% of non-flood training tiles, seed 42, 21 Aug + 27 Aug as the two "events" (same location always in the
same split), tiles of different splits kept at least 128 px apart, normalisation stats from train only.

Files in `tiles/`: `{train,val,test}_x.npy` (float16, `[N, 7, 256, 256]`, NaN kept, **not normalised**),
`{split}_y.npy` (uint8, 0/1/255), `{split}_meta.csv`, `norm_stats.json`, `meta.json`, `split_map.png`.
Channel order: `vv_event, vh_event, vv_base, vh_base, elevation, slope, lulc`. `lulc` holds class codes (categorical:
one-hot, never normalise).

| Split | Blocks | Tiles | Tiles with flood | Flood km2 (both dates) | Share |
|---|---|---|---|---|---|
| train | 60 | 764 | 253 | 44.2 | 69.2% |
| val | 13 | 148 | 24 | 9.7 | 15.1% |
| test | 12 | 178 | 42 | 10.0 | 15.7% |

Val and test have few flood tiles (24 and 42), so metrics will be noisy: report with caution, consider several seeds
or block cross-validation. Class imbalance is strong (flood about 1% of pixels). `split_map.png` was not yet reviewed.

## 7. Known problems and lessons

- Hidden tab in `GEE_PROJECT` caused `InvalidHeader`; API enablement and project registration were needed.
- Drive/OneDrive: keep large rasters out of the OneDrive-synced repo, or move the repo.
- Colab disconnects: write all outputs to Drive, checkpoint every epoch, copy tiles from Drive to `/content` before
  training (Drive is slow for many small reads).
- Colab token is read-only by design.

## 8. What to do next

**A. U-Net notebook (next task).** PyTorch, runs on Colab T4.
1. Copy `tiles/` from Drive to `/content/tiles` at session start.
2. Dataset class: memory-map `.npy`; normalise channels with `norm_stats.json`; `NaN -> 0` after normalising;
   one-hot the WorldCover codes (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100); joint random flip/rot90 on x and y.
3. Loss: Dice + BCE (or focal) **masked to ignore pixels where label == 255**. Metrics on the flood class only, over
   non-ignored pixels: IoU, Dice, Precision, Recall; pick the probability threshold on **val**, report once on **test**.
4. Baselines first: the SAR threshold rule itself, and a random forest on pixel features. Then ablations through channel
   groups: (a) event SAR only (`vv_event, vh_event`) (b) event + baseline SAR (c) + elevation, slope, land cover.
   Model (a) is the scientifically honest one (no access to the label rule). Optical (v2) only if time allows.
5. Save checkpoints and the log to Drive every epoch with resume support; fix seeds; record results in
   `experiments/results/tables`.
6. Plan to log failure cases (urban, vegetation, upper basin).

**B. Still open on the spatial side:** commit the notebook/inventory; review `split_map.png`; optional MNDWI spot check
and external flood-map comparison; check 2019/2021 S1 coverage (and a held-out-year test if feasible); optional
Cloud Score+ optical re-export; restrict to the exact Pamba basin polygon if needed; freeze and document all
thresholds in the report.

**C. Temporal branch (on hold).** The India-WRIS/CWC site was down; no discharge data yet. To do: send the CWC request
(`docs/cwc_data_request_template.md`) and also try Kerala Water Resources Dept, KSEB reservoir inflows, an RTI
application, CWC's published 2018 flood report. Fallbacks discussed: GloFAS discharge as the target (model output, daily,
must be labelled as such), ERA5-Land runoff, GRDC, Google Flood Hub. Rainfall scripts (ERA5-Land and IMERG hourly, IMD
daily) exist but have not been run. Hourly data are needed for 6-24 h horizons; daily data only support 1-3 day
horizons. Changing the target or horizon needs the project guide's approval. Chronological split, scalers fitted on
train only, persistence/linear/GRU baselines, per-horizon NSE/RMSE/MAE/R2, leave-one-gauge-out if gauges exist.

**D. Later phases:** evaluation/ablation tables and figures, dashboard (Streamlit prototype is enough; React +
FastAPI + PostGIS skeleton exists but is empty), final report (limitations in sections 4-6 must appear),
presentation, README with reproduction steps.

## 9. Git state

Pushed: all acquisition scripts, `make_flood_masks.py` (updated with exclusion breakdown and `--dry-run`),
`make_tiles.py` (latest commit seen: `8801527`). Commit this handoff file and the notebook next:

```powershell
git add docs/PROJECT_HANDOFF.md
git commit -m "Add project handoff document"
git push
```

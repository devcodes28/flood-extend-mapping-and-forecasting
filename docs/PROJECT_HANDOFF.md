# Project handoff: Flood Extent Mapping and Discharge Forecasting (Pamba Basin)

**For the next assistant:** you are taking over a student project mid-way. Read this whole file, then continue from
"What to do next". The user is an undergraduate/postgraduate student (CSE, TKM College of Engineering, Kollam, Kerala).
Preferences: plain language, exact Windows PowerShell / Colab commands, small steps, and a clear
**"Git checkpoint"** note whenever something should be committed.
**Standing request:** when the user's credits are running low (or they ask), output an updated copy of this whole file with
everything that changed, so the next assistant can take over. Update the status date and sections 3, 6, 8, 9 each time.

Status date: 7 Dec 2026 (U-Net trained and evaluated on the corrected labels; see sections 5, 6, 8A, 9).
**Use only the v2 masks and the `tiles_v3` tiles. The older `flood_masks` and `tiles`/`tiles_v2` folders on Drive are obsolete.** Repo: `github.com/devcodes28/flood-extend-mapping-and-forecasting` (private; the folder name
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
  - `MyDrive/pamba_flood_processed/flood_masks_v2/` : corrected label masks (section 5). `flood_masks/` is the old v1, obsolete
  - `MyDrive/pamba_flood_processed/tiles_v3/` : **the tiles to use** (section 6). `tiles/` (v1) and `tiles_v2/` are obsolete
  - `MyDrive/pamba_flood_processed/runs_v3/` : U-Net runs (`unet_<group>_s<seed>/` with `best.pt`, `last.pt`, `log.csv`, `result.json`, `test_prob.npy`), `baselines/baselines.json`, `unet_results_by_seed.csv`
- GEE Cloud project ID: `flood-mapping-516609` (registered, Earth Engine API enabled, non-commercial/academic).
  `GEE_PROJECT` is set in `data_pipeline/acquisition/config.py`. (A hidden tab character once broke this value.)
- The user's working Colab notebook is `floodMapping.ipynb` (on Drive); the repo notebook `notebooks/03_unet/03_unet_training.ipynb` is a cleaner copy but still points at the old `tiles`/`runs` paths (update to `tiles_v3`/`runs_v3`).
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
| `data_pipeline/preprocessing/spatial/make_flood_masks.py` | speckle filter + change-detection flood labels. **Fixed 7 Dec (commit e53194b):** only zero-elevation areas >= 10 km2 count as sea (see section 5) |
| `data_pipeline/datasets/make_tiles.py` | 256x256 tiles, block-based geographic train/val/test split |
| `docs/cwc_data_request_template.md` | email template for CWC/state discharge data |
| `ml/spatial/common.py` | tile constants, `norm_stats.json` loader (tolerates several layouts, falls back to computing stats), `prepare()` (normalise, NaN to 0, one-hot land cover), `augment()` |
| `ml/spatial/dataset.py`, `unet.py` | memory-mapped PyTorch Dataset; U-Net (4 levels, base 32, about 7.8M parameters, logits output) |
| `ml/spatial/metrics.py` | masked IoU/Dice/Precision/Recall via a probability histogram (pick threshold on val, score test at that one threshold) |
| `ml/spatial/train.py` | one run = one channel group + seed; Dice+BCE masked loss, AMP, AdamW + cosine, resumes from `last.pt`, test scored once, writes `result.json`, `log.csv`, `test_prob.npy` to Drive |
| `ml/spatial/baselines.py` | SAR threshold rule and pixel-wise random forest (groups a, b, c, d) |
| `notebooks/03_unet/03_unet_training.ipynb` | Colab runner: setup, tile copy, sanity checks, baselines, smoke test, runs a/b/c/d, results table |
| `backend/app/main.py`, `docker-compose.yml`, `database/init/001_extensions.sql` | starter stubs only (FastAPI health route, PostGIS) |

**`ml/spatial/` and `notebooks/03_unet/` are committed and pushed and have been run on the real tiles** (the code works end to end on a T4, about 9-13 s per epoch, 40 epochs per run).

Possibly **not yet committed** (ask the user / check `git status`): the Colab exploration notebook
(`notebooks/01_data_exploration/01_data_check.ipynb`), `docs/data_inventory.csv`, and this file (the repo notebook folders are `01_data_exploration`, `02_preprocessing`, `03_unet`, `04_lstm`, `05_evaluation`).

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

## 5. Labels (Phase 2a, done; corrected 7 Dec)

`make_flood_masks.py` (VV only, Lee filter 5x5 on linear power, ENL 4.4). Frozen settings:
**water = VV < -15 dB, change = event - July baseline < -3 dB, slope <= 5 deg, remove features thinner than 3 px and
blobs < 50 px (0.5 ha)**. Label values: **1 flood, 0 dry, 255 ignore**. Ignore = no data, sea, WorldCover water (class 80),
or already dark in the July baseline. Output folder on Drive: `flood_masks_v2/`.

**Bug found and fixed (7 Dec).** The old rule `sea = dilation(DEM == 0, 3 px)` treated every zero-elevation SRTM pixel as sea.
The zero-elevation map has 17,375 areas but only two are real sea/lagoon (233 km2 and 17 km2, 100% / 91% water or no-data land cover);
about 17,000 small patches (79 km2 in total, the larger ones 40-97% cropland) are SRTM voids inside Kuttanad paddy. The old rule
ignored them, which removed flooded paddy from the labels (in the 20 most-flooded v1 tiles, 21% of the area was ignored by this rule alone;
those pixels were 81% cropland, 77% dark in the event image). **Fix:** only zero-elevation connected areas of >= 100,000 px (10 km2) count as
sea, then a 3 px dilation. Thresholds were not changed.

Corrected statistics (v2): usable area 4,379 km2; excluded: sea 256, mapped water 316, dark in July 513, any of these 540 km2
(220 km2 excluded only because dark in July).

| Date | Flood km2 (v2) | % of usable | v1 (obsolete) |
|---|---|---|---|
| 9 Aug (control, not for training) | 22.1 | 0.51 | 10.4 |
| 21 Aug | 88.6 | 2.02 | 42.7 |
| 27 Aug | 61.8 | 1.41 | 24.8 |

The old sensitivity analysis (change threshold -2/-4 dB moves areas by about 4%; the water threshold `--water-db` is the real knob; Otsu per
image about -14 to -16 dB for VV; VH unreliable for water) was done on v1 and was not repeated. The control (9 Aug) is still about 25% of the
21 Aug area, so that caveat stands.

Interpretation and caveats to carry into the report:
- Labels = "open-water inundation newly visible relative to July", from recession-stage images (the peak, about 15-17 Aug, was not imaged).
  They still **under-count true flooding** (flooded vegetation/rubber/coconut and urban areas do not go dark in SAR; polders already dark in July
  are ignored, 220 km2).
- Labels are a rule, not ground truth. A model fed both event and baseline SAR can relearn the rule (circular). Independent reference still
  needed (Sentinel-2 MNDWI over clear Kuttanad pixels; Copernicus EMS / ISRO-NRSC 2018 Kerala flood maps if obtainable).
- The 2-slice mosaic seam appears as a thin line in some tiles and labels (minor artefact).
- After the fix the label plots were **not yet re-inspected visually**; re-run the `inspect()` cell on `tiles_v3` to confirm the grey diamond holes are gone.

## 6. Tiles (Phase 2b, done; use `tiles_v3` on Drive)

`make_tiles.py --masks <flood_masks_v2> --out <tiles_v3> --seed 3`; options: `--tile 256 --block 768 --train-stride 128 --eval-stride 256
--keep-nonflood 0.3 --min-valid --min-flood-px --seed`. 21 Aug + 27 Aug are the two "events" (same location always in the same split),
tiles of different splits kept at least 128 px apart, normalisation stats from train only. Block-based geographic split.

Files in `tiles_v3/`: `{train,val,test}_x.npy` (float16, `[N, 7, 256, 256]`, NaN kept, **not normalised**), `{split}_y.npy`
(uint8, 0/1/255), `{split}_meta.csv` (columns include `index, event, block_r, block_c, flood_px`), `norm_stats.json`
(layout: one entry per channel name with `mean` and `std`; `lulc` is null), `meta.json`, `split_map.png`.
Channel order: `vv_event, vh_event, vv_base, vh_base, elevation, slope, lulc`.

Split choice: the seed-42 split on v2 labels had only 14 flood tiles in val. Seeds 1, 2, 3 and 42 were compared **by tile counts only**
(no model scores) and seed 3 was chosen as the best compromise:

| Split | Blocks | Tiles | Tiles with flood | Flood km2 (both dates) | Share |
|---|---|---|---|---|---|
| train | 49 | 582 | 218 | 91.5 | 61.2% |
| val | 24 | 260 | 48 | 28.2 | 18.8% |
| test | 13 | 210 | 68 | 29.9 | 20.0% |

Data facts (checked on train tiles): flood is 1.08% of train pixels on the old v1 tiles (v3 not re-measured); NaN about 0.4% in SAR/DEM channels
(reprojection corners; code sets NaN to 0 after normalising); VV ranges -40 to +20 dB, elevation -16 to 1330 m (the -16 m values are DEM artefacts;
inputs are clipped to +-6 std); land cover codes present: 0, 10, 20, 30, 40, 50, 60, 80, 90 (code 0 = no data, maps to all-zero one-hot; classes 70, 95, 100 never occur).
Flood is a small share of pixels, and val/test still contain only 48 and 68 flood tiles, so report with caution. The v1 split inspection and `split_map.png` were not reviewed.

## 7. Known problems and lessons

- Hidden tab in `GEE_PROJECT` caused `InvalidHeader`; API enablement and project registration were needed.
- Drive/OneDrive: keep large rasters out of the OneDrive-synced repo, or move the repo.
- Colab disconnects: write all outputs to Drive, checkpoint every epoch, copy tiles from Drive to `/content` before
  training (Drive is slow for many small reads).
- Colab token is read-only by design.
- SRTM zero-elevation pixels are not all sea (voids inside Kuttanad); check masks against land cover before trusting an exclusion rule. Found by counting why pixels were ignored (dark in event, dark in July, land cover, elevation).
- Shell commands: PowerShell commands run in the VS Code terminal, Python/`!` commands in Colab; do not mix them.

## 8. What to do next

**A. U-Net (trained, results below).** Code in `ml/spatial/` (section 3). Choices: PyTorch; tiles copied to `/content/tiles_v3`; normalise channels 0-5 with
`norm_stats.json` (clipped to +-6 std), NaN to 0 after normalising, one-hot land cover over classes 10,20,30,40,50,60,70,80,90,95,100; random rot90/flip;
loss = masked BCE + masked soft Dice (ignore = 255); AdamW 1e-3 + cosine, AMP, batch 16, 40 epochs, base 32 channels (7.8M parameters with 17 inputs);
metrics on the flood class over non-ignored pixels; model selected by val Dice at its best threshold; threshold chosen on **val**, **test scored once** per run.
Channel groups: **a** event SAR only (honest model), **b** event + July baseline (can relearn the label rule), **c** all channels, **d** event SAR + elevation + slope + land cover.
Commands (Colab): `!python {REPO}/ml/spatial/train.py --tiles /content/tiles_v3 --out {RUNS_V3} --group a --seed 1`;
`!python {REPO}/ml/spatial/baselines.py --tiles /content/tiles_v3 --out {RUNS_V3} --groups a,b,c`. A finished run is skipped (result.json exists); unfinished runs resume.

**Results on `tiles_v3` (test Dice unless stated; threshold from val):**

| Model | Seeds | Val Dice | Test Dice | Test IoU | Test precision | Test recall |
|---|---|---|---|---|---|---|
| SAR threshold rule on tile channels | - | 0.893 | 0.880 | 0.786 | 0.786 | 1.000 |
| Random forest a | 1 | 0.790 | 0.826 | 0.703 | 0.739 | 0.936 |
| Random forest b | 1 | 0.826 | 0.849 | 0.738 | 0.783 | 0.928 |
| Random forest c | 1 | 0.908 | 0.900 | 0.818 | 0.844 | 0.964 |
| U-Net a (event SAR only) | 42, 1, 2 | 0.808 +- 0.005 | **0.836 +- 0.005** | 0.719 | 0.754 | 0.940 |
| U-Net d (event SAR + terrain + land cover) | 42, 1, 2 | 0.883 +- 0.002 | **0.860 +- 0.003** | 0.755 | 0.778 | 0.961 |
| U-Net b (event + baseline SAR) | 42 | 0.901 | 0.908 | 0.832 | 0.871 | 0.949 |
| U-Net c (all channels) | 42 | 0.936 | 0.947 | 0.899 | 0.933 | 0.961 |

(+- is the standard deviation over seeds; seeds share one block split, so it understates the uncertainty from which blocks are in test.)

Reading: the rule has recall about 1.0 on the tiles, so tiles and labels are aligned; its precision is lower because the label script also applies
speckle filtering and removal of thin/small features. U-Net a beats random forest a only slightly (about +1 point, one forest seed), so spatial context helps little here.
U-Net d beats a by about 2.4 points in every seed pair, so terrain and land cover add real information without the July image. b and c can see both SAR dates and
exceed the label rule itself (0.908 and 0.947 vs 0.880), probably because they learn the cleaning steps; report them as upper references, not as the headline accuracy.
Recall is 0.92-0.97 everywhere while precision is 0.74-0.79 for a and d: the models flag more than the cleaned labels contain. Group a's best epoch was 13 of 40 (early overfitting).
Absolute scores measure agreement with a rule-based label, not true flood accuracy.

Not yet done in A: random forest d (command: `baselines.py --groups d --out {RUNS_V3}/rf_d`), seeds 1 and 2 for groups b and c, failure-case analysis from `runs_v3/*/test_prob.npy`
(precision gap, urban, vegetation, upper basin, seam line), saving `unet_results_by_seed.csv` and `baselines.json` into `experiments/results/tables` (copy from Drive, commit from the laptop),
and updating `03_unet_training.ipynb` to the `tiles_v3`/`runs_v3` workflow.

**B. Still open on the spatial side:** commit the exploration notebook/inventory; review `split_map.png` of `tiles_v3`; re-inspect label plots after the sea-rule fix; optional MNDWI spot check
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

Pushed: all acquisition scripts, `make_flood_masks.py` (with the 7 Dec sea-rule fix, commit `e53194b`), `make_tiles.py`, `ml/spatial/*.py`,
`notebooks/03_unet/03_unet_training.ipynb`, and the 6 Dec handoff. Commit this updated handoff next (PowerShell, repo root):

```powershell
git add docs/PROJECT_HANDOFF.md
git commit -m "Update handoff: label fix, tiles_v3 split, U-Net results"
git push
```

Results files on Drive (`runs_v3/unet_results_by_seed.csv`, `baselines/baselines.json`) are not in git; copy them to `experiments/results/tables` and commit.

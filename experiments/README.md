# experiments/

Run every script from the repository root, e.g. `python experiments/run_persp.py eval`.
Each script's usage and sub-commands are at the top of the file.

## Main runners (produce the numbers in the report)

| Script | What it does | Writes to |
|---|---|---|
| `run_persp.py` | A. Perspective study: test set, EasyOCR check, SmartDoc-QA, failures, tables, figures | `results/persp/`, `report/figs/persp_*` |
| `run_blur.py` | B. Blur study: tuning (train only), test set, SmartDoc-QA, kernel analysis, figures | `results/blur/`, `report/figs/blur_*` |
| `run_glare.py` | C. Reflection study: test set, ablations, SmartDoc-QA, tables, figures | `results/glare/`, `report/figs/glare_*` |
| `run_pipeline.py` | All three steps chained: simulated combined set (`combo`) and our phone photos (`real`, `summary`) | `results/combo/`, `results/real/` |

## Network training (weights are already in `models/`)

| Script | Network | Weights |
|---|---|---|
| `train_corner.py` | A2: corner-heatmap CNN | `models/corner_net.pt` |
| `train_deblur.py` | B2: NAFNet-style deblurring | `models/deblur_net.pt` |
| `train_deglare.py` | C2: reflection-field U-Net | `models/deglare_net*.pt` |

## Development sets and tuning (train/dev data only)

| Script | Purpose |
|---|---|
| `make_persp_dev.py` | Generate the perspective and combined development sets |
| `glare_dev.py` | Generate and evaluate the reflection development set |
| `persp_dev.py` | Corner / aspect error of a detector on the development set |
| `persp_tune_score.py`, `persp_tune_hybrid.py` | Tune the A\* hypothesis-score weights and the CNN hybrid |
| `persp_margin.py` | Bezel-sliver experiment and choice of the CNN crop inset |
| `glare_fill_tuning.py`, `glare_spot_tuning.py` | Choose the C\* highlight fill and lamp-spot handling |
| `blur_val_report.py` | Held-out training-data check of the frozen blur choices |

## Checks and diagnostics

| Script | Purpose |
|---|---|
| `eval_photo.py` | Spot-check single phone photos (page identification, enhancement, OCR) |
| `glare_repro_check.py` | Confirm the current code reproduces the stored reflection results |
| `persp_smartdoc_l3.py` | Why rectification hurts OCR on SmartDoc-QA lighting L3 |

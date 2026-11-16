# Guide for coding agents (and humans) working on this repo

ECE 253 (Digital Image Processing) course project, team of 3: **OCR of smartphone photos of
computer screens**. Each member owns one artifact: perspective distortion (A), blur (B), screen
reflections / non-uniform illumination (C). For each artifact we compare an unadapted conventional
method, a screen-adapted version of it, a learned method and an oracle, as OCR preprocessing.

## Read first (in this order)
1. [docs/STATUS.md](docs/STATUS.md): what is done, headline results, open issues, **next tasks**
   with acceptance criteria. Start here to decide what to work on.
2. [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md): course requirements, data, method contracts.
3. [README.md](README.md): repository layout and common commands.
4. `results/<study>/NOTES.md` for the study you touch (persp, blur, glare). These are the detailed
   write-ups: methods, every table, ablations, failure analysis and limitations.
5. [docs/SETUP.md](docs/SETUP.md) if you are on a new machine (environment, data regeneration).

## Ground rules (these keep the results valid; do not break them)
- **Train/test discipline.** Learn and tune only on `data/synth/train` or `data/synth/dev` (both
  drawn from the train distribution). `data/synth/test` is for reported numbers only. If any
  choice was informed by looking at test results, label it **post hoc** (with a † in tables) in
  NOTES.md and in every table where it appears. Report it next to the protocol-clean method;
  never replace that method.
- **No oracle leakage.** Blind methods must not read `rec` (GT corners, PSF, labels, reference,
  text). Only functions named `oracle_*` may. The contracts are in
  [screenocr/evalkit.py](screenocr/evalkit.py):
  - perspective (`kind='perspective'`):
    `detect(photo_rgb) -> {'corners': (4,2) TL,TR,BR,BL, 'aspect': float|None}`
  - enhancement (`kind='enhance'`): `enhance(img_rgb, rec) -> uint8 image, same HxW`
- **Numbers come from versioned CSVs.** Every number in NOTES, reports or slides must be
  recomputable from:
  - the per-method test CSVs `results/<study>/<method>.csv`, one row per test sample, written by
    `evalkit.evaluate`;
  - the driver outputs next to them: `smartdoc*.csv`, `fidelity.csv`, `results/persp/tables/`,
    `results/blur/{analysis,tuning}/`, `results/glare/dev/`, `results/glare/{fill,spot}_tuning*.csv`;
  - the perspective dev runs in `logs/persp_dev/*.csv`.

  Use paired tests (`evalkit.paired_compare`, Wilcoxon) and report non-significant differences as
  such. Do not trust `evalkit.summary()` blindly: it averages every CSV in the folder, for example
  glare's SmartDoc and fidelity files.
- **Shared code changes data.** Editing `screenocr/{corpus,render,simulate,datasets}.py`
  changes the generated photos, which invalidates **all** datasets and results. Do not do it
  casually. If it is necessary, regenerate the data, re-run every study and record it in
  docs/STATUS.md. Bug fixes in `metrics.py`/`evalkit.py` also require re-scoring.
- **Ownership** (A: Zhuohan Zhou, B: Yibo Xu, C: Jiawei Liu; see docs/STATUS.md):

  | Member | Artifact | Owns |
  |---|---|---|
  | A | perspective | `screenocr/methods/perspective.py`, `experiments/{run_persp,persp_*,make_persp_dev,train_corner}.py`, `results/persp/`, `models/corner_net.pt` |
  | B | blur | `screenocr/methods/deblur.py`, `experiments/{run_blur,blur_val_report,train_deblur}.py`, `results/blur/`, `models/deblur_net.pt` |
  | C | reflections / illumination | `screenocr/methods/illumination.py`, `experiments/{run_glare,glare_dev,glare_repro_check,train_deglare}.py`, `results/glare/`, `models/deglare_net*.pt` |

  Shared by everyone: `screenocr/*.py`, `tools/`, `docs/`, `report/`, and the future
  `capture_kit/`, `results/combo/` and `results/real/`. Announce changes to shared or other
  members' files in docs/STATUS.md.
- **Honesty over headline numbers.** Negative or partial results are acceptable for the course.
  Overclaiming is not. The blur study is a good example of how to report a partial result.

## How to do common tasks
- **Evaluate a method on the test set** (for reported numbers only):
  ```bash
  python -c "from screenocr import evalkit as E; E.evaluate('glare', 'my_method', 'screenocr.methods.illumination:my_fn', 'enhance', workers=3)"
  ```
  - The result goes to `results/<study>/<method>[__<tag>].csv`, and `evaluate()` **always
    overwrites** that file.
  - It always uses the **test** split; there is no split argument.
  - `ids=['glare_0000', ...]` restricts the run to a subset (ids from `D.list_ids(study)`).
    **Always pass `tag=` together with `ids=`**; otherwise the partial run overwrites the
    full-test CSV.
  - `fn_path` may also be `'none'` (no processing) or, for `kind='perspective'`, `'oracle'` (GT
    corners).
  - `engines=('tesseract', 'easyocr')` adds EasyOCR.
  - A sample that raises does not stop the run: its row gets an `error` column and NaN metrics.
    Always check for `'error'` in the returned DataFrame.
- **Evaluate on dev / train (for development and tuning)**:
  - glare: `python experiments/glare_dev.py eval my_name=screenocr.methods.illumination:my_fn`
    writes `results/glare/dev/my_name.csv`; `glare_dev.py summary` prints the table.
  - persp / combo detectors: `python experiments/persp_dev.py ...` (dev split; see its
    docstring), which writes to `logs/persp_dev/`.
  - blur (no dev set; uses train photos): `python experiments/run_blur.py tune ...` and
    `run_blur.py val`.
- **Re-run a study / rebuild tables and figures**: `python experiments/run_<study>.py <cmd>`. The
  subcommands are listed in each driver's docstring.
  - Tables come from `run_persp.py tables`, `run_blur.py report` and `run_glare.py report`.
  - **Only `run_persp.py eval` skips methods whose CSV exists** (unless `--force`).
    `run_blur.py eval` and `run_glare.py eval` re-run and **overwrite** every listed method, and
    every registered method if none is listed. `run_glare.py` with no subcommand does exactly
    that. Always name the methods you mean.
- **Load a sample**: `from screenocr import datasets as D; rec = D.load('blur_0007')`.
  - Pass `split='dev'` or `'train'` for those splits. Dev records were generated with the train
    sampler, so their JSON says `split: 'train'`; always pass `split='dev'` to load them.
  - `D.oracle_rectified(rec)` gives the photo rectified with the GT corners, which is the input of
    every enhancement method.
- **Retrain a model**: `experiments/train_{corner,deblur,deglare}.py` (usage in the docstrings;
  about 15-20 min on an M1 Pro GPU). They **overwrite the weights in `models/` behind the reported
  results** (`train_deglare.py` takes `--out`). Back the weights up first and re-run the affected
  evaluations.
- **Build the proposal**: `cd report/proposal && latexmk -pdf proposal.tex`.

## Practical gotchas
- Run everything from the repo root (scripts insert it into `sys.path`).
- `evalkit.evaluate` uses a multiprocessing Pool with the platform's default start method (spawn
  on macOS, fork on Linux). Load models lazily inside workers. Use at most 3 workers when others
  share the machine, and never use the MPS GPU from several processes at once.
- EasyOCR takes about 20-40 s per page on CPU (about 70 s on unrectified 2400x1800 photos). Use
  the stratified 32-sample subsets, not the full test sets. Their CSVs are named per study:
  - `results/persp/easy32_<method>.csv`
  - `results/blur/<method>__easy32.csv`
  - `results/glare/<method>__easyocr.csv`
- Tesseract is noisy: shifting the GT corners by 0.25 px moves the oracle CER from 0.082 to 0.111
  on persp (`results/persp/tables/`). CER differences of about 0.01-0.03 are within noise. Also
  report word-F1 (`wf1`, order-independent).
- `sheet` (spreadsheet) pages inflate CER through reading order. Several NOTES also report "CER
  w/o sheet".
- The clean reference `rec['ref']` is re-rendered with its own auto-exposure, which differs from
  the degraded photo's exposure on dark pages. Raw PSNR is therefore partly an exposure
  measure; see the gain-compensated PSNR in results/blur/NOTES.md.
- The renderer uses macOS system fonts (`/System/Library/Fonts`), and the page text comes from the
  Python interpreter's stdlib. The data regenerates identically only on macOS with the same Python
  version; see docs/SETUP.md.
- Long jobs: run them in the background with a log in `logs/`.
  - Log files and `scratch/` are disposable.
  - Keep `logs/persp_dev/*.csv` (perspective dev-set results) and `logs/persp_old/` (pre-audit
    results): `results/persp/NOTES.md` cites them.
- `data/` (about 15 GB) is not source, except the future `data/real/` (our own photos, which
  cannot be regenerated). `data/cache/` holds the training caches and the blur kernel memo; it is
  safe to delete, because the scripts rebuild it.

# ECE 253 project — Text recognition from smartphone photos of computer screens

**Title:** Enhancement and recognition of on-screen text in smartphone photos: perspective distortion,
blur, and screen reflections / non-uniform illumination.

## Course requirements (handout #2) this project must satisfy
- Real-life problem; each team member investigates a separate artifact (3 members → 3 artifacts):
  - Member A: perspective distortion (camera not parallel to the screen)
  - Member B: blur (defocus + camera shake)
  - Member C: screen reflections / glare and non-uniform illumination (backlight fall-off, IPS glow)
  - All members: the combination of artifacts (full pipeline).
- Data: own collected data **and** existing datasets.
  - Existing dataset: SmartDoc-QA (smartphone photos of paper documents: perspective angles, lighting
    L1-L5, motion blur Mb1/Mb2, defocus Ob1-Ob4), subset in `data/smartdoc_qa/`.
  - Synthetic data: a physically-motivated simulator of phone photos of screens (`screenocr/simulate.py`)
    with exact ground truth (text, corners, PSF, clean capture), `data/synth/`.
  - Own collected data (required): real phone photos of real screens, collected with a capture kit
    (`capture_kit/`, **not built yet**, see docs/STATUS.md task 1) and evaluated with the same methods.
- Methods: for each artifact at least two methods; at least one conventional image-processing method;
  the other conventional or AI-based. Existing implementations allowed. **Existing methods must be
  modified to address issues in our collected dataset** (handout wording), so the screen adaptations,
  developed on synthetic data, must also be tuned/validated on the real photos (docs/STATUS.md tasks 1, 3);
  original vs adapted versions compared.
- Comparisons: with vs without preprocessing, on existing and own data; original vs adapted methods;
  discuss whether the changes help (honestly, including when they do not).

## Code layout
- `screenocr/render.py` — screen content pages (7 themes: doc_light, web_light, code_dark, code_light,
  terminal, slide, sheet) with exact GT text. Train/test text is disjoint only for prose and code
  (`corpus.TRAIN_MODULES` / `TEST_MODULES`); the `sheet` and `terminal` generators are shared. Fonts are
  partially disjoint: Verdana, Monaco, Tahoma are test-only; Trebuchet MS, Andale Mono, Times New Roman are
  train-only (dev sets use the train fonts).
- `screenocr/simulate.py` — camera simulator; `rectify(photo, corners, w, h)`.
- `screenocr/datasets.py` — study samplers, generation, `load(sid, split)`, `oracle_rectified(rec)`,
  `list_ids(study, split)`. Canonical rectified width `RECT_W = 1920` (height from screen aspect).
- `screenocr/ocr.py` — `tesseract(img)` (primary engine) and `easyocr_text(img)` (secondary, ~20-40 s/page
  on CPU, use only on the 32-sample subsets).
- `screenocr/metrics.py` — CER, WER, order-independent word F1 (`wf1`), PSNR, SSIM, corner error (% of diagonal).
- `screenocr/evalkit.py` — `evaluate(study, method, fn_path, kind, ids=None, engines=('tesseract',), workers=4,
  save_images=0, tag=None)` writes (always overwrites) `results/<study>/<method>[__<tag>].csv` on the TEST split;
  `paired_compare(study, a, b, metric)`. `summary(study, group)` averages every CSV in the folder without `__` in
  its name, which pools unrelated files for glare (smartdoc/fidelity) and lists persp's `easy32_*` subsets as
  methods; prefer the per-method CSVs or the drivers' tables.
- New method code goes in `screenocr/methods/<artifact>.py`; training scripts in `experiments/`;
  weights in `models/`; experiment drivers `experiments/run_<study>.py`; figures `report/figs/`.

## Data
- Test sets (`data/synth/test/<study>/`): persp 120 (angle level 0/15/30/45 deg, 30 each), blur 180
  (none + defocus r=1.5/2.5/3.5/4.5 px + shake length 5/9/13/17 px, 20 each), glare 180 (window, lamp,
  ceiling, haze(+photographer silhouette), backlight × strength 0.15/0.35/0.6, 12 each), combo 60.
- Train sets (`data/synth/train/{persp,blur,glare}`, 2000/1200/1200 samples) and dev sets
  (`data/synth/dev/{persp,glare,combo}`, drawn from the train distribution). Only train/dev may be
  used for learning or tuning hyper-parameters; the test split is for final numbers only.
- Each record: `photo` (2400x1800 RGB), `ref` (clean capture, rectified, for blur/glare/combo),
  `meta.corners` (GT active-area corners TL,TR,BR,BL), `meta.screen_size`, `rect_size`, `psf`
  (true PSF, oracle only), `labels`, `page.theme`, `text` (GT).

## Method contracts (see `evalkit.py`)
- perspective: `detect(photo_rgb) -> {'corners': (4,2), 'aspect': float|None}`
- enhancement: `enhance(img_rgb, rec) -> uint8 image (gray or RGB), same HxW`; blind methods must not
  read `rec` (only methods named `oracle_*` may).
- Learned models: load weights lazily once per process (module-level cache). `evaluate()` runs a
  multiprocessing Pool (spawn); prefer CPU inference with `torch.set_num_threads(2)` inside workers, or
  run with `workers=1` on MPS. Never use the GPU from several processes at once.

## Machine constraints and environment
- Developed on an Apple M1 Pro (10 cores, 16 GB, MPS). When several jobs share a machine: at most 3
  evaluation workers each, never use MPS from more than one process, keep models small (< ~2M params).
- Environment and data regeneration: docs/SETUP.md (requirements.txt). No pretrained weights are
  used for the detection / enhancement models (all three networks are trained from scratch on the train
  split); the OCR engines are used as-is (Tesseract `eng`, EasyOCR's downloaded CRAFT/CRNN weights).

## Reporting per study
- `results/<study>/NOTES.md`: method descriptions (what is conventional / AI / adapted and what exactly
  was modified for screens and why), tables (overall + per level/kind: CER, WER, wF1, PSNR/SSIM or
  corner error, runtime), paired statistics vs "none" and vs the unadapted baseline, EasyOCR check on a
  subset, failure analysis with examples, honest discussion.
- Figures in `report/figs/<study>_*.png` (metric vs severity curves; qualitative crops input/output).

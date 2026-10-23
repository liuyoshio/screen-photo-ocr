# Setup on a new machine

## 1. Software
- **Python 3.12** (any env manager). Install the packages from the repo root:
  ```bash
  pip install -r requirements.txt
  ```
  PyTorch: use the build for your platform from pytorch.org if the default wheel does not fit. The
  code uses Apple MPS when available and otherwise falls back to the CPU; training is much slower
  on CPU.
- **Tesseract 5** with English data. The results were produced with Tesseract 5.5.2 (Homebrew), and
  other versions change the numbers slightly. Install it with `brew install tesseract` on macOS. On
  Ubuntu, `apt install tesseract-ocr` gives 5.x only on 24.04 or later; 22.04 ships 4.1, so use the
  `alex-p/tesseract-ocr5` PPA there. Check with `tesseract --version` and
  `tesseract --list-langs` (needs `eng`). SmartDoc-QA photos are rotated by a fixed 90° in the
  drivers, so OSD is not needed.
- **EasyOCR models** download automatically (about 100 MB, from GitHub) the first time EasyOCR runs.
- **LaTeX** (only for the reports): MacTeX or TeX Live, with `latexmk`.

## 2. Fonts (important)
`screenocr/render.py` loads macOS system fonts from `/System/Library/Fonts/`
(Arial, Helvetica, Verdana, Tahoma, Trebuchet, Georgia, Times New Roman, Menlo, Monaco,
Courier New, Andale Mono), and `screenocr/corpus.py` reads the page text from the running
interpreter's stdlib docstrings and source code. **The synthetic data therefore regenerates
identically only on macOS, with Python 3.12.12 and the pinned numpy / OpenCV / Pillow versions.**
On another setup, either:
- copy `data/synth/` from a teammate (recommended: the test sets are about 0.8 GB), or
- point `FONT_DIR`/`FONTS` in `render.py` to equivalent fonts. This produces **different** data,
  so you must then regenerate and re-run all results.

## 3. Data
Everything under `data/` is generated or downloaded, **except `data/real/`**: our own real photos
(docs/STATUS.md task 1) cannot be regenerated. Copy them from the team's shared storage and never
delete them without checking the backup.

| What | Command | Time (M1 Pro, 6 workers) | Size |
|---|---|---|---|
| Synthetic test sets (persp, blur, glare, combo) | `python -m screenocr.datasets test` | about 10 min | 0.8 GB |
| Synthetic train sets | `python -m screenocr.datasets train persp 2000`, then the same for `blur 1200` and `glare 1200` | about 1 h | 5.9 GB |
| Dev set persp | `python experiments/make_persp_dev.py 4 persp 120` | a few min | |
| Dev set combo | `python experiments/make_persp_dev.py 4 combo 120` | a few min | |
| Dev set glare | `python experiments/glare_dev.py gen` | a few min | |
| SmartDoc-QA subset (CC-BY-4.0, Zenodo) | `python tools/fetch_smartdoc_subset.py data/smartdoc_qa` | depends on network | 0.6 GB |

Generation skips samples that already exist, so an interrupted run can simply be restarted.
`data/cache/` (about 7 GB) holds the training caches, which the training scripts rebuild, and the
blur kernel memo `data/cache/blur_kernels/`, which `run_blur.py` rebuilds on demand. It can be
deleted.

## 4. Models
The trained weights are small and live in `models/` (about 28 MB):
- `corner_net.pt` and `deblur_net.pt`;
- `deglare_net.pt`, the final de-glare model (version 2, post hoc);
- `deglare_net_v1.pt`, the first, protocol-clean de-glare model, used by `ai_deglare_v1`;
- `deglare_net_v3.pt`, a later text-weighted attempt that is not used.

Keep them under version control. The training scripts (`experiments/train_*.py`) overwrite these
files, so back them up before retraining.

## 5. Sanity check
```bash
python -c "
from screenocr import datasets as D, ocr, metrics as M
rec = D.load('persp_0000')
print(M.cer(rec['text'], ocr.tesseract(D.oracle_rectified(rec))))"
```
This should print about 0.009, the `tesseract_cer` stored for `persp_0000` in
`results/persp/oracle.csv`. Other Tesseract versions can differ slightly.

A second check (about 10 s) exercises the evaluation harness and the method code:
```bash
python -c "
from screenocr import evalkit as E; import pandas as pd
ids = ['glare_0000', 'glare_0006', 'glare_0012']
a = E.evaluate('glare', 'screen_adapted', 'screenocr.methods.illumination:screen_adapted', 'enhance', ids=ids, workers=2, tag='check').set_index('id')
b = pd.read_csv('results/glare/screen_adapted.csv').set_index('id').loc[ids]
print((a.tesseract_cer - b.tesseract_cer).abs().max())"
rm results/glare/screen_adapted__check.csv
```
It should print 0.0, or a rounding-level value such as 1e-16, on macOS with Tesseract 5.5.

# Screen Photo OCR

ECE 253 (Digital Image Processing) course project by **Jiawei Liu, Yibo Xu and Zhuohan Zhou**.

We make OCR work on smartphone photos of computer screens by fixing three artifacts before an
unchanged OCR engine (Tesseract) reads the photo:

- **A. Perspective:** the screen is photographed at an angle.
- **C. Reflections and uneven light:** lamps and windows reflect off the glass.
- **B. Blur:** defocus and hand shake.

For each artifact we compare a classical method as published (X1), our screen-adapted version of
it (X\*) and a small neural network (X2). The final pipeline runs A → C → B.

- **Final report:** [report/final_report/final_report.pdf](report/final_report/final_report.pdf)
- **Slides:** [report/final/final_presentation.pptx](report/final/final_presentation.pptx)
- **Proposal:** [report/proposal/proposal.pdf](report/proposal/proposal.pdf)

## Main results

Mean Tesseract character error rate (CER; lower is better):

| Pipeline | Simulated, all three artifacts (60) | Our phone photos (96) |
|---|---:|---:|
| No processing | 0.837 | 0.758 |
| Classical chain A1 → C1 → B1 | 0.680 | 0.792 |
| Neural chain A2 → C2 → B2 | 0.636 | 0.652 |
| **Ours: A\* → C\*** | **0.214** | 0.344 |
| Ours + NAFNet deblurring: A\* → C\* → B2 † | 0.219 | **0.327** |

† Added after the test results were seen (post hoc). Per-artifact results, ablations and paired
statistical tests are in the report and in `results/*/NOTES.md`.

## Setup

Python 3.12 and Tesseract 5 with English data (the results used Python 3.12.12 and
Tesseract 5.5.2 on macOS):

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
brew install tesseract
```

The trained networks are included in `models/`, so no training is needed. See
[docs/SETUP.md](docs/SETUP.md) for other platforms, fonts and data sizes.

## Run on a photo

```bash
python experiments/run_pipeline.py real path/to/photo.jpg --screen mbp --only none ours_noB ours_CB2
```

This writes the processed images to `scratch/pipeline/<photo>/<pipeline>.jpg` and the scores to
`results/real/pipeline.csv`. Scores need the page's reference text: the photo name must contain
the page ID (e.g. `P07_1.HEIC`), or you can pass `--page capture_kit/pages/mbp/P07.json`.
`ours_noB` is A\* → C\*, `ours_CB2` adds NAFNet deblurring. Leave out `--only` to run
every pipeline. HEIC photos are converted with macOS `sips`; on other systems, convert them to JPEG first.

## Reproduce the experiments

Every number in the report comes from the CSVs in `results/`. To regenerate them:

```bash
python -m screenocr.datasets test                    # simulated test sets (about 10 min)
python tools/fetch_smartdoc_subset.py data/smartdoc_qa  # SmartDoc-QA subset (CC BY 4.0)
```

| Study | Command | Results |
|---|---|---|
| A. Perspective | `python experiments/run_persp.py all` | `results/persp/` |
| B. Blur | `python experiments/run_blur.py eval`, then `report` | `results/blur/` |
| C. Reflections | `python experiments/run_glare.py eval`, then `report` | `results/glare/` |
| All three, simulated | `python experiments/run_pipeline.py combo --split test` | `results/combo/` |
| Our photos | `python experiments/run_pipeline.py real data/real/Zhuohan/*.HEIC data/real/Yibo/*.jpg --screen mbp`, then `summary` | `results/real/` |

Each runner lists its other sub-commands (SmartDoc-QA, ablations, figures) at the top of its file;
[experiments/README.md](experiments/README.md) says what every script is for.
The training, development and test splits are generated separately, and all tuning used only the
training and development data. Our 120 phone photos are not in the repository because of their
size; the pages shown on screen and their reference text are in `capture_kit/pages/mbp/`.

To rebuild the report: `cd report/final_report && python make_figs.py && latexmk -pdf final_report.tex`.

## Repository layout

```text
screenocr/            library code
  methods/            perspective.py (A), illumination.py (C), deblur.py (B)
  render.py, simulate.py, datasets.py   page rendering, camera simulator, data sets
  ocr.py, metrics.py, evalkit.py        OCR wrappers, CER / word F1 / PSNR, evaluation
experiments/          study runners, network training and tuning scripts (see experiments/README.md)
models/               trained networks (corner CNN, NAFNet deblurring, reflection U-Nets)
capture_kit/          pages shown on screen for our photos, with reference text and viewer
tools/                SmartDoc-QA downloader
results/              per-photo CSVs, tables and NOTES.md for each study
logs/                 development-set results cited by results/persp/NOTES.md
report/               proposal/, update/ (progress update), final/ (slides), final_report/, figs/
docs/                 SETUP.md (environment and data), PROJECT_SPEC.md, STATUS.md
```

`data/` and `scratch/` are created locally and are not tracked.

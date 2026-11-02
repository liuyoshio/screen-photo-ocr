# ECE 253 project: OCR of smartphone photos of screens

Enhancement and recognition of on-screen text in phone photos, with three artifacts (one per member):
perspective distortion (A), blur (B), and screen reflections / non-uniform illumination (C).
- **Status, results and next tasks**: [docs/STATUS.md](docs/STATUS.md)
- **Rules for agents/contributors**: [AGENTS.md](AGENTS.md) (also loaded by Claude Code via CLAUDE.md)
- **Requirements, data, method contracts**: [docs/PROJECT_SPEC.md](docs/PROJECT_SPEC.md)
- **Environment and data regeneration**: [docs/SETUP.md](docs/SETUP.md)

Run everything from the repo root.

## Layout

```
screenocr/            shared library (import as `screenocr`)
  corpus.py           text sources (Python stdlib docstrings / code, generated tables and logs); prose/code train/test disjoint
  render.py           renders screen pages in 7 themes with exact GT text
  simulate.py         phone-photo-of-a-screen simulator (display, reflections, perspective, PSF, AE, noise, ISP)
  datasets.py         study samplers, dataset generation, load(sid), oracle_rectified(rec)
  ocr.py              Tesseract 5 and EasyOCR wrappers
  metrics.py          CER / WER / word-F1, PSNR / SSIM, corner error
  evalkit.py          evaluate(study, method, fn_path, kind) -> results/<study>/<method>.csv; paired_compare
  methods/
    perspective.py    Member A: baseline_contour, screen_adapted (+ ablations), ai_cornernet(_inset), hybrid
    deblur.py         Member B: unsharp, blind_cep_wiener/rl, text_l0 (Pan 2014), text_l0_adapted(_ocrsel), ai_deblur, oracle_*
    illumination.py   Member C: clahe, bg_divide, homomorphic, sauvola, screen_adapted(_full) (+ ablations), ai_deglare, oracle_ref
experiments/          drivers (run_persp/blur/glare.py), training scripts (train_corner/deblur/deglare.py), dev/tuning scripts
models/               trained weights: corner_net.pt, deblur_net.pt, deglare_net.pt (final v2, post hoc),
                      deglare_net_v1.pt (protocol-clean v1, used by ai_deglare_v1), deglare_net_v3.pt (later attempt, unused)
results/<study>/      per-sample CSVs (one per method), NOTES.md (full write-up of the study), tables, analysis, example images
report/figs/          figures used by the reports (persp_*, blur_*, glare_*)
report/proposal/      LaTeX proposal (ICASSP 2027 template, 4 pages; \icasspfalse = single-column draft): proposal.tex, refs.bib, spconf.sty, IEEEbib.bst, figs/,
                      make_teaser.py, icassp_template/ (official kit files)  (build: latexmk -pdf proposal.tex)
data/                 NOT source -- regenerable or downloaded (about 15 GB); future data/real/ is NOT regenerable
  synth/{train,dev,test}/<study>/   simulated photos (.jpg), records (.json), clean references (_ref.png)
  cache/              training caches built by the training scripts (safe to delete)
  smartdoc_qa/        SmartDoc-QA subset (150 Samsung photos, documents D1-D10) + GT text; fetch with tools/
tools/                fetch_smartdoc_subset.py
docs/                 STATUS.md (progress + next tasks), PROJECT_SPEC.md, SETUP.md
AGENTS.md, CLAUDE.md  rules and how-tos for coding agents
requirements.txt      Python packages (versions used for the results)
capture_kit/          (planned) pages, viewer and protocol for collecting real photos -- docs/STATUS.md task 1
logs/, scratch/       run logs and throw-away files (safe to delete, except logs/persp_dev/*.csv and logs/persp_old/)
```

## Common commands

```bash
# regenerate the synthetic test sets (train sets: `train <study> <n>`), see docs/SETUP.md
python -m screenocr.datasets test

# run a study; subcommands are listed in each driver's docstring
# persp: eval skips methods whose CSV already exists unless --force
# blur / glare: eval re-runs and OVERWRITES the listed methods (ALL methods if none is given)
python experiments/run_persp.py eval
python experiments/run_persp.py tables      # tables from the CSVs (blur / glare: `report`)

# evaluate a new method on the test set -> results/glare/my_method.csv
# (evaluate() always overwrites its CSV; for a trial on a subset pass ids=[...] AND tag='try')
python -c "from screenocr import evalkit as E; E.evaluate('glare', 'my_method', 'screenocr.methods.illumination:my_fn', 'enhance', workers=3)"
```

Rules for changing things (train/test discipline, oracle use, ownership) are in [AGENTS.md](AGENTS.md).

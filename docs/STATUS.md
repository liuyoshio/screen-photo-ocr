# Project status

Last reviewed: 2026-12-07. This summary describes the code, models, and results present in this
checkout. Course submission status has not been checked.
Updated 2026-12-09 (Jiawei): merged in the December 6 work that was not yet pushed at that review:
the post-hoc NN-deblurring hand-offs (`*B2*`, marked †), the re-synced final deck, and the CSV
rows behind the presentation's 0.33.

## Team and repository

| Member | Responsibility |
|---|---|
| Zhuohan Zhou | Perspective correction |
| Yibo Xu | Deblurring |
| Jiawei Liu | Reflections and uneven illumination |

Repository: [liuyoshio/screen-photo-ocr](https://github.com/liuyoshio/screen-photo-ocr).
Start with [README.md](../README.md) for running instructions, datasets, structure, and the pipeline.
See [SETUP.md](SETUP.md) for the full environment and data-generation instructions.

## Completed work

| Area | Current state | Main files |
|---|---|---|
| Core implementation | Rendering, simulation, dataset loading, OCR, metrics, and evaluation utilities are implemented | `screenocr/` |
| Individual studies | Classical, screen-adapted, and neural methods have saved synthetic and SmartDoc-QA evaluations | `results/persp/`, `results/blur/`, `results/glare/` |
| Capture kit | Viewer, protocol, and 30 capture pages for each of four screen shapes are included | `capture_kit/` |
| Real-photo evaluation | Saved results cover 120 capture-set photos and 16 comparison pipelines (one post hoc, †) | `results/real/pipeline.csv` |
| Combined experiments | Development/test evaluations include step-removal comparisons, A→B→C order, the lighting-to-deblur handoff variant, and three post-hoc hand-offs to neural deblurring (`*B2*`, †) | `experiments/run_pipeline.py`, `results/combo/` |
| Trained models | Perspective, lighting, and deblurring weights are included; evaluation does not require retraining | `models/` |
| Proposal | LaTeX source and the compiled proposal are present | `report/proposal/` |
| Final report | First full draft (2026-12-09): ICASSP template, 9 pages incl. references, every handout section | `report/final_report/` |
| Presentation materials | Final deck source (synced with the Google Slides deck on Dec 6), speaker script, panels, and a PPTX export | `report/final/` |
| README | Running instructions, datasets, structure, and a mixed-pipeline example have been updated | `README.md` |

`experiments/run_pipeline.py real` and `combo` provide the real-photo and combined-study runners.
The old plans to create separate `run_real.py` and `run_combo.py` are superseded.
The capture kit and real-photo collection are complete; they are no longer pending setup tasks.

## Data and evaluation coverage

### Synthetic and existing data

| Study | Training pool | Development | Test |
|---|---:|---:|---:|
| Perspective | 2,000 | 120 | 120 |
| Blur | 1,200 | Validation split from the training pool | 180 |
| Reflections and lighting | 1,200 | 72 | 180 |
| Combined distortions | - | 120 | 60 |

The synthetic test collection has 540 photos in total. SmartDoc-QA evaluations use relevant parts
of a 150-photo Samsung subset covering documents D1-D10; not every study uses all 150 photos.

### Real capture set

- 120 photos: Zhuohan and Yibo each photographed 30 pages twice, giving 60 photos per member.
- P01-P06: 24 photos reserved for tuning. No tuning run on this real-photo subset is documented
  in the saved analysis.
- P07-P30: 96 evaluation photos, 48 per member, including 60 light-page and 36 dark-page photos.
- Both members displayed the `mbp` pages (1512×982). Use `--screen mbp`, including for the ROG
  laptop photos. Reference text is in `capture_kit/pages/mbp/`.
- Devices recorded in the dataset notes: iPhone 12 Pro Max with MacBook Pro 13-inch, and a 48 MP
  iPhone with a ROG 16-inch laptop. Only these two capture setups are represented.
- Real-photo reference text is known; screen corners have not been manually annotated.

The complete `results/real/pipeline.csv` has 1,953 rows: 120 capture-set photos × 16 pipelines,
plus three earlier spot-check photos × 11 pipelines (the post-hoc `ours_CB2` was run on the
capture set only). The 96-photo evaluation subset has 1,536 rows, with no duplicate
photo/pipeline pairs or missing CER values. No error records are
present. The saved unreadability rule excludes none of the 120 capture-set photos.

The datasets under `data/` are excluded from version control. This checkout currently has no `data/`
folder; copy the real photos into `data/real/{Zhuohan,Yibo}/` and copy or generate the synthetic
sets before rerunning. The previously recorded team photo share is
[ECE253 real photos](https://drive.google.com/drive/folders/1pElgznk8dv1iBhuy9Rt7kw4CfFcLpsHw);
its current folder layout and availability were not checked in this review.

## Results supported by the saved CSVs

All values below are mean Tesseract CER, rounded to three decimals; lower is better.
They were recalculated from the existing CSVs during this documentation review, without rerunning
OCR or changing the stored results.

### Individual synthetic studies

| Study | Photos per method | Raw / no enhancement | Classical | Screen-adapted | Neural | Oracle / reference |
|---|---:|---:|---:|---:|---:|---:|
| Perspective | 120 | 0.630 | 0.430 | 0.110 | 0.151 | 0.082 |
| Blur | 180 | 0.356 | 0.401 | 0.313 | 0.305 | 0.178 |
| Reflections and lighting | 180 | 0.231 | 0.370 | 0.062 | 0.135 | 0.056 |

Sources and method names:

- Perspective: `results/persp/{none,baseline_contour,screen_adapted,ai_cornernet,oracle}.csv`.
- Blur: `results/blur/{none,text_l0,text_l0_adapted,ai_deblur,oracle_l0}.csv`.
- Lighting: `results/glare/{none,bg_divide,screen_adapted_full,ai_deglare_v1,oracle_ref}.csv`.

Lighting also has a stronger unadapted comparison, `homomorphic` (CER 0.137). The table's
`bg_divide` is the lighting method used in the existing full classical chain; it is not a claim
that background division is the best standalone classical method.
Detailed comparisons, extra variants, paired tests, and limitations are in the respective
`results/<study>/NOTES.md` files.

### Combined synthetic study

| Pipeline | Development, 120 photos | Test, 60 photos |
|---|---:|---:|
| `none` | 0.807 | 0.837 |
| `classical` | 0.653 | 0.680 |
| `learned` | 0.528 | 0.636 |
| `ours` (A→C→adapted classical B) | 0.819 | 0.766 |
| `ours_noB` (A→C) | **0.218** | **0.214** |
| `ours_BthenC` (A→B→C) | 0.403 | 0.338 |
| `ours_Cre` (A→re-exposed C→B) | 0.278 | 0.230 |
| `ours_CB2` † (A→C→neural B) | 0.213 | 0.219 |
| `ours_CreB2` † (A→re-exposed C→neural B) | 0.215 | - |
| `ours_B2thenC` † (A→neural B→C) | 0.251 | - |

Sources: `results/combo/pipeline_dev.csv` and `pipeline_test.csv`. The saved files contain
11 blind comparison pipelines plus two references (`gt_corners`, `clean`), and the three
post-hoc `*B2*` pipelines: 1,920 development rows and 840 test rows (only the selected
`ours_CB2` was run on test). They predate the four additional single-step comparisons now present in
the runner. A fresh run with the current code therefore has more pipeline rows.

The recorded development-set rule selected `ours_noB` overall and `ours_Cre` among the full
three-step classical/adapted chains. The saved comparisons do not establish a benefit from
adding the adapted classical deblurring step to A→C. Deblurring before rectification was not
implemented or evaluated.

† **Post hoc (2026-12-06, Jiawei):** the neural-deblurring hand-offs were added after the test
results above were known. `ours_CB2` was picked among the three on the development set. Against
A→C it is a small gain on one metric per data set: real CER 0.344 → 0.327 (paired p = 0.01),
synthetic word F1 0.625 → 0.651 (p = 7e-5); the other metric is unchanged. It is reported next
to `ours_noB`, not in place of it. Details: `results/combo/NOTES.md`. `run_pipeline.py` gained the
`*B2*` pipelines and `combo --only` (merges rows into the CSV instead of overwriting it).

### Real photos: evaluation pages only

All rows use the same 96 photos, P07-P30. The three older spot checks and 24 tuning photos are
excluded from this table.

| Pipeline | Meaning | CER |
|---|---|---:|
| `none` | Raw photo | 0.758 |
| `A1` | Classical geometry only | 0.844 |
| `ours_A` | Our geometry only | 0.563 |
| `A2` | Neural geometry only | 0.619 |
| `classical` | Classical A→C→B | 0.792 |
| `ours` | Our A→full-range C→classical B | 0.721 |
| `learned` | Neural A→C→B | 0.652 |
| `ours_noC` | Our A→our classical B | 0.529 |
| `ours_noB` | Our A→our C | **0.344** |
| `ours_BthenC` | Our A→our B→our C | 0.442 |
| `ours_Cre` | Our A→re-exposed C→our B | 0.382 |
| `A_C1` | Our A→background division | 0.469 |
| `A_C2` | Our A→neural lighting correction | 0.560 |
| `A_B1` | Our A→classical Pan L0 | 0.668 |
| `A_B2` | Our A→neural deblurring | 0.547 |
| `ours_CB2` † | Our A→our C→neural deblurring | 0.327 |

Source: `results/real/pipeline.csv`, filtered by the capture-page JSON IDs.
Among the protocol-clean comparisons, A→C has the lowest mean CER and raises word F1 from 0.264
to 0.636. The post-hoc `ours_CB2` † is the lowest of all 16 (CER 0.327, word F1 0.633; 83 of
96 photos better than `none`); this is the pipeline on the final slides.
Our adapted deblurring (`ours_noC`) and neural deblurring (`A_B2`) directly after our A have lower
mean CER than A alone, but the corresponding paired differences are not significant in the
existing analysis.
Do not generalize this to every possible placement or type of deblurring.

The existing full-chain implementations use:

| Comparison group | Geometry | Lighting | Deblurring |
|---|---|---|---|
| Classical | `baseline_contour` | `bg_divide` | `text_l0` |
| Screen-adapted | `screen_adapted` | `screen_adapted_full` | `text_l0_adapted` |
| Neural | `ai_cornernet` | `ai_deglare_v1` | `ai_deblur` |

`hybrid` and `homomorphic` remain additional study methods; they are not the defaults of these
full chains. The neural lighting comparison uses `models/deglare_net_v1.pt`, not the later v2/v3
checkpoints.

## Presentation synchronization and remaining work

The final deck exists in three synced copies (as of 2026-12-06 night):

- **Google Slides** (Jiawei's Drive, shared by hand): the original team deck, and
  "ECE 253 Final Presentation - new", exported from the Claude deck below. Their speaker notes are
  identical; the notes are the talk script.
- **Claude Slides artifact** "ECE 253 Final Presentation" (private to Jiawei). Its source is
  `report/final/deck/project/` (slide HTML + `deck.css`; asset ids in `report/final/deck/blobs.txt`;
  `export_render.py` renders it, `export_pptx.py` builds `report/final/final_presentation.pptx`).
  Its `<aside>` notes for slides 7, 13 and 16 are older than the Google Slides notes.
- Method names on all slides: "Classical" / "Our classic method" / "Our NN method".

Resolved since the 2026-12-07 review:

1. **Mixed pipeline on slide 14.** `screen_adapted → screen_adapted_full → ai_deblur` is the
   named pipeline `ours_CB2` in `run_pipeline.py`, and its per-photo rows are in
   `results/real/pipeline.csv` and `results/combo/pipeline_{dev,test}.csv`. The slide numbers
   0.76 / 0.56 / 0.34 / 0.33 are `none` / `ours_A` / `ours_noB` / `ours_CB2` on the 96 evaluation
   photos. The pipeline is post hoc (†, see above); the slides no longer show the † mark, but the
   slide 14-15 speaker notes say the deblurring step was added after seeing test results. Keep the
   † in NOTES.md files and the final report.
2. Slides 12 and 13 no longer contradict each other: on the 96 real photos our classic deblurring
   (`ours_noC`, 0.529) and our NN deblurring (`A_B2`, 0.547) are on par (paired p = 0.85); slide 13
   is presented as a single-photo case study.

Still open:

1. **Capture-count text on slide 4.** Its description says three members × 40 pages and four
   shots per raw picture, while also referring to 30 pages and 96 evaluation photos. The saved
   capture-set records and dataset notes support two members × 30 pages × two shots.
2. Slide 12's NN deblur bar says 0.31; `results/blur/ai_deblur.csv` gives 0.305 (rounds to 0.30).

Remaining work:

- Final report (due Dec 11): first full draft in `report/final_report/` (`final_report.tex`,
  built `final_report.pdf`; `latexmk -pdf final_report.tex` in that folder). Plots come from
  `make_figs.py` (CSVs only); the photo examples are the rule-picked panels of
  `report/final/make_panels.py`. Method codes: X1 classical as published, X* screen-adapted,
  X2 network; † marks `ours_CB2` and the SmartDoc C2 row (v2). Contribution split: 33.3%
  each (confirmed by Jiawei, Dec 9). Open: teammates should check their sections (A: perspective,
  B: blur).
- Fix the two open slide items above if the deck is reused (slide 4 counts, slide 12 rounding).
- If adapting methods to real data, use only P01-P06 and document the choices; keep P07-P30
  for evaluation. The reserved tuning subset should not be described as a completed tuning run.
- Optional extensions: manual corner annotation, additional capture devices/conditions, and
  deblurring before rectification or with spatially varying models. These are extensions, not
  prerequisites for the already completed capture-set evaluation.

Recorded remaining course deadlines (2026, Pacific time):

| Deliverable | Deadline |
|---|---|
| Final presentation slides | December 7, 11:59pm |
| Final report | December 11, 11:59pm |

The final report should cover title/members, introduction, previous methods, proposed approach
and datasets, results/comparisons/discussion, conclusion/future work, and each member's percentage
contribution totaling 100%. The proposal's LaTeX style and bibliography are available for reuse.

## Known limitations and reproducibility notes

- **Simulation-to-real gap:** both synthetic and real results now exist. Synthetic assumptions
  about screen boundaries, illumination, and camera processing still limit generalization.
- **Real-data coverage:** two members and two laptop/phone setups; no manual corner labels,
  no real-photo geometry oracle, and Tesseract-only capture-set evaluation. Do not claim both
  screens have a particular surface coating without capture metadata.
- **OCR variability:** OCR versions and page layout/reading order can change scores. Interpret
  small changes using paired statistics, word F1, and image inspection rather than a fixed
  CER-difference threshold.
- **Training budget:** the networks used short training schedules; longer-training or full
  convergence comparisons are not documented. The corner-network flip-label correction is in
  `experiments/train_corner.py`, but the saved checkpoint was not retrained after that fix.
- **Reference exposure:** the blur study documents an exposure mismatch between some dark
  inputs and their clean references. Use its gain-compensated fidelity analysis when discussing
  PSNR/SSIM; changing data generation would require regenerating and rescoring results.
- **Text overlap:** prose/code train and test sources are separated, but spreadsheet and
  terminal content share generators. Do not claim all text is disjoint.
- **Post-hoc variants:** retain the labels in the study notes for `ai_cornernet_inset`,
  `text_l0_adapted_ocrsel`, later glare variants/checkpoints, and other choices informed by test
  inspection. They do not replace the corresponding original comparisons.
- **Local reruns:** the raw datasets and a complete Python environment must be restored before
  rerunning in this checkout. During this review the available Python environments could not
  import OpenCV (`cv2`); no OCR, training, data regeneration, or result replacement was performed.

Earlier spot checks, ablations, and detailed failure analyses remain in the versioned
`results/{persp,blur,glare,combo,real}/NOTES.md` files. In particular, the December 4 combo notes'
reference to only three real photos describes that earlier snapshot; use the capture-set CSV
and real-photo notes for the current 120-photo coverage.

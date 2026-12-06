# Project status

Last updated: 2026-12-05. Update this file whenever you finish a piece of work.

## Team and repository
| Member | Artifact | Name |
|---|---|---|
| A | perspective | Zhuohan Zhou |
| B | blur | Yibo Xu |
| C | reflections / illumination | Jiawei Liu |

- Git remote: https://github.com/liuyoshio/screen-photo-ocr (private). `data/`, `logs/` and `scratch/` are not tracked; see docs/SETUP.md.
- Shared storage for the real photos: Google Drive folder "ECE253 real photos" (Jiawei's Drive, subfolders
  A/B/C, created 2026-12-04): https://drive.google.com/drive/folders/1pElgznk8dv1iBhuy9Rt7kw4CfFcLpsHw.
  Download it into `data/real/` to score the photos. Synthetic sets: regenerate (docs/SETUP.md).
- The names are set in `\memberA`, `\memberB`, `\memberC` at the top of
  `report/proposal/proposal.tex`; the title block shows only the names (no course/university line).

## Deadlines (course handout)
| Date | What |
|---|---|
| Nov 3, 11:59pm | Project proposal on Canvas (ready: `report/proposal/proposal.pdf`, 4 pages, double column, ICASSP 2027 template as handout #3 asks) |
| Nov 10 | Sign-up deadline for the update presentation |
| Nov 18-20, 7-10pm (Zoom) | Update presentation; upload slides by Nov 20, 11:59pm |
| Nov 24 | Sign-up deadline for the final presentation |
| Dec 5-7, 7-10pm (Zoom) | Final presentation; upload slides by Dec 7, 11:59pm |
| Dec 11, 11:59pm | Final report |

The handout requires this final report structure:
1. title and members;
2. introduction and motivation;
3. review of previous methods (pros and cons);
4. proposed approach (methods, datasets);
5. simulation and comparisons (results, comparison to other methods, discussion);
6. conclusion and future work;
7. contribution of each member **in percent**.

Grades are scaled relative to the largest contribution. In the handout's example a 60/40 split
gives 100 and 66.67 points, so an even split gives everyone the full project grade.

## Done
- **Shared infrastructure** (`screenocr/`): page renderer (7 themes, exact GT text), phone-photo
  simulator, datasets (train/dev/test), OCR wrappers (Tesseract 5, EasyOCR), metrics, and an
  evaluation harness with paired statistics.
- **Synthetic data** (`data/synth/`):
  - test sets: persp 120, blur 180, glare 180, combo 60;
  - train sets: persp 2000, blur 1200, glare 1200;
  - dev sets (train distribution): persp 120, glare 72, combo 120.
- **Existing dataset**: SmartDoc-QA subset in `data/smartdoc_qa/` (150 Samsung photos, documents
  D1-D10, plus GT text). Each study evaluated its methods on the relevant images.
- **Three single-artifact studies**, each implemented, evaluated, independently audited and
  fixed. Full write-ups are in `results/{persp,blur,glare}/NOTES.md`; figures are in
  `report/figs/`.
- **Proposal** in LaTeX (`report/proposal/`), with the handout #3 sections. On Nov 1 it was
  rewritten at the team's request as a plain essay: continuous paragraphs in simple English (the
  team are non-native speakers), no bullet lists, no bold run-in headings, no abstract. Layout: the
  handout's format, ICASSP 2027 template, two columns, exactly 4 pages including the references
  (`spconf.sty`, `IEEEbib.bst`; originals in `report/proposal/icassp_template/`). `\icasspfalse` at
  the top of `proposal.tex` gives a single-column draft (7 pages). Keep it at 4 pages: any added
  text must be offset by cuts. References: 19, only the methods we use or compare against plus one
  or two per artifact for the literature review, always the original source (no textbook
  citations; venue names abbreviated in `refs.bib`; unused entries stay there). Method names:
  A1/B1/C1 = original classical (contour + homography, Pan L0, background division), "modified" =
  our screen versions, A2/B2/C2 = learned. Table 1 has 3 rows (none / classical / modified /
  learned / true info). The data collection plan in it is about 50 photos per member (8-12 per
  condition, at least one glossy screen) plus some combined photos, with clicked corners and no
  tripod reference shots. Its numbers and method descriptions were fact-checked against the CSVs,
  NOTES and code by an independent reviewer (Nov 1). Fig. 1(a) is our own photo IMG_8375 (1600-px
  copy in `report/proposal/figs/real_IMG_8375.jpg`); (b) and (c) are simulated test photos
  (`make_teaser.py` rebuilds the figure).

### Headline results (Tesseract CER, synthetic test sets, lower is better; † = post hoc)
| Study | none | unadapted conventional | screen-adapted | learned | oracle / reference |
|---|---|---|---|---|---|
| A perspective (120) | 0.630 | 0.430 (contour, 46% success) | **0.110** (99% success) | 0.151 (CNN); 0.081 (CNN inset †) | 0.082 (GT corners) |
| B blur (180) | 0.356 | 0.462 / 0.385 (cepstrum + Wiener / RL), 0.401 (Pan L0) | 0.313; 0.257 (+ OCR fallback †) | 0.305 (NAFNet-style) | 0.178 (non-blind L0, true PSF) |
| C glare (180) | 0.231 | 0.253 CLAHE, 0.370 bg-division, 0.426 Sauvola, 0.137 homomorphic | 0.083 (`screen_adapted`); **0.062** (`screen_adapted_full`) | 0.135 (v1); 0.128 (v2 †) | 0.056 (clean capture) |

### Real photos (our 96 evaluation-page photos, Tesseract CER; `results/real/NOTES.md`)
| | none / no step | unadapted conventional | screen-adapted (ours) | learned |
|---|---|---|---|---|
| A perspective (raw photo) | 0.758 | 0.844 (contours) | **0.563** | 0.619 (CNN) |
| C after our A | 0.563 | 0.469 (division) | **0.344** | 0.560 (U-Net) |
| B after our A | 0.563 | 0.668 (Pan L0) | 0.529 (n.s. vs none) | 0.547 (NAFNet, n.s.) |
| Full pipeline | 0.758 | 0.792 (A1 → C1 → B1) | **0.344** (A → C) | 0.652 (A2 → C2 → B2) |

### Methods to use in the combined pipeline and on real photos
| Role | A perspective | B blur | C glare |
|---|---|---|---|
| unadapted | `baseline_contour` | `text_l0` (or `blind_cep_rl`) | `homomorphic` (best unadapted) |
| adapted | `screen_adapted`, `hybrid` (best on combo dev) | `text_l0_adapted` | `screen_adapted_full` |
| learned | `ai_cornernet` | `ai_deblur` | `ai_deglare_v1` (protocol-clean) |

All of these live in `screenocr.methods.{perspective,deblur,illumination}`. Post-hoc variants
(`ai_cornernet_inset`, `text_l0_adapted_ocrsel`, `ai_deglare` v2, `*_kd04`) may appear only as
extra, labelled rows, never in a headline pipeline. The blur NOTES recommends `_ocrsel` for the
synthetic, Tesseract-scored pipeline. Run it as an extra row next to `text_l0_adapted`.

## Next tasks (in priority order)

### 1. Real-photo capture kit and real data (required: "must collect your own data")
**Spot check in place (2026-10-31):** `capture_kit/make_pages.py` renders two text pages (P1 doc_light,
P2 code_dark; test-split text) for each screen of the development Mac (`mbp` 1512x982, `dell` 1600x900)
into `capture_kit/pages/<screen>/`. Show one full-screen, photograph it, and score the photo with
`python experiments/eval_photo.py <photo> [--screen mbp]`. The page is identified by OCR; the script
runs none / four detectors / illumination / deblurring and writes `results/real/spot_check.csv` and
images in `scratch/real_check/`. It was tested on simulated JPEG and HEIC photos. The full kit below
is still not started.

**Capture set for the final presentation (2026-12-04, Jiawei).** `capture_kit/make_pages.py` now also
renders 30 pages P01-P30 (every theme; 12 dark, 18 light, interleaved; test-split text, seeds from
7,100,000, each page's text clearly different from every other page) for four screen shapes: `mbp`
1512x982, `dell` 1600x900, `r16x10` 1440x900, `r3x2` 1500x1000 (`--screen NAME WxH` adds one). P01-P06
are the **tuning** pages (methods may be adapted on their photos), P07-P30 the **evaluation** pages.
P1/P2 are unchanged (byte-identical PNGs). A page shows more lines on taller shapes, so the GT text
depends on the shape: score photos with `eval_photo.py --screen <shape>`. `capture_kit/viewer.html`
shows the pages full screen (shape preselected from the screen's aspect; arrows/click, F, page id for
1.5 s). `capture_kit/PROTOCOL.md` is the one-hour shooting plan (about 20 photos per member: A angles,
B defocus/shake, C window/lamp/ceiling/low brightness, 4 combined each); photos are named
`<member>_<shape>_<condition>_<nn>[_<page>].<ext>` (e.g. `C_mbp_lamp_04.heic`), one folder per member
with a `notes.txt`. `eval_photo.identify` now adds a
text-layout match to the OCR match: OCR alone found the page on 4 of 8 simulated combo photos, the sum
on 40 of 40 (the aspect tie-break picked the wrong shape once, hence `--screen`). The three Oct 31
photos are no longer on the Desktop, so the new identification was not re-run on them. Done since: see
"Real capture set" below.

**Real capture set (2026-12-05, Jiawei; `results/real/NOTES.md`).** Zhuohan and Yibo each photographed
the 30 pages twice at the `mbp` shape (120 photos: iPhone 12 Pro Max + MacBook Pro 13″; 48 MP iPhone +
ROG 16″ laptop), in `data/real/<member>/` and the team Drive folder. Every pipeline of
`experiments/run_pipeline.py` (15, including one artifact at a time after our A) was run on all of
them (`run_pipeline.py real ... --screen mbp`; tables with `run_pipeline.py summary`). On the 96
evaluation-page photos our A → C is best (CER 0.758 → 0.344; classical chain 0.792, learned chain
0.652; p < 1e-13), our A and our C are each the best method of their artifact, and no B method helps.
Jiawei's own reflection photos were not taken. Nothing has been tuned on the real photos yet (P01-P06
are reserved for that).

**First real photos (2026-10-31, iPhone 16 Pro, MacBook screen, page mbp/P1 only;
`results/real/spot_check.csv`).** Tesseract CER:
- IMG_8375, about 25° oblique: none 0.418; baseline_contour 0.008, ai_cornernet 0.009,
  screen_adapted 0.073. The adapted detector's quad is fine; Tesseract dropped the title line there,
  which is OCR layout noise.
- IMG_8376, near frontal: none 0.144; all detectors 0.006-0.008.
- img_20261031_224210, close-up with defocus, a lamp glare spot and low contrast: none 0.915;
  screen_adapted 0.342; then homomorphic 0.157, screen_adapted_full 0.181, text_l0_adapted 0.229,
  ai_deblur 0.397 (worse than no deblurring: a sim-to-real gap). Chaining illumination with L0 did
  not help (0.247 / 0.499).
- The macOS menu bar was visible (Preview was not in true full screen), so the detected screen
  includes it.
- Not yet tested: the dark page P2, which is where the baseline detector failed in simulation.
- The blurry close-up, examined in detail (rectified page, re-saved as JPEG, so the CERs differ by
  about 0.05 from the table above; Tesseract noise). CER: input 0.282; text_l0_adapted 0.174, which
  visibly sharpens the left half but rings on the right half; published text_l0 0.457; ai_deblur 0.333,
  which leaves the image almost unchanged; homomorphic 0.161, contrast only. The blur grows from
  left to right because the close-up is tilted in depth, so one global kernel cannot fit it: real
  evidence for patch-wise kernels (task 3). L0 estimates a compact blob of about 7-9 px; the cepstrum
  estimates a 13 px disk.
- Baselines added to `eval_photo.py` on Nov 15 (bg_divide and ai_deglare_v1 for C, published text_l0
  for B); the three photos were re-run and the earlier rows reproduced exactly. Close-up, after
  screen_adapted rectification: **bg_divide 0.146**, homomorphic 0.157, screen_adapted_full 0.181,
  ai_deglare_v1 0.291; text_l0 0.293, text_l0_adapted 0.229. On all three photos of this light page
  plain division is as good as or better than our C method (IMG_8375 0.007 vs 0.009, IMG_8376 0.005
  vs 0.006). On the close-up the saturated-highlight fill in `screen_normalize` turned the lamp spot
  into a white blob and erased readable words. **Addressed on Nov 15** (results/glare/NOTES.md 4.8):
  `screen_normalize(fill=...)` variants compared on train/dev photos only by a rule fixed in advance
  (`experiments/glare_fill_tuning.py`); the corrected run picks `fill='obs'`
  (`screen_adapted_full_fill_obs`, labelled † because it was run after one test run of `fill='none'`).
  It has exactly the reported test CER (0.0620 on all 180 photos) and is identical on dark pages. On
  the close-up the words are visible again but OCR barely moves (0.181 -> 0.179), and division is still
  better there (0.146). That photo motivated the change, so new real photos must confirm it. The
  default `fill='grow'` is unchanged, so every earlier CSV stays valid.
- **Lamp-spot halo, Nov 15** (results/glare/NOTES.md 4.9): even with `fill='obs'` our output kept a grey
  ring and bold words around the lamp spot, because the slope-limited (cone) light-mode envelope and the
  clip step inflate the background next to a compact highlight. New variant
  `illumination.screen_adapted_full_flat` †: a flat background closing 3 x pitch wide, no slope limit,
  no clip step; chosen on 192 train/dev photos by a rule fixed in advance
  (`experiments/glare_spot_tuning.py`, `results/glare/spot_tuning.csv`: CER 0.102 -> 0.081, p = 8e-4;
  sheets not worse). Test (one run): 0.0576 vs 0.0620 (p = 0.59, n.s.; dark pages +0.0004, p = 0.033).
  Close-up: halo gone, CER 0.179 -> 0.169; division still 0.146. Labelled † (designed after the test
  results and prompted by that photo). `screen_adapted_full` stays the reported method; nothing in
  `screen_normalize` changed (the variant only passes options), so every earlier CSV stays valid.
  `eval_photo.py` now also runs it. Next: confirm on new real photos, especially light pages with lamp
  spots and spreadsheets.

**Decisions the team must make first:**
- which monitors and phones to use;
- page resolution and display scale;
- how to split the real photos into a tuning subset and an evaluation subset (for example by
  page id);
- where the master copy of the photos is stored.

**Deliverables:**
- `capture_kit/make_pages.py` renders N (default 12) test pages, covering all themes.
  - API: `img, meta = render.render_page(seed, 'test', theme=t, res=(W, H))`. `img` is HxWx3 uint8
    RGB; `meta` has theme, res, seed, split, font, font_size, lines [{text, bbox}], text.
  - Use one of `render.RESOLUTIONS`. The fonts are 13-44 px absolute, chosen for 1440-1600 px wide
    pages, so do not render at Retina or 4K native resolution. Display the page scaled to full
    screen instead.
  - Save `capture_kit/pages/<page_id>.png` and a `.json` with `meta` plus the display scale.
  - Use page seeds that differ from the synthetic test seeds.
- `capture_kit/viewer.html` is a self-contained full-screen viewer: arrow keys or click to change
  page, F for full screen, cursor hidden, the page id shown briefly.
- `capture_kit/PROTOCOL.md` is the shooting matrix per member:
  - A: 0/15/30/45 degrees;
  - B: tap-to-focus off the screen for defocus, hand-held shake in a dim room;
  - C: window behind the photographer, desk lamp, ceiling light, low/high brightness, matte vs
    glossy;
  - combined conditions;
  - at least 2 screens and 2 phones, about 10 photos per condition, about 50 photos per member
    (the plan stated in the proposal);
  - optional: tripod reference shots for B and C (needed only for PSNR/SSIM on real photos);
  - file names `<member>_<condition>_<level>_<page_id>_<n>.jpg`, exported as JPEG, not HEIC.
- `capture_kit/annotate.py` lets you click 4 corners per photo (cv2 mouse callbacks) and saves a
  `.json`. Use it on a subset to measure corner error on real photos.
- `experiments/run_real.py`:
  - Parses `data/real/**/*.jpg` and loads the GT from `capture_kit/pages`.
  - Resizes the photos to the simulator's 2400x1800 camera scale before detection. The detectors
    and the metric aspect assume roughly hfov 66 deg; record the phone's real field of view.
  - Runs none / unadapted / adapted / learned pipelines with blind detection, using GT corners only
    where photos were annotated.
  - Writes one CSV per pipeline, `results/real/<pipeline>.csv`, with columns id, member, condition,
    level, page_id, phone, screen, method, method_time, `tesseract_cer/wer/wf1` (and
    `corner_err` where annotated). This keeps `evalkit.paired_compare` working.
  - Also writes `results/real/NOTES.md`.
  - Good templates for a resumable, OCR-only loop: `run_persp.run_smartdoc` and
    `run_glare.run_smartdoc`.
- Test the kit end to end before real photos exist. Create fake "real" photos from the kit's own
  pages with `_, p, _ = datasets.sample('combo', i, 'train')` and
  `photo, m, _ = simulate.simulate(page_img, p, seed)`, in `scratch/`, and delete them afterwards.
- `data/real/` is git-ignored and **cannot be regenerated**. Keep the master copy on the team's
  shared storage and record its location above.
- Keep the real tuning subset disjoint from the real evaluation set. The handout requires adapting
  methods to your own data.

### 2. Combined pipeline and order ablation (all members)
**First version done (2026-12-04, Jiawei)**: `experiments/run_pipeline.py`, write-up in
`results/combo/NOTES.md`. On the 60 combo test photos (CER): none 0.837, classical chain 0.680, learned
chain 0.636, **our A → C 0.214** (headline, picked on the 120 dev photos by a rule fixed beforehand),
our full A → C(re-exposed) → B 0.230 (n.s. vs A → C), clean capture 0.062. Deblurring does not help in
any order (likely a spatially varying blur after rectification; not verified). C's full-range output
must not be fed to B (strokes doubled). On our real photos the same pipeline is best
(0.758 → 0.344, `results/real/NOTES.md`). Still open below: a "best mix" across members, and tuning
on the real photos.
- Write `experiments/run_combo.py` for `data/synth/test/combo` (60 photos). Start from the raw
  photo; use GT only for oracle references.
- Pipelines: none; geometry only; full pipelines with the unadapted / adapted / learned methods
  from the table above; and a best mix of protocol-clean methods.
- Order ablation: rectify -> remove reflections -> deblur, vs. rectify -> deblur -> remove
  reflections, vs. deblur before rectification.
- Write `results/combo/<pipeline>.csv` with the same columns as evalkit, and
  `results/combo/NOTES.md`.
- `evalkit.evaluate` does not chain methods. Write a small runner that reuses `ocr.tesseract`,
  `metrics.text_scores` and `evalkit.rectify_from`.
- Tune pipeline choices on `data/synth/dev/combo` (120), never on the combo test set.

### 3. Sim-to-real adaptation
Run every method on the real photos, analyse the failures, and re-tune or modify the methods on the
real tuning subset. Report the sim-to-real gap honestly, especially for the learned models.

### 4. Presentations and final report
- Update presentation (Nov 18-20): drafted on Nov 15 as a Claude Slides deck (private to Jiawei;
  share it from its Share menu, export PPTX/PDF from there): https://claude.ai/artifact/B8gNr9zwBfeJEDYYy8b4uq.
  10 slides in the format the course asks for (title, objective + metrics, one slide per artifact,
  datasets, one results slide per artifact, next steps), about 8 minutes, presenter per slide
  (Jiawei: title, objective, C, results C; Zhuohan: A, datasets, results A; Yibo: B, results B,
  next steps). Each slide's speaker notes hold its part of the talk script. Numbers: the synthetic test CSVs, the glare/persp NOTES splits
  and `results/real/spot_check.csv`. Each results slide shows a comparison grid (input, original
  classical, ours, learned, reference) on a simulated dark page picked by a fixed rule (median gain of
  ours over the original classical method among dark pages; persp_0091, blur_0097, glare_0003; C adds
  glare_0082, the median page among the 14 dark pages where homomorphic is >0.1 CER worse than ours)
  and on one real photo; the slide text says where ours does NOT win (A1 on the tilted real photo,
  NAFNet ties B overall, division on light pages for C). Panel scripts: `report/update/prep_compare.py` and `prep_compare2.py`
  (run from the repo root after `eval_photo.py`; they write to `scratch/deck_panels/`). The three
  artifact slides list our modification as "screen problem → fix" lines (Nov 16), from section 2 of
  each NOTES. The talk script is `report/update/script.md` (Nov 16: rewritten in plain words for an
  audience without image-processing background, about 1,050 words = 8 min). Zhuohan and Yibo: please check your slides (A, B)
  and your parts of the script. Still open on the deck: the team name placeholder.
- **Final presentation (Dec 5-7, slides due Dec 7 11:59pm)**: Claude Slides deck "ECE 253 Final
  Presentation" (private to Jiawei; Share menu for sharing, PPTX/PDF/Google Slides export):
  https://claude.ai/artifact/CvfSXXeFYYPjMP7fGCgTgf. 16 slides in the course format, the extra slides
  used for bigger pictures: title; objective and artifacts (our own photos as examples); two dataset
  slides (simulated, ours); then for A, C, B in pipeline order three slides each: methods (classical,
  ours adapted to screens, learned), results (simulated and real charts side by side), examples on our
  photos; the combined pipeline (chart + raw → straightened → + light strips); conclusion. A small tracker
  (Perspective · Reflections & light · Blur · All three) at the top of the section slides shows where
  the talk is; the bottom corner shows only the page number (no speaker or section footer). The slides avoid the internal A/B/C and A1/A2 codes (the audience does not know them):
  methods are named "classical", "ours", "learned" plus the step (straightening, light correction, deblurring).
  Speakers: Jiawei title, objective, C, conclusion; Zhuohan datasets, A; Yibo B, combined. The
  speaker notes are the talk script, written to name few numbers aloud (feedback on the update talk:
  too much number reading); `python report/final/make_script.py` collects them into
  `report/final/script.md` (16 slides, about 1,050 words, 7:05 at 140 words per minute). Deck source is versioned in `report/final/deck/` (publish changes from
  there; `deck/preview.py` renders slides locally with headless Chrome). Panels:
  `report/final/make_panels.py all` (examples picked by fixed rules, written in its docstring).
  Still open: the team name on the cover.
- Final report (Dec 11): LaTeX. Reuse the style of `report/proposal/` and its `refs.bib`. The
  content comes from the NOTES.md files, `results/combo` and `results/real`. State contribution
  percentages that add up to 100.

## Open issues and known limitations (details in each NOTES.md, "Limitations")
- **All results are synthetic so far.** The simulator implements assumptions that some
  adaptations exploit: additive reflections and the auto-exposure rule (C), and a perfectly uniform
  bezel and the exact field of view (A). Real photos are the decisive test.
- **Post-hoc variants** are labelled with † in `results/{persp,blur,glare}/NOTES.md` (the
  proposal reports none of them):
  - `ai_cornernet_inset` (A);
  - `text_l0_adapted_ocrsel` (B);
  - `ai_deglare` v2 and `screen_adapted_*_kd04` (C).

  The protocol-clean counterparts are `ai_cornernet`, `text_l0_adapted`, `ai_deglare_v1` and
  `screen_adapted(_full)`.
- **Reference exposure mismatch** (in the shared `datasets.make_sample`). `rec['ref']` is metered
  without blur, so blurred dark-mode photos are about 20% brighter than their references (fitted
  gain 0.82; see the blur NOTES). Raw PSNR on dark pages is therefore partly an exposure measure,
  and gain-compensated PSNR is reported. Fixing this requires regenerating data and re-running
  everything, so it has not been fixed.
- **Text sources**: train and test text is disjoint only for prose and code. Spreadsheet and
  terminal pages use the same generators in both splits.
- **Under-trained models**: all three networks were trained for 15-20 minutes on a shared machine.
  The corner CNN has a known flip-augmentation label offset of about 1 px. It is fixed in
  `train_corner.py`, but the model was not retrained.
- **Tesseract noise**: CER differences of about 0.01-0.03 are not interpretable. Use wF1 and the
  "w/o sheet" numbers as well.
- **Kernel memo**: `DEBLUR_KCACHE` (`data/cache/blur_kernels/<version>/`) is keyed by a hash of the
  kernel-stage source code (`deblur.kernel_stage_version()`). If you add a helper to the kernel
  stage, add it to `deblur._KSTAGE_FUNCS`.
- Real photos: 120 from two members only (two phones, two matte laptop screens); no hand-marked corners, so no detection accuracy or oracle on real photos; Tesseract only (`results/real/NOTES.md`, Limitations).
- `corpus._clean` strips newlines before words are re-joined, so some docstring words appear glued
  ("abytes"). The GT text is glued in the same way, so the scores are unaffected; fixing it would change all data.

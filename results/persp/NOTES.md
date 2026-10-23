# Perspective distortion (Member A) — notes

> **†** = post hoc: `ai_cornernet_inset` (its inset was tuned on dev, but the idea came from analysing test-set failures). Report it next to the protocol-clean `ai_cornernet`, never instead of it.

Artifact: the phone is not parallel to the monitor, so the screen appears as a general
quadrilateral; text is foreshortened, sheared and surrounded by bezel and room background.
The methods find the four corners of the screen's **active area** (TL, TR, BR, BL) and the
aspect ratio, then the photo is rectified (`evalkit.rectify_from`, 1920 px wide) and OCR'd.

Code: `screenocr/methods/perspective.py` (all methods), `experiments/run_persp.py` (driver: eval /
easy / smartdoc / failures / jitter / timing / tables / figs), `experiments/train_corner.py` (CNN),
`experiments/make_persp_dev.py`, `persp_dev.py`, `persp_tune_score.py`, `persp_tune_hybrid.py`,
`persp_margin.py` (development, tuning and controlled experiments, train distribution only).
Weights: `models/corner_net.pt`. All tables: `results/persp/tables/tables.md` (T1-T14, regenerate
with `run_persp.py tables`). Figures: `report/figs/persp_cer_vs_angle.png` (CER / wF1 / success vs
tilt), `persp_corner_cdf.png` (corner-error CDF, all and dark-only), `persp_dark_light.png` (dark vs
light content), `persp_aspect.png` (aspect error with GT corners), `persp_margin.png` (controlled
bezel-sliver experiment and CNN inset), `persp_qualitative.png` (examples). Dev / tuning logs:
`logs/persp_dev/`, `logs/persp_tune_ablate.log`, `logs/persp_margin.log`, `logs/persp_combo_dev2.log`,
`logs/persp_tune_hybrid2.log`. Results from before the audit fixes: `logs/persp_old/`.

**Summary.** The unadapted document scanner finds the screen in 46% of the test photos (10% of
dark-mode ones) and reaches CER 0.43 (no correction: 0.63). The screen-adapted detector (line
hypotheses + bezel model + sub-pixel line fit + metric aspect) finds it in 99% (98% dark) with a
median corner error of 0.06% and CER 0.110 (0.049 without the `sheet` theme), statistically
indistinguishable in CER from the oracle corners (0.082 / 0.047), with a small but significant wF1
gap (-0.010). With fairly re-tuned ablations the bezel model is still the most important
modification (success 73% -> 99%), but its OCR benefit is smaller than first reported; refinement
and metric aspect improve the geometry, not the OCR. The CNN is the most robust detector (100%) but
less accurate (median 0.31%), and on light pages a sliver of bezel makes Tesseract return nothing; a
1% inset (chosen on the dev set) removes this and brings it to oracle-level CER. Under blur + glare
(combo dev set, n=120, with OCR) the hybrid (CNN prior + line fit) is significantly more robust and
more accurate than every other detector and is recommended for the combined pipeline. Tesseract's
output is chaotic under sub-pixel changes of the rectification: shifting the GT corners by 0.25 px
moves the oracle's CER from 0.082 to 0.111 (T14), so CER differences of a few hundredths between good
detectors are not meaningful. On SmartDoc-QA (paper) the adaptations neither help nor hurt; its bad
lighting condition L3 turns out to be an illumination problem that rectification exposes.

### Revision after the independent audit (what changed and why)

* **Fair ablations (major).** `_nobezel` kept the weights tuned *together* with the bezel terms; its
  positive area prior then pushes the selection to the outer monitor outline, so the ablation
  measured "bezel terms off, area prior left wrong". All ablations were re-tuned on the same 420
  train-distribution samples with the same criterion (`persp_tune_score.py ablate`; `RETUNED` in
  `perspective.py`) and evaluated in full (`*_rt`, T1/T4b/T5). Key finding 3 is reworded (3.4).
* **Half-pixel mapping bug (fixed).** Working-resolution quads (INTER_AREA, s = 0.5) were mapped back
  as q/s instead of (q + 0.5)/s - 0.5 (`work_to_full`); the `_norefine` ablation was biased by
  0.5 px. Fixed in `screen_detect`, `hybrid` and the tuning scripts; every affected evaluation was
  re-run (adapted, all ablations, hybrid, EasyOCR subset, SmartDoc, combo dev, failure modes). The
  score weights and hybrid constants were re-checked on the fixed dumps and are unchanged
  (`logs/persp_tune_ablate.log`, `logs/persp_tune_hybrid2.log`).
* **Re-running exposed Tesseract's instability:** after the fix the adapted/hybrid corners moved
  by a median 0.0008% of the diagonal (0.02 px), yet Tesseract CER changed on 84/120 photos and the
  mean moved 0.100 -> 0.109 (n.s.). All numbers below are from the re-run; a dedicated test-retest
  experiment was added (T14, 3.11).
* **Controlled bezel-sliver experiment** (`persp_margin.py`, dev set, T13, `persp_margin.png`) instead
  of relying on the confounded pooled T12, and a new **`ai_cornernet_inset`** variant whose inset was
  chosen on that dev experiment.
* **Combo dev set extended from 40 to 120 samples** (80 new, generated after the recommendation was
  made) and evaluated **with OCR** and paired tests (McNemar, Wilcoxon) (T10, 3.9).
* Adapted-vs-oracle paired tests (T4c), mean *and* median aspect error for every method (T1), the
  `web_light` failures' small OCR cost (3.3), the GT-convention floor (3.1), SmartDoc-QA lighting vs
  viewpoint confound resolved with the 50 frontal single-distortion lighting photos (3.8), corrected
  claims about the score terms (2.2), CNN flip-augmentation label fixed in code (2.3, not retrained).

## 1. Data and protocol

* **Test (final numbers only):** `data/synth/test/persp`, 120 photos, tilt levels 0/15/30/45 deg
  (30 each; yaw/pitch combined, roll up to 8 deg), 7 themes. 49 photos have *dark content*
  (median luminance of the GT-rectified screen < 100: `code_dark`, `terminal`, dark slides),
  71 light. Bezels: black (albedo 0.03/0.05) or silver (0.25), width 15-60 screen px.
* **Development / tuning (train distribution only):** a dev set of 120 extra samples drawn from
  the *train* sampler with indices 9000+ (`make_persp_dev.py` -> `data/synth/dev/persp`; disjoint
  from the 2000 training samples and from the test set), plus train samples 0-299 (score-weight
  and ablation tuning: 420 samples in total). The dev set also hosts the controlled bezel-sliver
  experiment and the choice of the CNN inset (3.6). A second dev set of 120 *combo* samples from the
  train sampler (`data/synth/dev/combo`; the first 40 existed when the pipeline detector was chosen,
  80 were generated afterwards as a confirmation set) is used only for the robustness check in 3.9.
  The test set was looked at once visually (a montage of GT corners) before development; no number
  from it was used to choose anything. All constants of the original methods were frozen before the
  test runs. The revision's new constants (`RETUNED`, `CNN_INSET`) were set afterwards, but only from
  train/dev data with selection rules fixed before those runs; note, however, that the *idea* of the
  inset variant came from the analysis of the CNN's light-page failures on the test set (audit), so
  `ai_cornernet_inset` is not a blind, pre-registered method in the way the others are.
* **Training data for the CNN:** `data/synth/train/persp`, all 2000 samples.
* **Existing dataset:** SmartDoc-QA subset (Samsung phone, paper documents, no corner ground truth,
  OCR only, text GT `page_<D>.txt`): (M) the 40 multi-distortion images without blur - 8 documents x
  5 viewpoints (a/b = 0/0 frontal and -10/-5, -10/5, -5/10, 5/10 deg) under lighting L2 (16), L3 (16)
  or L4 (8); (S) the 50 single-distortion lighting images (10 documents, frontal, L1-L5), which
  separate lighting from viewpoint.
* Detection success = mean corner error < 2% of the GT diagonal (`metrics.corner_error`).
  OCR: Tesseract 5 LSTM (`--psm 3`) on all 120; EasyOCR on a 32-photo stratified subset.
  Paired statistics: Wilcoxon signed-rank on per-photo differences; exact McNemar for success.

## 2. Methods

| name | category | what it is |
|---|---|---|
| `none` | none | OCR on the raw photo |
| `oracle` | oracle | rectified with the GT corners and the true aspect |
| `baseline_contour` | baseline (conventional, **unadapted**) | classic open-source document scanner |
| `screen_adapted` | conventional, **adapted to screens** | line hypotheses + bezel model + refinement + metric aspect |
| `ai_cornernet` | AI | small U-Net, 4 corner heatmaps, soft-argmax |
| `ai_cornernet_inset †` | AI, **post hoc** | the CNN quad moved 1% of the diagonal inwards (dev-tuned) |
| `hybrid` | AI + adapted | CNN corners as a prior over the adapted line hypotheses |
| `baseline_contour_aspect`, `screen_adapted_{noaspect,norefine,nolog,nochroma,nobezel}` | ablations | one change each, full method's constants |
| `screen_adapted_{nolog,nochroma,nobezel}_rt` | fair ablations | the same, remaining constants re-tuned |

### 2.1 `baseline_contour` (unadapted existing method)
The widely copied "4-point document scanner" recipe (PyImageSearch / many OpenCV tutorials):
resize to 500 px height, grayscale, 5x5 Gaussian blur, `Canny(75, 200)`, `findContours`,
`approxPolyDP(0.02 * perimeter)`, the largest convex 4-gon wins; full frame if none. Output aspect
= mean of opposite side lengths (`aspect=None`). It was designed for a bright sheet of paper on a
darker desk: one strong closed boundary, fixed gradient thresholds, no notion of a bezel. (It maps
the 500-px contour back with `* ratio` as the original does, i.e. with a 1.3 px half-pixel bias, which
is negligible next to its errors and kept for fidelity.)

### 2.2 `screen_adapted` (the conventional method modified for screens)
What is different about screens, and the modification that addresses it:

1. **Dark mode -> low luminance contrast at the active-area boundary.** A dark editor
   (sRGB 30) next to a black bezel is a step of ~15-20 grey levels, far below Canny's fixed 75.
   *Modification:* all edge evidence is computed on **log linear luminance** (a contrast-ratio
   measure, so a 30-vs-12 step counts like a 200-vs-80 step) and the LSD line detector
   (a-contrario, no gradient threshold to tune) replaces Canny.
2. **Coloured content next to a grey bezel of the same luminance** (e.g. a dark-blue slide on a
   silver bezel in a dim room). *Modification:* CIELAB a*/b* chroma channels are added as extra
   evidence (LSD on every channel; every score term takes the best channel).
3. **The bezel creates two nested, parallel, strong boundaries** (active area/bezel and
   bezel/background); the largest-quad rule of the baseline picks the outer one, or a background
   object, or a content rectangle (title bar, editor pane, highlighted word).
   *Modification:* segments are merged into long lines, every 2+2 combination of the top-12
   near-horizontal / near-vertical lines is a hypothesis, and each hypothesis is scored with
   (a) edge support along the interior 84% of each side (dominant polarity only), (b) step
   consistency along each side, (c) a **bezel model**: the ring just outside the active area is
   one material, so it must be uniform along every side and the same on all four sides
   (`u_out`), (d) the inside/outside contrast must have the same sign on all four sides, (e) an
   area prior. The weights were set by random search on the 420 train-distribution samples
   (`persp_tune_score.py`; criterion: selected hypothesis < 1% of the diagonal, 94.8%). On these
   samples the selection is driven by edge support, the bezel-uniformity term (`w_bezel` = 0:
   38%) and the contrast term (`w_contrast` = 0: 94.0%); the step and area terms are **redundant**
   (`w_step` = `w_area` = 0 gives the same 94.8%), an inside-ring uniformity penalty is **neutral**
   (`w_uin` = 1: 95.0%, one sample; kept at 0 for simplicity) and so is the edge scale tau in
   0.03-0.06. (The earlier claim that the inside-ring penalty "only hurts" was wrong.)
4. **Corners may be rounded, cropped by the frame or hidden by glare.** *Modification:* corners
   are intersections of fitted lines, and sides are sampled away from the corners.
5. **Accuracy.** *Modification:* sub-pixel refinement at full resolution: 48 normal profiles per
   side, derivative peak of the side's own polarity nearest to the hypothesis (so the outer bezel
   edge, which has opposite polarity for a silver bezel, is not grabbed), parabolic interpolation,
   RANSAC + total-least-squares line fit, corners by intersection. The working-resolution quad is
   mapped to full resolution with the pixel-centre convention of `cv2.resize`, (q + 0.5)/s - 0.5.
6. **Aspect ratio.** Paper scanners use the mean side lengths, which under-estimates the
   foreshortened dimension (10% at 45 deg even with perfect corners, `persp_aspect.png`).
   *Modification:* **metric rectification** from the homography with an approximate focal length
   (Zhang & He 2007, whiteboard scanning): `f = W / (2 tan(hfov/2))` with a typical phone
   hfov = 66 deg and the principal point at the image centre.

Runtime 0.87 s per 2400x1800 photo in one process (median, T11; 0.55 s without the refinement;
working resolution 1200 px).

### 2.3 `ai_cornernet`
U-Net-ish CNN, 0.95 M parameters: 5 stride-2 encoder stages (24-32-64-96-128 channels) with a
global-context vector, decoder with skip connections to stride 2, 4 heatmaps (160x208) and a
DSNT-style soft-argmax. Input: photo resized to 384x288 and zero-padded by 16 px (corners
slightly outside the frame stay representable). Loss: L1 on corner coordinates + cross-entropy
to a Gaussian heatmap target. Augmentation: horizontal flip (with corner re-ordering), random
affine (+-6 deg, scale 0.88-1.08, shift +-4%), gamma / gain / white balance, broad additive glare
blobs, Gaussian blur, noise, grayscale. Training: 2000 train photos, AdamW 2e-3, cosine schedule
over a 16 min wall-clock budget on MPS (9 epochs; the machine was heavily loaded), checkpoint
selected on the dev set. Dev: mean corner error 0.51%, median 0.34%, 97.5% < 2%.
The aspect is computed from the predicted corners with the same Zhang-He formula.
*Known flaw (fixed in code, not retrained):* the flip augmentation mapped a label L to w - L
instead of w - L - s (labels are full-res coordinates times s = 0.16), a ~1 full-res px x-jitter on
flipped samples (~0.02% of the diagonal, vs the CNN's 0.31% median error); `models/corner_net.pt`
is the network trained with the old mapping.

### 2.4 `ai_cornernet_inset`
The CNN's corner noise (~0.3%) is harmless on dark pages and harmful on light ones, because a
sliver of black bezel left inside the crop breaks Tesseract's page segmentation (3.6). The CNN
quad's sides are therefore moved inwards, parallel to themselves, by `CNN_INSET` = 1% of the
diagonal (`offset_quad`). The inset was chosen on the dev set (98 photos without `sheet`) as the
value of {0, 0.3, 0.6, 1.0}% with the lowest mean Tesseract CER (0.074 / 0.069 / 0.071 / 0.067; the
last three are within noise of each other, the rule was fixed before the run). Moving the GT
corners inwards by up to 1% costs nothing on the dev set (T13), because page content has margins.
Its corner error and "success" are deliberately offset and not a quality measure.

### 2.5 `hybrid`
The CNN decides *which* boundary is the screen; the line fit provides the accuracy: among the
adapted method's hypotheses, pick argmax(score - 4 * distance_to_CNN_corners[%]) with hypotheses
further than 5% from the CNN excluded (constants by grid search on dev, `persp_tune_hybrid.py`;
re-checked after the mapping fix: same optimum), then refine as in 2.2. Falls back to the CNN
corners if no hypothesis is close.

## 3. Results (test split, final numbers)

All numbers below are from `results/persp/tables/tables.md`. Tesseract on all 120 test photos
unless stated otherwise. "success" = mean corner error < 2% of the GT diagonal.

### 3.1 Main table (T1)

| method | category | corner err mean / median [%] | success | aspect err mean / median [%] | CER | WER | wF1 | CER w/o `sheet` | time [s] |
|---|---|---|---|---|---|---|---|---|---|
| `none` | none | - | - | - | 0.630 | 0.753 | 0.386 | 0.587 | - |
| `baseline_contour` | baseline (unadapted) | 16.25 / 2.39 | 45.8% | 100.9 / 9.9 | 0.430 | 0.497 | 0.610 | 0.378 | 0.02 |
| `screen_adapted` | conventional, adapted | **0.097 / 0.059** | 99.2% | **0.12 / 0.04** | 0.110 | 0.176 | 0.886 | 0.049 | 0.87 |
| `ai_cornernet` | AI | 0.427 / 0.312 | **100%** | 0.86 / 0.56 | 0.151 | 0.210 | 0.857 | 0.071 | 0.12 |
| `ai_cornernet_inset †` | AI, **post hoc** | (1.43 / 1.39, by design) | (96.7%) | (1.62 / 1.48) | **0.081** | **0.150** | **0.898** | **0.045** | 0.12 |
| `hybrid` | AI + adapted | 0.090 / 0.059 | 99.2% | 0.12 / 0.04 | 0.109 | 0.176 | 0.886 | 0.048 | 0.96 |
| `oracle` | oracle (GT corners) | 0 | 100% | 0 | 0.082 | 0.147 | 0.896 | 0.047 | - |

Aspect error: of the aspect actually used for rectification (returned metric aspect, or the
mean-side-length rule for aspect=None), mean and median over the 120 photos (the baseline's mean is
dominated by wrong quads; the inset variant's is relative to the full screen, not to its deliberately
cropped region). Time: single-process wall clock per 2400x1800 photo (T11, median over 12 photos;
the machine was shared, load average ~130). The `sheet` column is shown because Tesseract's reading
order on spreadsheet grids flips between near-identical inputs, which makes CER on `sheet` bimodal even
for the oracle (oracle CER 0.31 on `sheet`, 0.05 elsewhere); wF1 is order-independent.

Corner-error floor: the GT corners are the projections of the screen coordinates (0,0)..(ws,hs)
(pixel-centre convention), while the visible active area spans -0.5..ws-0.5; the two differ by
0.039-0.047% of the diagonal (median 0.041%). Differences between detectors below ~0.05% (e.g. the
adapted detector's 0.059% median) are therefore at the floor of the GT definition; rankings are
unaffected. (The detected quads are also slightly larger than the GT: median area ratio 1.002 for
both the adapted detector and the CNN, i.e. ~1 px per side outwards; presumably because the steepest
point of a blurred bright-to-dark edge lies on the dark side, more so in log luminance. Not
investigated further and not corrected.)

Paired tests (T4/T4c/T5, Wilcoxon signed-rank, n=120):
* **adapted vs baseline:** CER -0.320 (p < 1e-4; better/tie/worse 63/14/43), wF1 +0.276
  (p < 1e-4), corner error better on **120/120** photos.
* **baseline vs none:** CER -0.201 (p = 2e-4) - the unadapted scanner helps on average, but it
  makes 39/120 photos *worse* than doing nothing.
* **adapted vs none:** CER -0.521, 118/1/1; the adapted detector closes 95% of the gap between
  `none` (0.630) and `oracle` (0.082).
* **adapted vs oracle (T4c):** CER 0.110 vs 0.082, p = 0.15 (better/tie/worse 39/25/56); without
  `sheet` 0.049 vs 0.047, p = 0.42. wF1 0.886 vs 0.896, **p = 0.007** (40/18/62; without `sheet`
  -0.005, p = 0.025): a small but significant word-level gap remains, of the size of the Tesseract
  test-retest noise (3.11). The hybrid is the same (identical corners on 119/120 photos).
* **CNN vs adapted:** CER +0.041 (p = 0.28, n.s.), corner error worse on 118/120 (p < 1e-4).
* **CNN inset vs CNN:** CER -0.070 (p = 0.023); **vs oracle:** 0.081 vs 0.082, p = 0.85 (without
  `sheet` 0.045 vs 0.047); **vs adapted:** -0.028, p = 0.07 (without `sheet` -0.004, p = 0.28).

### 3.2 Per tilt level (T2)

| CER | 0 deg | 15 deg | 30 deg | 45 deg |
|---|---|---|---|---|
| none | 0.615 | 0.527 | 0.597 | 0.783 |
| baseline_contour | 0.464 | 0.425 | 0.361 | 0.468 |
| screen_adapted | 0.094 | 0.076 | 0.132 | 0.137 |
| ai_cornernet | 0.193 | 0.080 | 0.161 | 0.171 |
| ai_cornernet_inset † | 0.095 | 0.023 | 0.107 | 0.101 |
| oracle | 0.091 | 0.021 | 0.133 | 0.083 |

| CER without `sheet` | 0 deg | 15 deg | 30 deg | 45 deg |
|---|---|---|---|---|
| screen_adapted | 0.040 | 0.023 | 0.048 | 0.083 |
| ai_cornernet_inset † | 0.047 | 0.021 | 0.032 | 0.081 |
| oracle | 0.040 | 0.019 | 0.049 | 0.079 |

| success (< 2%) | 0 deg | 15 deg | 30 deg | 45 deg |
|---|---|---|---|---|
| baseline_contour | 53% | 43% | 47% | 40% |
| screen_adapted | 100% | 100% | 100% | 97% |
| ai_cornernet | 100% | 100% | 100% | 100% |

Without correction, OCR collapses at 45 deg (CER 0.78, wF1 0.22). After correction by the adapted
detector the CER curve tracks the oracle at every level once the `sheet` reading-order noise is
removed (second table). The baseline is bad at *every* level, including 0 deg: its failures are
caused by screen content and bezels, not by the tilt (`persp_cer_vs_angle.png`). The median corner
error of the adapted detector is flat across tilt (0.054-0.060%); the CNN's grows from 0.28% to
0.40% at 45 deg.

### 3.3 Dark vs light content (T3) - the main screen-specific effect

| | CER dark (n=49) | CER light (n=71) | success dark | success light |
|---|---|---|---|---|
| none | 0.553 | 0.684 | - | - |
| baseline_contour | **0.672** | 0.263 | **10%** | 70% |
| screen_adapted | 0.075 | 0.134 | 98% | 100% |
| ai_cornernet | 0.061 | 0.213 | 100% | 100% |
| ai_cornernet_inset † | 0.069 | 0.090 | - | - |
| oracle | 0.073 | 0.088 | 100% | 100% |

* The unadapted document scanner finds the screen in only **5/49 dark-content photos** (per theme:
  `code_dark` 11%, `terminal` 13%, but `code_light` 100%). On dark content it is **worse than no
  correction** (CER 0.672 vs 0.553): it locks onto a bright sub-rectangle (selected word, title
  bar, a light window/poster in the background) and the rectified output contains a few words at
  huge magnification, or none of the text.
* The adapted detector removes this gap (98% / 100%); the CNN as well (100% / 100%).
* `web_light` is a light theme on which the baseline still "fails" on 15/15 by the 2% criterion,
  but **most of these failures cost almost no OCR**: 13 of them are the body below the coloured
  header bar (2.1-4.0% error, CER <= 0.03, e.g. `persp_0000` 2.47% / 0.006, `persp_0006` 2.09% /
  0.002); only two (a 13% wrong quad, CER 0.37, and a full-frame fallback, CER 0.97) are costly.
  Baseline CER on `web_light` is 0.099 vs 0.017 for the oracle. This is the threshold problem in the
  other direction: the baseline's large OCR losses are on dark content, not on `web_light`.
* The light-content CER of the adapted detector (0.134) is above the oracle's (0.088) only through
  `sheet` (light without `sheet`: 0.025 vs 0.024).

### 3.4 What each modification buys (ablations; T1/T4b/T5/T9)

Every ablation exists in two versions: with the full method's constants (as originally reported)
and with its remaining constants re-tuned on the same 420 train-distribution samples (`_rt`;
`persp_tune_score.py ablate`, `logs/persp_tune_ablate.log`). "tuning acc." = fraction of the 420
samples whose selected hypothesis is < 1% from the GT.

| variant (one change w.r.t. `screen_adapted`) | tuning acc. | corner err mean / median | success (dark) | CER (diff, p vs full) | CER w/o `sheet` (p) | wF1 w/o `sheet` (p) |
|---|---|---|---|---|---|---|
| full `screen_adapted` | 94.8% | 0.097 / 0.059 | 99.2% (98.0%) | 0.110 | 0.049 | 0.925 |
| no bezel/contrast terms, full weights (`_nobezel`) | 13.6% | 2.695 / 2.652 | 26.7% (14.3%) | 0.308 (+0.198, p < 1e-4) | 0.225 (p < 1e-4) | 0.771 (p < 1e-4) |
| no bezel/contrast terms, re-tuned (`_nobezel_rt`) | 51.7% | 1.624 / 0.846 | 73.3% (83.7%) | 0.160 (+0.050, p = 0.28) | 0.063 (p = 0.076) | 0.917 (p = 0.028) |
| gray levels, tau 0.015, full weights (`_nolog`) | 88.6% | 0.369 / 0.047 | 95.0% (91.8%) | 0.106 (-0.004, p = 0.51) | 0.052 (p = 0.52) | 0.924 (p = 0.50) |
| gray levels, re-tuned tau + weights (`_nolog_rt`) | 89.0% | 0.226 / 0.047 | 95.8% (91.8%) | 0.102 (-0.007, p = 0.56) | 0.048 (p = 0.59) | 0.927 (p = 0.34) |
| no chroma (`_nochroma`; `_rt` selects identically on test) | 94.8% | 0.154 / 0.059 | 97.5% (93.9%) | 0.114 (+0.004, p = 0.54) | 0.049 (p = 0.34) | 0.926 (p = 0.15) |
| no sub-pixel refinement (`_norefine`, mapping fixed) | - | 0.107 / 0.067 | 99.2% (98.0%) | 0.097 (-0.013, p = 0.035) | 0.044 (p = 0.024) | 0.931 (p = 0.038) |
| mean side lengths instead of metric aspect (`_noaspect`) | - | 0.097 / 0.059 | 99.2% | 0.101 (-0.008, p = 0.085) | 0.043 (p = 0.13) | 0.931 (p = 0.19) |
| baseline corners + metric aspect (`baseline_contour_aspect`) | - | 16.25 / 2.39 | 45.8% | 0.437 (+0.007 vs baseline, p = 0.55) | | |

* **Bezel model: still the most important change, but less than first reported.** With the full
  method's weights, the no-bezel score is dominated by its area prior: without the bezel terms the
  edge/step score saturates (on the tuning data a median of 16 hypotheses tie at the maximum), and a
  positive area weight then picks the largest saturated quad - the outer monitor outline. That is
  why 68 of the 88 `_nobezel` failures are "outer bezel" (77% within 1% of the outer outline; all
  enclose the GT, area 1.02-1.23x). Re-tuned, the area weight becomes a tiny negative tie-breaker
  (w_area = -0.0044, plateau 50-52% for -0.1..-0.003; w_step = 1.53) and the variant picks the
  *smallest* saturated quad: it never picks the outer outline, and its 32 failures are content
  rectangles inside the screen (area 0.40-1.13x, median 0.90; 14 `web_light` body-below-header,
  7 `code_dark`, 7 `sheet`). The fair estimate of the bezel model's contribution is therefore
  **success 73% -> 99% (dark 84% -> 98%), median corner error 0.85% -> 0.06%** (not 27% -> 99%).
  For OCR the fair difference is modest: CER 0.160 vs 0.110 (n.s., p = 0.28), without `sheet`
  0.063 vs 0.049 (p = 0.076) and wF1 0.917 vs 0.925 (p = 0.028). Most of its failures crop a strip
  of page that holds little text (e.g. the `web_light` header), which Tesseract barely notices -
  the same reason the inset in 3.6 is harmless. (Its *overall* wF1 is even higher than the full
  method's, 0.898 vs 0.886, p = 0.014, entirely through `sheet`, where cropping changes Tesseract's
  table segmentation.) The original `_nobezel` numbers measure "bezel terms off, area prior left
  wrong" and are kept only for reference.
* **Log-luminance edges** fix 4 failures of the re-tuned gray-level variant (`code_dark` x2,
  `terminal`, `sheet`; 3 of the 4 with a black bezel), plus `persp_0037` (`doc_light`, 17% error) for the
  untuned one. Most of the effect is in *hypothesis generation*, which re-tuning cannot change: on
  the tuning data a correct hypothesis (< 1%) exists for 96.7% of the samples with log-luminance and
  91.0% with gray levels, and re-tuning tau and the weights only moves selection accuracy from 88.6%
  to 89.0%. Plain gray levels are marginally *more* precise when they work (median 0.047 vs 0.059%),
  because the log compresses bright-to-bright steps. No OCR effect (dark pages tolerate the errors,
  3.6).
* **Chroma channels** fix 2 `slide` photos (coloured slide next to a grey bezel); otherwise neutral.
  Re-tuning does not change any test selection.
* **Sub-pixel refinement** lowers the corner error on 114/120 photos (p < 1e-4), but with the
  mapping bug fixed the gain is **median 0.067 -> 0.059%** (mean 0.107 -> 0.097%), not
  0.101 -> 0.059% as first reported (most of that was the 0.5 px bias). It does **not** improve OCR:
  `_norefine` is even slightly better in CER (p = 0.035) and wF1. We do not read this as "refinement
  hurts": it is one of ~20 tests in T4b, of the size of the Tesseract test-retest noise (3.11), and
  the two quads differ by only ~0.01-0.03% of the diagonal (norefine's quad is smaller on 94/120
  photos, by a median of 0.007% in area), an order of magnitude below the 0.1-0.2% side offsets that
  start to change OCR in the controlled experiment (3.6). Refinement is kept for
  the geometry (deblurring/glare/PSNR in the combined pipeline), not for OCR.
* **Metric aspect (Zhang-He).** With the GT corners the mean-side-length rule is 1.4 / 5.2 /
  10.4% wrong at 15 / 30 / 45 deg, while the metric estimate is exact - but only because the
  simulator uses exactly the assumed camera (hfov 66 deg, centred principal point). With a focal
  length that is 20% off, the metric estimate is 0.5-0.6 / 2.1-2.5 / 3.7-4.1% wrong
  (`persp_aspect.png`, `tables/aspect_gt_corners.csv`): still 2.5x better than side lengths at
  45 deg, but far from the 0.12% measured on the test set, which is therefore optimistic. It does
  **not** improve Tesseract (CER 0.101 without vs 0.110 with, n.s.; Tesseract is insensitive to a
  5-10% anisotropic scaling of the glyphs). On wrong corners (`baseline_contour_aspect`) the formula
  amplifies the error, so it is only useful after a reliable detector. We keep it because downstream
  steps (deblurring with an isotropic PSF, glare models, PSNR/SSIM against the reference in the
  combined pipeline) assume the true geometry.

### 3.5 CNN, inset CNN and hybrid

* `ai_cornernet` is the most *robust* detector (120/120 within 2%, including every dark photo)
  but the least *accurate* of the three (median 0.31% vs 0.06%; its heatmaps live on a 384x288
  input, so 0.3% of the diagonal is ~1 input pixel). On dark content it matches the adapted
  detector (CER 0.061 vs 0.075); on **light** content its CER is clearly worse (0.213 vs 0.134),
  with 6 empty Tesseract outputs on light pages (3 `code_light`, 3 `sheet`) whose corner errors are only
  0.23-0.62%.
* `ai_cornernet_inset` (2.4) removes that failure: no empty outputs, light CER 0.090 (oracle
  0.088), overall CER 0.081 (CNN 0.151, p = 0.023; oracle 0.082, p = 0.85). Its lower overall CER than
  the adapted detector (0.110, p = 0.07) is **not** a real advantage: without `sheet` the two are
  0.045 vs 0.049 (p = 0.28), and the remaining difference is `sheet` reading-order luck (sheet CER
  0.32 vs 0.51; oracle 0.31). The fair statement is that a 1% inset makes the CNN as good as the
  oracle for OCR on clean photos, at the price of a deliberately cropped geometry.
* `hybrid` (CNN chooses the boundary, the line fit gives the accuracy) is identical to the
  adapted detector on 119/120 test photos. On `persp_0091` it picks a better quad (2.19% vs 3.09%)
  but still fails. On clean photos the CNN prior is not needed; its value shows up under combined
  artifacts (3.9).

### 3.6 Why sub-percent accuracy matters on light screens: controlled experiment (T13)

The earlier pooled analysis (T12: CER per corner-error bin over all detector runs) is confounded by
method and theme: its light 0.2-0.5% bin is mostly CNN runs and contains `sheet` reading-order
flips (without `sheet` the light CER in that bin is 0.073, not 0.240). It is kept as a description
only. The causal question was answered with a controlled experiment on the **dev set** (train
distribution; 98 photos without `sheet`, 54 light / 44 dark; `persp_margin.py`): the GT corners'
sides are moved parallel to themselves by p% of the diagonal (p > 0 outwards: a sliver of bezel
inside the crop; p < 0 inwards) and Tesseract is run on the rectification.

| p [% of diagonal] | -1.0 | -0.5 | -0.2 | 0 | +0.1 | +0.2 | +0.5 |
|---|---|---|---|---|---|---|---|
| CER light | 0.038 | 0.040 | 0.040 | 0.038 | 0.045 | **0.175** | **0.382** |
| empty output, light | 0% | 0% | 0% | 0% | 0% | **13%** | **26%** |
| CER dark | 0.084 | 0.092 | 0.092 | 0.088 | 0.085 | 0.075 | 0.095 |

* **Mechanism confirmed:** on light pages a bezel sliver of only 0.2% of the diagonal (~4 photo px)
  quadruples the CER and makes Tesseract return nothing for 13% of the pages (26% at 0.5%); a dark
  page next to a black bezel is unaffected (the sliver is invisible). Cropping inwards by up to 1%
  costs nothing, because page content has margins. The asymmetry, not the magnitude of the corner
  error, is what matters: the usual "< 2% = success" criterion from document scanning is too loose
  for light-mode screens in one direction (bezel inside) and too strict in the other (3.3, 3.4).
* This motivated the inset CNN (2.4): CNN corners inset by 0 / 0.3 / 0.6 / 1.0% give dev CER
  0.074 / 0.069 / 0.071 / 0.067 (light 0.058 -> 0.036-0.042, no more empty outputs).

### 3.7 EasyOCR check (T6; 32-photo subset, 8 per tilt level, themes spread evenly)

| method | Tesseract CER | EasyOCR CER | EasyOCR WER | EasyOCR wF1 | EasyOCR CER dark (n=14) | EasyOCR CER light (n=18) |
|---|---|---|---|---|---|---|
| none | 0.647 | 0.475 | 0.750 | 0.588 | 0.478 | 0.473 |
| baseline_contour | 0.335 | 0.291 | 0.497 | 0.560 | 0.519 | 0.114 |
| screen_adapted | 0.130 | **0.092** | 0.386 | 0.670 | 0.097 | 0.088 |
| oracle | 0.075 | 0.093 | 0.392 | 0.664 | 0.099 | 0.089 |

(`screen_adapted` was fixed as the method for this check before it was run, see `BEST` in
`run_persp.py`; it was re-run after the mapping fix.)

* The conclusions carry over to the second engine. With EasyOCR the adapted detector is
  indistinguishable from the oracle corners (0.092 vs 0.093, p = 0.23) and far better than no
  correction (31/32 photos better, p < 1e-4).
* EasyOCR (CRAFT text detector, any orientation) copes better with the raw photo than Tesseract
  (CER 0.47 vs 0.65), but rectification still divides its CER by 5.
* Adapted vs baseline: CER 0.291 -> 0.092, but on 32 photos the Wilcoxon test is not significant
  (p = 0.07, 18 better / 3 tie / 11 worse): the baseline's errors are a few catastrophic dark-page
  failures (EasyOCR CER 0.52 on dark vs 0.11 on light) and many tiny differences on light pages.
* **EasyOCR is stable where Tesseract is not:** after the mapping fix the adapted corners moved by
  ~0.02 px; on these 32 photos EasyOCR's CER changed by at most 0.008 (mean 0.0923 -> 0.0921), while
  Tesseract's changed by up to 0.80 on one `sheet` page (mean 0.102 -> 0.130). The adapted-vs-oracle
  Tesseract gap on this subset (0.130 vs 0.075) is therefore Tesseract instability, not geometry.
* EasyOCR's word metrics are low even for the oracle (WER 0.39, wF1 0.66) because it splits and
  merges tokens in code and tables; CER is the meaningful metric for it. It needs 25-70 s per page
  on this (loaded) CPU, which is why it is only used on the subset.

### 3.8 Existing dataset: SmartDoc-QA (T7, T7b; paper documents, no corner GT)

**(M) 40 multi-distortion images** (8 documents x 5 viewpoints, lighting L2/L3/L4):

| method | CER frontal (n=8) | CER tilted (n=32) | CER all | wF1 all | CER L2 / L3 / L4 | time [s] |
|---|---|---|---|---|---|---|
| none | 0.159 | 0.596 | 0.509 | 0.563 | 0.378 / 0.668 / 0.450 | - |
| baseline_contour | 0.003 | 0.354 | 0.283 | 0.762 | 0.006 / 0.700 / 0.004 | 0.11 |
| screen_adapted | 0.003 | 0.351 | 0.281 | 0.765 | 0.005 / 0.696 / 0.004 | 0.90 |
| ai_cornernet | 0.003 | 0.374 | 0.300 | 0.747 | 0.006 / 0.684 / 0.120 | 0.38 |

**(S) 50 single-distortion lighting images** (10 documents, frontal a0_b0, lighting L1-L5):

| method | CER all | wF1 all | CER L1 / L2 / L3 / L4 / L5 |
|---|---|---|---|
| none | 0.229 | 0.814 | 0.087 / 0.111 / 0.435 / 0.138 / 0.372 |
| baseline_contour | 0.158 | 0.862 | 0.003 / 0.002 / 0.710 / 0.003 / 0.074 |
| screen_adapted | 0.158 | 0.861 | 0.003 / 0.002 / 0.713 / 0.003 / 0.068 |
| ai_cornernet | 0.289 | 0.769 | 0.014 / 0.002 / 0.892 / 0.233 / 0.302 |

(all images are rotated by 90 deg before OCR because the pages are captured in landscape; time is
from the 3-worker evaluation run on the loaded machine, 4128x3096 photos.)

* All three detectors cut the CER roughly in half on the multi-distortion set (0.51 -> 0.28-0.30,
  p <= 6e-4 vs none), and the two conventional ones by a third on the frontal lighting set
  (0.23 -> 0.16, p <= 0.02; even frontal photos gain from cropping the desk).
* **On paper the classic scanner works as designed, and the screen adaptations neither help nor
  hurt:** adapted - baseline = -0.002 CER (M, p = 0.90, 15/6/19) and -0.0004 (S, p = 0.83). This is
  the expected outcome for a modification aimed at screens: a white sheet on a desk has one strong
  closed contour, no bezel and no dark mode. Importantly, the bezel model does not break on paper:
  there the ring just outside the page is the fairly uniform desk, which also satisfies the
  "uniform ring" term.
* The CNN (trained only on synthetic screens) transfers to real paper photos only partially: it
  cuts off part of the page under some lighting conditions (mean quad area 0.54 vs 0.60 of the
  frame for the conventional detectors) and is significantly worse than the baseline on the
  lighting set (+0.130 CER, p = 1e-4, worse on 31/50; L4 0.23, L5 0.30).
* **Lighting L3 (resolved confound).** In the multi-distortion subset L3 occurs only with the
  a-10_b5 / a5_b10 viewpoints (frontal only under L2, L4 only with a-5_b10), so the earlier
  attribution of its high CER to lighting was confounded with viewpoint. The frontal lighting set
  separates the two: without any correction L3 is already the worst condition at frontal view (CER
  0.435 vs 0.087-0.138 for L1/L2/L4), so it is a lighting problem. But it is also one that
  **rectification makes worse** (0.435 -> 0.71 for both conventional detectors; worse on 9/10
  documents with the adapted detector and 10/10 with the baseline,
  although the detected quads are as large as under L1/L2/L4, 0.60 of the frame). A diagnostic on
  three pages (`experiments/persp_smartdoc_l3.py`, `logs/persp_smartdoc_l3_check.log`) shows the
  mechanism: L3 casts a strong shading gradient over the page; Tesseract binarizes globally (Otsu),
  and in the raw photo the dark desk keeps the threshold at 105-106, whereas on the rectified page it
  rises to 131-134 and the dim half of the page turns black. Dividing the rectified page by a large
  Gaussian blur (shading normalisation) gives CER 0.000-0.001 on all three pages (raw 0.22-0.37,
  rectified 0.62-0.70). So L3 is non-uniform illumination (Member C's artifact) that geometric
  correction *exposes* - the mirror image of the bezel-sliver effect on light screens (3.6): what
  surrounds the page changes Tesseract's global binarization. In the combined pipeline perspective
  correction must therefore be followed by illumination normalisation. On the multi-distortion L3
  photos the detectors are likewise slightly worse than none (0.68-0.70 vs 0.67).

### 3.9 Robustness under combined artifacts (T10; combo *dev* set, train distribution, with OCR)

The combo test set belongs to the combined-pipeline study, so the detector for the pipeline is
chosen on combo samples generated from the *train* sampler (`make_persp_dev.py 3 combo 120` ->
`data/synth/dev/combo`; blur + reflections + backlight + noise + JPEG at random moderate levels).
The hybrid was recommended on the first 40 samples (corner error only); 80 more were generated
afterwards and all 120 were evaluated with corner error **and** Tesseract after rectification (no
enhancement, so absolute CERs are high; only the comparison between detectors matters).

| detector (n=120) | success < 2% | dark (n=29) | other (n=91) | err < 1% | corner err mean / median [%] | aspect err mean [%] | CER | CER w/o `sheet` | wF1 |
|---|---|---|---|---|---|---|---|---|---|
| baseline_contour | 29.2% | 0% | 38.5% | 27.5% | 20.6 / 14.8 | 73.7 | 0.744 | 0.708 | 0.235 |
| screen_adapted | 69.2% | 44.8% | 76.9% | 60.0% | 1.99 / 0.14 | 3.4 | 0.512 | 0.468 | 0.449 |
| ai_cornernet | 75.8% | 51.7% | 83.5% | 54.2% | 1.50 / 0.90 | 3.3 | 0.508 | 0.461 | 0.462 |
| ai_cornernet_inset † | (by design) | | | | | | 0.490 | 0.437 | 0.475 |
| **hybrid** | **86.7%** | 48.3% | **98.9%** | **74.2%** | **0.95 / 0.11** | **1.9** | **0.459** | **0.405** | **0.495** |
| oracle | 100% | 100% | 100% | 100% | 0 | 0 | 0.439 | 0.393 | 0.504 |

Paired vs the hybrid (all 120): success hybrid-only / other-only = 23 / 2 vs adapted (exact
McNemar p < 1e-4), **18 / 5 vs the CNN (p = 0.011)**, 69 / 0 vs the baseline; corner error better
than the CNN on 95/120 (p < 1e-4) and than the adapted detector on 37 vs 14 (69 ties, p = 0.001);
**CER lower than adapted (p = 0.015), CNN (p = 0.008) and inset CNN (p = 0.004)**. The 80 new samples
alone reproduce the first 40 (hybrid 87.5% vs CNN 73.8% vs adapted 70.0%; CER 0.465 vs 0.515 vs
0.526; oracle 0.444).

Blur and glare weaken exactly the evidence the adapted score relies on (a sharp, uniform bezel
ring); the CNN, trained with blur / glare / noise augmentation, still finds the right boundary
but imprecisely (median 0.90%); the hybrid combines both and gets within 0.02 CER of the oracle
corners. **For the combined pipeline we recommend `screenocr.methods.perspective:hybrid`**: it is
significantly more robust than the adapted detector, more robust *and* much more accurate than the
CNN (with or without inset), and identical to `screen_adapted` on clean photos. Dark themes under
blur + glare remain the weak spot of all detectors (45-52% success, n=29; there the hybrid's CER is
0.61 vs 0.56 with the oracle corners, i.e. the detection errors cost less OCR than on light pages).

### 3.10 Runtime (T11)

| detector | median [s] | mean [s] | max [s] |
|---|---|---|---|
| baseline_contour | 0.019 | 0.028 | 0.063 |
| screen_adapted | 0.865 | 0.853 | 1.154 |
| screen_adapted_norefine | 0.546 | 0.564 | 0.766 |
| ai_cornernet (CPU, 2 threads; the inset adds nothing) | 0.119 | 0.120 | 0.165 |
| hybrid | 0.958 | 0.970 | 1.351 |

Single process, 12 test photos (3 per level), CNN weights loaded before timing; the machine was
shared (load average ~130), so absolute numbers are pessimistic (measured before the mapping fix,
which does not change the amount of work). The baseline is ~40x faster (it works on a 500-px image);
the adapted detector spends ~1/3 of its time in the full-resolution refinement; all detectors are
cheap next to OCR (Tesseract 3-8 s per page in the loaded evaluation runs, EasyOCR 25-70 s).

### 3.11 Tesseract test-retest noise (T14)

To separate geometry from OCR noise, the oracle rectification was repeated with the GT corners
shifted by 0.25 photo px in x and y (median 0.018% of the diagonal, a third of the adapted detector's
median corner error, geometrically irrelevant; `run_persp.py jitter`, `tables/ocr_jitter.csv`):

| photos | CER oracle -> shifted | mean / median / max abs. CER change | photos with abs. change > 0.05 | wF1 mean abs. change |
|---|---|---|---|---|
| all (n=120) | 0.082 -> 0.111 (p = 0.44) | 0.061 / 0.003 / 0.80 | 16% | 0.020 |
| without `sheet` (n=104) | 0.047 -> 0.046 (p = 0.74) | 0.016 / 0.002 / 0.42 | 8% | 0.013 |
| `sheet` (n=16) | 0.31 -> 0.53 (p = 0.08) | 0.352 / 0.123 / 0.80 | 69% | 0.063 |

* A geometrically irrelevant change moves the oracle's mean CER by as much as the whole
  adapted-vs-oracle gap (0.082 vs 0.110). Most of it is `sheet` (Tesseract's table reading order),
  but even without `sheet` 8% of the pages change by more than 0.05 CER.
* Consequences: (1) the adapted-vs-oracle CER gap is Tesseract noise, not geometry; (2) CER
  differences of ~0.01-0.03 between good detectors (refine vs norefine, metric vs side-length aspect,
  inset CNN vs adapted) are within this noise, even when a single Wilcoxon test happens to be
  significant; (3) the before/after comparison of the mapping fix (84/120 photos changed, 0.100 ->
  0.109) is the same phenomenon. EasyOCR does not show it (3.7).
* The adapted-vs-oracle **wF1** gap (-0.010, p = 0.007) is larger than the shifted oracle's (-0.007,
  p = 0.34) and may be partly systematic: the detected quads are ~1 px per side *outside* the GT
  (3.1), a tiny bezel sliver in the direction that hurts light pages (T13: +0.1% -> light wF1
  0.901 -> 0.894). This was not verified further.

## 4. Failure analysis

* **Baseline (T9, `persp_qualitative.png`).** 65 failures: 46 "wrong quad" (a content rectangle:
  selected text, title bar, editor pane, or a distractor rectangle in the room), 12 "outer bezel"
  (the whole monitor face: geometry right, bezel included), 7 full-frame fallbacks (no closed
  4-gon). 30/34 `code_dark`/`terminal` photos fail; 9 of them are outer-bezel hits (with black
  content and a black bezel the only strong closed contour is the monitor outline), 21 wrong quads.
  Black and silver bezels fail about equally often, but black bezels cause all 12 outer-bezel hits.
* **Adapted (1 failure).** `persp_0091`: `terminal`, 45 deg level, black bezel (0.05). The
  near-black terminal background next to a near-black bezel gives almost no step at the active-area
  boundary, so the outer monitor boundary wins (within 1% of the outer outline; 3.1% error); the
  CNN-guided hybrid picks a better quad (2.2%) but still fails. OCR is still acceptable (CER 0.08)
  because the content is dark (3.6).
* **Ablations without the bezel terms (3.4):** with the full weights 68/88 failures are the outer
  outline (area prior); re-tuned, 0/32 are, all are content rectangles inside the screen.
* **CNN.** No failure > 2%, but systematic 0.2-0.6% errors (~1 px at the network resolution), with
  the quad slightly *larger* than the GT on 73/120 photos: harmless on dark content, harmful on light
  content (3.6) - fixed by the inset. Its aspect error (0.86%) is 7x the adapted method's because the
  Zhang-He formula is sensitive to small corner errors.

## 5. Discussion

* The unadapted document scanner is a poor fit for screens: it assumes one bright sheet on a darker
  background with a single strong closed contour. Screens break all three assumptions (dark-mode
  content, bezel = two nested boundaries, content made of rectangles). It helps on average over
  no correction (CER 0.63 -> 0.43) but fails on half of the photos and on 90% of dark ones.
* The screen-specific modifications fix this: success 46% -> 99%, CER 0.43 -> 0.11 (oracle 0.08;
  without `sheet` 0.38 -> 0.049, oracle 0.047). With fairly tuned ablations, scoring 2+2 line
  hypotheses *at all* already gets 73% (the re-tuned no-bezel variant), and the **bezel model** takes
  it to 99%; log luminance and chroma each fix a handful of hard cases (dark mode, coloured slides).
  For OCR the picture is more nuanced than first reported: once each ablation is tuned fairly, only
  the bezel model has a (modest) OCR effect, because most residual detection failures crop page
  margin that carries little text. Refinement and metric aspect improve the geometry but **not**
  Tesseract; we report them as geometric improvements only.
* The CNN is the most robust detector on clean photos and fast (0.12 s), but not accurate enough
  for light pages, where Tesseract is extremely sensitive to a sliver of bezel (controlled
  experiment). A 1% inset (idea from the test-set failures, amount from the dev set) fixes this
  completely on the test set; this shows
  that *which side* of the boundary a detector errs on matters more for OCR than the size of the
  error. The hybrid gets the CNN's robustness and the line fit's accuracy; it does not change
  anything on clean photos but is the best detector under blur + glare, also in OCR.
* `none` vs correction: perspective correction is essential at every angle, even at 0 deg
  (CER 0.62 -> 0.09): the screen occupies only part of the photo and Tesseract struggles with the
  small, slightly rotated text and the room background.
* Tesseract (page segmentation + reading order) is chaotic under sub-pixel input changes, EasyOCR
  is not. Any claim about CER differences of ~0.01-0.02 between good detectors needs to be read
  against T14.

## 6. Limitations

* **All test data are synthetic.** Bezels are uniform (no logos, no reflections on the bezel
  itself, no rounded inner corners), and the active area is almost always fully visible (4/120 test
  photos have a corner just outside the frame). The two strongest modifications match simulator
  properties exactly: a perfectly uniform bezel ring (the bezel term) and the simulator's camera
  (metric aspect). **The capture kit referred to in the project spec (`capture_kit/`) does not exist
  in the repository yet, and no real phone photos of real screens were evaluated**, so the
  generalisation of the bezel-uniformity term to real bezels (logos, gloss, reflections, rounded
  corners) is untested. If real captures appear, `run_persp.py` should be run on them before the
  report.
* The metric aspect assumes hfov = 66 deg and a centred principal point, which is *exactly* the
  simulator's camera, so the 0.12% aspect error is optimistic. A 20% focal-length error gives up
  to 4% aspect error at 45 deg (3.4); a telephoto lens (hfov ~ 30 deg) would need its own value
  (EXIF focal length when available).
* The corner-error floor of the GT convention is ~0.04% of the diagonal (3.1); sub-0.05%
  differences are not interpretable.
* Tesseract's test-retest noise (T14) limits what the OCR metrics can resolve; `sheet` pages in
  particular are bimodal. We report CER without `sheet` and wF1 alongside CER for this reason.
* The 2% success criterion is too loose for light pages in one direction and too strict in the
  other (3.3, 3.6); CER is the primary metric.
* The pipeline recommendation rests on the combo *dev* set (train distribution, n=120, 29 dark);
  the combined test set is evaluated by the combined-pipeline study.
* EasyOCR was run on only 32 photos; the adapted-vs-baseline EasyOCR difference is not significant
  at that n (p = 0.07).
* SmartDoc-QA is paper, not screens, has no corner ground truth for this use and is small (40 + 50
  photos); it only shows that the adaptations do not hurt on paper. The L3 mechanism (3.8) was
  verified on 3 pages only.
* Runtimes were measured on a shared machine at load average about 130, so absolute numbers are
  pessimistic.
* The CNN was trained for 16 min (9 epochs) under heavy machine load and is probably under-trained;
  it is limited to 384x288 input resolution (about 1 px = 0.3% of the diagonal); its flip
  augmentation had a ~1 px label offset (fixed in code, not retrained).

## 7. What could not be fixed / was not done

* No real screen photos (no `capture_kit/` data exists); see 6.
* The CNN was not retrained after the flip-label fix (effect ~0.02% of the diagonal).
* The baseline keeps the original recipe's `* ratio` back-mapping (1.3 px bias) for fidelity.
* The inset was only applied to the CNN; an inset for the other detectors was not tuned or
  evaluated (it would have been chosen after seeing test results).
* Runtime (T11) was not re-measured after the mapping fix (the fix does not change the work done).

## 8. Reproduce

```
python experiments/make_persp_dev.py 3              # dev set (train distribution)
python experiments/make_persp_dev.py 3 combo 120    # combo dev set (train distribution)
python experiments/persp_tune_score.py dump 300 3 && python experiments/persp_tune_score.py search
python experiments/persp_tune_score.py ablate       # fair ablations -> RETUNED in perspective.py
python experiments/train_corner.py 16               # -> models/corner_net.pt
python experiments/persp_tune_hybrid.py dump && python experiments/persp_tune_hybrid.py search
python experiments/persp_margin.py run 3 && python experiments/persp_margin.py summary   # T13, CNN_INSET
for m in hybrid screen_adapted ai_cornernet ai_cornernet_inset baseline_contour; do
  python experiments/persp_dev.py screenocr.methods.perspective:$m dev 1000 3 0 combo --ocr; done
python experiments/persp_dev.py oracle dev 1000 3 0 combo --ocr                           # T10
python experiments/run_persp.py all   # eval, easy, smartdoc, failures, jitter, timing, tables, figs
```

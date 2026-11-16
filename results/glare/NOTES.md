# Screen reflections / glare and non-uniform illumination (Member C) — notes

Artifact: the phone sees the room reflected in the screen's cover glass (window, desk lamp,
ceiling tubes, diffuse haze with the photographer's silhouette) on top of the emitted content, and
the content itself is unevenly lit by the backlight (fall-off towards the edges, IPS glow in the
corners). Text loses contrast where the reflection is bright, and Tesseract's *global* Otsu
binarisation then drops whole regions.

Code: `screenocr/methods/illumination.py` (all methods), `experiments/run_glare.py` (driver: eval /
ablate / easy / smartdoc / report / figs / timing / fit-levels / calib / fidelity / ai-fields /
polarity), `experiments/train_deglare.py` (network), `experiments/glare_dev.py` (dev set:
generation + evaluation).
Weights: `models/deglare_net.pt` (final, version 2), `models/deglare_net_v1.pt`,
`models/deglare_net_v3.pt` (documented attempts). All tables: `results/glare/tables.md`
(regenerate with `run_glare.py report`; every paired test there has a Wilcoxon p and a
Benjamini-Hochberg q); per-photo results `results/glare/<method>.csv`, ablations `*__sub60.csv`,
EasyOCR `*__easyocr.csv`, SmartDoc-QA `smartdoc_lighting.csv`, exposure-invariant fidelity
`fidelity.csv`, ground-truth page polarity `page_polarity.csv`, calibration on train/dev
`calib_r0.csv`, `calib_pitch.csv`, AI field diagnosis on dev `ai_fields_dev.csv`, dev set
`results/glare/dev/*.csv`. Logs: `logs/glare_*.log`.
Figures: `report/figs/glare_cer_vs_strength.png`, `glare_wf1_vs_strength.png`,
`glare_psnr_vs_strength.png`, `glare_cer_by_polarity.png` (light vs dark pages),
`glare_qualitative.png` (incl. the most saturated lamp hotspot), `glare_fields.png` (intermediate
fields of screen_adapted), `glare_ai_fields_dev.png` (A/G fields of the two networks on a dev
photo), `glare_smartdoc_lighting.png`, `glare_smartdoc_qualitative.png`.

**Revision after an independent audit** (section 7 lists every change): the light/dark split was
wrong (17 of the 30 `slide` pages are dark but were counted as light), which changes the main
conclusion about *where* the adaptation helps; two test-motivated choices are now labelled as such;
the pipeline recommendation was changed back to the protocol-clean `screen_adapted_full`.

## 0. Key findings (test set, 180 photos, Tesseract; details and statistics below)
* Glare costs Tesseract CER 0.231 vs 0.056 on the clean capture (which is also noise- and
  JPEG-free). The protocol-clean adapted method brings it to 0.083 (p = 5e-13), its full-range
  output to 0.062, and both stay flat over glare strength. Plain PSNR 25.8 -> 31.4 dB is partly by
  construction (the re-exposure copies the simulator's auto-exposure); the exposure-invariant PSNR
  gain (28.1 -> 34.0 dB) remains.
* **Where the adaptation helps (ground-truth polarity: 60 dark pages, 89 light non-sheet pages):**
  on light pages the unadapted paper flat-field `bg_divide` already comes close to clean-capture
  OCR (CER 0.141 -> 0.021, clean capture 0.012) and the adapted method is no better (0.023,
  p = 0.80). All significant OCR gains of the adapted method over
  the paper methods, the homomorphic filter and the AI come from dark pages (adapted 0.076 vs
  bg_divide 0.726, homomorphic 0.144, AI 0.18-0.21).
* Ablations: the additive (reflection-subtracting) term matters for OCR only on dark pages
  (paper model inside the same machinery: dark CER 0.098 -> 0.316; on light pages equal OCR and
  +2.1 dB PSNR). The backlight term has no OCR effect but loses 3.3 dB PSNR on backlight photos
  when removed. The slope limit (-2.75 dB) and noise coring (-1.0 dB) matter for fidelity. Linear
  light matters only on dark pages (-1.6 dB exposure-invariant). The estimated pitch, clipping
  handling and local polarity gave no measurable benefit.
* AI: the protocol-clean v1 (CER 0.135) and the post-hoc v2 (0.128) do not differ significantly.
  Both are worse than the adapted method (p = 2e-4 / 0.008) and no better than the homomorphic
  filter. They are good on light pages and fail on dark pages, because they remove haze with a
  gain instead of a subtraction (confirmed on dev).
* EasyOCR loses only 0.013 CER to glare (vs 0.24 for Tesseract on the same 32 photos);
  preprocessing pays off for binarising OCR.
* On paper documents (SmartDoc-QA) the paper flat-field is best (0.229 -> 0.083) and the
  screen-adapted method is significantly worse (0.160), as the physics predicts.
* Pipeline: `screen_adapted_full`. The post-hoc kd04 variant hurts terminal pages in the
  full-range output (wF1 0.893 -> 0.850, p = 0.022).

## 1. Data and protocol

* **Test (final numbers):** `data/synth/test/glare`, 180 photos = 5 types (window, lamp, ceiling,
  haze + photographer silhouette, backlight fall-off + IPS glow) x strength 0.15 / 0.35 / 0.6 x 12.
  Themes: sheet 31, web_light 30, slide 30, code_dark 26, code_light 23, doc_light 23, terminal 17.
  **Page polarity** is taken from the clean reference capture, not from the theme name: the median
  grey level of the reference is the background level, and it is bimodal over all 252 test + dev
  references with an empty gap between 93 and 133, so `dark = median < 110`
  (`run_glare.py polarity`, `page_polarity.csv`). This gives **60 dark pages (33%)**: code_dark 26,
  terminal 17 and **17 of the 30 slides** (the renderer draws a slide dark with probability 0.6),
  and 120 light pages (89 without sheets). The first version of these notes treated only
  code_dark + terminal as dark (43 pages) and counted the dark slides as light, which was wrong.
  Kind = `enhance`: every method gets the photo rectified with the GT corners (isolates this
  artifact from geometry) and must return a same-size image; PSNR/SSIM (gray) against `rec['ref']`,
  the same capture with **reflections, backlight non-uniformity, sensor noise and JPEG all switched
  off** (and its own auto-exposure). `oracle_ref` is therefore a slightly optimistic upper bound: it
  is also noise- and JPEG-free.
* **Training data (AI):** `data/synth/train/glare`, 1200 pairs (types incl. `mixed`, strength
  uniform 0.05-0.8); 5% held out for checkpoint selection.
* **Dev set (tuning):** 72 photos from the *train* sampler, indices 5000-5071 (disjoint from the
  1200 training photos and from the test set), `data/synth/dev/glare`, `experiments/glare_dev.py`;
  18 dark pages by the same reference criterion. All constants of `screen_adapted` were set on dev or
  train photos *before* the test runs. **Two later choices were motivated by looking at test
  images** and are labelled post-hoc wherever they appear: the AI version 2 (section 2.3) and the
  dark-mode kernel variant kd04 (section 4.5). Both were validated on dev before they were run on
  test, but their test numbers are not clean held-out numbers; the protocol-clean counterparts
  (`ai_deglare_v1`, `screen_adapted` / `screen_adapted_full`) are always reported next to them.
* **Existing dataset:** SmartDoc-QA, Samsung S4, the 50 single-distortion lighting photos
  `S_*_L{1..5}_r35_a0_b0` (10 paper documents x 5 lighting conditions; L4/L5 have cast shadows),
  full-resolution photo rotated upright, OCR only.
* OCR: Tesseract 5 LSTM (`--psm 3`) on everything; EasyOCR on a 32-photo stratified subset (2 per
  type x strength cell + 2). Paired statistics: two-sided Wilcoxon signed-rank on per-photo
  differences, "better / tie / worse" counts. **Multiple comparisons:** `tables.md` contains 513
  paired tests (465 with a defined p); every one also gets a Benjamini-Hochberg q-value over that
  whole family. Below, "p" is the per-test p-value and "q" the BH q-value; results with p < 0.05 but
  q >= 0.05 are called *nominal* and are exploratory only.
* **Caveat on CER:** on `sheet` (table) pages and some `terminal` pages Tesseract's layout analysis
  flips between row-wise and column-wise reading order from one image to a near-identical one
  (CER 0.04 <-> 0.79 with the same words recognised). The order-independent word F1 (wF1) and the
  CER without sheets are therefore reported next to CER.

## 2. Methods

| name | category | what it is |
|---|---|---|
| `none` | baseline | Tesseract on the oracle-rectified photo |
| `clahe` | conventional, **unadapted** | CLAHE on L* of Lab, clip 2, 8x8 tiles |
| `bg_divide` | conventional, **unadapted** | paper flat-field / shadow removal: B = median21(closing21(gray)), out = 255 I/B |
| `homomorphic` | conventional, **unadapted** | log-domain high-pass (sigma 40, low gain 0.5, high gain 1.5) + percentile stretch |
| `sauvola` | conventional, **unadapted** | Sauvola binarisation, window 25, k = 0.2 (scikit-image defaults) |
| `screen_adapted` | conventional, **adapted to screens** | emissive-screen model I = E B + R: envelopes, polarity, slope limit, clipping, noise coring; re-exposed like the reference |
| `screen_adapted_full` | adapted (output variant) | the same normalisation, full-range output (black -> 0, white -> 255): for OCR; **recommended for the pipeline** |
| `screen_adapted_kd04`, `screen_adapted_full_kd04` | adapted, **post-hoc** | dark-mode kernel 0.4 x pitch instead of 0.2 x pitch (section 4.5) |
| `screen_*` (10) | ablations | one component removed / changed each (section 4.4) |
| `ai_deglare` | AI, **post-hoc version 2** | U-Net (1.44 M params) -> additive field A >= 0 and smooth gain G; out = (I - A) G in linear light |
| `ai_deglare_v1` | AI, version 1 (**protocol-clean**) | same network, unconstrained A/G |
| `oracle_ref` | oracle | the clean reference capture itself (upper bound for OCR) |

### 2.1 Unadapted baselines (paper-document literature)
All four were designed for a *reflective* page under a smooth illuminant, I = rho L, with dark
text on a bright page, and are used with common default parameters:
* `clahe`: local histogram equalisation (Zuiderveld 1994) of L* -- the usual "local contrast" fix.
* `bg_divide`: background estimation + division (flat-field correction / shadow removal):
  a grey closing with a 21 px disk removes dark strokes, a 21 px median smooths, and the image is
  divided by the background. Exact for I = rho L.
* `homomorphic`: log I = log L + log rho; Gaussian low-pass (sigma 40 px) = log L is attenuated
  (x0.5), the high-pass log rho boosted (x1.5), then stretched to the 0.5-99.5 percentiles.
* `sauvola`: local threshold T = m (1 + k (s/R - 1)) (Sauvola & Pietikainen 2000), text -> black,
  with the scikit-image defaults window 25, k = 0.2, R = half the dtype range (the paper itself used
  k = 0.5, R = 128; the paper setting was not run). Tesseract binarises with a global Otsu
  threshold; Sauvola is the standard local replacement.

### 2.2 `screen_adapted` (the conventional method modified for screens)
What is physically different about a screen, and what was changed:

1. **Additive, not multiplicative, artifacts.** A screen *emits* its content; the glass
   *reflects* the room on top of it. In linear light the camera sees `I = E B + R`:
   E = content between the panel's black and white level, B = backlight fall-off (multiplicative,
   smooth), R >= 0 = reflections, haze, IPS glow (additive, may have edges). The paper model
   I = rho L has no additive term: dividing by a background estimate removes B but leaves R as a
   *contrast loss* (text/background = (E_t B + R)/(E_b B + R) -> 1 under strong R).
   *Modification:* estimate a local **white level** (upper envelope, `e_white B + R`) and a local
   **black level** (lower envelope, `e_black B + R`) and normalise
   `E = (I - black)/(white - black)`: the subtraction removes R, the division by the local dynamic
   range D = (e_white - e_black) B removes the backlight term. (Section 4.2: on light pages this
   turned out *not* to be needed; on dark pages it is essential.)
2. **Linear light.** The additive model only holds before the sRGB curve, so the image is
   linearised first (ablation `screen_srgb`: same algorithm on gamma-encoded values, with the
   black/white-ratio cap re-measured in that domain).
3. **Dark mode.** A third of the test pages (60/180) are light text on a dark background (dark
   editors, terminals, dark slides); every paper method assumes dark text. *Modification:* the
   polarity is decided once per page from the skew of the local high-passed grey-level distribution
   in windows with text-like fine-scale energy (the background is the majority level, so dark text
   -> negative skew); it agrees with the reference-based ground truth on all 252 test and dev
   photos.
   Light mode: background = upper envelope, a grey *closing* whose kernel (1.1 x line pitch)
   bridges strokes and row-high table shading. Dark mode: background = lower envelope, a grey
   *opening* with a kernel just above the stroke width (0.2 x pitch) that cuts the bright text but
   follows the broad reflections. The text contrast against that background gives D, which is
   only observable where text exists and is filled smoothly elsewhere (normalised convolution,
   sigma = 2 x pitch: the backlight term varies slowly). Variant `screen_local_polarity` decides
   the polarity locally.
4. **Scale tied to the content.** Screen text sizes vary ~3x between themes and zoom levels.
   *Modification:* the text line pitch P is estimated from the vertical autocorrelation of a
   top-hat text-energy row profile (6 vertical strips, smallest strong peak); every kernel/sigma is
   a multiple of P (ablation `screen_fixed_scale`: P = 30 px). Accuracy (`run_glare.py calib`,
   true pitch = median spacing of the GT text rows): 83% of the estimates within 20% of the true
   pitch on the 72 dev photos, 84% on 200 train photos; the misses are 0.65-0.67x on prose with
   paragraph gaps (doc/web/slide) and up to 2x on code with blank lines (train).
5. **Out-of-focus reflections vs. sharp content.** The camera focuses on the screen, so
   reflections are blurred (sigma >= 12 px) and the backlight is smooth, while screens have sharp
   dark *content* bands (title bars, table stripes, side panels) that a closing of any size takes
   for "illumination". *Modification:* a slope limit on the light-mode envelope (grey dilation
   with a cone in the log domain: the background may not fall faster than 0.005 log units/px;
   dev PSNR 31.3 / 30.9 / 30.1 / 28.8 dB for 0.005 / 0.01 / 0.02 / no limit). Ablation
   `screen_no_slope`.
6. **Clipped highlights.** A lamp reflection can saturate the sensor; no content survives under
   it. *Modification:* clipped blobs (a channel >= 250, wider than half a pitch, so clipped white
   *text* of dark themes is kept) are excluded from all envelope estimates and filled with the
   local background value (feathered), instead of producing halos and fake strokes from envelopes
   contaminated by the blob. Ablation `screen_no_clip`.
7. **Noise of subtracted glare.** Removing a bright reflection leaves its shot noise on a now dark
   background, where the sRGB curve is steepest. *Modification:* noise coring (non-negative
   garrote, threshold 1.5 x the local noise std of background pixels; strokes untouched).
   Ablation `screen_no_denoise`. In dark mode nothing may fall below the page's own background
   level (removes the phone-sharpening undershoot halo around bright text).
8. **Output level.** `screen_adapted` keeps the page's intrinsic black/white ratio r0 (estimated,
   then capped by R0_CAP because R >= 0 only biases it upwards) and re-exposes E with a phone-style
   meter, max(p99.5, K x mean) of the green channel with K = 3, read off the photo itself, so the
   output is comparable to the reference capture. **This meter has the same form and constant as
   the simulator's own auto-exposure**: on 40 train photos (`fit-levels`) K = 5 was marginally
   better (29.75 vs 29.62 dB), yet K = 3 was kept, so part of the plain-PSNR advantage of
   `screen_adapted` is by construction (section 3.1 reports an exposure-invariant PSNR as well).
   `screen_adapted_full` stretches black -> 0 and white -> 255 instead (maximal contrast for OCR;
   its plain PSNR is meaningless because the reference is a phone capture whose white is ~150-200
   grey; its exposure-invariant PSNR is meaningful).
   R0_CAP (`run_glare.py calib`, uncapped estimate on 120 clean *train* captures): the linear-light
   caps 0.05 (dark) / 0.5 (light) are the 60th / 96th percentiles of the estimate (the first version
   of these notes said "~75th / 100th"; the 75th percentile of the dark estimates is actually
   0.077). The same percentiles of the estimate computed on sRGB values are 0.258 / 0.695; the
   `screen_srgb` ablation now uses 0.26 / 0.70 (it originally reused the linear 0.05 / 0.5).

Other ablations: `screen_additive_only` (D constant over the page: no multiplicative term),
`screen_mult_only` (no additive term: I / white level, i.e. the *paper model* inside the same
machinery, still polarity-aware), `screen_small_kernel` (light-mode kernel 0.45 P).

### 2.3 `ai_deglare` (AI)
* **Model.** U-Net, 5 levels (20-40-80-120-160 channels, GroupNorm), 1.44 M parameters. It sees the
  *whole* rectified screen at 1/8 resolution (240 x 160: enough context for window-sized
  reflections and the backlight fall-off). Input: per 4x4 block of the half-resolution image the
  mean, **min and max** of each channel (local lower/upper envelopes, so text contrast is not
  averaged away) + 2 coordinate channels.
* **Physically structured output.** The network outputs an additive field A and a gain field G
  (3 channels each), upsampled bilinearly and applied at full resolution in linear light,
  `out = (I_lin - A) G` -- the I = E B + R model of 2.2. Text is never re-synthesised.
* **Training** (`experiments/train_deglare.py`): 1200 train pairs (oracle-rectified photo ->
  `rec['ref']`) cached at half resolution, 5% held out; L1 + image-gradient L1 in sRGB at half
  resolution; AdamW 2e-3 with cosine decay over a 17-min wall-clock budget on MPS (batch 8,
  1800-2650 steps = 13-19 epochs depending on machine load); mirror + input-exposure augmentation.
* **Three versions:**
  * **v1 (`ai_deglare_v1`, protocol-clean):** A >= -0.05 and G both free at 1/8 resolution. Val PSNR
    30.24 dB (identity 22.82). It was trained, chosen and evaluated on test before any test image
    was inspected, so **its test numbers are the clean AI result**.
  * **v2 (`ai_deglare`, final, POST-HOC):** A >= 0 (reflections only add light) and G forced
    smooth (predicted per 64 x 64 px block, interpolated: backlight / exposure only). **This
    redesign was prompted by inspecting the fields of a TEST image** (glare_0008, terminal + haze:
    A ~ 0 and G ~ 0.17 on the background, ~0.5 next to text) right after the v1 test evaluation;
    the first version of these notes presented that diagnosis without saying it was a test image.
    v2 was then compared with v1 on the dev set only (same val PSNR 30.22; dev wF1 0.838 vs 0.817,
    dev dark-page wF1 0.723 vs 0.649 with the corrected polarity) before its test run. On test it is
    **not significantly better than v1** (CER 0.135 -> 0.128, p = 0.95; wF1 0.847 -> 0.865,
    p = 0.09) and on the 60 dark test pages its CER is even worse (0.181 -> 0.208, p = 0.012,
    q = 0.025).
  * **Diagnosis repeated on the dev set** (`run_glare.py ai-fields`, `ai_fields_dev.csv`,
    `glare_ai_fields_dev.png`; median over the 18 dark dev pages, green channel): v1 G = 0.41 on
    background far from text vs 0.86 next to text (ratio 2.1), A = -0.03; v2 G = 0.63 vs 0.85
    (ratio 1.3), A = 0.003-0.005. On the 54 light dev pages both have G ~ 1 and A ~ 0. So the
    mechanism is not specific to the test image: on dark pages both networks remove haze with a
    *gain* instead of a subtraction, v1 with a strongly text-dependent gain (bright halos around
    text), v2 with a smoother one; neither learned A > 0.
  * v3 (`models/deglare_net_v3.pt`, not used): v2 + text pixels of the reference weighted x11 in
    the L1 loss. Val PSNR on text pixels 27.42 dB vs 26.43 (v2) / 26.18 (v1), full PSNR 30.49 --
    but dev OCR did not improve (CER 0.171 vs 0.152, wF1 0.835 vs 0.838), so v2 was kept.

## 3. Results (test set, 180 photos, Tesseract)

### 3.1 Overall

CER light = light pages without sheets (n = 89); CER dark = all 60 dark pages (ground-truth
polarity). PSNR_aff = exposure-invariant PSNR: PSNR of the gray output after a per-image
least-squares gain/offset fit to the reference (`run_glare.py fidelity`), which removes any
advantage from reproducing the simulator's auto-exposure and makes full-range outputs comparable.

| method | category | CER | WER | wF1 | CER no sheet | CER light | CER dark | PSNR | PSNR_aff | SSIM | time [s] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | baseline | 0.231 | 0.290 | 0.795 | 0.190 | 0.141 | 0.262 | 25.78 | 28.08 | 0.867 | – |
| clahe | unadapted | 0.253 | 0.335 | 0.783 | 0.195 | 0.184 | 0.212 | 21.79 | 26.26 | 0.601 | 0.03 |
| bg_divide | unadapted | 0.370 | 0.487 | 0.649 | 0.305 | 0.021 | 0.726 | 6.74 | 25.47 | 0.555 | 0.15 |
| homomorphic | unadapted | 0.137 | 0.201 | 0.891 | 0.082 | 0.041 | 0.144 | 16.93 | 28.07 | 0.572 | 0.36 |
| sauvola | unadapted | 0.426 | 0.527 | 0.523 | 0.424 | 0.107 | 0.894 | 5.81 | 23.90 | 0.619 | 0.09 |
| **screen_adapted** | adapted | 0.083 | 0.149 | 0.922 | 0.044 | 0.023 | 0.076 | 31.36 | 33.99 | **0.960** | 1.13 |
| **screen_adapted_full** | adapted | **0.062** | **0.130** | 0.922 | **0.034** | **0.017** | 0.060 | (10.09) | 33.30 | (0.539) | 0.83 |
| screen_adapted_kd04 | adapted, post-hoc | 0.077 | 0.139 | **0.927** | 0.038 | 0.023 | **0.059** | 31.58 | **34.54** | 0.960 | – |
| screen_adapted_full_kd04 | adapted, post-hoc | 0.065 | 0.131 | 0.921 | 0.037 | 0.017 | 0.068 | (10.19) | 33.48 | (0.544) | 0.73 |
| **ai_deglare_v1** | AI, protocol-clean | 0.135 | 0.200 | 0.847 | 0.092 | 0.033 | 0.181 | **31.90** | 33.54 | 0.912 | – |
| ai_deglare (v2) | AI, post-hoc | 0.128 | 0.185 | 0.865 | 0.095 | 0.018 | 0.208 | 31.67 | 33.08 | 0.891 | 0.47 |
| oracle_ref | oracle | 0.056 | 0.104 | 0.920 | 0.030 | 0.012 | 0.058 | ∞ | ∞ | 1 | – |

Runtime: one process, 1920 px input, median of 10 test photos (`run_glare.py timing`,
`results/glare/timing.csv`); one thread, except `ai_deglare`, which used 2 torch CPU threads. The
machine was shared with two other members' jobs (load average 12-150), so these are upper bounds.

### 3.2 Per artifact type and strength (CER; wF1 / PSNR tables in `tables.md`)

| method | window | lamp | ceiling | haze | backlight | s=0.15 | s=0.35 | s=0.6 |
|---|---|---|---|---|---|---|---|---|
| none | 0.213 | 0.288 | 0.221 | 0.157 | 0.277 | 0.159 | 0.224 | 0.311 |
| clahe | 0.275 | 0.315 | 0.251 | 0.246 | 0.175 | 0.236 | 0.170 | 0.351 |
| bg_divide | 0.406 | 0.450 | 0.303 | 0.391 | 0.300 | 0.333 | 0.398 | 0.379 |
| homomorphic | 0.245 | 0.142 | 0.089 | 0.083 | 0.127 | 0.099 | 0.105 | 0.208 |
| sauvola | 0.397 | 0.535 | 0.470 | 0.417 | 0.314 | 0.354 | 0.423 | 0.503 |
| screen_adapted | 0.094 | 0.113 | 0.077 | 0.036 | 0.094 | 0.085 | 0.088 | 0.075 |
| screen_adapted_full | 0.070 | 0.050 | 0.051 | 0.035 | 0.105 | 0.064 | 0.051 | 0.071 |
| ai_deglare (v2) | 0.115 | 0.188 | 0.118 | 0.116 | 0.102 | 0.100 | 0.141 | 0.143 |
| oracle_ref | 0.022 | 0.097 | 0.042 | 0.018 | 0.100 | 0.059 | 0.054 | 0.055 |

`none` degrades from CER 0.16 to 0.31 with strength; the adapted method is flat (0.085 / 0.088 /
0.075) and the full-range variant is within 0.01-0.02 of the clean capture at every strength
(`glare_cer_vs_strength.png`). For the backlight type the oracle itself has CER 0.10: 9 of its 36
pages are sheets (oracle CER 0.31 on them, reading order), not an illumination residue.

### 3.3 Light- vs dark-mode pages (ground-truth polarity) — where do the gains come from?

| method | light, no sheet (n=89) CER / wF1 | light incl. sheet (n=120) CER / wF1 | dark (n=60) CER / wF1 |
|---|---|---|---|
| none | 0.141 / 0.844 | 0.216 / 0.810 | 0.262 / 0.764 |
| clahe | 0.184 / 0.802 | 0.273 / 0.772 | 0.212 / 0.805 |
| bg_divide | **0.021 / 0.949** | 0.192 / 0.920 | 0.726 / 0.107 |
| homomorphic | 0.041 / 0.928 | 0.134 / 0.902 | 0.144 / 0.869 |
| sauvola | 0.107 / 0.828 | 0.193 / 0.759 | 0.894 / 0.052 |
| screen_adapted | 0.023 / 0.947 | 0.086 / 0.927 | 0.076 / 0.911 |
| screen_adapted_full | **0.017 / 0.951** | **0.063 / 0.931** | **0.060** / 0.905 |
| screen_adapted_kd04 (post-hoc) | 0.023 / 0.947 | 0.086 / 0.927 | 0.059 / **0.927** |
| screen_adapted_full_kd04 (post-hoc) | 0.017 / 0.951 | 0.063 / 0.931 | 0.068 / 0.900 |
| ai_deglare (v2, post-hoc) | 0.018 / 0.947 | 0.088 / 0.899 | 0.208 / 0.797 |
| ai_deglare_v1 (protocol-clean) | 0.033 / 0.942 | 0.113 / 0.874 | 0.181 / 0.793 |
| oracle_ref | 0.012 / 0.957 | 0.055 / 0.916 | 0.058 / 0.929 |

Per light theme, `bg_divide` vs `screen_adapted` CER: code_light 0.043 / 0.045, doc_light
0.011 / 0.010, web_light 0.009 / 0.012, light slides 0.029 / 0.031. Dark slides: none 0.162,
bg_divide 0.660, screen_adapted 0.012.

Paired tests per polarity (`tables.md`, "Paired statistics per ground-truth page polarity"):

| b vs a | light, no sheet (n=89): CER a -> b, p | wF1 p | dark (n=60): CER a -> b, p (q) | wF1 p (q) |
|---|---|---|---|---|
| bg_divide vs none | 0.141 -> 0.021, 1e-8 (62/13/14) | 3e-8 | 0.262 -> 0.726, 4e-11 | 2e-11 |
| screen_adapted vs none | 0.141 -> 0.023, 7e-7 | 1e-6 | 0.262 -> 0.076, 4e-7 | 3e-7 |
| screen_adapted vs bg_divide | 0.021 -> 0.023, **0.80** | **0.78** | 0.726 -> 0.076, 2e-11 (60/0/0) | 2e-11 |
| screen_adapted_full vs bg_divide | 0.021 -> 0.017, 0.11 | 0.65 | 0.726 -> 0.060, 2e-11 | 2e-11 |
| screen_adapted vs homomorphic | 0.041 -> 0.023, 0.44 | 0.29 | 0.144 -> 0.076, 0.002 (0.006) | 0.003 (0.008) |
| screen_adapted vs ai_deglare | 0.018 -> 0.023, 0.79 | 0.44 | 0.208 -> 0.076, 1e-5 (4e-5) | 7e-5 (2e-4) |
| screen_adapted vs ai_deglare_v1 | 0.033 -> 0.023, 0.26 | 0.17 | 0.181 -> 0.076, 3e-4 (8e-4) | 2e-6 (8e-6) |

With sheets (light, n = 120): screen_adapted vs bg_divide CER 0.192 -> 0.086 (p = 0.037,
q = 0.07, nominal) but wF1 0.920 -> 0.927 (p = 0.52) -- the CER difference is sheet reading order;
vs ai_deglare wF1 p = 0.12; vs homomorphic wF1 p = 0.064.

### 3.4 Paired statistics, all 180 photos (b/t/w = photos where b is better/equal/worse)

| b vs a | CER a -> b | p | q | b/t/w | wF1 a -> b | p | PSNR a -> b | p |
|---|---|---|---|---|---|---|---|---|
| homomorphic vs none | 0.231 -> 0.137 | 1e-10 | 7e-10 | 121/14/45 | 0.795 -> 0.891 | 3e-15 | 25.8 -> 16.9 | 2e-20 |
| bg_divide vs none | 0.231 -> 0.370 | 3e-4 | 8e-4 | 74/13/93 | 0.795 -> 0.649 | 0.02 | 25.8 -> 6.7 | 3e-31 |
| clahe vs none | 0.231 -> 0.253 | 0.47 | 0.58 | 91/8/81 | 0.795 -> 0.783 | 0.86 | 25.8 -> 21.8 | 4e-24 |
| sauvola vs none | 0.231 -> 0.426 | 1e-8 | 6e-8 | 52/6/122 | 0.795 -> 0.524 | 2e-18 | | |
| screen_adapted vs none | 0.231 -> 0.083 | 5e-13 | 4e-12 | 120/18/42 | 0.795 -> 0.922 | 2e-16 | 25.8 -> 31.4 | 1e-20 |
| screen_adapted_full vs none | 0.231 -> 0.062 | 3e-18 | 3e-17 | 132/12/36 | 0.795 -> 0.922 | 1e-16 | | |
| ai_deglare_v1 vs none | 0.231 -> 0.135 | 7e-7 | 3e-6 | 110/18/52 | 0.795 -> 0.847 | 1e-6 | 25.8 -> 31.9 | 2e-30 |
| ai_deglare (v2) vs none | 0.231 -> 0.128 | 1e-8 | 5e-8 | 110/21/49 | 0.795 -> 0.865 | 2e-9 | 25.8 -> 31.7 | 9e-31 |
| screen_adapted vs homomorphic (best unadapted) | 0.137 -> 0.083 | 0.004 | 0.010 | 99/18/63 | 0.891 -> 0.922 | 6e-4 | 16.9 -> 31.4 | 4e-31 |
| screen_adapted_full vs homomorphic | 0.137 -> 0.062 | 1e-5 | 4e-5 | 103/19/58 | 0.891 -> 0.922 | 0.003 | | |
| screen_adapted vs bg_divide (its paper original) | 0.370 -> 0.083 | 4e-14 | 3e-13 | 118/17/45 | 0.649 -> 0.922 | 4e-12 | 6.7 -> 31.4 | 3e-31 |
| ai_deglare_v1 vs homomorphic | 0.137 -> 0.135 | 0.56 | 0.67 | 75/26/79 | 0.891 -> 0.847 | 0.027 (q 0.054) | | |
| ai_deglare vs homomorphic | 0.137 -> 0.128 | 0.51 | 0.62 | 76/21/83 | 0.891 -> 0.865 | 0.03 (q 0.058) | 16.9 -> 31.7 | 1e-30 |
| ai_deglare_v1 vs screen_adapted | 0.083 -> 0.135 | 2e-4 | 5e-4 | 58/19/103 | 0.922 -> 0.847 | 2e-8 | 31.4 -> 31.9 | 0.31 |
| ai_deglare vs screen_adapted | 0.083 -> 0.128 | 0.008 | 0.018 | 68/19/93 | 0.922 -> 0.865 | 1e-4 | 31.4 -> 31.7 | 0.52 |
| ai_deglare (v2) vs ai_deglare_v1 | 0.135 -> 0.128 | 0.95 | 0.96 | 76/28/76 | 0.847 -> 0.865 | 0.09 | 31.9 -> 31.7 | 0.48 |
| screen_adapted_full vs screen_adapted | 0.083 -> 0.062 | 0.034 | 0.065 (nominal) | 87/25/68 | 0.922 -> 0.922 | 0.46 | | |

**Exposure-invariant fidelity** (`tables.md`, "Exposure-invariant fidelity"; gain/offset fit per
image): screen_adapted 28.1 -> 34.0 dB vs none (p = 1e-21, 145/0/35), i.e. +5.9 dB, as much as in
plain PSNR (+5.6 dB), so its fidelity gain is not merely the reproduced auto-exposure; the
full-range output reaches 33.3 dB. With exposure removed the AI is no longer the most faithful
method: v1 33.5, v2 33.1 dB (v2 vs screen_adapted -0.9 dB, p = 0.10, n.s.; v2 vs v1 -0.46 dB,
p = 3e-4). By polarity: on the 120 light pages the AI is best (v2 36.7, v1 36.5 vs screen_adapted
35.3, none 31.6), on the 60 dark pages screen_adapted is far ahead (31.4; kd04 33.1; AI 25.9 / 27.6;
none 21.1). bg_divide is below none even after the fit (25.5 vs 28.1; light pages 29.4 vs 31.6):
dividing by a 21 px closing maps every dark region wider than the kernel (title bars, header
bands, table stripes) to white. The homomorphic filter equals none (28.07 vs 28.08, p = 0.24).

### 3.5 Ablations of `screen_adapted` (60-photo stratified test subset, 4 per type x strength; 40 light pages of which 33 without sheets, 20 dark)

| variant | CER | CER light no sheet | CER dark | wF1 | PSNR | PSNR light | PSNR dark | PSNR_aff | vs screen_adapted: CER p / wF1 p / PSNR p |
|---|---|---|---|---|---|---|---|---|---|
| none | 0.207 | 0.117 | 0.277 | 0.808 | 24.96 | 29.70 | 15.50 | 27.50 | |
| **screen_adapted** | 0.071 | 0.019 | 0.098 | 0.922 | 30.87 | 33.76 | 25.09 | 33.40 | |
| screen_mult_only (paper model, no R) | 0.140 | 0.020 | 0.316 | 0.856 | 28.70 | 36.16 | 13.77 | 32.53 | **0.008** (q 0.018) / 0.025 (q 0.05) / 0.21 |
| screen_additive_only (no B term) | 0.071 | 0.021 | 0.104 | 0.916 | 30.58 | 33.33 | 25.08 | 33.62 | 0.32 / 0.37 / 0.95 |
| screen_srgb (gamma domain, sRGB cap) | 0.061 | 0.010 | 0.114 | 0.917 | 30.80 | 34.19 | 24.02 | 32.96 | 0.55 / 0.54 / 0.64 |
| screen_fixed_scale (P = 30 px) | 0.055 | 0.017 | 0.091 | 0.931 | 30.65 | 33.66 | 24.62 | 33.37 | 0.29 / 0.34 / 0.66 |
| screen_no_clip | 0.071 | 0.019 | 0.099 | 0.923 | 30.89 | 33.78 | 25.10 | 33.43 | 0.047 (q 0.09) / 0.81 / 0.012 (+0.02 dB) |
| screen_no_denoise | 0.120 | 0.015 | 0.212 | 0.892 | 29.84 | 32.79 | 23.92 | 31.84 | 0.42 / 0.87 / **7e-6** |
| screen_no_slope | 0.129 | 0.010 | 0.098 | 0.911 | 28.12 | 29.63 | 25.09 | 30.26 | 1.0 / 0.57 / **4e-6** |
| screen_small_kernel (0.45 P) | 0.047 | 0.018 | 0.098 | 0.923 | 30.96 | 33.89 | 25.09 | 33.49 | 0.013 (q 0.027, 2 sheet pages) / 0.16 / 0.01 |
| screen_local_polarity | 0.059 | 0.019 | 0.098 | 0.922 | 30.91 | 33.82 | 25.09 | 33.44 | 0.91 / 0.73 / 0.01 |
| screen_adapted_full | 0.054 | 0.013 | 0.091 | 0.920 | (9.75) | (8.08) | (13.10) | 32.75 | 0.19 / 0.53 / – |

(PSNR light / dark: the 40 light / 20 dark pages of the subset.)

Per polarity and per artifact type (`tables.md`, 12 photos per type; q in brackets):
* `screen_mult_only` (paper model I / white inside the same machinery): on light pages it is as
  good for OCR (CER +0.001, p = 0.28) and **more faithful** than screen_adapted: plain PSNR +2.1 dB
  (33 light non-sheet photos, p = 0.003, q = 0.007), exposure-invariant PSNR +2.6 dB (p = 0.002;
  +3.2 dB on all 40 light pages, p = 1.5e-4). On dark pages CER 0.098 -> 0.316 (p = 0.001,
  q = 0.004), PSNR -11.3 dB (p = 2e-6; affine -9.0 dB). Its "haze" damage is entirely dark-page
  haze (5 dark haze photos 0.150 -> 0.665; 7 light ones 0.011 -> 0.013). On the 20 dark pages it
  leaves the background at a mean grey of 110 (reference 59, screen_adapted 59) with a spatial std
  of 26 grey levels (reference 4.5, screen_adapted 4.2; background = reference within 8 grey levels
  of its median, std after a sigma-8 px low-pass; `run_glare.py bg-flat`, `logs/glare_bg_flat.log`;
  an earlier, unscripted measurement with another mask gave 27 vs 6.5 / 0.9).
* `screen_additive_only` (no backlight term): no OCR effect anywhere (backlight photos CER
  +0.004, p = 0.70), but **PSNR -3.3 dB on the 12 backlight photos** (30.72 -> 27.41, p = 0.007,
  q = 0.016, 11/12 worse; SSIM -0.009, p = 0.02; exposure-invariant -1.5 dB, p = 0.034, q = 0.067,
  nominal); the pooled 60-photo comparison (p = 0.95) hides this.
* `screen_srgb` (gamma-encoded domain, cap re-measured in sRGB): overall PSNR -0.07 dB (p = 0.64),
  CER -0.010 (p = 0.55); light pages no effect (affine +0.2 dB, p = 0.69); **dark pages
  exposure-invariant PSNR -1.6 dB, 20 of 20 worse** (p = 2e-6, q = 8e-6; plain -1.1 dB, p = 0.08;
  CER +0.016, p = 0.07). Linear light therefore matters where the subtraction matters -- dark pages
  -- and only for fidelity. With the *linear* caps reused unchanged (first version of these notes)
  the ablation lost 4.0 dB overall (dark pages -10.3 dB): most of that was the calibration
  confound the audit pointed out, not an effect of the domain.
* `screen_no_denoise`: PSNR -1.0 dB (p = 7e-6; affine -1.55 dB, p = 3e-11, 59/60 worse), on light
  pages -1.1 dB (p = 5e-8, 31/33 worse), on dark pages affine -2.3 dB (20/20 worse).
  OCR: mean CER +0.049 (p = 0.42), but on dark pages 0.098 -> 0.212, driven by 5 of the 20 dark
  photos that lose 0.14-0.82 CER (glare_0023 +0.82, glare_0053 +0.68, glare_0035 +0.38, glare_0052
  +0.24, glare_0008 +0.14; haze / window / ceiling at strength 0.35 on code_dark / terminal) and
  none that gains more than 0.1: the coring matters for a few dark pages under strong glare, which
  20 photos are too few to make significant (p = 0.23).
* `screen_no_slope`: PSNR -2.75 dB (p = 4e-6), light pages only by construction (-3.3 dB,
  p = 2e-4); its CER increase is mostly sheet pages whose title/stripe bands get flattened.
* `screen_fixed_scale`, `screen_no_clip`, `screen_small_kernel`, `screen_local_polarity`: no OCR
  effect with q < 0.05; PSNR changes <= 0.2 dB.

### 3.6 EasyOCR check (32-photo stratified subset)

| method | EasyOCR CER | EasyOCR wF1 | Tesseract CER (same photos) | Tesseract wF1 |
|---|---|---|---|---|
| none | 0.069 | 0.718 | 0.306 | 0.725 |
| homomorphic (best unadapted) | **0.060** | 0.735 | 0.171 | 0.874 |
| screen_adapted | 0.064 | 0.737 | 0.133 | **0.915** |
| screen_adapted_full | 0.077 | 0.694 | 0.083 | 0.915 |
| ai_deglare | 0.071 | 0.718 | 0.177 | 0.832 |
| oracle_ref (clean capture) | 0.056 | 0.761 | 0.064 | 0.914 |

Glare costs EasyOCR 0.013 CER (oracle 0.056 -> none 0.069, p = 1e-5, 27 of 32 photos worse) --
about 25% relative, against 0.24 for Tesseract on the same photos (0.064 -> 0.306). Paired EasyOCR
CER vs none: homomorphic -0.009 (p = 0.004, q = 0.010), screen_adapted -0.005 (p = 0.047,
q = 0.088, nominal), screen_adapted_full +0.008 (p = 0.02, q = 0.04 -- worse), ai_deglare +0.001
(p = 0.02, q = 0.04, 9/8/15). Remaining gap to the clean capture: homomorphic +0.004 (p = 0.011),
screen_adapted +0.009 (p = 0.003), ai_deglare +0.015, screen_adapted_full +0.021 (both p < 1e-5).
(EasyOCR's wF1 is low for every input because it merges/splits words at punctuation, e.g.
`id=63939`; its CER is the meaningful number.)

### 3.7 Existing dataset: SmartDoc-QA lighting (paper documents)

Paper documents photographed under 5 lighting conditions (10 documents each; L4/L5 with cast
shadows; L3 is brighter with a strong gradient in these photos), Tesseract on the full
13-Mpx photo (page on a red table cloth), `glare_smartdoc_lighting.png`,
`glare_smartdoc_qualitative.png` (L5, shadow grid).

| method | L1 | L2 | L3 | L4 | L5 | CER all | wF1 all | vs none (p) |
|---|---|---|---|---|---|---|---|---|
| none | 0.087 | 0.111 | 0.435 | 0.138 | 0.372 | 0.229 | 0.814 | |
| **bg_divide** (paper flat-field) | 0.071 | **0.042** | **0.086** | **0.107** | **0.110** | **0.083** | **0.931** | 4e-6 (38/3/9) |
| homomorphic | 0.095 | 0.160 | 0.157 | 0.180 | 0.136 | 0.146 | 0.872 | 0.006 |
| screen_adapted_full | 0.100 | 0.173 | 0.254 | 0.133 | 0.138 | 0.160 | 0.873 | 4e-4 (39/1/10) |
| ai_deglare | 0.149 | 0.154 | 0.166 | 0.179 | 0.188 | 0.167 | 0.833 | 0.08 |

screen_adapted_full vs bg_divide on paper: CER +0.077, p = 0.004, q = 0.010 (17 better / 5 tie /
28 worse); vs homomorphic: +0.014, p = 0.89; ai_deglare vs bg_divide: +0.084, p = 3e-8.
(Only 5 methods here: Tesseract needs ~25 s per 13-Mpx photo on the shared machine.)

### 3.8 Dev set (train distribution, 72 photos, 18 dark pages; the numbers the choices were made on)

| method | CER | CER no sheet | wF1 | PSNR | CER dark | wF1 dark | CER light no sheet |
|---|---|---|---|---|---|---|---|
| none | 0.304 | 0.295 | 0.693 | 25.41 | 0.416 | 0.605 | 0.239 |
| homomorphic | 0.221 | 0.155 | 0.823 | 16.91 | 0.214 | 0.798 | 0.128 |
| screen_adapted | 0.110 | 0.062 | 0.893 | 31.43 | 0.118 | 0.873 | 0.036 |
| screen_adapted_full | 0.091 | 0.062 | 0.894 | (9.85) | 0.129 | 0.881 | 0.031 |
| screen_adapted_kd04 | 0.099 | 0.048 | 0.900 | 31.57 | 0.076 | 0.904 | 0.036 |
| screen_adapted_full_kd04 | 0.067 | 0.032 | 0.902 | (9.93) | 0.034 | 0.910 | 0.031 |
| ai_deglare_v1 | 0.151 | 0.131 | 0.817 | 31.61 | 0.315 | 0.649 | 0.046 |
| ai_deglare (v2) | 0.152 | 0.132 | 0.838 | 31.72 | 0.295 | 0.723 | 0.056 |
| ai v3 (text-weighted loss) | 0.171 | 0.138 | 0.835 | 31.78 | 0.284 | 0.732 | 0.071 |
| oracle_ref | 0.036 | 0.022 | 0.922 | – | 0.043 | 0.932 | 0.012 |

(The dark columns were recomputed with the reference-based polarity; with the old theme-based
split, n = 12, the kd04 numbers were 0.165 -> 0.100 and 0.179 -> 0.036. The conclusions drawn on
dev do not change.)

## 4. Discussion

### 4.1 With vs without preprocessing
Glare costs Tesseract a lot: CER 0.231 vs 0.056 for the same pages without reflections (the oracle
is also noise- and JPEG-free, so this gap is slightly overstated). The adapted method removes ~85%
of that gap (0.083; full-range output 0.062, i.e. within 0.006 of the clean capture; wF1 0.922 =
oracle 0.920) and makes OCR accuracy independent of the strength of the artifact. Its plain PSNR
rises from 25.8 to 31.4 dB and SSIM from 0.867 to 0.960, **but part of that is by construction**:
the re-exposure uses the simulator's own AE formula and constant. With an exposure-invariant PSNR
(per-image gain/offset fit to the reference) the gain remains (28.1 -> 34.0 dB, p = 1e-21), so the
fidelity improvement is real within the simulator, but the comparison still uses the simulator's
own image model (section 6).
Preprocessing matters most for Tesseract-style binarising OCR: EasyOCR loses only 0.013 CER to
glare (vs 0.24 for Tesseract on the same photos), the homomorphic filter recovers most of that, and
the full-range stretch hurts it slightly.

### 4.2 Original (paper) vs adapted methods — does the adaptation help? Only on dark pages.
* **Light pages: no.** On the 89 light non-sheet pages the *unadapted* paper flat-field
  `bg_divide` already brings CER from 0.141 to 0.021 (clean capture 0.012), and the adapted method
  is not better (0.023, p = 0.80; wF1 0.947 vs 0.949, p = 0.78); neither are the homomorphic filter
  (0.041, vs adapted p = 0.44) or the AI (0.018). Per light theme the two are within 0.003 CER. The
  first version of these notes claimed that "division only rescales the added glare, so
  `bg_divide` barely helps on light pages (0.124 vs 0.144)"; that number was an artefact of
  counting the 17 dark slides (bg_divide CER 0.660 on them) as light pages, and the claim is
  withdrawn. With sheets included (n = 120) the only CER difference (0.192 vs 0.086, p = 0.037,
  q = 0.07) is reading order (wF1 p = 0.52).
* **Dark pages: yes, decisively.** All of the adapted method's significant OCR gains over the
  unadapted methods and over the AI come from the 60 dark pages: vs bg_divide 0.726 -> 0.076 (60 of
  60 photos better), vs homomorphic 0.144 -> 0.076 (p = 0.002, q = 0.006; wF1 p = 0.003), vs the AI
  0.208 -> 0.076 (p = 1e-5; v1: 0.181, p = 3e-4). The paper methods fail on dark pages by
  construction: `bg_divide` turns them into an almost white page (CER 0.73, wF1 0.11), Sauvola
  binarises the dark background's noise (0.89).
* **Why the additive model matters only in dark mode.** Dividing by the white envelope flattens
  whatever *is* the white level. On a light page that is the background, which is observed
  everywhere: the reflection is divided out of the background exactly, and what remains of R is a
  reduced contrast of the *text* -- (e_t B + R)/(B + R) -- on a flat page, which a global Otsu
  threshold still separates. On a dark page the white level is the *text*: the reflection stays on
  the background, i.e. on most of the page. The ablation shows exactly this: the polarity-aware
  paper model (`screen_mult_only`) is as good as screen_adapted on light pages (CER +0.001,
  p = 0.28) and even 2.1 dB better in plain PSNR (p = 0.003), but on the 20 dark subset pages it
  leaves a blotchy grey background (mean 110 vs 59 in the reference, spatial std 26 vs 4.5) and its
  CER is 0.316 vs 0.098 (p = 0.001), worse than doing nothing (0.277). Polarity awareness alone
  takes the paper model from 0.73 (`bg_divide`) to 0.32 on these pages; the subtraction of the
  black level brings it to 0.10. The screen-specific modification that matters is therefore
  "polarity + subtract the reflection from the black level in dark mode"; in light mode the
  paper's division is sufficient for OCR, and on this data its output is even closer to the
  reference (+2.6 dB exposure-invariant PSNR on light non-sheet pages; a likely reason: the
  additive normalisation must estimate the black level from the text contrast D, which is only
  observed at strokes and smoothed over 2 line pitches, and its errors land on the text pixels).
  A hybrid (division in light mode, subtraction in dark mode) is suggested by this result; it was
  not built, because it would be designed on test data.
* **Fidelity.** The slope limit (`screen_no_slope`: -2.75 dB, p = 4e-6; light pages only), noise
  coring (-1.0 dB, p = 7e-6) and the backlight term on backlight photos (-3.3 dB, p = 0.007) matter
  for PSNR. Linear light matters only on dark pages (exposure-invariant -1.6 dB, 20/20 worse,
  p = 2e-6) once the black/white-ratio cap is calibrated in the sRGB domain; the overall -4.0 dB of
  the first version was mostly a calibration confound.
* The best unadapted method on screens is the **homomorphic filter** (CER 0.137): a log-domain
  high-pass is polarity-agnostic, which is why it survives dark mode. Overall it is clearly worse
  than the adapted method (CER -0.054, p = 0.004, q = 0.010; wF1 +0.031, p = 6e-4), again because
  of dark pages (light pages p = 0.44), and it destroys plain-PSNR fidelity (16.9 dB): it boosts the
  residual reflection edges and the silhouette.

### 4.3 AI vs conventional
The protocol-clean AI result is `ai_deglare_v1`: CER 0.135, wF1 0.847, the best plain PSNR of all
methods (31.9 dB, not significantly different from screen_adapted, p = 0.31). The post-hoc v2
(`ai_deglare`) is not significantly different from v1 on test (CER p = 0.95, wF1 p = 0.09). Both are
significantly worse than the adapted conventional method for OCR (v1: CER +0.053, p = 2e-4; wF1
-0.075, p = 2e-8; v2: CER +0.045, p = 0.008, q = 0.018) and not better than the homomorphic filter
(CER p = 0.56 / 0.51). Split by polarity the picture is clear: on light pages the AI is as good as
any method (v2 0.018, v1 0.033 vs bg_divide 0.021); on dark pages it fails (0.18-0.21 vs 0.076).
The mechanism, confirmed on the dev set (section 2.3, `glare_ai_fields_dev.png`): under an
L1/PSNR objective the decomposition (I - A) G is not identifiable, and on dark pages both networks
remove haze with a *gain* (G ~ 0.4-0.6 on the background, ~0.85 next to text) and almost no
subtraction (A ~ 0). A gain cannot restore a contrast ratio lost to an additive term, and a
text-dependent gain leaves bright halos around text -- PSNR barely notices (the background is
> 95% of the pixels), binarising OCR does. Constraining the output (v2) reduced the text-scale gain
variation but did not make the network subtract, and re-weighting the loss towards text pixels
(v3) improved text PSNR by 1 dB without any OCR gain. A useful AI model here would need an
OCR-aware objective (e.g. a recogniser in the loss) or explicit supervision of A and G (the
simulator knows R and B) -- not done within the time budget. The adapted conventional method also
needs no training data and is explainable field by field (`glare_fields.png`).

### 4.4 Which pieces of the adaptation matter (ablations, 60 photos)
Significant for OCR (q < 0.05): only the additive term, and only on dark pages (mult_only); on
light pages the additive term even costs fidelity. Noise coring prevents large losses on 5 of 20
dark pages under strong glare but is not significant on 20 pages. Significant for PSNR: slope
limit, noise coring, the backlight term on backlight photos (plain PSNR), and linear light on dark
pages (exposure-invariant PSNR). Not significant / not helpful on the test subset: linear light
on light pages, the estimated line pitch (`screen_fixed_scale` is as good or slightly better: wF1 0.931 vs 0.922,
p = 0.34; equal on dev), the saturation handling (`screen_no_clip`: identical OCR, +0.02 dB -- only
6 of 36 lamp photos have > 0.1% clipped pixels with the method's own pitch estimate and the largest
hotspot covers 1.4% of the screen (1.3% in the `glare_qualitative.png` label, which builds the
mask with a fixed 40 px pitch), mostly blank background, so the test set barely exercises it;
`glare_qualitative.png` row 1 shows it behaves sensibly), local polarity and the light-mode kernel
size (the CER difference of `screen_small_kernel`, p = 0.013, q = 0.027, comes from 2 sheet pages
whose reading order flipped; wF1 p = 0.16). I keep these components because they are physically
motivated and harmless, but the data does not prove them necessary.

### 4.5 Post-hoc finding: dense glyphs in dark mode (labelled; found on a test image)
While inspecting `glare_qualitative.png` (glare_0100, code_dark) I noticed that `screen_adapted`
erases the interior of dense bright glyphs: 'm' and 'w' at small font sizes lose their middle
strokes ('implementing' -> 'imple-enting').
Cause: the dark-mode opening kernel (0.2 x pitch, 6 px for a 22 px pitch) is smaller than the
bright core of such glyphs after lens blur, so the opening takes them for background. A 0.4 x pitch
kernel keeps them. I validated this on the **dev set** before running it on test (dev dark-page CER
0.118 -> 0.076 for `screen_adapted_kd04`, 0.129 -> 0.034 for `screen_adapted_full_kd04`; 18 dark
pages, of which 7 terminals and 5 code_dark). On the test set (light pages are unchanged by
construction):
* re-exposed output: it helps where the problem was seen, code_dark (CER 0.070 -> 0.034,
  p = 0.002, q = 0.004; wF1 0.871 -> 0.904, p = 0.001) and is neutral on terminals and dark slides;
  overall wF1 0.922 -> 0.927 (p = 0.04, q = 0.08, nominal), PSNR +0.22 dB (p = 5e-4).
* full-range output: it does **not** help and it **hurts terminal pages**: wF1 0.893 -> 0.850
  (p = 0.022, q = 0.044; 4 better / 11 worse of 17), e.g. glare_0034 wF1 0.756 -> 0.484, glare_0141
  0.852 -> 0.637, glare_0052 0.715 -> 0.542. wF1 does not depend on word order, so these are
  recognition losses (bolder, merged strokes), not reading-order flips -- the first version of these
  notes wrongly called them "mostly reading-order changes" and the variant "equivalent". The dev
  improvement on 7 terminal pages did not transfer to the 17 test terminals. Overall CER 0.062 ->
  0.065 (p = 0.82), dark CER 0.060 -> 0.068.
Because the change was triggered by a test image, the protocol-clean `screen_adapted` /
`screen_adapted_full` remain the headline numbers.

### 4.6 Failure analysis
* **Reading order (sheet / terminal pages):** CER jumps of 0.25-0.8 between near-identical images
  with unchanged wF1 (e.g. glare_0031, sheet + lamp 0.15: screen_adapted CER 0.79, wF1 0.81;
  small-kernel variant CER 0.04, wF1 0.78). The oracle itself has CER 0.18 on sheets and 0.14 on
  terminals. This is a Tesseract layout problem, not an enhancement problem.
* **Residual adapted-method failures (non-sheet CER worse than `none` by > 0.05: 7 of 149 photos,
  better: 58):** in 4 of them (glare_0008/0032/0097 terminal, glare_0061 web_light) the same words
  are recognised but a line is read in a different place (wF1 >= 0.92); in 3 (glare_0067/0087
  doc_light and glare_0157 code_dark, all ceiling tubes over small 15-21 px fonts) there are real
  character errors (`urlsplit` -> `urlsplt`, `sqlite3` -> `sqliteg`). These are a contrast
  problem of the *re-exposed* output, which keeps the page's own (low) black/white ratio: the
  full-range output reads glare_0067 / 0157 / 0097 / 0061 at CER 0.004 / 0.018 / 0.017 / 0.006.
* **Dense glyphs in dark mode** (section 4.5); the 0.4 x pitch fix in turn merges strokes on
  terminal fonts in the full-range output.
* **AI:** gain instead of subtraction on dark pages -> halos, residual haze (glare_0008: none 0.011
  -> ai 0.29; glare_0052, terminal ceiling: 0.38 -> 0.99), section 4.3.
* **Paper methods:** polarity (bg_divide/Sauvola on dark pages, including dark slides: white output
  with ghost strokes, inverted blobs; `glare_qualitative.png`). On light pages `bg_divide` works
  as well as the adapted method for OCR. CLAHE amplifies reflection edges and noise as much as text
  (no significant change vs none, p = 0.47).

### 4.7 Existing data (SmartDoc-QA)
On paper the picture reverses, as the physics predicts: the reflective-page model I = rho L is
*right* there, and the unadapted flat-field division is by far the best method (CER 0.229 ->
0.083, every lighting condition, including the cast-shadow grids of L5: 0.37 -> 0.11). This is
consistent with the light-page result on screens (4.2): for dark-on-light content the division is
already the right operation. The screen-adapted method still helps significantly (0.160,
p = 4e-4) but is clearly worse than the paper method (p = 0.004, q = 0.010), for three identifiable
reasons, each one a screen assumption that is wrong for paper:
1. *Sharp illumination edges are assumed to be additive reflections, multiplicative terms smooth*
   (backlight). A cast shadow is a sharp *multiplicative* term: the dynamic range D (sigma =
   2 x pitch) cannot follow the shadow edge, so text inside a shadow cell is under-normalised and
   comes out grey (`glare_smartdoc_qualitative.png`, L5: CER 0.55 vs 0.02 for bg_divide).
2. *The multiplicative term is assumed achromatic* (a white backlight; colour casts of reflections
   are additive and removed per channel). A warm lamp on paper is a *coloured* multiplicative
   illuminant: with per-channel background envelopes but one luminance D, black text comes out
   blue on a yellowish page (L2/L3), which loses contrast in the grey image Tesseract binarises.
3. *Everything in the frame is screen content.* The red table cloth around the page has no text,
   so its D is filled from the page; it is stretched into a saturated red halo with a dark frame
   around the page, which breaks Tesseract's layout analysis on some photos (D5 L2: CER 1.0).
   `bg_divide` outputs grey and maps the cloth to a flat texture.
The AI model (trained on screens only) is the least robust: no significant gain on average
(0.167 vs 0.229, p = 0.08; 24 better / 26 worse) and worse than none on L1/L2 (0.15 vs 0.09/0.11).
This is the expected trade-off of adapting a method to a domain: the screen-specific assumptions
that win on dark screens cost accuracy on the paper data the original method was designed for.
A practical system would choose the model per input (screen vs paper, e.g. from the detected
bezel in Member A's detector), and on screens could fall back to plain division for light pages.

### 4.8 Clipped-highlight fill on a real photo (Nov 15; variant chosen on train/dev photos, labelled †)
On the blurry real close-up `img_20261031_224210` (`results/real/spot_check.csv`, a light page)
the fill step of `screen_normalize` (step 7: the clipped blob, grown by ~2 smoothing radii, replaced
by the background value) turned a lamp spot into a white disc and erased words that were still
readable: a real phone clips the page white around the spot but not the strokes inside it.
Clipped highlights are rare in the simulator: the saturation mask that `screen_normalize` computes
(with each photo's own line pitch) is non-empty on 5/72 dev, 118/1200 train and 19/180 test photos.

`screen_normalize(fill=...)` now has four variants: `grow` (default = the reported method; every
earlier CSV stays valid, the output is pixel-identical to the previous code on all 19 clipped test
photos), `tight` (only the clipped pixels themselves), `none` (no fill; clipped pixels are still kept
out of the envelope estimates) and `obs` (light pages show the observation against the clipped white
over the grown blob; dark pages unchanged, so `obs` = `grow` there). The variants were compared with
`experiments/glare_fill_tuning.py` on train/dev photos only, with a rule fixed before the first run:
keep `obs` unless it is significantly worse than `grow` (paired Wilcoxon on CER, p < 0.05) or another
variant is significantly better than it. ΔCER below = variant minus `grow`, with better/tie/worse
photo counts and the Wilcoxon p.

| run (train/dev photos) | grow | none | obs | tight | rule picks |
|---|---|---|---|---|---|
| 1. pitch-30 mask, 130 photos (`fill_tuning_pitch30.csv`) | 0.1125 | 0.1117 (-0.0009, 37/72/21, p = 0.015) | 0.1123 (-0.0002, 6/122/2, p = 0.12) | 0.1135 (+0.0009, p = 0.054) | none (none vs obs p = 0.016) |
| 2. method's own mask, 123 photos (`fill_tuning.csv`) | 0.1222 | 0.1214 (-0.0008, 39/50/34, p = 0.089) | 0.1219 (-0.0002, 6/115/2, p = 0.12) | 0.1232 (+0.0010, p = 0.075) | **obs** (none vs obs p = 0.089) |
| run 2, light pages (14) | 0.1631 | 0.1749 | **0.1611** | 0.1852 | |
| run 2, dark pages (109) | 0.1169 | 0.1145 (p = 0.040) | 0.1169 (identical) | 0.1152 | |

Run 1 screened the photos with the saturation mask at a fixed 30 px pitch instead of the method's
own pitch, so 28 of its 130 photos could not change and 21 affected train photos were missed (found
in review). Its `none` advantage is tiny (-0.0009 CER, no word-F1 difference) and comes from dark
pages only; on light pages, the case that motivated the change, `none` is worse. Run 2 (the corrected
screen, same rule) picks **`obs`**. Run 2 was made after one test run of `none`, so `obs` is
labelled **†** (post hoc in timing; its test result did not inform the choice).

Test set (one run each): `screen_adapted_full_fill_none` 0.0621 vs 0.0620 (output differs on the 19
clipped photos, CER on 11: 2 better, 9 worse, p = 0.054, not significant). `screen_adapted_full_fill_obs`
† has exactly the reported CER on all 180 photos (0.0620; the output changes only on glare_0011, the
one light test page with a clipped highlight, and its CER does not). Real photos: on the close-up
CER grow 0.181 / none 0.180 / obs † 0.179 (word-F1 0.550 / 0.548 / 0.553): the erased words are
visible again, but OCR barely moves, and plain division still reads that photo better (0.146): the
remaining gap is elsewhere on the blurry page. The other two real photos are unchanged (0.009, 0.006).
That photo motivated the change, so it is not independent evidence; new real photos are.

### 4.9 Lamp-spot halo on a real photo: flat background closing (Nov 15; chosen on train/dev photos, labelled †)
With the fill fixed (4.8), our output on the real close-up still showed a grey ring around the lamp
spot and darkened, bolder words inside it, while division left a clean page. Cause: the light-mode
background envelope is inflated around a compact, steep highlight. Two steps assume the smooth
reflections of the simulator: the slope limit (`_cone_envelope`, a cone dilation that spreads every
bright structure into a skirt, up to about 15 % above a plain closing next to the spot) and the clip
step, which feeds the clipped blob to the envelopes as white. A wide FLAT closing has neither
problem: a closing never widens a bright structure, and a kernel wider than the shaded rows of a
spreadsheet (which the slope limit was protecting) still bridges them.

`experiments/glare_spot_tuning.py` compared `screen_normalize(contrast='stretch', levels='full',
fill='obs', ...)` variants on 192 train/dev photos (all 72 glare-dev + 120 glare-train, seed 4;
`spot_tuning.csv`; 96 light text pages, 63 dark, 33 sheets). Round 1 (no rule; exploration) switched
the two steps off at the default kernel 1.1 x pitch. Round 2 widened the closing, with a rule fixed
before it ran: among k3 and k6 take the lower mean CER over all 192 photos, provided sheets are not
significantly worse than `obs` (Wilcoxon p < 0.05); otherwise keep `obs`. CER, Δ vs `obs` with
better/worse photo counts and Wilcoxon p:

| variant (train/dev) | all 192 | light text 96 | dark 63 | sheet 33 |
|---|---|---|---|---|
| `obs` (= reported method + fill `obs`) | 0.1019 | 0.0382 | 0.0963 | 0.2980 |
| no slope limit | 0.1709 | 0.0262 (p = 1e-4) | 0.0963 | **0.7347** (7/26, p = 6e-5) |
| no clip step | 0.1006 | 0.0362 | 0.0946 | 0.2996 |
| no slope, no clip | 0.1700 | 0.0252 (p = 1e-4) | 0.0946 | 0.7349 |
| **k3**: flat closing 3 x pitch, no slope, no clip | **0.0806** (-0.0213, 69/52, p = 8e-4) | 0.0253 (p = 0.015) | 0.0946 | 0.2151 (19/12, p = 0.068) |
| k6: flat closing 6 x pitch, no slope, no clip | 0.0863 (-0.0156, p = 0.006) | 0.0368 | 0.0946 | 0.2148 (p = 0.042) |

The rule picks **k3** = `screen_adapted_full_flat`. The kernel only acts on light pages (dark pages
use the opening); the small dark-page change comes from dropping the clip step.

Test set (one run, `screen_adapted_full_flat.csv`), vs the reported `screen_adapted_full`:
all 180 photos CER 0.0576 vs 0.0620 (50 better / 51 worse, p = 0.59, not significant; word-F1
0.921 vs 0.922); light text pages 0.0148 vs 0.0168 (p = 0.45; vs `bg_divide` 0.0212, p = 0.047);
sheets 0.175 vs 0.196 (p = 0.62); dark pages 0.0603 vs 0.0600 (2 better / 9 worse, p = 0.033: a tiny
but significant loss, probably from dropping the clip step: on train/dev the dark pages change
identically with the clip step alone). Against the baselines it keeps the reported
picture (all photos: `bg_divide` 0.370, homomorphic 0.137, both p < 1e-5).

Real photos (`results/real/spot_check.csv`): on the close-up the ring and the bold words are gone
(CER 0.179 -> 0.169, word-F1 0.553 -> 0.553); division still reads it better (0.146), so the rest of
the gap is not the spot (the page is blurry; our full-range stretch draws the blurred strokes
heavier, not verified as the cause). The other two photos: 0.009 -> 0.008 and 0.006 -> 0.004
(division 0.007, 0.005). The variant is labelled **†**: it was designed after the test results were
known and was prompted by that real photo, which is therefore not independent evidence.
`screen_adapted_full` stays the reported, protocol-clean method.

## 5. Recommendation for the combined pipeline
`screenocr.methods.illumination:screen_adapted_full` -- the full-range output of the adapted
method (best Tesseract CER, 0.062; flat over strength; within 0.006 of the clean capture), chosen
before any test image was inspected. The earlier recommendation, the post-hoc
`screen_adapted_full_kd04`, is withdrawn: it was motivated by a test image, its dev advantage
rested on 7 terminal and 5 code_dark pages, and on test it is not better overall (CER 0.065 vs
0.062, p = 0.82) and significantly worse on terminal pages (wF1 0.893 -> 0.850, p = 0.022,
q = 0.044). If an output that looks like a photo is needed (PSNR/SSIM), use `screen_adapted`
(`screen_adapted_kd04` is better on code_dark but post-hoc). With EasyOCR, skip the full-range
stretch (use `homomorphic` or no preprocessing). The method expects a rectified screen image
(any width; scales are tied to the estimated line pitch). On light pages the much cheaper
`bg_divide` (0.15 s vs 0.83 s) is as good for OCR, but it is unusable on dark pages, so it is only
an option behind a polarity test. For real photos use `screen_adapted_full_flat` † (section 4.9;
it supersedes `screen_adapted_full_fill_obs` † of 4.8): test CER 0.058 vs 0.062 (not significant;
dark pages +0.0004), and on our real lamp-spot photo it removes the halo that the slope-limited
envelope left around the spot.

## 6. Limitations
* **The simulator uses exactly the model the adapted method assumes** (additive reflection layer,
  multiplicative backlight, phone AE metering max(p99.5, 3 x mean)); the re-exposure constant was
  kept at the simulator's value (K = 3) although K = 5 was marginally better on train. The plain
  PSNR advantage of `screen_adapted` is therefore partly by construction (see the exposure-invariant
  PSNR), and the OCR gains may be smaller on real photos. The full-range variant (best OCR) does not
  depend on the AE model. No real phone photos of real screens were evaluated for this artifact
  (the capture kit was not used).
* Reflections in real glass have polarisation, double images (front/back surface), moire and
  sharper edges (a lamp in focus); none of this is simulated.
* The reference capture is also free of sensor noise and JPEG, so the oracle is slightly
  optimistic.
* The test set barely exercises the saturation handling: 6 of 36 lamp photos have > 0.1% clipped
  pixels.
* Ablations are on 60 photos (20 dark); most OCR differences between variants are within the noise
  caused by Tesseract's layout analysis (sheet/terminal pages), and per-type ablation tests have
  only 12 photos.
* Two choices were motivated by test images (AI v2, kd04); both are labelled, and the
  protocol-clean versions are reported. The dev set has only 18 dark pages, too few to predict the
  terminal regression of kd04.
* The AI model is small and trained for 17 min on 1200 pairs; a larger model, an OCR-aware loss or
  explicit A/G supervision may close the gap. Its PSNR advantage does not translate into OCR
  accuracy.
* Sauvola was run with the scikit-image defaults (k = 0.2), not the paper's k = 0.5.
* 465 paired tests (with a defined p) are reported; BH q-values control the false discovery rate over all of them,
  but the subsets (per polarity, per type, per theme) were chosen after seeing the data.
* Runtimes were measured on a shared, heavily loaded machine (load average 12-150).

## 7. Audit corrections (this revision)
Fixed:
1. **Light/dark split** (major): polarity is now the ground truth from the reference capture
   (60 dark pages incl. 17 dark slides, not 43); every dark/light number in this file, `tables.md`
   and the dev table was recomputed. Section 4.2 and the key findings were rewritten: on light pages
   the unadapted flat-field matches the adapted method; the adaptation's OCR gains come from dark
   pages. New figure `glare_cer_by_polarity.png`.
2. **AI v2 is post-hoc** (major): disclosed in 1, 2.3, 4.3; v1 is reported as the protocol-clean AI
   number; v2 is not significantly better on test; the mechanism was re-checked on the dev set
   (`ai-fields`, `glare_ai_fields_dev.png`).
3. **kd04 terminal regression** (major): reported in 4.5; the pipeline recommendation is now
   `screen_adapted_full`.
4. Backlight term: per-type ablation tables; -3.3 dB PSNR on backlight photos (p = 0.007).
5. EasyOCR on the clean reference (`oracle_ref__easyocr.csv`, 32 photos): glare costs EasyOCR
   0.013 CER.
6. `screen_srgb` confound: R0_CAP re-measured in the sRGB domain on train captures
   (`R0_CAP_SRGB`), ablation re-run; overall the domain effect vanished (-0.07 dB), what remains is
   -1.6 dB exposure-invariant PSNR on dark pages.
7. Exposure-invariant PSNR (gain/offset fit) for all methods and ablations (`fidelity.csv`); the
   by-construction caveat is now in 4.1 and the key findings.
8. Oracle description: the reference is also noise- and JPEG-free.
9. Multiple comparisons: BH q-values for every test in `tables.md`; nominal results marked.
10. Noise coring: dark-page breakdown (5 dark photos lose 0.14-0.82 CER without it).
11. Sauvola attribution corrected (scikit-image defaults, not the paper's k); runtime wording
    (ai_deglare used 2 threads); R0_CAP and line-pitch accuracy are now computed by
    `run_glare.py calib` on train/dev (the R0_CAP percentiles were misstated and are corrected);
    clipped lamp photos counted with the method's own pitch (6, not 7).
12. Consistency check after the interrupted revision session: the current
    `illumination.py` reproduces the stored per-photo CER and PSNR exactly (5 test photos x 6 main
    methods + 3 `screen_srgb` photos; `experiments/glare_repro_check.py`,
    `logs/glare_repro_check.log`). `run_glare.py report` regenerates `tables.md` unchanged. The
    `screen_mult_only` dark-background statistic is now scripted (`run_glare.py bg-flat`; the
    reference/adapted background std is 4.5/4.2, not 6.5/0.9 as first written). A summary of
    findings (section 0) was added.
Not fixed / not re-run:
* AI v2 cannot be made protocol-clean after the fact; retraining a new version from a dev-only
  diagnosis was not attempted (it would again be chosen after seeing test results).
* Sauvola with the paper's k = 0.5 was not run.
* The re-exposure constant K was not changed to the train-best value 5 (that would change every
  `screen_adapted` number); the exposure-invariant PSNR is reported instead.
* No real phone photos of screens were evaluated.

# Blur: defocus + camera shake (Member B) — notes

> **†** = post hoc: `text_l0_adapted_ocrsel` (the fallback was conceived after the `text_l0_adapted` test run, and it puts Tesseract in the loop). Report it next to the protocol-clean `text_l0_adapted`, never instead of it.

Artifact: the photo of the screen is blurred by an out-of-focus lens (disk PSF) or by hand shake
during the exposure (a random-walk "camera-shake" PSF, not a straight line). Text strokes are
1-3 px wide on a 1920-px page, so a few pixels of blur merge letters and Tesseract fails.
All methods are *enhancement* methods: they receive the photo rectified with the ground-truth
corners (1920 px wide, isolates blur from geometry) and return a same-size image, which is
OCR'd and compared with the clean capture `rec['ref']` (PSNR / SSIM on luminance).

Code: `screenocr/methods/deblur.py` (all methods), `experiments/run_blur.py` (driver: `tune` on the
train split, `eval`, `easy`, `smartdoc`, `report`, `figs`, and after the audit `tune controls`,
`val` (held-out train check) and `gain` (gain-compensated PSNR)), `experiments/blur_val_report.py`
(paired summary of the held-out check), `experiments/train_deblur.py` (network). Weights: `models/deblur_net.pt`. All tables: `results/blur/tables.md` (regenerate with
`run_blur.py report`); per-photo results `results/blur/<method>.csv`; analyses in
`results/blur/analysis/`; train tuning in `results/blur/tuning/`.
Figures: `report/figs/blur_cer_vs_size.png`, `blur_wf1_vs_size.png`, `blur_psnr_vs_size.png`
(metric vs blur size per kind; the PSNR figure has a second, gain-compensated row),
`blur_polarity.png` (attribution: published / tuned control / ablations / adapted, dark vs light
themes), `blur_kernels.png` (true vs estimated kernels), `blur_qualitative.png` (crops; last row =
failure case).

**Summary.** Blur raises the Tesseract CER from 0.04 (sharp) to 0.66 (defocus r = 4.5 px) and 0.76
(shake 17 px); over the 180 test photos the CER of `none` is 0.356.

* *Unadapted classical methods.* Cepstral PSF + Wiener (0.462 at the train-selected balance 1.0;
  0.412 at the earlier balance 0.3) and Pan et al. 2014 as published (0.401) are worse than doing
  nothing. Cepstral PSF + Richardson-Lucy is 0.385 overall, but it is the **best blind method on
  defocus 2.5-4.5 px** (0.169 / 0.215 / 0.387). The cepstrum identifies disks well but classifies
  almost every photo as defocus, so it fails on shake.
* *Adapted L0 method.* `text_l0_adapted` reaches 0.313. It beats the published method
  (-0.088, Holm p < 1e-4) and a **control with only generic re-tuning** (`text_l0_tuned`: 0.374;
  -0.061, Holm p = 3e-4). The gain over `none` is small and not robust: -0.043 (p = 0.026
  uncorrected, 0.18 after Holm). It is **entirely on dark-mode pages** (blurred: 0.445 -> 0.269).
  On the 111 blurred light pages it is exactly at the input level (0.374 vs 0.374), and its
  word-level scores are worse than `none` overall (WER 0.509 -> 0.537, wF1 0.535 -> 0.512).
  Together with its `_ocrsel` variant it is the best blind method on heavy shake (13-17 px).
* *Attribution.* On light pages about two thirds of the adapted-vs-published gain comes from generic
  re-tuning (published 0.461 -> tuned 0.402 -> adapted 0.374). On dark pages the screen-specific
  changes matter: the polarity-aware kernel domain (kernel NCC 0.835 -> 0.921) and the
  background-referenced final prior give 0.417 (tuned) -> 0.269. The published method itself
  already helps dark pages (0.342), so adapted vs published on dark pages is not significant
  (p = 0.16).
* *OCR-confidence fallback.* `text_l0_adapted_ocrsel` gives the best blind Tesseract result:
  0.257 (Holm p < 1e-4 vs none, 56 photos better / 8 worse). It puts Tesseract itself in the
  selection loop, EasyOCR does not confirm the gain (p = 0.11), and on real SmartDoc photos it is
  too conservative.
* *Network.* The small NAFNet (`ai_deblur`, 1.7 M params, under-trained) gives CER 0.305 (Holm
  p = 4e-4) and the best raw PSNR / SSIM of the blind methods. Much of that PSNR edge is learned
  exposure correction on dark pages, not deblurring (see the gain-compensated numbers in 4.6).
* *Non-blind references with the true PSF.* `oracle_wiener` 0.227, `oracle_rl` 0.209, `oracle_l0`
  0.178. None of them is an upper bound: blind cepstral RL beats the Wiener oracle at defocus 4.5
  (16 / 20 photos, p = 0.002), and each oracle has groups where another one is better.
* *Real data (SmartDoc-QA, paper).* The L0 methods give a partial, significant improvement
  (blurred CER 0.83 -> 0.69). The text stays mostly unreadable, and the adapted method leaves
  35 / 60 blurred photos unchanged.
* *Held-out train check (72 stratified photos, 4.9).* The qualitative conclusions hold: adapted
  gains on dark pages only (-0.183 dark, -0.017 light, p = 0.52), `_ocrsel` is the best blind
  configuration (0.272 vs 0.406), cepstral RL is the best blind method on heavy defocus, and the
  screen-specific gain over the tuning control is on dark pages. Three train-selected choices do not
  hold: cepstral balance 1.0, lam_pix 0 of the re-tuned ablation, and the linear-light final step
  (no net effect, polarity-dependent).

**Revision after the independent audit.** The audit found overstated claims and missing controls.
Changes (details in the sections referenced):
1. `oracle_wiener` is no longer called an upper bound. Two stronger non-blind references were
   added (`oracle_rl`, `oracle_l0`, tuned on the same 24 train photos). The claims "the adapted
   method is the best blind method on heavy defocus", "within 0.03 of the oracle" and "heavy defocus
   is an information-loss limit" were removed or corrected (4.2, 5).
2. Light / dark breakdown of every main comparison. WER / wF1 regressions are reported, and
   Holm-corrected p-values are given next to the uncorrected ones (4.3, 4.5).
3. A generic-tuning control `text_l0_tuned` and a re-tuned no-polarity ablation
   `text_l0_adapted_nopol_rt` were added, and the attribution was rewritten (4.5).
4. Gain-compensated PSNR / SSIM (affine intensity fit to the reference) were added. The
   exposure mismatch of the shared reference generation is documented (1, 4.6).
5. The clipped-pixel failures are recounted: 4 code_dark test photos, not 2. Per-theme train
   numbers show that the train data does reproduce the problem on code_dark (3.2, 5).
6. The composition of the 24-photo tuning subset is disclosed, and the frozen choices were
   checked on a stratified 72-photo held-out train subset (1, 4.9).
7. "Sharp-input gate" is renamed "mild-blur gate", and its firing rate is given per level (3.4).
8. The light-page kernel-domain premise is corrected, and the symmetric domain was tried on train
   as future work (3.1, 4.9).
9. Other wording fixes: AI sharp-page damage (4.4), cepstral grid edge (2), ocrsel run order and
   engine-in-the-loop (1, 3.5), SmartDoc claim (4.8). The kernel memo key is now versioned by a hash
   of the kernel-stage source (7).

## 1. Data and protocol

* **Test (final numbers only):** `data/synth/test/blur`, 180 photos, 20 per group: no added blur
  (level 0), defocus radius 1.5 / 2.5 / 3.5 / 4.5 px, camera-shake length 5 / 9 / 13 / 17 px.
  There are 7 themes: 51 dark-mode photos (`code_dark` 24, `terminal` 27; 49 of them blurred) and
  129 light-theme photos (slides are mixed and are counted as "light" here).
  Every photo also has the lens PSF (Gaussian sigma 0.5-0.9 px), Poisson-Gaussian noise, ISP
  sharpening and JPEG 85-95. The reference `rec['ref']` is the same capture with the defocus/shake
  PSF, the noise and JPEG switched off (it keeps the lens PSF and the sharpening).
* **Train / tuning:** `data/synth/train/blur` (1200 photos: defocus r 1-5, shake 3-19 px, Gaussian
  sigma 0.8-2.5; no sharp photos). Ids with index % 20 == 0 are the network's validation split.
  Hyper-parameters were chosen on the first 24 of the remaining train ids (60 for the cepstral
  calibration).
  **This tuning subset is unrepresentative of the test set.** It has 17 shake, 4 Gaussian and 3
  defocus photos, and the defocus radii are 1.49 / 1.64 / 2.07 px, so none is >= 2.5. Its 5
  dark-mode pages are all `terminal`; there is no `code_dark` page. The test set is 44 % defocus
  (80 / 180, 60 of them with r >= 2.5) and has 24 `code_dark` photos. The dark-mode evidence of the
  original tuning therefore rests on 5 photos.
  After the audit, the frozen choices were re-checked on a **stratified held-out train subset of 72
  photos** (`run_blur.py val`; section 4.9). It has defocus and shake in 3 size bins x {dark, light}
  x 5 photos, plus 12 Gaussian photos; 36 are dark, of which 21 are `code_dark`. It is disjoint
  from every id used before and was used only to check, not to change, the frozen configuration.
* **Order of runs (honest account).** All constants of `text_l0_adapted` were frozen before its
  test run. The OCR-confidence fallback (`_ocrsel`) was conceived after that test run, validated on
  the same 24 train photos (`tuning/l0_adapted_vs_ocrsel.csv`, 10 min after the adapted test CSV)
  and then run on test. It has no free parameter, so the risk of test-set tuning is low. But its
  *idea* came after seeing that the adapted method hurts mild blur.
  The post-audit methods (`text_l0_tuned`, `text_l0_adapted_nopol_rt`, `oracle_rl`, `oracle_l0`)
  and the extended cepstral balance grid were tuned on the same 24 train photos, then each was run
  on test exactly once. Nothing was tuned on the test set. The only test-dependent choice is which
  photo illustrates a failure in the qualitative figure.
* **Existing dataset:** SmartDoc-QA (Samsung Galaxy S4, paper documents): the 70 frontal
  single-distortion photos of our subset, lighting L2: 10 documents x {sharp, motion blur Mb1/Mb2,
  out-of-focus Ob1-Ob4}. No clean reference, so only OCR is scored. Photos are rotated upright and
  resized to the canonical 1920-px width before any method (same for `none`).
* **Metrics:** Tesseract 5 LSTM (`--psm 3`) CER / WER / order-free word F1 on all photos; EasyOCR on
  a stratified 32-photo subset (4 per blurred kind/size); PSNR / SSIM vs `ref` (luminance).
  Paired statistics: Wilcoxon signed-rank on per-photo differences. **p-values are uncorrected
  unless marked "Holm"**. The Holm-Bonferroni correction is applied per metric within two
  families: all methods vs `none` (13 tests), and the 15 method-vs-method comparisons of 4.3.
* **PSNR caveat, and an issue in the shared data generation.** `datasets.make_sample` renders the
  reference by re-running the simulator with blur, noise and JPEG disabled. The simulated auto
  exposure (`simulate.py`, meter = max(99.5th luminance percentile, 3 x mean)) is evaluated *after*
  the blur, so a blurred photo and its reference are metered on different images. On dark-mode
  pages blur lowers the bright-text highlights the meter uses, and the blurred photo is exposed
  brighter than its reference. On 5 blurred dark test photos the mean grey is 73-105 for the input
  vs 47-86 for the reference. Sharp dark-mode photos have PSNR 37-38 dB, blurred ones 21-22 dB,
  mostly because of this gain change. A method can gain PSNR by darkening dark pages, which the
  network learned (4.6) because its training target has the same mismatch.
  We report a **gain-compensated PSNR / SSIM** (each output is mapped by the least-squares affine
  intensity fit a*x + b to the reference before scoring) next to the raw values.
  The proper fix is for the reference to reuse the blurred photo's AE gain (`meta['gain']`). That
  requires regenerating blur/glare/combo train and test data for the whole team, so it was **not
  changed**; it is flagged here for the team. OCR is the primary criterion, and all tuning used the
  train CER.
* **PSF in rectified space (oracles):** `rec['psf']` is the camera-space PSF (lens + blur). The
  rectified image is a homography of the photo, so the PSF is mapped with the local Jacobian of the
  GT rectification at the screen centre (`rect_jacobian`, `warp_psf`; scale 0.92-1.07 and a few
  degrees of rotation for these frontal captures). Check on train: re-blurring the reference with
  the warped PSF predicts the input better than the unwarped, flipped or transposed PSF (e.g.
  43.4 vs 43.1 / 36.7 / 37.4 dB on train photo 0000).

## 2. Methods

| name | category | what it is |
|---|---|---|
| `none` | baseline | OCR of the rectified photo |
| `unsharp` | baseline (conventional) | unsharp masking of the luminance (sigma 1, amount 0.3, tuned) |
| `blind_cep_wiener` | conventional, **unadapted** | cepstral blur identification (disk radius from the cepstral ring, or a linear-motion length/angle from a directional cepstral dip) + `skimage.restoration.wiener` (balance 1.0) |
| `blind_cep_rl` | conventional, **unadapted** | same PSF + `skimage.restoration.richardson_lucy` (20 iterations) |
| `text_l0` | conventional, **unadapted** | Pan, Hu, Su, Yang, *Deblurring text images via L0-regularized intensity and gradient prior*, CVPR 2014, as published (own NumPy re-implementation of the authors' MATLAB code, published parameters) |
| `text_l0_tuned` | **control** (not an adaptation) | `text_l0` with only generic changes: its two final-step weights re-tuned on the same 24 train photos (lam_tv 1e-3 -> 3e-3, lam_l0 5e-4 kept) + the same mild-blur gate (2.5 px) |
| `text_l0_adapted` | conventional, **adapted to screens** | the same algorithm with the changes of section 3 |
| `text_l0_adapted_nopol` | adapted (ablation) | `text_l0_adapted` without the polarity handling (kernel stage in raw sRGB, final prior not background-referenced), weights of `text_l0_adapted` |
| `text_l0_adapted_nopol_rt` | adapted (ablation, re-tuned) | the same, with the final intensity weight re-tuned on the 24 train photos for that domain (lam_pix 1e-2 -> 0) |
| `text_l0_adapted_ocrsel †` | adapted, **post hoc** | `text_l0_adapted` + blind fallback: keep the input when Tesseract's mean word confidence is higher on it |
| `ai_deblur` | AI | NAFNet-style residual U-Net (1.72 M params) trained on train/blur |
| `oracle_wiener` | non-blind reference | Wiener (Laplacian-regularised) deconvolution with the TRUE PSF, linear light, one global NSR 0.1 tuned on train (**not an upper bound**) |
| `oracle_rl` | non-blind reference | Richardson-Lucy with the TRUE PSF, linear light, 40 iterations (tuned on train) |
| `oracle_l0` | non-blind reference | the final L0 step of `text_l0_adapted` with the TRUE PSF instead of the blind kernel, no gate |

All deconvolutions act on the luminance; the luminance change is added back to the RGB channels.

**Unadapted classical blind deconvolution (`blind_cep_*`).**
- PSF identification: a Welch log power spectrum (256-px Hann tiles), whose real cepstrum is
  resampled in polar coordinates. The radial-mean minimum gives the defocus ring (radius = 0.5 x
  ring radius; the train calibration gave 0.49). A directional minimum gives a linear-motion PSF.
- The motion/defocus decision is **in practice "always disk"**. On train it is right 48 % of the
  time, vs 47 % for a rule that never says motion (`tuning/cep_grid.csv`); on test it classified
  1 of the 80 shaken photos as motion. The camera-shake PSF is a curved random walk whose spectrum
  has no regular zero lines.
- The Wiener balance grid of the first tuning (0.02 / 0.1 / 0.3: train CER 0.661 / 0.607 / 0.595)
  ended at its edge. After the audit it was extended to 1 and 3 (0.571 / 0.615;
  `tuning/cep_wiener_ocr3.csv`), and the official setting became 1.0.
- That train-selected change **did not transfer**: the test CER rose from 0.412 (balance 0.3,
  kept in `analysis/blind_cep_wiener_balance0.3.csv`) to 0.462 (balance 1.0). Stronger
  regularisation helps the shake photos that dominate the 24-photo tuning subset, but it hurts
  defocus, where the cepstral PSF is accurate. The held-out train check confirms that the choice was
  a selection error of the 24 photos: there, too, 1.0 is worse than 0.3 (+0.060 CER, p = 7e-6;
  4.9). The protocol value (1.0) is kept as the official row (the test was not re-run for a
  third time), and the conclusion holds for both values: this family is worse than doing nothing.

**Pan et al. 2014 (`text_l0`).**
- Kernel estimation runs coarse to fine (pyramid ratio 1/sqrt 2, kernel 27 px, 5 alternations
  per level) with half-quadratic splitting.
- The latent image minimises ||k*x - y||^2 + lam_p ||x||_0 + lam_g ||grad x||_0 (closed-form hard
  thresholds + FFT solve).
- The kernel is estimated on salient gradients by conjugate gradients with FFT operators, then
  thresholded, pruned of small blobs and re-centred; the published weights decay by 1/1.1 per
  iteration.
- The final non-blind step is as published: TV deconvolution minus the bilateral-filtered
  difference to the L0-gradient deconvolution ("ringing removal").
- For speed the kernel is estimated on the 512x512 crop with the highest edge density; the full
  image is only used in the final step.

**Generic-tuning control (`text_l0_tuned`).**
- Purpose: the adapted method's final-step weights and gate were tuned on train, while `text_l0`
  uses the published constants. So "adapted vs published" mixes generic re-tuning with the
  screen-specific changes.
- The control keeps everything published (sRGB domain, kernel stage, TV + L0 ringing-removal final
  step). It gets the same tuning budget on the same 24 photos: a 4 x 5 grid of (lam_tv, lam_l0)
  (`tuning/l0_final_pantuned*.csv`). The optimum is interior: lam_tv 3e-3, lam_l0 5e-4, train CER
  0.395 -> 0.366.
- It also gets the same 2.5-px mild-blur gate (0.367 on train). Its kernel stage is identical to
  `text_l0`.

**Network (`ai_deblur`).**
- Architecture: NAFNet blocks (LayerNorm, depthwise conv, SimpleGate, simplified channel
  attention) in a 3-level U-Net, run at half resolution behind a lossless pixel-unshuffle stem,
  with a global residual to the blurred RGB input.
- Training (`experiments/train_deblur.py`): input `datasets.oracle_rectified(rec)` of the 1140
  train photos, target `rec['ref']` (note: with the exposure mismatch of section 1). Each step uses
  6 random 256x256 crops per photo (5 text-rich + 1 random) with flips, an L1 + 0.5 x gradient-L1
  loss, AdamW and a cosine schedule, for 18 min wall clock on MPS.
- Validation: 60 train photos held out; crop PSNR 23.79 dB -> 25.99 dB.
- The network is under-trained. The machine was saturated by other jobs, so only 1168 iterations
  fit in the budget (batch 8, ~1.4 epochs of crops).
- Inference: 256-px tiles (the training crop size, so the channel-attention statistics match) with
  48-px linear blending. It takes 1.4 s / page on MPS (used for the test run, single process) and
  20-70 s on 2 CPU threads of the shared machine.

**Non-blind references (`oracle_*`).**
- All three use the true PSF warped to rectified space (section 1). They show what a correct PSF
  is worth *to that estimator*. They are **not upper bounds**: each has a global regularisation
  tuned over all blur kinds, and they beat each other on different groups (4.2).
- `oracle_wiener` (linear light, Laplacian regulariser): NSR 3e-3 / 1e-2 / 3e-2 / 0.1 / 0.3 ->
  train CER 0.416 / 0.254 / 0.203 / 0.191 / 0.347 (0.1 chosen). The optimum is very strong
  regularisation: the photo noise (amplified by the ISP sharpening and JPEG) limits *linear*
  deconvolution.
- `oracle_rl`: 10 / 20 / 40 / 80 iterations in linear light -> 0.197 / 0.167 / 0.166 / 0.309
  (sRGB: 0.243 / 0.222 / 0.177). 40 iterations in linear light chosen.
- `oracle_l0`: the adapted final step with the true PSF, weights {3e-3, 1e-2}^2 -> the adapted
  weights (1e-2, 1e-2) were best (0.162).

## 3. What was modified for screens (`text_l0` -> `text_l0_adapted`) and why

Each change was kept only if it helped on the 24 train tuning photos (train CER of `none` 0.375;
see section 1 for how unrepresentative they are, and 4.9 for the held-out check).

1. **Polarity-aware kernel estimation.**
   - Assumption: Pan's intensity prior ||x||_0 assumes that the sparse tone of the page is at
     intensity ~0 (black text on white paper in their data).
   - On our photographed screens this does not hold for either polarity in raw sRGB:
     - Light pages: the white page is average-metered to mid-grey (~0.53-0.57 sRGB), and the
       0.5th luminance percentile (the darkest text) is 0.18-0.41. *Neither* tone is near 0, so the
       published intensity prior is almost inactive there.
     - Dark-mode pages: the background is the low tone, but it is raised above 0 by the LCD black
       level and the exposure.
   - The adaptation estimates the background level (histogram mode) and the polarity (which side
     of the background holds more "ink") blindly. Dark-mode pages are processed in **linear light
     with the background subtracted**, so the background is exactly the sparse zero tone.
   - Light pages keep the published raw-sRGB domain. The symmetric treatment (bg - y) was not
     tried before the test runs. It was tried on held-out train photos after the audit, as future
     work, and made the light-page kernels worse (NCC 0.817 -> 0.656, or 0.767 with contrast
     normalisation; 4.9).
   - Kernel accuracy on 30 train photos (NCC to the true PSF): dark mode 0.79 -> 0.96, light
     pages unchanged (0.81); linear light without background referencing was worse for light
     pages (0.76).
   - On test: dark mode 0.835 -> 0.921. On light pages the kernel stage is the published one, and
     the means agree (0.785 / 0.785).
2. **Clipped pixels.**
   - Pixels with a channel >= 250 or luminance <= 2 (dilated 2 px) violate the linear blur model.
     They get zero weight in the kernel data term and are imputed with the model prediction
     (max(k*x, y) for highlights) inside the HQS iterations.
   - Only bright text on dark pages clips in this data.
   - Its effect was not separately tuned: it was part of the kernel stage from the start.
   - In hindsight it is a **high-variance trade-off**: it fixes some heavy-shake dark pages and
     destroys some mildly blurred `code_dark` pages (section 5, failure 2).
3. **Final non-blind step suited to rendered glyphs.**
   - Rendered text is two-tone and piecewise-constant, so the final step uses the L0 intensity
     + L0 gradient prior instead of the published TV + L0 ringing removal.
   - Unlike the published code, the intensity prior is applied in a **background-referenced,
     contrast-normalised domain for both polarities**: x' = s (x - bg) / c, with s = +1 for dark
     mode, -1 for light mode, and c the text contrast. The background is then the exact zero of
     the prior for every page.
   - Deconvolution is done in **linear light**.
   - Train CER with the same (adapted) kernels:

     | final step | train CER |
     |---|---|
     | published final | 0.359 |
     | L0 gradient only | 0.289 |
     | + intensity prior 3e-3 | 0.277 |
     | + intensity prior 1e-2 | **0.254** |
     | + intensity prior 3e-2 | 0.301 |
     | same in sRGB instead of linear light | 0.322 |
     | TV in the same normalised domain | 0.277 |

     Chosen: lam_grad = 1e-2, lam_pix = 1e-2.
   - Part of this gain is generic (re-tuning a published weight would also help); the
     `text_l0_tuned` control quantifies that (4.5).
   - Held-out train check (4.9): the intensity weight 1e-2 and the L0 final step (vs the published
     final step, on light pages) are confirmed. The linear-light advantage of the 24 photos is
     **not**: on the 72 held-out photos linear vs sRGB is a tie (+0.002), better on light pages
     (-0.028) and worse on dark pages (+0.032).
4. **Mild-blur gate** (called "sharp-input gate" before the audit).
   - Rule: if the radius of gyration of the estimated kernel is < 2.5 px, the input is returned
     unchanged.
   - The threshold is not a sharp/blurred separator. The true radius is 1.1 px for sharp photos,
     but 2.07 px at defocus 2.5 and 1.80 px at shake 5, so even a *perfect* kernel would be gated
     there. It is in effect a "do not deconvolve mild blur" rule.
   - On test it fires on 80 % of the sharp photos, 40 / 55 / 30 / 5 % of defocus 1.5-4.5 and
     60 / 10 / 15 / 0 % of shake 5-17.
   - Its threshold **could not be validated on train**: the train set has no sharp photos, and on
     the 24 tuning photos the gate slightly raised the CER (0.254 -> 0.258). On the 72 held-out
     train photos it is neutral (-0.006, p = 0.61): it helps dark pages (8 better / 0 worse) and
     slightly hurts light pages (4 / 9).
   - It costs something on dark pages: on the 9 gated blurred dark test photos the published
     method reached 0.138, while the adapted method kept the input (0.249).
5. **Blind OCR-confidence fallback (`_ocrsel` variant).**
   - The variant runs Tesseract (`image_to_data`) on the input and on the deblurred page, and keeps
     the one with the higher length-weighted mean word confidence.
   - No ground truth is used, but **the evaluation engine is in the selection loop**. It is
     therefore a Tesseract-specific post-processing step, checked with EasyOCR below.
   - Train (same 24 photos, after the adapted test run, see section 1): CER 0.258 -> 0.229.
   - Cost: two extra Tesseract passes.

Also tried during development (train only, not kept): estimating the kernel on a second disjoint
crop and keeping the more compact kernel when the two disagree. In `tuning/kernel_consistency.csv`
the mean NCC is unchanged (0.844 -> 0.843), at twice the cost.

## 4. Results (test set, 180 photos)

Full tables (WER per group, SSIM, runtime per group, per-theme CER, every paired test with Holm
p-values): `results/blur/tables.md`, `analysis/paired_tests.csv`, `analysis/paired_by_polarity.csv`.

### 4.1 Overall (Tesseract; PSNR / SSIM vs the clean capture)

| method | category | CER | WER | wF1 | PSNR | SSIM | CER, blurred 160 | time / page |
|---|---|---|---|---|---|---|---|---|
| none | baseline | 0.356 | 0.509 | 0.535 | 30.36 | 0.848 | 0.396 | - |
| unsharp | baseline | 0.358 | 0.514 | 0.539 | 29.97 | 0.815 | 0.395 | 0.02 s |
| blind_cep_wiener (balance 1.0) | conventional (unadapted) | 0.462 | 0.673 | 0.361 | 29.02 | 0.894 | 0.494 | 0.2-1 s* |
| (blind_cep_wiener, balance 0.3, pre-audit run) | | 0.412 | 0.610 | 0.423 | 29.33 | 0.881 | 0.439 | 1.0 s |
| blind_cep_rl | conventional (unadapted) | 0.385 | 0.564 | 0.476 | 27.83 | 0.785 | 0.406 | 3.8 s |
| text_l0 (published) | conventional (unadapted) | 0.401 | 0.623 | 0.427 | 24.61 | 0.720 | 0.425 | 11.0 s |
| text_l0_tuned | control (generic tuning) | 0.374 | 0.583 | 0.460 | 27.38 | 0.859 | 0.407 | ~11 s* |
| text_l0_adapted | adapted | 0.313 | 0.537 | 0.512 | 28.13 | 0.896 | 0.342 | 7.9 s |
| text_l0_adapted_nopol | adapted (ablation) | 0.386 | 0.589 | 0.458 | 26.16 | 0.814 | 0.414 | ~8 s* |
| text_l0_adapted_nopol_rt | adapted (ablation, re-tuned) | 0.401 | 0.616 | 0.431 | 26.90 | 0.875 | 0.432 | ~8 s* |
| **text_l0_adapted_ocrsel †** | adapted, **post hoc** | **0.257** | **0.449** | **0.600** | 30.62 | 0.891 | **0.284** | ~7 s* |
| ai_deblur | AI | 0.305 | 0.489 | 0.558 | **31.55** | **0.919** | 0.336 | 1.4 s (MPS) |
| oracle_wiener | non-blind (true PSF) | 0.227 | 0.393 | 0.660 | 31.79 | 0.899 | 0.248 | 0.2 s |
| oracle_rl | non-blind (true PSF) | 0.209 | 0.351 | 0.743 | 29.26 | 0.718 | 0.221 | 5.0 s |
| oracle_l0 | non-blind (true PSF) | 0.178 | 0.358 | 0.709 | 29.95 | 0.949 | 0.183 | 1.4 s |

Timing notes:
- time = `method_time` minus the 0.33 s of the oracle rectification that every row includes;
  single-threaded CPU except `ai_deblur`; the machine was shared with other jobs.
- \* The CSV time of these rows is lower than their real cost. Their kernel stage was served from
  the evaluation memo (identical crop data -> identical kernel). The post-audit cepstral run
  happened on a nearly idle machine: 0.2 s per page there, vs 1.0 s under the earlier load. Real
  costs are given in 4.10.

Bold = best blind method.

### 4.2 CER per blur kind / size (20 photos each)

| method | sharp | defocus 1.5 | 2.5 | 3.5 | 4.5 | shake 5 | 9 | 13 | 17 |
|---|---|---|---|---|---|---|---|---|---|
| none | 0.039 | 0.098 | 0.270 | 0.339 | 0.658 | 0.073 | 0.296 | 0.675 | 0.755 |
| unsharp | 0.063 | 0.137 | 0.255 | 0.307 | 0.688 | 0.122 | 0.268 | 0.618 | 0.769 |
| blind_cep_wiener (1.0) | 0.206 | 0.227 | 0.447 | 0.373 | 0.595 | 0.207 | 0.599 | 0.679 | 0.824 |
| blind_cep_rl | 0.216 | 0.103 | **0.169** | **0.215** | **0.387** | 0.280 | 0.593 | 0.687 | 0.815 |
| text_l0 | 0.213 | 0.198 | 0.271 | 0.358 | 0.646 | 0.259 | 0.366 | 0.623 | 0.676 |
| text_l0_tuned | 0.114 | 0.191 | 0.333 | 0.340 | 0.623 | 0.215 | 0.338 | 0.580 | 0.633 |
| text_l0_adapted | 0.085 | 0.237 | 0.282 | 0.270 | 0.443 | 0.214 | 0.362 | 0.488 | 0.439 |
| text_l0_adapted_nopol | 0.161 | 0.197 | 0.317 | 0.366 | 0.619 | 0.267 | 0.375 | 0.584 | 0.587 |
| text_l0_adapted_nopol_rt | 0.154 | 0.259 | 0.316 | 0.389 | 0.663 | 0.236 | 0.408 | 0.607 | 0.580 |
| text_l0_adapted_ocrsel † | **0.039** | 0.103 | 0.235 | 0.244 | 0.455 | 0.073 | **0.246** | **0.480** | **0.435** |
| ai_deblur | 0.053 | **0.075** | 0.204 | 0.261 | 0.593 | **0.047** | 0.286 | 0.572 | 0.653 |
| oracle_wiener | 0.058 | 0.078 | 0.158 | 0.258 | 0.468 | 0.075 | 0.171 | 0.459 | 0.319 |
| oracle_rl | 0.109 | 0.198 | 0.161 | 0.146 | 0.323 | 0.225 | 0.159 | 0.259 | 0.299 |
| oracle_l0 | 0.140 | 0.064 | 0.186 | 0.210 | 0.348 | 0.046 | 0.101 | 0.225 | 0.284 |

Bold = best *blind* method per group.

Best blind method per group:
- Defocus 2.5-4.5 px: **cepstral RL**. Against the adapted method, per-group Wilcoxon p = 0.04 /
  0.03 / 0.21 (15 / 15 / 12 photos better).
- Heavy shake (13-17 px): the adapted L0 methods. Against `none`, shake 17 is 0.755 -> 0.439.
- Mild blur: the network.

The non-blind references disagree with each other:
- `oracle_rl` is best at defocus 3.5-4.5.
- `oracle_l0` is best at mild defocus and on shake.
- `oracle_wiener` is the safest on sharp pages.
- Blind cepstral RL beats `oracle_wiener` at defocus 3.5 (13 / 20 photos better, p = 0.02) and
  4.5 (16 / 20, p = 0.002).

The best non-blind reference reaches CER 0.32 at defocus 4.5 px, vs 0.04 on sharp pages. Heavy
defocus therefore stays hard even with the true PSF, but these references are not optimal
estimators, so this is not shown to be an information limit.

Raw PSNR per group (dB):
- none: 39.1 (sharp) / 35.2, 29.2, 26.3, 25.1 (defocus) / 34.0, 29.9, 27.0, 27.6 (shake)
- ai_deblur: 34.3 / 36.4, 31.9, 29.2, 27.8 / 35.3, 31.8, 28.5, 28.8
- text_l0_adapted: 35.8 / 27.1, 26.2, 26.8, 26.2 / 29.4, 27.0, 26.9, 27.8

Gain-compensated PSNR: section 4.6 and the second row of `blur_psnr_vs_size.png`.

### 4.3 Paired statistics (Wilcoxon signed-rank, 180 photos; better / worse = photos)

"p" is uncorrected; "Holm" is Holm-corrected within its family (13 tests vs `none`, 15 pairwise
tests), per metric.

| comparison | CER diff | p | Holm | better / worse | WER diff | wF1 diff | wF1 Holm |
|---|---|---|---|---|---|---|---|
| unsharp vs none | +0.003 | 0.61 | 1.0 | 71 / 75 | +0.004 | +0.004 | 1.0 |
| blind_cep_wiener vs none | +0.106 | <1e-4 | <1e-4 | 48 / 123 | +0.164 | -0.174 | <1e-4 |
| blind_cep_rl vs none | +0.029 | 0.76 | 1.0 | 93 / 81 | +0.055 | -0.059 | 0.64 |
| text_l0 (published) vs none | +0.045 | 0.046 | 0.27 | 72 / 100 | +0.114 | -0.108 | 1e-4 |
| text_l0_tuned vs none | +0.018 | 0.98 | 1.0 | 54 / 49 | +0.074 | -0.075 | 0.02 |
| text_l0_adapted vs none | **-0.043** | **0.026** | **0.18** | 68 / 51 | **+0.027** | **-0.023** | 1.0 |
| text_l0_adapted_nopol vs none | +0.030 | 0.32 | 1.0 | 48 / 57 | +0.080 | -0.077 | 0.005 |
| text_l0_adapted_nopol_rt vs none | +0.045 | 0.056 | 0.28 | 46 / 58 | +0.107 | -0.103 | <1e-4 |
| text_l0_adapted_ocrsel † vs none | -0.099 | <1e-4 | <1e-4 | 56 / 8 | -0.060 | +0.065 | <1e-4 |
| ai_deblur vs none | -0.051 | 1e-4 | 4e-4 | 96 / 66 | -0.020 | +0.023 | 0.02 |
| oracle_wiener / _rl / _l0 vs none | -0.129 / -0.147 / -0.178 | <1e-4 | <1e-4 | 126/39, 122/51, 124/45 | -0.12 / -0.16 / -0.15 | +0.13 / +0.21 / +0.17 | <1e-4 |
| **adapted vs published (text_l0)** | -0.088 | <1e-4 | <1e-4 | 118 / 58 | -0.087 | +0.085 | <1e-4 |
| **text_l0_tuned vs published** (generic tuning) | -0.027 | 0.010 | 0.040 | 100 / 70 | -0.040 | +0.033 | 0.002 |
| **adapted vs text_l0_tuned** (screen-specific) | -0.061 | <1e-4 | 3e-4 | 79 / 47 | -0.047 | +0.052 | 0.003 |
| adapted vs no-polarity ablation | -0.073 | <1e-4 | <1e-4 | 98 / 24 | -0.052 | +0.054 | <1e-4 |
| adapted vs re-tuned no-polarity ablation | -0.088 | <1e-4 | <1e-4 | 106 / 20 | -0.079 | +0.080 | <1e-4 |
| re-tuned no-polarity ablation vs text_l0_tuned | +0.027 | 0.014 | 0.042 | 45 / 66 | +0.033 | -0.028 | 0.013 |
| ocrsel vs adapted | -0.057 | 1e-4 | 5e-4 | 43 / 12 | -0.087 | +0.088 | <1e-4 |
| ai_deblur vs adapted | -0.008 | 0.64 | 0.64 | 79 / 88 | -0.048 | +0.046 | 0.15 |
| ai_deblur vs ocrsel | +0.048 | 0.001 | 0.006 | 62 / 103 | +0.040 | -0.042 | 0.006 |
| blind_cep_wiener vs blind_cep_rl | +0.077 | <1e-4 | 1e-4 | 63 / 115 | +0.109 | -0.115 | <1e-4 |
| oracle_rl vs oracle_wiener | -0.018 | 0.056 | 0.11 | 94 / 76 | -0.042 | +0.083 | <1e-4 |
| oracle_l0 vs oracle_wiener | -0.049 | 0.007 | 0.037 | 94 / 72 | -0.035 | +0.048 | 0.001 |

Notable:
- After the Holm correction, the overall CER gain of `text_l0_adapted` over `none` and the CER
  losses of the published Pan method and the cepstral RL method vs `none` are **not
  significant**.
- `text_l0_adapted` is *worse* than `none` on WER (+0.027) and wF1 (-0.023). Neither is
  significant, but there is no word-level gain at all.
- The significant blind gains over `none` are `_ocrsel` and `ai_deblur`.

### 4.4 Sharp inputs (level 0, 20 photos): do the methods damage them?

| method | CER (none 0.039) | photos worse by > 0.01 CER | PSNR (none 39.1 dB) |
|---|---|---|---|
| unsharp | 0.063 | 4 | 36.8 |
| blind_cep_wiener / _rl | 0.206 / 0.216 | 11 / 12 | 33.0 / 27.2 |
| text_l0 (published) | 0.213 | 16 | 21.8 |
| text_l0_tuned | 0.114 | 7 | 32.3 |
| text_l0_adapted | 0.085 | 3 | 35.8 |
| text_l0_adapted_nopol / _rt | 0.161 / 0.154 | 9 / 8 | 29.5 / 31.0 |
| text_l0_adapted_ocrsel † | 0.039 | 0 | 39.1 |
| ai_deblur | 0.053 | 7 | 34.3 |
| oracle_wiener / _rl / _l0 | 0.058 / 0.109 / 0.140 | 2 / 9 / 9 | 37.5 / 28.6 / 29.9 |

- **Unadapted blind methods** do real damage to sharp pages: they always deconvolve, with an
  over-estimated kernel.
- **Adapted method.** The gate returns 16 of the 20 sharp photos unchanged. The other 4 get kernels
  with radius 2.5-5 px; 3 of them lose characters. The worst is `blur_0018` (sheet, 0.010 ->
  0.832); `text_l0_tuned` fails on the same photo (0.875).
- **`_ocrsel` variant** keeps all 20.
- **Network.** It is not harmless on sharp pages: 7 photos get worse.
  - It nearly destroys `blur_0171` (terminal, 0.001 -> 0.261) and degrades `blur_0117` (sheet,
    0.188 -> 0.343) and `blur_0045` (code_dark, 0.099 -> 0.155).
  - On the two sharp dark-mode pages its mean CER goes 0.05 -> 0.21.
  - It lowers the sharp-page PSNR by 4.8 dB. It was trained only on blurred inputs.
- **Non-blind references.** `oracle_rl` and `oracle_l0` also deconvolve the lens PSF of sharp
  photos, which over-sharpens them.

### 4.5 Attribution: polarity, generic tuning and ablations

CER on the 160 blurred photos by theme polarity (`blur_polarity.png`):

| method | dark mode (code_dark, terminal; 49) | light / other themes (111) |
|---|---|---|
| none | 0.445 | 0.374 |
| text_l0 (published) | 0.342 | 0.461 |
| text_l0_tuned (generic tuning control) | 0.417 | 0.402 |
| text_l0_adapted_nopol | 0.416 | 0.413 |
| text_l0_adapted_nopol_rt | 0.437 | 0.430 |
| text_l0_adapted | **0.269** | 0.374 |
| text_l0_adapted_ocrsel † | 0.218 | 0.313 |
| ai_deblur | 0.330 | 0.339 |
| oracle_wiener / _rl / _l0 | 0.301 / 0.157 / 0.207 | 0.225 / 0.250 / 0.172 |

Paired tests by polarity (blurred photos, uncorrected p; `analysis/paired_by_polarity.csv`):

| comparison | dark: CER diff (p) | light: CER diff (p) | light: WER diff (p) | light: wF1 diff (p) |
|---|---|---|---|---|
| adapted vs none | -0.176 (0.003) | **+0.000 (0.49)**, 40 better / 35 worse | **+0.068 (0.03)** | -0.061 (0.12) |
| published vs none | -0.103 (0.047) | +0.087 (0.009) | +0.137 (<1e-4) | -0.126 (1e-4) |
| tuned vs none | -0.028 (0.39) | +0.029 (0.95) | +0.087 (0.03) | -0.089 (0.045) |
| tuned vs published | +0.075 (0.03) | -0.059 (2e-4) | -0.049 (8e-4) | +0.036 (2e-4) |
| adapted vs published | -0.073 (0.16) | -0.087 (1e-4) | -0.069 (9e-4) | +0.065 (<1e-4) |
| adapted vs tuned | -0.148 (0.005) | -0.028 (0.014) | -0.020 (0.42) | +0.028 (0.13) |
| adapted vs re-tuned no-polarity | -0.168 (<1e-4) | -0.056 (<1e-4) | -0.048 (<1e-4) | +0.052 (<1e-4) |
| ocrsel vs none | -0.227 (<1e-4) | -0.061 (<1e-4) | -0.029 (<1e-4) | +0.035 (<1e-4) |
| ai_deblur vs none | -0.115 (1e-4) | -0.035 (0.003) | -0.014 (0.29) | +0.018 (0.02) |

Kernel accuracy on the blurred test photos (`analysis/kernel_accuracy.csv`; NCC with the true
rectified PSF, max over shifts; `blur_kernels.png`):

| kernel estimate | dark mode mean / median | other themes mean / median | defocus | shake |
|---|---|---|---|---|
| cepstral (parametric) | 0.851 / 0.961 | 0.789 / 0.872 | **0.950** | 0.666 |
| text_l0 (published; = text_l0_tuned) | 0.835 / 0.849 | 0.785 / 0.793 | 0.826 | 0.774 |
| text_l0_adapted_nopol (= _nopol_rt) | 0.793 / 0.822 | 0.780 / 0.784 | 0.806 | 0.763 |
| text_l0_adapted | **0.921 / 0.980** | 0.785 / 0.789 | 0.862 | **0.791** |
| text_l0_adapted, clipped-pixel handling off (dark only, post hoc) | 0.928 / 0.969 | - | - | - |

What the attribution shows:
- **Light pages (111 blurred).**
  - The adapted method gives **no net gain**: the CER equals `none` (0.374), and the WER is
    worse (+0.068, p = 0.03).
  - Of its 0.087 gain over the published method, 0.059 (about two thirds) is reproduced by the
    generic re-tuning control.
  - The remaining 0.028 is screen-specific (p = 0.014). It comes from the background-referenced
    intensity prior of the final step: the kernel stage is the published one on light pages, and
    adapted vs the re-tuned ablation (which has the same kernels but no intensity prior) is
    -0.056.
- **Dark-mode pages (49 blurred).**
  - The published method already helps (0.445 -> 0.342, p = 0.047). Its raw-sRGB intensity prior
    pushes the dark background towards 0, which is the right tone there. The pre-audit statement
    that it "acts on the wrong tone" on dark pages was wrong.
  - Generic re-tuning on the 24 photos (5 terminal, no code_dark) made the dark pages *worse*
    (0.417).
  - The adapted method reaches 0.269: -0.148 vs the tuned control (p = 0.005), but only -0.073
    vs the published method (p = 0.16, not significant on 49 photos).
  - The dark-page kernels clearly improve (NCC 0.835 -> 0.921, median 0.98).
- **No-polarity ablations.** Both are worse than `none` and than the tuned control. The original
  ablation kept lam_pix = 1e-2, which was tuned for the background-referenced domain, so it was
  handicapped by construction. Re-tuning it on the 24 photos chose lam_pix = 0 (train CER 0.413 ->
  0.346), yet on test it got slightly worse (0.386 -> 0.401). Either way, removing the polarity
  handling costs 0.07-0.09 CER.
- **Net.** The polarity / background-referencing changes are the part of the adaptation that
  matters on dark pages. On light pages most of the gain over the published method is generic
  regularisation, and the adapted method only returns to the input level.

### 4.6 PSNR / SSIM with gain compensation

How the gain-compensated scores are computed (`analysis/gain_psnr.csv`, `run_blur.py gain`):
- Every method's test output was regenerated. The raw PSNR reproduces the CSVs exactly for all
  photos.
- Each output is scored again after the least-squares affine intensity map a*x + b to the
  reference ("-aff"). This removes the global exposure difference of section 1, but not local
  errors.

| method | PSNR | PSNR-aff | SSIM-aff | PSNR light (129) | PSNR dark (51) | PSNR-aff light | PSNR-aff dark |
|---|---|---|---|---|---|---|---|
| none | 30.36 | 31.48 | 0.860 | 33.70 | 21.91 | 33.92 | 25.33 |
| unsharp | 29.97 | 31.16 | 0.834 | 33.20 | 21.78 | 33.47 | 25.33 |
| blind_cep_wiener | 29.02 | 30.20 | 0.904 | 32.23 | 20.91 | 32.48 | 24.45 |
| blind_cep_rl | 27.83 | 29.73 | 0.827 | 30.35 | 21.47 | 31.16 | 26.12 |
| text_l0 | 24.61 | 27.06 | 0.812 | 26.84 | 18.97 | 28.70 | 22.90 |
| text_l0_tuned | 27.38 | 29.17 | 0.878 | 29.96 | 20.85 | 31.07 | 24.37 |
| text_l0_adapted | 28.13 | 30.07 | 0.907 | 30.44 | 22.28 | 31.78 | 25.74 |
| text_l0_adapted_nopol / _rt | 26.16 / 26.90 | 29.35 / 29.00 | 0.897 / 0.892 | 28.98 / 29.49 | 19.01 / 20.34 | 31.28 / 31.00 | 24.47 / 23.94 |
| text_l0_adapted_ocrsel † | 30.62 | 31.84 | 0.898 | 33.59 | 23.11 | 33.93 | 26.56 |
| ai_deblur | 31.55 | 32.09 | 0.919 | 33.91 | **25.57** | 34.28 | 26.55 |
| oracle_wiener | **31.79** | **33.04** | 0.912 | **35.63** | 22.10 | **35.92** | 25.77 |
| oracle_rl | 29.26 | 31.41 | 0.777 | 31.40 | 23.87 | 32.61 | **28.36** |
| oracle_l0 | 29.95 | 31.57 | **0.956** | 32.78 | 22.82 | 33.76 | 26.05 |

Bold = best per column, including the non-blind references.

- **The exposure mismatch is real and large on dark pages.** For the unprocessed dark photos the
  fitted gain is a = 0.82 (the input is ~20 % too bright w.r.t. its reference); on light pages
  a = 1.02. Gain compensation raises the dark-page PSNR of `none` from 21.9 to 25.3 dB.
- **The network learned that exposure difference.** The fitted gain of its output on dark pages is
  ~1.0. On the 49 blurred dark photos its PSNR advantage over `none` falls from **+4.3 dB (raw)
  to +1.4 dB (compensated)**; on light pages it is +0.9 dB either way.
- So the network's PSNR lead, claimed before the audit, was mostly exposure correction on dark
  pages. After compensation it is still the best *blind* method on PSNR (32.09 vs 31.48 for
  `none`), but by 0.6 dB, not 1.2 dB, and it is behind the non-blind Wiener filter (33.04). It
  keeps the best blind SSIM (0.919 raw and compensated; `oracle_l0` 0.956).
- After compensation the adapted L0 method is still below `none` in PSNR (30.07 vs 31.48),
  although it has higher SSIM (0.907 vs 0.860). Its piecewise-constant glyphs and the deconvolved
  lens PSF cost PSNR even though OCR improves on dark pages.

### 4.7 EasyOCR check (32 blurred photos, 4 per kind/size)

| method | EasyOCR CER | EasyOCR wF1 | p vs none (EasyOCR) | Tesseract CER (same 32) |
|---|---|---|---|---|
| none | 0.604 | 0.174 | - | 0.447 |
| text_l0_adapted | 0.610 | 0.144 | 0.94 (13 better / 10 worse) | 0.350 |
| text_l0_adapted_ocrsel † | 0.578 | 0.186 | 0.11 (10 / 3) | 0.328 |
| ai_deblur | 0.611 | 0.146 | 0.87 (17 / 13) | 0.387 |
| oracle_wiener | 0.547 | 0.214 | 0.051 (19 / 10) | 0.307 |

- EasyOCR is much worse than Tesseract on these pages even without blur processing. The code,
  terminal and spreadsheet layouts have small monospaced glyphs, and EasyOCR's line grouping also
  hurts the CER.
- None of the blind methods improves EasyOCR significantly: the gains measured with Tesseract do
  not transfer. Only the non-blind Wiener deconvolution gives a modest gain.
- This is an honest limitation. The blind methods are tuned on Tesseract CER, and the `_ocrsel`
  fallback reads Tesseract's own confidence.

### 4.8 Existing dataset: SmartDoc-QA (real phone photos of paper documents)

70 frontal Samsung photos (10 documents x sharp / Mb1 / Mb2 / Ob1-Ob4), upright, resized to 1920 px
width; Tesseract CER (p and better/worse: Wilcoxon vs `none` over the 60 blurred photos).

| method | sharp | Mb1 | Mb2 | Ob1 | Ob2 | Ob3 | Ob4 | blurred CER | blurred wF1 | p vs none | better / worse |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 0.087 | 0.784 | 0.785 | 0.648 | 0.857 | 0.947 | 0.946 | 0.828 | 0.202 | - | - |
| unsharp | 0.109 | 0.729 | 0.772 | 0.610 | 0.856 | 0.945 | 0.933 | 0.808 | 0.221 | <1e-3 | 39 / 9 |
| blind_cep_wiener (balance 1.0) | 0.175 | 0.838 | 0.878 | 0.836 | 0.885 | 0.891 | 0.907 | 0.873 | 0.030 | 0.70 | 31 / 20 |
| text_l0 (published) | 0.571 | 0.712 | 0.637 | **0.426** | **0.698** | **0.794** | 0.865 | 0.688 | **0.300** | <1e-3 | 41 / 10 |
| text_l0_tuned (control) | 0.555 | 0.701 | 0.773 | 0.612 | 0.822 | 0.896 | 0.883 | 0.781 | 0.212 | 0.024 | 8 / 3 |
| text_l0_adapted | 0.118 | **0.510** | **0.580** | 0.578 | 0.742 | 0.839 | 0.876 | **0.687** | 0.265 | <1e-3 | 22 / 3 |
| text_l0_adapted_ocrsel † | **0.087** | 0.684 | 0.690 | 0.648 | 0.857 | 0.907 | 0.911 | 0.783 | 0.240 | 0.047 | 6 / 1 |
| ai_deblur | 0.131 | 0.596 | 0.741 | 0.563 | 0.837 | 0.909 | 0.896 | 0.757 | 0.267 | <1e-3 | 39 / 9 |

(The pre-audit cepstral run at balance 0.3: blurred CER 0.838, sharp 0.092;
`analysis/smartdoc_qa_blind_cep_wiener_balance0.3.csv`.)

Photos (of 10 per level) whose CER equals the input's CER. This is a proxy for "output = input"
(gate or fallback); for `text_l0` / `unsharp` at Ob3-Ob4 it also counts ties at CER 1.

| method | sharp | Mb1 | Mb2 | Ob1 | Ob2 | Ob3 | Ob4 |
|---|---|---|---|---|---|---|---|
| text_l0_tuned | 4 | 8 | 6 | 8 | 9 | 9 | 9 |
| text_l0_adapted | 3 | 2 | 4 | 6 | 7 | 8 | 8 |
| text_l0_adapted_ocrsel † | 10 | 7 | 8 | 10 | 10 | 9 | 9 |
| ai_deblur | 0 | 0 | 2 | 0 | 2 | 3 | 5 |

Findings:
- **Blur strength.** The real blur of this dataset is much stronger than our test levels (CER 0.83
  on the blurred photos without processing). The documents are black-on-white paper, so the
  polarity change cannot help.
- **L0 methods.** They give a **partial, significant improvement**: blurred CER 0.83 -> 0.69 for
  both the published and the adapted method. That is still far from readable: wF1 0.27-0.30, and
  at Ob3 / Ob4 the CER stays at 0.79-0.88.
- **Where the gains are.** They are concentrated in Mb1, Mb2 and Ob1. The adapted method is better
  on motion blur (Mb1 0.71 -> 0.51) and worse on defocus (Ob1 0.43 -> 0.58).
- **Sharp photos.** Only the adapted method leaves them intact: 0.087 -> 0.118, vs 0.571 for the
  published method and 0.555 for the generic tuning control.
- **Generic tuning control.** It is worse than both on this dataset (blurred 0.781). Its gate keeps
  49 of the 60 blurred photos unchanged (by the CER-tie proxy below), so its published-domain
  kernels are mostly below the 2.5-px threshold on strong paper blur. Yet it misses 6 of the 10
  sharp photos.
- **Gate.** The adapted method returns 35 of the 60 blurred photos unchanged, including 8 / 10 at
  Ob3 and 8 / 10 at Ob4. For strong defocus its blind kernel collapses to a small blob (radius
  1.2-2.5 px), so the photos where the blur is worst are not processed.
- **Fallback.** The OCR-confidence fallback is too conservative here: it keeps the input on 63 of
  70 photos (0.783). Tesseract is apparently more confident on a smooth blurred page than on a
  deblurred page with some artefacts, even when the latter reads better. The fallback is a
  synthetic-data result that does not transfer.
- **Network.** Trained only on synthetic *screens*, it still helps on real paper (0.757, 39 better
  / 9 worse).
- **Cepstral method.** It does not help on real blur at either balance (balance 1.0 in the table;
  0.838 at 0.3).

### 4.9 Held-out train check of the frozen choices (72 stratified train photos)

Why: the 24 tuning photos are unrepresentative (section 1). After the audit every frozen choice was
re-checked on 72 *other* train photos (`run_blur.py val`, then `experiments/blur_val_report.py`;
`tuning/val72.csv`, `val72_kernels.csv`, `val72_summary.md`).
- Selection (deterministic, `run_blur.val_ids`): defocus and shake in 3 size bins (defocus r 1.0-2.3
  / 2.4-3.3 / 3.8-4.9 px, shake 3-8 / 10-14 / 14-19 px) x {dark, light} x 5 photos, plus 12
  Gaussian-blur photos. 36 are dark (21 `code_dark`), so dark pages are 50 % here vs 31 % of the
  blurred test photos. Train has no sharp photos.
- The mild-blur gate is applied post hoc from the logged kernel radius and the OCR fallback from the
  logged Tesseract confidences, which gives exactly what the methods output.
- This is a check only. Nothing was changed afterwards and the test set was not re-run, so the choices
  that do not hold below are reported, not fixed.

Mean Tesseract CER of the evaluated configurations:

| method (configuration as on test) | all 72 | dark 36 | light 36 |
|---|---|---|---|
| none | 0.406 | 0.438 | 0.373 |
| unsharp | 0.394 | 0.413 | 0.376 |
| blind_cep_wiener, balance 1.0 (official) / 0.3 | 0.449 / 0.389 | 0.487 / 0.414 | 0.411 / 0.363 |
| blind_cep_rl | 0.356 | 0.372 | 0.340 |
| text_l0 (published) | 0.369 | 0.332 | 0.405 |
| text_l0_tuned (control) | 0.378 | 0.395 | 0.362 |
| text_l0_adapted_nopol / _nopol_rt | 0.408 / 0.420 | 0.411 / 0.434 | 0.405 / 0.405 |
| text_l0_adapted | 0.306 | 0.256 | 0.356 |
| text_l0_adapted_ocrsel † | **0.272** | **0.227** | **0.316** |
| oracle_wiener / oracle_rl / oracle_l0 | 0.243 / 0.183 / 0.204 | 0.278 / 0.147 / 0.213 | 0.208 / 0.219 / 0.195 |

CER per size bin (10 photos each, 12 Gaussian):

| method | defocus 1.0-2.3 | 2.4-3.3 | 3.8-4.9 | shake 3-8 | 10-14 | 14-19 | Gaussian |
|---|---|---|---|---|---|---|---|
| none | 0.082 | 0.278 | 0.650 | 0.228 | 0.590 | 0.799 | 0.246 |
| blind_cep_rl | 0.079 | 0.319 | **0.267** | 0.343 | 0.616 | 0.746 | 0.161 |
| text_l0 | 0.143 | 0.354 | 0.497 | 0.235 | 0.473 | 0.715 | 0.199 |
| text_l0_tuned | 0.097 | 0.366 | 0.604 | 0.315 | 0.422 | 0.604 | 0.263 |
| text_l0_adapted | 0.140 | 0.319 | 0.410 | 0.177 | 0.302 | **0.494** | 0.299 |
| text_l0_adapted_ocrsel † | 0.083 | **0.215** | 0.410 | **0.173** | **0.276** | 0.529 | 0.226 |
| oracle_wiener | 0.075 | 0.254 | 0.428 | 0.202 | 0.242 | 0.388 | 0.134 |
| oracle_rl | 0.126 | 0.183 | 0.240 | 0.195 | 0.137 | 0.298 | 0.115 |
| oracle_l0 | 0.088 | 0.216 | 0.345 | 0.192 | 0.203 | 0.214 | 0.176 |

Bold = best blind method per column (unsharp, 0.076, is best on the mildest defocus bin).

**Do the main conclusions hold?** CER diff (Wilcoxon p uncorrected, photos better / worse); the
test column gives the same comparison on test (all 180 / dark 49 blurred / light 111 blurred):

| comparison | held-out all | held-out dark | held-out light | test (all / dark / light) |
|---|---|---|---|---|
| adapted vs none | -0.100 (p = 0.002, 36 / 14) | -0.183 (7e-4) | -0.017 (0.52) | -0.043 / -0.176 / +0.000 |
| ocrsel vs none | -0.134 (1e-7, 31 / 3) | -0.211 (2e-6) | -0.057 (0.03) | -0.099 / -0.227 / -0.061 |
| ocrsel vs adapted | -0.034 (0.03, 11 / 5) | -0.028 (0.22) | -0.040 (0.11) | -0.057 / -0.051 / -0.061 |
| adapted vs published | -0.063 (0.03, 42 / 28) | -0.077 (0.11) | -0.049 (0.07) | -0.088 / -0.073 / -0.087 |
| adapted vs tuned control | -0.073 (0.006, 37 / 19) | -0.139 (0.005) | -0.006 (0.38) | -0.061 / -0.148 / -0.028 |
| adapted vs no-polarity ablation | -0.102 (2e-5, 42 / 15) | -0.156 (4e-4) | -0.049 (0.008) | -0.073 / -0.148 / -0.039 |
| cepstral RL vs adapted, heaviest defocus bin | -0.143 (0.02, 8 / 1) | | | defocus 4.5: -0.056 (0.21) |
| cepstral RL vs oracle_wiener, heaviest defocus bin | -0.161 (0.006, 9 / 1) | | | defocus 4.5: -0.081 (0.002) |
| adapted vs published, heaviest shake bin | -0.221 (0.06, 7 / 3) | | | shake 17: -0.237 |

- Yes, qualitatively. The adapted method gains strongly on dark pages and not significantly on
  light pages. The OCR fallback is the best blind configuration. The screen-specific gain over the
  generic tuning control sits on dark pages. Cepstral RL is the best blind method on heavy defocus
  and beats the non-blind Wiener filter there, so that filter is not an upper bound on train either.
  The adapted L0 method is the best blind method on heavy shake.
- The overall gain over `none` is larger here (-0.100) than on test (-0.043) for two reasons: half
  of the held-out photos are dark (31 % of the blurred test photos), and there are no sharp photos.
  Re-weighting the held-out dark / light differences to the test's share gives about -0.07 (test,
  blurred photos only: -0.054).

**Do the individual frozen choices hold?**

| choice (made on the 24 photos) | held-out result (a - b) | verdict |
|---|---|---|
| final intensity weight lam_pix 1e-2 (vs 0 / 3e-3 / 3e-2) | -0.055 / -0.024 / -0.040 (p <= 6e-4 each) | holds |
| final gradient weight lam_grad 1e-2 (vs 5e-3) | +0.000 (p = 0.53, 25 / 25) | tie |
| final step in linear light (vs sRGB) | +0.002 (p = 0.92); dark +0.032 (p = 0.01), light -0.028 (p = 0.002) | **does not hold** overall (the 24 photos gave 0.254 vs 0.322); the effect depends on polarity |
| L0 final vs published final, same adapted kernels | -0.041 (p = 0.12); light -0.071 (p = 7e-4), dark -0.011 (p = 0.73) | holds on light pages only |
| mild-blur gate on vs off | -0.006 (p = 0.61); dark -0.028 (8 / 0, p = 0.008), light +0.015 (4 / 9, p = 0.07) | neutral; still not validated on sharp photos |
| clipped-pixel handling on vs off (dark, ungated) | -0.004 (p = 0.23, 24 / 12) | neutral on CER, high variance on kernels (below) |
| OCR-confidence fallback | -0.034 vs adapted (p = 0.03) | holds |
| re-tuned no-polarity ablation: lam_pix 0 (vs 1e-2) | +0.011 (p = 0.07, 15 / 32) | **does not hold** (as on test) |
| cepstral Wiener balance 1.0 (vs 0.3) | +0.060 (p = 7e-6, 14 / 54) | **does not hold** (as on test): a selection error of the shake-heavy 24 photos |
| oracle Wiener NSR 0.1 (vs 0.03 / 0.3) | +0.011 (p = 0.014) / -0.079 (p = 3e-7) | 0.03 would have been slightly better |
| oracle RL 40 iterations (vs 20) | -0.009 (p = 0.004) | holds |
| unsharp amount 0.3 (vs 0.8 / none) | -0.009 (p = 0.72) / -0.012 (p = 0.22) | tie; unsharp is no better than `none` |
| control: tuned weights (vs published weights, both ungated) | -0.035 (p = 0.03); dark +0.004, light -0.073 (p = 0.009) | holds on light pages only (as on test) |
| control: adding the 2.5-px gate to the published kernel stage | +0.044 (p = 0.005, 9 / 20; it fires on 29 / 72) | **hurts**: the published kernels are often small on blurred photos, so `text_l0_tuned` (0.378) ends up no better than `text_l0` (0.369) here |

The last row means that the control is, if anything, slightly handicapped on train by the gate.
On test it still beat the published method (-0.027, Holm p = 0.04).

**Kernel accuracy** (NCC with the true PSF; mean, minimum in brackets):

| kernel stage | dark (36) | code_dark (21) | light (36) |
|---|---|---|---|
| published (`text_l0`, `_tuned`) | 0.849 (0.605) | 0.849 (0.672) | 0.808 (0.425) |
| no polarity (`_nopol`, `_nopol_rt`) | 0.817 (0.377) | 0.816 (0.438) | 0.806 (0.425) |
| adapted | **0.932** (0.513) | **0.928** (0.513) | **0.817** (0.425) |
| adapted, clipped-pixel handling off | 0.921 (0.648) | 0.915 (0.648) | - |
| future work: light page as (bg - y), linear light | - | - | 0.656 (0.327) |
| future work: the same / text contrast | - | - | 0.767 (0.483) |

- The polarity-aware kernel domain is confirmed on independent dark train photos (0.849 -> 0.932).
- **Clipped pixels.** The train data shows the same trade-off as the test. On 2 of the 21 code_dark
  photos the handling breaks the kernel (`blur_0246` 0.51 with vs 0.88 without, `blur_0273` 0.57 vs
  0.90). On 9 dark photos it improves the NCC by > 0.05. The means are 0.932 with vs 0.921 without
  (test: 0.922 vs 0.927), and the effect on CER is neutral.
- **Symmetric light-page domain** (audit suggestion, future work). Background-referencing light
  pages in the kernel stage made their kernels *worse* (0.656 / 0.767 vs 0.817), at least with the
  published kernel-stage weights, which were not re-tuned for that domain. The light-page kernel
  problem is therefore not just the missing zero tone. Its CER was not measured.
- The gate fires on 22 of the 72 held-out photos (60 % of the mildest defocus bin, 70 % of the mildest
  shake bin, none of the 20 photos with shake >= 10 px).

### 4.10 Runtime

Per page (1920 x ~1100 px, one CPU thread, shared machine):

| method | time / page |
|---|---|
| unsharp | 0.02 s |
| cepstral Wiener | 1.0 s |
| cepstral RL | 3.8 s |
| published L0 | 11.0 s |
| `text_l0_tuned` | same as published L0 (~11 s, 0 for the final step when the gate fires) |
| adapted L0 | 7.9 s |
| `_nopol(_rt)` | ~8 s |
| oracle Wiener | 0.2 s |
| oracle RL | 5.0 s |
| oracle L0 | 1.4 s |
| network | 1.4 s on MPS (20-70 s on 2 CPU threads of the loaded machine) |

A separate timing of the adapted pipeline on 4 test photos (no memo, lighter load):
- kernel stage 3.2 s (512-px crop);
- final L0 step 1.6 s (0 when the gate fires); the published TV + L0 + bilateral final step took
  1.4x longer in the train tuning;
- two Tesseract confidence passes 3.2 s, so `text_l0_adapted_ocrsel` costs ~7 s per page.

## 5. Discussion and failure analysis

**Where deblurring pays off.** Tesseract tolerates mild blur (CER <= 0.10 up to defocus 1.5 px and
shake 5 px) and collapses beyond it (0.66-0.76 at the largest sizes). The non-blind references show
how much a correct PSF is worth: shake 17 px goes 0.755 -> 0.28-0.32, shake 9 px 0.296 -> 0.10-0.17.
Every blind method has to (a) leave mildly blurred and sharp pages alone and (b) find the kernel on
heavily blurred ones.

**Unadapted classical methods (a negative result overall, with one exception).**
- **Cepstrum.** It identifies defocus well (kernel NCC 0.95). With Richardson-Lucy it is the
  **best blind method on defocus 2.5-4.5 px** (0.169 / 0.215 / 0.387), better there than the
  adapted L0 method (0.282 / 0.270 / 0.443) and than the non-blind Wiener filter. RL's
  non-negativity and early stopping suit noisy text better than a global Wiener NSR.
- But it cannot identify camera shake. Its motion decision is effectively "always disk", so shake
  is "deblurred" with a disk and gets worse (shake 9 px: 0.296 -> 0.59).
- Both cepstral variants and Pan's published pipeline damage sharp pages (CER 0.04 -> 0.20-0.22).
- **Pan et al. as published** is worse than doing nothing (0.401 vs 0.356; p = 0.046 uncorrected,
  0.27 after Holm). The difference is polarity-dependent:
  - On light pages its final TV / L0 step at the published weights amplifies the sensor noise,
    JPEG blocks and sharpening halos of a phone photo (light CER 0.374 -> 0.461; sharp-page PSNR
    21.8 dB).
  - On dark pages it helps (0.445 -> 0.342).

**The screen adaptation: what it does and does not buy.**
- **Against the published method.** CER 0.401 -> 0.313 (118 photos better, 58 worse, Holm p <
  1e-4), SSIM 0.72 -> 0.90, sharp-page damage 0.213 -> 0.085.
- **Against the generic tuning control** (0.374) the screen-specific part is -0.061 (Holm
  p = 3e-4). It sits mostly on dark-mode pages (-0.148), where the polarity-aware kernel domain
  and the background-referenced prior work as intended. On light pages the screen-specific part is
  only -0.028.
- **Against doing nothing** the adapted method helps only dark pages:
  - Light pages: CER unchanged (0.374 vs 0.374), WER worse.
  - Overall WER / wF1: worse than `none`.
  - Overall CER: -0.043, not significant after the Holm correction.
- **By blur level.**
  - Heavy shake (13-17 px): best blind method (0.488 / 0.439; `none` 0.675 / 0.755).
  - Heavy defocus: not the best (4.5 px: 0.443 vs 0.387 for cepstral RL).
  - Mild blur: worse than nothing (defocus 1.5: 0.098 -> 0.237; shake 5: 0.073 -> 0.214). There
    the kernel is over-estimated, and the mild-blur gate catches only 40-60 % of these photos.

**OCR-confidence fallback.**
- Keeping the input whenever Tesseract is more confident on it removes almost all of the
  mild-blur damage. Mild-blur and sharp CER go back to the `none` level, and the worst photo loses
  0.11 CER.
- It keeps the heavy-blur gains: CER 0.257, 56 photos better / 8 worse than `none`, Holm
  p < 1e-4, 28 % lower CER. It helps light pages too (0.374 -> 0.313).
- A per-photo choice with the ground truth (min of `none` and adapted) would give 0.242, so the
  confidence criterion captures most of what selection between these two outputs can give.
- The non-blind references are still clearly better (0.18-0.23).
- Its weaknesses:
  - The evaluation engine is in the loop, and the EasyOCR CER barely moves (0.604 -> 0.578,
    p = 0.11).
  - On real SmartDoc photos it falls back far too often.

**AI.**
- The small NAFNet is the safest *single-pass* method on blurred photos: 8 photos lose > 0.1 CER
  (worst +0.38), vs 26 (+0.82) for the adapted L0 method. It has the best CER at defocus 1.5 and
  shake 5.
- It gives a significant overall gain (0.356 -> 0.305, Holm p = 4e-4) on both polarities
  (dark -0.115, light -0.035).
- It hardly restores heavy blur: shake 17 0.653, defocus 4.5 0.593. With 1168 training
  iterations it mostly learned denoising, moderate sharpening and, as 4.6 shows, the reference's
  dark-page exposure. More capacity at the coarse U-Net levels and a much longer schedule would be
  needed to invert 17-px shake.
- AI vs adapted is a tie overall (p = 0.64), with complementary strengths (mild vs heavy blur).
  A size-dependent combination is a natural next step (not tested).

**Failure analysis** (`blur_qualitative.png`, last row; `analysis/kernel_accuracy.csv`):

1. *Over-estimated kernels on light pages.*
   - The photos where the adapted method hurts most (CER +0.4 to +0.8) are mostly light themes
     with mild blur (code_light, sheet, doc_light). Example: `blur_0018`, a sharp spreadsheet,
     gets kernel radius 5.0 px instead of ~1 px and CER 0.01 -> 0.83; the published method fails
     the same way (0.89).
   - Light-page kernel accuracy (0.785) stays far below dark-page accuracy (0.921), and the
     adaptation does not change the light-page kernel stage.
   - A plausible contributor: in raw sRGB the published intensity prior is nearly inactive on
     these pages (section 3.1). The double-blob kernels on code_light pages in `blur_kernels.png`
     (two horizontally separated blobs) also fit the periodicity of monospaced character pitch.
     We did not verify either cause; the earlier explanation ("long straight grid lines") is
     unproven.
   - The symmetric, background-referenced light-page domain was tried on train only, after the
     test runs, and gave worse light-page kernels (4.9). So the missing zero tone is not the whole
     explanation either.
2. *Clipped-pixel handling on dark pages: a high-variance trade-off.*
   - The adapted kernel stage was re-run with the handling switched off on all 51 dark test photos
     (post hoc, analysis only).
   - **Damage.** On **4 code_dark photos** the handling destroys the kernel:

     | photo | blur | kernel NCC with / without handling | kernel radius (true) | CER loss vs none |
     |---|---|---|---|---|
     | `blur_0086` | shake 5 | 0.28 / 0.91 | 8.9 px (2.0) | +0.73 |
     | `blur_0109` | defocus 1.5 | 0.41 / 0.88 | 10.1 px (1.6) | +0.78 |
     | `blur_0038` | defocus 2.5 | 0.51 / 0.91 | 6.9 px (2.0) | +0.58 |
     | `blur_0114` | shake 9 | 0.51 / 0.85 | 5.7 px (2.6) | +0.37 |

     These photos have 2.4-5.4 % clipped pixels. Excluding them (dilated by 2 px and growing
     further at the coarse pyramid levels) removes the strongest edges from the kernel data term.
     The over-estimated kernels then also slip past the mild-blur gate.
   - **Help.** On 12 other dark photos the handling *improves* the kernel by > 0.05 NCC, mostly
     heavy-shake code_dark pages, e.g. `blur_0107` 0.69 -> 0.98 and `blur_0008` 0.82 -> 0.92.
   - **Overall.** The mean dark-page NCC is 0.922 with vs 0.927 without the handling: code_dark
     0.876 vs 0.904 (minimum 0.29 vs 0.69), terminal 0.963 vs 0.948.
   - **Train.** The pre-audit post-hoc check on 16 dark train photos (`tuning/kernel_sat.csv`) was
     summarised as "did not reproduce the problem" (pooled 0.921 vs 0.913). That was wrong. Split
     by theme, the train data reproduces it: on code_dark 0.893 (minimum 0.272) with vs 0.931
     without; the pooled number was carried by terminal pages (0.956 vs 0.891).
   - **Held-out train check (4.9).** It reproduces the trade-off on independent photos: the
     handling breaks 2 of 21 code_dark kernels (0.51 / 0.57 vs 0.88 / 0.90 without) and improves 9
     dark kernels by > 0.05 NCC; the mean is 0.932 with vs 0.921 without, and the CER effect is
     neutral (-0.004, p = 0.23).
   - The frozen configuration was not changed after the test run. A variant with no dilation and
     no propagation to the coarse pyramid levels, validated on more code_dark train photos, is
     future work.
3. *Heavy defocus stays hard.* At r = 4.5 px the best non-blind reference still has CER 0.32
   (RL), and 0.35 for L0. The disk OTF has zeros inside the band that carries 10-px glyph strokes,
   and the noise fills the rest. Since the references are not optimal estimators, this is a
   difficulty, not a demonstrated limit.
4. *Spreadsheets* stay at CER > 0.45 for every method, including the non-blind ones (small text in
   cells, grid lines; Tesseract's layout analysis also suffers on the sharp ones).
5. *PSNR vs OCR disagree.*
   - The adapted L0 output has lower raw PSNR than the blurred input (28.1 vs 30.4 dB) although
     OCR improves. It deconvolves the lens PSF too (sharper than the reference), and it produces
     piecewise-constant glyphs with slightly shifted edges.
   - On dark pages the exposure difference to the reference dominates PSNR (sections 1 and 4.6).
   - SSIM (0.85 -> 0.90) agrees with OCR.

**Recommendation for the combined pipeline (conditional).**
- For the team's synthetic screen pipeline scored with Tesseract, use
  `screenocr.methods.deblur:text_l0_adapted_ocrsel`. It has the best blind Tesseract CER on the
  synthetic screen photos, is never worse than the input on sharp pages, needs no training, and
  takes ~7 s per page. The combo set has mild-to-moderate blur (defocus 1.5-3 px, shake 5-11 px),
  exactly the range where the fallback matters.
- This recommendation depends on Tesseract being the engine:
  - The fallback reads Tesseract's confidence, and EasyOCR shows no significant gain.
  - On real paper photos (SmartDoc) the fallback was too conservative, and plain
    `text_l0_adapted` was better (0.687 vs 0.783).
- Alternatives:
  - Another engine, or real photos: plain `text_l0_adapted` (dark-mode-heavy content) or
    `ai_deblur`.
  - If runtime matters more than heavy-blur recovery: `ai_deblur` on MPS (1.4 s), which is cheap
    and helps both polarities.
  - Content that is mostly defocused light pages: cepstral RL is competitive, but it must be
    gated, because it damages sharp and shaken pages.

## 6. Limitations

* Train and test come from the same simulator (spatially uniform blur, frontal screens); real camera
  shake also rotates the phone (spatially varying blur) and real defocus varies over a tilted screen.
  The kernel is estimated on one 512-px crop and assumed uniform. SmartDoc-QA (real blur, but paper)
  is the only real-data check.
* All hyper-parameters (including the post-audit controls) were selected on 24 train photos that
  are heavily skewed towards shake and have no code_dark page and no defocus >= 2.5 px (section 1).
  Two post-audit train-tuned changes did not transfer to test: cepstral balance 1.0, and lam_pix 0
  for the re-tuned ablation. Differences of ~0.02-0.03 CER between configurations are within the
  selection noise. The stratified 72-photo held-out train check (4.9) confirms the main
  conclusions, but it also shows that these two choices and the linear-light final step do not hold
  there. It was run after the test runs and was used only to check, so the evaluated configurations
  are not the ones a larger tuning set would have picked.
* The network is small and under-trained (18 min on a saturated machine, 1168 iterations); its
  numbers are a lower bound for the AI approach. Its runtime was measured on MPS. Its PSNR advantage
  is partly learned exposure correction (4.6).
* The `_ocrsel` fallback and all tuning use Tesseract. EasyOCR does not confirm the gains, and on
  real SmartDoc photos the fallback keeps the blurred input far too often. The fallback's idea came
  after the adapted test run (section 1).
* The references of the blur set carry an auto-exposure mismatch on dark pages (shared
  `datasets.make_sample` issue, not fixed because it requires regenerating the team's data). Raw
  PSNR on dark themes is therefore not a deblurring measure; we report gain-compensated values.
* The clipped-pixel handling is fragile. It fails on 4 code_dark test photos and helps on 12 other
  dark photos. It was kept unchanged because the configuration was frozen before the test runs, and
  its effect was isolated only for the kernels (the CER of a "no handling" variant was not run on
  test).
* The adapted method still damages mildly blurred light pages through over-estimated kernels; the
  mild-blur gate catches only 40-60 % of them, and its threshold could not be validated on train.
* The CSV `method_time` of the memoized rows understates their cost (4.1, 4.10).

## 7. Files

* Code: `screenocr/methods/deblur.py`, `experiments/run_blur.py`, `experiments/blur_val_report.py`,
  `experiments/train_deblur.py`.
* Weights: `models/deblur_net.pt` (1.72 M params; training log `logs/blur_train.log`).
* Results: `results/blur/<method>.csv` (test, Tesseract); `results/blur/<method>__easy32.csv`
  (EasyOCR subset); `results/blur/tables.md`.
* Analyses (`results/blur/analysis/`):
  - `smartdoc_qa.csv`
  - `kernel_accuracy.csv` (now with the clipped-pixel-off kernels of the dark photos)
  - `paired_tests.csv` (all tests with Holm p-values), `paired_by_polarity.csv`
  - `gain_psnr.csv` (gain-compensated PSNR / SSIM)
  - `blind_cep_wiener_balance0.3.csv` and `smartdoc_qa_blind_cep_wiener_balance0.3.csv` (the
    pre-audit cepstral runs)
* Train tuning (`results/blur/tuning/`):
  - pre-audit: `none_tune24.csv`, `l0_final2_screen.csv`, `l0_final3_*.csv`, `l0_gate.csv`,
    `l0_adapted_vs_ocrsel.csv`, `oracle_wiener_ocr*.csv`, `unsharp.csv`, `cep_grid.csv`,
    `cep_wiener_ocr.csv`, `kernel_sat.csv`
  - post-audit: `l0_final_pantuned*.csv` + `l0_gate_pantuned*.csv`, `l0_final_nopolrt.csv`,
    `l0_final_oraclel0.csv`, `oracle_rl_ocr*.csv`, `cep_wiener_ocr3.csv`, `val72.csv`,
    `val72_kernels.csv`, `val72_summary.md` (written by `experiments/blur_val_report.py`), `val72/`
    (per-photo cache)
  - cached train kernels in `kernels/`
* Blind test kernels: `results/blur/kernels/<method>/<image hash>.npy`.
* Logs: `logs/blur_*.log` (post-audit: `blur_tune_controls*.log`, `blur_eval_postaudit.log`,
  `blur_smartdoc_postaudit.log`, `blur_gain*.log`, `blur_val72.log`, `blur_figs_postaudit.log`).
* Kernel memo: `data/cache/blur_kernels/<kernel-stage version>/`. The key now includes a hash of
  the source of every kernel-stage function (`deblur.kernel_stage_version()`), so a code change
  can no longer reuse stale kernels. The pre-existing entries were moved under the current version
  after a fresh-vs-cached check on 3 test kernels (max difference 0).
* Shared-code change (minimal bug fix, pre-audit): `evalkit.summary(study)` averaged tagged subset
  runs (`<method>__<tag>.csv`, e.g. the EasyOCR subsets) into the full-test-set rows of the same
  method; it now skips files with `__` in the name. Nothing else in `screenocr/` outside my own
  `methods/deblur.py` was changed. The reference-exposure issue of `datasets.make_sample` (section
  1) is reported, not changed.

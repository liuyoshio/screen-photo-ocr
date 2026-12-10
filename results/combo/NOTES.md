# Combined pipelines (all members) — notes

Code: `experiments/run_pipeline.py` (`combo` for the simulated sets, `real` for our photos).
Results: `results/combo/pipeline_dev.csv` (120 photos), `results/combo/pipeline_test.csv` (60 photos),
`results/real/pipeline.csv` (3 photos); logs `logs/pipeline_*.log`. Written 2026-12-04 (Jiawei).

## Setup
Each simulated combo photo has all three artifacts at once: a tilted screen (perspective), blur
(defocus or motion, `lab_blur`) and reflections / uneven light. The pipelines start from the raw
photo and are blind: the screen is found by the detector and rectified with the detector's aspect
(`evalkit.rectify_from`), then the enhancement steps run in the given order, then Tesseract. Real
photos are rectified with the page's aspect, as in `eval_photo.py`. Methods are the protocol-clean ones
of docs/STATUS.md; no post-hoc (†) variant is used.

| pipeline | steps |
|---|---|
| none | raw photo |
| A1 / ours_A / A2 | geometry only: contour + homography / our line-based detector / corner CNN |
| classical | A1 → C1 background division → B1 Pan L0 (the published methods) |
| ours | our A → our C (`screen_adapted_full`) → our B (`text_l0_adapted`) |
| learned | A2 → C2 (`ai_deglare_v1`) → B2 (`ai_deblur`) |
| ours_noC / ours_noB | ours without the reflection step / without the deblurring step |
| ours_BthenC | our A → our B → our C (order ablation) |
| ours_Cre | our A → our C with its re-exposed output (`screen_adapted`) → our B |
| gt_corners | photo rectified with the true corners, nothing else (reference) |
| clean | the clean capture (`rec['ref']`, oracle reference) |

**Hand-off problem found on the real photos.** In `ours`, C stretches the page white to 255 and B's
clipped-pixel handling then ignores most of the page: B estimates a wrong kernel and draws every
stroke twice (CER 0.68 / 0.57 on the two sharp real photos, where A → C alone gives 0.009 / 0.006). Two
alternatives were added before any combo run: B before C (`ours_BthenC`) and C's photo-like output
before B (`ours_Cre`). `ours_Cre` was motivated by the real photos, so they are not independent
evidence for it.

**Decision rule, fixed before the test run:** the "ours" pipeline reported as headline is the one with
the lowest mean CER on the dev set; the full three-step chain is the best of the three orders on dev.
Every pipeline was then run once on test.

## Dev set (120 photos, train distribution; the numbers the choice was made on)
| pipeline | CER | median CER | wF1 | CER defocus | CER motion |
|---|---|---|---|---|---|
| none | 0.807 | 0.998 | 0.177 | 0.792 | 0.827 |
| A1 | 0.744 | 1.000 | 0.235 | 0.766 | 0.716 |
| ours_A | 0.512 | 0.475 | 0.449 | 0.552 | 0.462 |
| A2 | 0.508 | 0.452 | 0.462 | 0.500 | 0.519 |
| classical | 0.653 | 0.803 | 0.264 | 0.653 | 0.652 |
| ours | 0.819 | 0.819 | 0.048 | 0.837 | 0.796 |
| learned | 0.528 | 0.492 | 0.389 | 0.545 | 0.507 |
| ours_noC | 0.537 | 0.567 | 0.366 | 0.571 | 0.494 |
| ours_noB | 0.218 | 0.083 | 0.628 | 0.201 | 0.240 |
| ours_BthenC | 0.403 | 0.246 | 0.440 | 0.425 | 0.374 |
| ours_Cre | 0.278 | 0.128 | 0.567 | 0.252 | 0.312 |
| gt_corners | 0.439 | 0.299 | 0.504 | 0.449 | 0.426 |
| clean | 0.084 | 0.019 | 0.892 | 0.105 | 0.058 |

Dev picks **ours_noB** (A → C) overall and **ours_Cre** among the full three-step chains.

## Test set (60 photos)
| pipeline | CER | median CER | wF1 | CER defocus | CER motion |
|---|---|---|---|---|---|
| none | 0.837 | 1.000 | 0.163 | 0.830 | 0.845 |
| A1 | 0.786 | 1.000 | 0.196 | 0.784 | 0.788 |
| ours_A | 0.472 | 0.389 | 0.473 | 0.478 | 0.466 |
| A2 | 0.494 | 0.411 | 0.479 | 0.514 | 0.475 |
| classical | 0.680 | 0.789 | 0.210 | 0.611 | 0.749 |
| ours | 0.766 | 0.802 | 0.074 | 0.780 | 0.752 |
| learned | 0.636 | 0.927 | 0.320 | 0.660 | 0.612 |
| ours_noC | 0.484 | 0.445 | 0.412 | 0.492 | 0.476 |
| ours_noB | 0.214 | 0.100 | 0.625 | 0.174 | 0.254 |
| ours_BthenC | 0.338 | 0.203 | 0.484 | 0.365 | 0.311 |
| ours_Cre | 0.230 | 0.090 | 0.628 | 0.210 | 0.251 |
| gt_corners | 0.473 | 0.381 | 0.493 | 0.470 | 0.476 |
| clean | 0.062 | 0.011 | 0.911 | 0.023 | 0.101 |

Paired Wilcoxon tests on the 60 test photos (better/worse = photos where b has lower/higher CER):

| b vs a| CER a -> b (better/worse) | p | wF1 a -> b | p |
|---|---|---|---|---|
| ours_noB vs none | 0.837 -> 0.214 (59/1) | 2.1e-11 | 0.163 -> 0.625 | 4.6e-11 |
| ours_noB vs classical | 0.680 -> 0.214 (54/6) | 1.4e-09 | 0.210 -> 0.625 | 3.4e-09 |
| ours_noB vs learned | 0.636 -> 0.214 (53/6) | 1.1e-09 | 0.320 -> 0.625 | 8.2e-09 |
| ours_Cre vs classical | 0.680 -> 0.230 (54/6) | 1.7e-09 | 0.210 -> 0.628 | 3.3e-09 |
| ours_Cre vs learned | 0.636 -> 0.230 (50/10) | 7.9e-09 | 0.320 -> 0.628 | 6.5e-08 |
| ours_noB vs ours_Cre | 0.230 -> 0.214 (23/34) | 0.52 | 0.628 -> 0.625 | 0.093 |
| ours_Cre vs ours_BthenC | 0.338 -> 0.230 (43/14) | 0.00032 | 0.484 -> 0.628 | 7.2e-05 |
| ours_noB vs ours_A | 0.472 -> 0.214 (51/8) | 3.9e-09 | 0.473 -> 0.625 | 7.4e-07 |
| ours_noC vs ours_A | 0.472 -> 0.484 (16/19) | 0.69 | 0.473 -> 0.412 | 0.07 |
| classical vs A1 | 0.786 -> 0.680 (28/17) | 0.011 | 0.196 -> 0.210 | 0.69 |
| learned vs A2 | 0.494 -> 0.636 (24/29) | 0.099 | 0.479 -> 0.320 | 0.01 |

## Findings
- **Our A → C pipeline cuts the CER from 0.837 to 0.214** on photos with all three artifacts
  (59 of 60 better), far below the classical chain (0.680) and the learned chain (0.636), both
  p < 1e-8. The full three-step chain with the dev-chosen hand-off (`ours_Cre`, 0.230) is as good
  (vs A → C: p = 0.52).
- **The reflection step carries most of the gain inside the pipeline:** our A alone 0.472, A → C 0.214.
  Even rectifying with the true corners and nothing else gives only 0.473.
- **Deblurring does not help in the combined setting** (any order, dev and test, defocus and motion).
  On its own study B helps (results/blur/NOTES.md), on oracle-rectified photos. A likely reason, NOT
  verified: after rectifying a tilted photo, the blur is no longer the same everywhere (the far side
  is stretched more), while every deblurring method here fits one kernel per image. The blurry real
  close-up shows the same effect (sharp left half, blurred right half). Spatially varying kernels are
  the next step for B.
- **The order matters:** C's full-range output before B fails (`ours` 0.766); B before C (0.338) is
  worse than C's re-exposed output before B (0.230, p = 3e-4).
- The learned chain is worse than its geometry-only step (A2 0.494 → 0.636 CER, wF1 p = 0.01): the C2/B2
  networks, trained on single artifacts, do not transfer to the combined photos.
- Clean capture 0.062: the remaining gap to our best pipeline (0.214) is large; the median photo is
  much closer (0.100 vs 0.011) — a few failed detections or reading-order flips dominate the mean.

## Real photos (3, one light page P1; `results/real/pipeline.csv`)
| pipeline | IMG_8375 (≈25°) | IMG_8376 (frontal) | close-up, blur + lamp |
|---|---|---|---|
| none | 0.418 | 0.144 | 0.915 |
| classical | 0.166 | 0.095 | 0.136 |
| ours | 0.680 | 0.568 | 0.382 |
| learned | 0.008 | 0.013 | 0.827 |
| ours_noB | 0.009 | 0.006 | 0.181 |
| ours_BthenC | 0.009 | 0.006 | 0.175 |
| ours_Cre | 0.016 | 0.005 | 0.223 |

Too few photos for any statistics, and all on a light page, where the simulated studies already show
no advantage for our C over division. In the classical chain Pan L0 damages the two sharp photos
(geometry alone 0.008).

## Limitations
- Simulated photos only, apart from 3 real ones; the new capture set (capture_kit) is being shot.
- Tesseract noise and reading-order flips on sheet/terminal pages; wF1 is reported next to CER.
- The spatially varying blur explanation is a hypothesis.

## † Post hoc: NAFNet as the deblurring step (2026-12-06, Jiawei)
**Why post hoc.** Added after the blur study's TEST results showed the small NAFNet (`ai_deblur`) at least
as good as our L0 method (`text_l0_adapted`) and the only blind method with a significant gain on both page
polarities. Report it next to the protocol-clean headline (`ours_noB`), never in place of it.

**Pipelines** (`experiments/run_pipeline.py`): our A and our C with NAFNet (`B2`) in the three hand-offs used
for our L0 method: `ours_CB2` (A → C → B2), `ours_CreB2` (A → C re-exposed → B2), `ours_B2thenC` (A → B2 → C).
**Rule fixed before the dev run:** report the one with the lowest mean dev CER on test and on our photos.
Run with `run_pipeline.py combo --split dev --only ours_CB2 ours_CreB2 ours_B2thenC`, then
`combo --split test --only ours_CB2` and `real data/real/Zhuohan/* data/real/Yibo/* --screen mbp --only ours_CB2`
(logs `logs/pipeline_{dev,test,real}_B2.log`; rows merged into the existing CSVs, earlier rows unchanged).

Dev (120 photos): `ours_CB2` 0.213 CER / 0.655 wF1, `ours_CreB2` 0.215 / 0.658, `ours_B2thenC` 0.251 / 0.609
(for reference `ours_noB` 0.218 / 0.628, `ours_Cre` 0.278 / 0.567). Dev picks **`ours_CB2`**.

| comparison (paired Wilcoxon) | simulated test (60) CER | wF1 | our photos (96 readable eval.) CER | wF1 |
|---|---|---|---|---|
| ours_noB → ours_CB2 † | 0.214 → 0.219, 37 better / 18 worse, p = 0.04 | 0.625 → **0.651**, p = 7e-5 | 0.344 → **0.327**, 54 / 35, p = 0.01 | 0.636 → 0.633, p = 0.75 |
| ours_Cre → ours_CB2 † | 0.230 → 0.219, p = 0.26 | 0.628 → 0.651, p = 0.30 | 0.382 → 0.327, p = 0.14 | |

- **Small gain, one metric per data set:** on our photos the CER drops (p = 0.01, uncorrected), on the
  simulated test set the word F1 rises (p = 7e-5); the other metric does not move. On the simulated set
  the mean CER is slightly higher although more photos improve (a few large losses).
- Of the deblurring steps tried inside the pipeline, NAFNet is the only one that adds anything; our L0
  method adds nothing (`ours_noB` vs `ours_Cre`: p = 0.5 simulated, 0.7 real). NAFNet vs our L0 inside the
  pipeline is not significant (p = 0.26 / 0.14).
- Subsets of our photos (uncorrected, ours_noB → ours_CB2 CER): dark 0.307 → 0.302 (p = 0.07), light
  0.366 → 0.342 (p = 0.07), Yibo's (blurry) 0.470 → 0.456 (p = 0.04), Zhuohan's 0.218 → 0.198 (p = 0.22).
- Slides (Google Slides copy, slide 14) show it as "Ours + NAFNet †".

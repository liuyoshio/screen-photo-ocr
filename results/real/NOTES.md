# Real photos (all members) — notes

Code: `experiments/run_pipeline.py real ...` (runs every pipeline on our photos) and
`run_pipeline.py summary` (the tables below). Per-photo results: `results/real/pipeline.csv` (one row per
photo × pipeline); the three Oct 31 spot-check photos are in the same file (page P1) and in
`results/real/spot_check.csv`. Images of every stage: `scratch/pipeline/<photo stem>/` (disposable).
Logs: `logs/pipeline_real*.log`. Written 2026-12-05 (Jiawei).

## Data
- **Pages.** The 30 capture pages P01-P30 of `capture_kit/` (test-split text, every theme, 12 dark and 18
  light), shown full screen with `capture_kit/viewer.html` at the `mbp` shape (1512 × 982). The GT text is
  the page's text for that shape. P01-P06 are the **tuning** pages, P07-P30 the **evaluation** pages: all
  reported numbers use only P07-P30. Nothing was tuned on any of these photos so far.
- **Photos.** 120: two members × 30 pages × 2 shots, handheld, no tripod, no hand-marked corners.

  | member | phone | screen | photos | what they mostly show |
  |---|---|---|---|---|
  | Zhuohan (A) | iPhone 12 Pro Max, HEIC 4032 × 3024 | MacBook Pro 13″ (Touch Bar) | 60 (`data/real/Zhuohan/P<nn>_<k>`) | tilt, window reflections, desk-lamp spots, close-ups |
  | Yibo (B) | 48 MP iPhone, JPEG 5712 × 4284 | ROG 16″ 16:10 gaming laptop | 60 (`data/real/Yibo/p<nn>_0<k>`) | defocus, room light, keyboard in view |

  The page of each photo is identified automatically (`eval_photo.identify`, `--screen mbp`); the file
  names agree with the identified page for every photo. Originals are kept unchanged in `data/real/`
  (and in the team's Drive folder).
- **Unreadable photos.** A photo is *unreadable* if every pipeline has CER ≥ 0.9 (`UNREADABLE_CER`);
  it would be left out of the "readable" tables and of the paired tests. The rule was set after the
  first 50 photos had been scored and before the rest were. With all 15 pipelines no photo is unreadable
  (see Limitations), so every table below uses all 96 evaluation photos.
- Rectification uses the screen shape's aspect (the page fills the screen), as in `eval_photo.py`; no
  per-photo ground truth is used by any pipeline.

## Pipelines
As in `results/combo/NOTES.md` (none; A1 / ours_A / A2; classical, ours, learned; ours_noC, ours_noB,
ours_BthenC, ours_Cre), plus one artifact at a time after our A, so that each member's methods can be
compared on real photos with the same geometry:

| pipeline | steps |
|---|---|
| A_C1 / ours_noB / A_C2 | our A → C1 background division / our C (`screen_adapted_full`) / C2 U-Net (`ai_deglare_v1`) |
| A_B1 / ours_noC / A_B2 | our A → B1 Pan L0 (`text_l0`) / our B (`text_l0_adapted`) / B2 NAFNet (`ai_deblur`) |

## Results (evaluation pages P07-P30: 96 photos, all readable)
Tesseract CER (lower is better) and word F1, mean over photos. Our pipelines' straightening is our A
(`screen_adapted`) everywhere except in the classical and learned chains.

| pipeline | CER all (n=96) | CER Yibo (n=48) | CER Zhuohan (n=48) | CER dark (n=36) | CER light (n=60) | median CER | wF1 |
|---|---|---|---|---|---|---|---|
| none | 0.758 | 0.849 | 0.667 | 0.772 | 0.750 | 0.898 | 0.264 |
| A1 | 0.844 | 0.818 | 0.871 | 0.973 | 0.767 | 1.000 | 0.182 |
| ours_A | 0.563 | 0.672 | 0.455 | 0.478 | 0.615 | 0.697 | 0.463 |
| A2 | 0.619 | 0.732 | 0.506 | 0.588 | 0.637 | 0.730 | 0.432 |
| classical | 0.792 | 0.731 | 0.853 | 0.961 | 0.690 | 0.894 | 0.135 |
| ours | 0.721 | 0.733 | 0.709 | 0.878 | 0.627 | 0.793 | 0.167 |
| learned | 0.652 | 0.775 | 0.529 | 0.534 | 0.723 | 0.741 | 0.317 |
| ours_noC | 0.529 | 0.625 | 0.433 | 0.480 | 0.559 | 0.633 | 0.407 |
| ours_noB | 0.344 | 0.470 | 0.218 | 0.307 | 0.366 | 0.212 | 0.636 |
| ours_BthenC | 0.442 | 0.503 | 0.381 | 0.402 | 0.467 | 0.405 | 0.453 |
| ours_Cre | 0.382 | 0.480 | 0.284 | 0.410 | 0.366 | 0.310 | 0.486 |
| A_C1 | 0.469 | 0.570 | 0.368 | 0.717 | 0.321 | 0.509 | 0.461 |
| A_C2 | 0.560 | 0.746 | 0.373 | 0.459 | 0.620 | 0.749 | 0.426 |
| A_B1 | 0.668 | 0.676 | 0.661 | 0.682 | 0.660 | 0.792 | 0.245 |
| A_B2 | 0.547 | 0.661 | 0.432 | 0.431 | 0.616 | 0.610 | 0.477 |

All 120 photos (tuning pages included) give the same ranking:

| pipeline | CER all (n=120) | CER Yibo (n=60) | CER Zhuohan (n=60) | CER dark (n=48) | CER light (n=72) | median CER | wF1 |
|---|---|---|---|---|---|---|---|
| none | 0.703 | 0.799 | 0.608 | 0.708 | 0.701 | 0.805 | 0.311 |
| A1 | 0.850 | 0.815 | 0.885 | 0.980 | 0.764 | 1.000 | 0.171 |
| ours_A | 0.520 | 0.613 | 0.428 | 0.446 | 0.569 | 0.507 | 0.493 |
| A2 | 0.587 | 0.686 | 0.487 | 0.551 | 0.610 | 0.647 | 0.453 |
| classical | 0.808 | 0.756 | 0.859 | 0.971 | 0.699 | 0.951 | 0.126 |
| ours | 0.723 | 0.727 | 0.718 | 0.891 | 0.611 | 0.793 | 0.162 |
| learned | 0.626 | 0.750 | 0.503 | 0.495 | 0.714 | 0.714 | 0.340 |
| ours_noC | 0.505 | 0.566 | 0.444 | 0.476 | 0.524 | 0.579 | 0.422 |
| ours_noB | 0.310 | 0.424 | 0.196 | 0.294 | 0.321 | 0.159 | 0.654 |
| ours_BthenC | 0.412 | 0.455 | 0.369 | 0.411 | 0.413 | 0.353 | 0.470 |
| ours_Cre | 0.361 | 0.436 | 0.286 | 0.409 | 0.329 | 0.271 | 0.499 |
| A_C1 | 0.439 | 0.534 | 0.344 | 0.677 | 0.281 | 0.408 | 0.470 |
| A_C2 | 0.520 | 0.694 | 0.346 | 0.426 | 0.583 | 0.571 | 0.457 |
| A_B1 | 0.641 | 0.630 | 0.651 | 0.686 | 0.610 | 0.752 | 0.264 |
| A_B2 | 0.490 | 0.588 | 0.392 | 0.393 | 0.555 | 0.495 | 0.515 |

Paired Wilcoxon tests on the 96 evaluation photos (`run_pipeline.py summary`):

| a | b | n | mean a | mean b | mean diff | b better / tie / worse | Wilcoxon p |
|---|---|---|---|---|---|---|---|
| none | ours_A | 96 | 0.758 | 0.563 | -0.194 | 64 / 13 / 19 | 6.4e-08 |
| A1 | ours_A | 96 | 0.844 | 0.563 | -0.281 | 64 / 8 / 24 | 1.4e-07 |
| A2 | ours_A | 96 | 0.619 | 0.563 | -0.055 | 48 / 15 / 33 | 0.0099 |
| none | A2 | 96 | 0.758 | 0.619 | -0.139 | 59 / 16 / 21 | 1.3e-05 |
| ours_A | A_C1 | 96 | 0.563 | 0.469 | -0.094 | 58 / 3 / 35 | 0.02 |
| ours_A | ours_noB | 96 | 0.563 | 0.344 | -0.220 | 71 / 4 / 21 | 1.2e-10 |
| ours_A | A_C2 | 96 | 0.563 | 0.560 | -0.004 | 49 / 8 / 39 | 0.5 |
| A_C1 | ours_noB | 96 | 0.469 | 0.344 | -0.125 | 56 / 7 / 33 | 0.00055 |
| A_C2 | ours_noB | 96 | 0.560 | 0.344 | -0.216 | 68 / 6 / 22 | 4e-10 |
| ours_A | A_B1 | 96 | 0.563 | 0.668 | +0.105 | 28 / 12 / 56 | 0.0035 |
| ours_A | ours_noC | 96 | 0.563 | 0.529 | -0.034 | 32 / 38 / 26 | 0.2 |
| ours_A | A_B2 | 96 | 0.563 | 0.547 | -0.017 | 45 / 17 / 34 | 0.08 |
| A_B1 | ours_noC | 96 | 0.668 | 0.529 | -0.139 | 68 / 8 / 20 | 3.4e-07 |
| A_B2 | ours_noC | 96 | 0.547 | 0.529 | -0.017 | 40 / 9 / 47 | 0.85 |
| classical | ours_noB | 96 | 0.792 | 0.344 | -0.448 | 83 / 0 / 13 | 2.3e-14 |
| learned | ours_noB | 96 | 0.652 | 0.344 | -0.308 | 83 / 1 / 12 | 5e-14 |
| none | ours_noB | 96 | 0.758 | 0.344 | -0.414 | 85 / 2 / 9 | 1.3e-15 |
| ours_noB | ours_Cre | 96 | 0.344 | 0.382 | +0.038 | 51 / 5 / 40 | 0.71 |
| ours_noB | ours | 96 | 0.344 | 0.721 | +0.377 | 18 / 9 / 69 | 2.7e-12 |
| ours_noB | ours_BthenC | 96 | 0.344 | 0.442 | +0.098 | 22 / 34 / 40 | 0.0001 |
| classical | learned | 96 | 0.792 | 0.652 | -0.140 | 56 / 3 / 37 | 0.0084 |

Subsets (paired Wilcoxon on the same 96 photos; also printed by `run_pipeline.py summary`):

| subset | comparison | CER a → b | b better / worse | p |
|---|---|---|---|---|
| dark pages (36) | A_C1 → ours_noB | 0.717 → 0.307 | 35 / 0 | 5.8e-11 |
| dark pages (36) | A_C2 → ours_noB | 0.459 → 0.307 | 26 / 9 | 1.3e-04 |
| dark pages (36) | ours_A → A_C1 | 0.478 → 0.717 | 11 / 24 | 9.0e-04 |
| light pages (60) | A_C1 → ours_noB | 0.321 → 0.366 | 21 / 33 | 0.023 |
| light pages (60) | ours_A → A_C1 | 0.615 → 0.321 | 47 / 11 | 9.4e-08 |
| light, no sheet (48) | A_C1 → ours_noB | 0.228 → 0.258 | 15 / 28 | 0.017 |
| Yibo's photos (48) | ours_A → ours_noC | 0.672 → 0.625 | 16 / 11 | 0.065 |
| Yibo's photos (48) | ours_A → A_B2 | 0.672 → 0.661 | 18 / 15 | 0.35 |
| Yibo's photos (48) | A_B1 → ours_noC | 0.676 → 0.625 | 30 / 10 | 0.0086 |
| dark pages (36) | ours_A → A_B2 | 0.478 → 0.431 | 23 / 11 | 0.046 (uncorrected) |

## Findings
- **Combined (all artifacts the photos happen to have).** Our A → C is the best pipeline on real photos
  too: CER 0.758 → 0.344 (85 of 96 photos better than no correction), far below the classical chain
  (0.792, which is no better than nothing) and the learned chain (0.652), both p < 1e-13. The pipeline
  was chosen on the simulated dev set before any real photo was run. Adding our B after C
  (`ours_Cre`, 0.382) or before it (`ours_BthenC`, 0.442) does not help; feeding C's full-range output
  to B (`ours`, 0.721) fails, as on the simulated photos.
- **A, perspective.** Our line-based detector is the best detector on real photos (0.563 vs CNN 0.619,
  p = 0.01; contours 0.844, worse than no correction 0.758). The contour detector often locks onto a
  smaller rectangle (the Touch Bar, the page area inside a window). The CNN is better on some photos
  (`report/final/panels/detect_A1.jpg`). Without hand-marked corners there is no detection-success rate
  and no best case for the real photos.
- **C, reflections and uneven light.** After our A, our C is best (0.344; division 0.469, p = 5.5e-4;
  U-Net 0.560, p = 4e-10). The split by polarity reproduces the simulated finding: on dark pages division
  destroys the page (worse than no C step; ours better on 35 of 36), on light pages division is slightly
  better than ours (0.321 vs 0.366, p = 0.02; also without spreadsheets). The U-Net, trained on simulated
  photos, does not change real photos on average (0.560 vs 0.563, p = 0.5).
- **B, blur.** No B method helps significantly after our A (ours 0.529, p = 0.2; NAFNet 0.547, p = 0.08),
  including on Yibo's defocused photos (0.672 → 0.625, p = 0.065). The published L0 method makes the
  photos worse (0.668, p = 0.0035); our adapted version does not. A likely reason, not verified: after
  rectification the blur varies over the page (`report/final/panels/strip_B_*.jpg`: the top lines get
  sharper, the lower ones do not), while every method fits one kernel per image.
- **Sim-to-real gap.** Simulated combo test: 0.837 → 0.214 (−74%); real: 0.758 → 0.344 (−55%). The real
  photos are harder (Yibo's defocused photos: 0.849 with no correction), but the rankings hold: our A and our C
  beat the classical and learned methods, and B does not help. One nuance: on light pages division is
  slightly better than our C on real photos, and as good as ours in simulation.

## Limitations
- Two phones, two screens (both matte laptop screens), two photographers; Yibo's photos are mostly
  defocus, Zhuohan's mostly tilt and reflections, so the members' subsets are confounded with the
  devices. Jiawei's photos (reflection conditions) were not taken.
- No hand-marked corners: no detection accuracy and no oracle reference on real photos.
- The examples in the deck are picked by rules written in `report/final/make_panels.py`; the B rule
  (blurred but partly readable photos) was chosen after looking at the list of Yibo's photos, because
  the median of all his photos was a sharp photo that shows no blur.
- The unreadable-photo rule depends on the set of pipelines: with the four single-artifact pipelines
  added, the one photo that was unreadable (Yibo/p19_01) reaches 0.88 with division and counts as readable.
- Tesseract only; EasyOCR was not run on the real photos.

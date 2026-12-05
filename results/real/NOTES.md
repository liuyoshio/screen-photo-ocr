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
  it is left out of the "readable" tables and of the paired tests. The rule was set after the first 50
  photos had been scored and before the rest were. One photo is unreadable: Yibo/p19_01 (strong
  defocus). The "all photos" table keeps it, and no ranking changes between the two tables.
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

RESULTS_PLACEHOLDER

"""Second round of comparison panels after the review (scratch; run from the repo root).

- A: rectified outputs are shown whole (fit with padding, no crop); the real row uses the tilted photo IMG_8375.
- C: a second simulated row picked by a fixed rule against the strongest classical baseline (homomorphic):
  among the 14 dark pages where homomorphic is worse than ours by more than 0.1 CER, the page with the median
  gain (exact tie glare_0082 / glare_0124, broken by the stronger artifact -> glare_0082, ceiling 0.35).
- C real row: crop of the lamp-spot region, where the methods differ.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.getcwd())
from screenocr import datasets as D, evalkit as E  # noqa: E402
from screenocr.methods import illumination as G, perspective as P  # noqa: E402

OUT = os.path.join('scratch', 'deck_panels')  # disposable; uploaded to the deck by hand
os.makedirs(OUT, exist_ok=True)
PW, PH = 600, 385
PAD = (236, 239, 243)  # the slide's light background, so the padding reads as empty space


def to_rgb(img):
    return cv2.cvtColor(img, cv2.COLOR_GRAY2RGB) if img.ndim == 2 else img


def cover(img, box=None):
    if box:
        img = img[box[1]:box[3], box[0]:box[2]]
    h, w = img.shape[:2]
    a = PW / PH
    if w / h > a:
        nw = round(h * a)
        img = img[:, (w - nw) // 2:(w - nw) // 2 + nw]
    else:
        nh = round(w / a)
        img = img[(h - nh) // 2:(h - nh) // 2 + nh]
    return cv2.resize(img, (PW, PH), interpolation=cv2.INTER_AREA)


def fit(img):
    h, w = img.shape[:2]
    s = min(PW / w, PH / h)
    r = cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    out = np.full((PH, PW, 3), PAD, np.uint8)
    y, x = (PH - r.shape[0]) // 2, (PW - r.shape[1]) // 2
    out[y:y + r.shape[0], x:x + r.shape[1]] = r
    return out


def save(name, rgb, how='cover', box=None):
    rgb = to_rgb(rgb)
    img = fit(rgb) if how == 'fit' else cover(rgb, box)
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(name)


def real(photo, f):
    return cv2.imread(f'scratch/real_check/{photo}/{f}')[..., ::-1]


# A, simulated persp_0091: rectified outputs whole
rec = D.load('persp_0091')
for name, fn in (('a_sim_contour', P.baseline_contour), ('a_sim_ours', P.screen_adapted), ('a_sim_cnn', P.ai_cornernet)):
    save(name + '2', E.rectify_from(rec['photo'], fn(rec['photo'])), 'fit')
save('a_sim_oracle2', D.oracle_rectified(rec), 'fit')

# A, real tilted photo IMG_8375
save('a_r75_none', real('IMG_8375', 'none.jpg'))
for name, f in (('a_r75_contour', 'baseline_contour.jpg'), ('a_r75_ours', 'screen_adapted.jpg'), ('a_r75_cnn', 'ai_cornernet.jpg')):
    save(name, real('IMG_8375', f), 'fit')

# C, second simulated row: glare_0082
rec = D.load('glare_0082')
img = D.oracle_rectified(rec)
box_c = (0, 60, 960, 676)  # the terminal text starts at the left edge
save('c_s82_none', img, box=box_c)
save('c_s82_div', G.bg_divide(img), box=box_c)
save('c_s82_homo', G.homomorphic(img), box=box_c)
save('c_s82_ours', G.screen_adapted_full(img), box=box_c)
save('c_s82_net', G.ai_deglare_v1(img), box=box_c)

# C, real close-up: the lamp-spot region
box_s = (420, 230, 1000, 602)
for name, f in (('c_rs_none', 'screen_adapted.jpg'), ('c_rs_div', 'screen_adapted+bg_divide.jpg'),
                ('c_rs_homo', 'screen_adapted+homomorphic.jpg'), ('c_rs_ours', 'screen_adapted+screen_adapted_full.jpg'),
                ('c_rs_net', 'screen_adapted+ai_deglare_v1.jpg')):
    save(name, real('img_20261031_224210', f), box=box_s)

# After the fill fix (screen_adapted_full_fill_obs, chosen on train/dev photos by
# experiments/glare_fill_tuning.py, see results/glare/NOTES.md 4.8): on dark pages it is identical to
# screen_adapted_full, so only the real (light-page) panel changes.
save('c_rs_ours_obs', real('img_20261031_224210', 'screen_adapted+screen_adapted_full_fill_obs.jpg'), box=box_s)

# After the lamp-spot fix (screen_adapted_full_flat, flat background closing; chosen on train/dev photos by
# experiments/glare_spot_tuning.py, see results/glare/NOTES.md 4.9): the real panel shows this variant.
save('c_rs_ours_flat', real('img_20261031_224210', 'screen_adapted+screen_adapted_full_flat.jpg'), box=box_s)

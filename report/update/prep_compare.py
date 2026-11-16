"""Comparison panels for the results slides (scratch; run from the repo root, after eval_photo.py).

Simulated examples, chosen by a fixed rule: among dark pages of each test set, the sample whose CER gain of
our modified method over the original classical method is closest to the median gain (ties: stronger
artifact, then lower id) -> persp_0091, blur_0097, glare_0003. Panel CERs are read from the test CSVs.
Real row: the blurry close-up img_20261031_224210 (results/real/spot_check.csv).
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.getcwd())
from screenocr import datasets as D, evalkit as E  # noqa: E402
from screenocr.methods import deblur as B, illumination as G, perspective as P  # noqa: E402

OUT = os.path.join('scratch', 'deck_panels')  # disposable; uploaded to the deck by hand
os.makedirs(OUT, exist_ok=True)
REAL = 'scratch/real_check/img_20261031_224210/'
PW, PH = 600, 385  # panel size (shown at about 187 x 120 on the slide)


def cover(img, box=None):
    """Optional crop box (x0, y0, x1, y1), then a centre crop to the panel aspect, then resize."""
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


def save(name, rgb, box=None):
    if rgb.ndim == 2:  # gray outputs (bg_divide, homomorphic): no channel flip, it would mirror the image
        rgb = cv2.cvtColor(rgb, cv2.COLOR_GRAY2RGB)
    cv2.imwrite(os.path.join(OUT, name + '.jpg'), cover(rgb, box)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(name)


def real(f):
    return cv2.imread(REAL + f)[..., ::-1]


# A, simulated: persp_0091 (terminal, 45 deg)
rec = D.load('persp_0091')
save('a_sim_none', rec['photo'])
for name, fn in (('a_sim_contour', P.baseline_contour), ('a_sim_ours', P.screen_adapted), ('a_sim_cnn', P.ai_cornernet)):
    save(name, E.rectify_from(rec['photo'], fn(rec['photo'])))
save('a_sim_oracle', D.oracle_rectified(rec))

# B, simulated: blur_0097 (code_dark, 13 px shake); a crop of the text so the blur is visible
rec = D.load('blur_0097')
img = D.oracle_rectified(rec)
box_b = (60, 90, 660, 475)
save('b_sim_none', img, box_b)
save('b_sim_pan', B.text_l0(img), box_b)
save('b_sim_ours', B.text_l0_adapted(img), box_b)
save('b_sim_net', B.ai_deblur(img), box_b)
save('b_sim_oracle', B.oracle_l0(img, rec), box_b)

# C, simulated: glare_0003 (code_dark, haze)
rec = D.load('glare_0003')
img = D.oracle_rectified(rec)
box_c = (40, 60, 1000, 676)
save('c_sim_none', img, box_c)
save('c_sim_div', G.bg_divide(img), box_c)
save('c_sim_homo', G.homomorphic(img), box_c)
save('c_sim_ours', G.screen_adapted_full(img), box_c)
save('c_sim_net', G.ai_deglare_v1(img), box_c)

# real close-up, from the spot-check outputs
save('a_real_none', real('none.jpg'))
save('a_real_contour', real('baseline_contour.jpg'))
save('a_real_ours', real('screen_adapted.jpg'))
save('a_real_cnn', real('ai_cornernet.jpg'))
box_r = (110, 400, 710, 785)
save('b_real_none', real('screen_adapted.jpg'), box_r)
save('b_real_pan', real('screen_adapted+text_l0.jpg'), box_r)
save('b_real_ours', real('screen_adapted+text_l0_adapted.jpg'), box_r)
save('b_real_net', real('screen_adapted+ai_deblur.jpg'), box_r)
save('c_real_none', real('screen_adapted.jpg'))
save('c_real_div', real('screen_adapted+bg_divide.jpg'))
save('c_real_homo', real('screen_adapted+homomorphic.jpg'))
save('c_real_ours', real('screen_adapted+screen_adapted_full.jpg'))
save('c_real_net', real('screen_adapted+ai_deglare_v1.jpg'))

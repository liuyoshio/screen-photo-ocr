"""Teaser figure for the proposal: one simulated phone photo per artifact (test split)."""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from screenocr import datasets as D  # noqa: E402

PANELS = [
    ('persp_0010', 'raw', '(a) Perspective, 30° tilt (dark theme)'),
    ('blur_0007', 'rect', '(b) Camera shake, 13 px'),
    ('glare_0010', 'full', '(c) Window reflection'),
]

fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.0))
for ax, (sid, mode, title) in zip(axes, PANELS):
    rec = D.load(sid)
    img = rec['photo'] if mode == 'raw' else D.oracle_rectified(rec)  # 'full'/'rect': screen only
    if mode == 'rect':  # zoom on the upper-left text so the artifact is visible at print size
        h, w = img.shape[:2]
        img = img[: h // 2, : w // 2]
    ax.imshow(img)
    ax.set_title(title, fontsize=10)
    ax.axis('off')
plt.tight_layout(pad=0.6)
out = os.path.join(os.path.dirname(__file__), 'figs', 'teaser.pdf')
plt.savefig(out, dpi=200)
plt.savefig(out.replace('.pdf', '.png'), dpi=110)
print(out)

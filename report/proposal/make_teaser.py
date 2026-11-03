"""Teaser figure for the proposal: one phone photo per artifact. (a) is one of our own iPhone photos
(figs/real_IMG_8375.jpg, a 1600-px copy of IMG_8375.HEIC); (b) and (c) are simulated test photos."""
import os
import sys

import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['pdf.fonttype'] = 42  # TrueType instead of Type 3 fonts (PDF compliance checkers)
matplotlib.rcParams['font.family'] = 'serif'  # Times, to match the body text
matplotlib.rcParams['font.serif'] = ['Times New Roman', 'STIXGeneral', 'DejaVu Serif']
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from screenocr import datasets as D  # noqa: E402

# (sample id or image file, image, title); 'real' = our own photo in figs/, 'raw' = simulated camera
# photo, 'crop' = upper-left quarter of the rectified screen, 'rect' = whole rectified screen
PANELS = [
    ('real_IMG_8375.jpg', 'real', '(a) Perspective (our photo)'),
    ('blur_0007', 'crop', '(b) Camera shake, 13 px'),
    ('glare_0010', 'rect', '(c) Window reflection'),
]


def to_aspect(img, aspect=1.5):
    """Centre-crop to a common aspect ratio so that the three panels and their titles line up."""
    h, w = img.shape[:2]
    if w / h > aspect:
        nw = int(round(h * aspect))
        x0 = (w - nw) // 2
        return img[:, x0:x0 + nw]
    nh = int(round(w / aspect))
    y0 = (h - nh) // 2
    return img[y0:y0 + nh]


# sized for a full-width (7 in) figure in the two-column ICASSP layout, so text stays >= 9 pt
fig, axes = plt.subplots(1, 3, figsize=(7.0, 1.85))
for ax, (sid, mode, title) in zip(axes, PANELS):
    if mode == 'real':
        img = plt.imread(os.path.join(os.path.dirname(__file__), 'figs', sid))
    else:
        rec = D.load(sid)
        img = rec['photo'] if mode == 'raw' else D.oracle_rectified(rec)
    if mode == 'crop':  # zoom on the upper-left text so the artifact is visible at print size
        h, w = img.shape[:2]
        img = img[: h // 2, : w // 2]
    ax.imshow(to_aspect(img))
    ax.set_title(title, fontsize=10.5)
    ax.axis('off')
plt.tight_layout(pad=0.3, w_pad=0.4)
out = os.path.join(os.path.dirname(__file__), 'figs', 'teaser.pdf')
plt.savefig(out, dpi=200, bbox_inches='tight', pad_inches=0.02)
plt.savefig(out.replace('.pdf', '.png'), dpi=110, bbox_inches='tight', pad_inches=0.02)
print(out)

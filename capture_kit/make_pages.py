"""Render a few text pages to show full-screen and photograph by hand (real-photo spot check).

Pages use the test split's text sources and fonts, a seed namespace that cannot collide with the
synthetic data, and the aspect ratio of each screen of the development Mac, so the page fills the
screen exactly. Output: capture_kit/pages/<screen>/<page>.png + .json (GT text and lines).

    python capture_kit/make_pages.py
"""
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from screenocr import render  # noqa: E402

SCREENS = {'mbp': (1512, 982), 'dell': (1600, 900)}  # MacBook Pro 14" built-in, DELL S2725QC (2560x1440 UI)
PAGES = {'P1': 'doc_light', 'P2': 'code_dark'}
SEED0 = 7_000_000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pages')

for screen, res in SCREENS.items():
    os.makedirs(os.path.join(OUT, screen), exist_ok=True)
    for k, (pid, theme) in enumerate(PAGES.items()):
        img, meta = render.render_page(SEED0 + k, 'test', theme=theme, res=res)
        base = os.path.join(OUT, screen, pid)
        cv2.imwrite(base + '.png', img[..., ::-1])
        meta.update(page_id=pid, screen=screen)
        with open(base + '.json', 'w') as f:
            json.dump(meta, f, indent=1)
        print(f'{screen}/{pid}: {theme}, {res[0]}x{res[1]}, font {os.path.basename(meta["font"])} {meta["font_size"]}px, '
              f'{len(meta["lines"])} lines')

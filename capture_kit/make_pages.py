"""Render the text pages we show full-screen and photograph (real-photo data, docs/STATUS.md task 1).

Pages use the test split's text sources and fonts and a seed namespace that cannot collide with the
synthetic data. Each page is rendered once per screen shape, so that it fills the screen exactly. A
page id has the same source text on every shape, but a taller shape shows more of it, so a photo must
be scored against the shape it was shown in (eval_photo.py --screen).

    python capture_kit/make_pages.py                      # all screen shapes below
    python capture_kit/make_pages.py --screen mine 1470x956   # add your own screen shape

Output, per screen shape:
  capture_kit/pages/<screen>/<page>.png + .json   (GT text, lines and their boxes, theme, polarity)
  capture_kit/pages/manifest.js                   (page list for capture_kit/viewer.html)

Pages:
  P1, P2     the two spot-check pages of Oct 31 (doc_light, code_dark); kept unchanged.
  P01..P30   the capture set: every theme, 12 dark and 18 light pages, light and dark interleaved.
             P01..P06 are the TUNING pages (methods may be adapted on photos of them);
             P07..P30 are the EVALUATION pages (reported numbers only). See capture_kit/PROTOCOL.md.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np
from rapidfuzz import fuzz

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from screenocr import metrics as M, render  # noqa: E402

# Screen shapes (logical resolution of the page; the viewer scales it to the full screen). The fonts are
# sized for 1440-1600 px wide pages, so do not render at Retina / 4K native resolution.
SCREENS = {
    'mbp': (1512, 982),     # MacBook Pro 14"/16", MacBook Air (aspect about 1.54)
    'dell': (1600, 900),    # 16:9 monitors and laptops
    'r16x10': (1440, 900),  # 16:10 laptops and monitors
    'r3x2': (1500, 1000),   # 3:2 laptops (Surface, Framework)
}
SPOT = {'P1': 'doc_light', 'P2': 'code_dark'}
SPOT_SEED0 = 7_000_000
SET_SEED0 = 7_100_000
TUNING = [f'P{i:02d}' for i in range(1, 7)]
# 30 pages: (theme, wanted polarity). Slides are dark or light at random; a seed is picked to get the
# wanted one. Light and dark alternate so that any run of consecutive pages mixes both.
PLAN = ([('doc_light', 'light'), ('code_dark', 'dark'), ('web_light', 'light'), ('terminal', 'dark'),
         ('slide', 'light'), ('slide', 'dark')] +                                    # P01-P06 tuning
        [('code_light', 'light'), ('code_dark', 'dark'), ('sheet', 'light'), ('slide', 'dark'),
         ('doc_light', 'light'), ('terminal', 'dark'), ('web_light', 'light'), ('code_dark', 'dark'),
         ('slide', 'light'), ('terminal', 'dark'), ('code_light', 'light'), ('slide', 'dark'),
         ('sheet', 'light'), ('code_dark', 'dark'), ('doc_light', 'light'), ('terminal', 'dark'),
         ('web_light', 'light'), ('code_dark', 'dark'), ('code_light', 'light'), ('sheet', 'light'),
         ('doc_light', 'light'), ('slide', 'light'), ('web_light', 'light'), ('code_light', 'light')])
MAX_OVERLAP = 76   # rapidfuzz token_set_ratio between two pages' GT texts (unrelated pages score about 60-73)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pages')


def polarity(img):
    """'dark' if the page background (median grey level) is dark; the threshold of results/glare/NOTES.md."""
    return 'dark' if np.median(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)) < 110 else 'light'


def pick_seeds():
    """One seed per page of PLAN, the same for every screen shape (the page's random draws do not depend
    on the resolution when it is given), chosen so that the page has the wanted polarity and its text is
    clearly different from every page chosen before (the test corpus is small, and two pages drawn from
    the same module would make a photo's page ambiguous for experiments/eval_photo.py)."""
    texts = [M.normalize(render.render_page(SPOT_SEED0 + k, 'test', theme=t, res=SCREENS['dell'])[1]['text'])
             for k, t in enumerate(SPOT.values())]
    seeds, s = [], SET_SEED0
    for theme, want in PLAN:
        while True:
            img, meta = render.render_page(s, 'test', theme=theme, res=SCREENS['dell'])
            s += 1
            txt = M.normalize(meta['text'])
            if polarity(img) == want and all(fuzz.token_set_ratio(txt, t) < MAX_OVERLAP for t in texts):
                seeds.append(s - 1)
                texts.append(txt)
                break
    return seeds


def save(screen, pid, img, meta):
    base = os.path.join(OUT, screen, pid)
    cv2.imwrite(base + '.png', img[..., ::-1])
    meta.update(page_id=pid, screen=screen, polarity=polarity(img), subset='tuning' if pid in TUNING else
                ('spot' if pid in SPOT else 'evaluation'))
    with open(base + '.json', 'w') as f:
        json.dump(meta, f, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--screen', nargs=2, metavar=('NAME', 'WxH'), help='also render for this screen shape')
    a = ap.parse_args()
    if a.screen:
        w, h = (int(v) for v in a.screen[1].lower().split('x'))
        SCREENS[a.screen[0]] = (w, h)
    seeds = pick_seeds()
    manifest = {}
    for screen, res in SCREENS.items():
        os.makedirs(os.path.join(OUT, screen), exist_ok=True)
        for k, (pid, theme) in enumerate(SPOT.items()):
            img, meta = render.render_page(SPOT_SEED0 + k, 'test', theme=theme, res=res)
            save(screen, pid, img, meta)
        ids = []
        for i, ((theme, want), seed) in enumerate(zip(PLAN, seeds), 1):
            pid = f'P{i:02d}'
            img, meta = render.render_page(seed, 'test', theme=theme, res=res)
            assert polarity(img) == want, (screen, pid)
            meta['seed'] = seed
            save(screen, pid, img, meta)
            ids.append(pid)
        manifest[screen] = {'res': list(res), 'pages': ids}
        print(f'{screen} {res[0]}x{res[1]}: P1, P2, P01-P{len(ids):02d}')
    # merge with an existing manifest, so a later --screen run keeps the other shapes
    mpath = os.path.join(OUT, 'manifest.js')
    if os.path.exists(mpath):
        old = json.loads(open(mpath).read().split('=', 1)[1].rstrip().rstrip(';'))
        manifest = old | manifest
    with open(mpath, 'w') as f:
        f.write('window.PAGES = ' + json.dumps(manifest, indent=1) + ';\n')
    dark = sum(w == 'dark' for _, w in PLAN)
    print(f'{len(PLAN)} pages ({dark} dark), tuning {TUNING[0]}-{TUNING[-1]}, seeds {seeds[0]}..{seeds[-1]}')


if __name__ == '__main__':
    main()

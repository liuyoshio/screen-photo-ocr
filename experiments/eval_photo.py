"""Spot-check real phone photos of the capture_kit pages: detect the screen, rectify, enhance, OCR.

    python experiments/eval_photo.py <photo> [<photo> ...] [--screen mbp|dell|r16x10|r3x2] [--page capture_kit/pages/mbp/P1.json] [--quick]

Without --page the page is identified automatically (OCR text match plus text-layout match, see
identify()) among the pages of --screen, or of all screen shapes. Always pass --screen for the
capture-set photos: a page shows more lines on taller shapes, so the shape decides the GT text.
HEIC photos are converted with macOS `sips`; EXIF orientation is applied; the photo is resized to
2400 px on the long side (the simulator's camera scale) before detection.

For each photo it prints Tesseract CER / word-F1 for:
  none (raw photo) · baseline_contour / screen_adapted / hybrid / ai_cornernet (blind detection + rectification)
  · after screen_adapted rectification: illumination (bg_divide, homomorphic, screen_adapted_full, ai_deglare_v1)
    and, unless --quick, deblurring (text_l0, text_l0_adapted, ai_deblur).
Outputs: results/real/spot_check.csv (one row per photo x method, appended / updated) and
scratch/real_check/<photo stem>/ (detected quadrilaterals, rectified and enhanced images).
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from rapidfuzz import fuzz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from screenocr import evalkit as E, metrics as M, ocr  # noqa: E402
from screenocr import simulate as S  # noqa: E402
from screenocr.methods import deblur as B, illumination as G, perspective as P  # noqa: E402

PAGES = os.path.join(ROOT, 'capture_kit', 'pages')
OUT_CSV = os.path.join(ROOT, 'results', 'real', 'spot_check.csv')
WORK = os.path.join(ROOT, 'scratch', 'real_check')
DETECTORS = ['baseline_contour', 'screen_adapted', 'hybrid', 'ai_cornernet']
ENHANCE = [('bg_divide', G.bg_divide), ('homomorphic', G.homomorphic), ('screen_adapted_full', G.screen_adapted_full),
           ('screen_adapted_full_fill_none', G.screen_adapted_full_fill_none),
           ('screen_adapted_full_fill_obs', G.screen_adapted_full_fill_obs),
           ('screen_adapted_full_flat', G.screen_adapted_full_flat), ('ai_deglare_v1', G.ai_deglare_v1)]
DEBLUR = [('text_l0', B.text_l0), ('text_l0_adapted', B.text_l0_adapted), ('ai_deblur', B.ai_deblur)]


def load_photo(path):
    """RGB uint8, EXIF orientation applied; HEIC via macOS sips."""
    src = path
    if path.lower().endswith(('.heic', '.heif')):
        src = os.path.join(tempfile.mkdtemp(), os.path.splitext(os.path.basename(path))[0] + '.jpg')
        subprocess.run(['sips', '-s', 'format', 'jpeg', path, '--out', src], check=True, capture_output=True)
    img = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    return np.asarray(img)


def to_camera_scale(img, long_side=2400):
    h, w = img.shape[:2]
    s = long_side / max(h, w)
    return cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA), s


def all_pages():
    pages = []
    for f in sorted(glob.glob(os.path.join(PAGES, '*', '*.json'))):
        pages.append(json.load(open(f)) | {'json': f})
    return pages


_LAYOUTS = {}


def layout(img):
    """Where the text is: local grey-level standard deviation on a coarse grid, standardised. It does not
    depend on the page polarity and survives blur and reflections, which make OCR unreadable."""
    g = img.astype(np.float32)
    if g.ndim == 3:
        g = cv2.cvtColor(g, cv2.COLOR_RGB2GRAY)
    g = cv2.resize(g, (768, 480), interpolation=cv2.INTER_AREA)
    m = cv2.blur(g, (9, 9))
    s = np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - m * m, 0))
    s = cv2.resize(s, (192, 120), interpolation=cv2.INTER_AREA)
    return (s - s.mean()) / (s.std() + 1e-6)


def identify(photo, pages):
    """Best-matching page, by two cues added together: the OCR text of the photo fuzzy-matched against
    each page's GT text (token-set ratio / 100), and the correlation of the text layout of the photo,
    rectified with the screen_adapted and hybrid detectors, with each page's layout. OCR alone fails on
    blurred or strongly tilted photos and the layout alone confuses look-alike terminal pages; the sum
    picks the right page on 40 of 40 simulated photos with all three artifacts. A page id shows more or
    fewer lines of the same text on different screen shapes, so pass --screen when the shape is known;
    otherwise near-ties are broken by the screen aspect that the screen_adapted detector measures in the
    photo (that picked the wrong shape on 1 of the 40). Returns [(score, page json)], best first."""
    small, _ = to_camera_scale(photo, 1800)
    txt = M.normalize(ocr.tesseract(small))
    cam = to_camera_scale(photo)[0]
    lays, aspect = [], None
    for name in ('screen_adapted', 'hybrid'):
        try:
            det = getattr(P, name)(cam)
        except Exception:
            continue
        if name == 'screen_adapted':
            aspect = det.get('aspect')
        lays.append(layout(S.rectify(cam, np.asarray(det['corners'], np.float64), 960, aspect=1.6)))
    scores = []
    for p in pages:
        j = p['json']
        if j not in _LAYOUTS:
            _LAYOUTS[j] = layout(cv2.imread(j[:-5] + '.png')[..., ::-1])
        lay = max(((L * _LAYOUTS[j]).mean() for L in lays), default=0.0)
        scores.append((fuzz.token_set_ratio(txt, M.normalize(p['text'])) / 100 + lay, j))
    scores.sort(reverse=True)
    close = [j for s, j in scores if s >= scores[0][0] - 0.02]
    if len(close) > 1 and aspect:
        res = {j: json.load(open(j))['res'] for j in close}
        best = min(close, key=lambda j: abs(np.log(res[j][0] / res[j][1] / aspect)))
        scores = [(s, j) for s, j in scores if j == best] + [(s, j) for s, j in scores if j != best]
    return scores


def ocr_scores(gt, img):
    t0 = time.time()
    s = M.text_scores(gt, ocr.tesseract(img))
    return {'cer': s['cer'], 'wer': s['wer'], 'wf1': s['wf1'], 'ocr_time': time.time() - t0}


def run(path, page_json, quick):
    page = json.load(open(page_json))
    gt, (pw, ph) = page['text'], page['res']
    photo = load_photo(path)
    cam, scale = to_camera_scale(photo)
    stem = os.path.splitext(os.path.basename(path))[0]
    wd = os.path.join(WORK, stem)
    os.makedirs(wd, exist_ok=True)
    rows = []

    def add(method, img, t, extra=None):
        r = {'photo': os.path.abspath(path), 'page': os.path.relpath(page_json, ROOT), 'method': method,
             'method_time': t, **ocr_scores(gt, img), **(extra or {})}
        rows.append(r)
        cv2.imwrite(os.path.join(wd, method + '.jpg'), (img if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2RGB))[..., ::-1],
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"  {method:32s} CER {r['cer']:.3f}  wF1 {r['wf1']:.3f}  ({t:.1f}s + OCR {r['ocr_time']:.1f}s)", flush=True)

    print(f'{path}: {photo.shape[1]}x{photo.shape[0]} -> {cam.shape[1]}x{cam.shape[0]}, page {page["screen"]}/{page["page_id"]}'
          f' ({page["theme"]})', flush=True)
    add('none', cam, 0.0)
    vis = cam.copy()
    colors = {'baseline_contour': (230, 60, 60), 'screen_adapted': (255, 160, 0), 'hybrid': (40, 180, 40), 'ai_cornernet': (40, 110, 255)}
    rect_adapted = None
    for name in DETECTORS:
        t0 = time.time()
        try:
            det = getattr(P, name)(cam)
        except Exception as e:  # report and continue with the other detectors
            print(f'  {name}: failed ({e!r})')
            continue
        dt = time.time() - t0
        rect = S.rectify(cam, np.asarray(det['corners'], np.float64), 1920, aspect=pw / ph)
        cv2.polylines(vis, [np.asarray(det['corners'], np.int32).reshape(-1, 1, 2)], True, colors[name], 4)
        add(name, rect, dt, {'aspect_est': det.get('aspect')})
        if name == 'screen_adapted':
            rect_adapted = rect
    cv2.imwrite(os.path.join(wd, 'detections.jpg'), vis[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])
    if rect_adapted is not None:
        for name, fn in ENHANCE + ([] if quick else DEBLUR):
            t0 = time.time()
            out = fn(rect_adapted, None)
            add('screen_adapted+' + name, out, time.time() - t0)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('photos', nargs='+')
    ap.add_argument('--page', help='page json; default: identify the page by OCR')
    ap.add_argument('--screen', help='only consider the pages of this screen shape (a folder of capture_kit/pages)')
    ap.add_argument('--quick', action='store_true', help='skip the slower deblurring methods')
    a = ap.parse_args()
    pages = [p for p in all_pages() if not a.screen or p['screen'] == a.screen]
    rows = []
    for path in a.photos:
        page_json = a.page
        if not page_json:
            scores = identify(load_photo(path), pages)
            page_json = scores[0][1]
            nxt = next(s for s, j in scores if json.load(open(j))['page_id'] != json.load(open(page_json))['page_id'])
            print(f'{path}: identified {os.path.relpath(page_json, ROOT)} (score {scores[0][0]:.2f}, next page {nxt:.2f})')
        rows += run(path, page_json, a.quick)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    df = pd.DataFrame(rows)
    if os.path.exists(OUT_CSV):  # replace earlier rows of the same photo + method
        old = pd.read_csv(OUT_CSV, float_precision='round_trip')  # keep the digits of rows not re-run
        old = old[~old.set_index(['photo', 'method']).index.isin(df.set_index(['photo', 'method']).index)]
        df = pd.concat([old, df], ignore_index=True)
    order = ['none'] + DETECTORS + ['screen_adapted+' + n for n, _ in ENHANCE + DEBLUR]
    rank = {m: i for i, m in enumerate(order)}
    df = df.assign(_r=df['method'].map(rank).fillna(len(order))).sort_values(['photo', '_r'], kind='stable').drop(columns='_r')
    df.to_csv(OUT_CSV, index=False)
    print(f'\nwrote {os.path.relpath(OUT_CSV, ROOT)}; images in {os.path.relpath(WORK, ROOT)}/')


if __name__ == '__main__':
    main()

"""Shared evaluation harness: apply a method to every test sample, OCR the result, score it.

Method contracts (functions referenced as 'package.module:function' so they can be pickled):
  perspective   detect(photo_rgb) -> {'corners': (4,2) TL,TR,BR,BL in photo px, 'aspect': w/h or None}
  enhancement   enhance(img_rgb, rec) -> uint8 image (RGB or gray), same HxW as the input.
                `rec` is the dataset record; only methods whose name starts with 'oracle' may read
                anything from it (e.g. the true PSF). Blind methods must ignore it.

Results: results/<dataset>/<method>.csv, one row per sample (labels + metrics).
"""
import importlib
import os
import time
from multiprocessing import Pool

import cv2
import numpy as np
import pandas as pd

from . import datasets as D
from . import metrics as M
from . import ocr
from . import simulate as S

RESULTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')


def resolve(path):
    if path is None or callable(path):
        return path
    mod, fn = path.split(':')
    return getattr(importlib.import_module(mod), fn)


def to_gray(img):
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)


def rectify_from(photo, det, out_w=D.RECT_W):
    c = np.asarray(det['corners'], np.float64)
    aspect = det.get('aspect')
    if not aspect:
        w = (np.linalg.norm(c[1] - c[0]) + np.linalg.norm(c[2] - c[3])) / 2
        h = (np.linalg.norm(c[3] - c[0]) + np.linalg.norm(c[2] - c[1])) / 2
        aspect = w / max(h, 1)
    return S.rectify(photo, c, out_w, aspect=aspect)


def _score_text(gt, img, engines):
    out = {}
    for e in engines:
        t0 = time.time()
        txt = ocr.ENGINES[e](img)
        sc = M.text_scores(gt, txt)
        out.update({f'{e}_{k}': v for k, v in sc.items()})
        out[f'{e}_time'] = time.time() - t0
    return out


def _run_one(args):
    sid, study, kind, fn_path, engines, save_dir = args
    rec = D.load(sid)
    row = {'id': sid, **{f'lab_{k}': v for k, v in rec['labels'].items()}, 'theme': rec['page']['theme'],
           'font_size': rec['page']['font_size']}
    t0 = time.time()
    try:
        if kind == 'perspective':
            if fn_path == 'none':
                img = rec['photo']
            elif fn_path == 'oracle':
                img = D.oracle_rectified(rec)
                row['corner_err'] = 0.0
            else:
                det = resolve(fn_path)(rec['photo'])
                row['corner_err'] = M.corner_error(det['corners'], rec['meta']['corners'])
                ws, hs = rec['meta']['screen_size']
                if det.get('aspect'):
                    row['aspect_err'] = abs(det['aspect'] / (ws / hs) - 1) * 100
                img = rectify_from(rec['photo'], det)
        else:  # enhancement on the oracle-rectified image (isolates this artifact from geometry)
            inp = D.oracle_rectified(rec)
            img = inp if fn_path == 'none' else resolve(fn_path)(inp, rec)
            if rec.get('ref') is not None and img.shape[:2] == rec['ref'].shape[:2]:
                row['psnr'] = M.psnr(to_gray(img), to_gray(rec['ref']))
                row['ssim'] = M.ssim(to_gray(img), to_gray(rec['ref']))
        row['method_time'] = time.time() - t0
        row.update(_score_text(rec['text'], img, engines))
        if save_dir:
            cv2.imwrite(os.path.join(save_dir, sid + '.jpg'), img if img.ndim == 2 else img[..., ::-1],
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
    except Exception as e:
        row['error'] = repr(e)
    return row


def evaluate(study, method, fn_path, kind, ids=None, engines=('tesseract',), workers=4, save_images=0, tag=None):
    """Run `fn_path` ('none', 'oracle' or 'module:function') on the test set of `study`."""
    ids = ids or D.list_ids(study)
    out_dir = os.path.join(RESULTS, study)
    os.makedirs(out_dir, exist_ok=True)
    save_dir = None
    if save_images:
        save_dir = os.path.join(out_dir, 'images', method)
        os.makedirs(save_dir, exist_ok=True)
    jobs = [(sid, study, kind, fn_path, engines, save_dir if k < save_images else None) for k, sid in enumerate(ids)]
    if workers > 1:
        with Pool(workers) as pool:
            rows = list(pool.imap(_run_one, jobs))
    else:
        rows = [_run_one(j) for j in jobs]
    df = pd.DataFrame(rows)
    df['method'] = method
    name = method + (f'__{tag}' if tag else '')
    df.to_csv(os.path.join(out_dir, name + '.csv'), index=False)
    return df


def summary(study, group=None):
    d = os.path.join(RESULTS, study)
    # tagged runs (<method>__<tag>.csv, e.g. EasyOCR subsets) carry the same 'method' value: skip them so
    # they are not averaged into the full-test-set rows
    dfs = [pd.read_csv(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.csv') and '__' not in f]
    df = pd.concat(dfs, ignore_index=True)
    cols = [c for c in df.columns if c.endswith(('_cer', '_wer', '_wf1')) or c in ('psnr', 'ssim', 'corner_err', 'method_time')]
    keys = ['method'] + ([group] if group else [])
    return df.groupby(keys)[cols].mean().round(4)


def paired_compare(study, method_a, method_b, metric='tesseract_cer'):
    """Paired comparison of two methods on the same samples: mean diff, Wilcoxon p, win/tie/loss."""
    from scipy.stats import wilcoxon
    d = os.path.join(RESULTS, study)
    a = pd.read_csv(os.path.join(d, method_a + '.csv')).set_index('id')[metric]
    b = pd.read_csv(os.path.join(d, method_b + '.csv')).set_index('id')[metric]
    a, b = a.align(b, join='inner')
    diff = (b - a).dropna()
    nz = diff[diff.abs() > 1e-9]
    p = wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan')
    return {'n': len(diff), 'mean_a': float(a.mean()), 'mean_b': float(b.mean()), 'mean_diff_b_minus_a': float(diff.mean()),
            'wilcoxon_p': float(p), 'b_better': int((diff < -1e-9).sum()), 'tie': int((diff.abs() <= 1e-9).sum()),
            'b_worse': int((diff > 1e-9).sum())}

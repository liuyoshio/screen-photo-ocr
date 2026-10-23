"""Development loop for the perspective detectors: corner / aspect error (and optionally Tesseract
after rectification) on the dev set (train distribution, see make_persp_dev.py) or on a slice of
the train split.

usage: python experiments/persp_dev.py <module:function | oracle> [split=dev] [n] [workers] [start] [study=persp] [--ocr]

`oracle` uses the GT corners and the true aspect (OCR reference). With --ocr every photo is rectified
(evalkit.rectify_from, 1920 px wide) and read by Tesseract (no enhancement), which gives the OCR cost
of each detector under combined artifacts on the combo dev set (study=combo). Nothing is tuned on
the combo dev set; it only checks the robustness of detectors whose constants were frozen.
Output: logs/persp_dev/<function>_<split>[_<study>].csv
"""
import os
import sys
import time
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '2')

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D, evalkit as E, metrics as M, ocr  # noqa: E402


def list_split(split, study='persp'):
    d = os.path.join(D.ROOT, split, study)
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))


def one(args):
    fn, sid, split, do_ocr = args
    rec = D.load(sid, split)
    ws, hs = rec['meta']['screen_size']
    t0 = time.time()
    det = {'corners': rec['meta']['corners'], 'aspect': ws / hs} if fn == 'oracle' else E.resolve(fn)(rec['photo'])
    dt = time.time() - t0
    c = np.asarray(det['corners'], float)
    a = det.get('aspect')
    if not a:
        w = (np.linalg.norm(c[1] - c[0]) + np.linalg.norm(c[2] - c[3])) / 2
        h = (np.linalg.norm(c[3] - c[0]) + np.linalg.norm(c[2] - c[1])) / 2
        a = w / h
    row = {'id': sid, 'level': rec['params'].get('yaw'), 'theta': rec['meta']['theta_deg'], 'theme': rec['page']['theme'],
           'bezel_albedo': rec['params']['bezel_albedo'], 'corner_err': M.corner_error(c, rec['meta']['corners']),
           'aspect_err': abs(a / (ws / hs) - 1) * 100, 'time': dt}
    if do_ocr:
        img = E.rectify_from(rec['photo'], {'corners': c, 'aspect': a})
        row.update({f'tesseract_{k}': v for k, v in M.text_scores(rec['text'], ocr.tesseract(img)).items()})
    return row


if __name__ == '__main__':
    do_ocr = '--ocr' in sys.argv
    argv = [a for a in sys.argv if a != '--ocr']
    fn = argv[1]
    split = argv[2] if len(argv) > 2 else 'dev'
    n = int(argv[3]) if len(argv) > 3 else 10 ** 6
    workers = int(argv[4]) if len(argv) > 4 else 3
    start = int(argv[5]) if len(argv) > 5 else 0
    study = argv[6] if len(argv) > 6 else 'persp'
    ids = list_split(split, study)[start:start + n]
    with Pool(workers) as p:
        rows = p.map(one, [(fn, s, split, do_ocr) for s in ids])
    df = pd.DataFrame(rows)
    tag = fn.split(':')[-1]
    os.makedirs('logs/persp_dev', exist_ok=True)
    df.to_csv(f'logs/persp_dev/{tag}_{split}{"" if study == "persp" else "_" + study}.csv', index=False)
    df['ok'] = df.corner_err < 2
    df['tbin'] = pd.cut(df.theta, [-1, 10, 25, 40, 90])
    print(df.groupby('tbin', observed=True)[['corner_err', 'ok', 'aspect_err']].agg(['mean', 'median']).round(3))
    print(df.groupby('theme')[['corner_err', 'ok']].mean().round(3))
    print(df.groupby('bezel_albedo')[['corner_err', 'ok']].mean().round(3))
    print(f"ALL n={len(df)} err_mean={df.corner_err.mean():.3f} err_med={df.corner_err.median():.3f} "
          f"ok={df.ok.mean():.3f} aspect={df.aspect_err.mean():.2f} time={df.time.mean():.2f}s"
          + (f" CER={df.tesseract_cer.mean():.4f} wF1={df.tesseract_wf1.mean():.4f}" if do_ocr else ''))

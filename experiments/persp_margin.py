"""Controlled bezel-sliver experiment and choice of the CNN inset (dev set, train distribution).

Why: on light pages Tesseract sometimes returns *nothing* after a rectification whose corners are
off by only 0.2-0.6% (CNN corners). The pooled "CER vs corner error" table of run_persp.py (T12)
is confounded by method and theme, so here the corner error is controlled directly:

  gt   GT corners with every side moved parallel to itself by p % of the diagonal
       (p > 0: outwards, a sliver of bezel stays inside the crop; p < 0: inset, a strip of the page
       margin is cut off), p in GT_OFFSETS
  cnn  the CNN corners moved inwards by m % (m in CNN_INSETS): a cheap fix for a detector with
       ~0.3% corner noise. The inset used by perspective.ai_cornernet_inset (CNN_INSET) is the m
       with the lowest mean Tesseract CER here.

Each variant is rectified (metric aspect of the moved corners, as the detectors do) and read by
Tesseract. Data: data/synth/dev/persp (120 photos from the *train* sampler, indices 9000+), without
the `sheet` theme (Tesseract's reading order on spreadsheet grids flips between near-identical
inputs, which makes its CER bimodal and would drown the effect). The test split is not used.

usage: python experiments/persp_margin.py run [workers=3]   # resumable -> logs/persp_dev/margin_dev.csv
       python experiments/persp_margin.py summary
"""
import os
import sys
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '2')

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D, evalkit as E, metrics as M, ocr  # noqa: E402
from screenocr.methods import perspective as P  # noqa: E402

OUT = os.path.join(P.ROOT, 'logs', 'persp_dev', 'margin_dev.csv')
GT_OFFSETS = (-1.0, -0.5, -0.2, 0.0, 0.1, 0.2, 0.5)
CNN_INSETS = (0.0, 0.3, 0.6, 1.0)
DARK_THEMES = ('code_dark', 'terminal')


def dev_ids():
    d = os.path.join(D.ROOT, 'dev', 'persp')
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))


def _one(job):
    sid, kind, p = job
    rec = D.load(sid, 'dev')
    gt = np.asarray(rec['meta']['corners'], float)
    H, W = rec['photo'].shape[:2]
    base = gt if kind == 'gt' else P.cnn_corners(rec['photo'])
    c = P.offset_quad(base, p if kind == 'gt' else -p)
    aspect = P.zhang_he_aspect(c, P.focal_from_hfov(W), W / 2, H / 2)
    txt = ocr.tesseract(E.rectify_from(rec['photo'], {'corners': c, 'aspect': aspect}))
    sc = M.text_scores(rec['text'], txt)
    dark = bool(np.median(E.to_gray(D.oracle_rectified(rec))) < 100)
    return {'id': sid, 'theme': rec['page']['theme'], 'dark': dark, 'kind': kind, 'pct': p,
            'corner_err': M.corner_error(c, gt), 'n_chars': len(txt.strip()),
            **{f'tesseract_{k}': v for k, v in sc.items()}}


def run(workers=3):
    ids = [s for s in dev_ids() if D.load(s, 'dev')['page']['theme'] != 'sheet']
    done = pd.read_csv(OUT) if os.path.exists(OUT) else pd.DataFrame(columns=['id', 'kind', 'pct'])
    have = set(zip(done['id'], done['kind'], done['pct'].astype(float)))
    jobs = [(s, 'gt', p) for s in ids for p in GT_OFFSETS] + [(s, 'cnn', m) for s in ids for m in CNN_INSETS]
    jobs = [j for j in jobs if (j[0], j[1], float(j[2])) not in have]
    print(f'{len(ids)} dev photos (no sheet), {len(jobs)} OCR jobs to do', flush=True)
    header = not os.path.exists(OUT)
    with Pool(workers) as pool:
        for k, row in enumerate(pool.imap_unordered(_one, jobs)):
            pd.DataFrame([row]).to_csv(OUT, mode='a', header=header, index=False)  # append: resumable
            header = False
            if k % 50 == 0:
                print(k, row, flush=True)


def summary():
    df = pd.read_csv(OUT)
    df['content'] = np.where(df.dark, 'dark', 'light')
    df['empty'] = df.n_chars == 0
    for kind in ('gt', 'cnn'):
        d = df[df.kind == kind]
        t = d.pivot_table(index='pct', columns='content', values=['tesseract_cer', 'tesseract_wf1', 'empty', 'corner_err'],
                          aggfunc='mean')
        t[('n', 'all')] = d.groupby('pct').size()
        print(f'\n== {kind} (pct: % of the diagonal, gt: + outwards / - inset; cnn: inset)')
        print(t.round(3).to_string())
        print(d.groupby('pct')[['tesseract_cer', 'tesseract_wf1', 'empty']].mean().round(4).to_string())
    c = df[df.kind == 'cnn'].groupby('pct').tesseract_cer.mean()
    print(f'\nCNN inset with the lowest mean CER on the dev set: {c.idxmin()} % (CER {c.min():.4f}; no inset {c.loc[0.0]:.4f})')


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    else:
        summary()

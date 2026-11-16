"""Lamp-spot halo of screen_adapted_full: which envelope steps to keep (Member C; train/dev only).

On our real close-up (img_20261031_224210) the light-page background envelope is inflated around a
compact lamp reflection, so a grey ring and darkened words remain where division leaves a clean page.
Two steps assume smooth reflections: the slope limit of the light-mode envelope (LOG_SLOPE, a cone
dilation, which widens every bright structure by a skirt) and the clipped-highlight handling that
feeds clipped blobs to the envelopes as white.  This script compares
screen_normalize(contrast='stretch', levels='full', fill='obs') with them switched off, on all 72
glare-dev photos plus 120 glare-train photos (seed 4), and writes results/glare/spot_tuning.csv (one
row per photo and variant; reruns of some variants replace only their rows).

Round 1 (obs, no_slope, no_clip, no_slope_no_clip): the slope limit hurts light text pages (CER 0.038
vs 0.026 without it) but protects spreadsheets (0.298 vs 0.735: shaded rows and header bands are
flattened away without it); the clip step changes little.  Round 2 replaces the cone by a wider FLAT
closing of the light-mode background (kb_factor x line pitch): a closing bridges dark bands narrower
than its kernel but never widens bright structures.  Rule fixed before round 2: among k3 and k6
(both without slope limit and clip step), take the lower mean CER over all 192 photos, provided the
spreadsheet pages are not significantly worse than obs (Wilcoxon p < 0.05); otherwise keep obs.

Round 2 result: all 192 photos obs 0.1019, k3 0.0806 (better/worse 69/52, p = 0.0008), k6 0.0863;
sheets obs 0.298, k3 0.215, k6 0.215 (both better, not worse).  The rule picks k3, which is
illumination.screen_adapted_full_flat (see results/glare/NOTES.md 4.9).

  python experiments/glare_spot_tuning.py [--workers 4] [--only k3 k6]
"""
import argparse
import os
import sys
from multiprocessing import Pool

os.environ.setdefault('OMP_THREAD_LIMIT', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from screenocr import datasets as D, metrics as M, ocr  # noqa: E402
from screenocr.methods import illumination as G  # noqa: E402

VARIANTS = {'obs': {}, 'no_slope': dict(slope_limit=False), 'no_clip': dict(clip_handling=False),
            'no_slope_no_clip': dict(slope_limit=False, clip_handling=False),
            'k3': dict(slope_limit=False, clip_handling=False, kb_factor=3.0),
            'k6': dict(slope_limit=False, clip_handling=False, kb_factor=6.0)}
CSV = os.path.join(ROOT, 'results', 'glare', 'spot_tuning.csv')


def photo_ids():
    return ([(s, 'dev') for s in D.list_ids('glare', 'dev')]
            + [(s, 'train') for s in np.random.default_rng(4).choice(sorted(D.list_ids('glare', 'train')), 240,
                                                                      replace=False)[:120]])


def _run(args):
    sid, split, names = args
    rec = D.load(sid, split)
    img = D.oracle_rectified(rec)
    dark = bool(np.median(rec['ref'].mean(axis=2)) < 110)
    rows = []
    for name in names:
        kw = VARIANTS[name]
        out = G.screen_normalize(img, contrast='stretch', levels='full', fill='obs', **kw)
        s = M.text_scores(rec['text'], ocr.tesseract(out))
        rows.append(dict(id=sid, split=split, kind=rec['labels']['kind'], theme=rec['page']['theme'], dark=dark,
                         variant=name, cer=s['cer'], wer=s['wer'], wf1=s['wf1']))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--only', nargs='*', choices=list(VARIANTS), help='run only these variants')
    a = ap.parse_args()
    names = a.only or list(VARIANTS)
    todo = [(s, split, names) for s, split in photo_ids()]
    with Pool(a.workers) as pool:
        rows = [r for rs in pool.imap(_run, todo) for r in rs]
    df = pd.DataFrame(rows)
    if os.path.exists(CSV):  # keep the rows of the variants not re-run
        old = pd.read_csv(CSV, float_precision='round_trip')
        df = pd.concat([old[~old.variant.isin(names)], df], ignore_index=True)
    df.to_csv(CSV, index=False)
    summary(df)


def summary(df):
    from scipy.stats import wilcoxon
    names = [v for v in VARIANTS if v in set(df.variant)]
    for gname, m in [('all', df.id.notna()), ('light', ~df.dark & (df.theme != 'sheet')), ('dark', df.dark),
                     ('sheet', df.theme == 'sheet')]:
        p = df[m].pivot_table(index='id', columns='variant', values='cer')
        line = f'{gname:6s} n={len(p):3d}  ' + '  '.join(f'{v} {p[v].mean():.4f}' for v in names)
        for v in names[1:]:
            d = p[v] - p['obs']
            pv = wilcoxon(p[v], p['obs']).pvalue if (d != 0).any() else 1.0
            line += f' | {v}-obs {d.mean():+.4f} ({(d < 0).sum()}/{(d > 0).sum()}) p={pv:.2g}'
        print(line)


if __name__ == '__main__':
    main()

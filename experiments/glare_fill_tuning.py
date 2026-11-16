"""Choose the clipped-highlight fill of screen_adapted_full on train/dev photos only (Member C).

The default fill ('grow') replaces the clipped blob, grown by ~2 smoothing radii, with the background
value. On a real photo (img_20261031_224210) that erased readable text around a lamp spot. This
script compares the variants 'grow', 'tight', 'none' and 'obs' (screen_normalize(fill=...)) on the
train/dev photos that have a clipped highlight -- the variants differ nowhere else -- and writes one
row per photo and variant (with the method's estimated page polarity).

Decision rule, fixed before the first run: keep 'obs' (it never overwrites unclipped strokes and does
not use the contaminated envelopes there) unless it is significantly worse than 'grow' (paired
Wilcoxon, p < 0.05, CER) or another variant is significantly better than 'obs'.

  python experiments/glare_fill_tuning.py [--workers 3]            # -> results/glare/fill_tuning.csv
  python experiments/glare_fill_tuning.py --mask pitch30            # -> results/glare/fill_tuning_pitch30.csv

--mask method (default): a photo is used when the saturation mask that screen_normalize itself
computes (with the photo's own line pitch) is non-empty.  --mask pitch30 reproduces the first run,
which made the decision: it screened with _saturation_mask at a fixed 30 px pitch, so it included 28
photos on which the variants cannot differ and missed 21 on which they do (found in review, Nov 15);
the method-mask run is the robustness check, done after the test run.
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
from scipy.stats import wilcoxon  # noqa: E402

from screenocr import datasets as D, metrics as M, ocr  # noqa: E402
from screenocr.methods import illumination as G  # noqa: E402

FILLS = ['grow', 'tight', 'none', 'obs']


def _sat(args):
    sid, split, mask = args
    img = D.oracle_rectified(D.load(sid, split))
    if mask == 'pitch30':
        return sid, split, float(G._saturation_mask(img).mean()), float('nan')
    _, f = G.screen_normalize(img, contrast='stretch', levels='full', return_fields=True)
    return sid, split, float(f['sat'].mean()), float(f['polarity'])


def _run(args):
    sid, split, frac, pol = args
    rec = D.load(sid, split)
    img = D.oracle_rectified(rec)
    rows = []
    for fill in FILLS:
        out = G.screen_normalize(img, contrast='stretch', levels='full', fill=fill)
        s = M.text_scores(rec['text'], ocr.tesseract(out))
        rows.append(dict(id=sid, split=split, kind=rec['labels']['kind'], level=rec['labels']['level'],
                         theme=rec['page']['theme'], sat_frac=frac, light=pol > 0.5 if pol == pol else None,
                         fill=fill, cer=s['cer'], wer=s['wer'], wf1=s['wf1']))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--mask', choices=['method', 'pitch30'], default='method')
    a = ap.parse_args()
    out_csv = os.path.join(ROOT, 'results', 'glare', 'fill_tuning' + ('_pitch30' if a.mask == 'pitch30' else '') + '.csv')
    cand = [(s, 'dev', a.mask) for s in D.list_ids('glare', 'dev')] + [(s, 'train', a.mask) for s in D.list_ids('glare', 'train')]
    with Pool(a.workers) as pool:
        sats = pool.map(_sat, cand, chunksize=8)
    todo = [t for t in sats if t[2] > 0]
    print(f'{len(cand)} train/dev photos, {len(todo)} with a clipped highlight', flush=True)
    with Pool(a.workers) as pool:
        rows = [r for rs in pool.imap(_run, todo) for r in rs]
    df = pd.DataFrame(rows)
    df.to_csv(out_csv, index=False)
    groups = [('all', df)]
    if a.mask == 'method':
        groups += [('light pages', df[df.light == True]), ('dark pages', df[df.light == False])]  # noqa: E712
    for name, g in groups:
        p = g.pivot_table(index='id', columns='fill', values=['cer', 'wf1'])
        print(f'\n== {name}: {len(p)} photos')
        print(p.mean().unstack(0).round(4).to_string())
        for ref, others in (('grow', ['tight', 'none', 'obs']), ('obs', ['grow', 'tight', 'none'])):
            for f in others:
                d = p['cer'][f] - p['cer'][ref]
                pv = wilcoxon(p['cer'][f], p['cer'][ref]).pvalue if (d != 0).any() else 1.0
                print(f'{f} - {ref}: CER {d.mean():+.4f}  better/tie/worse {(d < 0).sum()}/{(d == 0).sum()}/{(d > 0).sum()}  p={pv:.3g}')
    print(f'wrote {os.path.relpath(out_csv, ROOT)}')


if __name__ == '__main__':
    main()

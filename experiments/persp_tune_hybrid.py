"""Tune the two hybrid constants (HYBRID_LAMBDA, HYBRID_GATE) on the dev set (train distribution;
the CNN never trained on it). The test split is not used.

usage: python experiments/persp_tune_hybrid.py dump     # CNN corners + scored line hypotheses
       python experiments/persp_tune_hybrid.py search   # grid search on the dump
"""
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D, metrics as M  # noqa: E402
from screenocr.methods import perspective as P  # noqa: E402

OUT = os.path.join(P.ROOT, 'logs', 'persp_dev', 'hybrid_dev.pkl')


def dump():
    d = os.path.join(D.ROOT, 'dev', 'persp')
    rows = []
    for sid in sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json')):
        rec = D.load(sid, 'dev')
        c = P.cnn_corners(rec['photo'])
        prm, s, quads, sc, _ = P.screen_candidates(rec['photo'])
        rows.append({'id': sid, 'cnn': c, 'quads': P.work_to_full(np.stack(quads), s) if len(quads) else np.zeros((0, 4, 2)),
                     'sc': sc, 'gt': np.asarray(rec['meta']['corners']), 'theme': rec['page']['theme']})
    pickle.dump(rows, open(OUT, 'wb'))


def select(r, lam, gate):
    """Mirror of perspective.hybrid() before refinement."""
    c = r['cnn']
    if not len(r['quads']):
        return c
    diag = np.linalg.norm(c[2] - c[0])
    dist = np.linalg.norm(r['quads'] - c[None], axis=2).mean(1) / diag * 100
    tot = r['sc'] - lam * dist
    tot[dist > gate] = -np.inf
    return r['quads'][int(np.argmax(tot))] if np.isfinite(tot).any() else c


def search():
    rows = pickle.load(open(OUT, 'rb'))
    e_cnn = np.array([M.corner_error(r['cnn'], r['gt']) for r in rows])
    e_ad = np.array([M.corner_error(r['quads'][int(np.argmax(r['sc']))], r['gt']) if len(r['quads']) else 99 for r in rows])
    print(f'CNN only:      mean {e_cnn.mean():.3f} median {np.median(e_cnn):.3f} ok {(e_cnn < 2).mean():.3f} ok1 {(e_cnn < 1).mean():.3f}')
    print(f'adapted only:  mean {e_ad.mean():.3f} median {np.median(e_ad):.3f} ok {(e_ad < 2).mean():.3f} ok1 {(e_ad < 1).mean():.3f}')
    res = []
    for lam in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0):
        for gate in (1.0, 1.5, 2.0, 3.0, 5.0):
            e = np.array([M.corner_error(select(r, lam, gate), r['gt']) for r in rows])
            res.append((lam, gate, e.mean(), np.median(e), (e < 2).mean(), (e < 1).mean()))
            print(f'lambda {lam:5.2f} gate {gate:4.1f}: mean {e.mean():.3f} median {np.median(e):.3f} '
                  f'ok {(e < 2).mean():.3f} ok1 {(e < 1).mean():.3f}')
    best = max(res, key=lambda t: (t[4], t[5], -t[2]))
    print('best (max success, then <1%, then mean):', best)


if __name__ == '__main__':
    dump() if sys.argv[1] == 'dump' else search()

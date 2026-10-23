"""Tune the hypothesis-score weights of screen_adapted on TRAIN-distribution data only.

step 1 (dump):   for every sample of the dev set + the first N train samples, run the adapted
                 candidate generator, compute all per-hypothesis features and each hypothesis'
                 corner error w.r.t. the ground truth. Three detector configurations are dumped,
                 because the hypotheses and features depend on them:
                   full      DEFAULTS                       -> logs/persp_dev/feats.pkl
                   nolog     log=False (gray levels)        -> logs/persp_dev/feats_nolog.pkl
                   nochroma  chroma=False (luminance only)  -> logs/persp_dev/feats_nochroma.pkl
                 The edge-support feature is the only one that depends on the edge scale tau; it
                 is stored for a few values of tau (F['edge_tau'][tau]).
step 2 (search): random search over the linear score weights maximising the fraction of samples
                 whose selected hypothesis is within 1% (of the diagonal) of the GT (ties: lower
                 mean error). This is how DEFAULTS were set.
step 3 (ablate): the same criterion for the ablations, so that each ablation gets its *own* tuned
                 constants instead of the full method's (fair ablation; RETUNED in perspective.py):
                   nobezel   bezel terms off: grid + random search over (w_step, w_area), area weight
                             allowed to be negative
                   nolog     gray levels: tau grid x random search over all weights
                   nochroma  luminance only: random search over all weights
                 Also prints the selection accuracy of a few hand-set weight vectors (NOTES 2.2).

usage: python experiments/persp_tune_score.py dump [n_train] [workers]
       python experiments/persp_tune_score.py search
       python experiments/persp_tune_score.py ablate
"""
import itertools
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D, metrics as M  # noqa: E402
from screenocr.methods import perspective as P  # noqa: E402

DIR = os.path.join(P.ROOT, 'logs', 'persp_dev')
CONFIGS = {  # name -> (detector parameters, edge scales tau to store)
    'full': ({}, (0.03, 0.045, 0.06, 0.09)),
    'nolog': ({'log': False}, (0.0075, 0.01, 0.015, 0.02, 0.03)),
    'nochroma': ({'chroma': False}, (0.06,)),
}
KEYS = ['w_step', 'w_bezel', 'w_uin', 'w_contrast', 'w_area']


def out_path(cfg):
    return os.path.join(DIR, 'feats.pkl' if cfg == 'full' else f'feats_{cfg}.pkl')


def _dump_one(a):
    sid, split = a
    rec = D.load(sid, split)
    gt = np.asarray(rec['meta']['corners'])
    res = {}
    for cfg, (kw, taus) in CONFIGS.items():
        prm = dict(P.DEFAULTS, **kw)
        s, maps, quads, w, h = P.work_hypotheses(rec['photo'], prm)
        r = {'id': sid, 'split': split, 'theme': rec['page']['theme'], 'bezel_albedo': rec['params']['bezel_albedo'],
             'theta': rec['meta']['theta_deg'], 'F': {}, 'err': np.zeros(0)}
        if quads:
            Q = np.stack(quads)
            F = P._features(maps, Q, prm, w, h)
            F = {k: v.astype(np.float32) for k, v in F.items() if k != 'sup_min'}
            F['edge_tau'] = {t: P._features(maps, Q, dict(prm, tau=t), w, h)['edge'].astype(np.float32) if t != prm['tau']
                             else F['edge'] for t in taus}
            r['F'] = F
            r['err'] = np.array([M.corner_error(P.work_to_full(q, s), gt) for q in quads], np.float32)
        res[cfg] = r
    return res


def _with_tau(rows, tau):
    return [dict(r, F=dict(r['F'], edge=r['F']['edge_tau'][tau])) if len(r['err']) else r for r in rows]


def evaluate(rows, prm):
    """(fraction of samples whose selected hypothesis is < 1% from the GT, mean error capped at 50%)."""
    ok, errs = 0, []
    for r in rows:
        if not len(r['err']):
            errs.append(50.0)
            continue
        e = r['err'][int(np.argmax(P._combine(r['F'], prm)))]
        ok += e < 1.0
        errs.append(min(float(e), 50.0))
    return ok / len(rows), float(np.mean(errs))


def search(rows, base_prm, keys=KEYS, iters=600, seed=0, signed=(), verbose=True):
    """Multiplicative random search around the incumbent (weights >= 0 except those in `signed`)."""
    rng = np.random.default_rng(seed)
    best = (evaluate(rows, base_prm), {k: base_prm[k] for k in keys})
    if verbose:
        print('  start', best[0], flush=True)
    for it in range(iters):
        cand = {}
        for k, v in best[1].items():
            if k in signed:
                cand[k] = v * float(np.exp(rng.normal(0, 0.5))) + rng.normal(0, 0.25)
            else:
                cand[k] = max(0.0, v * float(np.exp(rng.normal(0, 0.5))) + rng.normal(0, 0.1))
        res = evaluate(rows, dict(base_prm, **cand))
        if (res[0], -res[1]) > (best[0][0], -best[0][1]):
            best = (res, cand)
            if verbose:
                print('  ', it, res, {k: round(v, 3) for k, v in cand.items()}, flush=True)
    return best


def ablate():
    full = pickle.load(open(out_path('full'), 'rb'))
    n = len(full)
    print(f'{n} samples ({sum(r["split"] == "dev" for r in full)} dev + {sum(r["split"] == "train" for r in full)} train)')
    rec = np.mean([len(r['err']) > 0 and r['err'].min() < 1.0 for r in full])
    print(f'full: best hypothesis < 1% exists for {rec:.4f}')
    D0 = dict(P.DEFAULTS)
    print('\n== full method, hand-set variants of DEFAULTS (selection accuracy, mean err)')
    for lab, kw in [('DEFAULTS', {}), ('w_uin=1', {'w_uin': 1.0}), ('w_step=0', {'w_step': 0.0}), ('w_area=0', {'w_area': 0.0}),
                    ('w_step=0, w_area=0', {'w_step': 0.0, 'w_area': 0.0}),
                    ('all weights 1 (w_uin 0)', {'w_step': 1.0, 'w_bezel': 1.0, 'w_contrast': 1.0, 'w_area': 1.0}),
                    ('w_contrast=0', {'w_contrast': 0.0}), ('w_bezel=0', {'w_bezel': 0.0}),
                    ('bezel=False (DEFAULTS weights)', {'bezel': False})]:
        print(f'  {lab:34s}', evaluate(full, dict(D0, **kw)))
    for t in CONFIGS['full'][1]:
        print(f'  DEFAULTS, tau={t:<6}', evaluate(_with_tau(full, t), D0))
    print('\n== full method, random search from DEFAULTS (reference only, not adopted)')
    best_full = search(full, D0, verbose=False)
    print('  best', best_full)

    print('\n== nobezel: grid over (w_step, w_area)')
    nb = dict(D0, bezel=False)
    grid = []
    for ws, wa in itertools.product([0, 0.25, 0.5, 1, 1.25, 2, 4, 8, 16, 32], [-4, -2, -1, -0.5, 0, 0.5, 1, 1.65, 3, 6, 12]):
        grid.append((evaluate(full, dict(nb, w_step=ws, w_area=wa)), ws, wa))
    grid.sort(key=lambda g: (g[0][0], -g[0][1]), reverse=True)
    for g in grid[:5]:
        print('  ', g)
    res, ws, wa = grid[0]
    best_nb = search(full, dict(nb, w_step=ws, w_area=wa), keys=['w_step', 'w_area'], signed=('w_area',), verbose=False)
    print('  random search from the best grid point:', best_nb)

    print('\n== nolog: tau grid x random search')
    nolog = pickle.load(open(out_path('nolog'), 'rb'))
    rec = np.mean([len(r['err']) > 0 and r['err'].min() < 1.0 for r in nolog])
    print(f'  best hypothesis < 1% exists for {rec:.4f}')
    best_nl = None
    for t in CONFIGS['nolog'][1]:
        rows = _with_tau(nolog, t)
        prm = dict(D0, log=False, tau=t)
        b = search(rows, prm, verbose=False)
        print(f'  tau={t}: DEFAULTS weights {evaluate(rows, prm)}  tuned {b}', flush=True)
        if best_nl is None or (b[0][0], -b[0][1]) > (best_nl[1][0][0], -best_nl[1][0][1]):
            best_nl = (t, b)
    print('  best', best_nl)

    print('\n== nochroma: random search')
    nc = pickle.load(open(out_path('nochroma'), 'rb'))
    rec = np.mean([len(r['err']) > 0 and r['err'].min() < 1.0 for r in nc])
    print(f'  best hypothesis < 1% exists for {rec:.4f}')
    prm = dict(D0, chroma=False)
    print('  DEFAULTS weights', evaluate(nc, prm))
    best_nc = search(nc, prm, verbose=False)
    print('  tuned', best_nc)

    print('\nRETUNED = {')
    print(f"    'nobezel': dict(bezel=False, w_step={best_nb[1]['w_step']:.3g}, w_area={best_nb[1]['w_area']:.3g}),")
    print(f"    'nolog': dict(log=False, tau={best_nl[0]}, " + ', '.join(f'{k}={v:.3g}' for k, v in best_nl[1][1].items()) + '),')
    print("    'nochroma': dict(chroma=False, " + ', '.join(f'{k}={v:.3g}' for k, v in best_nc[1].items()) + '),')
    print('}')


if __name__ == '__main__':
    if sys.argv[1] == 'dump':
        ntr = int(sys.argv[2]) if len(sys.argv) > 2 else 300
        workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        dev = sorted(f[:-5] for f in os.listdir(os.path.join(D.ROOT, 'dev', 'persp')) if f.endswith('.json'))
        jobs = [(s, 'dev') for s in dev] + [(s, 'train') for s in D.list_ids('persp', 'train')[:ntr]]
        with Pool(workers) as p:
            res = p.map(_dump_one, jobs, chunksize=2)
        for cfg in CONFIGS:
            rows = [r[cfg] for r in res]
            pickle.dump(rows, open(out_path(cfg), 'wb'))
            rec = np.mean([len(r['err']) > 0 and r['err'].min() < 1.0 for r in rows])
            print(f'{cfg}: {len(rows)} samples, oracle-selection recall (best hypothesis < 1%): {rec:.3f}', flush=True)
    elif sys.argv[1] == 'search':
        rows = pickle.load(open(out_path('full'), 'rb'))
        print(search(rows, dict(P.DEFAULTS)))
    else:
        ablate()

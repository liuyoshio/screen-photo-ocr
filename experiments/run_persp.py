"""Experiment driver for the perspective study (Member A).

    python experiments/run_persp.py eval      # Tesseract on the full test set, every method
    python experiments/run_persp.py easy      # EasyOCR + Tesseract on a 32-sample stratified subset
    python experiments/run_persp.py smartdoc  # existing dataset: SmartDoc-QA (paper), OCR only
    python experiments/run_persp.py failures  # corners, aspect and failure class of every detector (no OCR)
    python experiments/run_persp.py jitter    # Tesseract test-retest noise (GT corners shifted by 0.25 px)
    python experiments/run_persp.py timing    # single-process detector runtime on 12 test photos
    python experiments/run_persp.py tables    # markdown tables -> results/persp/tables/
    python experiments/run_persp.py figs      # report/figs/persp_*.png
    python experiments/run_persp.py all

`eval` skips methods whose CSV already exists unless --force is given. All numbers come from the
test split (data/synth/test/persp, 120 photos, angle levels 0/15/30/45 deg); nothing here is used
for tuning (tuning used the dev set / train split, see persp_dev.py and persp_tune_score.py).
"""
import glob
import json
import os
import re
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '2')  # inherited by the spawned workers (EasyOCR / torch)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from screenocr import datasets as D, evalkit as E, metrics as M, ocr  # noqa: E402
from screenocr import simulate as S  # noqa: E402

STUDY = 'persp'
RES = os.path.join(ROOT, 'results', STUDY)
TAB = os.path.join(RES, 'tables')
FIGS = os.path.join(ROOT, 'report', 'figs')
MP = 'screenocr.methods.perspective:'
WORKERS = 3

# name, fn_path, category, short description
METHODS = [
    ('none', 'none', 'none', 'raw photo, no geometric correction'),
    ('oracle', 'oracle', 'oracle', 'rectified with the ground-truth corners and true aspect'),
    ('baseline_contour', MP + 'baseline_contour', 'baseline', 'unadapted document-scanner contour detector'),
    ('baseline_contour_aspect', MP + 'baseline_contour_aspect', 'ablation', 'baseline corners + metric aspect'),
    ('screen_adapted', MP + 'screen_adapted', 'adapted', 'screen-adapted line/bezel detector (full)'),
    ('screen_adapted_noaspect', MP + 'screen_adapted_noaspect', 'ablation', 'adapted, aspect from mean side lengths'),
    ('screen_adapted_norefine', MP + 'screen_adapted_norefine', 'ablation', 'adapted, no sub-pixel refinement'),
    ('screen_adapted_nolog', MP + 'screen_adapted_nolog', 'ablation', 'adapted, gray levels instead of log-luminance'),
    ('screen_adapted_nochroma', MP + 'screen_adapted_nochroma', 'ablation', 'adapted, luminance channel only'),
    ('screen_adapted_nobezel', MP + 'screen_adapted_nobezel', 'ablation', 'adapted, score without bezel/contrast terms'),
    # fair ablations: the remaining constants re-tuned on the same train-distribution data (RETUNED)
    ('screen_adapted_nolog_rt', MP + 'screen_adapted_nolog_rt', 'ablation', '_nolog with its own tuned tau + weights'),
    ('screen_adapted_nochroma_rt', MP + 'screen_adapted_nochroma_rt', 'ablation', '_nochroma with its own tuned weights'),
    ('screen_adapted_nobezel_rt', MP + 'screen_adapted_nobezel_rt', 'ablation', '_nobezel with its own tuned weights'),
    ('ai_cornernet', MP + 'ai_cornernet', 'ai', 'corner-heatmap CNN (+ metric aspect)'),
    ('ai_cornernet_inset', MP + 'ai_cornernet_inset', 'ai', 'CNN corners inset by CNN_INSET % (dev-tuned)'),
    ('hybrid', MP + 'hybrid', 'ai+adapted', 'CNN prior selects among line hypotheses, line refinement'),
]
MAIN = ['none', 'baseline_contour', 'screen_adapted', 'ai_cornernet', 'ai_cornernet_inset', 'hybrid', 'oracle']
FN = {a: b for a, b, *_ in METHODS}
DETECTORS = [m[0] for m in METHODS if m[2] not in ('none', 'oracle')]
EASY_METHODS = ['none', 'baseline_contour', 'BEST', 'oracle']
DARK_THEMES = ('code_dark', 'terminal')


def _csv(name):
    return os.path.join(RES, name + '.csv')


def load(name):
    df = pd.read_csv(_csv(name))
    info = sample_info()
    df = df.merge(info[['id', 'dark']], on='id', how='left')
    if 'corner_err' in df:
        df['success'] = (df['corner_err'] < 2).astype(float)
    return df


# ---------------------------------------------------------------- per-sample info (dark / light)


def sample_info():
    """Per test sample: theme, angle level, dark flag (median luminance of the GT-rectified screen
    < 100: code_dark, terminal and the dark slide variant), true aspect, corners inside frame."""
    path = os.path.join(TAB, 'sample_info.csv')
    if os.path.exists(path):
        return pd.read_csv(path)
    os.makedirs(TAB, exist_ok=True)
    rows = []
    for sid in D.list_ids(STUDY):
        rec = D.load(sid)
        rect = D.oracle_rectified(rec)
        c = np.asarray(rec['meta']['corners'])
        ws, hs = rec['meta']['screen_size']
        rows.append({'id': sid, 'theme': rec['page']['theme'], 'level': rec['labels']['level'],
                     'theta': rec['meta']['theta_deg'], 'dark': bool(np.median(E.to_gray(rect)) < 100),
                     'aspect': ws / hs, 'bezel_albedo': rec['params']['bezel_albedo'],
                     'in_frame': bool((c[:, 0] >= 0).all() and (c[:, 0] < 2400).all() and (c[:, 1] >= 0).all()
                                      and (c[:, 1] < 1800).all())})
    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    return df


# ---------------------------------------------------------------- evaluation


def run_eval(force=False, only=None):
    for name, fn, cat, _ in METHODS:
        if only and name not in only:
            continue
        if os.path.exists(_csv(name)) and not force:
            continue
        if ('cornernet' in fn or 'hybrid' in fn) and not os.path.exists(os.path.join(ROOT, 'models', 'corner_net.pt')):
            print('skip', name, '(no weights yet)')
            continue
        t0 = time.time()
        df = E.evaluate(STUDY, name, fn, 'perspective', workers=WORKERS, save_images=12 if name in MAIN else 0)
        err = df['error'].notna().sum() if 'error' in df else 0
        print(f'{name:26s} CER {df.tesseract_cer.mean():.4f} wF1 {df.tesseract_wf1.mean():.4f} '
              f'corner {df.get("corner_err", pd.Series([np.nan])).mean():.3f} errors {err} ({time.time() - t0:.0f}s)',
              flush=True)


# Method carried forward to the EasyOCR check. It is fixed here and NOT picked by test CER: on the
# train-distribution dev set the adapted detector and the hybrid are within one sample of each other
# (98.3% vs 99.2% < 2% before refinement, persp_tune_hybrid.py) and the adapted detector needs no
# learned weights. (For the combined pipeline the hybrid is recommended instead: it is clearly more
# robust under blur + glare on the combo *dev* set, logs/persp_combo_dev.log. See NOTES.md.)
BEST = 'screen_adapted'


def best_method():
    return BEST


def easy_subset(n_per_level=8):
    """Stratified subset: 8 per angle level, themes spread as evenly as possible (fixed seed)."""
    info = sample_info()
    rng = np.random.default_rng(253)
    ids = []
    for lv, g in info.groupby('level'):
        g = g.sample(frac=1, random_state=int(rng.integers(1e6)))
        g = g.assign(k=g.groupby('theme').cumcount()).sort_values(['k', 'theme'])
        ids += list(g.id[:n_per_level])
    return sorted(ids)


def run_easy(best=None):
    best = best or best_method()
    ids = easy_subset()
    for m in EASY_METHODS:
        name = best if m == 'BEST' else m
        fn = FN[name]
        out = 'easy32_' + name
        if os.path.exists(_csv(out)):
            continue
        t0 = time.time()
        df = E.evaluate(STUDY, out, fn, 'perspective', ids=ids, engines=('tesseract', 'easyocr'), workers=2)
        print(f'{out:30s} tess CER {df.tesseract_cer.mean():.4f} easy CER {df.easyocr_cer.mean():.4f} '
              f'({time.time() - t0:.0f}s)', flush=True)


# ---------------------------------------------------------------- SmartDoc-QA (existing dataset)

SD = os.path.join(ROOT, 'data', 'smartdoc_qa', 'Dataset SmartDoc-QA')
SD_METHODS = ['none', 'baseline_contour', 'screen_adapted', 'ai_cornernet']


def smartdoc_images(kind='M'):
    """kind 'M': the 40 multi-distortion images (perspective angles a/b + lighting L2-L4, no blur);
    kind 'S': the 50 single-distortion *lighting* images (frontal a0_b0, lighting L1-L5, no blur),
    which separate the lighting condition from the viewpoint (in the M subset L3 only occurs with
    the a-10_b5 / a5_b10 views)."""
    fs = sorted(glob.glob(os.path.join(SD, 'Captured_Images', 'Samsung_phone', 'Images', f'{kind}_*.jpg')))
    return [f for f in fs if '_Mb' not in f and '_Ob' not in f]


def _sd_one(args):
    path, name = args
    fn = FN[name]
    m = re.search(r'_D(\d+)_L(\d)_r35_a(-?\d+)_b(-?\d+)', os.path.basename(path))
    doc, light, a, b = (int(x) for x in m.groups())
    gt = open(os.path.join(SD, 'Ground_truth', f'page_{doc}.txt'), encoding='utf-8-sig').read()
    photo = cv2.imread(path)[..., ::-1].copy()
    row = {'id': os.path.basename(path)[:-4], 'doc': doc, 'light': light, 'angle_a': a, 'angle_b': b, 'method': name}
    t0 = time.time()
    if name == 'none':
        img = photo
    else:
        det = E.resolve(fn)(photo)
        c = np.asarray(det['corners'], float)
        row['quad_area'] = float(cv2.contourArea(c.astype(np.float32)) / (photo.shape[0] * photo.shape[1]))
        aspect = det.get('aspect')
        if not aspect:
            w = (np.linalg.norm(c[1] - c[0]) + np.linalg.norm(c[2] - c[3])) / 2
            h = (np.linalg.norm(c[3] - c[0]) + np.linalg.norm(c[2] - c[1])) / 2
            aspect = w / h
        row['aspect'] = aspect
        img = S.rectify(photo, c, 2400, aspect=aspect)
    row['method_time'] = time.time() - t0
    # the Samsung captures are landscape with the page rotated by 90 deg (same for all images)
    img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    txt = ocr.tesseract(img)
    row.update({f'tesseract_{k}': v for k, v in M.text_scores(gt, txt).items()})
    return row


def run_smartdoc(methods=None, workers=WORKERS):
    """Resumable: rows already in tables/smartdoc_qa.csv are skipped; every finished row is appended
    to the CSV immediately (a run that is killed half-way keeps its rows)."""
    from multiprocessing import Pool
    out = os.path.join(TAB, 'smartdoc_qa.csv')
    os.makedirs(TAB, exist_ok=True)
    done = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame(columns=['id', 'method'])
    have = set(zip(done['id'], done['method']))
    todo = [(p, m) for m in (methods or SD_METHODS) for p in smartdoc_images('M') + smartdoc_images('S')
            if (os.path.basename(p)[:-4], m) not in have]
    print(f'SmartDoc-QA: {len(todo)} (image, method) pairs to do', flush=True)
    cols = list(done.columns) if len(done.columns) > 2 else None
    with Pool(workers, maxtasksperchild=10) as pool:
        for k, row in enumerate(pool.imap_unordered(_sd_one, todo)):
            df = pd.DataFrame([row])
            if cols is None:
                cols = list(df.columns)
                df[cols].to_csv(out, index=False)
            else:
                df.reindex(columns=cols).to_csv(out, mode='a', header=False, index=False)
            print(k, row['id'], row['method'], round(row['tesseract_cer'], 4), flush=True)
    df = pd.read_csv(out)
    print(df.groupby('method')[['tesseract_cer', 'tesseract_wer', 'tesseract_wf1', 'method_time']].mean().round(4))


# ---------------------------------------------------------------- tables


def _md(df, floatfmt=3, index=True):
    """Minimal DataFrame -> GitHub markdown table (no tabulate dependency in the environment)."""
    df = df.reset_index() if index else df
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return '' if np.isnan(v) else f'{v:.{floatfmt}f}'
        return str(v)
    head = [str(c) if not isinstance(c, tuple) else ' '.join(map(str, c)) for c in df.columns]
    lines = ['| ' + ' | '.join(head) + ' |', '|' + '|'.join('---' for _ in head) + '|']
    lines += ['| ' + ' | '.join(cell(v) for v in row) + ' |' for row in df.itertuples(index=False)]
    return '\n'.join(lines)


def _fmt(df, floatfmt=3):
    return _md(df, floatfmt)


def _pstats(a, b, higher_better=False):
    """Paired comparison of two per-photo Series (same logic as evalkit.paired_compare): mean of
    each, mean difference b - a, Wilcoxon signed-rank p on the non-zero differences, and
    'b better/tie/worse' counts (better = lower, or higher if higher_better)."""
    from scipy.stats import wilcoxon
    a, b = a.align(b, join='inner')
    d = (b - a).dropna()
    nz = d[d.abs() > 1e-9]
    p = wilcoxon(nz).pvalue if len(nz) >= 5 else np.nan
    better, worse = ((d > 1e-9).sum(), (d < -1e-9).sum()) if higher_better else ((d < -1e-9).sum(), (d > 1e-9).sum())
    return {'n': len(d), 'mean_a': a.mean(), 'mean_b': b.mean(), 'diff': d.mean(), 'wilcoxon_p': p,
            'b better/tie/worse': f'{better}/{(d.abs() <= 1e-9).sum()}/{worse}'}


def _mcnemar(a, b):
    """Exact McNemar test on paired booleans (success of a vs b): (only-a, only-b, p)."""
    from scipy.stats import binomtest
    a, b = a.align(b, join='inner')
    na, nb = int((a & ~b).sum()), int((b & ~a).sum())
    return na, nb, (binomtest(nb, na + nb, 0.5).pvalue if na + nb else 1.0)


def run_tables():
    from screenocr.methods import perspective as P
    os.makedirs(TAB, exist_ok=True)
    names = [m[0] for m in METHODS if os.path.exists(_csv(m[0]))]
    cats = {m[0]: m[2] for m in METHODS}
    dfs = {n: load(n) for n in names}
    S_ = {n: d.set_index('id') for n, d in dfs.items()}
    nosheet = sample_info().set_index('id').theme != 'sheet'
    fmp = os.path.join(TAB, 'failure_modes.csv')
    fm = pd.read_csv(fmp) if os.path.exists(fmp) else None
    if fm is not None and 'eff_aspect_err' not in fm:  # failure_modes.csv written by an older version
        fm['eff_aspect_err'] = fm.aspect_err.fillna(fm.side_aspect_err)
        fm['area_ratio'] = np.nan
    out = []

    # T1 overall. Aspect error = error of the aspect actually used for rectification: the returned
    # (metric) aspect, or for aspect=None methods the mean-side-length rule evalkit applies; computed
    # from the corners stored in failure_modes.csv (run_persp.py failures).
    rows, check = [], []
    for n in names:
        d = dfs[n]
        asp = fm[fm.method == n].eff_aspect_err if fm is not None and n in set(fm.method) else pd.Series(dtype=float)
        if n == 'oracle':
            asp = pd.Series([0.0])
        if fm is not None and n in set(fm.method):  # failure_modes must reproduce the evaluation's corners
            j = fm[fm.method == n].set_index('id').corner_err
            check.append(f'{n} {float((j - S_[n].corner_err).abs().max()):.1e}')
        rows.append({'method': n, 'category': cats[n],
                     'corner_err_mean': d.get('corner_err', pd.Series(dtype=float)).mean(),
                     'corner_err_median': d.get('corner_err', pd.Series(dtype=float)).median(),
                     'success_<2%': d['success'].mean() if 'success' in d else np.nan,
                     'aspect_err_mean_%': asp.mean(), 'aspect_err_median_%': asp.median(),
                     'CER': d.tesseract_cer.mean(), 'WER': d.tesseract_wer.mean(), 'wF1': d.tesseract_wf1.mean(),
                     # Tesseract's column/row reading order on 'sheet' tables flips between near-identical
                     # inputs, which makes their CER bimodal; this column shows CER without them
                     'CER_no_sheet': d[d.theme != 'sheet'].tesseract_cer.mean(),
                     'time_s': d.method_time.mean() if n not in ('none', 'oracle') else np.nan})
    t1 = pd.DataFrame(rows).set_index('method')
    out.append('## T1. Overall (test, n=120, Tesseract)\n\naspect error: of the aspect used for rectification (returned '
               'metric aspect, or the mean-side-length rule for aspect=None methods), mean and median over the 120 photos. '
               'time_s: mean method_time of the 3-worker evaluation on the loaded machine (single-process runtime: T11).\n\n'
               + _fmt(t1) + ('\n\n(check: max |corner_err(failure_modes) - corner_err(eval CSV)| per method: ' +
                             ', '.join(check) + ')' if check else ''))

    # T2 per angle level
    main = [n for n in MAIN if n in names]
    lv = pd.concat([dfs[n].assign(method=n) for n in main])
    t2c = lv.pivot_table(index='method', columns='lab_level', values='tesseract_cer', aggfunc='mean').loc[main]
    t2r = lv.pivot_table(index='method', columns='lab_level', values='tesseract_wer', aggfunc='mean').loc[main]
    t2w = lv.pivot_table(index='method', columns='lab_level', values='tesseract_wf1', aggfunc='mean').loc[main]
    t2n = lv[lv.theme != 'sheet'].pivot_table(index='method', columns='lab_level', values='tesseract_cer',
                                              aggfunc='mean').loc[main]
    det = [n for n in main if n not in ('none', 'oracle')]
    t2s = lv[lv.method.isin(det)].pivot_table(index='method', columns='lab_level', values='success', aggfunc='mean').loc[det]
    t2e = lv[lv.method.isin(det)].pivot_table(index='method', columns='lab_level', values='corner_err',
                                               aggfunc='median').loc[det]
    out.append('## T2. Per angle level (deg)\n\nCER\n\n' + _fmt(t2c) + '\n\nCER without `sheet`\n\n' + _fmt(t2n) +
               '\n\nWER\n\n' + _fmt(t2r) + '\n\nwF1\n\n' + _fmt(t2w) +
               '\n\ndetection success (corner error < 2% of diagonal)\n\n' + _fmt(t2s) +
               '\n\nmedian corner error (% of diagonal)\n\n' + _fmt(t2e))

    # T3 dark vs light themes, per theme
    lv['group'] = np.where(lv.dark, 'dark', 'light')
    t3c = pd.concat({k: lv.pivot_table(index='method', columns='group', values='tesseract_' + k, aggfunc='mean').loc[main]
                     for k in ('cer', 'wer', 'wf1')}, axis=1)
    t3s = lv[lv.method.isin(det)].pivot_table(index='method', columns='group', values='success', aggfunc='mean').loc[det]
    t3t = lv[lv.method.isin(det)].pivot_table(index='method', columns='theme', values='success', aggfunc='mean').loc[det]
    t3tc = lv.pivot_table(index='method', columns='theme', values='tesseract_cer', aggfunc='mean').loc[main]
    ngrp = lv[lv.method == main[0]].group.value_counts().to_dict()
    out.append(f'## T3. Dark vs light content (n = {ngrp})\n\nCER / WER / wF1\n\n' + _fmt(t3c) + '\n\ndetection success\n\n' +
               _fmt(t3s) + '\n\ndetection success per theme\n\n' + _fmt(t3t) + '\n\nCER per theme\n\n' + _fmt(t3tc))

    # T4 paired statistics vs none and vs the unadapted baseline
    rows = []
    for ref in ('none', 'baseline_contour'):
        for n in names:
            if n in (ref, 'none') or (ref == 'baseline_contour' and n == 'oracle'):
                continue
            for metric in ('tesseract_cer', 'tesseract_wf1'):
                r = _pstats(S_[ref][metric], S_[n][metric], metric.endswith('wf1'))
                rows.append({'ref': ref, 'method': n, 'metric': metric, 'mean_ref': r['mean_a'], 'mean_method': r['mean_b'],
                             'diff': r['diff'], 'wilcoxon_p': r['wilcoxon_p'], 'better/tie/worse': r['b better/tie/worse']})
    t4 = pd.DataFrame(rows)
    out.append('## T4. Paired comparisons (Wilcoxon signed-rank; better/tie/worse counted per sample, for wF1 '
               '"better" = higher)\n\n' + _md(t4, 4, index=False))

    # T4c gap to the oracle corners
    rows = []
    for n in ('screen_adapted', 'hybrid', 'ai_cornernet', 'ai_cornernet_inset'):
        if n not in names:
            continue
        for metric, sub in [('tesseract_cer', 'all'), ('tesseract_cer', 'no sheet'), ('tesseract_wf1', 'all'),
                            ('tesseract_wf1', 'no sheet')]:
            a, b = S_['oracle'][metric], S_[n][metric]
            if sub == 'no sheet':
                a, b = a[nosheet.reindex(a.index)], b[nosheet.reindex(b.index)]
            r = _pstats(a, b, metric.endswith('wf1'))
            rows.append({'method': n, 'metric': metric, 'photos': f"{sub} (n={r['n']})", 'oracle': r['mean_a'],
                         'method_mean': r['mean_b'], 'diff': r['diff'], 'wilcoxon_p': r['wilcoxon_p'],
                         'method better/tie/worse': r['b better/tie/worse']})
    out.append('## T4c. Gap to the oracle corners (paired, Tesseract)\n\n' + _md(pd.DataFrame(rows), 4, index=False))

    # T4b variants vs the full adapted method (does each modification help OCR?)
    rows = []
    variants = [m for m in names if m.startswith('screen_adapted_')] + [m for m in ('ai_cornernet', 'ai_cornernet_inset',
                                                                                  'hybrid') if m in names]
    for n in variants:
        for metric in ('tesseract_cer', 'tesseract_wf1'):
            r = _pstats(S_['screen_adapted'][metric], S_[n][metric], metric.endswith('wf1'))
            rows.append({'variant': n, 'metric': metric, 'full': r['mean_a'], 'variant_mean': r['mean_b'],
                         'diff': r['diff'], 'wilcoxon_p': r['wilcoxon_p'], 'variant better/tie/worse': r['b better/tie/worse']})
    for a, b in [('screen_adapted_nobezel', 'screen_adapted_nobezel_rt'), ('screen_adapted_nolog', 'screen_adapted_nolog_rt'),
                 ('screen_adapted_nochroma', 'screen_adapted_nochroma_rt'), ('ai_cornernet', 'ai_cornernet_inset')]:
        if a in names and b in names:
            for metric in ('tesseract_cer', 'tesseract_wf1'):
                r = _pstats(S_[a][metric], S_[b][metric], metric.endswith('wf1'))
                rows.append({'variant': f'{b} vs {a}', 'metric': metric, 'full': r['mean_a'], 'variant_mean': r['mean_b'],
                             'diff': r['diff'], 'wilcoxon_p': r['wilcoxon_p'],
                             'variant better/tie/worse': r['b better/tie/worse']})
    out.append('## T4b. Variants vs the full screen_adapted (paired, Tesseract; last rows: re-tuned vs original '
               'ablation, inset vs plain CNN, where "full" is the second method)\n\n' + _md(pd.DataFrame(rows), 4, index=False))

    # T5 corner-error paired: adapted vs baseline, ablations vs full
    rows = []
    pairs = [('baseline_contour', 'screen_adapted')] + [('screen_adapted', m) for m in names if m.startswith('screen_adapted_')
                                                        and m != 'screen_adapted_noaspect']
    pairs += [('screen_adapted_nobezel', 'screen_adapted_nobezel_rt'), ('screen_adapted_nolog', 'screen_adapted_nolog_rt'),
              ('screen_adapted', 'ai_cornernet'), ('ai_cornernet', 'ai_cornernet_inset'), ('screen_adapted', 'hybrid'),
              ('ai_cornernet', 'hybrid')]
    for a, b in pairs:
        if a in names and b in names:
            r = _pstats(S_[a].corner_err, S_[b].corner_err)
            rows.append({'a': a, 'b': b, 'median_a': S_[a].corner_err.median(), 'median_b': S_[b].corner_err.median(),
                         'mean_a': r['mean_a'], 'mean_b': r['mean_b'], 'success_a': S_[a].success.mean(),
                         'success_b': S_[b].success.mean(), 'wilcoxon_p': r['wilcoxon_p'],
                         'b_better/tie/worse': r['b better/tie/worse']})
    if rows:
        out.append('## T5. Paired corner error (% of diagonal). Corner errors below ~0.05% are at the floor of the GT '
                   'definition (GT corners are the pixel-centre convention, ~0.04% from the visible active-area boundary). '
                   f'The inset CNN is *designed* to lie {P.CNN_INSET}% of the diagonal inside its CNN quad, so its corner error is not '
                   'a quality measure.\n\n'
                   + _md(pd.DataFrame(rows), 4, index=False))

    # T6 EasyOCR subset
    ez = sorted(glob.glob(os.path.join(RES, 'easy32_*.csv')))
    if ez:
        rows = []
        dark = sample_info().set_index('id').dark
        for f in ez:
            d = pd.read_csv(f)
            dk = d.id.map(dark).astype(bool)
            rows.append({'method': os.path.basename(f)[7:-4], 'n': len(d), 'tess_CER': d.tesseract_cer.mean(),
                         'tess_wF1': d.tesseract_wf1.mean(), 'easy_CER': d.easyocr_cer.mean(),
                         'easy_WER': d.easyocr_wer.mean(), 'easy_wF1': d.easyocr_wf1.mean(),
                         f'easy_CER_dark(n={int(dk.sum())})': d[dk].easyocr_cer.mean(),
                         f'easy_CER_light(n={int((~dk).sum())})': d[~dk].easyocr_cer.mean(),
                         'easy_time_s': d.easyocr_time.mean()})
        order = {m: i for i, m in enumerate(MAIN)}
        t6 = pd.DataFrame(rows).sort_values('method', key=lambda s: s.map(order)).set_index('method')
        rows = []
        for a, b in [('none', BEST), ('baseline_contour', BEST), (BEST, 'oracle')]:
            if os.path.exists(_csv('easy32_' + a)) and os.path.exists(_csv('easy32_' + b)):
                for metric in ('easyocr_cer', 'easyocr_wf1'):
                    r = _pstats(pd.read_csv(_csv('easy32_' + a)).set_index('id')[metric],
                                pd.read_csv(_csv('easy32_' + b)).set_index('id')[metric], metric.endswith('wf1'))
                    rows.append({'a': a, 'b': b, 'metric': metric, 'mean_a': r['mean_a'], 'mean_b': r['mean_b'],
                                 'wilcoxon_p': r['wilcoxon_p'], 'b_better/tie/worse': r['b better/tie/worse']})
        out.append('## T6. EasyOCR check (32-sample stratified subset, 8 per angle level)\n\n' + _fmt(t6) +
                   ('\n\npaired (EasyOCR)\n\n' + _md(pd.DataFrame(rows), 4, index=False) if rows else ''))

    # T7 SmartDoc-QA: M = multi-distortion (angles + lighting), S = lighting only, frontal
    sdp = os.path.join(TAB, 'smartdoc_qa.csv')
    if os.path.exists(sdp):
        from scipy.stats import wilcoxon
        sd_all = pd.read_csv(sdp)
        sd_all['set'] = sd_all.id.str[0]
        for st, title in [('M', 'multi-distortion images: lighting L2-L4 + perspective angles'),
                          ('S', 'single-distortion lighting images: frontal (a0_b0), lighting L1-L5')]:
            sd = sd_all[sd_all.set == st].copy()
            if not len(sd):
                continue
            sd['tilted'] = np.where((sd.angle_a != 0) | (sd.angle_b != 0), 'tilted', 'frontal')
            t7 = sd.pivot_table(index='method', columns='tilted', values='tesseract_cer', aggfunc='mean')
            t7['all_CER'] = sd.groupby('method').tesseract_cer.mean()
            t7['all_wF1'] = sd.groupby('method').tesseract_wf1.mean()
            t7['quad_area'] = sd.groupby('method').quad_area.mean() if 'quad_area' in sd else np.nan
            t7['time_s'] = sd.groupby('method').method_time.mean()
            t7 = t7.loc[[m for m in SD_METHODS if m in t7.index]]
            lt = sd.pivot_table(index='method', columns='light', values='tesseract_cer', aggfunc='mean')
            t7['by_light'] = [' / '.join(f'L{int(k)}: {v:.3f}' for k, v in lt.loc[m].items()) for m in t7.index]
            rows = []
            for ref, m in [('none', x) for x in SD_METHODS[1:]] + [('baseline_contour', 'screen_adapted'),
                                                                   ('baseline_contour', 'ai_cornernet')]:
                a = sd[sd.method == ref].set_index('id').tesseract_cer
                b = sd[sd.method == m].set_index('id').tesseract_cer
                a, b = a.align(b, join='inner')
                dd = (b - a)
                p = wilcoxon(dd[dd.abs() > 1e-9]).pvalue if (dd.abs() > 1e-9).sum() >= 5 else np.nan
                rows.append({'ref': ref, 'method': m, 'n': len(dd), 'CER_diff': dd.mean(), 'wilcoxon_p': p,
                             'better/tie/worse': f'{(dd < -1e-9).sum()}/{(dd.abs() <= 1e-9).sum()}/{(dd > 1e-9).sum()}'})
            views = sd[sd.method == 'none'].groupby('light').apply(
                lambda g: ', '.join(sorted(set(f'a{a}_b{b}' for a, b in zip(g.angle_a, g.angle_b)))), include_groups=False)
            out.append(f'## T7{"" if st == "M" else "b"}. SmartDoc-QA (existing dataset, paper documents, Samsung, '
                       f'n={sd.id.nunique()} {title})\n\n' + _fmt(t7) + '\n\n' + _md(pd.DataFrame(rows), 4, index=False) +
                       '\n\nviewpoints per lighting condition: ' + '; '.join(f'L{k}: {v}' for k, v in views.items()))

    # T8 aspect error per level (returned aspect only)
    asp = pd.concat([dfs[n].assign(method=n) for n in names if 'aspect_err' in dfs[n] and n not in ('none', 'oracle')])
    if len(asp):
        t8 = asp.pivot_table(index='method', columns='lab_level', values='aspect_err', aggfunc='mean')
        out.append('## T8. Aspect-ratio error (% of the true aspect, mean) per angle level\n\n' +
                   '(only methods that return an aspect; for aspect=None methods evalkit uses the mean side lengths, '
                   'whose error is in T9)\n\n' + _fmt(t8))

    if fm is not None:
        f = fm[fm.method.isin(FAIL_TABLE)].copy()
        f['group'] = np.where(f.theme.isin(DARK_THEMES), 'code_dark/terminal', 'other themes')
        t9 = pd.crosstab([f.method, f.group], f['mode'])
        f['bezel'] = f.bezel_albedo.map(lambda a: f'{"silver" if a > 0.1 else "black"} {a:.2f}')  # label, not a float
        t9b = pd.crosstab([f.method, f.bezel], f['mode'])
        t9c = f.pivot_table(index='method', columns='level', values='side_aspect_err', aggfunc='median')
        t9d = f.pivot_table(index='method', columns='level', values='aspect_err', aggfunc='median')
        fails = f[f.corner_err >= 2]
        t9e = fails.groupby('method').agg(n_fail=('id', 'size'), within_1pct_of_outer=('err_vs_outer', lambda e: (e < 1).mean()),
                                          enclose_gt=('area_ratio', lambda a: (a > 1).mean()),
                                          area_ratio_median=('area_ratio', 'median'), err_median=('corner_err', 'median'))
        out.append('## T9. Failure modes (success < 2%; "outer bezel" = within 1% of the outer monitor boundary)\n\n' +
                   _md(t9, 0) + '\n\nby bezel albedo (0.03/0.05 black, 0.25 silver)\n\n' + _md(t9b, 0) +
                   '\n\nall failures (corner err >= 2%): fraction within 1% of the outer monitor outline, fraction whose quad '
                   'encloses the GT area (area ratio > 1)\n\n' + _md(t9e, 3) +
                   '\n\nmedian aspect error [%] per tilt level, mean-side-length rule on each method\'s corners\n\n' +
                   _md(t9c, 2) + '\n\nmedian aspect error [%] of the returned (metric) aspect\n\n' + _md(t9d, 2))

    # T10 robustness under blur + glare: combo DEV set (train distribution, make_persp_dev.py ... combo;
    # persp_dev.py <method> dev 1000 3 0 combo --ocr). Nothing was tuned on it. The first 40 samples
    # were available when the pipeline detector was chosen; samples 40-119 were generated afterwards
    # as a confirmation set.
    t10 = {}
    for m in COMBO_METHODS:
        p = os.path.join(ROOT, 'logs', 'persp_dev', f'{m}_dev_combo.csv')
        if os.path.exists(p):
            t10[m] = pd.read_csv(p).set_index('id')
    if t10:
        blocks = []
        for sub, sel in [('all', lambda i: np.ones(len(i), bool)), ('first 40', lambda i: i < 'combo_9040'),
                         ('new 80', lambda i: i >= 'combo_9040')]:
            rows = []
            for m, d in t10.items():
                d = d[sel(d.index)]
                dk = d.theme.isin(DARK_THEMES)
                row = {'method': m, 'n': len(d), 'success_<2%': (d.corner_err < 2).mean(),
                       f'success_dark(n={int(dk.sum())})': (d[dk].corner_err < 2).mean(),
                       f'success_other(n={int((~dk).sum())})': (d[~dk].corner_err < 2).mean(),
                       'err<1%': (d.corner_err < 1).mean(), 'corner_err_mean': d.corner_err.mean(),
                       'corner_err_median': d.corner_err.median(), 'aspect_err_mean': d.aspect_err.mean(),
                       'aspect_err_median': d.aspect_err.median()}
                if 'tesseract_cer' in d:
                    row.update({'CER': d.tesseract_cer.mean(), 'CER_no_sheet': d[d.theme != 'sheet'].tesseract_cer.mean(),
                                'CER_dark': d[dk].tesseract_cer.mean(), 'CER_light': d[~dk].tesseract_cer.mean(),
                                'wF1': d.tesseract_wf1.mean()})
                rows.append(row)
            blocks.append(f'{sub}\n\n' + _md(pd.DataFrame(rows), 3, index=False))
        rows = []
        if 'hybrid' in t10:
            h = t10['hybrid']
            for m, d in t10.items():
                if m in ('hybrid', 'oracle'):
                    continue
                na, nb, p = _mcnemar(d.corner_err < 2, h.corner_err < 2)
                rc = _pstats(d.corner_err, h.corner_err)
                row = {'other': m, 'n': rc['n'], 'success only other / only hybrid': f'{na} / {nb}', 'McNemar_exact_p': p,
                       'corner_err hybrid better/tie/worse': rc['b better/tie/worse'], 'corner_err_wilcoxon_p': rc['wilcoxon_p']}
                if 'tesseract_cer' in d and 'tesseract_cer' in h:
                    r = _pstats(d.tesseract_cer, h.tesseract_cer)
                    row.update({'CER other': r['mean_a'], 'CER hybrid': r['mean_b'], 'CER_wilcoxon_p': r['wilcoxon_p'],
                                'CER hybrid better/tie/worse': r['b better/tie/worse']})
                rows.append(row)
        out.append('## T10. Detection under combined artifacts (blur + glare + noise): combo DEV set (train distribution; '
                   'no enhancement, rectification + Tesseract only). "dark" = code_dark/terminal. The corner error / success of '
                   'ai_cornernet_inset include its deliberate inset, so only its OCR columns are comparable.\n\n' + '\n\n'.join(blocks) +
                   ('\n\npaired vs hybrid (all samples)\n\n' + _md(pd.DataFrame(rows), 4, index=False) if rows else ''))

    # T12 OCR sensitivity to corner error, light vs dark content (all detector runs pooled). Confounded by
    # method and theme (the light 0.2-0.5% bin is mostly CNN runs and contains 'sheet' reading-order
    # flips); kept as a description, the causal version is the controlled experiment T13.
    det_runs = [n for n in names if n not in ('none', 'oracle', 'baseline_contour_aspect', 'screen_adapted_noaspect',
                                              'ai_cornernet_inset')]  # the inset is a deliberate offset, not an error
    pool = pd.concat([dfs[n] for n in det_runs])
    pool['corner_err_bin_%'] = pd.cut(pool.corner_err, [0, 0.2, 0.5, 1, 2, 5, 100])
    pool['content'] = np.where(pool.dark, 'dark', 'light')
    pool['empty'] = pool.tesseract_cer >= 0.99
    blocks = []
    for sub, d in [('all themes', pool), ('without sheet', pool[pool.theme != 'sheet'])]:
        t12 = pd.concat({'CER': d.pivot_table(index='corner_err_bin_%', columns='content', values='tesseract_cer',
                                              aggfunc='mean', observed=True),
                         'frac_CER>=0.99': d.pivot_table(index='corner_err_bin_%', columns='content', values='empty',
                                                         aggfunc='mean', observed=True),
                         'n': d.pivot_table(index='corner_err_bin_%', columns='content', values='id', aggfunc='count',
                                            observed=True)}, axis=1)
        t12.index = t12.index.astype(str)
        blocks.append(f'{sub}\n\n' + _fmt(t12))
    out.append(f'## T12. Tesseract CER vs corner error, dark vs light content (pooled over {len(det_runs)} detector runs: '
               f'{", ".join(det_runs)}). Descriptive only: the bins are confounded by method and theme; see T13 for the '
               'controlled experiment.\n\n' + '\n\n'.join(blocks))

    # T13 controlled bezel-sliver experiment on the dev set (experiments/persp_margin.py)
    mp = os.path.join(ROOT, 'logs', 'persp_dev', 'margin_dev.csv')
    if os.path.exists(mp):
        mg = pd.read_csv(mp)
        mg['content'] = np.where(mg.dark, 'dark', 'light')
        mg['empty'] = mg.n_chars == 0
        blocks = []
        for kind, title in [('gt', 'GT corners, every side moved by pct % of the diagonal (+ outwards = bezel sliver inside '
                                   'the crop, - = inset)'), ('cnn', 'CNN corners inset by pct %')]:
            d = mg[mg.kind == kind]
            t = pd.concat({'CER': d.pivot_table(index='pct', columns='content', values='tesseract_cer', aggfunc='mean'),
                           'wF1': d.pivot_table(index='pct', columns='content', values='tesseract_wf1', aggfunc='mean'),
                           'empty output': d.pivot_table(index='pct', columns='content', values='empty', aggfunc='mean'),
                           'corner_err': d.pivot_table(index='pct', columns='content', values='corner_err', aggfunc='mean')},
                          axis=1)
            t[('CER', 'all')] = d.groupby('pct').tesseract_cer.mean()
            blocks.append(title + '\n\n' + _fmt(t))
        nd = mg[(mg.kind == 'gt') & (mg.pct == 0)].dark
        out.append(f'## T13. Controlled bezel-sliver experiment (dev set, train distribution, no `sheet`; dark n={int(nd.sum())}, '
                   f'light n={int((~nd).sum())}; experiments/persp_margin.py)\n\n' + '\n\n'.join(blocks))

    # T14 Tesseract test-retest noise (run_persp.py jitter)
    jp = os.path.join(TAB, 'ocr_jitter.csv')
    if os.path.exists(jp):
        jt = pd.read_csv(jp).set_index('id')
        rows = []
        for sub, sel in [('all', jt.index), ('no sheet', jt.index[jt.theme != 'sheet']), ('sheet', jt.index[jt.theme == 'sheet'])]:
            for metric in ('tesseract_cer', 'tesseract_wf1'):
                a, b = S_['oracle'].loc[sel, metric], jt.loc[sel, metric]
                d = (b - a).abs()
                r = _pstats(a, b, metric.endswith('wf1'))
                rows.append({'photos': f'{sub} (n={len(sel)})', 'metric': metric, 'oracle': a.mean(), 'shifted': b.mean(),
                             'mean_|diff|': d.mean(), 'median_|diff|': d.median(), 'max_|diff|': d.max(),
                             'frac_|diff|>0.05': (d > 0.05).mean(), 'wilcoxon_p': r['wilcoxon_p']})
        out.append(f'## T14. Tesseract test-retest noise: oracle rectification vs the same with the GT corners shifted by '
                   f'{jt.shift_px.iloc[0]} px in x and y (median 0.018% of the diagonal)\n\n' + _md(pd.DataFrame(rows), 4, index=False))

    tp = os.path.join(TAB, 'timing.csv')
    if os.path.exists(tp):
        t = pd.read_csv(tp)
        t11 = t.groupby('method').time_s.agg(['median', 'mean', 'max']).loc[[m for m in TIMING if m in set(t.method)]]
        out.append(f'## T11. Detector runtime per 2400x1800 photo [s] (single process, {t.id.nunique()} test photos, '
                   f'run_persp.py timing; machine shared with other jobs, load average {t.load.mean():.0f})\n\n' + _fmt(t11))

    txt = '\n\n'.join(out) + '\n'
    open(os.path.join(TAB, 'tables.md'), 'w').write(txt)
    print(txt)


FAIL_TABLE = ['baseline_contour', 'screen_adapted', 'screen_adapted_nobezel', 'screen_adapted_nobezel_rt', 'ai_cornernet',
              'ai_cornernet_inset', 'hybrid']
COMBO_METHODS = ['baseline_contour', 'screen_adapted', 'ai_cornernet', 'ai_cornernet_inset', 'hybrid', 'oracle']


# ---------------------------------------------------------------- runtime

TIMING = ['baseline_contour', 'screen_adapted', 'screen_adapted_norefine', 'ai_cornernet', 'hybrid']


def run_timing(n_per_level=3):
    """Wall-clock time of each detector in ONE process (the eval CSVs' method_time was measured
    with 3 workers on a heavily loaded machine). The CNN is warmed up once before timing."""
    from screenocr.methods import perspective as P
    info = sample_info()
    ids = sorted(info.groupby('level').head(n_per_level).id)
    P.cnn_corners(D.load(ids[0])['photo'])  # load weights / warm up torch outside the timed region
    rows = []
    for sid in ids:
        ph = D.load(sid)['photo']
        for m in TIMING:
            t0 = time.perf_counter()
            getattr(P, m)(ph)
            rows.append({'id': sid, 'method': m, 'time_s': time.perf_counter() - t0, 'load': os.getloadavg()[0]})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(TAB, 'timing.csv'), index=False)
    print(df.groupby('method').time_s.agg(['median', 'mean', 'max']).round(3))


# ---------------------------------------------------------------- Tesseract test-retest noise


def _jitter_one(args):
    sid, shift = args
    rec = D.load(sid)
    rw, rh = rec['rect_size']
    img = S.rectify(rec['photo'], np.asarray(rec['meta']['corners'], float) + shift, rw, rh)
    sc = M.text_scores(rec['text'], ocr.tesseract(img))
    return {'id': sid, 'theme': rec['page']['theme'], 'shift_px': shift, **{f'tesseract_{k}': v for k, v in sc.items()}}


def run_jitter(shift=0.25, workers=WORKERS):
    """How much does Tesseract's output change under a geometrically irrelevant change of the input?
    The oracle rectification is repeated with the GT corners shifted by `shift` photo pixels in x
    and y (median 0.018% of the diagonal, a third of the adapted detector's median corner error)
    and compared with oracle.csv. -> tables/ocr_jitter.csv"""
    from multiprocessing import Pool
    with Pool(workers) as pool:
        rows = list(pool.imap(_jitter_one, [(s, shift) for s in D.list_ids(STUDY)]))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(TAB, 'ocr_jitter.csv'), index=False)
    o = pd.read_csv(_csv('oracle')).set_index('id').tesseract_cer
    d = (df.set_index('id').tesseract_cer - o).abs()
    print(f'mean |dCER| {d.mean():.4f}, photos with |dCER| > 0.05: {(d > 0.05).sum()}/{len(d)}')


# ---------------------------------------------------------------- failure modes


def outer_quad(rec):
    """Image corners of the outer edge of the bezel (= the whole monitor face) from the GT geometry."""
    Hm = np.asarray(rec['meta']['H'])
    ws, hs = rec['meta']['screen_size']
    P_ = int(rec['params']['bezel'])  # simulate() truncates the bezel width
    pts = np.array([[-P_, -P_, 1], [ws + P_, -P_, 1], [ws + P_, hs + P_, 1], [-P_, hs + P_, 1]], float) @ Hm.T
    return pts[:, :2] / pts[:, 2:]


def _fail_one(sid):
    from screenocr.methods import perspective as P
    rec = D.load(sid)
    gt, oq = np.asarray(rec['meta']['corners']), outer_quad(rec)
    ws, hs = rec['meta']['screen_size']
    rows = []
    for m in DETECTORS:
        det = E.resolve(FN[m])(rec['photo'])
        c = np.asarray(det['corners'], float)
        e, eo = M.corner_error(c, gt), M.corner_error(c, oq)
        full = M.corner_error(c, P.full_frame(rec['photo'])) < 1
        mode = 'success' if e < 2 else 'outer bezel' if eo < 1 else 'full frame' if full else 'wrong quad'
        side = abs(side_aspect(c) / (ws / hs) - 1) * 100
        ret = abs(det['aspect'] / (ws / hs) - 1) * 100 if det.get('aspect') else np.nan
        gt_area = cv2.contourArea(gt.astype(np.float32))
        rows.append({'id': sid, 'method': m, 'theme': rec['page']['theme'], 'level': rec['labels']['level'],
                     'bezel_albedo': rec['params']['bezel_albedo'], 'corner_err': e, 'err_vs_outer': eo, 'mode': mode,
                     'area_ratio': cv2.contourArea(c.astype(np.float32)) / gt_area,
                     # aspect error of the mean-side-length rule (what evalkit uses for aspect=None) on these corners
                     'side_aspect_err': side,
                     'aspect_err': ret,  # error of the aspect the method returns (metric), NaN if None
                     'eff_aspect_err': side if np.isnan(ret) else ret,  # the aspect actually used to rectify
                     'corners': json.dumps(np.round(c, 3).tolist())})
    return rows


def run_failures(workers=WORKERS):
    """For every detector and test photo: corners, aspect errors and a failure class: success (< 2%
    of the diagonal), 'outer bezel' (within 1% of the outer monitor boundary: geometry right, bezel
    included), 'full frame' (fallback) or 'wrong quad'. Detection only (no OCR)."""
    from multiprocessing import Pool
    with Pool(workers) as pool:
        rows = [r for rs in pool.imap(_fail_one, D.list_ids(STUDY)) for r in rs]
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(TAB, 'failure_modes.csv'), index=False)
    print(pd.crosstab(df.method, df['mode']))


# ---------------------------------------------------------------- figures

COL = {'baseline_contour': '#2a78d6', 'screen_adapted': '#eb6834', 'ai_cornernet': '#1baf7a', 'hybrid': '#6250d6',
       'ai_cornernet_inset': '#e0a40b', 'none': '#8a8984', 'oracle': '#0b0b0b'}
LBL = {'baseline_contour': 'baseline (contour)', 'screen_adapted': 'screen-adapted', 'ai_cornernet': 'CNN corners',
       'ai_cornernet_inset': 'CNN corners, inset', 'hybrid': 'hybrid (CNN + lines)', 'none': 'no correction',
       'oracle': 'oracle corners'}


def side_aspect(c):
    c = np.asarray(c, float)
    w = (np.linalg.norm(c[1] - c[0]) + np.linalg.norm(c[2] - c[3])) / 2
    h = (np.linalg.norm(c[3] - c[0]) + np.linalg.norm(c[2] - c[1])) / 2
    return w / h


def _style(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(True, color='#e4e3df', lw=0.6)
    ax.set_axisbelow(True)


OFFSET = ('ai_cornernet_inset',)  # deliberately offset corners: left out of the corner-error / success plots


def run_figs():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    os.makedirs(FIGS, exist_ok=True)
    names = [n for n in MAIN if os.path.exists(_csv(n))]
    dfs = {n: load(n) for n in names}
    levels = sorted(dfs['none'].lab_level.unique())

    # 1) CER (and wF1, success) vs angle
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.8))
    for n in names:
        d = dfs[n]
        g = d.groupby('lab_level')
        st = _line_style(n)
        axs[0].plot(levels, g.tesseract_cer.mean().loc[levels], color=COL[n], label=LBL[n], **st)
        axs[1].plot(levels, g.tesseract_wf1.mean().loc[levels], color=COL[n], label=LBL[n], **st)
        if 'success' in d and n not in OFFSET:
            axs[2].plot(levels, 100 * g.success.mean().loc[levels], color=COL[n], label=LBL[n], **st)
    for ax, t in zip(axs, ['Tesseract CER (lower is better)', 'word F1 (higher is better)',
                           'detection success, corner err < 2% [%]']):
        _style(ax)
        ax.set_xticks(levels)
        ax.set_xlabel('camera tilt level [deg]')
        ax.set_title(t, fontsize=10, loc='left')
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=8, frameon=False, ncol=len(l), loc='lower center')
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(FIGS, 'persp_cer_vs_angle.png'), dpi=150)
    plt.close(fig)

    # 2) corner-error CDF (+ dark/light split)
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
    for k, (ax, sub) in enumerate(zip(axs, ['all', 'dark'])):
        for n in [m for m in names if m not in ('none', 'oracle') and m not in OFFSET]:
            d = dfs[n]
            e = np.sort(d.corner_err.values if sub == 'all' else d[d.dark].corner_err.values)
            ax.step(np.maximum(e, 1e-3), np.arange(1, len(e) + 1) / len(e) * 100, where='post', color=COL[n],
                    lw=1.5 if n in ('hybrid', 'ai_cornernet_inset') else 2,
                    ls={'hybrid': ':', 'ai_cornernet_inset': '-.'}.get(n, '-'), label=LBL[n])
        ax.axvline(2, color='#8a8984', lw=1, ls=':')
        ax.text(2.1, 4, '2% (success)', fontsize=8, color='#52514e')
        ax.set_xscale('log')
        ax.set_xlim(0.01, 60)
        ax.set_xlabel('corner error [% of diagonal]')
        ax.set_ylabel('cumulative % of photos')
        ax.set_title('all test photos (n=120)' if sub == 'all' else
                     f'dark content only (n={int(dfs["none"].dark.sum())})', fontsize=10, loc='left')
        _style(ax)
    axs[0].legend(fontsize=8, frameon=False, loc='upper left')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'persp_corner_cdf.png'), dpi=150)
    plt.close(fig)

    # 3) aspect-ratio error vs angle: mean side lengths vs metric rectification (same corners)
    if 'screen_adapted' in dfs:
        info = sample_info().set_index('id')
        rows = []
        from screenocr.methods import perspective as P
        for sid in dfs['screen_adapted'].id:
            rec = D.load(sid)
            c = np.asarray(rec['meta']['corners'])
            true = info.loc[sid, 'aspect']
            rows.append({'level': info.loc[sid, 'level'],
                         'mean side lengths': abs(side_aspect(c) / true - 1) * 100,
                         'metric (Zhang-He, f from 66 deg)': abs(P.zhang_he_aspect(c, P.focal_from_hfov(2400), 1200, 900) / true - 1) * 100,
                         'metric, f +20%': abs(P.zhang_he_aspect(c, 1.2 * P.focal_from_hfov(2400), 1200, 900) / true - 1) * 100,
                         'metric, f -20%': abs(P.zhang_he_aspect(c, 0.8 * P.focal_from_hfov(2400), 1200, 900) / true - 1) * 100})
        a = pd.DataFrame(rows).groupby('level').mean()
        a.to_csv(os.path.join(TAB, 'aspect_gt_corners.csv'))
        fig, ax = plt.subplots(figsize=(5.2, 3.6))
        for col, c, ls in zip(a.columns, ['#2a78d6', '#eb6834', '#1baf7a', '#6250d6'], ['-', '-', '--', ':']):
            ax.plot(a.index, a[col], ls, color=c, lw=2, marker='o', ms=6, label=col)
        _style(ax)
        ax.set_xticks(levels)
        ax.set_xlabel('camera tilt level [deg]')
        ax.set_title('aspect-ratio error with GT corners [%]', fontsize=10, loc='left')
        ax.legend(fontsize=8, frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(FIGS, 'persp_aspect.png'), dpi=150)
        plt.close(fig)

    # 4) dark vs light content: CER and detection success per method
    det = [n for n in names if n not in ('none', 'oracle') and n not in OFFSET]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    x = np.arange(2)
    for k, n in enumerate(names):
        d = dfs[n]
        cer = [d[d.dark].tesseract_cer.mean(), d[~d.dark].tesseract_cer.mean()]
        axs[0].bar(x + (k - (len(names) - 1) / 2) * 0.13, cer, 0.12, color=COL[n], label=LBL[n])
        if n in det:
            j = det.index(n)
            suc = [100 * d[d.dark].success.mean(), 100 * d[~d.dark].success.mean()]
            axs[1].bar(x + (j - (len(det) - 1) / 2) * 0.18, suc, 0.16, color=COL[n], label=LBL[n])
    nd, nl = int(dfs['none'].dark.sum()), int((~dfs['none'].dark).sum())
    for ax, t in zip(axs, ['Tesseract CER (lower is better)', 'detection success, corner err < 2% [%]']):
        _style(ax)
        ax.set_xticks(x, [f'dark content (n={nd})', f'light content (n={nl})'])
        ax.set_title(t, fontsize=10, loc='left')
    axs[0].set_ylim(0, 0.95)
    axs[0].legend(fontsize=7, frameon=False, ncol=3, loc='upper center')
    axs[1].set_ylim(0, 115)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'persp_dark_light.png'), dpi=150)
    plt.close(fig)

    # 5) controlled bezel-sliver experiment (dev set) + CNN inset
    margin_fig(plt)

    # 6) qualitative: dark-theme baseline failures + a light-theme example
    qual(plt, dfs)


def margin_fig(plt):
    mp = os.path.join(ROOT, 'logs', 'persp_dev', 'margin_dev.csv')
    if not os.path.exists(mp):
        return
    mg = pd.read_csv(mp)
    mg['empty'] = 100.0 * (mg.n_chars == 0)
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
    for dark, col, lab in [(False, '#2a78d6', 'light content'), (True, '#0b0b0b', 'dark content')]:
        g = mg[(mg.kind == 'gt') & (mg.dark == dark)].groupby('pct')
        n = mg[(mg.kind == 'gt') & (mg.pct == 0) & (mg.dark == dark)].shape[0]
        axs[0].plot(g.tesseract_cer.mean().index, g.tesseract_cer.mean(), '-o', color=col, lw=2, ms=6, label=f'{lab} (n={n})')
        axs[1].plot(g.empty.mean().index, g.empty.mean(), '-o', color=col, lw=2, ms=6, label=f'{lab} (n={n})')
        c = mg[(mg.kind == 'cnn') & (mg.dark == dark)].groupby('pct').tesseract_cer.mean()
        axs[2].plot(c.index, c, '-o', color=col, lw=2, ms=6, label=lab)
    for ax in axs[:2]:
        ax.axvline(0, color='#8a8984', lw=1, ls=':')
        ax.set_xlabel('every side moved by [% of diagonal]  (- inset, + outwards)')
    axs[2].set_xlabel('CNN quad inset by [% of diagonal]')
    from screenocr.methods import perspective as P
    axs[2].axvline(P.CNN_INSET, color='#e0a40b', lw=1.5, ls='--')
    axs[2].text(P.CNN_INSET + 0.02, axs[2].get_ylim()[1] * 0.92, 'chosen', fontsize=8, color='#a07400')
    for ax, t in zip(axs, ['Tesseract CER, GT corners moved', 'empty Tesseract output [%], GT corners moved',
                           'Tesseract CER, CNN corners inset']):
        _style(ax)
        ax.set_title(t, fontsize=10, loc='left')
    axs[0].legend(fontsize=8, frameon=False, loc='upper left')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'persp_margin.png'), dpi=150)
    plt.close(fig)


def _line_style(n):
    """Reference curves dashed; the hybrid dotted with hollow markers because it coincides with the
    adapted detector on 119/120 test photos and would otherwise hide it."""
    if n in ('none', 'oracle'):
        return dict(ls='--', lw=2, marker='o', ms=6)
    if n == 'hybrid':
        return dict(ls=':', lw=1.5, marker='o', ms=8, mfc='none', mew=1.5)
    if n == 'ai_cornernet_inset':
        return dict(ls='-.', lw=1.5, marker='s', ms=5)
    return dict(ls='-', lw=2, marker='o', ms=6)


def _draw(im, c, col, s, th=4):
    cv2.polylines(im, [(np.asarray(c) * s).astype(np.int32)], True, col, th, cv2.LINE_AA)


def qual(plt, dfs):
    from screenocr.methods import perspective as P
    b, a = dfs['baseline_contour'].set_index('id'), dfs['screen_adapted'].set_index('id')
    j = b.join(a, lsuffix='_b', rsuffix='_a')
    dark_fail = j[(j.dark_b) & (j.corner_err_b > 2) & (j.corner_err_a < 1)].sort_values('lab_level_b')
    light_ok = j[(~j.dark_b) & (j.lab_level_b == 30)]
    adapted_fail = j[j.corner_err_a > 2]
    pick = list(dark_fail.index[[0, len(dark_fail) // 2, -1]] if len(dark_fail) >= 3 else dark_fail.index)
    pick += list(light_ok.index[:1]) + list(adapted_fail.index[:1])
    pick = list(dict.fromkeys(pick))[:5]
    fig, axs = plt.subplots(len(pick), 3, figsize=(13, 3.0 * len(pick)))
    axs = np.atleast_2d(axs)
    for r, sid in enumerate(pick):
        rec = D.load(sid)
        ph = rec['photo']
        s = 800 / ph.shape[1]
        im = cv2.resize(ph, (800, 600), interpolation=cv2.INTER_AREA)
        db, da = P.baseline_contour(ph), P.screen_adapted(ph)
        _draw(im, rec['meta']['corners'], (0, 200, 0), s, 2)
        if os.path.exists(P.MODEL_PATH):
            _draw(im, P.cnn_corners(ph), (98, 80, 214), s, 2)
        _draw(im, db['corners'], (42, 120, 214), s, 2)
        _draw(im, da['corners'], (235, 104, 52), s, 2)
        rb, ra = E.rectify_from(ph, db, 960), E.rectify_from(ph, da, 960)
        eb, ea = M.corner_error(db['corners'], rec['meta']['corners']), M.corner_error(da['corners'], rec['meta']['corners'])
        axs[r, 0].imshow(im)
        axs[r, 0].set_title(f"{sid}: {rec['page']['theme']}, tilt {rec['labels']['level']} deg", fontsize=9, loc='left')
        axs[r, 1].imshow(rb)
        axs[r, 1].set_title(f"baseline: corner err {eb:.1f}%, CER {b.loc[sid, 'tesseract_cer']:.2f}", fontsize=8, loc='left')
        axs[r, 2].imshow(ra)
        axs[r, 2].set_title(f"screen-adapted: corner err {ea:.2f}%, CER {a.loc[sid, 'tesseract_cer']:.2f}", fontsize=8,
                            loc='left')
        for ax in axs[r]:
            ax.axis('off')
    fig.suptitle('left: photo with detected quads (green = ground truth, blue = baseline contour, orange = screen-adapted, '
                 'purple = CNN)   middle: rectified by the baseline   right: rectified by the screen-adapted method',
                 fontsize=9, x=0.01, ha='left')
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(os.path.join(FIGS, 'persp_qualitative.png'), dpi=110)
    plt.close(fig)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    force = '--force' in sys.argv
    only = [a for a in sys.argv[2:] if not a.startswith('--')] or None
    if cmd in ('eval', 'all'):
        run_eval(force, only)
    if cmd in ('easy', 'all'):
        run_easy()
    if cmd in ('smartdoc', 'all'):
        run_smartdoc(only, int(os.environ.get('PERSP_WORKERS', WORKERS)))
    if cmd in ('failures', 'all'):
        run_failures()
    if cmd in ('jitter', 'all'):
        run_jitter()
    if cmd in ('timing', 'all'):
        run_timing()
    if cmd in ('tables', 'all'):
        run_tables()
    if cmd in ('figs', 'all'):
        run_figs()

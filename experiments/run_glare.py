"""Experiment driver for study 'glare' (Member C: reflections / glare / non-uniform illumination).

  python experiments/run_glare.py eval   [methods...]   # Tesseract on the full test set (180)
  python experiments/run_glare.py ablate [methods...]   # ablations on a 60-photo stratified test subset
  python experiments/run_glare.py easy                  # EasyOCR check, 32-sample stratified subset
  python experiments/run_glare.py smartdoc [methods...] # existing dataset: SmartDoc-QA lighting L1-L5
  python experiments/run_glare.py report                # tables -> results/glare/tables.md, stats
  python experiments/run_glare.py figs [sid]            # report/figs/glare_*.png
  python experiments/run_glare.py timing                # runtime (1 thread; ai_deglare 2 torch threads) -> timing.csv
  python experiments/run_glare.py fit-levels            # fit output-level constants on TRAIN ids
  python experiments/run_glare.py calib                 # R0_CAP and line-pitch accuracy on TRAIN / DEV ids
  python experiments/run_glare.py fidelity              # exposure-invariant PSNR -> results/glare/fidelity.csv
  python experiments/run_glare.py ai-fields             # AI field diagnosis (v1 vs v2) on the DEV set
  python experiments/run_glare.py polarity              # ground-truth page polarity (from the reference)
  python experiments/run_glare.py bg-flat               # residual glare on dark backgrounds (mult_only vs adapted)

All enhancement methods get the oracle-rectified photo (evalkit kind='enhance'), so this study
isolates the illumination artifact from geometry.  Results: results/glare/<method>.csv.
"""
import json
import os
import sys
import time

os.environ.setdefault('OMP_THREAD_LIMIT', '1')  # Tesseract: one thread per worker (shared machine)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from screenocr import datasets as D  # noqa: E402
from screenocr import evalkit as E  # noqa: E402
from screenocr import metrics as M  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'results', 'glare')
FIGS = os.path.join(ROOT, 'report', 'figs')
MOD = 'screenocr.methods.illumination'

# name -> (fn_path, category, short description)
METHODS = {
    'none': ('none', 'baseline', 'oracle-rectified photo, no enhancement'),
    'clahe': (f'{MOD}:clahe', 'conventional', 'CLAHE on L (clip 2, 8x8 tiles), unadapted'),
    'bg_divide': (f'{MOD}:bg_divide', 'conventional', 'closing+median background, I/B (paper flat-field), unadapted'),
    'homomorphic': (f'{MOD}:homomorphic', 'conventional', 'homomorphic filter (log high-pass), unadapted'),
    'sauvola': (f'{MOD}:sauvola', 'conventional', 'Sauvola binarisation (w=25, k=0.2), unadapted'),
    'screen_adapted': (f'{MOD}:screen_adapted', 'adapted', 'emissive-screen model I=E*B+R, envelopes, polarity, clipping'),
    'screen_adapted_full': (f'{MOD}:screen_adapted_full', 'adapted', 'screen_adapted, full-range output (no re-exposure)'),
    'screen_additive_only': (f'{MOD}:screen_additive_only', 'adapted', 'ablation: additive term only (D const)'),
    'screen_mult_only': (f'{MOD}:screen_mult_only', 'adapted', 'ablation: multiplicative only (I / white level)'),
    'screen_srgb': (f'{MOD}:screen_srgb', 'adapted', 'ablation: same algorithm in gamma-encoded sRGB'),
    'screen_fixed_scale': (f'{MOD}:screen_fixed_scale', 'adapted', 'ablation: fixed envelope scale (pitch 30 px, not estimated)'),
    'screen_no_clip': (f'{MOD}:screen_no_clip', 'adapted', 'ablation: no saturation handling'),
    'screen_local_polarity': (f'{MOD}:screen_local_polarity', 'adapted', 'variant: polarity decided locally'),
    'screen_no_denoise': (f'{MOD}:screen_no_denoise', 'adapted', 'ablation: no noise coring'),
    'screen_no_slope': (f'{MOD}:screen_no_slope', 'adapted', 'ablation: no slope limit (content bars flattened)'),
    'screen_small_kernel': (f'{MOD}:screen_small_kernel', 'adapted', 'ablation: light-mode kernel 0.45 x pitch'),
    'screen_adapted_kd04': (f'{MOD}:screen_adapted_kd04', 'adapted', 'POST-HOC: screen_adapted, dark-mode kernel 0.4 x pitch'),
    'screen_adapted_full_kd04': (f'{MOD}:screen_adapted_full_kd04', 'adapted',
                                 'POST-HOC: screen_adapted_full, dark-mode kernel 0.4 x pitch (not recommended: terminal regression)'),
    'ai_deglare': (f'{MOD}:ai_deglare', 'ai', 'POST-HOC v2: U-Net -> A>=0 (1/8 res) and smooth gain G (64 px), (I-A)*G at full res'),
    'ai_deglare_v1': (f'{MOD}:ai_deglare_v1', 'ai', 'first model: unconstrained A, G at 1/8 res (kept for comparison)'),
    'oracle_ref': (f'{MOD}:oracle_ref', 'oracle', 'clean reference capture (upper bound)'),
}
MAIN = ['none', 'clahe', 'bg_divide', 'homomorphic', 'sauvola', 'screen_adapted', 'screen_adapted_full', 'ai_deglare',
        'oracle_ref']
UNADAPTED = ['clahe', 'bg_divide', 'homomorphic', 'sauvola']
TYPES = ['window', 'lamp', 'ceiling', 'haze', 'backlight']
# Page polarity is NOT a property of the theme name: 'slide' pages are rendered dark (white text on dark
# blue) with probability 0.6.  The ground-truth polarity is therefore read off the clean reference
# capture: the background is the majority of the pixels, so the median grey level of the reference is
# the background level.  On all 252 test + dev references the medians are bimodal with an empty gap
# between 93 and 133 (phone auto-exposure puts a white page at ~150 grey), so the threshold is 110.
DARK_MEDIAN = 110
POL_CSV = os.path.join(RES, 'page_polarity.csv')


def page_polarity():
    """Ground-truth page polarity of every test and dev photo (cached in results/glare/page_polarity.csv)."""
    if os.path.exists(POL_CSV):
        return pd.read_csv(POL_CSV)
    rows = []
    for split in ('test', 'dev'):
        d = os.path.join(D.ROOT, split, 'glare')
        for s in D.list_ids('glare', split):
            ref = cv2.imread(os.path.join(d, s + '_ref.png'), cv2.IMREAD_GRAYSCALE)
            theme = json.load(open(os.path.join(d, s + '.json')))['page']['theme']
            med = float(np.median(ref))
            rows.append({'split': split, 'id': s, 'theme': theme, 'ref_median': med, 'dark': med < DARK_MEDIAN})
    df = pd.DataFrame(rows)
    df.to_csv(POL_CSV, index=False)
    return df


def with_polarity(df, split='test'):
    """Add the boolean column 'dark' (ground-truth page polarity) to a per-photo result table."""
    pol = page_polarity()
    m = pol[pol.split == split].set_index('id').dark
    df = df.copy()
    df['dark'] = df.id.map(m).astype(bool)
    return df


def run_eval(names, workers=int(os.environ.get("GLARE_WORKERS", 3))):
    for name in names:
        fn, cat, _ = METHODS[name]
        t0 = time.time()
        df = E.evaluate('glare', name, fn, 'enhance', workers=workers)
        err = df['error'].notna().sum() if 'error' in df else 0
        print(f'{name:24s} CER {df.tesseract_cer.mean():.4f}  wF1 {df.tesseract_wf1.mean():.4f}  '
              f'PSNR {df.psnr.mean():.2f}  errors {err}  ({time.time() - t0:.0f}s)', flush=True)


ABLATIONS = ['screen_adapted_full', 'screen_additive_only', 'screen_mult_only', 'screen_srgb', 'screen_fixed_scale',
             'screen_no_clip', 'screen_no_denoise', 'screen_no_slope', 'screen_small_kernel', 'screen_local_polarity']


def _labels():
    return {s: json.load(open(os.path.join(D.ROOT, 'test', 'glare', s + '.json')))['labels'] for s in D.list_ids('glare')}


def ablation_subset(per_cell=4):
    """60 test ids: the first 4 of each (type, strength) cell (deterministic, stratified)."""
    cells = {}
    for s, lab in sorted(_labels().items()):
        cells.setdefault((lab['kind'], lab['level']), []).append(s)
    return sorted(s for v in cells.values() for s in v[:per_cell])


def run_ablations(names, workers=int(os.environ.get('GLARE_WORKERS', 3))):
    sub = ablation_subset()
    for name in names:
        t0 = time.time()
        df = E.evaluate('glare', name, METHODS[name][0], 'enhance', ids=sub, workers=workers, tag='sub60')
        print(f'{name:24s} [sub60] CER {df.tesseract_cer.mean():.4f}  wF1 {df.tesseract_wf1.mean():.4f}  '
              f'PSNR {df.psnr.mean():.2f}  ({time.time() - t0:.0f}s)', flush=True)


def easy_subset(n_per=32):
    """Stratified subset: 32 ids = (5 types x 3 strengths) cells, ~2 per cell, fixed seed."""
    ids = D.list_ids('glare')
    labs = {s: json.load(open(os.path.join(D.ROOT, 'test', 'glare', s + '.json')))['labels'] for s in ids}
    rng = np.random.default_rng(253)
    cells = {}
    for s in ids:
        cells.setdefault((labs[s]['kind'], labs[s]['level']), []).append(s)
    keys = sorted(cells)
    pick = []
    for k in keys:  # 2 per cell = 30, then 2 more from random cells
        pick += list(rng.choice(cells[k], 2, replace=False))
    rest = [s for s in ids if s not in pick]
    pick += list(rng.choice(rest, n_per - len(pick), replace=False))
    return sorted(pick)


def best_unadapted():
    """Unadapted baseline with the lowest mean Tesseract CER on the full test set."""
    have = [n for n in UNADAPTED if load(n) is not None]
    return min(have, key=lambda n: load(n).tesseract_cer.mean())


def run_easy(names, workers=3):
    sub = easy_subset()
    names = [best_unadapted() if n == 'best_baseline' else n for n in names]
    for name in names:
        fn = METHODS[name][0]
        t0 = time.time()
        df = E.evaluate('glare', name + '__easyocr', fn, 'enhance', ids=sub, engines=('easyocr', 'tesseract'),
                        workers=workers)
        print(f'{name:24s} EasyOCR CER {df.easyocr_cer.mean():.4f}  Tesseract (same ids) {df.tesseract_cer.mean():.4f}'
              f'  ({time.time() - t0:.0f}s)', flush=True)


def load(name):
    """Per-photo results of one method (with the ground-truth page polarity), or None."""
    p = os.path.join(RES, name + '.csv')
    return with_polarity(pd.read_csv(p)) if os.path.exists(p) else None


# ---------------------------------------------------------------------------- SmartDoc-QA (existing dataset)
# Paper documents photographed with a Samsung S4 under 5 lighting conditions (L1..L5, frontal, no blur;
# L4/L5 contain cast shadows).  Here the paper model I = rho * L is RIGHT, so this checks what the
# screen-specific changes cost on the data the unadapted methods were designed for.

SD = os.path.join(ROOT, 'data', 'smartdoc_qa', 'Dataset SmartDoc-QA')
# (5 methods: Tesseract needs ~25 s per 13 Mpx photo on the shared machine)
SD_METHODS = ['none', 'bg_divide', 'homomorphic', 'screen_adapted_full', 'ai_deglare']


def smartdoc_images():
    """The 50 single-distortion lighting images S_*_L{1..5}_r35_a0_b0 (10 documents x 5 lightings)."""
    import glob
    fs = sorted(glob.glob(os.path.join(SD, 'Captured_Images', 'Samsung_phone', 'Images', 'S_*.jpg')))
    return [f for f in fs if '_Mb' not in f and '_Ob' not in f]


def _sd_one(args):
    import re
    from screenocr import ocr
    path, name = args
    m = re.search(r'_D(\d+)_L(\d)_', os.path.basename(path))
    doc, light = int(m.group(1)), int(m.group(2))
    gt = open(os.path.join(SD, 'Ground_truth', f'page_{doc}.txt'), encoding='utf-8-sig').read()
    # the captures are landscape with the page rotated by 90 deg: make the text lines horizontal first
    photo = cv2.rotate(cv2.imread(path)[..., ::-1].copy(), cv2.ROTATE_90_CLOCKWISE)
    row = {'id': os.path.basename(path)[:-4], 'doc': doc, 'light': light, 'method': name}
    t0 = time.time()
    img = photo if name == 'none' else E.resolve(METHODS[name][0])(photo, None)
    row['method_time'] = time.time() - t0
    t1 = time.time()
    row.update({f'tesseract_{k}': v for k, v in M.text_scores(gt, ocr.tesseract(img)).items()})
    row['tesseract_time'] = time.time() - t1
    if os.environ.get('SD_SAVE'):
        d = os.path.join(RES, 'images', 'smartdoc', name)
        os.makedirs(d, exist_ok=True)
        small = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2), interpolation=cv2.INTER_AREA)
        cv2.imwrite(os.path.join(d, row['id'] + '.jpg'), small if small.ndim == 2 else small[..., ::-1],
                    [cv2.IMWRITE_JPEG_QUALITY, 85])
    return row


def run_smartdoc(methods=None, workers=int(os.environ.get('GLARE_WORKERS', 3))):
    """Resumable: rows already in results/glare/smartdoc_lighting.csv are skipped (appended per row)."""
    import csv
    from multiprocessing import Pool
    out = os.path.join(RES, 'smartdoc_lighting.csv')
    done = set()
    if os.path.exists(out):
        done = {(r['id'], r['method']) for r in csv.DictReader(open(out))}
    todo = [(p, m) for m in (methods or SD_METHODS) for p in smartdoc_images()
            if (os.path.basename(p)[:-4], m) not in done]
    keys = ['id', 'doc', 'light', 'method', 'method_time', 'tesseract_cer', 'tesseract_wer', 'tesseract_wf1', 'tesseract_time']
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as f, Pool(workers) as pool:
        w = csv.DictWriter(f, keys)
        if new:
            w.writeheader()
        for k, r in enumerate(pool.imap_unordered(_sd_one, todo)):
            w.writerow(r)
            f.flush()
            if k % 10 == 0:
                print(f'smartdoc {k + 1}/{len(todo)} {r["method"]} {r["id"]} CER {r["tesseract_cer"]:.3f}', flush=True)
    sd = pd.read_csv(out)
    print(sd.pivot_table(index='method', columns='light', values='tesseract_cer').round(3))


def _fmt_table(df, cols, floatfmt='{:.3f}'):
    """DataFrame -> GitHub markdown table (the index becomes the first column, 'method')."""
    df = df.rename_axis(df.index.name or 'method').reset_index()
    head = '| ' + ' | '.join(str(c) for c in df.columns) + ' |'
    sep = '|' + '---|' * len(df.columns)
    lines = [head, sep]
    for _, r in df.iterrows():
        cells = []
        for c, v in r.items():
            if isinstance(v, (float, np.floating)):
                cells.append('' if np.isnan(v) else floatfmt.format(v))
            else:
                cells.append(str(v))
        lines.append('| ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def _bh(p):
    """Benjamini-Hochberg q-values (false discovery rate); NaN p-values are left out of the family."""
    p = np.asarray(p, float)
    q = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    m = int(ok.sum())
    if m:
        order = np.argsort(p[ok])
        ps = p[ok][order]
        qs = np.minimum.accumulate((ps * m / np.arange(1, m + 1))[::-1])[::-1]
        tmp = np.empty(m)
        tmp[order] = np.minimum(qs, 1.0)
        q[ok] = tmp
    return q


class _Family:
    """Every paired test of the report belongs to one family.  Each test is written as a placeholder
    'p | q' and replaced by its Wilcoxon p-value and its Benjamini-Hochberg q-value once all tests are
    known (render)."""

    def __init__(self):
        self.p = []

    def add(self, p):
        self.p.append(float(p))
        k = len(self.p) - 1
        return f'@@P{k}@@ | @@Q{k}@@'

    def render(self, txt):
        import re
        q = _bh(self.p)
        fmt = lambda v: 'n/a' if np.isnan(v) else f'{v:.2g}'  # noqa: E731
        txt = re.sub(r'@@P(\d+)@@', lambda m: fmt(self.p[int(m.group(1))]), txt)
        return re.sub(r'@@Q(\d+)@@', lambda m: fmt(q[int(m.group(1))]), txt)


HIGHER_BETTER = ('tesseract_wf1', 'easyocr_wf1', 'psnr', 'ssim', 'psnr_affine')


def _paired(da, db, metric, ids=None):
    """Paired comparison of two per-photo tables (same logic as evalkit.paired_compare), optionally on a
    subset of ids.  'better' / 'worse' refer to b and respect the direction of the metric."""
    from scipy.stats import wilcoxon
    a = da.set_index('id')[metric]
    b = db.set_index('id')[metric]
    a, b = a.align(b, join='inner')
    if ids is not None:
        keep = a.index.isin(list(ids))
        a, b = a[keep], b[keep]
    diff = (b - a).dropna()
    nz = diff[diff.abs() > 1e-9]
    p = wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan')
    lo, hi = int((diff < -1e-9).sum()), int((diff > 1e-9).sum())
    better, worse = (hi, lo) if metric in HIGHER_BETTER else (lo, hi)
    return {'n': len(diff), 'mean_a': float(a.mean()), 'mean_b': float(b.mean()), 'diff': float(diff.mean()), 'p': float(p),
            'better': better, 'tie': int((diff.abs() <= 1e-9).sum()), 'worse': worse}


def _fidelity():
    """Exposure-invariant PSNR per (method, id) from results/glare/fidelity.csv (or None)."""
    p = os.path.join(RES, 'fidelity.csv')
    return pd.read_csv(p).drop_duplicates(['method', 'id'], keep='last') if os.path.exists(p) else None


# subsets by GROUND-TRUTH polarity (from the reference capture, see page_polarity)
POL_SETS = {'light, no sheet': lambda d: ~d.dark & (d.theme != 'sheet'), 'light incl. sheet': lambda d: ~d.dark,
            'dark': lambda d: d.dark}


def report():
    names = [n for n in METHODS if load(n) is not None]
    dfs = {n: load(n) for n in names}
    fam = _Family()
    out = ['All p-values are two-sided Wilcoxon signed-rank tests on per-photo differences; "q" is the '
           'Benjamini-Hochberg q-value over ALL paired tests in this file (one family, m tests: see the end). '
           'Page polarity ("dark", "light") is the ground truth from the clean reference capture '
           '(median grey < 110), not the theme name: 17 of the 30 slide pages are dark.']
    fid = _fidelity()
    fa = fid.pivot_table(index='id', columns='method', values='psnr_affine') if fid is not None else None
    cols = ['tesseract_cer', 'tesseract_wer', 'tesseract_wf1', 'psnr', 'ssim', 'method_time']
    overall = pd.DataFrame({n: dfs[n][cols].mean() for n in names}).T
    overall.columns = ['CER', 'WER', 'wF1', 'PSNR', 'SSIM', 'pool_time_s']  # pool_time_s: inside busy worker pools
    overall.insert(0, 'category', [METHODS[n][1] for n in names])
    # Tesseract's layout analysis reads the 'sheet' (table) pages column by column at random, which makes
    # the order-dependent CER/WER of those pages very noisy; wF1 is order-independent.
    overall.insert(4, 'CER_no_sheet', [dfs[n][dfs[n].theme != 'sheet'].tesseract_cer.mean() for n in names])
    overall.insert(5, 'CER_light_no_sheet', [dfs[n][POL_SETS['light, no sheet'](dfs[n])].tesseract_cer.mean() for n in names])
    overall.insert(6, 'CER_dark', [dfs[n][dfs[n].dark].tesseract_cer.mean() for n in names])
    if fa is not None:
        overall.insert(9, 'PSNR_affine', [fa[n].mean() if n in fa else np.nan for n in names])
    nd = int(dfs['none'].dark.sum())
    out.append(f'## Overall (Tesseract, 180 test photos; dark pages n={nd}, light non-sheet n='
               f'{int(POL_SETS["light, no sheet"](dfs["none"]).sum())})\n\n' + _fmt_table(overall, None))
    for metric, lab in (('tesseract_cer', 'CER'), ('tesseract_wf1', 'wF1'), ('psnr', 'PSNR')):
        t = pd.DataFrame({n: dfs[n].groupby('lab_kind')[metric].mean() for n in names}).T[TYPES]
        out.append(f'## {lab} per artifact type\n\n' + _fmt_table(t, None, '{:.3f}' if metric != 'psnr' else '{:.2f}'))
    for metric, lab in (('tesseract_cer', 'CER'), ('psnr', 'PSNR')):
        t = pd.DataFrame({n: dfs[n].groupby('lab_level')[metric].mean() for n in names}).T
        out.append(f'## {lab} per strength\n\n' + _fmt_table(t, None, '{:.3f}' if metric != 'psnr' else '{:.2f}'))
    # type x strength CER for the main methods
    rows = []
    for n in [m for m in MAIN if m in dfs]:
        g = dfs[n].groupby(['lab_kind', 'lab_level']).tesseract_cer.mean()
        rows.append(g.rename(n))
    t = pd.DataFrame(rows)
    t.columns = [f'{k[:4]}@{lv}' for k, lv in t.columns]
    out.append('## CER per type x strength (main methods)\n\n' + _fmt_table(t, None))
    # per theme; slides are split by their (ground-truth) polarity
    def theme_pol(d):
        return np.where(d.theme == 'slide', np.where(d.dark, 'slide_dark', 'slide_light'), d.theme)
    for metric, lab in (('tesseract_cer', 'CER'), ('tesseract_wf1', 'wF1')):
        t = pd.DataFrame({n: dfs[n].groupby(theme_pol(dfs[n]))[metric].mean() for n in names}).T
        out.append(f'## {lab} per page theme (slides split by polarity)\n\n' + _fmt_table(t, None))
    # light- vs dark-mode pages per artifact type: separates the polarity failure of the paper methods
    # from the (additive vs multiplicative) illumination model
    for pol, sel in POL_SETS.items():
        t = pd.DataFrame({n: dfs[n][sel(dfs[n])].groupby('lab_kind').tesseract_cer.mean() for n in names}).T[TYPES]
        t['all'] = [dfs[n][sel(dfs[n])].tesseract_cer.mean() for n in t.index]
        t['wF1 all'] = [dfs[n][sel(dfs[n])].tesseract_wf1.mean() for n in t.index]
        if fa is not None:
            ids_p = dfs['none'][sel(dfs['none'])].id
            t['PSNR_affine all'] = [fa.loc[fa.index.isin(ids_p), n].mean() if n in fa else np.nan for n in t.index]
        out.append(f'## CER per artifact type, {pol} pages only (n={int(sel(dfs["none"]).sum())})\n\n' + _fmt_table(t, None))
    # paired statistics, all photos
    best_un = min([n for n in UNADAPTED if n in dfs], key=lambda n: dfs[n].tesseract_cer.mean())
    head = ['| comparison (b vs a) | metric | n | mean a | mean b | mean diff b-a | Wilcoxon p | BH q | b better | tie | b worse |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    lines = list(head)
    pairs = [('none', n) for n in names if n != 'none'] + \
            [(best_un, n) for n in names if METHODS[n][1] in ('adapted', 'ai')] + \
            [('screen_adapted', 'ai_deglare'), ('screen_adapted', 'ai_deglare_v1'), ('ai_deglare_v1', 'ai_deglare'),
             ('screen_adapted', 'screen_adapted_full'),
             ('screen_adapted', 'screen_adapted_kd04'), ('screen_adapted_full', 'screen_adapted_full_kd04')] + \
            [(u, 'screen_adapted') for u in UNADAPTED if u != best_un] + \
            [(u, 'screen_adapted_full') for u in UNADAPTED if u != best_un]
    for a, b in pairs:
        if a not in dfs or b not in dfs:
            continue
        for metric in ('tesseract_cer', 'tesseract_wf1', 'psnr'):
            if metric == 'psnr' and 'oracle' in a + b:
                continue
            r = _paired(dfs[a], dfs[b], metric)
            lines.append(f"| {b} vs {a} | {metric.replace('tesseract_', '')} | {r['n']} | {r['mean_a']:.4f} | {r['mean_b']:.4f} | "
                         f"{r['diff']:+.4f} | {fam.add(r['p'])} | {r['better']} | {r['tie']} | {r['worse']} |")
    out.append(f'## Paired statistics, all 180 photos (best unadapted baseline = {best_un})\n\n' + '\n'.join(lines))
    # paired statistics per ground-truth polarity: where do the gains come from?
    lines = ['| comparison (b vs a) | pages | n | CER a -> b | CER p | CER q | b/t/w (CER) | wF1 a -> b | wF1 p | wF1 q | '
             'b/t/w (wF1) |', '|---|---|---|---|---|---|---|---|---|---|---|']
    ppairs = [('none', 'bg_divide'), ('none', 'homomorphic'), ('none', 'screen_adapted'), ('none', 'screen_adapted_full'),
              ('none', 'ai_deglare'), ('none', 'ai_deglare_v1'), ('bg_divide', 'screen_adapted'),
              ('bg_divide', 'screen_adapted_full'), ('homomorphic', 'screen_adapted'), ('homomorphic', 'screen_adapted_full'),
              ('ai_deglare', 'screen_adapted'), ('ai_deglare_v1', 'screen_adapted'), ('screen_adapted', 'screen_adapted_full'),
              ('ai_deglare_v1', 'ai_deglare'), ('bg_divide', 'ai_deglare')]
    for a, b in ppairs:
        if a not in dfs or b not in dfs:
            continue
        for pol, sel in POL_SETS.items():
            ids = dfs['none'][sel(dfs['none'])].id
            c = _paired(dfs[a], dfs[b], 'tesseract_cer', ids)
            w = _paired(dfs[a], dfs[b], 'tesseract_wf1', ids)
            lines.append(f"| {b} vs {a} | {pol} | {c['n']} | {c['mean_a']:.3f} -> {c['mean_b']:.3f} | {fam.add(c['p'])} | "
                         f"{c['better']}/{c['tie']}/{c['worse']} | {w['mean_a']:.3f} -> {w['mean_b']:.3f} | {fam.add(w['p'])} | "
                         f"{w['better']}/{w['tie']}/{w['worse']} |")
    out.append('## Paired statistics per ground-truth page polarity\n\n' + '\n'.join(lines))
    # the post-hoc dark-mode kernel change per theme (it only changes dark pages)
    lines = ['| comparison | theme | n | CER a -> b | CER p | CER q | wF1 a -> b | wF1 p | wF1 q | b/t/w (wF1) |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for a, b in (('screen_adapted', 'screen_adapted_kd04'), ('screen_adapted_full', 'screen_adapted_full_kd04')):
        if a not in dfs or b not in dfs:
            continue
        d0 = dfs['none']
        for th in ('code_dark', 'terminal', 'slide_dark'):
            ids = d0[theme_pol(d0) == th].id
            c = _paired(dfs[a], dfs[b], 'tesseract_cer', ids)
            w = _paired(dfs[a], dfs[b], 'tesseract_wf1', ids)
            lines.append(f"| {b} vs {a} | {th} | {c['n']} | {c['mean_a']:.3f} -> {c['mean_b']:.3f} | {fam.add(c['p'])} | "
                         f"{w['mean_a']:.3f} -> {w['mean_b']:.3f} | {fam.add(w['p'])} | {w['better']}/{w['tie']}/{w['worse']} |")
    out.append('## Post-hoc kd04 variants per dark theme (light pages are unchanged by construction)\n\n' + '\n'.join(lines))
    # exposure-invariant fidelity
    if fa is not None:
        chk = fid.merge(pd.concat([dfs[n][['id', 'psnr']].assign(method=n) for n in names]), on=['method', 'id'],
                        suffixes=('', '_csv'))
        dmax = float((chk.psnr - chk.psnr_csv).abs().max()) if len(chk) else float('nan')
        full = [n for n in FID_FULL if n in fa and fa[n].notna().sum() >= 180]
        t = pd.DataFrame({n: {'PSNR (plain)': dfs[n].psnr.mean(), 'PSNR_affine': fa[n].mean(),
                              **{f'affine {k}': fa.loc[fa.index.isin(dfs['none'][dfs['none'].lab_kind == k].id), n].mean() for k in TYPES},
                              'affine light': fa.loc[fa.index.isin(dfs['none'][~dfs['none'].dark].id), n].mean(),
                              'affine dark': fa.loc[fa.index.isin(dfs['none'][dfs['none'].dark].id), n].mean()} for n in full}).T
        lines = ['| comparison (b vs a) | n | affine PSNR a -> b | p | q | b/t/w |', '|---|---|---|---|---|---|']
        fd = {n: fa[n].dropna().rename('psnr_affine').reset_index() for n in fa.columns}
        for a, b in [('none', n) for n in full if n != 'none'] + [('screen_adapted', 'ai_deglare'), ('bg_divide', 'screen_adapted'),
                                                                  ('homomorphic', 'screen_adapted'), ('ai_deglare_v1', 'ai_deglare')]:
            if a in fd and b in fd:
                r = _paired(fd[a], fd[b], 'psnr_affine')
                lines.append(f"| {b} vs {a} | {r['n']} | {r['mean_a']:.2f} -> {r['mean_b']:.2f} | {fam.add(r['p'])} | "
                             f"{r['better']}/{r['tie']}/{r['worse']} |")
        for pol, sel in (('light', lambda d: ~d.dark), ('dark', lambda d: d.dark)):
            ids = dfs['none'][sel(dfs['none'])].id
            for a, b in (('bg_divide', 'screen_adapted'), ('none', 'bg_divide'), ('none', 'screen_adapted')):
                if a in fd and b in fd:
                    r = _paired(fd[a], fd[b], 'psnr_affine', ids)
                    lines.append(f"| {b} vs {a} [{pol} pages] | {r['n']} | {r['mean_a']:.2f} -> {r['mean_b']:.2f} | "
                                 f"{fam.add(r['p'])} | {r['better']}/{r['tie']}/{r['worse']} |")
        out.append('## Exposure-invariant fidelity: PSNR after a per-image least-squares gain/offset fit to the reference '
                   f'(gray; `run_glare.py fidelity`; plain PSNR reproduced to within {dmax:.1e} dB)\n\n' +
                   _fmt_table(t, None, '{:.2f}') + '\n\n' + '\n'.join(lines))
    # ablations of screen_adapted: 60-photo stratified subset (first 4 ids of every type x strength cell)
    abl = {n: load(n + '__sub60') for n in ABLATIONS if load(n + '__sub60') is not None}
    if abl and 'screen_adapted' in dfs:
        sub = ablation_subset()
        ref_rows = {n: dfs[n].set_index('id').loc[sub].reset_index() for n in ('none', 'screen_adapted', 'ai_deglare')
                    if n in dfs}
        allr = {**ref_rows, **abl}
        if fa is not None:  # attach the exposure-invariant PSNR of the subset
            for n, d in allr.items():
                if n in fa:
                    allr[n] = d.assign(psnr_affine=d.id.map(fa[n]))
        lsel = POL_SETS['light, no sheet']
        t = pd.DataFrame({n: {'CER': d.tesseract_cer.mean(), 'CER no sheet': d[d.theme != 'sheet'].tesseract_cer.mean(),
                              'CER light no sheet': d[lsel(d)].tesseract_cer.mean(), 'CER dark': d[d.dark].tesseract_cer.mean(),
                              'wF1': d.tesseract_wf1.mean(), 'PSNR': d.psnr.mean(), 'PSNR light': d[~d.dark].psnr.mean(),
                              'PSNR dark': d[d.dark].psnr.mean(),
                              'PSNR_affine': d.psnr_affine.mean() if 'psnr_affine' in d else np.nan,
                              'SSIM': d.ssim.mean(), 'pool_time_s': d.method_time.mean()} for n, d in allr.items()}).T
        d0 = allr['screen_adapted']
        nl, ndk = int(lsel(d0).sum()), int(d0.dark.sum())
        has_aff = 'psnr_affine' in d0
        lines = ['| ablation vs screen_adapted | n | CER diff | p (CER) | q | better/tie/worse (CER) | wF1 diff | p (wF1) | q | '
                 'better/tie/worse (wF1) | PSNR diff | p (PSNR) | q | PSNR_affine diff | p | q |',
                 '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        for n in abl:
            r = _paired(d0, allr[n], 'tesseract_cer')
            w = _paired(d0, allr[n], 'tesseract_wf1')
            q = _paired(d0, allr[n], 'psnr')
            a = _paired(d0, allr[n], 'psnr_affine') if has_aff and 'psnr_affine' in allr[n] else None
            lines.append(f"| {n} | {r['n']} | {r['diff']:+.4f} | {fam.add(r['p'])} | {r['better']}/{r['tie']}/{r['worse']} | "
                         f"{w['diff']:+.4f} | {fam.add(w['p'])} | {w['better']}/{w['tie']}/{w['worse']} | {q['diff']:+.2f} | "
                         f"{fam.add(q['p'])} | " + (f"{a['diff']:+.2f} | {fam.add(a['p'])} |" if a else ' | | |'))
        # per polarity and per artifact type: an ablation can matter for only one kind of page / artifact
        lines2 = ['| ablation vs screen_adapted | subset | n | CER diff | p | q | PSNR diff | p | q | b/t/w (PSNR) | '
                  'PSNR_affine diff | p | q | b/t/w (affine) |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        subsets = [('light, no sheet', d0[lsel(d0)].id), ('light incl. sheet', d0[~d0.dark].id), ('dark', d0[d0.dark].id)] + \
                  [(k, d0[d0.lab_kind == k].id) for k in TYPES]
        for n in abl:
            for lab, ids in subsets:
                r = _paired(d0, allr[n], 'tesseract_cer', ids)
                q = _paired(d0, allr[n], 'psnr', ids)
                a = _paired(d0, allr[n], 'psnr_affine', ids) if has_aff and 'psnr_affine' in allr[n] else None
                lines2.append(f"| {n} | {lab} | {r['n']} | {r['diff']:+.4f} | {fam.add(r['p'])} | {q['diff']:+.2f} | "
                              f"{fam.add(q['p'])} | {q['better']}/{q['tie']}/{q['worse']} | " +
                              (f"{a['diff']:+.2f} | {fam.add(a['p'])} | {a['better']}/{a['tie']}/{a['worse']} |" if a else ' | | | |'))
        bl = ['| method | ' + ' | '.join(f'CER {k}' for k in TYPES) + ' | ' + ' | '.join(f'PSNR {k}' for k in TYPES) + ' |',
              '|---|' + '---|' * (2 * len(TYPES))]
        for n, d in allr.items():
            bl.append(f'| {n} | ' + ' | '.join(f'{d[d.lab_kind == k].tesseract_cer.mean():.3f}' for k in TYPES) + ' | ' +
                      ' | '.join(f'{d[d.lab_kind == k].psnr.mean():.2f}' for k in TYPES) + ' |')
        out.append(f'## Ablations of screen_adapted (60-photo stratified test subset, 4 per type x strength; '
                   f'light non-sheet n={nl}, dark n={ndk})\n\n' + _fmt_table(t, None) + '\n\n' + '\n'.join(lines) +
                   '\n\n### Ablations per page polarity and per artifact type (12 photos per type)\n\n' + '\n'.join(lines2) +
                   '\n\n### Ablation means per artifact type\n\n' + '\n'.join(bl))
    # SmartDoc-QA lighting (existing dataset, paper documents)
    sdp = os.path.join(RES, 'smartdoc_lighting.csv')
    if os.path.exists(sdp):
        sd = pd.read_csv(sdp)
        ms = [m for m in SD_METHODS if m in set(sd.method)]
        t = sd.pivot_table(index='method', columns='light', values='tesseract_cer', aggfunc='mean').loc[ms]
        t.columns = [f'CER L{c}' for c in t.columns]
        g = sd.groupby('method')
        t['CER all'], t['WER all'], t['wF1 all'], t['time_s'] = (g.tesseract_cer.mean(), g.tesseract_wer.mean(),
                                                                g.tesseract_wf1.mean(), g.method_time.mean())
        lines = ['| comparison (b vs a) | n | mean a | mean b | CER diff b-a | Wilcoxon p | BH q | b better | tie | b worse |',
                 '|---|---|---|---|---|---|---|---|---|---|']
        for a, b in [('none', m) for m in ms if m != 'none'] + [('bg_divide', 'screen_adapted_full'),
                                                                ('homomorphic', 'screen_adapted_full'),
                                                                ('bg_divide', 'ai_deglare')]:
            if a not in ms or b not in ms:
                continue
            r = _paired(sd[sd.method == a], sd[sd.method == b], 'tesseract_cer')
            lines.append(f"| {b} vs {a} | {r['n']} | {r['mean_a']:.4f} | {r['mean_b']:.4f} | {r['diff']:+.4f} | {fam.add(r['p'])} | "
                         f"{r['better']} | {r['tie']} | {r['worse']} |")
        out.append(f'## SmartDoc-QA lighting (existing dataset: paper documents, Samsung S4, frontal, lighting L1-L5, '
                   f'n={sd.id.nunique()})\n\n' + _fmt_table(t, None) + '\n\n' + '\n'.join(lines))
    tp = os.path.join(RES, 'timing.csv')
    if os.path.exists(tp):
        out.append('## Runtime (one process, 1920 px wide input, median of 10 test photos; one thread, except '
                   'ai_deglare: 2 torch CPU threads)\n\n' + _fmt_table(pd.read_csv(tp, index_col=0), None, '{:.2f}'))
    # development set (train distribution) -- every design choice was made on these numbers
    dd = os.path.join(RES, 'dev')
    if os.path.isdir(dd):
        rows = {}
        for f in sorted(os.listdir(dd)):
            if f.endswith('.csv'):
                d = with_polarity(pd.read_csv(os.path.join(dd, f)), 'dev')
                dk, dt = d[d.dark], d[d.theme.isin(['code_dark', 'terminal'])]
                rows[f[:-4]] = {'CER': d.cer.mean(), 'CER no sheet': d[d.theme != 'sheet'].cer.mean(), 'wF1': d.wf1.mean(),
                                'PSNR': d.psnr.mean(), 'SSIM': d.ssim.mean(), 'CER dark': dk.cer.mean(), 'wF1 dark': dk.wf1.mean(),
                                'CER code_dark+terminal (old split)': dt.cer.mean(),
                                'CER light no sheet': d[~d.dark & (d.theme != 'sheet')].cer.mean()}
        npd = int(page_polarity().query("split == 'dev'").dark.sum())
        out.append(f'## Dev set (72 train-distribution photos, data/synth/dev/glare; used for all choices; dark n={npd})\n\n' +
                   _fmt_table(pd.DataFrame(rows).T, None))
    # EasyOCR subset
    rows = {}
    for n in names:
        d = load(n + '__easyocr')
        if d is not None:
            rows[n] = {'n': str(len(d)), 'EasyOCR CER': d.easyocr_cer.mean(), 'EasyOCR wF1': d.easyocr_wf1.mean(),
                       'Tesseract CER (same ids)': d.tesseract_cer.mean(), 'Tesseract wF1 (same ids)': d.tesseract_wf1.mean()}
    if rows:
        t = pd.DataFrame(rows).T
        out.append('## EasyOCR check (32-photo stratified subset)\n\n' + _fmt_table(t, None))
        lines = ['| comparison | metric | n | mean a | mean b | diff | Wilcoxon p | BH q | b better | tie | b worse |',
                 '|---|---|---|---|---|---|---|---|---|---|---|']
        cmp = [('none', x) for x in rows if x != 'none'] + [('oracle_ref', x) for x in rows if x not in ('oracle_ref', 'none')]
        for a, b in cmp:
            if a in rows:
                for metric in ('easyocr_cer', 'tesseract_cer'):
                    r = _paired(load(a + '__easyocr'), load(b + '__easyocr'), metric)
                    lines.append(f"| {b} vs {a} | {metric} | {r['n']} | {r['mean_a']:.4f} | {r['mean_b']:.4f} | {r['diff']:+.4f} | "
                                 f"{fam.add(r['p'])} | {r['better']} | {r['tie']} | {r['worse']} |")
        out.append('### EasyOCR paired CER (Tesseract on the same photos for comparison)\n\n' + '\n'.join(lines))
    m = int(np.sum(~np.isnan(fam.p)))
    nsig_p = int(np.sum(np.array(fam.p) < 0.05))
    nsig_q = int(np.sum(_bh(fam.p) < 0.05))
    out.append(f'## Multiple comparisons\n\n{len(fam.p)} paired tests in this file ({m} with a defined p-value): '
               f'{nsig_p} have p < 0.05, {nsig_q} have a Benjamini-Hochberg q < 0.05 (false discovery rate 5% over the '
               f'whole family). Results with p < 0.05 but q >= 0.05 are nominal / exploratory.')
    txt = fam.render('\n\n'.join(out) + '\n')
    open(os.path.join(RES, 'tables.md'), 'w').write(txt)
    print(txt)


# ---------------------------------------------------------------------------- figures


STYLE = {'none': ('k', 'o', '-'), 'clahe': ('tab:gray', 's', ':'), 'bg_divide': ('tab:brown', 'v', ':'),
         'homomorphic': ('tab:olive', '^', ':'), 'sauvola': ('tab:purple', 'D', ':'),
         'screen_adapted': ('tab:blue', 'o', '-'), 'ai_deglare': ('tab:red', 's', '-'),
         'oracle_ref': ('tab:green', '*', '--'), 'screen_mult_only': ('tab:cyan', 'x', '-.'),
         'screen_adapted_full': ('navy', 'o', '--'), 'ai_deglare_v1': ('salmon', 's', '-.')}


def fig_curves(metric='tesseract_cer', ylabel='Tesseract CER (lower is better)', fname='glare_cer_vs_strength.png',
               ylim=None):
    """Metric vs artifact strength, one panel per artifact type (+ all types)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = [n for n in MAIN if load(n) is not None]
    fig, axes = plt.subplots(1, 6, figsize=(21, 3.8), sharey=True)
    for ax, t in zip(axes, TYPES + ['all']):
        for n in names:
            if metric == 'psnr' and (n == 'oracle_ref' or load(n).psnr.mean() < 12):
                continue  # infinite (reference itself) or off-scale (binarised / full-range outputs)
            d = load(n)
            d = d if t == 'all' else d[d.lab_kind == t]
            g = d.groupby('lab_level')[metric].mean()
            c, mk, ls = STYLE[n]
            ax.plot(g.index, g.values, color=c, marker=mk, ls=ls, label=n, lw=1.8 if ls == '-' else 1.2)
        ax.set_title(t if t != 'all' else 'all types')
        ax.set_xlabel('strength')
        ax.set_xticks([0.15, 0.35, 0.6])
        ax.grid(alpha=0.3)
        if ylim:
            ax.set_ylim(*ylim)
    axes[0].set_ylabel(ylabel)
    axes[-1].legend(fontsize=8, loc='best')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, fname), dpi=130)
    plt.close(fig)


def fig_polarity(fname='glare_cer_by_polarity.png'):
    """Tesseract CER and wF1 on light (no sheet) vs dark pages (ground-truth polarity): shows that the
    adapted method's OCR gains over the paper flat-field come from dark-mode pages."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = [n for n in MAIN[:-1] + ['ai_deglare_v1', 'oracle_ref'] if load(n) is not None]
    sets = [('light pages, no sheet', POL_SETS['light, no sheet']), ('dark pages', POL_SETS['dark'])]
    fig, axes = plt.subplots(1, 2, figsize=(13, 3.8))
    for ax, metric, lab in zip(axes, ('tesseract_cer', 'tesseract_wf1'), ('Tesseract CER (lower is better)',
                                                                          'Tesseract word F1 (higher is better)')):
        x = np.arange(len(names))
        for k, (sl, sel) in enumerate(sets):
            v = [load(n)[sel(load(n))][metric].mean() for n in names]
            nn = int(sel(load('none')).sum())
            ax.bar(x + (k - 0.5) * 0.38, v, 0.38, label=f'{sl} (n={nn})', color=('tab:orange', 'tab:blue')[k])
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=30, ha='right', fontsize=8)
        ax.set_ylabel(lab)
        ax.grid(alpha=0.3, axis='y')
    axes[0].legend(fontsize=8)
    fig.suptitle('Glare test set by ground-truth page polarity (from the clean reference capture)', fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, fname), dpi=130)
    plt.close(fig)


def fig_ai_fields_dev(sid=None, fname='glare_ai_fields_dev.png'):
    """AI decomposition on a DEV photo (dark page, haze): gain G and additive field A of v1 and v2."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from screenocr.methods import illumination as IL
    p = os.path.join(RES, 'ai_fields_dev.csv')
    if sid is None and os.path.exists(p):
        f = pd.read_csv(p)
        c = f[f.dark & (f.kind == 'haze')]
        c = c if len(c) else f[f.dark]
        sid = c.sort_values('level').id.iloc[-1]   # strongest haze on a dark dev page
    rec = D.load(sid, 'dev')
    inp = D.oracle_rectified(rec)
    panels = [('input', inp, None), ('reference', rec['ref'], None)]
    for v, wpath, fn in (('v1', IL.WEIGHTS_V1, IL.ai_deglare_v1), ('v2', IL.WEIGHTS, IL.ai_deglare)):
        a, g = IL.deglare_fields(inp, weights=wpath)
        panels += [(f'{v} gain G (green)', g[..., 1], (0, 1.2)), (f'{v} additive A (green, lin)', a[..., 1], (0, 0.15)),
                   (f'{v} output', fn(inp, rec), None)]
    fig, axes = plt.subplots(2, 4, figsize=(18, 6.5))
    order = [0, 2, 3, 4, 1, 5, 6, 7]
    for ax, k in zip(axes.ravel(), order):
        t, im, lim = panels[k]
        h = ax.imshow(im, cmap='viridis' if im.ndim == 2 else None, vmin=lim[0] if lim else None, vmax=lim[1] if lim else None)
        if im.ndim == 2:
            fig.colorbar(h, ax=ax, fraction=0.03)
        ax.set_title(t, fontsize=10)
        ax.axis('off')
    fig.suptitle(f"DEV photo {sid}: {rec['labels']['kind']} {rec['labels']['level']:.2f}, {rec['page']['theme']}", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, fname), dpi=90)
    plt.close(fig)


def fig_smartdoc():
    """SmartDoc-QA: CER per lighting condition (paper documents) + an L5 (cast-shadow grid) crop."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p = os.path.join(RES, 'smartdoc_lighting.csv')
    if not os.path.exists(p):
        return
    sd = pd.read_csv(p)
    ms = [m for m in SD_METHODS if m in set(sd.method)]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for m in ms:
        g = sd[sd.method == m].groupby('light').tesseract_cer.mean()
        c, mk, ls = STYLE[m]
        ax.plot(g.index, g.values, color=c, marker=mk, ls=ls, label=m, lw=1.8 if ls == '-' else 1.2)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xlabel('SmartDoc-QA lighting condition (L4, L5: cast shadows)')
    ax.set_ylabel('Tesseract CER')
    ax.set_title('Existing dataset: paper documents (Samsung S4, frontal, n=10 per condition)')
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'glare_smartdoc_lighting.png'), dpi=130)
    plt.close(fig)
    # qualitative: one L5 photo, crop across the shadow grid (outputs saved by run_smartdoc, half res)
    d = os.path.join(RES, 'images', 'smartdoc')
    sid = 'S_Img_Android_D3_L5_r35_a0_b0'
    cols = [m for m in ms if os.path.exists(os.path.join(d, m, sid + '.jpg'))]
    if not cols:
        return
    fig, axes = plt.subplots(1, len(cols), figsize=(3.2 * len(cols), 3.6))
    for ax, m in zip(np.atleast_1d(axes), cols):
        im = cv2.imread(os.path.join(d, m, sid + '.jpg'))[..., ::-1]
        h, w = im.shape[:2]
        crop = im[int(0.40 * h):int(0.40 * h) + 380, int(0.25 * w):int(0.25 * w) + 520]
        ax.imshow(crop)
        r = sd[(sd.method == m) & (sd.id == sid)]
        ax.set_title(f'{m}\nCER {r.tesseract_cer.iloc[0]:.3f}' if len(r) else m, fontsize=9)
        ax.axis('off')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'glare_smartdoc_qualitative.png'), dpi=110)
    plt.close(fig)


def _crop(img, box):
    x0, y0, x1, y1 = box
    return img[y0:y1, x0:x1]


def fig_qualitative(examples=None):
    """Input / reference / outputs on crops of a few test photos (one lamp hotspot with clipping)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from screenocr.methods import illumination as IL
    ids = D.list_ids('glare')
    if examples is None:
        examples = pick_examples(ids)
    cols = ['input', 'reference', 'bg_divide', 'homomorphic', 'sauvola', 'screen_adapted', 'screen_adapted_full',
            'ai_deglare']
    fig, axes = plt.subplots(len(examples), len(cols), figsize=(3.1 * len(cols), 2.5 * len(examples)))
    for r, (sid, box, title) in enumerate(examples):
        rec = D.load(sid)
        inp = D.oracle_rectified(rec)
        outs = {'input': inp, 'reference': rec['ref']}
        for c in cols[2:]:
            if c == 'ai_deglare' and not os.path.exists(os.path.join(ROOT, 'models', 'deglare_net.pt')):
                outs[c] = np.zeros_like(inp)
                continue
            outs[c] = getattr(IL, c)(inp, rec)
        for k, c in enumerate(cols):
            im = _crop(outs[c], box)
            ax = axes[r, k]
            ax.imshow(im, cmap='gray' if im.ndim == 2 else None, vmin=0, vmax=255)
            ax.set_xticks([])
            ax.set_yticks([])
            if r == 0:
                ax.set_title(c, fontsize=10)
            if k == 0:
                ax.set_ylabel(title, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'glare_qualitative.png'), dpi=110)
    plt.close(fig)


def pick_examples(ids):
    """One example per type at strength 0.6 (window/backlight on dark pages, ceiling on a light page), plus the test photo with the
    largest clipped (saturated) lamp hotspot.  Crops are placed where both text and the artifact are."""
    from screenocr.methods import illumination as IL
    labs = {s: json.load(open(os.path.join(D.ROOT, 'test', 'glare', s + '.json'))) for s in ids}
    ex = []
    # saturated hotspot: largest clipped fraction among lamp photos; the crop must contain its centre
    best, bsid, bsat = -1, None, None
    for s in ids:
        if labs[s]['labels']['kind'] == 'lamp':
            m = IL._saturation_mask(D.oracle_rectified(D.load(s)), 40)
            if m.mean() > best:
                best, bsid, bsat = m.mean(), s, m
    ys, xs = np.nonzero(bsat)
    centre = (int(xs.mean()), int(ys.mean())) if len(xs) else None
    ex.append((bsid, _best_box(D.load(bsid), centre),
               f"{bsid} lamp {labs[bsid]['labels']['level']}\n{labs[bsid]['page']['theme']}, clipped {100 * best:.1f}%"))
    for t in ('window', 'ceiling', 'haze', 'backlight'):
        cand = [s for s in ids if labs[s]['labels']['kind'] == t and labs[s]['labels']['level'] == 0.6]
        dark = [s for s in cand if labs[s]['page']['theme'] in ('code_dark', 'terminal')]
        light = [s for s in cand if labs[s]['page']['theme'] in ('doc_light', 'code_light', 'web_light')]
        s = (dark or cand)[0] if t in ('window', 'backlight') else (light or cand)[0] if t == 'ceiling' else cand[0]
        ex.append((s, _best_box(D.load(s)), f"{s} {t} 0.6\n{labs[s]['page']['theme']}"))
    return ex


def _best_box(rec, must_contain=None, w=640, h=420, step=40):
    """Crop box maximising (text density of the reference) x (artifact strength = mean |input - ref|)."""
    inp = E.to_gray(D.oracle_rectified(rec)).astype(np.float32)
    ref = E.to_gray(rec['ref']).astype(np.float32)
    txt = (np.abs(ref - cv2.blur(ref, (15, 15))) > 20).astype(np.float32)
    art = np.abs(inp - ref)
    ii_t, ii_a = cv2.integral(txt), cv2.integral(art)
    rh, rw = ref.shape
    best, box = -1.0, (0, 0, w, h)
    for y0 in range(0, rh - h + 1, step):
        for x0 in range(0, rw - w + 1, step):
            if must_contain and not (x0 <= must_contain[0] < x0 + w and y0 <= must_contain[1] < y0 + h):
                continue
            tsum = ii_t[y0 + h, x0 + w] - ii_t[y0, x0 + w] - ii_t[y0 + h, x0] + ii_t[y0, x0]
            asum = ii_a[y0 + h, x0 + w] - ii_a[y0, x0 + w] - ii_a[y0 + h, x0] + ii_a[y0, x0]
            sc = (tsum / (w * h)) * (asum / (w * h))
            if sc > best:
                best, box = sc, (x0, y0, x0 + w, y0 + h)
    return box


def fig_fields(sid=None):
    """Intermediate fields of screen_adapted on one photo: polarity, background envelope, D."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from screenocr.methods import illumination as IL
    sid = sid or D.list_ids('glare')[0]
    rec = D.load(sid)
    inp = D.oracle_rectified(rec)
    out, f = IL.screen_normalize(inp, return_fields=True)
    panels = [('input', inp), ('background envelope (lin)', f['bg']), ('dynamic range D (lin)', f['dyn']),
              ('polarity (1 = light mode)', f['pol']), ('output', out), ('reference', rec['ref'])]
    fig, axes = plt.subplots(2, 3, figsize=(15, 6.5))
    for ax, (t, im) in zip(axes.ravel(), panels):
        ax.imshow(im, cmap='magma' if im.ndim == 2 else None)
        ax.set_title(t, fontsize=10)
        ax.axis('off')
    fig.suptitle(f"{sid}: {rec['labels']['kind']} {rec['labels']['level']}, {rec['page']['theme']}, "
                 f"pitch {f['pitch']:.0f}px, clipped {100 * f['sat'].mean():.2f}%")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'glare_fields.png'), dpi=100)
    plt.close(fig)


def timing(n=10, out=os.path.join(RES, 'timing.csv')):
    """Method runtime on n test photos (1920 px wide), one process, median of n.  OpenCV / OpenMP run on
    one thread; ai_deglare sets torch to 2 CPU threads itself (illumination._load_net).  The 'time_s'
    columns of the evaluation tables were measured inside busy worker pools instead."""
    import cv2 as _cv2
    _cv2.setNumThreads(1)
    os.environ['OMP_NUM_THREADS'] = '1'
    ids = D.list_ids('glare')[:n]
    recs = [D.load(s) for s in ids]
    imgs = [D.oracle_rectified(r) for r in recs]
    rows = {}
    for name in ['clahe', 'bg_divide', 'homomorphic', 'sauvola', 'screen_adapted', 'screen_adapted_full',
                 'screen_adapted_full_kd04', 'ai_deglare']:
        fn = E.resolve(METHODS[name][0])
        fn(imgs[0], recs[0])  # warm-up (imports, network load)
        ts = []
        for im, r in zip(imgs, recs):
            t0 = time.perf_counter()
            fn(im, r)
            ts.append(time.perf_counter() - t0)
        rows[name] = {'median_s': float(np.median(ts)), 'max_s': float(np.max(ts))}
        print(f'{name:26s} median {np.median(ts):.2f} s', flush=True)
    pd.DataFrame(rows).T.to_csv(out)


# ---------------------------------------------------------------------------- level fitting (TRAIN only)


def fit_levels(n=40):
    """Check the re-exposure constant AE_MEAN_K (meter = max(p99.5, K * mean)) for PSNR on TRAIN ids."""
    from screenocr import simulate as S
    from screenocr.methods import illumination as IL
    ids = D.list_ids('glare', 'train')
    rng = np.random.default_rng(0)
    ids = list(rng.choice(ids, min(n, len(ids)), replace=False))
    cache = []
    for s in ids:
        rec = D.load(s, 'train')
        inp = D.oracle_rectified(rec)
        _, f = IL.screen_normalize(inp, return_fields=True)
        cache.append((np.clip(f['e'], 0, 1), S.srgb_to_lin(inp)[..., 1], E.to_gray(rec['ref'])))
    res = {}
    for k in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
        ps = []
        for e, g_in, ref in cache:
            meter = lambda g: max(np.percentile(g[::4, ::4], 99.5), k * g[::4, ::4].mean(), 1e-4)
            out = S.lin_to_srgb(e * meter(g_in) / meter(e[..., 1]))
            ps.append(M.psnr(E.to_gray(out), ref))
        res[k] = float(np.mean(ps))
        print(f'AE_MEAN_K {k}: mean PSNR {res[k]:.3f} dB on {len(cache)} train photos', flush=True)
    print('best AE_MEAN_K:', max(res, key=res.get))


# ---------------------------------------------------------------------------- calibration checks (TRAIN / DEV only)


def _r0_one(sid):
    """Uncapped black/white-ratio estimate of screen_normalize on the CLEAN train capture (R = 0, so
    the estimate is not biased upwards by reflections), in linear light and in the sRGB domain."""
    from screenocr.methods import illumination as IL
    ref = D.load(sid, 'train')['ref']
    row = {'id': sid}
    for dom, lin in (('lin', True), ('srgb', False)):
        _, f = IL.screen_normalize(ref, linear=lin, r0_cap=1.0, return_fields=True)
        row.update({f'{dom}_r0': f['r0_raw'] if f['r0_ok'] else np.nan, f'{dom}_light': f['polarity'] > 0.5})
    return row


def _true_pitch(rec):
    """Ground-truth line pitch in rectified px: median spacing of consecutive text rows of the page
    (rows = GT line boxes whose tops are within half a font size; table cells share a row)."""
    tops = sorted(b['bbox'][1] for b in rec['lines'])
    fs = rec['page']['font_size']
    rows = [tops[0]]
    for t in tops[1:]:
        if t - rows[-1] > 0.5 * fs:
            rows.append(t)
    d = np.diff(rows)
    scale = rec['rect_size'][0] / rec['meta']['screen_size'][0]
    return float(np.median(d)) * scale if len(d) else np.nan


def _pitch_one(args):
    from screenocr import simulate as S
    from screenocr.methods import illumination as IL
    sid, split = args
    rec = D.load(sid, split)
    inp = D.oracle_rectified(rec)
    est, conf = IL.estimate_line_pitch(IL._lum(S.srgb_to_lin(inp)))  # exactly as in screen_normalize
    est = float(np.clip(est, 14, 120))  # as used by screen_normalize
    return {'split': split, 'id': sid, 'theme': rec['page']['theme'], 'true_pitch': _true_pitch(rec), 'est_pitch': est,
            'conf': conf}


def calib(n_r0=120, n_pitch=200, workers=int(os.environ.get('GLARE_WORKERS', 3))):
    """(1) R0_CAP: percentiles of the uncapped r0 estimate on clean TRAIN captures, per polarity and
    domain; (2) accuracy of the estimated line pitch on the dev set and on TRAIN photos.
    Writes results/glare/calib_r0.csv and calib_pitch.csv."""
    from multiprocessing import Pool
    rng = np.random.default_rng(1)
    tr = D.list_ids('glare', 'train')
    with Pool(workers) as pool:
        r0 = pd.DataFrame(pool.map(_r0_one, sorted(rng.choice(tr, n_r0, replace=False))))
        jobs = [(s, 'dev') for s in D.list_ids('glare', 'dev')] + \
               [(s, 'train') for s in sorted(rng.choice(tr, n_pitch, replace=False))]
        pt = pd.DataFrame(pool.map(_pitch_one, jobs))
    r0.to_csv(os.path.join(RES, 'calib_r0.csv'), index=False)
    pt['ratio'] = pt.est_pitch / pt.true_pitch
    pt.to_csv(os.path.join(RES, 'calib_pitch.csv'), index=False)
    for dom in ('lin', 'srgb'):
        for light in (False, True):
            v = r0[r0[f'{dom}_light'] == light][f'{dom}_r0'].dropna()
            print(f'r0 {dom:4s} {"light" if light else "dark ":5s} n={len(v):3d}  p50 {v.quantile(.5):.3f}  '
                  f'p75 {v.quantile(.75):.3f}  p90 {v.quantile(.9):.3f}  max {v.max():.3f}')
    for split in ('dev', 'train'):
        p = pt[pt.split == split]
        ok = (p.ratio - 1).abs() <= 0.2
        print(f'pitch {split}: n={len(p)}, within 20% of the true pitch: {ok.mean():.0%}')
        print(p.groupby('theme').ratio.describe()[['count', 'min', '50%', 'max']].round(2).to_string())


def _affine_psnr(out_g, ref_g):
    """Exposure-invariant fidelity: PSNR after the least-squares gain/offset fit a*out + b ~ ref (clipped
    to [0, 255]).  It ignores global exposure / contrast differences, so it does not reward a method for
    reproducing the simulator's auto-exposure formula."""
    x = out_g.astype(np.float64).ravel()
    y = ref_g.astype(np.float64).ravel()
    A = np.stack([x, np.ones_like(x)], 1)
    (a, b), *_ = np.linalg.lstsq(A, y, rcond=None)
    fit = np.clip(a * out_g.astype(np.float64) + b, 0, 255)
    return M.psnr(fit, ref_g), float(a), float(b)


def _fid_one(args):
    name, sid = args
    rec = D.load(sid)
    inp = D.oracle_rectified(rec)
    fn = METHODS[name][0]
    img = inp if fn == 'none' else E.resolve(fn)(inp, rec)
    g, gr = E.to_gray(img), E.to_gray(rec['ref'])
    pa, a, b = _affine_psnr(g, gr)
    return {'method': name, 'id': sid, 'psnr': M.psnr(g, gr), 'psnr_affine': pa, 'gain': a, 'offset': b}


FID_FULL = ['none', 'clahe', 'bg_divide', 'homomorphic', 'sauvola', 'screen_adapted', 'screen_adapted_full',
            'screen_adapted_kd04', 'screen_adapted_full_kd04', 'ai_deglare', 'ai_deglare_v1']


def run_fidelity(workers=int(os.environ.get('GLARE_WORKERS', 3))):
    """Exposure-invariant PSNR for every method (full test set) and every ablation (60-photo subset).
    Resumable; results/glare/fidelity.csv.  The plain PSNR is recomputed as a reproducibility check."""
    import csv
    from multiprocessing import Pool
    out = os.path.join(RES, 'fidelity.csv')
    done = set()
    if os.path.exists(out):
        done = {(r['method'], r['id']) for r in csv.DictReader(open(out))}
    ids, sub = D.list_ids('glare'), ablation_subset()
    todo = [(n, s) for n in FID_FULL for s in ids] + [(n, s) for n in ABLATIONS for s in sub]
    todo = [j for j in dict.fromkeys(todo) if j not in done]  # screen_adapted_full is in both lists
    keys = ['method', 'id', 'psnr', 'psnr_affine', 'gain', 'offset']
    new = not os.path.exists(out)
    with open(out, 'a', newline='') as f, Pool(workers) as pool:
        w = csv.DictWriter(f, keys)
        if new:
            w.writeheader()
        for k, r in enumerate(pool.imap_unordered(_fid_one, todo, chunksize=2)):
            w.writerow(r)
            f.flush()
            if k % 50 == 0:
                print(f'fidelity {k + 1}/{len(todo)} {r["method"]} {r["id"]} PSNR {r["psnr"]:.2f} affine {r["psnr_affine"]:.2f}',
                      flush=True)


def ai_fields_dev(out_csv=os.path.join(RES, 'ai_fields_dev.csv')):
    """Diagnosis of the AI decomposition on the DEV set (train distribution; the original diagnosis was
    made on a test image, see NOTES 2.3): mean additive field A and gain G (green channel) on background
    pixels vs pixels next to text, for the v1 and v2 networks.  Text mask from the clean reference."""
    from screenocr.methods import illumination as IL
    rows = []
    for s in D.list_ids('glare', 'dev'):
        rec = D.load(s, 'dev')
        inp = D.oracle_rectified(rec)
        ref = E.to_gray(rec['ref']).astype(np.float32)
        txt = np.abs(ref - cv2.blur(ref, (15, 15))) > 20
        near = cv2.dilate(txt.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        far = ~cv2.dilate(txt.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
        row = {'id': s, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme']}
        for v, wpath in (('v1', IL.WEIGHTS_V1), ('v2', IL.WEIGHTS)):
            a, g = IL.deglare_fields(inp, weights=wpath)
            row.update({f'{v}_G_bg': float(g[..., 1][far].mean()) if far.any() else np.nan,
                        f'{v}_G_text': float(g[..., 1][near].mean()), f'{v}_A_bg': float(a[..., 1][far].mean()) if far.any() else np.nan,
                        f'{v}_A_text': float(a[..., 1][near].mean())})
        rows.append(row)
    df = with_polarity(pd.DataFrame(rows), 'dev')
    df.to_csv(out_csv, index=False)
    for v in ('v1', 'v2'):
        df[f'{v}_G_ratio'] = df[f'{v}_G_text'] / df[f'{v}_G_bg']
    print(df.groupby('dark')[[c for c in df.columns if c.startswith(('v1_', 'v2_'))]].median().round(3).T.to_string())



def _bg_one(sid):
    from screenocr.methods import illumination as IL
    rec = D.load(sid)
    inp = D.oracle_rectified(rec)
    ref = E.to_gray(rec['ref']).astype(np.float32)
    # background pixels: reference within 8 grey levels of its median (the page background), eroded 9 px
    # so that text edges and anti-aliasing are excluded
    m = cv2.erode((np.abs(ref - np.median(ref)) < 8).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    row = {'id': sid}
    for name, img in (('ref', rec['ref']), ('screen_adapted', IL.screen_adapted(inp)),
                      ('screen_mult_only', IL.screen_mult_only(inp))):
        x = cv2.GaussianBlur(E.to_gray(img).astype(np.float32), (0, 0), 8)  # low-pass: residual glare, not noise
        row[f'{name}_bg_mean'] = float(x[m].mean())
        row[f'{name}_bg_std'] = float(x[m].std())
    return row


def bg_flatness(workers=int(os.environ.get('GLARE_WORKERS', 3))):
    """Residual glare on the background of the DARK pages of the ablation subset: mean grey level and spatial
    std (after a sigma-8 px low-pass) of the background, for the reference, screen_adapted and the paper
    model inside the same machinery (screen_mult_only).  Supports NOTES 4.2."""
    from multiprocessing import Pool
    pol = page_polarity().set_index('id')
    ids = [s for s in ablation_subset() if pol.loc[s, 'dark']]
    with Pool(workers) as pool:
        df = pd.DataFrame(pool.map(_bg_one, ids))
    print(f'dark ablation pages: n={len(df)}')
    print(df.drop(columns='id').mean().round(1).to_string())


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'eval'
    if cmd == 'eval':
        run_eval(sys.argv[2:] or list(METHODS))
    elif cmd == 'ablate':
        run_ablations(sys.argv[2:] or ABLATIONS)
    elif cmd == 'easy':
        run_easy(sys.argv[2:] or ['none', 'best_baseline', 'screen_adapted', 'screen_adapted_full', 'ai_deglare'])
    elif cmd == 'smartdoc':
        run_smartdoc(sys.argv[2:] or None)
    elif cmd == 'report':
        report()
    elif cmd == 'figs':
        os.makedirs(FIGS, exist_ok=True)
        fig_curves()
        fig_curves('tesseract_wf1', 'Tesseract word F1 (higher is better)', 'glare_wf1_vs_strength.png')
        fig_curves('psnr', 'PSNR vs reference [dB]', 'glare_psnr_vs_strength.png', ylim=(10, 42))
        fig_polarity()
        fig_ai_fields_dev()
        fig_smartdoc()
        fig_qualitative()
        fig_fields(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == 'timing':
        timing()
    elif cmd == 'fit-levels':
        fit_levels()
    elif cmd == 'calib':
        calib()
    elif cmd == 'fidelity':
        run_fidelity()
    elif cmd == 'ai-fields':
        ai_fields_dev()
    elif cmd == 'bg-flat':
        bg_flatness()
    elif cmd == 'polarity':
        print(page_polarity().groupby(['split', 'theme']).dark.agg(['sum', 'count']))

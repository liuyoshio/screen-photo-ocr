"""Blur study driver (Member B: defocus + camera shake).

  python experiments/run_blur.py tune [what]        hyper-parameter tuning on the TRAIN split only; what =
        all (unsharp, oracle, cep) | ocr2 (grid edges) | l0final, l0final2 [configs] (final step of
        text_l0_adapted with cached kernels) | ocrsel (fallback validation) | sat (clipped-pixel check)
  python experiments/run_blur.py eval [methods]     evalkit.evaluate on data/synth/test/blur (tesseract)
  python experiments/run_blur.py easy               EasyOCR check on a 32-sample stratified subset
  python experiments/run_blur.py report             tables, paired statistics, figures
  python experiments/run_blur.py smartdoc [methods] existing dataset: SmartDoc-QA frontal blurred photos (OCR only)
  python experiments/run_blur.py figs               kernel accuracy table + kernel / qualitative figures
  python experiments/run_blur.py tune controls      post-audit controls (text_l0_tuned, re-tuned no-polarity
        ablation, oracle_rl / oracle_l0, cepstral balance beyond the old grid edge), same 24 train photos
  python experiments/run_blur.py val [n]            post-audit stratified held-out TRAIN check (72 photos)
  python experiments/run_blur.py gain [methods]     gain-compensated PSNR / SSIM of the test outputs
  options: --workers N (default 3), --mps (ai_deblur on the GPU, single process)

Kind = 'enhance': every method receives the oracle-rectified screen image (GT corners) and returns a
same-size image; evalkit scores OCR (CER/WER/wF1) and PSNR/SSIM against rec['ref'].
Results: results/blur/<method>.csv, results/blur/tables.md; figures report/figs/blur_*.png.
"""
import os
import sys

# keep every worker single-threaded inside (3 workers max on the shared machine)
os.environ.setdefault('OMP_THREAD_LIMIT', '1')   # tesseract
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('DEBLUR_THREADS', '2')     # torch CPU inference of ai_deblur
os.environ.setdefault('DEBLUR_KLOG', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                  'results', 'blur', 'kernels'))  # blind kernel estimates
os.environ.setdefault('DEBLUR_KCACHE', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                    'data', 'cache', 'blur_kernels'))  # memo of the L0 kernel stage

import json  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from screenocr import datasets as D  # noqa: E402
from screenocr import evalkit as E  # noqa: E402

STUDY = 'blur'
RES = os.path.join(ROOT, 'results', STUDY)
# extra result files live in a sub-folder so that evalkit.summary('blur') only sees the test-set CSVs
ANA = os.path.join(RES, 'analysis')
os.makedirs(ANA, exist_ok=True)
FIGS = os.path.join(ROOT, 'report', 'figs')
M = 'screenocr.methods.deblur:'

# name -> (fn_path, category, description)
METHODS = {
    'none': ('none', 'baseline', 'no processing (oracle-rectified photo)'),
    'unsharp': (M + 'unsharp', 'baseline', 'unsharp masking of the luminance'),
    'blind_cep_wiener': (M + 'blind_cep_wiener', 'conventional', 'cepstral PSF identification + Wiener (unadapted)'),
    'blind_cep_rl': (M + 'blind_cep_rl', 'conventional', 'cepstral PSF identification + Richardson-Lucy (unadapted)'),
    'text_l0': (M + 'text_l0', 'conventional', 'Pan et al. 2014 L0 text deblurring, as published (unadapted)'),
    'text_l0_tuned': (M + 'text_l0_tuned', 'control', 'published Pan et al. with generic changes only '
                      '(final weights re-tuned on the same 24 train photos + the same mild-blur gate)'),
    'text_l0_adapted': (M + 'text_l0_adapted', 'adapted', 'Pan et al. 2014 modified for screens'),
    'text_l0_adapted_nopol': (M + 'text_l0_adapted_nopol', 'adapted', 'ablation: adapted without polarity handling'),
    'text_l0_adapted_nopol_rt': (M + 'text_l0_adapted_nopol_rt', 'adapted',
                                 'ablation: adapted without polarity handling, final weight re-tuned'),
    'text_l0_adapted_ocrsel': (M + 'text_l0_adapted_ocrsel', 'adapted',
                               'adapted + blind OCR-confidence fallback to the input (engine in the loop)'),
    'ai_deblur': (M + 'ai_deblur', 'ai', 'NAFNet-style network trained on train/blur'),
    'oracle_wiener': (M + 'oracle_wiener', 'oracle', 'non-blind Wiener with the true PSF (a reference, not an upper bound)'),
    'oracle_rl': (M + 'oracle_rl', 'oracle', 'non-blind Richardson-Lucy with the true PSF'),
    'oracle_l0': (M + 'oracle_l0', 'oracle', 'final L0 step of text_l0_adapted with the true PSF'),
}
ORDER = list(METHODS)


def evaluate(names, workers=3):
    for n in names:
        fn, cat, _ = METHODS[n]
        t = time.time()
        df = E.evaluate(STUDY, n, fn, 'enhance', workers=workers)
        err = int(df['error'].notna().sum()) if 'error' in df else 0
        print(f'{n:24s} {len(df)} samples {time.time() - t:7.0f} s  CER {df.tesseract_cer.mean():.4f} '
              f'PSNR {df.psnr.mean():.2f}  errors {err}', flush=True)


def easy_ids(per_group=4):
    """Stratified subset: `per_group` samples of each blurred kind/level (8 groups -> 32)."""
    ids = D.list_ids(STUDY)
    groups = {}
    for sid in ids:
        lab = json.load(open(os.path.join(D.ROOT, 'test', STUDY, sid + '.json')))['labels']
        if lab['kind'] != 'none':
            groups.setdefault((lab['kind'], lab['level']), []).append(sid)
    return sorted(s for g in groups.values() for s in g[:per_group])


def easy(names, workers=3):
    ids = easy_ids()
    for n in names:
        t = time.time()
        df = E.evaluate(STUDY, n, METHODS[n][0], 'enhance', ids=ids, engines=('tesseract', 'easyocr'),
                        workers=workers, tag='easy32')
        print(f'{n:24s} easyocr CER {df.easyocr_cer.mean():.4f}  tesseract CER {df.tesseract_cer.mean():.4f} '
              f'({time.time() - t:.0f} s)', flush=True)


# ---------------------------------------------------------------- tuning (TRAIN split only)

TUNE = os.path.join(RES, 'tuning')


def tune_ids(n, start=0):
    """Train ids used for tuning (index % 20 == 0 is the AI validation split, skipped here)."""
    ids = [s for s in D.list_ids(STUDY, 'train') if int(s.split('_')[1]) % 20]
    return ids[start:start + n]


def _tune_one(a):
    from screenocr import metrics as Mt, ocr
    sid, fn, kw, do_ocr = a
    rec = D.load(sid, 'train')
    inp = D.oracle_rectified(rec)
    t = time.time()
    out = inp if fn == 'none' else E.resolve(fn)(inp, rec, **kw)
    r = {'id': sid, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme'],
         'psnr': Mt.psnr(E.to_gray(out), E.to_gray(rec['ref'])), 'time': time.time() - t}
    if do_ocr:
        r['cer'] = Mt.cer(rec['text'], ocr.tesseract(out))
    return r


TUNE_WORKERS = int(os.environ.get('BLUR_TUNE_WORKERS', '3'))  # lower it while another eval of ours runs


def tune_run(fn, ids, kw=None, ocr_on=True, workers=None):
    from multiprocessing import Pool
    with Pool(workers or TUNE_WORKERS) as p:
        return pd.DataFrame(p.map(_tune_one, [(s, fn, kw or {}, ocr_on) for s in ids]))


def tune_grid(name, fn, grid, ids, ocr_on=True):
    """Evaluate fn(**kw) for every kw in grid on train ids; writes results/blur/tuning/<name>.csv."""
    os.makedirs(TUNE, exist_ok=True)
    rows = []
    for kw in grid:
        df = tune_run(fn, ids, kw, ocr_on)
        r = {**{k: str(v) for k, v in kw.items()}, 'psnr': df.psnr.mean(), 'time': df.time.mean()}
        if ocr_on:
            r['cer'] = df.cer.mean()
        rows.append(r)
        print(json.dumps(r), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(TUNE, name + '.csv'), index=False)
    return out


def tune(what, args=()):
    if what in ('unsharp', 'all'):
        # (sigma 1.0, amount 0.3 / 0.8) were measured in an earlier run of this grid (logs/blur_tune_conv.log):
        # CER 0.3726 / 0.4044, PSNR 29.20 / 28.63 on the same 24 ids; they are appended, not recomputed
        df = tune_grid('unsharp', M + 'unsharp', [{'sigma': 1.0, 'amount': 1.5}] +
                       [{'sigma': 2.0, 'amount': a} for a in (0.3, 0.8, 1.5)], tune_ids(24), ocr_on=True)
        prev = pd.DataFrame([{'sigma': '1.0', 'amount': '0.3', 'psnr': 29.1977, 'cer': 0.37261},
                             {'sigma': '1.0', 'amount': '0.8', 'psnr': 28.6339, 'cer': 0.40442}])
        pd.concat([prev, df]).to_csv(os.path.join(TUNE, 'unsharp.csv'), index=False)
    if what in ('oracle', 'all'):
        tune_grid('oracle_wiener_ocr', M + 'oracle_wiener', [{'nsr': n, 'linear': True} for n in (3e-3, 1e-2, 3e-2)],
                  tune_ids(24), ocr_on=True)
    if what in ('cep', 'all'):
        tune_cep()
    if what == 'sat':  # post-hoc check (after the test failure analysis): clipped-pixel handling in the kernel stage
        tune_sat()
    if what == 'ocrsel':  # validation of the OCR-confidence fallback on the same 24 train photos
        tune_grid('l0_adapted_vs_ocrsel', M + 'text_l0_adapted_ocrsel', [{}], tune_ids(24), ocr_on=True)
    if what == 'ocr2':  # OCR-based second round at the edges of the first grids
        tune_grid('oracle_wiener_ocr2', M + 'oracle_wiener', [{'nsr': n, 'linear': True} for n in (0.1, 0.3)],
                  tune_ids(24), ocr_on=True)
        tune_grid('cep_wiener_ocr', M + 'blind_cep_wiener', [{'balance': b} for b in (0.02, 0.1, 0.3)],
                  tune_ids(24), ocr_on=True)
    if what == 'controls':  # post-audit controls / non-blind references, same 24 train photos
        tune_controls(args[1:] or None)
    if what == 'l0final2':
        df = tune_l0final_round2(only=args[1:] or None)
        print(gate_table(df).to_string(index=False))
    if what == 'l0final':
        df = tune_l0final()
        gt = gate_table(df)
        gt.to_csv(os.path.join(TUNE, 'l0_gate.csv'), index=False)
        print(gt.to_string(index=False))


def _cep_one(a):
    """Cepstral features + Wiener PSNR under both blur hypotheses and several balances (one sample)."""
    from skimage.restoration import wiener
    from screenocr import metrics as Mt
    from screenocr.methods import deblur as B
    from screenocr.simulate import disk_psf
    sid, bals, dscale = a
    rec = D.load(sid, 'train')
    img = D.oracle_rectified(rec)
    g = B._gray(img)
    ref = E.to_gray(rec['ref'])
    f = B.cepstrum_features(g)
    r = {'id': sid, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme'], **f}
    hyps = {'motion': B.linear_motion_psf(f['r_mot'], f['theta']), 'defocus': disk_psf(dscale * f['r_def'])}
    for h, k in hyps.items():
        p = 2 * max(k.shape) + 8
        yp, crop = B._pad(g, p)
        for bal in bals:
            x = wiener(yp.astype(np.float64), k.astype(np.float64), bal)[crop].astype(np.float32)
            r[f'psnr_{h}_{bal}'] = Mt.psnr(E.to_gray(B._recolor(img, g, x)), ref)
    return r


def tune_cep(n=60):
    """Calibrate the cepstral blind method on train: defocus radius scale, motion decision threshold,
    Wiener balance (by mean PSNR vs the clean reference)."""
    from multiprocessing import Pool
    os.makedirs(TUNE, exist_ok=True)
    ids = tune_ids(n)
    bals = (0.005, 0.02, 0.05, 0.1)
    with Pool(TUNE_WORKERS) as p:
        df = pd.DataFrame(p.map(_cep_one, [(s, bals, 0.5) for s in ids]))
    df.to_csv(os.path.join(TUNE, 'cep_features.csv'), index=False)
    d = df[(df.kind == 'defocus') & (df.r_def >= 5)]
    print('defocus radius / cepstral ring radius (r_def >= 5): median %.3f (n=%d)' % ((d.level / d.r_def).median(), len(d)))
    rows = []
    for tau in (1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 3.0, 99):
        for bal in bals:
            mot = (df.aniso > tau) & (df.r_mot >= 6.0)
            ps = np.where(mot, df[f'psnr_motion_{bal}'], df[f'psnr_defocus_{bal}'])
            acc = float(((df.kind == 'motion') == mot).mean())
            rows.append({'tau': tau, 'balance': bal, 'psnr': float(np.mean(ps)), 'motion_acc': acc})
    out = pd.DataFrame(rows).sort_values('psnr', ascending=False)
    out.to_csv(os.path.join(TUNE, 'cep_grid.csv'), index=False)
    print(out.head(12).to_string(index=False))
    print('input PSNR for reference: n/a (see oracle tuning)')


# ---------------------------------------------------------------- SmartDoc-QA (existing dataset, real blur)

SD = os.path.join(ROOT, 'data', 'smartdoc_qa', 'Dataset SmartDoc-QA')
SD_METHODS = ['none', 'unsharp', 'blind_cep_wiener', 'text_l0', 'text_l0_tuned', 'text_l0_adapted', 'text_l0_adapted_ocrsel', 'ai_deblur']


def smartdoc_images():
    """Frontal single-distortion Samsung captures of the subset: 10 documents x {sharp, motion blur
    Mb1/Mb2, out-of-focus Ob1-Ob4}, all under lighting L2 (70 photos)."""
    import glob
    fs = sorted(glob.glob(os.path.join(SD, 'Captured_Images', 'Samsung_phone', 'Images', 'S_Img_Android_D*_L2_r35_a0_b0*.jpg')))
    return fs


def _sd_one(args):
    """One SmartDoc photo + method: rotate upright (the Samsung pages are landscape, rotated by 90 deg),
    resize to the canonical 1920-px width used for the rectified screens, deblur, Tesseract."""
    import re
    import cv2
    from screenocr import metrics as Mt, ocr
    path, name = args
    base = os.path.basename(path)[:-4]
    m = re.search(r'_D(\d+)_L2_r35_a0_b0(?:_(\w+))?$', base)
    doc, blur = int(m.group(1)), (m.group(2) or 'none')
    gt = open(os.path.join(SD, 'Ground_truth', f'page_{doc}.txt'), encoding='utf-8-sig').read()
    img = cv2.rotate(cv2.imread(path)[..., ::-1], cv2.ROTATE_90_CLOCKWISE)
    h, w = img.shape[:2]
    img = np.ascontiguousarray(cv2.resize(img, (D.RECT_W, int(round(h * D.RECT_W / w))), interpolation=cv2.INTER_AREA))
    row = {'id': base, 'doc': doc, 'blur': blur, 'method': name}
    t0 = time.time()
    out = img if name == 'none' else E.resolve(METHODS[name][0])(img, None)
    row['method_time'] = time.time() - t0
    row.update({f'tesseract_{k}': v for k, v in Mt.text_scores(gt, ocr.tesseract(out)).items()})
    return row


def run_smartdoc(methods=None, workers=3):
    """Resumable: rows already in results/blur/smartdoc_qa.csv are skipped."""
    from multiprocessing import Pool
    out = os.path.join(ANA, 'smartdoc_qa.csv')
    done = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame(columns=['id', 'method'])
    todo = [(p, m) for m in (methods or SD_METHODS) for p in smartdoc_images()
            if not ((done['id'] == os.path.basename(p)[:-4]) & (done['method'] == m)).any()]
    if todo:
        if workers > 1:
            with Pool(workers) as pool:
                rows = list(pool.imap_unordered(_sd_one, todo))
        else:
            rows = [_sd_one(t) for t in todo]
        # re-read before writing: another run of this command (e.g. ai_deblur on MPS) may have finished meanwhile
        cur = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame(columns=['id', 'method'])
        done = pd.concat([cur, pd.DataFrame(rows)], ignore_index=True).drop_duplicates(['id', 'method'], keep='last')
        done.to_csv(out, index=False)
    print(done.pivot_table(index='method', columns='blur', values='tesseract_cer', aggfunc='mean').round(3).to_string())


# ---------------------------------------------------------------- report: tables, statistics, figures

GROUPS = [('none', 0.0)] + [('defocus', v) for v in (1.5, 2.5, 3.5, 4.5)] + [('motion', v) for v in (5, 9, 13, 17)]
# categorical palette (fixed slot order, validated default instance of the dataviz method)
PALETTE = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948']
# fixed colour per method (same colour in every figure; related methods get related hues)
COLORS = {'none': '#2a78d6', 'unsharp': '#8a8984', 'blind_cep_wiener': '#f4a37c', 'blind_cep_rl': '#eb6834',
          'text_l0': '#eda100', 'text_l0_tuned': '#9c6b00',
          'text_l0_adapted_nopol': '#e87ba4', 'text_l0_adapted_nopol_rt': '#b0457a',
          'text_l0_adapted': '#1baf7a', 'text_l0_adapted_ocrsel': '#008300',
          'ai_deblur': '#6250d6', 'oracle_wiener': '#e34948', 'oracle_rl': '#9e2a28', 'oracle_l0': '#f08a88'}
PLOT_METHODS = ['none', 'blind_cep_rl', 'text_l0', 'text_l0_tuned', 'text_l0_adapted', 'text_l0_adapted_ocrsel', 'ai_deblur',
                'oracle_wiener', 'oracle_rl', 'oracle_l0']


def md_table(df, floatfmt='{:.3f}'):
    """Minimal markdown table (no tabulate dependency)."""
    cols = [str(c) for c in df.columns]
    lines = ['| ' + ' | '.join([df.index.name or ''] + cols) + ' |', '|' + '---|' * (len(cols) + 1)]
    for idx, *vals in df.itertuples():  # itertuples keeps each column's dtype (ints stay ints)
        cells = [floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in vals]
        lines.append('| ' + ' | '.join([str(idx)] + cells) + ' |')
    return '\n'.join(lines)


def load_results(tag=None):
    dfs = []
    for n in ORDER:
        f = os.path.join(RES, n + (f'__{tag}' if tag else '') + '.csv')
        if os.path.exists(f):
            dfs.append(pd.read_csv(f))
    df = pd.concat(dfs, ignore_index=True)
    df['group'] = df.lab_kind + ' ' + df.lab_level.map(lambda v: f'{v:g}')
    return df


def paired(a, b, metric):
    r = E.paired_compare(STUDY, a, b, metric)
    return r


def holm(p):
    """Holm-Bonferroni adjusted p-values of one family of tests (NaNs are ignored)."""
    p = np.asarray(p, float)
    ok = np.isfinite(p)
    m = int(ok.sum())
    adj = np.full_like(p, np.nan)
    run = 0.0
    for rank, i in enumerate(np.argsort(np.where(ok, p, np.inf))[:m]):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj


def paired_subset(df, a, b, metric, mask=None):
    """Wilcoxon signed-rank of method a vs b on a subset of photos (diff = a - b; better = a lower CER)."""
    from scipy.stats import wilcoxon
    d = df if mask is None else df[mask]
    pa = d[d.method == a].set_index('id')[metric]
    pb = d[d.method == b].set_index('id')[metric]
    pa, pb = pa.align(pb, join='inner')
    diff = (pa - pb).dropna()
    nz = diff[diff.abs() > 1e-9]
    p = wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan')
    lower = (diff < -1e-9).sum() if metric.endswith(('cer', 'wer')) else (diff > 1e-9).sum()
    higher = (diff > 1e-9).sum() if metric.endswith(('cer', 'wer')) else (diff < -1e-9).sum()
    return {'n': len(diff), 'mean_a': pa.mean(), 'mean_b': pb.mean(), 'diff': diff.mean(), 'p': p,
            'a_better': int(lower), 'a_worse': int(higher)}


def report():
    df = load_results()
    have = [m for m in ORDER if m in set(df.method)]
    out = []
    # overall table
    agg = df.groupby('method').agg(CER=('tesseract_cer', 'mean'), WER=('tesseract_wer', 'mean'),
                                   wF1=('tesseract_wf1', 'mean'), PSNR=('psnr', 'mean'), SSIM=('ssim', 'mean'),
                                   time_s=('method_time', 'mean')).reindex(have)
    agg.insert(0, 'category', [METHODS[m][1] for m in have])
    agg.index.name = 'method'
    out += ['## Overall (180 test photos, tesseract)', '', md_table(agg), '']
    blurred = df[df.lab_kind != 'none']
    agg_b = blurred.groupby('method')[['tesseract_cer', 'tesseract_wf1', 'psnr', 'ssim']].mean().reindex(have)
    agg_b.columns = ['CER', 'wF1', 'PSNR', 'SSIM']
    agg_b.index.name = 'method'
    out += ['## Blurred photos only (160)', '', md_table(agg_b), '']
    # per kind/level tables
    gl = [f'{k} {v:g}' for k, v in GROUPS]
    for met, lab in [('tesseract_cer', 'CER'), ('tesseract_wer', 'WER'), ('tesseract_wf1', 'wF1'), ('psnr', 'PSNR (dB)'),
                     ('ssim', 'SSIM'), ('method_time', 'runtime (s)')]:
        t = df.pivot_table(index='method', columns='group', values=met, aggfunc='mean').reindex(have)[gl]
        t.index.name = 'method'
        out += [f'## {lab} per blur kind / size', '', md_table(t, '{:.3f}' if met != 'psnr' else '{:.2f}'), '']
    # paired statistics; Holm correction within two families per metric: (1) every method vs none,
    # (2) the method-vs-method comparisons listed below
    rows = []
    vs_none = [(m, 'none') for m in have if m != 'none']
    pairs = [
        ('text_l0_adapted', 'text_l0'), ('text_l0_tuned', 'text_l0'), ('text_l0_adapted', 'text_l0_tuned'),
        ('text_l0_adapted', 'text_l0_adapted_nopol'), ('text_l0_adapted', 'text_l0_adapted_nopol_rt'),
        ('text_l0_adapted_nopol_rt', 'text_l0_tuned'), ('text_l0_adapted', 'blind_cep_wiener'),
        ('text_l0_adapted_ocrsel', 'text_l0_adapted'), ('text_l0_adapted_ocrsel', 'text_l0'),
        ('ai_deblur', 'text_l0_adapted'), ('ai_deblur', 'text_l0_adapted_ocrsel'), ('blind_cep_wiener', 'blind_cep_rl'),
        ('blind_cep_rl', 'oracle_wiener'), ('oracle_rl', 'oracle_wiener'), ('oracle_l0', 'oracle_wiener')]
    for fam, plist in (('vs none', vs_none), ('pairwise', pairs)):
        for metric in ('tesseract_cer', 'tesseract_wer', 'tesseract_wf1'):
            fr = []
            for a, b in plist:
                if a not in have or b not in have:
                    continue
                r = paired(b, a, metric)  # b - a convention of evalkit: second minus first
                low_good = not metric.endswith('wf1')
                fr.append({'method': a, 'vs': b, 'family': fam, 'metric': metric[10:], 'n': r['n'], 'mean_method': r['mean_b'],
                           'mean_vs': r['mean_a'], 'diff': r['mean_diff_b_minus_a'], 'wilcoxon_p': r['wilcoxon_p'],
                           'better': r['b_better'] if low_good else r['b_worse'], 'tie': r['tie'],
                           'worse': r['b_worse'] if low_good else r['b_better']})
            adj = holm([x['wilcoxon_p'] for x in fr])
            for x, q in zip(fr, adj):
                x['p_holm'] = q
            rows += fr
    pt = pd.DataFrame(rows).set_index('method')
    pt.index.name = 'method'
    pd.DataFrame(rows).to_csv(os.path.join(ANA, 'paired_tests.csv'), index=False)
    for metric in ('cer', 'wer', 'wf1'):
        out += [f'## Paired comparisons, {metric} (all 180; diff = method - vs; better/worse counted per photo; '
                'p = Wilcoxon signed-rank, uncorrected; p_holm = Holm-corrected within the family)', '',
                md_table(pt[pt.metric == metric].drop(columns='metric'), '{:.4f}'), '']
    # per polarity, blurred photos: does the adaptation help light pages at all?
    df['dark'] = df.theme.isin(['code_dark', 'terminal'])
    rows = []
    for a, b in [('text_l0_adapted', 'none'), ('text_l0_tuned', 'none'), ('text_l0', 'none'), ('text_l0_adapted_ocrsel', 'none'),
                 ('ai_deblur', 'none'), ('text_l0_tuned', 'text_l0'), ('text_l0_adapted', 'text_l0'),
                 ('text_l0_adapted', 'text_l0_tuned'), ('text_l0_adapted', 'text_l0_adapted_nopol_rt')]:
        if a not in have or b not in have:
            continue
        for pol, mask in (('dark (49)', df.dark & (df.lab_kind != 'none')), ('light (111)', ~df.dark & (df.lab_kind != 'none'))):
            for metric in ('tesseract_cer', 'tesseract_wer', 'tesseract_wf1'):
                r = paired_subset(df, a, b, metric, mask)
                rows.append({'method': a, 'vs': b, 'subset': pol, 'metric': metric[10:], **r})
    pp = pd.DataFrame(rows).set_index('method')
    pp.index.name = 'method'
    pp.reset_index().to_csv(os.path.join(ANA, 'paired_by_polarity.csv'), index=False)
    out += ['## Paired comparisons by polarity (blurred photos; diff = method - vs; p uncorrected)', '',
            md_table(pp, '{:.4f}'), '']
    # sharp inputs: damage check on level 0
    sharp = df[df.lab_kind == 'none']
    base = sharp[sharp.method == 'none'].set_index('id')
    rows = []
    for m in have:
        d = sharp[sharp.method == m].set_index('id')
        dc = (d.tesseract_cer - base.tesseract_cer).dropna()
        rows.append({'method': m, 'CER': d.tesseract_cer.mean(), 'dCER': dc.mean(), 'worse_by_>0.01': int((dc > 0.01).sum()),
                     'better_by_>0.01': int((dc < -0.01).sum()), 'PSNR': d.psnr.mean(), 'dPSNR': (d.psnr - base.psnr).mean()})
    st = pd.DataFrame(rows).set_index('method')
    out += ['## Sharp inputs (level 0, 20 photos): damage check vs none', '', md_table(st, '{:.4f}'), '']
    worst = []
    for m in ('ai_deblur', 'text_l0_adapted', 'text_l0_tuned', 'oracle_wiener'):
        if m in have:
            d = sharp[sharp.method == m].set_index('id')
            dc = (d.tesseract_cer - base.tesseract_cer).sort_values(ascending=False).head(3)
            worst.append(f'- {m}: ' + ', '.join(f'{i} ({d.theme[i]}) {base.tesseract_cer[i]:.3f} -> {d.tesseract_cer[i]:.3f}'
                                                  for i in dc.index if dc[i] > 0.01))
    out += ['Largest sharp-page CER increases:', ''] + worst + ['']
    # mild-blur gate: fraction of photos per group returned unchanged (kernel radius < 2.5 px)
    kp = os.path.join(ANA, 'kernel_accuracy.csv')
    if os.path.exists(kp):
        from screenocr.methods.deblur import ADAPTED
        ka = pd.read_csv(kp)
        ka['group'] = ka.kind + ' ' + ka.level.map(lambda v: f'{v:g}')
        cols = {'text_l0_adapted_krad': 'text_l0_adapted', 'text_l0_krad': 'text_l0_tuned (published kernel)',
                'text_l0_adapted_nopol_krad': 'text_l0_adapted_nopol(_rt)'}
        gt = pd.DataFrame({lab: ka.groupby('group')[c].apply(lambda v: float((v < ADAPTED.gate).mean()))
                           for c, lab in cols.items() if c in ka}).T[gl]
        gt.loc['median true radius (px)'] = ka.groupby('group').krad_true.median()[gl]
        gt.index.name = 'gate fires (fraction)'
        out += [f'## Mild-blur gate (kernel radius < {ADAPTED.gate} px -> input kept): fraction of photos per group', '',
                md_table(gt, '{:.2f}'), '']
    # gain-compensated PSNR / SSIM (exposure mismatch of the dark-mode references)
    if os.path.exists(os.path.join(ANA, 'gain_psnr.csv')):
        gtab = gain_table()
        gtab.index.name = 'method'
        out += ['## PSNR / SSIM raw vs gain-compensated (output affinely fitted to the reference; all 180; '
                'light = 129 photos, dark = 51)', '', md_table(gtab, '{:.3f}'), '']
    # by theme polarity (dark vs light mode)
    dark = {'code_dark', 'terminal'}
    df['mode'] = np.where(df.theme.isin(dark), 'dark-mode themes', 'other themes')
    t = df[df.lab_kind != 'none'].pivot_table(index='method', columns='mode', values='tesseract_cer', aggfunc='mean').reindex(have)
    t.index.name = 'method'
    out += ['## CER on blurred photos by theme (code_dark + terminal vs the rest; slides are mixed)', '', md_table(t), '']
    t = df[df.lab_kind != 'none'].pivot_table(index='method', columns='theme', values='tesseract_cer', aggfunc='mean').reindex(have)
    t.index.name = 'method'
    out += ['## CER on blurred photos per theme', '', md_table(t), '']
    # EasyOCR subset
    try:
        ez = load_results('easy32')
        t = ez.groupby('method')[['easyocr_cer', 'easyocr_wf1', 'tesseract_cer', 'tesseract_wf1']].mean()
        t = t.reindex([m for m in have if m in t.index])
        from scipy.stats import wilcoxon
        b0 = ez[ez.method == 'none'].set_index('id').easyocr_cer
        pv, bw = [], []
        for m in t.index:
            d = (ez[ez.method == m].set_index('id').easyocr_cer - b0).dropna()
            nz = d[d.abs() > 1e-9]
            pv.append(wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan'))
            bw.append(f'{int((d < -1e-9).sum())}/{int((d > 1e-9).sum())}')
        t['easyocr p vs none'] = pv
        t['easyocr better/worse'] = bw
        t.index.name = 'method'
        out += ['## EasyOCR check (32 blurred photos, 4 per kind/size)', '', md_table(t), '']
    except (ValueError, KeyError):
        pass
    # SmartDoc-QA (existing dataset, real blur; OCR only)
    sdp = os.path.join(ANA, 'smartdoc_qa.csv')
    if os.path.exists(sdp):
        from scipy.stats import wilcoxon
        sd = pd.read_csv(sdp)
        ms = [m for m in SD_METHODS if m in set(sd.method)]
        t = sd.pivot_table(index='method', columns='blur', values='tesseract_cer', aggfunc='mean').reindex(ms)
        t = t[[c for c in ('none', 'Mb1', 'Mb2', 'Ob1', 'Ob2', 'Ob3', 'Ob4') if c in t.columns]]
        bl = sd[sd.blur != 'none']
        t['blurred CER'] = bl.groupby('method').tesseract_cer.mean()
        t['blurred wF1'] = bl.groupby('method').tesseract_wf1.mean()
        base = bl[bl.method == 'none'].set_index('id').tesseract_cer
        pv, bw = [], []
        for m in ms:
            d = (bl[bl.method == m].set_index('id').tesseract_cer - base).dropna()
            nz = d[d.abs() > 1e-9]
            pv.append(wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan'))
            bw.append(f'{int((d < -1e-9).sum())}/{int((d > 1e-9).sum())}')
        t['p vs none'] = pv
        t['better/worse'] = bw
        t['time_s'] = sd.groupby('method').method_time.mean()
        t.index.name = 'method'
        n_sd = sd.id.nunique()
        out += [f'## SmartDoc-QA (existing dataset, real phone photos of paper, frontal, L2; {n_sd} photos: 10 documents x '
                'sharp / motion Mb1-2 / out-of-focus Ob1-4), Tesseract CER', '', md_table(t), '']
        # photos whose CER is identical to the input's (proxy for "output = input": gate / fallback kept it)
        b0 = sd[sd.method == 'none'].set_index('id').tesseract_cer
        u = {}
        for m in ms:
            d = sd[sd.method == m].set_index('id')
            same = (d.tesseract_cer - b0.reindex(d.index)).abs() < 1e-12
            u[m] = same.groupby(d.blur).sum().astype(int)
        u = pd.DataFrame(u).T.reindex(columns=[c for c in ('none', 'Mb1', 'Mb2', 'Ob1', 'Ob2', 'Ob3', 'Ob4') if c in t.columns])
        u.index.name = 'method'
        out += ['SmartDoc-QA: photos (of 10 per level) with CER identical to the input (output kept unchanged, '
                'e.g. by the gate or the fallback)', '', md_table(u), '']
    with open(os.path.join(RES, 'tables.md'), 'w') as f:
        f.write('# Blur study: result tables (generated by experiments/run_blur.py report)\n\n' + '\n'.join(out))
    print('\n'.join(out))
    figures(df)


def _style(ax):
    ax.grid(True, color='#e4e4e0', lw=0.8)
    ax.set_axisbelow(True)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color('#8a8984')
    ax.tick_params(colors='#52514e')


def figures(df):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    os.makedirs(FIGS, exist_ok=True)
    have = [m for m in PLOT_METHODS if m in set(df.method)]
    marks = ['o', 's', 'D', '^', 'v', '<', 'P', 'X', 'd', '>']
    gp = os.path.join(ANA, 'gain_psnr.csv')
    gdf = None
    if os.path.exists(gp):  # gain-compensated PSNR, joined to the labels of the main results
        gdf = gain_rows().merge(df[['id', 'lab_kind', 'lab_level']].drop_duplicates('id'), on='id')
    for met, lab, fn in [('tesseract_cer', 'Tesseract CER (lower is better)', 'blur_cer_vs_size.png'),
                         ('tesseract_wf1', 'Tesseract word F1 (higher is better)', 'blur_wf1_vs_size.png'),
                         ('psnr', 'PSNR vs clean capture (dB)', 'blur_psnr_vs_size.png')]:
        rows_ = [(df, met, lab)] + ([(gdf, 'psnr_aff', 'gain-compensated PSNR (dB)')] if met == 'psnr' and gdf is not None else [])
        fig, axs = plt.subplots(len(rows_), 2, figsize=(11.5, 4.3 * len(rows_)), sharey='row', squeeze=False)
        for r, (src, col, ylab) in enumerate(rows_):
            for ax, kind, xl in [(axs[r, 0], 'defocus', 'defocus radius (px)'), (axs[r, 1], 'motion', 'camera-shake length (px)')]:
                for i, m in enumerate(have):
                    d = src[(src.method == m) & src.lab_kind.isin(['none', kind])]
                    if not len(d):
                        continue
                    g = d.groupby('lab_level')[col].mean()
                    ax.plot(g.index, g.values, color=COLORS[m], lw=2, marker=marks[i], ms=6.5, label=m,
                            ls='--' if m.startswith('oracle') else '-', mec='white', mew=1)
                ax.set_xlabel(xl, color='#52514e')
                ax.set_xticks([0] + [v for k, v in GROUPS if k == kind])
                _style(ax)
            axs[r, 0].set_ylabel(ylab, color='#52514e')
        axs[0, 1].legend(frameon=False, fontsize=8.5, loc='center left', bbox_to_anchor=(1.0, 0.5))
        fig.suptitle('Blur study (synthetic test set, 20 photos per point; size 0 = no added blur; '
                     'dashed = non-blind with the true PSF, not upper bounds)', fontsize=10.5)
        fig.tight_layout()
        fig.savefig(os.path.join(FIGS, fn), dpi=150)
        plt.close(fig)
    # attribution / polarity ablation: CER on blurred photos, dark-mode themes vs the rest
    ms = [m for m in ('none', 'text_l0', 'text_l0_tuned', 'text_l0_adapted_nopol', 'text_l0_adapted_nopol_rt', 'text_l0_adapted')
          if m in set(df.method)]
    if len(ms) > 1:
        b = df[df.lab_kind != 'none'].copy()
        b['dark'] = b.theme.isin(['code_dark', 'terminal'])
        fig, ax = plt.subplots(figsize=(7.6, 3.9))
        w = 0.8 / len(ms)
        for i, m in enumerate(ms):
            v = [b[(b.method == m) & (b.dark == dk)].tesseract_cer.mean() for dk in (True, False)]
            bars = ax.bar(np.arange(2) + (i - (len(ms) - 1) / 2) * w, v, w * 0.92, color=COLORS[m], label=m)
            ax.bar_label(bars, fmt='%.2f', fontsize=7, color='#52514e', padding=2)
        n_dark = b[b.method == ms[0]].dark.sum()
        ax.set_xticks([0, 1], [f'dark mode (code_dark, terminal; n={n_dark})',
                               f'other themes (n={len(b[b.method == ms[0]]) - n_dark})'])
        ax.set_ylabel('Tesseract CER, blurred photos', color='#52514e')
        _style(ax)
        ax.set_ylim(0, max(b.groupby(['method', 'dark']).tesseract_cer.mean()) * 1.12)
        ax.legend(frameon=False, fontsize=8, ncol=3, loc='lower center', bbox_to_anchor=(0.5, 1.0))
        fig.tight_layout()
        fig.savefig(os.path.join(FIGS, 'blur_polarity.png'), dpi=150)
        plt.close(fig)


KCACHE = os.path.join(TUNE, 'kernels')


def _kern_one(a):
    """Estimate (and cache) the blind L0 kernel of one train sample under kernel config `cfg`."""
    from screenocr.methods import deblur as B
    sid, name, cfg = a
    f = os.path.join(KCACHE, name, sid + '.npy')
    if not os.path.exists(f):
        rec = D.load(sid, 'train')
        t = time.time()
        k = B.l0_kernel(D.oracle_rectified(rec), cfg)
        np.save(f, k)
        with open(f[:-4] + '.time', 'w') as fh:
            fh.write(str(time.time() - t))
    return sid


def _final_one(a):
    """Final non-blind step with a cached kernel: PSNR + tesseract CER on one train sample."""
    from screenocr import metrics as Mt, ocr
    from screenocr.methods import deblur as B
    sid, kname, cfg, do_ocr = a
    rec = D.load(sid, 'train')
    img = D.oracle_rectified(rec)
    kt = B.oracle_psf(rec)
    # kname 'true': diagnostic only (train split), separates final-step errors from kernel errors
    k = kt if kname == 'true' else np.load(os.path.join(KCACHE, kname, sid + '.npy'))
    t = time.time()
    out = B.l0_final_only(img, k, cfg)
    r = {'id': sid, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme'],
         'psnr': Mt.psnr(E.to_gray(out), E.to_gray(rec['ref'])), 'time': time.time() - t,
         'krad': B.kernel_radius(k), 'krad_true': B.kernel_radius(kt)}
    if do_ocr:
        r['cer'] = Mt.cer(rec['text'], ocr.tesseract(out))
    return r


def cache_kernels(name, cfg, ids, workers=3):
    from multiprocessing import Pool
    os.makedirs(os.path.join(KCACHE, name), exist_ok=True)
    with Pool(workers) as p:
        list(p.imap_unordered(_kern_one, [(s, name, cfg) for s in ids]))


def final_grid(tag, kname, cfgs, ids, ocr_on=True, workers=None):
    """Evaluate final-step configs {label: L0Cfg} with kernels cached under `kname`."""
    from multiprocessing import Pool
    rows = []
    for lab, cfg in cfgs.items():
        with Pool(workers or TUNE_WORKERS) as p:
            df = pd.DataFrame(p.map(_final_one, [(s, kname, cfg, ocr_on) for s in ids]))
        df['config'] = lab
        df['kernels'] = kname
        rows.append(df)
        print(f'{tag} {kname:12s} {lab:22s} PSNR {df.psnr.mean():.2f}' + (f' CER {df.cer.mean():.4f}' if ocr_on else '')
              + f'  {df.time.mean():.1f} s', flush=True)
    out = pd.concat(rows)
    out.to_csv(os.path.join(TUNE, f'l0_{tag}.csv'), index=False)
    return out


def tune_l0final(kname='screen'):
    """Final non-blind step of text_l0_adapted, tuned on 24 train photos with the cached blind kernels of
    the adapted kernel stage (kdomain='screen', clipped-pixel handling). Gate thresholds are then
    evaluated post hoc from the kernel radius (`gate_table`)."""
    from dataclasses import replace
    from screenocr.methods import deblur as B
    A = B.ADAPTED
    cfgs = {
        'pan_pub': B.PAN,
        'l0n_1e-2': replace(A, lam_l0=1e-2, lam_l0_pix=0.0),
        'l0n_1e-2_pix3e-3': replace(A, lam_l0=1e-2, lam_l0_pix=3e-3),
        'l0n_2e-2_pix3e-3': replace(A, lam_l0=2e-2, lam_l0_pix=3e-3),
        'tvn_1e-2': replace(A, final='tv', lam_tv=1e-2),
    }
    return final_grid(f'final2_{kname}', kname, cfgs, tune_ids(24))


def tune_l0final_round2(kname='screen', only=None):
    """Second round around the best first-round config (l0n_1e-2_pix3e-3): prior weights and domain."""
    from dataclasses import replace
    from screenocr.methods import deblur as B
    A = replace(B.ADAPTED, lam_l0=1e-2, lam_l0_pix=3e-3)
    cfgs = {
        'l0n_1e-2_pix1e-2': replace(A, lam_l0_pix=1e-2),
        'l0n_5e-3_pix3e-3': replace(A, lam_l0=5e-3),
        'l0n_1e-2_pix3e-3_srgb': replace(A, linear=False),
        'l0n_1e-2_pix3e-2': replace(A, lam_l0_pix=3e-2),
    }
    if only:
        cfgs = {k: v for k, v in cfgs.items() if k in only}
    return final_grid(f'final3_{kname}' + ('_' + '_'.join(only) if only else ''), kname, cfgs, tune_ids(24))


def tune_controls(parts=None):
    """Added after the audit (TRAIN only, the SAME 24 photos that tuned text_l0_adapted, so the controls get
    the same tuning budget):
      pantuned  control text_l0_tuned: published kernel stage + published TV/L0 final step, 3x3 grid of
                its two weights (lam_tv, lam_l0); the gate is applied post hoc (gate_table)
      nopolrt   no-polarity ablation: final intensity weight lam_pix in {0, 3e-3, 1e-2, 3e-2}
      oraclel0  final step of text_l0_adapted with the TRUE PSF: weights {3e-3, 1e-2}^2
      oraclerl  Richardson-Lucy with the TRUE PSF: iterations {10, 20, 40} x {sRGB, linear}
      cep       blind_cep_wiener balance beyond the old grid edge (0.3): {1, 3}"""
    from dataclasses import replace
    from screenocr.methods import deblur as B
    ids = tune_ids(24)
    parts = parts or ['pantuned', 'nopolrt', 'oraclel0', 'oraclerl', 'cep']
    if 'pantuned' in parts:
        cache_kernels('pan_v2', B.PAN, ids)
        cfgs = {f'pan_tv{tv:g}_l0{l0:g}': replace(B.PAN, lam_tv=tv, lam_l0=l0)
                for tv in (1e-3, 1e-2, 3e-2) for l0 in (5e-4, 2e-3, 1e-2)}
        df = final_grid('final_pantuned', 'pan_v2', cfgs, ids)
        gate_table(df).to_csv(os.path.join(TUNE, 'l0_gate_pantuned.csv'), index=False)
    if 'pantuned2' in parts:  # the first grid's optimum had lam_l0 at the grid edge (5e-4): extend downwards
        cfgs = {f'pan_tv{tv:g}_l0{l0:g}': replace(B.PAN, lam_tv=tv, lam_l0=l0)
                for tv, l0 in ((3e-3, 5e-4), (3e-3, 2e-4), (1e-2, 2e-4), (1e-2, 1e-4), (3e-3, 1e-4))}
        df = final_grid('final_pantuned2', 'pan_v2', cfgs, ids)
        gate_table(df).to_csv(os.path.join(TUNE, 'l0_gate_pantuned2.csv'), index=False)
    if 'nopolrt' in parts:
        nop = replace(B.ADAPTED, kdomain='srgb', final_polarity=False, gate=0.0)
        cache_kernels('nopol_v2', nop, ids)
        df = final_grid('final_nopolrt', 'nopol_v2', {f'nopol_pix{p:g}': replace(nop, lam_l0_pix=p)
                                                      for p in (0.0, 3e-3, 1e-2, 3e-2)}, ids)
        gate_table(df).to_csv(os.path.join(TUNE, 'l0_gate_nopolrt.csv'), index=False)
    if 'oraclel0' in parts:
        final_grid('final_oraclel0', 'true', {f'oraclel0_g{a:g}_p{b:g}': replace(B.ADAPTED, gate=0.0, lam_l0=a, lam_l0_pix=b)
                                              for a in (3e-3, 1e-2) for b in (3e-3, 1e-2)}, ids)
    if 'oraclerl' in parts:
        tune_grid('oracle_rl_ocr', M + 'oracle_rl', [{'iters': i, 'linear': lin} for lin in (False, True)
                                                     for i in (10, 20, 40)], ids, ocr_on=True)
    if 'oraclerl2' in parts:  # the best of the first grid (linear, 40 iterations) was at the grid edge
        tune_grid('oracle_rl_ocr2', M + 'oracle_rl', [{'iters': 80, 'linear': True}], ids, ocr_on=True)
    if 'cep' in parts:
        tune_grid('cep_wiener_ocr3', M + 'blind_cep_wiener', [{'balance': b} for b in (1.0, 3.0)], ids, ocr_on=True)


# ---------------------------------------------------------------- stratified held-out TRAIN check (post-audit)

VAL = os.path.join(TUNE, 'val72')
DARK = ('code_dark', 'terminal')


def _train_labels():
    rows = []
    for s in D.list_ids(STUDY, 'train'):
        j = json.load(open(os.path.join(D.ROOT, 'train', STUDY, s + '.json')))
        rows.append({'id': s, 'idx': int(s.split('_')[1]), 'kind': j['labels']['kind'],
                     'level': float(j['labels']['level']), 'theme': j['page']['theme']})
    return pd.DataFrame(rows)


def val_ids(per_cell=5, n_gauss=6):
    """Stratified held-out TRAIN subset (72 photos) used to check whether the choices made on the 24 tuning
    photos still hold: defocus and shake in 3 size bins (defocus r [1, 2.33, 3.67, 5]; shake [3, 8.33,
    13.67, 19] px) x {dark mode, light} x 5 photos, plus 6 dark + 6 light Gaussian-blur photos. Excluded:
    index % 20 == 0 (the network's validation split), the first 60 tuning ids (every earlier tuning and the
    cepstral calibration used a prefix of them) and the ids of the clipped-pixel check (tune_sat). Dark cells
    alternate code_dark / terminal; light cells cycle through the five light themes. Deterministic."""
    lab = _train_labels()
    used = set(tune_ids(60))
    th = lab.set_index('id').theme
    pool_ids = [s for s in lab.id if int(s.split('_')[1]) % 20]
    sat_ids = [s for s in pool_ids[:400] if th[s] in DARK][:16] + [s for s in pool_ids[:400] if th[s] not in DARK][:8]
    used |= set(sat_ids)
    cand = lab[lab.id.isin(pool_ids) & ~lab.id.isin(used)]
    bins = {'defocus': [1.0, 7 / 3, 11 / 3, 5.01], 'motion': [3.0, 25 / 3, 41 / 3, 19.01], 'gauss': [0.0, 9.0]}
    cells = []
    for kind, edges in bins.items():
        for b in range(len(edges) - 1):
            for dark in (True, False):
                d = cand[(cand.kind == kind) & (cand['level'] >= edges[b]) & (cand['level'] < edges[b + 1])
                         & (cand.theme.isin(DARK) == dark)]
                order = list(DARK) if dark else ['doc_light', 'web_light', 'code_light', 'sheet', 'slide']
                queues = {t: list(d[d.theme == t].id) for t in order}
                n = n_gauss if kind == 'gauss' else per_cell
                pick, i = [], 0
                while len(pick) < n and any(queues.values()):
                    q = queues[order[i % len(order)]]
                    if q:
                        pick.append(q.pop(0))
                    i += 1
                cells.append(pick)
    # interleave the cells so that a partial run is still balanced
    out = []
    for i in range(max(len(c) for c in cells)):
        out += [c[i] for c in cells if i < len(c)]
    return out


def _val_configs():
    """Final-step / method configurations compared on the held-out subset (gate applied post hoc)."""
    from dataclasses import replace
    from screenocr.methods import deblur as B
    A = replace(B.ADAPTED, gate=0.0)
    return {
        'kernels': {'ad': B.ADAPTED, 'pan': B.PAN, 'nopol': replace(B.NOPOL_RT, gate=0.0)},
        'adapted': {'ad_chosen': A, 'ad_pix3e-3': replace(A, lam_l0_pix=3e-3), 'ad_pix3e-2': replace(A, lam_l0_pix=3e-2),
                    'ad_pix0': replace(A, lam_l0_pix=0.0), 'ad_grad5e-3': replace(A, lam_l0=5e-3),
                    'ad_srgb': replace(A, linear=False), 'ad_kernel_panfinal': B.PAN},
        'pan': {'pan_pub': B.PAN, 'pan_tuned': replace(B.PAN_TUNED, gate=0.0)},
        'nopol': {'nopol_rt': replace(B.NOPOL_RT, gate=0.0)} | (
            {} if B.NOPOL_RT.lam_l0_pix == B.ADAPTED.lam_l0_pix else {'nopol_orig': replace(B.NOPOL_RT, gate=0.0, lam_l0_pix=B.ADAPTED.lam_l0_pix)}),
        'true': {'oraclel0_chosen': B.ORACLE_L0},
    }


def _val_one(sid):
    """Every configuration on one held-out train photo; cached as results/blur/tuning/val72/<id>.json."""
    from dataclasses import replace
    from screenocr import metrics as Mt, ocr
    from screenocr.methods import deblur as B
    f = os.path.join(VAL, sid + '.json')
    if os.path.exists(f):
        return json.load(open(f))
    rec = D.load(sid, 'train')
    img = D.oracle_rectified(rec)
    ref = E.to_gray(rec['ref'])
    kt = B.oracle_psf(rec)
    base = {'id': sid, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme'],
            'krad_true': B.kernel_radius(kt)}
    rows = []

    def score(name, out, **extra):
        rows.append({**base, 'config': name, 'cer': Mt.cer(rec['text'], ocr.tesseract(out)),
                     'psnr': Mt.psnr(E.to_gray(out), ref), **extra})
        return out

    score('none', img, conf=B.ocr_confidence(img))
    score('unsharp_a0.3', B.unsharp(img))
    score('unsharp_a0.8', B.unsharp(img, amount=0.8))
    cf = _val_configs()
    ks = {}
    for kn, kc in cf['kernels'].items():
        ks[kn] = B.l0_kernel(img, kc)
    if rec['page']['theme'] in DARK:  # clipped-pixel handling on/off (failure mode on code_dark test pages)
        ks['ad_nosat'] = B.l0_kernel(img, replace(B.ADAPTED, sat=False))
        score('ad_nosat_chosen', B.l0_final_only(img, ks['ad_nosat'], replace(B.ADAPTED, gate=0.0)),
              krad=B.kernel_radius(ks['ad_nosat']), ncc=B.kernel_ncc(ks['ad_nosat'], kt))
    else:  # future-work kernel domains for light pages (not used by any evaluated method)
        for v in ('screen_sym', 'screen_symn'):
            ks['ad_' + v] = B.l0_kernel(img, replace(B.ADAPTED, kdomain=v))
    kinfo = {kn: {'krad': B.kernel_radius(k), 'ncc': B.kernel_ncc(k, kt)} for kn, k in ks.items()}
    for fam, kn in (('adapted', 'ad'), ('pan', 'pan'), ('nopol', 'nopol')):
        for name, c in cf[fam].items():
            out = score(name, B.l0_final_only(img, ks[kn], c), **{'k' + kk: vv for kk, vv in kinfo[kn].items()})
            if name == 'ad_chosen':
                rows[-1]['conf'] = B.ocr_confidence(out)
    for name, c in cf['true'].items():
        score(name, B.l0_final_only(img, kt, c))
    for nsr in (3e-2, 0.1, 0.3):
        score(f'oracle_wiener_nsr{nsr:g}', B.oracle_wiener(img, rec, nsr=nsr))
    for it in sorted({20, B.ORACLE_RL_ITERS}):
        score(f'oracle_rl_it{it}', B.oracle_rl(img, rec, iters=it))
    for bal in sorted({0.3, B.CEP_BALANCE}):
        score(f'cep_wiener_bal{bal:g}', B.blind_cep_wiener(img, balance=bal))
    score('cep_rl', B.blind_cep_rl(img))
    res = {'rows': rows, 'kernels': {**base, **{f'{kn}_{kk}': vv for kn, d in kinfo.items() for kk, vv in d.items()}}}
    os.makedirs(VAL, exist_ok=True)
    json.dump(res, open(f + '.tmp', 'w'))
    os.replace(f + '.tmp', f)
    return res


def run_val(n=None, workers=3):
    """Run (resumable) and summarise the held-out train check -> tuning/val72.csv, val72_kernels.csv."""
    from multiprocessing import Pool
    ids = val_ids()[:n] if n else val_ids()
    with Pool(workers) as p:
        res = list(p.imap_unordered(_val_one, ids))
    rows = pd.DataFrame([r for x in res for r in x['rows']])
    kern = pd.DataFrame([x['kernels'] for x in res])
    rows.to_csv(os.path.join(TUNE, 'val72.csv'), index=False)
    kern.to_csv(os.path.join(TUNE, 'val72_kernels.csv'), index=False)
    print(val_summary(rows, kern))


def val_summary(rows, kern, gate=2.5):
    """Tables of the held-out check: CER per config (ungated and with the mild-blur gate, which keeps the input
    when the blind kernel radius is < gate), split by polarity; the OCR-confidence fallback derived post hoc."""
    from screenocr.methods import deblur as B
    rows = rows.copy()
    rows['dark'] = rows.theme.isin(DARK)
    none = rows[rows.config == 'none'].set_index('id')
    kr = kern.set_index('id')
    gated_cfg = {c: 'ad_krad' for c in rows.config.unique() if c.startswith('ad_') and not c.startswith('ad_nosat')}
    gated_cfg |= {'pan_tuned': 'pan_krad', 'nopol_rt': 'nopol_krad', 'nopol_orig': 'nopol_krad'}
    out = []
    for c, d in rows.groupby('config'):
        d = d.set_index('id')
        r = {'config': c, 'n': len(d), 'cer': d.cer.mean(), 'cer_dark': d[d.dark].cer.mean(), 'cer_light': d[~d.dark].cer.mean(),
             'psnr': d.psnr.mean()}
        if c in gated_cfg:
            keep = kr.loc[d.index, gated_cfg[c]] < gate
            g = np.where(keep, none.loc[d.index, 'cer'], d.cer)
            r |= {'cer_gated': g.mean(), 'cer_gated_dark': g[d.dark.values].mean(), 'cer_gated_light': g[~d.dark.values].mean(),
                  'gated': int(keep.sum())}
            if c == 'ad_chosen':  # OCR-confidence fallback (text_l0_adapted_ocrsel), derived post hoc
                sel = np.where(keep | (none.loc[d.index, 'conf'] > d.conf), none.loc[d.index, 'cer'], d.cer)
                out.append({'config': 'ad_chosen_ocrsel', 'n': len(d), 'cer_gated': sel.mean(),
                            'cer_gated_dark': sel[d.dark.values].mean(), 'cer_gated_light': sel[~d.dark.values].mean()})
        out.append(r)
    t = pd.DataFrame(out).set_index('config').sort_index()
    kt = kern.assign(dark=kern.theme.isin(DARK)).groupby('dark')[[c for c in kern.columns if c.endswith('_ncc')]].mean().T
    kt_cd = kern[kern.theme == 'code_dark'][[c for c in kern.columns if c.endswith('_ncc')]].agg(['mean', 'min']).T
    return (f'n photos {rows.id.nunique()} ({rows.groupby("id").dark.first().sum()} dark)\n' + t.round(4).to_string() +
            '\n\nkernel NCC by polarity\n' + kt.round(3).to_string() + '\n\ncode_dark kernel NCC\n' + kt_cd.round(3).to_string())


# ---------------------------------------------------------------- gain-compensated PSNR / SSIM on the test set (post-audit)

GAIN_METHODS = ['none', 'unsharp', 'blind_cep_wiener', 'blind_cep_rl', 'text_l0', 'text_l0_tuned', 'text_l0_adapted',
                'text_l0_adapted_nopol', 'text_l0_adapted_nopol_rt', 'oracle_wiener', 'oracle_rl', 'oracle_l0']


def affine_fit_scores(out_gray, ref_gray):
    """PSNR / SSIM after the best affine intensity map a*out + b -> ref (least squares, clipped to [0, 255]).
    Removes a global exposure / black-level difference between the output and the reference: the blurred
    dark-mode photos are exposed brighter than their (unblurred) references by the simulated auto exposure."""
    from screenocr import metrics as Mt
    x = out_gray.astype(np.float64).ravel()
    r = ref_gray.astype(np.float64).ravel()
    A = np.c_[x, np.ones_like(x)]
    a, b = np.linalg.lstsq(A, r, rcond=None)[0]
    y = np.clip(a * out_gray.astype(np.float64) + b + 0.5, 0, 255).astype(np.uint8)
    return {'psnr_aff': Mt.psnr(y, ref_gray), 'ssim_aff': Mt.ssim(y, ref_gray), 'gain_a': float(a), 'gain_b': float(b)}


def _gain_one(a):
    from screenocr import metrics as Mt
    sid, methods = a
    rec = D.load(sid)
    inp = D.oracle_rectified(rec)
    ref = E.to_gray(rec['ref'])
    rows = []
    for m in methods:
        out = inp if m == 'none' else E.resolve(METHODS[m][0])(inp, rec)
        g = E.to_gray(out)
        rows.append({'id': sid, 'method': m, 'psnr': Mt.psnr(g, ref), **affine_fit_scores(g, ref)})
    return rows


def run_gain(methods=None, workers=3):
    """Gain-compensated PSNR / SSIM of every method's test output -> analysis/gain_psnr.csv (resumable per
    method). text_l0_adapted_ocrsel is derived from the none / text_l0_adapted rows (its output is one of
    the two; which one is identified from the exact raw PSNR in its CSV)."""
    from multiprocessing import Pool
    out = os.path.join(ANA, 'gain_psnr.csv')
    done = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame(columns=['id', 'method'])
    methods = [m for m in (methods or GAIN_METHODS) if m not in set(done.method)]
    if methods:
        ids = D.list_ids(STUDY)
        with Pool(workers) as p:
            rows = [r for x in p.imap_unordered(_gain_one, [(s, methods) for s in ids]) for r in x] if workers > 1 else \
                [r for s in ids for r in _gain_one((s, methods))]
        cur = pd.read_csv(out) if os.path.exists(out) else pd.DataFrame(columns=['id', 'method'])
        done = pd.concat([cur, pd.DataFrame(rows)], ignore_index=True).drop_duplicates(['id', 'method'], keep='last')
        done.to_csv(out, index=False)
    return done


def gain_rows():
    """analysis/gain_psnr.csv plus the derived text_l0_adapted_ocrsel rows (its output is either the
    input or the text_l0_adapted output; which one is identified from the exact raw PSNR in its CSV)."""
    g = pd.read_csv(os.path.join(ANA, 'gain_psnr.csv'))
    if {'none', 'text_l0_adapted'} <= set(g.method) and os.path.exists(os.path.join(RES, 'text_l0_adapted_ocrsel.csv')):
        sel = pd.read_csv(os.path.join(RES, 'text_l0_adapted_ocrsel.csv')).set_index('id').psnr
        gn, ga = g[g.method == 'none'].set_index('id'), g[g.method == 'text_l0_adapted'].set_index('id')
        pick = [gn.loc[i] if abs(sel[i] - gn.loc[i, 'psnr']) < 1e-6 else ga.loc[i] for i in gn.index]
        g = pd.concat([g, pd.DataFrame(pick).reset_index().rename(columns={'index': 'id'}).assign(method='text_l0_adapted_ocrsel')],
                      ignore_index=True)
    return g


def gain_table():
    """Raw vs gain-compensated PSNR / SSIM per method and polarity (ocrsel derived)."""
    g = gain_rows()
    th = pd.read_csv(os.path.join(RES, 'none.csv')).set_index('id')
    g['dark'] = g.id.map(th.theme).isin(DARK)
    g['blurred'] = g.id.map(th.lab_kind) != 'none'
    rows = []
    for m, d in g.groupby('method'):
        rows.append({'method': m, 'PSNR': d.psnr.mean(), 'PSNR-aff': d.psnr_aff.mean(), 'SSIM-aff': d.ssim_aff.mean(),
                     'PSNR light': d[~d.dark].psnr.mean(), 'PSNR dark': d[d.dark].psnr.mean(),
                     'PSNR-aff light': d[~d.dark].psnr_aff.mean(), 'PSNR-aff dark': d[d.dark].psnr_aff.mean(),
                     'n': len(d)})
    t = pd.DataFrame(rows).set_index('method')
    return t.reindex([m for m in ORDER if m in t.index])


def _sat_one(a):
    from dataclasses import replace
    from screenocr.methods import deblur as B
    sid = a
    rec = D.load(sid, 'train')
    img = D.oracle_rectified(rec)
    kt = B.oracle_psf(rec)
    r = {'id': sid, 'theme': rec['page']['theme'], 'kind': rec['labels']['kind'], 'level': rec['labels']['level'],
         'clipped': float(B.clipped_mask(img)[0].mean())}
    for lab, cfg in (('sat', B.ADAPTED), ('nosat', replace(B.ADAPTED, sat=False))):
        k = B.l0_kernel(img, cfg)
        r[lab + '_ncc'], r[lab + '_krad'] = B.kernel_ncc(k, kt), B.kernel_radius(k)
    return r


def tune_sat(n_dark=16, n_light=8):
    """Kernel accuracy of the adapted kernel stage with / without the clipped-pixel handling on train
    photos (dark-mode themes, where bright text clips, and light themes)."""
    from multiprocessing import Pool
    ids = [s for s in D.list_ids(STUDY, 'train') if int(s.split('_')[1]) % 20]
    th = {s: json.load(open(os.path.join(D.ROOT, 'train', STUDY, s + '.json')))['page']['theme'] for s in ids[:400]}
    dark = [s for s in th if th[s] in ('code_dark', 'terminal')][:n_dark]
    light = [s for s in th if th[s] not in ('code_dark', 'terminal')][:n_light]
    with Pool(TUNE_WORKERS) as p:
        df = pd.DataFrame(p.map(_sat_one, dark + light))
    df.to_csv(os.path.join(TUNE, 'kernel_sat.csv'), index=False)
    df['dark'] = df.theme.isin(['code_dark', 'terminal'])
    print(df.groupby('dark')[['clipped', 'sat_ncc', 'nosat_ncc', 'sat_krad', 'nosat_krad']].agg(['mean', 'median']).round(3).T)
    return df


def gate_table(df, none_csv=os.path.join(TUNE, 'none_tune24.csv'), gates=(0, 1.5, 2.0, 2.5, 3.0, 3.5)):
    """Mean CER/PSNR of each config if inputs whose estimated kernel radius is below `gate` are kept."""
    base = pd.read_csv(none_csv).set_index('id')
    rows = []
    for lab, d in df.groupby('config'):
        d = d.set_index('id')
        for g in gates:
            keep = d.krad < g
            cer = np.where(keep, base.loc[d.index, 'cer'], d.cer)
            ps = np.where(keep, base.loc[d.index, 'psnr'], d.psnr)
            rows.append({'config': lab, 'gate': g, 'kept': int(keep.sum()), 'cer': float(cer.mean()), 'psnr': float(ps.mean())})
    return pd.DataFrame(rows)


KLOG = os.path.join(RES, 'kernels')  # blind kernels logged during evaluation (keyed by image hash)


def _ncc(k, kt):
    from screenocr.methods.deblur import kernel_ncc
    return kernel_ncc(k, kt)


def _kstat_one(sid):
    """Kernel accuracy of the logged blind kernels of one test photo. For dark-mode photos the adapted kernel
    stage is also re-run with the clipped-pixel handling switched off (post-hoc failure analysis only)."""
    from dataclasses import replace
    from screenocr.methods import deblur as B
    rec = D.load(sid)
    img = D.oracle_rectified(rec)
    key = B.image_key(img)
    kt = B.oracle_psf(rec)
    r = {'id': sid, 'kind': rec['labels']['kind'], 'level': rec['labels']['level'], 'theme': rec['page']['theme'],
         'krad_true': B.kernel_radius(kt), 'cep_kind': B.blind_cep_psf(img, return_info=True)[1]['kind']}
    for name in ('blind_cep', 'text_l0', 'text_l0_adapted', 'text_l0_adapted_nopol'):
        f = os.path.join(KLOG, name, key + '.npy')
        if os.path.exists(f):
            k = np.load(f)
            r[name + '_ncc'] = _ncc(k, kt)
            r[name + '_krad'] = B.kernel_radius(k)
    if rec['page']['theme'] in DARK:
        k = B.l0_kernel(img, replace(B.ADAPTED, sat=False))
        r['adapted_nosat_ncc'], r['adapted_nosat_krad'] = _ncc(k, kt), B.kernel_radius(k)
        r['clipped'] = float(B.clipped_mask(img)[0].mean())
    return r


def kernel_stats(workers=3):
    """Accuracy of the logged blind kernels vs the true (rectified-space) PSF on the test set."""
    from multiprocessing import Pool
    from screenocr.methods import deblur as B
    with Pool(workers) as p:
        rows = p.map(_kstat_one, D.list_ids(STUDY))
    df = pd.DataFrame(rows)
    if 'text_l0_adapted_krad' in df:  # inputs the mild-blur gate of text_l0_adapted returned unchanged
        df['adapted_gated'] = df.text_l0_adapted_krad < B.ADAPTED.gate
    df.to_csv(os.path.join(ANA, 'kernel_accuracy.csv'), index=False)
    return df


def _pick(df_none, kind, level, themes):
    d = df_none[(df_none.lab_kind == kind) & (df_none.lab_level == level) & df_none.theme.isin(themes)]
    return d.id.iloc[0] if len(d) else df_none[(df_none.lab_kind == kind) & (df_none.lab_level == level)].id.iloc[0]


def _worst(df, method, kind, level):
    """Photo of a kind/level where `method` increases the CER most vs none (failure illustration)."""
    p = df[(df.lab_kind == kind) & (df.lab_level == level)].pivot_table(index='id', columns='method', values='tesseract_cer')
    return (p[method] - p['none']).idxmax()


def qual_figure(df):
    """Input / method outputs / clean reference crops for three representative test photos."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from screenocr.methods import deblur as B
    base = df[df.method == 'none']
    picks = [_pick(base, 'defocus', 4.5, ['doc_light', 'web_light']), _pick(base, 'motion', 17, ['code_dark', 'terminal']),
             _pick(base, 'motion', 13, ['code_light', 'sheet', 'doc_light']),
             _worst(df, 'text_l0_adapted', 'motion', 5)]  # last row: failure mode of the adapted method on mild blur
    meths = [m for m in ('none', 'blind_cep_rl', 'text_l0', 'text_l0_tuned', 'text_l0_adapted', 'ai_deblur', 'oracle_l0')
             if m in set(df.method)]
    cer = df.set_index(['method', 'id']).tesseract_cer
    fig, axs = plt.subplots(len(picks), len(meths) + 1, figsize=(2.6 * (len(meths) + 1), 1.55 * len(picks) + 0.4))
    for i, sid in enumerate(picks):
        rec = D.load(sid)
        inp = D.oracle_rectified(rec)
        y0, x0, _ = B.select_crop(B._gray(rec['ref']), 512)
        sl = (slice(y0 + 60, y0 + 60 + 150), slice(x0, x0 + 380))
        for j, m in enumerate(meths + ['ref']):
            if m == 'ref':
                im, t = rec['ref'], 'clean capture'
            else:
                im = inp if m == 'none' else E.resolve(METHODS[m][0])(inp, rec)
                t = f'{m}\nCER {cer.get((m, sid), float("nan")):.2f}'
            ax = axs[i, j]
            ax.imshow(im[sl], cmap='gray' if im.ndim == 2 else None, interpolation='nearest')
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title(t, fontsize=7)
        lab = rec['labels']
        axs[i, 0].set_ylabel(f"{lab['kind']} {lab['level']:g}\n{rec['page']['theme']}", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'blur_qualitative.png'), dpi=170)
    plt.close(fig)


def kernel_figure(df):
    """True vs estimated kernels for one test photo of every blur kind / size."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from screenocr.methods import deblur as B
    base = df[df.method == 'none']
    picks = [_pick(base, k, v, ['doc_light', 'code_light', 'web_light', 'sheet', 'code_dark', 'terminal', 'slide'])
             for k, v in GROUPS[1:]]
    rows = [('true PSF', None), ('cepstral', 'blind_cep'), ('text_l0', 'text_l0'), ('text_l0_adapted', 'text_l0_adapted')]
    fig, axs = plt.subplots(len(rows), len(picks), figsize=(1.5 * len(picks), 1.6 * len(rows) + 0.3))
    for j, sid in enumerate(picks):
        rec = D.load(sid)
        key = B.image_key(D.oracle_rectified(rec))
        kt = B.oracle_psf(rec)
        for i, (lab, name) in enumerate(rows):
            ax = axs[i, j]
            k = kt if name is None else (np.load(os.path.join(KLOG, name, key + '.npy'))
                                         if os.path.exists(os.path.join(KLOG, name, key + '.npy')) else None)
            if k is not None:
                n = 31
                o = np.zeros((n, n))
                a = min(k.shape[0], n)
                s0, s1 = (n - a) // 2, (k.shape[0] - a) // 2
                o[s0:s0 + a, s0:s0 + a] = k[s1:s1 + a, s1:s1 + a]
                ax.imshow(o / o.max(), cmap='magma', interpolation='nearest')
                if name is not None:
                    ax.set_xlabel(f'NCC {_ncc(k, kt):.2f}', fontsize=7)
            ax.set_xticks([])
            ax.set_yticks([])
            if j == 0:
                ax.set_ylabel(lab, fontsize=8)
            if i == 0:
                ax.set_title(f"{rec['labels']['kind']} {rec['labels']['level']:g}\n{rec['page']['theme']}", fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, 'blur_kernels.png'), dpi=170)
    plt.close(fig)

def _opts(args):
    """Split '--workers N' / '--mps' options from positional names. --mps runs ai_deblur on the GPU in a
    single process (workers=1; the shared-machine rule allows one MPS process per member)."""
    names, workers, k = [], 3, 0
    while k < len(args):
        if args[k] == '--workers':
            workers = int(args[k + 1])
            k += 2
            continue
        if args[k] == '--mps':
            os.environ['DEBLUR_DEVICE'] = 'mps'
            workers = 1
        else:
            names.append(args[k])
        k += 1
    return names, workers


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'report'
    args, nw = _opts(sys.argv[2:])
    if cmd == 'eval':
        evaluate(args or ORDER, workers=nw)
    elif cmd == 'tune':
        tune(args[0] if args else 'all', args)
    elif cmd == 'easy':
        easy(args or ['none', 'text_l0_adapted', 'text_l0_adapted_ocrsel', 'ai_deblur', 'oracle_wiener'], workers=nw)
    elif cmd == 'smartdoc':
        run_smartdoc(args or None, workers=nw)
    elif cmd == 'report':
        report()
    elif cmd == 'val':  # stratified held-out TRAIN check of the frozen choices (post-audit)
        run_val(int(args[0]) if args else None, workers=nw)
    elif cmd == 'gain':  # gain-compensated PSNR / SSIM of the test outputs (ai_deblur: add --mps, single process)
        print(run_gain(args or None, workers=nw).groupby('method')[['psnr', 'psnr_aff', 'ssim_aff']].mean().round(3).to_string())
    elif cmd == 'figs':  # slower figures that re-run methods / read the logged blind kernels
        res = load_results()
        ks = kernel_stats()
        print(ks.groupby(['kind', 'level']).mean(numeric_only=True).round(3).to_string())
        kernel_figure(res)
        qual_figure(res)
    else:
        raise SystemExit(__doc__)

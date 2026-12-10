"""Combined pipelines (all members, docs/STATUS.md task 2): find the screen and rectify (A), remove
reflections and uneven light (C), deblur (B), then Tesseract.

    python experiments/run_pipeline.py real data/ours/*.HEIC [--screen mbp] [--page capture_kit/pages/mbp/P1.json]
    python experiments/run_pipeline.py combo --split dev|test
    python experiments/run_pipeline.py summary      # capture-set tables + paired tests (results/real/NOTES.md)

Real photos: the page (GT text and shape) is identified as in experiments/eval_photo.py, or given with
--page; the photo is resized to 2400 px on the long side (the simulator's camera scale) and rectified
to 1920 px with the page's aspect ratio, as eval_photo.py does. Writes results/real/pipeline.csv (one row
per photo x pipeline; rows of the same photo and pipeline are replaced) and the final images to
scratch/pipeline/<photo stem>/<pipeline>.jpg.

Pipelines (methods as on the slides: 1 = original classical, "ours" = modified for screens, 2 = learned):
  none              the raw photo
  A1 / ours_A / A2  geometry only: contour+homography / our line-based detector / corner CNN
  classical         A1 -> C1 background division -> B1 Pan L0 (the published methods)
  ours              our A -> our C (screen_adapted_full) -> our B (text_l0_adapted)
  learned           A2 corner CNN -> C2 U-Net (ai_deglare_v1) -> B2 NAFNet (ai_deblur)
  ours_noC          ours without the reflection step   (contribution of C inside the pipeline)
  ours_noB          ours without the deblurring step   (contribution of B inside the pipeline)
  ours_BthenC       ours with deblurring before the reflection step (order ablation)
  ours_Cre          ours with C's re-exposed output handed to B (hand-off variant, see below)
  A_C1 / A_C2       our A, then only background division / only the U-Net (one artifact at a time;
  A_B1 / A_B2       our A, then only Pan L0 / only NAFNet          ours_noB / ours_noC are "ours")
  ours_CB2 / ours_CreB2 / ours_B2thenC   † post hoc (Dec 6): our A and our C with NAFNet as the deblurring
                    step, in the three hand-offs of ours / ours_Cre / ours_BthenC. Added after the blur and
                    real-photo TEST results showed NAFNet at least as good as our L0 method; the variant
                    reported is the one with the lowest mean CER on the combo DEV set.
All other methods are the protocol-clean ones of docs/STATUS.md.

    python experiments/run_pipeline.py combo --split dev --only ours_CB2 ours_CreB2 ours_B2thenC
--only runs just those pipelines (no gt_corners / clean references) and merges the rows into the split's
CSV, replacing rows of the same photo and pipeline.
"""
import argparse
import re
import os
import sys
import time

import cv2
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'experiments'))
import eval_photo as EP  # noqa: E402
from screenocr import metrics as M, ocr  # noqa: E402
from screenocr import simulate as S  # noqa: E402
from screenocr.methods import deblur as B, illumination as G, perspective as P  # noqa: E402

PIPELINES = {
    'none': None,
    'A1': ('baseline_contour', []),
    'ours_A': ('screen_adapted', []),
    'A2': ('ai_cornernet', []),
    'classical': ('baseline_contour', [('C1', G.bg_divide), ('B1', B.text_l0)]),
    'ours': ('screen_adapted', [('C', G.screen_adapted_full), ('B', B.text_l0_adapted)]),
    'learned': ('ai_cornernet', [('C2', G.ai_deglare_v1), ('B2', B.ai_deblur)]),
    'ours_noC': ('screen_adapted', [('B', B.text_l0_adapted)]),
    'ours_noB': ('screen_adapted', [('C', G.screen_adapted_full)]),
    'ours_BthenC': ('screen_adapted', [('B', B.text_l0_adapted), ('C', G.screen_adapted_full)]),
    # hand-off variant: C's re-exposed (photo-like) output before B. screen_adapted_full stretches the
    # page white to 255, which B's clipped-pixel handling then ignores (wrong kernel, doubled strokes on
    # the Oct 31 photos); the choice between ours / ours_BthenC / ours_Cre is made on the combo DEV set.
    'ours_Cre': ('screen_adapted', [('Cre', G.screen_adapted), ('B', B.text_l0_adapted)]),
    # one artifact at a time on real photos: our A fixed, then a single C or B method (C = ours_noB, B = ours_noC)
    'A_C1': ('screen_adapted', [('C1', G.bg_divide)]),
    'A_C2': ('screen_adapted', [('C2', G.ai_deglare_v1)]),
    'A_B1': ('screen_adapted', [('B1', B.text_l0)]),
    'A_B2': ('screen_adapted', [('B2', B.ai_deblur)]),
    # † post hoc (see the docstring): NAFNet as the deblurring step after our A and our C
    'ours_CB2': ('screen_adapted', [('C', G.screen_adapted_full), ('B2', B.ai_deblur)]),
    'ours_CreB2': ('screen_adapted', [('Cre', G.screen_adapted), ('B2', B.ai_deblur)]),
    'ours_B2thenC': ('screen_adapted', [('B2', B.ai_deblur), ('C', G.screen_adapted_full)]),
}
OUT_CSV = os.path.join(ROOT, 'results', 'real', 'pipeline.csv')
WORK = os.path.join(ROOT, 'scratch', 'pipeline')


def rgb(img):
    return img if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)


def run_photo(path, page_json, only=None):
    page = EP.json.load(open(page_json))
    gt, (pw, ph) = page['text'], page['res']
    cam, _ = EP.to_camera_scale(EP.load_photo(path))
    stem = os.path.splitext(os.path.basename(path))[0]
    wd = os.path.join(WORK, stem)
    os.makedirs(wd, exist_ok=True)
    rect_cache, step_cache, rows = {}, {}, []
    print(f'{path}: page {page["screen"]}/{page["page_id"]} ({page["theme"]}, {page.get("polarity", "?")})', flush=True)
    for name, spec in PIPELINES.items():
        if only and name not in only:
            continue
        t0 = time.time()
        if spec is None:
            img = cam
        else:
            det, steps = spec
            if det not in rect_cache:  # one detection per detector, shared by its pipelines
                d = getattr(P, det)(cam)
                rect_cache[det] = S.rectify(cam, np.asarray(d['corners'], np.float64), 1920, aspect=pw / ph)
            img, key = rect_cache[det], (det,)
            for label, fn in steps:  # reuse identical prefixes (e.g. ours and ours_noB share A -> C)
                key = key + (label,)
                if key not in step_cache:
                    step_cache[key] = rgb(fn(img, None))
                img = step_cache[key]
        dt = time.time() - t0
        s = M.text_scores(gt, ocr.tesseract(img))
        rows.append({'photo': os.path.relpath(os.path.abspath(path), ROOT), 'member': os.path.basename(os.path.dirname(os.path.abspath(path))),
                     'page': os.path.relpath(page_json, ROOT),
                     'theme': page['theme'], 'polarity': page.get('polarity'), 'pipeline': name,
                     'cer': s['cer'], 'wer': s['wer'], 'wf1': s['wf1'], 'time': dt})
        cv2.imwrite(os.path.join(wd, name + '.jpg'), rgb(img)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f'  {name:12s} CER {s["cer"]:.3f}  wF1 {s["wf1"]:.3f}  ({dt:.1f}s)', flush=True)
    return rows


def _run_photo_job(job):
    import torch
    torch.set_num_threads(2)
    path, page_json, only = job
    try:
        return run_photo(path, page_json, only)
    except Exception as e:  # report and keep going
        print(f'{path}: failed ({e!r})', flush=True)
        return [{'photo': os.path.relpath(os.path.abspath(path), ROOT), 'page': os.path.relpath(page_json, ROOT),
                 'pipeline': 'none', 'error': repr(e)}]


def run_combo_one(args):
    """All pipelines on one simulated combo photo (blind: detector corners and detector aspect, as
    evalkit.rectify_from), plus two references: the photo rectified with the true corners
    (`gt_corners`) and the clean capture (`clean`, oracle_ref)."""
    sid, split, only = args
    import torch
    torch.set_num_threads(2)
    from screenocr import datasets as D, evalkit as E
    rec = D.load(sid, split)
    cam, gt = rec['photo'], rec['text']
    rect_cache, step_cache, rows = {}, {}, []
    base = {'id': sid, 'split': split, **{f'lab_{k}': v for k, v in rec['labels'].items()},
            'theme': rec['page']['theme'], 'angle': rec['meta'].get('theta_deg')}

    def add(name, img, dt):
        s = M.text_scores(gt, ocr.tesseract(img))
        rows.append(base | {'pipeline': name, 'cer': s['cer'], 'wer': s['wer'], 'wf1': s['wf1'], 'time': dt})

    for name, spec in PIPELINES.items():
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            if spec is None:
                img = cam
            else:
                det, steps = spec
                if det not in rect_cache:
                    rect_cache[det] = E.rectify_from(cam, getattr(P, det)(cam))
                img, key = rect_cache[det], (det,)
                for label, fn in steps:
                    key = key + (label,)
                    if key not in step_cache:
                        step_cache[key] = rgb(fn(img, None))
                    img = step_cache[key]
        except Exception as e:  # report and keep going, as evalkit does
            rows.append(base | {'pipeline': name, 'error': repr(e)})
            continue
        add(name, img, time.time() - t0)
    if not only:
        add('gt_corners', D.oracle_rectified(rec), 0.0)
        add('clean', rec['ref'] if 'ref' in rec else D.load(sid, split)['ref'], 0.0)
    return rows


UNREADABLE_CER = 0.9  # a photo is "unreadable" if every pipeline (the raw photo included) has CER >= this
SUMMARY_PAIRS = [('none', 'ours_A'), ('A1', 'ours_A'), ('A2', 'ours_A'), ('none', 'A2'),
                 ('ours_A', 'A_C1'), ('ours_A', 'ours_noB'), ('ours_A', 'A_C2'), ('A_C1', 'ours_noB'), ('A_C2', 'ours_noB'),
                 ('ours_A', 'A_B1'), ('ours_A', 'ours_noC'), ('ours_A', 'A_B2'), ('A_B1', 'ours_noC'), ('A_B2', 'ours_noC'),
                 ('classical', 'ours_noB'), ('learned', 'ours_noB'), ('none', 'ours_noB'),
                 ('ours_noB', 'ours_Cre'), ('ours_noB', 'ours'), ('ours_noB', 'ours_BthenC'), ('classical', 'learned'),
                 ('ours_noB', 'ours_CB2'), ('ours_Cre', 'ours_CB2')]  # last two: † post hoc
# the same tests on subsets of the readable evaluation-page photos: (label, column, value, pairs)
SUBSET_PAIRS = [('dark pages', 'polarity', 'dark', [('A_C1', 'ours_noB'), ('A_C2', 'ours_noB'), ('ours_A', 'A_C1'),
                                                    ('ours_A', 'ours_noC'), ('ours_A', 'A_B2')]),
                ('light pages', 'polarity', 'light', [('A_C1', 'ours_noB'), ('ours_A', 'A_C1')]),
                ('light pages, no sheet', 'light_nosheet', True, [('A_C1', 'ours_noB')]),
                ("Yibo's photos", 'member', 'Yibo', [('ours_A', 'ours_noC'), ('ours_A', 'A_B2'), ('A_B1', 'ours_noC')])]


def summary(csv=OUT_CSV):
    """Markdown tables for the capture-set photos (data/real/<member>/, pages P01-P30) of results/real/pipeline.csv:
    all photos, and the readable ones (some pipeline reaches CER < UNREADABLE_CER); per member and page polarity;
    paired Wilcoxon tests on the readable evaluation-page photos."""
    from scipy.stats import wilcoxon
    df = pd.read_csv(csv)
    df = df[df['photo'].str.startswith('data/real/') & df['page'].str.contains(r'/P\d\d\.json$')].copy()
    if 'error' in df:
        bad = df[df['error'].notna()]
        if len(bad):
            print(f'failed photos (left out): {sorted(bad["photo"].unique())}\n')
        df = df[df['error'].isna()]
    df['pid'] = df['page'].str.extract(r'(P\d\d)\.json$')[0]
    df['subset'] = (df['pid'].str[1:].astype(int) <= 6).map({True: 'tuning', False: 'evaluation'})
    best = df.groupby('photo')['cer'].min()
    readable = set(best[best < UNREADABLE_CER].index)
    df['readable'] = df['photo'].isin(readable)
    order = [p for p in PIPELINES if p in set(df['pipeline'])]
    photos = df.drop_duplicates('photo')
    print('photos:', photos.groupby(['member', 'subset']).size().to_dict(), '| readable:',
          photos[photos['readable']].groupby(['member', 'subset']).size().to_dict())
    print('unreadable:', ', '.join(sorted(p[len('data/real/'):] for p in set(photos['photo']) - readable)) or 'none', '\n')

    def table(d, title):
        cols = {'all': d}
        for m in sorted(d['member'].unique()):
            cols[m] = d[d['member'] == m]
        for pol in ('dark', 'light'):
            cols[pol] = d[d['polarity'] == pol]
        n = {k: v['photo'].nunique() for k, v in cols.items()}
        print(f'### {title}\n')
        print('| pipeline | ' + ' | '.join(f'CER {k} (n={n[k]})' for k in cols) + ' | median CER | wF1 |')
        print('|---' * (len(cols) + 3) + '|')
        for p in order:
            r = d[d['pipeline'] == p]
            print(f'| {p} | ' + ' | '.join(f'{v[v["pipeline"] == p]["cer"].mean():.3f}' for v in cols.values())
                  + f' | {r["cer"].median():.3f} | {r["wf1"].mean():.3f} |')
        print()

    ev = df[df['subset'] == 'evaluation']
    table(ev, 'Evaluation pages (P07-P30), all photos')
    table(ev[ev['readable']], f'Evaluation pages, readable photos (some pipeline CER < {UNREADABLE_CER})')
    table(df[df['readable']], 'All pages (tuning P01-P06 included), readable photos')
    rd = ev[ev['readable']].assign(light_nosheet=lambda x: (x['polarity'] == 'light') & (x['theme'] != 'sheet'))

    def tests(sel, pairs):
        d = sel.pivot_table(index='photo', columns='pipeline', values='cer')
        for a, b in pairs:
            if a not in d or b not in d:
                continue
            x = (d[b] - d[a]).dropna()
            nz = x[x.abs() > 1e-9]
            p = wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan')
            print(f'| {a} | {b} | {len(x)} | {d[a].mean():.3f} | {d[b].mean():.3f} | {x.mean():+.3f} | '
                  f'{(x < -1e-9).sum()} / {(x.abs() <= 1e-9).sum()} / {(x > 1e-9).sum()} | {p:.2g} |')

    head = '| a | b | n | mean a | mean b | mean diff | b better / tie / worse | Wilcoxon p |\n|---|---|---|---|---|---|---|---|'
    print('### Paired tests, readable evaluation-page photos (CER; diff = b - a, negative = b better)\n')
    print(head)
    tests(rd, SUMMARY_PAIRS)
    for label, col, val, pairs in SUBSET_PAIRS:
        print(f'\n### Paired tests, {label} (readable evaluation-page photos, uncorrected p)\n')
        print(head)
        tests(rd[rd[col] == val], pairs)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('summary', help='tables and paired tests for the capture-set photos in results/real/pipeline.csv')
    r = sub.add_parser('real')
    r.add_argument('photos', nargs='+')
    r.add_argument('--page', help='page json; default: identify the page as eval_photo.py does')
    r.add_argument('--screen', help='only consider the pages of this screen shape; with it, a page id in the '
                                    'file name (P15_2.HEIC, p18_01.jpg) is used instead of identifying the page')
    r.add_argument('--workers', type=int, default=1)
    r.add_argument('--only', nargs='+', choices=list(PIPELINES), help='run only these pipelines (other rows are kept)')
    c = sub.add_parser('combo')
    c.add_argument('--split', default='test', choices=['test', 'dev'])
    c.add_argument('--n', type=int, help='only the first N photos (a quick check; writes a __n<N> file)')
    c.add_argument('--workers', type=int, default=3)
    c.add_argument('--only', nargs='+', choices=list(PIPELINES), help='run only these pipelines and merge the rows into the CSV')
    a = ap.parse_args()
    if a.cmd == 'summary':
        return summary()
    if a.cmd == 'combo':
        from multiprocessing import Pool
        from screenocr import datasets as D
        ids = D.list_ids('combo', a.split)[:a.n]
        rows = []
        with Pool(a.workers) as pool:
            for i, rs in enumerate(pool.imap_unordered(run_combo_one, [(s, a.split, a.only) for s in ids]), 1):
                rows += rs
                r0 = {x['pipeline']: x.get('cer') for x in rs}
                print(f'[{i}/{len(ids)}] {rs[0]["id"]}: ' + '  '.join(f'{k} {v:.2f}' for k, v in r0.items()
                                                                    if v is not None), flush=True)
        out = os.path.join(ROOT, 'results', 'combo', f'pipeline_{a.split}' + (f'__n{a.n}' if a.n else '') + '.csv')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        df = pd.DataFrame(rows)
        if a.only and os.path.exists(out):  # merge: replace earlier rows of the same photo + pipeline
            old = pd.read_csv(out, float_precision='round_trip')
            old = old[~old.set_index(['id', 'pipeline']).index.isin(df.set_index(['id', 'pipeline']).index)]
            df = pd.concat([old, df], ignore_index=True)
        df = df.sort_values(['id', 'pipeline'])
        df.to_csv(out, index=False)
        print(f'\nwrote {os.path.relpath(out, ROOT)}')
        print(df.groupby('pipeline')[['cer', 'wf1']].mean().round(3).sort_values('cer').to_string())
        return
    pages = [p for p in EP.all_pages() if not a.screen or p['screen'] == a.screen]

    def page_of(path):
        if a.page:
            return a.page
        m = re.search(r'[Pp](\d{2})(?!\d)', os.path.basename(path))  # e.g. P15_2.HEIC, p18_01.jpg
        if m and a.screen:
            return os.path.join(ROOT, 'capture_kit', 'pages', a.screen, f'P{m.group(1)}.json')
        return EP.identify(EP.load_photo(path), pages)[0][1]

    jobs = [(p, page_of(p), a.only) for p in a.photos]
    rows = []
    if a.workers > 1:
        from multiprocessing import Pool
        with Pool(a.workers) as pool:
            for rs in pool.imap_unordered(_run_photo_job, jobs):
                rows += rs
    else:
        for job in jobs:
            rows += _run_photo_job(job)
    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    if os.path.exists(OUT_CSV):  # replace earlier rows of the same photo + pipeline
        old = pd.read_csv(OUT_CSV, float_precision='round_trip')
        old = old[~old.set_index(['photo', 'pipeline']).index.isin(df.set_index(['photo', 'pipeline']).index)]
        df = pd.concat([old, df], ignore_index=True)
    order = {p: i for i, p in enumerate(PIPELINES)}
    df = df.assign(_r=df['pipeline'].map(order)).sort_values(['photo', '_r'], kind='stable').drop(columns='_r')
    df.to_csv(OUT_CSV, index=False)
    print(f'\nwrote {os.path.relpath(OUT_CSV, ROOT)}; images in {os.path.relpath(WORK, ROOT)}/')


if __name__ == '__main__':
    main()

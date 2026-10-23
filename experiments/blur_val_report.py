"""Post-audit: paired comparisons of the frozen choices on the stratified held-out TRAIN subset (val72).

Reads results/blur/tuning/val72.csv / val72_kernels.csv (written by `run_blur.py val`), applies the
mild-blur gate post hoc (the input is kept when the blind kernel radius is < 2.5 px) and derives the
OCR-confidence fallback, then prints / writes results/blur/tuning/val72_summary.md.
Train data only: nothing here touches the test split.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TUNE = os.path.join(ROOT, 'results', 'blur', 'tuning')
DARK = ('code_dark', 'terminal')
GATE = 2.5


def load():
    rows = pd.read_csv(os.path.join(TUNE, 'val72.csv'))
    kern = pd.read_csv(os.path.join(TUNE, 'val72_kernels.csv')).set_index('id')
    p = rows.pivot_table(index='id', columns='config', values='cer')
    none = p['none']
    out = pd.DataFrame(index=p.index)
    out['none'] = none
    for c in p.columns:
        if c == 'none':
            continue
        kcol = {'pan_tuned': 'pan_krad', 'nopol_rt': 'nopol_krad', 'nopol_orig': 'nopol_krad'}.get(
            c, 'ad_krad' if c.startswith('ad_') and c != 'ad_nosat_chosen' else None)
        out[c] = p[c]
        if kcol:  # gated version = what the method would output with the 2.5-px mild-blur gate
            out[c + '+gate'] = np.where(kern.loc[p.index, kcol] < GATE, none, p[c])
    conf = rows.pivot_table(index='id', columns='config', values='conf')
    keep = (kern.loc[p.index, 'ad_krad'] < GATE) | (conf['none'] > conf['ad_chosen'])
    out['ad_chosen+gate+ocrsel'] = np.where(keep, none, p['ad_chosen'])
    th = rows.groupby('id').theme.first()
    return out, kern, th


def cmp(out, a, b, mask=None):
    d = (out[a] - out[b]) if mask is None else (out[a] - out[b])[mask]
    nz = d[d.abs() > 1e-9]
    p = wilcoxon(nz).pvalue if len(nz) >= 5 else float('nan')
    return f'{d.mean():+.3f} (p={p:.3g}, {int((d < -1e-9).sum())}/{int((d > 1e-9).sum())})'


def main():
    out, kern, th = load()
    dark = th.loc[out.index].isin(DARK).values
    cd = (th.loc[out.index] == 'code_dark').values
    lines = [f'# Held-out train check (val72): {len(out)} photos, {dark.sum()} dark ({cd.sum()} code_dark)', '',
             'Mean Tesseract CER (gate applied post hoc where "+gate"):', '',
             '| config | all | dark | light |', '|---|---|---|---|']
    for c in sorted(out.columns):
        lines.append(f'| {c} | {out[c].mean():.3f} | {out[c][dark].mean():.3f} | {out[c][~dark].mean():.3f} |')
    q = [('final weights: chosen vs lam_pix 3e-3', 'ad_chosen+gate', 'ad_pix3e-3+gate'),
         ('final weights: chosen vs lam_pix 3e-2', 'ad_chosen+gate', 'ad_pix3e-2+gate'),
         ('final weights: chosen vs lam_pix 0', 'ad_chosen+gate', 'ad_pix0+gate'),
         ('final weights: chosen vs lam_grad 5e-3', 'ad_chosen+gate', 'ad_grad5e-3+gate'),
         ('linear light vs sRGB final', 'ad_chosen+gate', 'ad_srgb+gate'),
         ('L0 final vs published final (same adapted kernels)', 'ad_chosen+gate', 'ad_kernel_panfinal+gate'),
         ('mild-blur gate on vs off', 'ad_chosen+gate', 'ad_chosen'),
         ('ocrsel vs adapted', 'ad_chosen+gate+ocrsel', 'ad_chosen+gate'),
         ('adapted vs none', 'ad_chosen+gate', 'none'),
         ('ocrsel vs none', 'ad_chosen+gate+ocrsel', 'none'),
         ('published tuned vs published', 'pan_tuned+gate', 'pan_pub'),
         ('adapted vs published tuned', 'ad_chosen+gate', 'pan_tuned+gate'),
         ('adapted vs published', 'ad_chosen+gate', 'pan_pub'),
         ('no-polarity: lam_pix 0 vs 1e-2', 'nopol_rt+gate', 'nopol_orig+gate'),
         ('adapted vs no-polarity (orig)', 'ad_chosen+gate', 'nopol_orig+gate'),
         ('clipped-pixel handling on vs off (ungated, dark only)', 'ad_chosen', 'ad_nosat_chosen'),
         ('oracle Wiener NSR 0.1 vs 0.03', 'oracle_wiener_nsr0.1', 'oracle_wiener_nsr0.03'),
         ('oracle Wiener NSR 0.1 vs 0.3', 'oracle_wiener_nsr0.1', 'oracle_wiener_nsr0.3'),
         ('oracle RL 40 vs 20 iterations', 'oracle_rl_it40', 'oracle_rl_it20'),
         ('cepstral Wiener balance 1.0 vs 0.3', 'cep_wiener_bal1', 'cep_wiener_bal0.3'),
         ('unsharp amount 0.3 vs none', 'unsharp_a0.3', 'none'),
         ('unsharp amount 0.3 vs 0.8', 'unsharp_a0.3', 'unsharp_a0.8'),
         ('cepstral RL vs oracle Wiener', 'cep_rl', 'oracle_wiener_nsr0.1')]
    lines += ['', 'Paired comparisons (CER diff a - b, Wilcoxon p uncorrected, a better / a worse photos):', '',
              '| question | a | b | all | dark | light |', '|---|---|---|---|---|---|']
    for name, a, b in q:
        if a not in out or b not in out:
            continue
        both = out[a].notna() & out[b].notna()
        if both.sum() < len(out):  # dark-only comparison
            lines.append(f'| {name} | {a} | {b} | - | {cmp(out[both], a, b)} | - |')
        else:
            lines.append(f'| {name} | {a} | {b} | {cmp(out, a, b)} | {cmp(out, a, b, dark)} | {cmp(out, a, b, ~dark)} |')
    k = kern.loc[out.index]
    kd = k[dark]
    kl = k[~dark]
    lines += ['', 'Kernel accuracy (NCC with the true PSF):', '',
              '| kernel | dark mean (min) | code_dark mean (min) | light mean (min) |', '|---|---|---|---|']
    for c in ('pan_ncc', 'nopol_ncc', 'ad_ncc', 'ad_nosat_ncc', 'ad_screen_sym_ncc', 'ad_screen_symn_ncc'):
        if c in k:
            f = lambda s: f'{s.mean():.3f} ({s.min():.3f})' if s.notna().any() else '-'
            lines.append(f'| {c[:-4]} | {f(kd[c])} | {f(k[cd][c])} | {f(kl[c])} |')
    bad = kd[(kd.ad_nosat_ncc - kd.ad_ncc) > 0.2]
    lines += ['', f'Dark photos where the clipped-pixel handling lowers the kernel NCC by > 0.2: {len(bad)} '
              f'({", ".join(f"{i} {th[i]} {r.ad_ncc:.2f}->{r.ad_nosat_ncc:.2f}" for i, r in bad.iterrows())}); '
              f'raises it by > 0.05: {int(((kd.ad_ncc - kd.ad_nosat_ncc) > 0.05).sum())}.']
    lines += [f'Gate fires (adapted kernel radius < {GATE} px): {int((k.ad_krad < GATE).sum())} / {len(k)}.']
    txt = '\n'.join(lines)
    open(os.path.join(TUNE, 'val72_summary.md'), 'w').write(txt + '\n')
    print(txt)


if __name__ == '__main__':
    sys.exit(main())

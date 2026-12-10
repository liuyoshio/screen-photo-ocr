"""Plots for the final report, computed from the versioned CSVs (run from the repo root):

    python report/final_report/make_figs.py

fig_strength.pdf  Tesseract CER vs artifact strength on the simulated test sets, one panel per
                  artifact (blur split into defocus and shake); five method groups per panel.
fig_real.pdf      Tesseract CER of the main pipelines on our 96 evaluation photos (P07-P30),
                  all photos and per photographer.
"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'report', 'final_report', 'figs')
R = lambda *p: os.path.join(ROOT, 'results', *p)

plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
                     'font.size': 8, 'axes.titlesize': 8.5, 'legend.fontsize': 7.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42})

# group -> (label, color, linestyle, marker, linewidth)
STYLE = {'none':      ('no correction', '#8A8F98', '--', 'o', 1.2),
         'classical': ('classical (unadapted)', '#D9731F', '-', 's', 1.3),
         'ours':      ('our screen-adapted classical', '#2F6FDE', '-', 'o', 2.0),
         'nn':        ('our NN', '#22A06B', '-', '^', 1.3),
         'oracle':    ('oracle / true info', '#172131', ':', 'x', 1.2)}

STUDIES = [  # (title, csv folder, {group: method}, x column, filter)
    ('Perspective (tilt)', 'persp',
     {'none': 'none', 'classical': 'baseline_contour', 'ours': 'screen_adapted', 'nn': 'ai_cornernet',
      'oracle': 'oracle'}, 'lab_level', None, 'camera tilt [deg]'),
    ('Blur (defocus)', 'blur',
     {'none': 'none', 'classical': 'text_l0', 'ours': 'text_l0_adapted', 'nn': 'ai_deblur',
      'oracle': 'oracle_l0'}, 'lab_level', ('defocus', 'none'), 'defocus radius [px]'),
    ('Blur (camera shake)', 'blur',
     {'none': 'none', 'classical': 'text_l0', 'ours': 'text_l0_adapted', 'nn': 'ai_deblur',
      'oracle': 'oracle_l0'}, 'lab_level', ('motion', 'none'), 'shake length [px]'),
    ('Reflections / light', 'glare',
     {'none': 'none', 'classical': 'bg_divide', 'ours': 'screen_adapted_full', 'nn': 'ai_deglare_v1',
      'oracle': 'oracle_ref'}, 'lab_level', None, 'reflection strength'),
]


def fig_strength():
    fig, axes = plt.subplots(1, 4, figsize=(7.1, 1.85), sharey=True)
    for ax, (title, folder, groups, xcol, kinds, xlabel) in zip(axes, STUDIES):
        for g, m in groups.items():
            d = pd.read_csv(R(folder, f'{m}.csv'))
            if 'error' in d.columns:
                assert d['error'].isna().all(), (folder, m)
            if kinds:
                d = d[d.lab_kind.isin(kinds)]
            s = d.groupby(xcol).tesseract_cer.mean()
            lab, c, ls, mk, lw = STYLE[g]
            ax.plot(s.index, s.values, ls=ls, marker=mk, color=c, lw=lw, ms=3.2, label=lab)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.grid(alpha=0.3, lw=0.5)
        ax.set_ylim(0, 0.85)
    axes[0].set_ylabel('Tesseract CER')
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.1, 1, 1), w_pad=0.6)
    fig.savefig(os.path.join(OUT, 'fig_strength.pdf'))


def fig_real():
    r = pd.read_csv(R('real', 'pipeline.csv'))
    n = r.page.str.extract(r'/P(\d{2})\.json$')[0].astype(float)
    r = r[n >= 7]
    rows = [('none', 'no correction', '#8A8F98'),
            ('classical', 'classical chain A1→C1→B1', '#D9731F'),
            ('learned', 'NN chain A2→C2→B2', '#22A06B'),
            ('ours_A', 'A* (geometry only)', '#9DB8EE'),
            ('ours_noB', 'A* → C*', '#5B8DE6'),
            ('ours_CB2', 'A* → C* → B2 †', '#2F6FDE')]
    cols = [('all', None, 'all 96'), ('Yibo', 'Yibo', 'Yibo (48)'),
            ('Zhuohan', 'Zhuohan', 'Zhuohan (48)')]
    fig, axes = plt.subplots(1, 3, figsize=(3.4, 1.9), sharey=True)
    for ax, (key, member, title) in zip(axes, cols):
        d = r if member is None else r[r.member == member]
        vals = [d[d.pipeline == p].cer.mean() for p, _, _ in rows]
        assert all(len(d[d.pipeline == p]) == (96 if member is None else 48) for p, _, _ in rows)
        y = range(len(rows))[::-1]
        ax.barh(list(y), vals, color=[c for _, _, c in rows], height=0.72)
        for yi, v in zip(y, vals):
            ax.text(v + 0.015, yi, f'{v:.2f}', va='center', fontsize=6.5)
        ax.set_xlim(0, 1.15)
        ax.set_xticks([0, 0.5, 1])
        ax.set_title(title, fontsize=7)
        ax.tick_params(axis='x', labelsize=6.5)
        ax.grid(axis='x', alpha=0.3, lw=0.5)
    axes[0].set_yticks(list(range(len(rows)))[::-1])
    axes[0].set_yticklabels([l for _, l, _ in rows], fontsize=6.5)
    axes[1].set_xlabel('Tesseract CER (lower is better)', fontsize=7)
    fig.tight_layout(w_pad=0.3)
    fig.savefig(os.path.join(OUT, 'fig_real.pdf'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    fig_strength()
    fig_real()
    print('wrote', OUT)

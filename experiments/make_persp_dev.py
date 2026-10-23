"""Generate a small development set for the perspective study (Member A).

The samples are drawn from the *train* distribution (train text sources, train fonts, angle
uniform in 0..50 deg) with indices 9000+ so they never overlap with the 2000 training samples
(indices 0..1999) nor with the test set. They are written to data/synth/dev/persp and are used
for (a) developing / tuning the conventional detectors and (b) validating the corner CNN.
Load them with datasets.load(sid, 'dev').

`python experiments/make_persp_dev.py <workers> combo 40` writes 40 samples of the *combo*
sampler (train distribution) to data/synth/dev/combo: a robustness check of the detectors under
blur + glare that does not touch the combo test set.
"""
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D  # noqa: E402

START = 9000
STUDY = sys.argv[2] if len(sys.argv) > 2 else 'persp'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 120
OUT = os.path.join(D.ROOT, 'dev', STUDY)


def _job(idx):
    if os.path.exists(os.path.join(OUT, f'{STUDY}_{idx:04d}.json')):
        return 'skip'
    return D.make_sample(STUDY, idx, 'train', OUT)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    with Pool(workers) as pool:
        for r in pool.imap_unordered(_job, range(START, START + N)):
            print(r, flush=True)

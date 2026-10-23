"""Recognition and image-quality metrics."""
import re
import unicodedata
from collections import Counter

import numpy as np
from rapidfuzz.distance import Levenshtein

_quotes = str.maketrans({'‘': "'", '’': "'", '“': '"', '”': '"', '—': '-', '–': '-',
                         ' ': ' ', '|': 'l'})


def normalize(s):
    s = unicodedata.normalize('NFKC', s).translate(_quotes)
    return re.sub(r'\s+', ' ', s).strip()


def cer(gt, hyp):
    """Character error rate on whitespace-normalised text, capped at 1."""
    g, h = normalize(gt), normalize(hyp)
    if not g:
        return 0.0
    return min(1.0, Levenshtein.distance(g, h) / len(g))


def wer(gt, hyp):
    g, h = normalize(gt).split(), normalize(hyp).split()
    if not g:
        return 0.0
    return min(1.0, Levenshtein.distance(g, h) / len(g))


def word_f1(gt, hyp):
    """Order-independent bag-of-words F1 (robust to reading-order differences)."""
    g, h = Counter(normalize(gt).split()), Counter(normalize(hyp).split())
    tp = sum((g & h).values())
    if tp == 0:
        return 0.0
    p, r = tp / max(sum(h.values()), 1), tp / max(sum(g.values()), 1)
    return 2 * p * r / (p + r)


def text_scores(gt, hyp):
    return {'cer': cer(gt, hyp), 'wer': wer(gt, hyp), 'wf1': word_f1(gt, hyp)}


def psnr(a, b):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    mse = np.mean((a - b) ** 2)
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def ssim(a, b):
    from skimage.metrics import structural_similarity
    a, b = np.asarray(a), np.asarray(b)
    if a.ndim == 3:
        a, b = a.mean(2), b.mean(2)
    return float(structural_similarity(a, b, data_range=255))


def corner_error(pred, gt):
    """Mean corner distance normalised by the GT quadrilateral diagonal (in %)."""
    pred, gt = np.asarray(pred, float), np.asarray(gt, float)
    diag = np.linalg.norm(gt[2] - gt[0])
    return float(np.mean(np.linalg.norm(pred - gt, axis=1)) / diag * 100)

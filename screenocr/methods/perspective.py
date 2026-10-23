"""Perspective correction (Member A): detect the active area of a photographed screen.

Every detector follows the evalkit contract
    detect(photo_rgb) -> {'corners': (4,2) float array TL,TR,BR,BL in photo pixels,
                          'aspect':  width/height of the rectified output, or None}
(aspect=None lets evalkit fall back to the mean of opposite side lengths).

Methods
  baseline_contour   UNADAPTED classic "document scanner" (Canny + findContours + approxPolyDP,
                     largest convex quadrilateral; aspect from averaged side lengths).
  screen_adapted     the conventional pipeline MODIFIED for screens:
                       * log-luminance (contrast-ratio) edges so dark-mode content/bezel
                         boundaries are as visible as light-mode ones, plus CIELAB chroma
                         channels (coloured content next to a grey bezel of equal luminance),
                       * LSD line segments merged into long lines, 2+2 line hypotheses
                         (corners = line intersections: robust to cropped / rounded corners),
                       * hypothesis scoring with a bezel model (uniform, same-material ring just
                         outside the active area) so that the *inner* bezel boundary wins over the
                         outer bezel / monitor boundary and over content sub-rectangles,
                       * sub-pixel edge-profile refinement + RANSAC line fits at full resolution,
                       * metric rectification: aspect ratio from the homography with an
                         approximate focal length (Zhang & He 2007, whiteboard scanning).
                     Ablations: screen_adapted_noaspect / _norefine / _nolog / _nochroma / _nobezel,
                     the same with re-tuned remaining constants (_nolog_rt / _nochroma_rt /
                     _nobezel_rt, see RETUNED), baseline_contour_aspect (unadapted corners + metric
                     aspect).
  ai_cornernet       small U-Net predicting 4 corner heatmaps (soft-argmax), weights in
                     models/corner_net.pt (trained by experiments/train_corner.py).
  ai_cornernet_inset the CNN quad moved inwards by CNN_INSET % of the diagonal (dev-tuned), so that
                     its ~0.3% corner noise does not leave a sliver of bezel in the crop.
  hybrid             CNN corners used as a prior to pick among the adapted method's line
                     hypotheses, then refined with the same sub-pixel line fit.
"""
import math
import os

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODEL_PATH = os.path.join(ROOT, 'models', 'corner_net.pt')

# ---------------------------------------------------------------- geometry helpers


def order_corners(pts):
    """Order 4 points as TL, TR, BR, BL (angle around the centroid, start at min x+y)."""
    pts = np.asarray(pts, np.float64).reshape(4, 2)
    c = pts.mean(0)
    ang = np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0])
    pts = pts[np.argsort(ang)]  # clockwise in image coordinates (y points down)
    start = np.argmin(pts.sum(1))
    return np.roll(pts, -start, axis=0)


def full_frame(photo):
    h, w = photo.shape[:2]
    return np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], np.float64)


def line_through(p, q):
    """Homogeneous line through two points, normalised so that (a,b) is a unit normal."""
    l = np.cross([p[0], p[1], 1.0], [q[0], q[1], 1.0])
    return l / (np.hypot(l[0], l[1]) + 1e-12)


def intersect(l1, l2):
    p = np.cross(l1, l2)
    if abs(p[2]) < 1e-12:
        return None
    return p[:2] / p[2]


def quad_area(c):
    x, y = c[:, 0], c[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def is_convex(c):
    cr = [np.cross(c[(i + 1) % 4] - c[i], c[(i + 2) % 4] - c[(i + 1) % 4]) for i in range(4)]
    return all(v > 0 for v in cr) or all(v < 0 for v in cr)


def zhang_he_aspect(corners, f, u0, v0):
    """Physical width/height of a rectangle imaged as `corners` (TL,TR,BR,BL), camera focal f (px)
    and principal point (u0, v0). Zhang & He, "Whiteboard scanning and image enhancement", 2007.

    With a known focal length the estimate stays well conditioned even for frontal views (the
    perspective terms n2z, n3z -> 0 and the formula degrades gracefully to side-length ratios)."""
    tl, tr, br, bl = [np.array([p[0], p[1], 1.0]) for p in np.asarray(corners, np.float64)]
    m1, m2, m3, m4 = tl, tr, bl, br  # paper's numbering: (0,0), (w,0), (0,h), (w,h)
    k2 = np.dot(np.cross(m1, m4), m3) / np.dot(np.cross(m2, m4), m3)
    k3 = np.dot(np.cross(m1, m4), m2) / np.dot(np.cross(m3, m4), m2)
    n2, n3 = k2 * m2 - m1, k3 * m3 - m1
    ainv = np.array([[1 / f, 0, -u0 / f], [0, 1 / f, -v0 / f], [0, 0, 1]])
    a2, a3 = ainv @ n2, ainv @ n3
    r = np.dot(a2, a2) / max(np.dot(a3, a3), 1e-12)
    return float(math.sqrt(r)) if np.isfinite(r) and r > 0 else None


def focal_from_hfov(width, hfov_deg=66.0):
    return width / 2 / math.tan(math.radians(hfov_deg) / 2)


# ================================================================ 1. baseline (unadapted)


def baseline_contour(photo):
    """Classic open-source document scanner recipe (e.g. PyImageSearch "4-point OpenCV
    getPerspectiveTransform" scanner): resize to 500 px height, gray, 5x5 Gaussian blur,
    Canny(75, 200), contours, approxPolyDP(0.02 * perimeter); the largest convex 4-gon wins.
    Aspect is left to evalkit (mean of opposite side lengths). Falls back to the full frame."""
    h, w = photo.shape[:2]
    s = 500.0 / h
    small = cv2.resize(photo, (int(round(w * s)), 500), interpolation=cv2.INTER_AREA)
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    edged = cv2.Canny(gray, 75, 200)
    cnts, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for c in sorted(cnts, key=cv2.contourArea, reverse=True):
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            return {'corners': order_corners(approx.reshape(4, 2) / s), 'aspect': None}
    return {'corners': full_frame(photo), 'aspect': None}


# ================================================================ 2. adapted for screens

WORK_MAX = 1200  # working resolution (longest side) for line detection and scoring

DEFAULTS = dict(
    log=True,          # log-luminance edges (dark-mode adaptation); False = plain gray levels
    chroma=True,       # CIELAB chroma channels as extra boundary evidence
    bezel=True,        # bezel-ring terms in the hypothesis score
    refine=True,       # sub-pixel profile refinement at full resolution
    aspect=True,       # metric aspect ratio (Zhang & He) instead of mean side lengths
    hfov=66.0,         # assumed horizontal field of view of the phone camera (deg)
    min_seg=0.025,     # minimum LSD segment length (fraction of the working-image width)
    top_k=12,          # lines kept per orientation family
    tau=0.06,          # edge-strength scale (log units / px, or gray/255 units if log=False)
    # score weights: random search on train-distribution data (experiments/persp_tune_score.py).
    # On those 420 samples (selected hypothesis < 1%: 94.8%) the selection is driven by edge support,
    # bezel uniformity (w_bezel = 0: 38%) and contrast consistency (w_contrast = 0: 94.0%); the step
    # and area terms are redundant there (w_step = w_area = 0: 94.8%), the inside-ring penalty is
    # neutral (w_uin = 1: 95.0%, one sample) and so is tau in 0.03-0.06. Kept as found by the search.
    w_step=1.25,       # weight of the step-consistency term
    w_bezel=3.0,       # weight of the bezel-uniformity term (outside ring)
    w_uin=0.0,         # weight of an inside-ring uniformity penalty (neutral, kept at 0)
    w_contrast=1.45,   # weight of the inside/outside contrast-consistency term
    w_area=1.65,       # weight of the area prior
)


def _luma(rgb):
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)


def _intensity(rgb, use_log):
    """Working intensity: log of linear luminance (contrast ratio) or gray/255."""
    y = _luma(rgb) / 255.0
    if not use_log:
        return y
    lin = np.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4)
    return np.log(lin + 3e-3).astype(np.float32)


def _channels(rgb, prm):
    """Boundary-evidence channels (h, w, C): luminance (log or gray) and, optionally, the CIELAB
    chroma channels a*, b*. Chroma is scaled so that 25 Lab units ~ 1 log-luminance unit: a dark
    blue slide next to a grey bezel has almost no luminance step but a large chroma step."""
    ch = [_intensity(rgb, prm['log'])]
    if prm['chroma']:
        lab = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
        k = 25.0 if prm['log'] else 125.0
        ch += [lab[..., 1] / k, lab[..., 2] / k]
    return np.ascontiguousarray(np.stack(ch, -1).astype(np.float32))


def _sample(img, pts):
    """Bilinear samples of img (h,w) or (h,w,C) at pts (...,2) -> (...) or (...,C)."""
    shp = pts.shape[:-1]
    p = pts.reshape(-1, 2).astype(np.float32)
    n, cols = len(p), 8192  # cv2.remap needs maps narrower than SHRT_MAX: fold into rows
    p = np.pad(p, ((0, (-n) % cols), (0, 0))).reshape(-1, cols, 2)
    v = cv2.remap(img, p[..., 0], p[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    v = v.reshape(-1, *img.shape[2:])[:n]
    return v.reshape(*shp, *img.shape[2:])


class _Maps:
    """Smoothed channels and their gradients at the working resolution."""

    def __init__(self, chans, sigma=1.0):
        self.I = cv2.GaussianBlur(chans, (0, 0), sigma).reshape(chans.shape)
        C = chans.shape[2]
        self.gx = np.stack([cv2.Sobel(self.I[..., c], cv2.CV_32F, 1, 0, ksize=3) / 8 for c in range(C)], -1)
        self.gy = np.stack([cv2.Sobel(self.I[..., c], cv2.CV_32F, 0, 1, ksize=3) / 8 for c in range(C)], -1)
        self.h, self.w = chans.shape[:2]


def _segments(chans):
    """LSD line segments, detected separately on every channel rescaled to 8 bit, pooled."""
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    out = []
    for c in range(chans.shape[2]):
        x = chans[..., c]
        if c == 0:  # luminance: robust min-max stretch
            lo, hi = np.percentile(x, [0.5, 99.5])
            img8 = np.clip((x - lo) / max(hi - lo, 1e-6) * 255, 0, 255)
        else:       # chroma: fixed gain around neutral (stretching a grey image would amplify noise)
            img8 = np.clip(128 + 100 * x, 0, 255)
        segs = lsd.detect(img8.astype(np.uint8))[0]
        if segs is not None:
            out.append(segs.reshape(-1, 4))
    return np.concatenate(out) if out else np.zeros((0, 4), np.float32)


def _merge_lines(segs, min_len, ang_tol=2.5, dist_tol=2.5):
    """Greedy merge of collinear segments into lines.

    Returns two lists (near-horizontal, near-vertical) of dicts with the homogeneous line
    `l` (unit normal) and `cover` = length of the union of the member segments projected on it.
    """
    L = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
    segs, L = segs[L >= min_len], L[L >= min_len]
    order = np.argsort(-L)
    fams = {'h': [], 'v': []}
    for i in order:
        x1, y1, x2, y2 = segs[i]
        fam = 'h' if abs(x2 - x1) >= abs(y2 - y1) else 'v'
        d = np.array([x2 - x1, y2 - y1]) / L[i]
        best = None
        for cl in fams[fam]:
            if abs(np.dot(d, cl['d'])) < math.cos(math.radians(ang_tol)):
                continue
            l = cl['l']
            if abs(l[0] * x1 + l[1] * y1 + l[2]) < dist_tol and abs(l[0] * x2 + l[1] * y2 + l[2]) < dist_tol:
                best = cl
                break
        if best is None:
            fams[fam].append({'pts': [(x1, y1, L[i]), (x2, y2, L[i])], 'segs': [segs[i]], 'l': line_through((x1, y1), (x2, y2)),
                              'd': d})
            continue
        best['segs'].append(segs[i])
        best['pts'] += [(x1, y1, L[i]), (x2, y2, L[i])]
        # weighted total-least-squares refit through all endpoints
        P = np.array(best['pts'])
        wgt = P[:, 2] / P[:, 2].sum()
        m = (P[:, :2] * wgt[:, None]).sum(0)
        C = ((P[:, :2] - m).T * wgt) @ (P[:, :2] - m)
        ev, evec = np.linalg.eigh(C)
        dd = evec[:, 1]
        if np.dot(dd, best['d']) < 0:
            dd = -dd
        best['d'] = dd
        n = np.array([-dd[1], dd[0]])
        best['l'] = np.array([n[0], n[1], -np.dot(n, m)])
    out = {}
    for fam, cls in fams.items():
        for cl in cls:  # coverage: union of the member segments projected on the line direction
            iv = sorted(sorted((np.dot(s[:2], cl['d']), np.dot(s[2:], cl['d']))) for s in cl['segs'])
            cov, cur = 0.0, list(iv[0])
            for a, b in iv[1:]:
                if a > cur[1]:
                    cov += cur[1] - cur[0]
                    cur = [a, b]
                else:
                    cur[1] = max(cur[1], b)
            cl['cover'] = cov + cur[1] - cur[0]
        out[fam] = sorted(cls, key=lambda c: -c['cover'])
    return out['h'], out['v']


def _hypotheses(lh, lv, w, h, k):
    """All 2+2 line combinations -> convex quads (TL,TR,BR,BL) of plausible size."""
    def pos(cl, fam):  # signed position at the image centre, for ordering top/bottom, left/right
        l = cl['l']
        if fam == 'h':
            return -(l[0] * w / 2 + l[2]) / (l[1] + 1e-12)
        return -(l[1] * h / 2 + l[2]) / (l[0] + 1e-12)

    lh = sorted(lh[:k], key=lambda c: pos(c, 'h'))
    lv = sorted(lv[:k], key=lambda c: pos(c, 'v'))
    quads, idx = [], []
    for a in range(len(lh)):
        for b in range(a + 1, len(lh)):
            if pos(lh[b], 'h') - pos(lh[a], 'h') < 0.2 * h:
                continue
            for c in range(len(lv)):
                for d in range(c + 1, len(lv)):
                    if pos(lv[d], 'v') - pos(lv[c], 'v') < 0.2 * w:
                        continue
                    top, bot, left, right = lh[a]['l'], lh[b]['l'], lv[c]['l'], lv[d]['l']
                    pts = [intersect(top, left), intersect(top, right), intersect(bot, right), intersect(bot, left)]
                    if any(p is None for p in pts):
                        continue
                    q = np.array(pts)
                    if (q[:, 0].min() < -0.15 * w or q[:, 0].max() > 1.15 * w or q[:, 1].min() < -0.15 * h
                            or q[:, 1].max() > 1.15 * h):
                        continue
                    if not is_convex(q) or quad_area(q) < 0.12 * w * h:
                        continue
                    quads.append(q)
                    idx.append((a, b, c, d))
    return quads, idx


def _side_geometry(q, nt=24, t0=0.08):
    """Sample points along the 4 sides (interior part only) and the outward unit normals."""
    t = np.linspace(t0, 1 - t0, nt)
    P, N = [], []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        n = np.array([d[1], -d[0]])  # outward for TL,TR,BR,BL (clockwise in image coordinates)
        P.append(a[None] + t[:, None] * (b - a)[None])
        N.append(np.repeat(n[None], nt, 0))
    return np.stack(P), np.stack(N)  # (4, nt, 2)


def _features(maps, Q, prm, w, h):
    """Per-hypothesis evidence, vectorised over all quads Q (n,4,2) at the working resolution.
    Every term is computed per channel (luminance, chroma) and the best channel is kept.

    edge   soft support of the directional derivative across each side (dominant polarity only,
           best of +-1.5 px offsets, sides sampled on their interior 84% so that cropped or
           rounded corners do not matter); mean over sides + 0.5 * weakest side.
    step   fraction of samples along a side whose across-edge step I(out) - I(in) has the
           side's dominant sign and is clearly non-zero (a real boundary is consistent along its
           whole length, a line of text is not).
    u_out  bezel model: the ring just outside the active area is one material -> uniform along
           each side and the same on all four sides.  u_in is the same for the inside ring.
    cons   the inside/outside contrast has the same sign on all four sides.
    area   quad area / image area.
    """
    n = len(Q)
    G = [_side_geometry(q) for q in Q]
    P = np.stack([g[0] for g in G])                       # (n,4,nt,2)
    N = np.stack([g[1] for g in G])
    offs = np.array([-1.5, -0.75, 0.0, 0.75, 1.5])
    pts = P[..., None, :] + offs[:, None] * N[..., None, :]           # (n,4,nt,5,2)
    nx, ny = N[..., None, 0, None], N[..., None, 1, None]
    gn = _sample(maps.gx, pts) * nx + _sample(maps.gy, pts) * ny       # (n,4,nt,5,C)
    pick = np.take_along_axis(gn, np.abs(gn).argmax(3)[:, :, :, None], 3)[:, :, :, 0]  # (n,4,nt,C)
    pol = np.sign(pick.sum(2, keepdims=True))                          # dominant polarity per side
    sup = np.clip(pick * pol / prm['tau'], 0, 1).mean(2).max(-1)       # (n,4), best channel
    F = {'edge': sup.mean(-1) + 0.5 * sup.min(-1), 'sup_min': sup.min(-1)}
    ring = np.array([2.5, 3.5, 4.5])
    vo = _sample(maps.I, P[..., None, :] + ring[:, None] * N[..., None, :])   # (n,4,nt,3,C)
    vi = _sample(maps.I, P[..., None, :] - ring[:, None] * N[..., None, :])
    su = 0.15 if prm['log'] else 0.03                                  # intensity-unit scale
    d = vo.mean(3) - vi.mean(3)                                        # (n,4,nt,C) across-edge step
    ds = np.sign(np.median(d, 2, keepdims=True))
    F['step'] = ((d * ds) > 0.7 * su).mean(2).max(-1).mean(-1)
    C = vo.shape[-1]
    vo, vi = vo.reshape(n, 4, -1, C), vi.reshape(n, 4, -1, C)
    mo, mi = np.median(vo, 2), np.median(vi, 2)                        # (n,4,C)
    so = np.median(np.abs(vo - mo[:, :, None]), 2).sum(-1)             # (n,4)
    si = np.median(np.abs(vi - mi[:, :, None]), 2).sum(-1)
    xo = np.sqrt((mo.std(1) ** 2).sum(-1))                             # spread across sides (n,)
    xi = np.sqrt((mi.std(1) ** 2).sum(-1))
    F['u_out'] = np.exp(-so / su).mean(-1) * np.exp(-xo / su)
    F['u_in'] = np.exp(-si / su).mean(-1) * np.exp(-xi / su)
    F['cons'] = np.abs(np.tanh((mi - mo) / (2 * su)).mean(1)).max(-1)
    F['area'] = np.array([quad_area(q) for q in Q]) / (w * h)
    return F


def _combine(F, prm):
    s = F['edge'] + prm['w_step'] * F['step'] + prm['w_area'] * F['area']
    if prm['bezel']:
        s = s + prm['w_bezel'] * F['u_out'] + prm['w_contrast'] * F['cons'] - prm['w_uin'] * F['u_in']
    return s


def _score(maps, quads, prm, w, h):
    F = _features(maps, np.stack(quads), prm, w, h)
    return _combine(F, prm), F


def _refine(chans_full, q, half=6.0, nt=48, step=0.5, prior_sigma=3.0):
    """Sub-pixel edge refinement of each side at full resolution, then RANSAC/LSQ line fits and
    corners by line intersection. q: (4,2) in full-res pixels (from the working-res lines).

    For each of `nt` normal profiles per side the derivative peak of the side's own polarity
    (measured at the hypothesised position, so that the outer bezel edge, which has the opposite
    polarity for a bright bezel, is not picked up) closest to the hypothesis is located with
    parabolic sub-pixel interpolation, in the channel with the strongest edge at that side."""
    sm = cv2.GaussianBlur(chans_full, (0, 0), 1.2).reshape(chans_full.shape)
    P, N = _side_geometry(q, nt=nt, t0=0.05)
    offs = np.arange(-half, half + step / 2, step)
    near = np.abs(offs) <= 1.5
    prior = np.exp(-offs ** 2 / (2 * prior_sigma ** 2))
    ar = np.arange(nt)
    lines = []
    for s in range(4):
        pts = P[s][:, None, :] + offs[None, :, None] * N[s][:, None, :]       # (nt, no, 2)
        prof = _sample(sm, pts)                                               # (nt, no, C)
        der = np.gradient(prof, step, axis=1)
        dn = der[:, near].sum((0, 1))
        c = int(np.argmax(np.abs(dn)))  # channel with the strongest edge at the hypothesis
        der = der[..., c] * (np.sign(dn[c]) or 1.0)
        k = (np.clip(der, 0, None) * prior).argmax(1)
        kk = np.clip(k, 1, len(offs) - 2)
        y0, y1, y2 = der[ar, kk - 1], der[ar, kk], der[ar, kk + 1]
        den = y0 - 2 * y1 + y2
        sub = 0.5 * (y0 - y2) / np.where(np.abs(den) > 1e-9, den, -1e9)
        o = offs[kk] + np.clip(sub, -1, 1) * step
        ok = (k > 0) & (k < len(offs) - 1) & (y1 > 0)
        if ok.sum() >= 8:
            ok &= y1 > 0.3 * np.median(y1[ok])
        e = (P[s] + o[:, None] * N[s])[ok]
        old = line_through(q[s], q[(s + 1) % 4])
        if len(e) < 8:
            lines.append(old)
            continue
        # RANSAC on edge points, then total least squares on the inliers
        rng = np.random.default_rng(s)
        best_in = None
        for _ in range(60):
            i, j = rng.choice(len(e), 2, replace=False)
            if np.linalg.norm(e[i] - e[j]) < 1e-6:
                continue
            l = line_through(e[i], e[j])
            inl = np.abs(e @ l[:2] + l[2]) < 1.0
            if best_in is None or inl.sum() > best_in.sum():
                best_in = inl
        ein = e[best_in] if best_in is not None and best_in.sum() >= 6 else e
        m = ein.mean(0)
        _, _, vt = np.linalg.svd(ein - m)
        n = vt[1]
        l = np.array([n[0], n[1], -np.dot(n, m)])
        # never move a side by more than the search half-width (guards against wrong edges)
        dist = np.abs(np.array([q[s] @ l[:2] + l[2], q[(s + 1) % 4] @ l[:2] + l[2]]))
        lines.append(l if dist.max() < half + 1 else old)
    out = []
    for i in range(4):
        p = intersect(lines[(i - 1) % 4], lines[i])  # corner i lies on sides i-1 and i
        out.append(q[i] if p is None else p)
    return np.array(out)


def work_to_full(q, s):
    """Working-resolution pixel coordinates -> full-resolution pixel coordinates.

    cv2.resize (INTER_AREA) aligns pixel *centres*: working pixel i covers full-res pixels
    [i/s, (i+1)/s), whose centre is (i + 0.5)/s - 0.5. (A plain q/s is biased by 0.5/s - 0.5 px,
    i.e. +0.5 px at s = 0.5; the sub-pixel refinement absorbs that, the _norefine ablation did not.)"""
    return (np.asarray(q, np.float64) + 0.5) / s - 0.5


def work_hypotheses(photo, prm):
    """Working-resolution part of the adapted detector up to the (unscored) line hypotheses:
    -> (s, maps, quads, w, h), quads in working-resolution pixels."""
    H, W = photo.shape[:2]
    s = WORK_MAX / max(H, W)
    small = cv2.resize(photo, (int(round(W * s)), int(round(H * s))), interpolation=cv2.INTER_AREA)
    h, w = small.shape[:2]
    chans = _channels(small, prm)
    maps = _Maps(chans)
    segs = _segments(chans)
    lh, lv = _merge_lines(segs, prm['min_seg'] * w)
    quads, _ = _hypotheses(lh, lv, w, h, prm['top_k'])
    return s, maps, quads, w, h


def screen_candidates(photo, **kw):
    """Run the adapted detector up to the scored hypotheses (used by screen_detect and hybrid).
    Returns (prm, s, quads, scores, features); quads in working-resolution pixels (see work_to_full)."""
    prm = dict(DEFAULTS, **kw)
    s, maps, quads, w, h = work_hypotheses(photo, prm)
    if not quads:
        return prm, s, [], np.zeros(0), {}
    sc, det = _score(maps, quads, prm, w, h)
    return prm, s, quads, sc, det


def finalize(photo, q_full, prm):
    """Refinement + aspect for a chosen quad (full-res coordinates)."""
    H, W = photo.shape[:2]
    q = order_corners(q_full)
    if prm['refine']:
        q = order_corners(_refine(_channels(photo, prm), q))
    aspect = zhang_he_aspect(q, focal_from_hfov(W, prm['hfov']), W / 2, H / 2) if prm['aspect'] else None
    return {'corners': q, 'aspect': aspect}


def screen_detect(photo, **kw):
    prm, s, quads, sc, _ = screen_candidates(photo, **kw)
    if not len(quads):
        base = baseline_contour(photo)  # nothing line-like: fall back to the contour method
        return finalize(photo, base['corners'], prm)
    return finalize(photo, work_to_full(quads[int(np.argmax(sc))], s), prm)


def screen_adapted(photo):
    return screen_detect(photo)


def screen_adapted_noaspect(photo):
    return screen_detect(photo, aspect=False)


def screen_adapted_norefine(photo):
    return screen_detect(photo, refine=False)


def screen_adapted_nolog(photo):
    return screen_detect(photo, log=False, tau=0.015)


def screen_adapted_nochroma(photo):
    return screen_detect(photo, chroma=False)


def screen_adapted_nobezel(photo):
    return screen_detect(photo, bezel=False)


# Fair ablations: the variants above keep the full method's weights, which were tuned *together*
# with the removed component (e.g. the positive area prior only makes sense next to the bezel
# terms, without them it pushes the selection to the outer monitor outline). The '_rt' variants
# re-tune the remaining free constants of each ablation on the same 420 train-distribution samples
# and with the same criterion (selected hypothesis < 1% of the diagonal) as the full method
# (experiments/persp_tune_score.py ablate; logs/persp_tune_ablate.log). Selection accuracy on those
# samples: full 94.8%; nobezel 13.6% -> 51.7%; nolog 88.6% -> 89.0%; nochroma 94.8% -> 94.8%.
# Without the bezel terms the edge/step score saturates (median 16 hypotheses tie at the maximum),
# so the area weight only breaks ties: positive -> largest quad (the outer monitor outline), zero ->
# arbitrary, small negative -> smallest (plateau of 50-52% for w_area in [-0.1, -0.003]).
RETUNED = {
    'nobezel': dict(bezel=False, w_step=1.53, w_area=-0.00443),
    'nolog': dict(log=False, tau=0.0075, w_step=0.488, w_bezel=4.06, w_uin=0.0094, w_contrast=1.9, w_area=2.97),
    'nochroma': dict(chroma=False, w_step=1.13, w_bezel=4.96, w_uin=0.0, w_contrast=2.16, w_area=1.08),
}


def screen_adapted_nobezel_rt(photo):
    return screen_detect(photo, **RETUNED['nobezel'])


def screen_adapted_nolog_rt(photo):
    return screen_detect(photo, **RETUNED['nolog'])


def screen_adapted_nochroma_rt(photo):
    return screen_detect(photo, **RETUNED['nochroma'])


def baseline_contour_aspect(photo):
    """Ablation: the unadapted contour detector + the metric aspect estimate only."""
    det = baseline_contour(photo)
    H, W = photo.shape[:2]
    det['aspect'] = zhang_he_aspect(det['corners'], focal_from_hfov(W), W / 2, H / 2)
    return det


# ================================================================ 3. learned corner detector

CNN_W, CNN_H, CNN_PAD = 384, 288, 16  # network sees the photo at 384x288, zero-padded to 416x320
_NET = None


def cnn_input(x01):
    """(288,384,3) float image in [0,1] -> (3,320,416) network input (centred, zero-padded)."""
    return np.pad(x01.transpose(2, 0, 1) - 0.5, ((0, 0), (CNN_PAD, CNN_PAD), (CNN_PAD, CNN_PAD))).astype(np.float32)


def CornerNet():
    """Small U-Net (~0.95 M parameters): encoder at strides 2..32 with a global-context vector,
    decoder with skip connections back to stride 2, 4 corner heatmaps, soft-argmax (DSNT-style)
    -> (coords (B,4,2) in input pixels, logits (B,4,h,w)). Built lazily so that the conventional
    detectors never import torch."""
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    def block(cin, cout, stride=1):
        return nn.Sequential(nn.Conv2d(cin, cout, 3, stride, 1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
                             nn.Conv2d(cout, cout, 3, 1, 1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True))

    class Net(nn.Module):
        def __init__(self, ch=(24, 32, 64, 96, 128)):
            super().__init__()
            self.enc = nn.ModuleList([block(3 if i == 0 else ch[i - 1], ch[i], 2) for i in range(len(ch))])
            self.ctx = nn.Linear(ch[-1], ch[-1])
            self.dec = nn.ModuleList([block(ch[i + 1] + ch[i], ch[i]) for i in range(len(ch) - 2, -1, -1)])
            self.head = nn.Conv2d(ch[0], 4, 1)

        def forward(self, x):
            skips = []
            for e in self.enc:
                x = e(x)
                skips.append(x)
            x = x + self.ctx(x.mean((2, 3)))[:, :, None, None]       # global context
            for d, s in zip(self.dec, skips[-2::-1]):
                x = d(torch.cat([F.interpolate(x, size=s.shape[2:], mode='bilinear', align_corners=False), s], 1))
            logits = self.head(x)                                    # (B,4,h,w) at stride 2
            b, k, h, w = logits.shape
            p = torch.softmax(logits.flatten(2), -1).view(b, k, h, w)
            sx, sy = 2.0, 2.0
            xs = (torch.arange(w, device=x.device, dtype=p.dtype) + 0.5) * sx
            ys = (torch.arange(h, device=x.device, dtype=p.dtype) + 0.5) * sy
            coords = torch.stack([(p.sum(2) * xs).sum(-1), (p.sum(3) * ys).sum(-1)], -1)
            return coords, logits

    return Net()


def _load_net():
    global _NET
    if _NET is None:
        import torch
        torch.set_num_threads(2)
        ck = torch.load(MODEL_PATH, map_location='cpu', weights_only=False)
        net = CornerNet()
        net.load_state_dict(ck['state'])
        _NET = net.eval()
    return _NET


def cnn_corners(photo):
    """CNN corner estimate (4,2) TL,TR,BR,BL in photo pixels."""
    import torch
    H, W = photo.shape[:2]
    x = cv2.resize(photo, (CNN_W, CNN_H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    with torch.no_grad():
        c = _load_net()(torch.from_numpy(cnn_input(x))[None])[0][0].numpy()
    return (c - CNN_PAD) * np.array([W / CNN_W, H / CNN_H])


def ai_cornernet(photo):
    """CNN corners; aspect from the same metric-rectification formula as screen_adapted."""
    H, W = photo.shape[:2]
    c = cnn_corners(photo)
    return {'corners': c, 'aspect': zhang_he_aspect(c, focal_from_hfov(W), W / 2, H / 2)}


def ai_cornernet_noaspect(photo):
    return {'corners': cnn_corners(photo), 'aspect': None}


def offset_quad(c, pct):
    """Move every side of the quad c (TL,TR,BR,BL) parallel to itself by `pct` % of the quad's
    diagonal (|BR - TL|), outwards for pct > 0 and inwards (inset) for pct < 0; the new corners are
    the intersections of the moved sides. Used for the controlled bezel-sliver experiment
    (experiments/persp_margin.py) and for the inset CNN variant."""
    c = order_corners(c)
    m, delta = c.mean(0), pct / 100 * np.linalg.norm(c[2] - c[0])
    lines = []
    for i in range(4):
        l = line_through(c[i], c[(i + 1) % 4])
        if l[0] * m[0] + l[1] * m[1] + l[2] > 0:  # orient the normal outwards (centre on the negative side)
            l = -l
        lines.append(l - np.array([0.0, 0.0, delta]))  # n.p + c = delta on the moved side
    out = [intersect(lines[(i - 1) % 4], lines[i]) for i in range(4)]
    return np.array([c[i] if p is None else p for i, p in enumerate(out)])


# Inset of the CNN quad in % of its diagonal, chosen on the dev set (train distribution, 98 photos
# without `sheet`) as the value of {0, 0.3, 0.6, 1.0} with the lowest mean Tesseract CER
# (experiments/persp_margin.py; logs/persp_margin.log: 0.0740 / 0.0685 / 0.0707 / 0.0668; the last
# three are within noise of each other). Light pages lose the whole Tesseract output when a sliver
# of black bezel is left inside the crop, so a CNN with ~0.3% corner noise is better off cutting a
# little of the (empty) page margin; insetting GT corners by up to 1% costs nothing on the dev set.
CNN_INSET = 1.0


def ai_cornernet_inset(photo):
    """CNN corners moved inwards by CNN_INSET % of the diagonal; metric aspect as in ai_cornernet."""
    H, W = photo.shape[:2]
    c = offset_quad(cnn_corners(photo), -CNN_INSET)
    return {'corners': c, 'aspect': zhang_he_aspect(c, focal_from_hfov(W), W / 2, H / 2)}


HYBRID_LAMBDA = 4.0   # score penalty per 1% (of the diagonal) distance to the CNN corners (dev grid search)
HYBRID_GATE = 5.0     # hypotheses further than this (in %) from the CNN corners are not considered


def hybrid(photo):
    """CNN corners as a prior over the adapted method's line hypotheses: the CNN decides *which*
    boundary is the screen (it has seen thousands of bezels / dark themes), the line fit supplies
    sub-pixel accuracy. Falls back to the plain CNN corners if no hypothesis is close."""
    H, W = photo.shape[:2]
    c = cnn_corners(photo)
    prm, s, quads, sc, _ = screen_candidates(photo)
    diag = np.linalg.norm(c[2] - c[0])
    if len(quads):
        Qf = work_to_full(np.stack(quads), s)
        dist = np.linalg.norm(Qf - c[None], axis=2).mean(1) / diag * 100
        tot = sc - HYBRID_LAMBDA * dist
        tot[dist > HYBRID_GATE] = -np.inf
        if np.isfinite(tot).any():
            return finalize(photo, Qf[int(np.argmax(tot))], prm)
    return {'corners': c, 'aspect': zhang_he_aspect(c, focal_from_hfov(W), W / 2, H / 2)}

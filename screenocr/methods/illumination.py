"""Member C: screen reflections / glare and non-uniform illumination (study 'glare').

All functions follow the enhancement contract of `evalkit`:  enhance(img_rgb, rec) -> uint8 image of
the same HxW.  All of them except `oracle_ref` are blind (they never read `rec`).  The input is the oracle-rectified photo.

Methods
-------
Conventional baselines, taken UNADAPTED from the paper-document literature (they all assume a
reflective page lit by a smooth illuminant, I = rho * L, dark text on a bright page):
  clahe         CLAHE on the L channel of Lab (Zuiderveld 1994; the usual "local contrast" fix).
  bg_divide     flat-field / shadow removal: background B = morphological closing (+ median) of the
                gray image, output I / B (multiplicative illumination of a reflective page).
  homomorphic   homomorphic filtering: log I = log L + log rho, high-pass in the log domain.
  sauvola       Sauvola local-threshold binarisation (skimage.filters.threshold_sauvola).

Adapted for screens (this project):
  screen_adapted  physically-motivated normalisation of an EMISSIVE screen photographed through
                  a reflective cover glass.  In linear light the camera sees
                       I(x) = E(x) * B(x) + R(x)
                  E = displayed content (between the panel black and white level), B = smooth
                  backlight fall-off (multiplicative), R >= 0 = reflections / haze / IPS glow
                  (ADDITIVE, may have edges).  The paper model I = rho*L has no additive term,
                  so dividing by a background estimate leaves reflections as a contrast loss
                  (text = R / (B + R) stays grey) -- and it breaks completely on dark-mode pages.
                  (Measured result, results/glare/NOTES.md 4.2: on LIGHT pages that residual
                  contrast loss does not hurt OCR -- the paper division is as good there -- so
                  the additive term only pays off on dark pages and for fidelity.)
                  The adapted method
                    1. linearises sRGB (the additive model only holds in linear light),
                    2. estimates the text line pitch P from the image (autocorrelation of the
                       text-energy row profile) and ties every envelope scale to it,
                    3. decides the polarity once per page from the skew of the local grey-level
                       distribution (light mode: the background is the upper envelope; dark mode:
                       the lower one and the TEXT is the upper envelope),
                    4. estimates the BACKGROUND envelope, which is observed everywhere: light mode
                       a grey closing (kernel 1.1 P: bridges strokes and row-high table shading,
                       follows bright reflections exactly) plus a slope limit (a cone dilation in
                       the log domain: out-of-focus reflections and the backlight cannot darken
                       the page abruptly, so sharp dark bands are content, e.g. title bars);
                       dark mode a grey opening with a kernel just above the stroke width (an
                       opening cuts bright structures -- the reflections -- narrower than it),
                    5. estimates the local dynamic range D = (e_white - e_black) * B from the text
                       contrast against that envelope (only observable where text exists) and
                       fills it smoothly everywhere -- this is the multiplicative backlight term,
                    6. normalises E = r0 + (1 - r0) (I - black) / D, black = W - D (light) or
                       K (dark), keeping the page's own black/white ratio r0 (estimated where the
                       reflections are weakest; R >= 0 only ever raises it),
                    7. masks clipped / saturated highlights (no information left): they are kept
                       out of all estimates and filled with the local background value instead
                       of producing halos and fake strokes (the fill is optional since Nov 2026:
                       screen_normalize(fill=...), see results/glare/NOTES.md 4.8),
                    8. cores the shot noise of the subtracted reflections (it lands on a now dark
                       background where the sRGB curve is steepest),
                    9. re-exposes E with the photo's own meter reading and re-encodes to sRGB.
  screen_adapted_full  the same normalisation stretched to the full range (black -> 0, white ->
                  255): maximal contrast for OCR, not meant to match the reference capture.
  Ablations: screen_additive_only (D constant), screen_mult_only (no additive term: I / white),
             screen_srgb (same algorithm in the gamma-encoded domain), screen_fixed_scale
             (envelope scale fixed instead of tied to the line pitch), screen_no_clip (no
             saturation handling), screen_no_denoise, screen_no_slope, screen_small_kernel
             (kernel 0.45 P), screen_local_polarity (polarity decided locally).
  screen_adapted_kd04 / screen_adapted_full_kd04  POST-HOC variants (dark-mode opening kernel
                  0.4 x pitch instead of 0.2 x pitch, which erased the interior of dense bright
                  glyphs such as 'm'); found on a test image, validated on the dev set.  Not
                  recommended: the full-range variant merges strokes on terminal fonts.
                  screen_adapted_full (protocol-clean) is the recommended pipeline step.
  screen_adapted_full_fill_none / _fill_tight / _fill_obs  variants of the clipped-highlight fill
                  (step 7), compared on train/dev photos by experiments/glare_fill_tuning.py,
                  which picks fill_obs (labelled post hoc in timing: chosen after one test run
                  of fill_none).  fill_obs has the reported test CER on all 180 photos and is
                  identical on dark pages; on one real photo the default fill erased readable
                  words around a lamp spot and fill_obs keeps them (OCR CER about the same).
                  screen_adapted_full stays the reported method; see results/glare/NOTES.md 4.8.
  screen_adapted_full_flat  POST-HOC variant (Nov 2026): light-mode background = a plain flat
                  closing 3 x pitch wide, without the cone slope limit and without the
                  clipped-highlight step.  On a real iPhone photo the cone (and treating clipped
                  pixels as white) spread a compact lamp spot into a grey skirt that darkened the
                  words around it; a flat closing never widens a bright structure, and its wider
                  kernel still bridges the shaded rows of spreadsheets that the slope limit was
                  protecting.  Chosen on 72 glare-dev + 120 glare-train photos by a rule fixed
                  in advance (experiments/glare_spot_tuning.py); see results/glare/NOTES.md 4.9.

AI (this project):
  ai_deglare    small U-Net (experiments/train_deglare.py, 1.44M params) that predicts a
                low-resolution physically-structured correction field -- additive offset A and
                multiplicative gain G, out = (I_lin - A) * G in linear light -- from block-wise
                min / mean / max features of the whole screen at 1/8 resolution; the fields are
                applied at full resolution.  Final model (version 2, models/deglare_net.pt):
                A >= 0 at 1/8 resolution, G smooth (64 px blocks, bilinear).  POST-HOC: this
                redesign was prompted by the fields of a test image (then validated on dev).
  ai_deglare_v1 the first model (version 1, models/deglare_net_v1.pt; the protocol-clean AI
                result): A >= -0.05 and G both free at 1/8 resolution.  It reached the same
                validation PSNR but removed haze with a text-dependent gain instead of a
                subtraction (halos, unrestored contrast in dark mode; confirmed on the dev set),
                which is why the output structure was constrained (see DeglareNet).
"""
import math
import os

import cv2
import numpy as np

from .. import simulate as S

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------------------- helpers


def _gray(img):
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)


def _odd(k):
    k = int(round(k))
    return max(3, k + 1 - k % 2)


def _rect(k):
    return cv2.getStructuringElement(cv2.MORPH_RECT, (_odd(k), _odd(k)))


def _lum(lin):
    """Linear-light luminance (Rec. 709 weights)."""
    return (lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722).astype(np.float32)


def _gblur(x, sigma):
    """Gaussian blur; large sigmas are applied on a downsampled copy (only used for smooth fields)."""
    if sigma <= 6:
        return cv2.GaussianBlur(x, (0, 0), sigma)
    f = sigma / 3.0
    h, w = x.shape[:2]
    small = cv2.resize(x, (max(2, int(w / f)), max(2, int(h / f))), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 3.0)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def _normconv(val, wt, sigma, eps=1e-6):
    """Normalised convolution: weighted Gaussian smoothing that fills regions where wt == 0.
    Returns (smoothed value, local weight density)."""
    num = _gblur(val * wt, sigma)
    den = _gblur(wt, sigma)
    return num / np.maximum(den, eps), den


def _fill(val, wt, sigma, coarse=4.0):
    """Smooth `val` with confidence `wt`; fall back to a coarser scale, then to the global weighted
    mean, where confident samples are sparse."""
    if wt.sum() < 1.0:
        return np.full_like(val, float(np.median(val)))
    g = float((val * wt).sum() / wt.sum())
    fine, d1 = _normconv(val, wt, sigma)
    wide, d2 = _normconv(val, wt, sigma * coarse)
    a2 = np.clip(d2 / 0.05, 0, 1)
    wide = a2 * wide + (1 - a2) * g
    a1 = np.clip(d1 / 0.25, 0, 1)  # density ~ local fraction of confident pixels
    return a1 * fine + (1 - a1) * wide


def _downscale(x, f):
    if f == 1:
        return x
    h, w = x.shape[:2]
    return cv2.resize(x, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)


def _upscale(x, shape):
    return cv2.resize(x, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------------------- unadapted baselines


def clahe(img, rec=None, clip=2.0, tiles=8):
    """CLAHE on L of Lab with the common default parameters (clip limit 2, 8x8 tiles)."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tiles, tiles)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def bg_divide(img, rec=None, k=21, med=21):
    """Paper flat-field / shadow removal: B = median(closing(gray)), out = 255 * I / B.

    The closing removes dark strokes narrower than k (text on a bright page); the division assumes
    I = rho * L.  Fixed kernel sizes as in the usual document-imaging recipe.
    """
    g = _gray(img).astype(np.float32)
    bgd = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bgd = cv2.medianBlur(np.clip(bgd, 0, 255).astype(np.uint8), med).astype(np.float32)
    out = 255.0 * g / np.maximum(bgd, 1.0)
    return np.clip(out, 0, 255).astype(np.uint8)


def homomorphic(img, rec=None, sigma=40.0, g_lo=0.5, g_hi=1.5):
    """Homomorphic filtering of the gray image: log I = log L + log rho; attenuate the
    low-pass (illumination) part by g_lo and boost the high-pass (reflectance) part by g_hi."""
    g = _gray(img).astype(np.float32)
    lg = np.log1p(g)
    low = cv2.GaussianBlur(lg, (0, 0), sigma)
    out = np.expm1(g_lo * low + g_hi * (lg - low))
    lo, hi = np.percentile(out, (0.5, 99.5))
    return np.clip((out - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)


def sauvola(img, rec=None, window=25, k=0.2):
    """Sauvola binarisation, T = m (1 + k (s / R - 1)); text -> black.  Window 25 and k = 0.2 are the
    scikit-image defaults (R = half the dtype range); Sauvola & Pietikainen (2000) used k = 0.5,
    R = 128."""
    from skimage.filters import threshold_sauvola
    g = _gray(img)
    t = threshold_sauvola(g, window_size=window, k=k)
    return np.where(g > t, 255, 0).astype(np.uint8)


def otsu(img, rec=None):
    """Global Otsu binarisation (what Tesseract does internally) -- reference only."""
    g = _gray(img)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return b


# ---------------------------------------------------------------------------- screen-adapted


def estimate_line_pitch(y, lo=10, hi=160, thr=0.4):
    """Text line pitch in px from the vertical autocorrelation of a text-energy row profile.

    Text energy = black + white top-hat with a small kernel (responds to strokes of either
    polarity, not to the smooth glare).  The row profiles of 6 vertical strips are periodic with the
    line pitch; their autocorrelations are summed (strips with more text weigh more) and the
    SMALLEST lag whose peak reaches `thr` x the strongest peak in [lo, hi] px is taken (multiples of
    the pitch, e.g. from blank lines between code blocks, also produce strong peaks).  On the 72 dev
    photos 83% (200 train photos: 84%) of the estimates are within 20% of the true pitch; misses are
    0.65x on prose with paragraph gaps and up to 2x on code (`run_glare.py calib`).
    Returns (pitch, confidence)."""
    small = cv2.resize(y, (y.shape[1] // 2, y.shape[0] // 2), interpolation=cv2.INTER_AREA)
    k = _rect(5)
    th = cv2.morphologyEx(small, cv2.MORPH_TOPHAT, k) + cv2.morphologyEx(small, cv2.MORPH_BLACKHAT, k)
    th = th / (np.percentile(th, 99) + 1e-6)
    h, w = th.shape
    lo2, hi2 = lo // 2, min(hi // 2, h // 3)
    acs = []
    n_strips = 6
    for s in range(n_strips):
        prof = th[:, s * w // n_strips:(s + 1) * w // n_strips].mean(1)
        prof = prof - prof.mean()
        if prof.std() > 1e-6:
            acs.append(np.correlate(prof, prof, 'full')[h - 1:])
    if not acs:
        return 30.0, 0.0
    ac = np.sum(acs, 0)
    ac = ac / (ac[0] + 1e-9)
    seg = ac[lo2:hi2]
    peaks = [i for i in range(1, len(seg) - 1) if seg[i] >= seg[i - 1] and seg[i] >= seg[i + 1] and seg[i] > 0.05]
    if not peaks:
        return 30.0, 0.0
    best = max(seg[i] for i in peaks)
    first = next(i for i in peaks if seg[i] >= thr * best)
    return float((first + lo2) * 2), float(seg[first])


# Output levels.  E in [0, 1] is the displayed content relative to the panel white.  The PSNR
# reference is the clean capture with the phone's OWN auto-exposure, so for 'remeter' the corrected
# content is re-exposed with a highlight/average meter of the form used by phone AE,
#     meter(X) = max(p99.5(X), AE_MEAN_K * mean(X))      (green channel, linear light)
# and the exposure target is read off the photo itself: a camera that meters this way leaves
# meter(photo) = its target (x the unknown EV bias), whatever the scene, so
#     out = E * meter(photo) / meter(E).
# AE_MEAN_K was checked on the train split (experiments/run_glare.py fit-levels).
AE_MEAN_K = 3.0
# upper bound of the intrinsic black/white ratio of a page (dark mode: background/text, light mode:
# stroke/background; key = light mode).  `run_glare.py calib` measures the uncapped estimate on 120
# clean TRAIN captures (no reflections, so no upward bias): the linear-light caps 0.05 / 0.5 are its
# 60th (dark, n=45) / 96th (light, n=75) percentiles.  The ratio depends on the domain it is measured
# in, so the gamma-encoded ablation `screen_srgb` uses R0_CAP_SRGB: the same percentiles of the
# estimate computed on sRGB values (0.258 / 0.695).
R0_CAP = {False: 0.05, True: 0.5}
R0_CAP_SRGB = {False: 0.26, True: 0.70}


def _meter(lin):
    g = lin[..., 1] if lin.ndim == 3 else lin
    sub = g[::4, ::4]
    return max(float(np.percentile(sub, 99.5)), AE_MEAN_K * float(sub.mean()), 1e-4)


def _saturation_mask(img, pitch=30.0):
    """Clipped highlights with no information left: a channel at the top of the range, in blobs
    wider than a text stroke (white text of a dark theme is often clipped too, but it is still
    perfectly legible and must not be erased).  A little dilation covers the JPEG/sharpening ring."""
    sat = (img.max(axis=2) >= 250) if img.ndim == 3 else (img >= 250)
    sat = sat.astype(np.uint8)
    if sat.any():
        k = _odd(max(7, 0.5 * pitch))
        sat = cv2.morphologyEx(sat, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        if sat.any():
            sat = cv2.dilate(sat, np.ones((5, 5), np.uint8))
    return sat.astype(bool)


# Reflections are out of focus (the camera focuses on the screen) and the backlight is smooth, so
# the illumination of a light page cannot fall faster than ~LOG_SLOPE (log units per full-res px).
# Sharper and deeper dips of the background envelope are CONTENT (title bars, header bands, table
# stripes, dark sidebars) and must not be flattened away.  Physically a sigma >= 15 px reflection
# edge of contrast 0.6 falls by up to 0.013/px; a stiffer cone is slightly wrong at such edges but
# bridges content bands much better: on the 72-photo TRAIN-split dev set the mean PSNR was
# 31.3 / 30.9 / 30.1 / 28.8 dB for 0.005 / 0.01 / 0.02 / no limit, so 0.005 is used.
LOG_SLOPE = 0.005


def _cone_envelope(w, slope):
    """Smallest function >= w whose log falls by at most `slope` per px: max_y log w(y) - slope|x-y|
    (grey dilation with a cone, by iterated 3x3 dilations in the log domain).  The cone is smooth,
    so it is computed on a 2x max-pooled copy and combined with the full envelope."""
    lw = np.log(np.maximum(w, 1e-4)).astype(np.float32)
    h, wd = lw.shape
    small = lw[:h // 2 * 2, :wd // 2 * 2].reshape(h // 2, 2, wd // 2, 2).max((1, 3))
    k = np.ones((3, 3), np.uint8)
    sl = 2 * slope
    for it in range(int(min(max(small.shape), 3.0 / sl))):
        nxt = np.maximum(small, cv2.dilate(small, k) - sl)
        if it % 10 == 9 and np.array_equal(nxt, small):
            break
        small = nxt
    cone = cv2.resize(small, (wd, h), interpolation=cv2.INTER_LINEAR)
    return np.exp(np.maximum(lw, cone))


def _core_noise(e, e_bg, pitch, f=2, k=1.5):
    """Noise coring.  Subtracting a bright reflection leaves its shot noise on top of a now dark
    background, where the sRGB curve is steepest: the speckle can dominate the binarisation of
    dark-mode pages.  Small deviations from the local background level are smoothed and shrunk
    with a non-negative garrote whose threshold is k x the local noise std (measured in E on
    background pixels); deviations above 2 thresholds (text strokes) are left untouched."""
    y = _lum(e)
    r = y - e_bg[..., 0]
    r_s = cv2.GaussianBlur(r, (0, 0), 0.8)
    hp = r - cv2.GaussianBlur(r, (0, 0), 1.5)
    bgmask = (np.abs(cv2.GaussianBlur(r, (0, 0), 3.0)) < 0.08).astype(np.float32)
    var, _ = _normconv(_downscale(hp * hp, f), _downscale(bgmask, f), pitch / f)
    tau = k * np.sqrt(_upscale(np.maximum(var, 0), y.shape))
    g = np.clip(1 - (tau / np.maximum(np.abs(r_s), 1e-6)) ** 2, 0, 1)   # non-negative garrote
    dev = cv2.GaussianBlur(e, (0, 0), 0.8) - e_bg
    keep = np.clip(np.abs(r_s) / np.maximum(tau, 1e-6) - 1, 0, 1)[..., None]
    return keep * e + (1 - keep) * (e_bg + dev * g[..., None])


def screen_normalize(img, rec=None, linear=True, additive=True, multiplicative=True, tie_scale=True,
                     clip_handling=True, local_polarity=False, contrast='preserve', levels='remeter',
                     denoise=True, kb_factor=1.1, kd_factor=0.2, slope_limit=True, r0_cap=None, return_fields=False,
                     fill='grow'):
    """Screen-adapted illumination normalisation (see module docstring).  The keyword flags switch
    single components off for the ablation study.  r0_cap: upper bound of the page's black/white
    ratio (None: R0_CAP / R0_CAP_SRGB for the working domain; 1.0 disables it, used by the
    calibration on clean train captures).  fill: what replaces the output around clipped highlights
    -- 'grow' (default, the reported method): the background value over the clipped blob grown by
    ~2 smoothing radii; 'tight': only the clipped pixels themselves; 'none': no fill; 'obs': over
    the grown blob, light pages show the observation relative to the clipped white (strokes that
    were not clipped themselves survive), dark pages keep the background fill."""
    if fill not in ('grow', 'tight', 'none', 'obs'):
        raise ValueError(f'fill={fill!r}')
    rgb = img.astype(np.float32)
    lin = S.srgb_to_lin(img) if linear else rgb / 255.0
    y = _lum(lin)
    h, w = y.shape

    # ---- 2. scale: line pitch -> envelope sizes
    pitch, conf = estimate_line_pitch(y) if tie_scale else (30.0, 1.0)
    pitch = float(np.clip(pitch, 14, 120))
    sat = _saturation_mask(img, pitch) if clip_handling else np.zeros((h, w), bool)
    # Background envelope kernels.  In LIGHT mode the envelope is a closing: it follows bright
    # structures (reflections) exactly whatever their size and only bridges dark valleys narrower
    # than the kernel, so the kernel can be wider than a text row -- then row-high content shading
    # (table stripes, header rows) is not mistaken for illumination.  In DARK mode it is an opening,
    # which CUTS bright structures narrower than the kernel -- the reflections themselves -- so the
    # kernel must stay just above a stroke width.
    k_bg = _odd(kb_factor * pitch)
    k_dk = _odd(max(5, kd_factor * pitch))
    k_txt = _odd(1.3 * pitch)          # sees at least one text line wherever text exists
    sig_bg = 0.25 * pitch              # smoothing of the (blocky) light-mode envelope
    sig_dk = max(1.0, 0.35 * k_dk)     # ... and of the (narrower) dark-mode one
    sig_d = 2.0 * pitch                # the multiplicative backlight term varies slowly

    # work on a 2x downscaled copy for the envelopes (they are smooth), full resolution for output
    f = 2
    ys = _downscale(cv2.GaussianBlur(y, (0, 0), 1.0), f)
    sats = _downscale(sat.astype(np.float32), f) > 0.01
    kb, kd, kt = _rect(k_bg / f), _rect(k_dk / f), _rect(k_txt / f)
    ys_c = np.where(sats, 1.0, ys) if clip_handling else ys

    clo = cv2.morphologyEx(ys_c, cv2.MORPH_CLOSE, kb)   # upper envelope (light-mode background)
    if slope_limit:
        clo = _cone_envelope(clo, LOG_SLOPE * f)
    opn = cv2.morphologyEx(ys_c, cv2.MORPH_OPEN, kd)    # lower envelope (dark-mode background)

    # ---- 3. polarity: the background is the MAJORITY level around text, so the local grey-level
    # distribution of the high-passed image is skewed towards the text: negative skew = dark text on
    # a bright background (light mode), positive = dark mode.  Only windows with text-like (fine
    # scale) energy vote, so that the smooth edges of reflections cannot flip the decision.
    box = (kt[0].size, kt[0].size)
    hp = ys_c - _gblur(ys_c, 0.5 * pitch / f)
    # fine-scale energy, normalised by the shot-noise level sqrt(I) so bright noisy glare is not "text"
    hf = cv2.blur(np.abs(ys_c - cv2.GaussianBlur(ys_c, (0, 0), 1.0)), box)
    hf = hf / np.sqrt(cv2.blur(ys_c, box) + 0.01)
    m1 = cv2.blur(hp, box)
    m2 = cv2.blur(hp * hp, box)
    m3 = cv2.blur(hp * hp * hp, box)
    var = np.maximum(m2 - m1 * m1, 0)
    skew = (m3 - 3 * m1 * m2 + 2 * m1 ** 3) / (var ** 1.5 + 1e-9)
    tw = ((hf > 0.25 * np.percentile(hf, 98)) & ~sats).astype(np.float32)
    tw *= np.clip(np.abs(skew), 0, 1)   # symmetric (noise-like) windows carry no polarity evidence
    glob_skew = float((skew * tw).sum() / tw.sum()) if tw.sum() > 50 else 0.0
    glob_pol = float(np.clip(0.5 - glob_skew, 0, 1))
    if local_polarity:
        sk, den = _normconv(np.clip(skew, -3, 3), tw, 4.0 * pitch / f)
        a = np.clip(den / 0.2, 0, 1)
        sk = a * sk + (1 - a) * glob_skew
        pol = np.clip(0.5 - 1.5 * sk, 0, 1)   # smooth decision, 1 = light mode
    else:
        pol = np.full_like(ys, 1.0 if glob_skew < 0 else 0.0)

    # ---- 4. background envelope (observed everywhere)
    bgd = pol * _gblur(clo, sig_bg / f) + (1 - pol) * _gblur(opn, sig_dk / f)

    # ---- 5. dynamic range D = (e_white - e_black) * B from text contrast against the background
    dark_feat = np.clip(bgd - ys_c, 0, None)          # light mode: text is darker than background
    bright_feat = np.clip(ys_c - bgd, 0, None)        # dark mode: text is brighter
    txt_con = pol * dark_feat + (1 - pol) * bright_feat
    d_raw = cv2.dilate(txt_con, kt)
    dcon = np.percentile(d_raw[~sats] if (~sats).any() else d_raw, 90) + 1e-6
    wt = np.clip((d_raw / dcon - 0.3) / 0.4, 0, 1) * (~cv2.dilate(sats.astype(np.uint8), kt).astype(bool))
    if multiplicative:
        dyn = _fill(d_raw, wt.astype(np.float32), sig_d / f)
    else:
        dyn = np.full_like(ys, float(np.median(d_raw[wt > 0.5])) if (wt > 0.5).any() else dcon)
    dyn = np.maximum(dyn, 0.05 * dcon)

    # ---- 6. intrinsic contrast of the content.  R >= 0 can only RAISE the black/white ratio of the
    # two envelopes, so its low percentile over the text regions (the least-reflected text) estimates
    # the page's own ratio r0: thin lens-blurred strokes never reach the panel black, and a dark-mode
    # background is not black either.  The clean capture keeps that ratio, so 'preserve' keeps it;
    # 'stretch' maps the black envelope to 0 (maximal contrast).
    hi_l = pol * bgd + (1 - pol) * (bgd + dyn)
    lo_l = pol * (bgd - dyn) + (1 - pol) * bgd
    ratio = np.clip(lo_l / np.maximum(hi_l, 1e-4), 0, 1)
    conf_t = (wt > 0.5) & (ratio > 0.005)   # ratio ~ 0 only occurs at content edges (bars, bands)
    light = glob_pol > 0.5
    cap = (R0_CAP if linear else R0_CAP_SRGB)[light] if r0_cap is None else r0_cap
    r0_raw = float(np.percentile(ratio[conf_t], 8)) if conf_t.sum() > 100 else cap
    r0 = min(r0_raw, cap)                   # R >= 0 biases the estimate upwards only -> cap it
    if contrast == 'stretch':
        r0 = 0.0

    # back to full resolution
    pol_f = _upscale(pol, (h, w))
    dyn_f = _upscale(dyn, (h, w))
    # per-channel background envelope so that tinted reflections are removed per channel
    bg_c = []
    for c in range(3):
        ch = _downscale(cv2.GaussianBlur(lin[..., c], (0, 0), 1.0), f)
        if clip_handling:
            ch = np.where(sats, 1.0, ch)
        cl = cv2.morphologyEx(ch, cv2.MORPH_CLOSE, kb)
        if slope_limit:
            cl = _cone_envelope(cl, LOG_SLOPE * f)
        op = cv2.morphologyEx(ch, cv2.MORPH_OPEN, kd)
        bg_c.append(_upscale(pol * _gblur(cl, sig_bg / f) + (1 - pol) * _gblur(op, sig_dk / f), (h, w)))
    bg_c = np.stack(bg_c, -1)
    pl, dl = pol_f[..., None], dyn_f[..., None]
    up = pl * bg_c + (1 - pl) * (bg_c + dl)      # white level  e_white * B + R
    low = pl * (bg_c - dl) + (1 - pl) * bg_c     # black level  e_black * B + R
    if additive:
        e = r0 + (1 - r0) * (lin - low) / dl     # content relative to the panel white
    else:  # multiplicative-only (paper model, R = 0): divide by the white level
        e = lin / np.maximum(up, 1e-4)
    if clip_handling and sat.any() and fill != 'none':
        # information lost: fill with the local background value (white for light, r0 for dark).
        # The envelopes next to the blob are contaminated by it (they saw the clipped value through
        # the smoothing), so the fill is grown by ~2 smoothing radii and feathered.
        if fill == 'tight':  # only pixels that are clipped themselves (unclipped strokes stay)
            clipped = (img.max(axis=2) >= 250) if img.ndim == 3 else (img >= 250)
            wf = (sat & clipped).astype(np.float32)[..., None]
        else:
            grow = _odd(4 * sig_bg)
            m = cv2.dilate(sat.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
            wf = np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(1.0, sig_bg / 2)) * 1.5, 0, 1)[..., None]
        fillv = pl + (1 - pl) * r0
        if fill == 'obs':
            # a real phone clips the page white around a lamp spot while the strokes inside it are
            # still readable: on light pages show the observation against the clipped white (1.0)
            # there instead of erasing it; the envelopes are not used in this region
            fillv = pl * np.clip(lin, 0, 1) + (1 - pl) * r0
        e = wf * fillv + (1 - wf) * e
    if denoise:
        e = _core_noise(e, pl + (1 - pl) * r0, pitch, f)
    # nothing on a dark-mode page is darker than its background (the panel black level is right
    # below it): values under it are shot noise and the dark undershoot halo of the phone's
    # sharpening around bright text, which the normalisation would otherwise turn into black outlines
    e = np.maximum(e, (1 - pl) * r0)
    e = np.clip(e, 0, 1)
    if levels == 'full':
        out_lin = e
    else:
        e_lin = e if linear else S.srgb_to_lin(e * 255)
        out_lin = e_lin * (_meter(S.srgb_to_lin(img)) / _meter(e_lin))
        if not linear:
            out_lin = S.lin_to_srgb(out_lin).astype(np.float32) / 255.0
    out = S.lin_to_srgb(out_lin) if linear else np.clip(out_lin * 255 + 0.5, 0, 255).astype(np.uint8)
    if return_fields:
        return out, dict(pitch=pitch, pitch_conf=conf, polarity=glob_pol, skew=glob_skew, r0=r0, r0_raw=r0_raw,
                         r0_ok=bool(conf_t.sum() > 100), pol=pol_f, dyn=dyn_f,
                         bg=_upscale(bgd, (h, w)), sat=sat, e=e)
    return out


def screen_adapted(img, rec=None):
    return screen_normalize(img)


def screen_adapted_full(img, rec=None):
    """Same normalisation, black envelope -> 0 and white -> 255 (maximal contrast, no re-exposure)."""
    return screen_normalize(img, contrast='stretch', levels='full')


def screen_additive_only(img, rec=None):
    return screen_normalize(img, multiplicative=False)


def screen_mult_only(img, rec=None):
    return screen_normalize(img, additive=False)


def screen_no_denoise(img, rec=None):
    return screen_normalize(img, denoise=False)


def screen_small_kernel(img, rec=None):
    """ablation: background kernel 0.45 x pitch (follows row-high content shading as 'illumination')"""
    return screen_normalize(img, kb_factor=0.45)


def screen_no_slope(img, rec=None):
    """ablation: no slope limit on the light-mode background envelope"""
    return screen_normalize(img, slope_limit=False)


def screen_srgb(img, rec=None):
    return screen_normalize(img, linear=False)


def screen_fixed_scale(img, rec=None):
    return screen_normalize(img, tie_scale=False)


def screen_no_clip(img, rec=None):
    return screen_normalize(img, clip_handling=False)


def screen_local_polarity(img, rec=None):
    """variant: polarity decided locally (mixed light/dark pages); sharp content edges such as title
    bars also cast (wrong) polarity votes, so the default decides once per page"""
    return screen_normalize(img, local_polarity=True)


# POST-HOC variants (added after the test runs, see results/glare/NOTES.md): the dark-mode opening
# kernel 0.2 x pitch (6 px at full resolution for small fonts) is smaller than the bright core of
# dense glyphs such as 'm' and 'w', which are then taken for background and lose their interior.
# A 0.4 x pitch kernel keeps them; the variants were checked on the dev set before the test run.
def screen_adapted_kd04(img, rec=None):
    return screen_normalize(img, kd_factor=0.4)


def screen_adapted_full_kd04(img, rec=None):
    return screen_normalize(img, contrast='stretch', levels='full', kd_factor=0.4)


# Variants of the clipped-highlight fill (Nov 2026).  On a real iPhone photo the default fill erased
# readable text around a lamp spot (results/real/spot_check.csv, img_20261031_224210).  The variants
# are compared on train/dev photos only (experiments/glare_fill_tuning.py), which picks fill_obs;
# see results/glare/NOTES.md 4.8.
def screen_adapted_full_fill_tight(img, rec=None):
    return screen_normalize(img, contrast='stretch', levels='full', fill='tight')


def screen_adapted_full_fill_none(img, rec=None):
    return screen_normalize(img, contrast='stretch', levels='full', fill='none')


def screen_adapted_full_fill_obs(img, rec=None):
    return screen_normalize(img, contrast='stretch', levels='full', fill='obs')


# Lamp-spot fix (Nov 2026): flat 3 x pitch closing instead of the cone envelope, no clip step.
# Selected on train/dev photos only by experiments/glare_spot_tuning.py; see results/glare/NOTES.md 4.9.
def screen_adapted_full_flat(img, rec=None):
    return screen_normalize(img, contrast='stretch', levels='full', kb_factor=3.0, slope_limit=False,
                            clip_handling=False)


# ---------------------------------------------------------------------------- AI: de-glare U-Net


def srgb_to_lin_t(x):
    """torch: sRGB in [0,1] -> linear."""
    import torch
    return torch.where(x <= 0.04045, x / 12.92, ((x.clamp(min=0) + 0.055) / 1.055) ** 2.4)


def lin_to_srgb_t(y):
    """torch: linear -> sRGB in [0,1] (clipped)."""
    import torch
    y = y.clamp(0, 1)
    return torch.where(y <= 0.0031308, 12.92 * y, 1.055 * y.clamp(min=1e-8) ** (1 / 2.4) - 0.055)


HALF_HW = (640, 960)  # half-resolution canvas the network is trained on (edge-padded)


def deglare_features(xh):
    """torch: half-resolution sRGB batch (B,3,640,960) -> network input at 1/8 of full resolution:
    per 4x4 block the mean, MIN and MAX of each channel (local lower / upper envelopes: they tell
    the network the text contrast and the background level that a plain downscale averages away)."""
    import torch
    import torch.nn.functional as F
    return torch.cat([F.avg_pool2d(xh, 4), -F.max_pool2d(-xh, 4), F.max_pool2d(xh, 4)], 1)


def DeglareNet(width=20, version=2):
    """U-Net (5 levels) on the 1/8-resolution envelope features (9 ch) + 2 coordinate channels.
    Outputs the additive field A and the gain field G > 0, 3 channels each, at 1/8 resolution.
    The last layer is zero-initialised so that training starts from (nearly) the identity.

    version 1 (first model): A >= -0.05 and G free at 1/8 resolution (8 px).  The decomposition
        out = (I - A) * G is not identifiable from the loss, and the trained model removed haze
        mostly with a GAIN that varies at the text-line scale (first seen on TEST image glare_0008:
        G ~ 0.17 on the background, ~0.5 near text; on the 18 dark DEV pages the medians are 0.41 /
        0.86, A ~ -0.03): right background level, but unrestored contrast and glow halos.
    version 2 (POST-HOC, prompted by that test image, validated on dev): physically constrained --
        A >= 0 (reflections only ADD light) at 1/8 resolution, and G (backlight fall-off / exposure)
        forced to be smooth: predicted on 8x8-field blocks (64 px at full resolution) and
        interpolated bilinearly.  It still removes haze mostly with G (dev medians 0.63 / 0.85,
        A ~ 0.004) and is not significantly better than version 1 on test."""
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    def block(ci, co):
        # GroupNorm: batches are small (8 screens) and train/eval statistics must not differ
        return nn.Sequential(nn.Conv2d(ci, co, 3, padding=1), nn.GroupNorm(4, co), nn.ReLU(inplace=True),
                             nn.Conv2d(co, co, 3, padding=1), nn.GroupNorm(4, co), nn.ReLU(inplace=True))

    class Net(nn.Module):
        def __init__(self, c, version):
            super().__init__()
            self.version = version
            ch = [c, 2 * c, 4 * c, 6 * c, 8 * c]
            self.enc = nn.ModuleList([block(11, ch[0])] + [block(ch[i - 1], ch[i]) for i in range(1, 5)])
            self.dec = nn.ModuleList([block(ch[i + 1] + ch[i], ch[i]) for i in range(4)])
            self.head = nn.Conv2d(ch[0], 6, 1)
            nn.init.zeros_(self.head.weight)
            nn.init.zeros_(self.head.bias)
            self.register_buffer('a0', F.softplus(torch.tensor(-3.0)))

        def forward(self, x):
            b, _, h, w = x.shape
            yy = torch.linspace(-1, 1, h, device=x.device).view(1, 1, h, 1).expand(b, 1, h, w)
            xx = torch.linspace(-1, 1, w, device=x.device).view(1, 1, 1, w).expand(b, 1, h, w)
            z = torch.cat([x, xx, yy], 1)
            skips = []
            for i, e in enumerate(self.enc):
                z = e(z if i == 0 else F.max_pool2d(z, 2))
                skips.append(z)
            for i in reversed(range(4)):
                z = F.interpolate(z, size=skips[i].shape[-2:], mode='bilinear', align_corners=False)
                z = self.dec[i](torch.cat([z, skips[i]], 1))
            o = self.head(z)
            if self.version == 1:
                a = F.softplus(o[:, :3] - 3.0) - self.a0   # additive offset (linear light), 0 at init
                g = torch.exp(o[:, 3:].clamp(-3, 3))       # multiplicative gain, 1 at init
                return a, g
            a = F.softplus(o[:, :3] - 5.0)                 # A >= 0 (~0.007 at init)
            lg = F.avg_pool2d(o[:, 3:], 8, ceil_mode=True)  # smooth gain: 64 px blocks ...
            lg = F.interpolate(lg, size=(h, w), mode='bilinear', align_corners=False)  # ... interpolated
            return a, torch.exp(lg.clamp(-3, 3))

    return Net(width, version)


_NETS = {}
WEIGHTS = os.path.join(ROOT, 'models', 'deglare_net.pt')          # final model (version 2)
WEIGHTS_V1 = os.path.join(ROOT, 'models', 'deglare_net_v1.pt')    # first model (version 1), kept for the report


def _load_net(path=None):
    """Lazily load trained weights once per process (CPU inference, 2 threads)."""
    path = path or os.environ.get('DEGLARE_WEIGHTS', WEIGHTS)
    if path not in _NETS:
        import torch
        torch.set_num_threads(2)
        ck = torch.load(path, map_location='cpu')
        net = DeglareNet(ck.get('width', 20), ck.get('version', 1))
        net.load_state_dict(ck['state'])
        net.eval()
        _NETS[path] = net
    return _NETS[path]


def deglare_fields(img, smooth=0.0, weights=None):
    """Run the network; returns full-resolution (A, G) fields (linear light, per channel).
    smooth > 0: Gaussian smoothing of the fields with that sigma (full-resolution px) before they
    are applied (G in the log domain).  Tried on the dev set for the version-1 model (sigma 8-64 px):
    it did not fix that model's dark-mode failure, so it is not used."""
    import torch
    net = _load_net(weights)
    h, w = img.shape[:2]
    # the network was trained on 1920 px wide rectified screens: other inputs (e.g. SmartDoc-QA
    # photos) are resized to that width first -- the fields are smooth, so this loses nothing
    src = img if w == 1920 else cv2.resize(img, (1920, max(8, int(round(h * 1920 / w)))), interpolation=cv2.INTER_AREA)
    hs, ws = src.shape[:2]
    # identical preprocessing to the training cache: INTER_AREA half resolution, edge-padded canvas
    half = cv2.resize(src, (ws // 2, hs // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    hh, wh = half.shape[:2]
    half = np.pad(half, ((0, max(0, HALF_HW[0] - hh)), (0, max(0, HALF_HW[1] - wh)), (0, 0)), mode='edge')
    with torch.no_grad():
        x = torch.from_numpy(half).permute(2, 0, 1)[None]
        a, g = net(deglare_features(x))
    hq, wq = hh // 4, wh // 4
    a = a[0].permute(1, 2, 0).numpy()[:hq, :wq]
    g = g[0].permute(1, 2, 0).numpy()[:hq, :wq]
    if smooth > 0:  # the fields live at 1/8 of the 1920 px working width
        s = smooth / 8.0
        a = cv2.GaussianBlur(a, (0, 0), s)
        g = np.exp(cv2.GaussianBlur(np.log(np.maximum(g, 1e-4)), (0, 0), s))
    return _upscale(a, (h, w)), _upscale(g, (h, w))


def ai_deglare(img, rec=None):
    """AI method: out = (I_lin - A) * G with the U-Net fields, applied at full resolution."""
    a, g = deglare_fields(img)
    lin = S.srgb_to_lin(img)
    return S.lin_to_srgb((lin - a) * g)


def ai_deglare_v1(img, rec=None):
    """The first (version 1, unconstrained output) model -- reported for comparison only."""
    a, g = deglare_fields(img, weights=WEIGHTS_V1)
    return S.lin_to_srgb((S.srgb_to_lin(img) - a) * g)


# ---------------------------------------------------------------------------- oracle


def oracle_ref(img, rec):
    """Upper bound: the clean reference capture itself (reads rec, hence 'oracle')."""
    return rec['ref']

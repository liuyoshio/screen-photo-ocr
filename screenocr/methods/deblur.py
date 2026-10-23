"""Deblurring of smartphone photos of screens (Member B: defocus + camera shake).

Every public method follows the evalkit enhancement contract

    enhance(img_rgb, rec) -> uint8 image with the same HxW as img_rgb

where img_rgb is the oracle-rectified screen image (1920 px wide). Blind methods never read `rec`;
only the `oracle_*` method uses it (true PSF + true corners for the camera->rectified PSF mapping).

Methods (see results/blur/NOTES.md for the full discussion)
  unsharp              unsharp masking of the luminance (simplest conventional baseline)
  blind_cep_wiener     UNADAPTED classical blind deconvolution: a parametric PSF (defocus disk or
                       linear motion) estimated from the cepstrum of the log power spectrum, then
                       Wiener filtering (skimage.restoration.wiener)
  blind_cep_rl         same PSF estimate, Richardson-Lucy (skimage.restoration.richardson_lucy)
  text_l0              Pan et al., "Deblurring text images via L0-regularized intensity and
                       gradient prior", CVPR 2014, as published: raw-intensity L0 prior,
                       coarse-to-fine kernel estimation with half-quadratic splitting (HQS) and FFT
                       solvers, TV + L0 "ringing removal" final deconvolution
  text_l0_tuned        CONTROL for the adaptation (not screen-specific): text_l0 with only generic
                       changes, i.e. its final-step weights re-tuned on the same 24 train photos as
                       text_l0_adapted and the same mild-blur gate, see `PAN_TUNED`
  text_l0_adapted      the same algorithm modified for screens (polarity / background-referenced,
                       contrast-normalised intensity prior; clipped-pixel handling; linear light;
                       glyph-friendly final deconvolution; mild-blur gate), see `ADAPTED`
  text_l0_adapted_nopol    ablation: text_l0_adapted without the polarity handling (weights of
                       text_l0_adapted, so it is not re-tuned for the raw domain)
  text_l0_adapted_nopol_rt ablation re-tuned: the same, with the final intensity weight re-tuned
                       on the 24 train photos for the domain without polarity, see `NOPOL_RT`
  text_l0_adapted_ocrsel   text_l0_adapted + blind fallback to the input when Tesseract is more
                       confident on it (puts the evaluation engine in the selection loop)
  ai_deblur            small NAFNet-style residual network trained on data/synth/train/blur
                       (experiments/train_deblur.py, weights models/deblur_net.pt)
  oracle_wiener        non-blind Wiener with the true PSF (a non-blind reference with one global NSR,
                       NOT an upper bound: blind Richardson-Lucy beats it on heavy defocus)
  oracle_rl            non-blind Richardson-Lucy with the true PSF (second non-blind reference)
  oracle_l0            the final L0 step of text_l0_adapted with the true PSF instead of the blind
                       kernel (separates kernel errors from final-step errors; no gate)

Environment: $DEBLUR_KLOG (save blind kernels for the analysis), $DEBLUR_KCACHE (memo of the L0
kernel stage, keyed by a hash of the kernel-stage source code + the exact crop data),
$DEBLUR_DEVICE / $DEBLUR_THREADS (network inference device / CPU threads).

All deconvolutions run on the luminance channel; the luminance change is added back to the RGB
channels (colour is kept, cost is 1/3 of per-channel deconvolution; OCR and PSNR/SSIM use luminance).
"""
import math
import os
from dataclasses import dataclass, replace

import cv2
import numpy as np
from scipy import fft as sfft

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------- colour / domain helpers

_LUMA = np.array([0.299, 0.587, 0.114], np.float32)  # same weights as cv2.COLOR_RGB2GRAY


def _gray(img):
    """uint8 RGB (or gray) -> float32 luminance in [0, 1]."""
    f = img.astype(np.float32) / 255.0
    return f if f.ndim == 2 else f @ _LUMA


def _recolor(img, g_old, g_new):
    """Add the luminance change g_new - g_old (both [0,1]) to every channel of the uint8 input."""
    d = (g_new - g_old) * 255.0
    out = img.astype(np.float32) + (d if img.ndim == 2 else d[..., None])
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def srgb_to_lin(s):
    s = np.clip(s, 0, 1)
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(y):
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055).astype(np.float32)


# ---------------------------------------------------------------- FFT helpers


def _rfft2(a):
    return sfft.rfft2(a, workers=1)


def _irfft2(a, shape):
    return sfft.irfft2(a, s=shape, workers=1)


def psf2otf(k, shape):
    """Transfer function (rfft2 layout) of kernel k for circular convolution on an image of `shape`."""
    pad = np.zeros(shape, np.float32)
    kh, kw = k.shape
    pad[:kh, :kw] = k
    pad = np.roll(pad, (-(kh // 2), -(kw // 2)), axis=(0, 1))
    return _rfft2(pad)


def otf2psf(F, shape, ksz):
    """Inverse of psf2otf: the ksz-sized centred kernel whose transfer function is F."""
    a = _irfft2(F, shape)
    a = np.roll(a, (ksz[0] // 2, ksz[1] // 2), axis=(0, 1))
    return a[:ksz[0], :ksz[1]]


_GRAD_CACHE = {}


def _grad_otfs(shape):
    """Transfer functions of the forward differences x[i, j+1] - x[i, j] and x[i+1, j] - x[i, j]."""
    if shape not in _GRAD_CACHE:
        dx = np.zeros(shape, np.float32)
        dx[0, 0], dx[0, -1] = -1, 1
        dy = np.zeros(shape, np.float32)
        dy[0, 0], dy[-1, 0] = -1, 1
        Dx, Dy = _rfft2(dx), _rfft2(dy)
        _GRAD_CACHE.clear()  # one image size at a time is enough (keeps memory bounded)
        _GRAD_CACHE[shape] = (Dx, Dy, (np.abs(Dx) ** 2 + np.abs(Dy) ** 2).astype(np.float32))
    return _GRAD_CACHE[shape]


def _grad(x):
    return np.roll(x, -1, 1) - x, np.roll(x, -1, 0) - x


def _grad_t(gx, gy):
    """Adjoint of _grad (spatial form of conj(Dx) F(gx) + conj(Dy) F(gy): one FFT instead of two)."""
    return (np.roll(gx, 1, 1) - gx) + (np.roll(gy, 1, 0) - gy)


def _pad(y, p):
    """Reflect-pad by >= p px (up to an FFT-friendly size) and taper the outer half of the band
    towards the mean, so the circular boundary of the FFT solvers has no jump. Returns the padded
    image and the slice that recovers the original area."""
    H, W = y.shape
    Hp = sfft.next_fast_len(H + 2 * p, real=True)
    Wp = sfft.next_fast_len(W + 2 * p, real=True)
    pads = ((p, Hp - H - p), (p, Wp - W - p))
    yp = np.pad(y, pads, mode='reflect').astype(np.float32)
    t = max(p // 2, 1)

    def ramp(n, a, b):  # weight 0 at the outer edges, 1 everywhere but the outer t px
        w = np.ones(n, np.float32)
        r = 0.5 - 0.5 * np.cos(np.pi * np.arange(t) / t)
        w[:t] = r
        w[n - t:] = r[::-1]
        return w

    w = np.outer(ramp(Hp, *pads[0]), ramp(Wp, *pads[1]))
    m = float(y.mean())
    yp = w * yp + (1 - w) * m
    return yp, (slice(p, p + H), slice(p, p + W))


def _conv_fft(x, k):
    """Circular convolution of a (padded) image with kernel k."""
    return _irfft2(_rfft2(x) * psf2otf(k, x.shape), x.shape)


# ---------------------------------------------------------------- non-blind deconvolution


def wiener_deconv(y, k, nsr, reg='lap'):
    """Wiener / Tikhonov deconvolution X = K* Y / (|K|^2 + nsr R); R = |grad|^2 ('lap') or 1."""
    p = 2 * max(k.shape) + 8
    yp, crop = _pad(y, p)
    K = psf2otf(k, yp.shape)
    R = _grad_otfs(yp.shape)[2] if reg == 'lap' else 1.0
    X = np.conj(K) * _rfft2(yp) / (np.abs(K) ** 2 + nsr * R)
    return _irfft2(X, yp.shape)[crop]


def tv_deconv(y, k, lam, mu0=1e-2, mu_max=1e2, steps=12):
    """Anisotropic-TV deconvolution min ||k*x-y||^2 + lam |grad x|_1 by HQS (soft shrinkage + FFT)."""
    Dx, Dy, DD = _grad_otfs(y.shape)
    K = psf2otf(k, y.shape)
    KK = np.abs(K) ** 2
    KtY = np.conj(K) * _rfft2(y)
    x = y.copy()
    for mu in np.geomspace(mu0, mu_max, steps):
        gx, gy = _grad(x)
        th = lam / (2 * mu)
        gx = np.sign(gx) * np.maximum(np.abs(gx) - th, 0)
        gy = np.sign(gy) * np.maximum(np.abs(gy) - th, 0)
        num = KtY + mu * _rfft2(_grad_t(gx, gy))
        x = _irfft2(num / (KK + mu * DD), y.shape)
    return x


def l0_deconv(y, k, lam_g, lam_p=0.0, kappa=2.0, mu_max=1e5, beta_max=8.0, valid=None, hi=None):
    """L0 intensity + gradient deconvolution (Pan et al. 2014, Alg. 1, joint HQS schedule):

        min_x ||k*x - y||^2 + lam_p ||x||_0 + lam_g ||grad x||_0

    u = x where x^2 >= lam_p/beta (else 0),  g = grad x where |grad x|^2 >= lam_g/mu (else 0),
    x from the FFT normal equations. `valid` (bool mask, optional) marks observations that obey the
    linear model; invalid ones (clipped pixels) are imputed every iteration with the model prediction
    k*x, and pixels clipped high (`hi`) with max(k*x, y) since the true value is >= the clipped one."""
    Dx, Dy, DD = _grad_otfs(y.shape)
    K = psf2otf(k, y.shape)
    Kc = np.conj(K)
    KK = (np.abs(K) ** 2).astype(np.float32)
    KtY = Kc * _rfft2(y)
    x = y.copy()
    mu = 2 * lam_g
    beta = 2 * lam_p
    while mu < mu_max:
        if valid is not None:
            kx = _irfft2(K * _rfft2(x), y.shape)
            ye = np.where(valid, y, np.where(hi, np.maximum(kx, y), kx)) if hi is not None else np.where(valid, y, kx)
            KtY = Kc * _rfft2(ye.astype(np.float32))
        num = KtY
        den = KK + mu * DD
        if lam_p > 0:
            u = np.where(x * x >= lam_p / beta, x, 0).astype(np.float32)
            num = num + beta * _rfft2(u)
            den = den + beta
        gx, gy = _grad(x)
        t = gx * gx + gy * gy < lam_g / mu
        gx[t] = 0
        gy[t] = 0
        num = num + mu * _rfft2(_grad_t(gx, gy))
        x = _irfft2(num / den, y.shape)
        mu *= kappa
        if lam_p > 0:
            beta = min(beta * kappa, beta_max)
    return x


# ---------------------------------------------------------------- 1. unsharp masking


def unsharp(img, rec=None, sigma=1.0, amount=0.3):
    """Classic unsharp masking of the luminance: g + amount * (g - G_sigma * g). Defaults = best of a
    sigma {1, 2} x amount {0.3, 0.8, 1.5} grid on 24 train photos (results/blur/tuning/unsharp.csv):
    every stronger setting raised the Tesseract CER (sharpening also amplifies noise / JPEG blocks)."""
    g = _gray(img)
    g2 = g + amount * (g - cv2.GaussianBlur(g, (0, 0), sigma))
    return _recolor(img, g, g2)


# ---------------------------------------------------------------- 5. oracle (true PSF)


def rect_jacobian(rec):
    """2x2 Jacobian d(rectified xy)/d(camera xy) of the oracle rectification at the screen centre."""
    rw, rh = rec['rect_size']
    c = np.asarray(rec['meta']['corners'], np.float32)
    dst = np.float32([[0, 0], [rw, 0], [rw, rh], [0, rh]])
    Hm = cv2.getPerspectiveTransform(c, dst)
    pc = np.linalg.inv(Hm) @ np.array([rw / 2, rh / 2, 1.0])
    pc = pc[:2] / pc[2]

    def f(p):
        q = Hm @ np.array([p[0], p[1], 1.0])
        return q[:2] / q[2]

    e = 0.5
    return np.stack([(f(pc + [e, 0]) - f(pc - [e, 0])) / (2 * e), (f(pc + [0, e]) - f(pc - [0, e])) / (2 * e)], 1)


def warp_psf(k, J):
    """Map a camera-space PSF to rectified space: k_r(w) ~ k(J^-1 w) (local affine model of the
    rectifying homography; the screen is ~1920/(fill*2400) ~ 0.95-1.1x rescaled)."""
    n = k.shape[0]
    s = np.linalg.svd(J, compute_uv=False).max()
    m = int(math.ceil(n * s)) + 2
    m += (m + 1) % 2
    cs, cd = (n - 1) / 2, (m - 1) / 2
    M = np.c_[J, np.array([cd, cd]) - J @ np.array([cs, cs])].astype(np.float64)
    kr = cv2.warpAffine(k.astype(np.float32), M, (m, m), flags=cv2.INTER_LINEAR, borderValue=0)
    kr = np.clip(kr, 0, None)
    return kr / kr.sum()


ORACLE_NSR = 0.1  # best Tesseract CER of nsr {3e-3, 1e-2, 3e-2, 0.1, 0.3} on 24 train photos
                  # (results/blur/tuning/oracle_wiener_ocr*.csv; also the best PSNR): the photos are noisy
ORACLE_LINEAR = True


def oracle_psf(rec):
    """True PSF (lens + defocus/shake, camera space) mapped to rectified space."""
    return warp_psf(np.asarray(rec['psf'], np.float32), rect_jacobian(rec))


def oracle_wiener(img, rec, nsr=None, linear=None):
    """Non-blind Wiener (Laplacian-regularised) deconvolution with the TRUE PSF, in linear light.
    A reference for what a correct PSF is worth to a *linear* filter with one global NSR; it is not
    an upper bound (the NSR is a compromise over all blur kinds, and other estimators can beat it)."""
    nsr = ORACLE_NSR if nsr is None else nsr
    linear = ORACLE_LINEAR if linear is None else linear
    k = oracle_psf(rec)
    g = _gray(img)
    y = srgb_to_lin(g) if linear else g
    x = wiener_deconv(y, k, nsr)
    return _recolor(img, g, lin_to_srgb(x) if linear else x)


ORACLE_RL_ITERS = 40    # best Tesseract CER on the 24 train tuning photos (tuning/oracle_rl_ocr*.csv): linear light,
ORACLE_RL_LINEAR = True  # iterations 10 / 20 / 40 / 80 -> 0.197 / 0.167 / 0.166 / 0.309 (sRGB: 0.243 / 0.222 / 0.177)


def oracle_rl(img, rec, iters=None, linear=None):
    """Non-blind Richardson-Lucy (skimage, the same implementation as blind_cep_rl) with the TRUE PSF.
    Non-negativity and early stopping regularise differently from Wiener (no global NSR); it is the
    non-blind counterpart of the cepstral RL method."""
    from skimage.restoration import richardson_lucy
    iters = ORACLE_RL_ITERS if iters is None else iters
    linear = ORACLE_RL_LINEAR if linear is None else linear
    k = oracle_psf(rec)
    g = _gray(img)
    y = srgb_to_lin(g) if linear else g
    p = 2 * max(k.shape) + 8
    yp, crop = _pad(y, p)
    x = richardson_lucy(np.clip(yp, 1e-4, 1).astype(np.float64), k.astype(np.float64), num_iter=iters)[crop]
    x = x.astype(np.float32)
    return _recolor(img, g, lin_to_srgb(x) if linear else x)


# ---------------------------------------------------------------- 2. classical parametric blind deconvolution
#
# Cepstral blur identification (Cannon 1976; Rom 1977; Moghaddam & Jamzad 2007): the OTF zeros of a
# defocus disk (Bessel rings, spacing ~1/(2R)) or of a linear motion streak (sinc lines, spacing 1/L)
# make the log power spectrum periodic, which shows up as a negative cepstral peak at quefrency ~2R
# (ring) or L (a point in the motion direction). Used here WITHOUT screen-specific changes.

_CEP_R = np.arange(1, 30.01, 0.5)
_CEP_T = np.deg2rad(np.arange(0, 180, 2.0))
# decision / calibration constants, fitted on 60 TRAIN photos (experiments/run_blur.py tune cep:
# results/blur/tuning/cep_grid.csv; defocus radius / ring radius median 0.49, theory 0.5)
CEP = dict(motion_aniso=1.8, motion_rmin=6.0, defocus_scale=0.5, motion_scale=1.0, min_radius=0.8)


def _log_power_spectrum(g, n=256, step=128):
    """Welch estimate of the log power spectrum (Hann-windowed n x n tiles, 50% overlap)."""
    H, W = g.shape
    win = np.outer(np.hanning(n), np.hanning(n)).astype(np.float32)
    acc, cnt = np.zeros((n, n), np.float64), 0
    for y0 in range(0, H - n + 1, step):
        for x0 in range(0, W - n + 1, step):
            t = g[y0:y0 + n, x0:x0 + n]
            acc += np.abs(sfft.fft2((t - t.mean()) * win, workers=1)) ** 2
            cnt += 1
    P = acc / max(cnt, 1)
    return np.log(P + 1e-4 * P.mean())


def cepstrum_features(g):
    """Polar cepstrum features: (radial-mean minimum r, depth), (anisotropic minimum r, angle, score)."""
    from scipy.ndimage import map_coordinates
    C = np.fft.fftshift(np.real(sfft.ifft2(_log_power_spectrum(g), workers=1)))
    c = C.shape[0] // 2
    R, T = np.meshgrid(_CEP_R, _CEP_T, indexing='ij')
    P = map_coordinates(C, [c + R * np.sin(T), c + R * np.cos(T)], order=1)  # [radius, angle], y down
    a = P.mean(1)
    sel = (_CEP_R >= 2) & (_CEP_R <= 14)
    r_def = float(_CEP_R[sel][np.argmin(a[sel])])
    depth = float((np.median(a[sel]) - a[sel].min()) / (np.abs(a[sel]).mean() + 1e-9))
    sel2 = (_CEP_R >= 3) & (_CEP_R <= 24)
    Q = P[sel2] - a[sel2, None]  # anisotropic part: a linear streak gives a point, a disk a ring
    i, j = np.unravel_index(np.argmin(Q), Q.shape)
    score = float(-Q[i, j] / (P[sel2][i].std() + 1e-9))
    return {'r_def': r_def, 'depth': depth, 'r_mot': float(_CEP_R[sel2][i]), 'theta': float(_CEP_T[j]),
            'aniso': score}


def linear_motion_psf(length, theta):
    """Linear motion streak of `length` px along angle theta (image coords, y down)."""
    from ..simulate import motion_psf
    return motion_psf(None, max(length, 1.0), linear=True, angle=theta)


def blind_cep_psf(img, return_info=False):
    """Blind parametric PSF: linear motion if the cepstrum has a strong directional dip, else a disk."""
    from ..simulate import disk_psf
    g = _gray(img)
    f = cepstrum_features(g)
    if f['aniso'] > CEP['motion_aniso'] and f['r_mot'] >= CEP['motion_rmin']:
        k = linear_motion_psf(CEP['motion_scale'] * f['r_mot'], f['theta'])
        f['kind'] = 'motion'
    else:
        r = CEP['defocus_scale'] * f['r_def']
        k = disk_psf(r) if r >= CEP['min_radius'] else np.ones((1, 1), np.float32)
        f['kind'] = 'defocus'
    return (k.astype(np.float32), f) if return_info else k.astype(np.float32)


CEP_BALANCE = 1.0  # Wiener balance (skimage): best train CER of {0.02, 0.1, 0.3, 1, 3} on the 24 tuning photos
                   # (tuning/cep_wiener_ocr.csv, cep_wiener_ocr3.csv: 0.661 / 0.607 / 0.595 / 0.571 / 0.615). The
                   # first grid stopped at 0.3 (its edge); the grid was extended after the audit and the test
                   # run repeated once with 1.0. Note: the motion/defocus decision (CEP motion_aniso) is in
                   # practice "always disk": on train it is right 48 % of the time vs 47 % for never-motion
CEP_RL_ITERS = 20


def blind_cep_wiener(img, rec=None, balance=None):
    """UNADAPTED classical blind deconvolution: cepstral PSF identification + skimage Wiener."""
    from skimage.restoration import wiener
    k = blind_cep_psf(img)
    _log_kernel(img, 'blind_cep', k)
    g = _gray(img)
    if k.size == 1:
        return img.copy()
    p = 2 * max(k.shape) + 8
    yp, crop = _pad(g, p)
    x = wiener(yp.astype(np.float64), k.astype(np.float64), CEP_BALANCE if balance is None else balance)[crop]
    return _recolor(img, g, x.astype(np.float32))


def blind_cep_rl(img, rec=None, iters=None):
    """Same blind PSF, Richardson-Lucy deconvolution (skimage)."""
    from skimage.restoration import richardson_lucy
    k = blind_cep_psf(img)
    g = _gray(img)
    if k.size == 1:
        return img.copy()
    p = 2 * max(k.shape) + 8
    yp, crop = _pad(g, p)
    x = richardson_lucy(np.clip(yp, 1e-4, 1).astype(np.float64), k.astype(np.float64),
                        num_iter=CEP_RL_ITERS if iters is None else iters)[crop]
    return _recolor(img, g, x.astype(np.float32))


# ---------------------------------------------------------------- 3. L0 text deblurring (Pan et al. 2014)


@dataclass(frozen=True)
class L0Cfg:
    """Configuration of the L0 text deblurring pipeline. Defaults = Pan et al. 2014 as published."""
    kdomain: str = 'srgb'    # kernel stage domain: 'srgb' (published: raw sRGB intensities), 'linear'
                             # (raw linear light) or 'screen' (polarity detection: dark-mode pages are
                             # processed in linear light with the background mapped to 0; light-mode pages
                             # keep the published raw-sRGB domain unchanged). NOTE: on our light pages
                             # NEITHER tone is near 0 in sRGB (photographed white ~0.55, text 0.2-0.4), so
                             # the published intensity prior is almost inactive there; 'screen_sym' and
                             # 'screen_symn' are post-test FUTURE-WORK variants (train-only experiment, not
                             # used by any evaluated method) that also background-reference light pages:
                             # (bg - y) in linear light, without / with division by the text contrast
    linear: bool = False     # screen, final stage: deconvolve in linear light (blur precedes the gamma)
    sat: bool = False        # screen: clipped pixels excluded from the kernel data term and imputed
    final_polarity: bool = False  # screen, final stage: background -> 0 (intensity prior removes halos)
    final_norm: bool = False      # screen, final stage: thresholds relative to the text contrast
    final: str = 'pan'       # final non-blind step: 'pan' (TV + L0 ringing removal) | 'l0' | 'tv' | 'wiener'
    gate: float = 0.0        # "mild-blur gate": keep the input if the kernel's radius of gyration is below
                             # this (px). At 2.5 px it also skips correctly estimated mild blur (true radius
                             # of defocus 2.5 px ~2.1, shake 5 px ~1.8), not only sharp inputs
    consistency: float = 0.0  # screen: re-estimate on a 2nd disjoint text crop; if the two kernels agree
                              # less than this (NCC), keep the more compact one (blur is uniform on a
                              # frontal screen, so disagreement flags a failed estimate)
    ksize: int = 27          # kernel support (user parameter in Pan's code; the true PSFs are <= 25 px)
    lam_pix: float = 4e-3    # intensity L0 weight (kernel estimation), published value
    lam_grad: float = 4e-3   # gradient L0 weight (kernel estimation), published value
    gamma: float = 2.0       # kernel L2 weight, published value
    iters: int = 5           # latent/kernel alternations per pyramid level, published value
    crop: int = 512          # kernel estimated on the most text-rich crop (speed; Hu & Yang 2012 idea)
    lam_tv: float = 1e-3     # 'pan' final: TV weight (published)
    lam_l0: float = 5e-4     # 'pan'/'l0' final: L0-gradient weight (published)
    lam_l0_pix: float = 0.0  # 'l0' final: intensity weight (prior domain)
    nsr: float = 3e-3        # 'wiener' final


def estimate_polarity(g):
    """Background level (histogram mode), text polarity (+1: bright text on a dark background, i.e.
    dark mode; -1: dark text on a light background) and text contrast |text - background|."""
    s = g[::2, ::2].ravel()
    h = np.histogram(s, 256, (0, 1))[0].astype(np.float32)
    h = np.convolve(h, np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2), mode='same')
    bg = (np.argmax(h) + 0.5) / 256
    lo, hi = np.percentile(s, [0.5, 99.5])
    thr = 0.1 * max(hi - lo, 1e-3)
    d = s - bg
    up, dn = d[d > thr].sum(), -d[d < -thr].sum()  # "ink mass" on either side of the background
    pol = 1 if up > dn else -1
    contrast = max((hi - bg) if pol > 0 else (bg - lo), 0.05)
    return float(bg), pol, float(contrast)


def clipped_mask(img):
    """Pixels outside the linear range of the sensor/ISP (any channel >= 250 or luminance <= 2),
    dilated by 2 px (JPEG ringing around them). Returns (invalid, clipped_high)."""
    a = img if img.ndim == 3 else img[..., None]
    hi = (a >= 250).any(-1)
    lo = (a <= 2).all(-1)
    ker = np.ones((5, 5), np.uint8)
    return cv2.dilate((hi | lo).astype(np.uint8), ker) > 0, cv2.dilate(hi.astype(np.uint8), ker) > 0


def select_crop(g, size, invalid=None, avoid=None):
    """Top-left corner of the size x size window with the highest density of strong edges
    (and few clipped pixels): text-rich regions constrain the kernel best. `avoid` = a previous
    (y0, x0, size) window that the new one must not overlap (second, independent crop)."""
    H, W = g.shape
    size = min(size, H, W)
    s = 4
    gs = cv2.resize(g, (W // s, H // s), interpolation=cv2.INTER_AREA)
    e = np.hypot(cv2.Sobel(gs, cv2.CV_32F, 1, 0), cv2.Sobel(gs, cv2.CV_32F, 0, 1))
    e = np.minimum(e, np.percentile(e, 99) + 1e-6)
    if invalid is not None:
        bad = cv2.resize(invalid.astype(np.float32), (W // s, H // s), interpolation=cv2.INTER_AREA)
        e = e - 4 * bad * e.max()
    w = size // s
    dens = cv2.blur(e, (w, w), borderType=cv2.BORDER_CONSTANT)
    h0, w0 = w // 2, w // 2
    dens = dens[h0:gs.shape[0] - (w - h0) + 1, w0:gs.shape[1] - (w - w0) + 1]
    if dens.size == 0:
        return 0, 0, size
    if avoid is not None:
        ay, ax, _ = avoid
        yy, xx = np.mgrid[0:dens.shape[0], 0:dens.shape[1]]
        dens = np.where((np.abs(yy * s - ay) < size) & (np.abs(xx * s - ax) < size), -np.inf, dens)
        if not np.isfinite(dens).any():
            return avoid
    i, j = np.unravel_index(np.argmax(dens), dens.shape)
    return min(i * s, H - size), min(j * s, W - size), size


def _salient_grad(x, ksz, thr):
    """Keep only salient latent gradients (Cho & Lee 2009 rule used in Pan's code): the threshold is
    chosen so every one of 4 orientation bins keeps >= max(20 %, 2*ksz) pixels; it then decays 1/1.1."""
    px, py = _grad(x)
    pm = px * px + py * py
    if thr is None:
        ang = np.mod(np.arctan2(py, px), np.pi)
        b = np.minimum((ang / (np.pi / 4)).astype(int), 3)
        ts = []
        for i in range(4):
            v = pm[b == i]
            if v.size:
                n = max(0.2 * v.size, 2 * ksz)
                ts.append(np.partition(v, max(v.size - int(n), 0))[max(v.size - int(n), 0)])
        thr = float(min(ts)) if ts else 0.0
    else:
        thr = thr / 1.1
    m = pm < thr
    while m.all() and thr > 1e-12:
        thr *= 0.81
        m = pm < thr
    px[m] = 0
    py[m] = 0
    return px, py, thr


def _estimate_psf(bx, by, lx, ly, gamma, ksz, W=None, iters=20):
    """min_k ||lx*k - bx||_W^2 + ||ly*k - by||_W^2 + gamma ||k||^2 on a ksz support by conjugate
    gradients with FFT operators (Pan's estimate_psf); W = per-pixel weights (None: all ones)."""
    shape = bx.shape
    Lx, Ly = _rfft2(lx), _rfft2(ly)
    if W is None:
        Mf = (np.abs(Lx) ** 2 + np.abs(Ly) ** 2).astype(np.float32)
        b = otf2psf(np.conj(Lx) * _rfft2(bx) + np.conj(Ly) * _rfft2(by), shape, ksz)

        def A(k):
            return otf2psf(Mf * psf2otf(k, shape), shape, ksz) + gamma * k
    else:
        b = otf2psf(np.conj(Lx) * _rfft2(W * bx) + np.conj(Ly) * _rfft2(W * by), shape, ksz)

        def A(k):
            K = psf2otf(k, shape)
            rx = W * _irfft2(Lx * K, shape)
            ry = W * _irfft2(Ly * K, shape)
            return otf2psf(np.conj(Lx) * _rfft2(rx) + np.conj(Ly) * _rfft2(ry), shape, ksz) + gamma * k

    k = np.full(ksz, 1.0 / (ksz[0] * ksz[1]), np.float32)
    r = b - A(k)
    p = r.copy()
    rs = float((r * r).sum())
    for _ in range(iters):
        Ap = A(p)
        alpha = rs / max(float((p * Ap).sum()), 1e-20)
        k = k + alpha * p
        r = r - alpha * Ap
        rs_new = float((r * r).sum())
        if rs_new < 1e-10:
            break
        p = r + (rs_new / rs) * p
        rs = rs_new
    k[k < 0.05 * k.max()] = 0
    return k / max(k.sum(), 1e-12)


def _prune_kernel(k):
    """Remove isolated kernel blobs: 8-connected components holding < 10 % of the mass (Pan)."""
    n, lab = cv2.connectedComponents((k > 0).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if k[lab == i].sum() < 0.1:
            k[lab == i] = 0
    k = np.clip(k, 0, None)
    return k / max(k.sum(), 1e-12)


def _center_kernel(k):
    """Shift the kernel so its centre of mass is at the centre (Pan's adjust_psf_center)."""
    yy, xx = np.mgrid[0:k.shape[0], 0:k.shape[1]]
    s = k.sum()
    cy, cx = (k * yy).sum() / s, (k * xx).sum() / s
    c = (k.shape[0] - 1) / 2
    M = np.float32([[1, 0, c - cx], [0, 1, c - cy]])
    k = cv2.warpAffine(k.astype(np.float32), M, k.shape[::-1], flags=cv2.INTER_LINEAR, borderValue=0)
    k = np.clip(k, 0, None)
    return k / max(k.sum(), 1e-12)


def _resize_kernel(k, n):
    """Upsample a kernel to the next pyramid level and fit it into an n x n support."""
    m = k.shape[0]
    up = cv2.resize(k, None, fx=math.sqrt(2), fy=math.sqrt(2), interpolation=cv2.INTER_LINEAR)
    out = np.zeros((n, n), np.float32)
    a = up.shape[0]
    if a >= n:
        o = (a - n) // 2
        out[:] = up[o:o + n, o:o + n]
    else:
        o = (n - a) // 2
        out[o:o + a, o:o + a] = up
    out = np.clip(out, 0, None)
    return out / max(out.sum(), 1e-12)


def kernel_radius(k):
    """Radius of gyration sqrt(E|r - r_c|^2) of a kernel in px (sharp inputs: ~lens sigma*sqrt(2))."""
    yy, xx = np.mgrid[0:k.shape[0], 0:k.shape[1]]
    s = k.sum()
    cy, cx = (k * yy).sum() / s, (k * xx).sum() / s
    return float(np.sqrt((k * ((yy - cy) ** 2 + (xx - cx) ** 2)).sum() / s))


def kernel_ncc(a, b, n=61):
    """Max normalised cross-correlation over shifts between two kernels (1 = identical up to shift)."""
    from scipy.signal import fftconvolve

    def emb(k):
        o = np.zeros((n, n))
        s0 = (n - k.shape[0]) // 2
        o[s0:s0 + k.shape[0], s0:s0 + k.shape[1]] = k
        return o
    a, b = emb(a), emb(b)
    return float(fftconvolve(a, b[::-1, ::-1], mode='full').max() / np.sqrt((a * a).sum() * (b * b).sum()))


def estimate_kernel_l0(y, cfg, valid=None, hi=None):
    """Coarse-to-fine blind kernel estimation (Pan et al. 2014, Alg. 2) on a 2-D crop `y` that is
    already in the prior domain. `valid`/`hi`: clipped-pixel masks (used only if cfg.sat)."""
    ret = math.sqrt(0.5)
    nsc = max(int(math.floor(math.log(5 / cfg.ksize) / math.log(ret))), 0) + 1
    sizes = []
    for s in range(nsc):
        n = int(math.ceil(cfg.ksize * ret ** s))
        sizes.append(n + (n % 2 == 0))
    lam_p, lam_g, thr = cfg.lam_pix, cfg.lam_grad, None
    k = None
    H, W = y.shape
    for s in reversed(range(nsc)):
        sc = ret ** s
        size = (max(int(round(W * sc)), 16), max(int(round(H * sc)), 16))
        ys = cv2.resize(y, size, interpolation=cv2.INTER_AREA) if s else y
        vs = hs = None
        if cfg.sat and valid is not None:
            vs = cv2.resize(valid.astype(np.float32), size, interpolation=cv2.INTER_AREA) > 0.999 if s else valid
            hs = cv2.resize(hi.astype(np.float32), size, interpolation=cv2.INTER_AREA) > 0 if s else hi
        if k is None:
            n = sizes[s]
            k = np.zeros((n, n), np.float32)
            k[n // 2, n // 2 - 1:n // 2 + 1] = 0.5  # Pan's init_kernel
        else:
            k = _resize_kernel(k, sizes[s])
        k, lam_p, lam_g, thr = _blind_level(ys, k, lam_p, lam_g, thr, cfg, vs, hs)
        k = _center_kernel(k)
    return k


def _blind_level(y, k, lam_p, lam_g, thr, cfg, valid=None, hi=None):
    """One pyramid level: alternate L0 latent estimation and kernel estimation (Pan Alg. 2)."""
    n = k.shape[0]
    p = n + 4
    yp, crop = _pad(y, p)
    bx, by = _grad(yp)
    Wk = vp = hp = None
    if cfg.sat and valid is not None and not valid.all():
        # weights of the kernel data term: 0 at clipped pixels (and in the synthetic pad band)
        Wk = np.zeros(yp.shape, np.float32)
        Wk[crop] = 1.0 if valid is None else valid.astype(np.float32)
        Wk[crop] = cv2.erode(Wk[crop], np.ones((3, 3), np.uint8))
        if valid is not None:
            vp = np.ones(yp.shape, bool)
            vp[crop] = valid
            hp = np.zeros(yp.shape, bool)
            hp[crop] = hi
    for _ in range(cfg.iters):
        x = l0_deconv(yp, k, lam_g, lam_p, valid=vp, hi=hp)
        lx, ly, thr = _salient_grad(x, n, thr)
        k = _estimate_psf(bx, by, lx, ly, cfg.gamma, (n, n), Wk)
        k = _prune_kernel(k)
        lam_p = max(lam_p / 1.1, 1e-4) if lam_p else 0.0
        lam_g = max(lam_g / 1.1, 1e-4)
    return k, lam_p, lam_g, thr


def _final_deconv(y, k, cfg, valid=None, hi=None):
    """Final non-blind deconvolution of the full image (prior domain)."""
    p = 2 * k.shape[0] + 8
    yp, crop = _pad(y, p)
    vp = hp = None
    if cfg.sat and valid is not None and not valid.all():
        vp = np.ones(yp.shape, bool)
        vp[crop] = valid
        hp = np.zeros(yp.shape, bool)
        hp[crop] = hi
    if cfg.final == 'wiener':
        K = psf2otf(k, yp.shape)
        X = np.conj(K) * _rfft2(yp) / (np.abs(K) ** 2 + cfg.nsr * _grad_otfs(yp.shape)[2])
        x = _irfft2(X, yp.shape)
    elif cfg.final == 'tv':
        x = tv_deconv(yp, k, cfg.lam_tv)
    elif cfg.final == 'l0':
        x = l0_deconv(yp, k, cfg.lam_l0, cfg.lam_l0_pix, valid=vp, hi=hp)
    else:  # 'pan': ringing-artifact removal of Pan et al. (TV result minus bilateral-filtered (TV - L0))
        x_tv = tv_deconv(yp, k, cfg.lam_tv)
        x_l0 = l0_deconv(yp, k, cfg.lam_l0, valid=vp, hi=hp)
        d = (x_tv - x_l0).astype(np.float32)
        x = x_tv - cv2.bilateralFilter(d, -1, 0.1, 3)
    return x[crop].astype(np.float32)


def _clip_masks(img, cfg):
    if not cfg.sat:
        return None, None
    inv, hi = clipped_mask(img)
    return ~inv, hi


def l0_kernel(img, cfg, second=False):
    """Blind kernel estimate of the L0 pipeline on the most text-rich crop, in the domain cfg.kdomain
    (second=True: on the best crop that does not overlap the first one)."""
    g = _gray(img)
    valid, hi = _clip_masks(img, cfg)
    y, shift = g, 0.0
    if cfg.kdomain == 'linear':
        y = srgb_to_lin(g)
    elif cfg.kdomain in ('screen', 'screen_sym', 'screen_symn'):
        bg, pol, con = estimate_polarity(srgb_to_lin(g))
        if pol > 0:  # dark mode: linear light, background (raised by black level + exposure) -> 0
            y, shift = srgb_to_lin(g), bg
        elif cfg.kdomain != 'screen':  # future-work variants: light page -> (bg - y) [/ contrast], linear
            c = con if cfg.kdomain == 'screen_symn' else 1.0
            y, shift = -srgb_to_lin(g) / c, -bg / c
    inv = None if valid is None else ~valid
    y0, x0, s = select_crop(g, cfg.crop, inv)
    if second:
        y0, x0, s = select_crop(g, cfg.crop, inv, avoid=(y0, x0, s))
    sl = (slice(y0, y0 + s), slice(x0, x0 + s))
    yc = (y[sl] - shift).astype(np.float32)
    vc, hc = (None, None) if valid is None else (valid[sl], hi[sl])
    return _memo_kernel(yc, cfg, vc, hc)


_KFIELDS = ('sat', 'ksize', 'lam_pix', 'lam_grad', 'gamma', 'iters')
# every function the kernel stage executes after the crop has been taken; their source is hashed into
# the memo path, so editing any of them can never silently reuse kernels computed by older code
_KSTAGE_FUNCS = ('estimate_kernel_l0', '_blind_level', 'l0_deconv', '_salient_grad', '_estimate_psf',
                 '_prune_kernel', '_center_kernel', '_resize_kernel', '_pad', 'psf2otf', 'otf2psf', '_grad',
                 '_grad_t', '_grad_otfs', '_rfft2', '_irfft2')
_KVER = None


def kernel_stage_version():
    """Short hash of the source code of the kernel stage (memo namespace)."""
    global _KVER
    if _KVER is None:
        import hashlib
        import inspect
        src = ''.join(inspect.getsource(globals()[f]) for f in _KSTAGE_FUNCS)
        _KVER = hashlib.md5(src.encode()).hexdigest()[:10]
    return _KVER


def _memo_kernel(yc, cfg, vc, hc):
    """estimate_kernel_l0 with an optional disk memo ($DEBLUR_KCACHE/<kernel-stage version>/). The key is
    the exact crop data in the prior domain + the kernel-stage parameters, so two method variants that
    feed identical data (e.g. the no-polarity ablation on light-mode pages) share one computation.
    Results are unchanged."""
    d = os.environ.get('DEBLUR_KCACHE')
    if not d:
        return estimate_kernel_l0(yc, cfg, vc, hc)
    import hashlib
    d = os.path.join(d, kernel_stage_version())
    h = hashlib.md5(yc.tobytes())
    if vc is not None:
        h.update(np.packbits(vc).tobytes() + np.packbits(hc).tobytes())
    h.update(repr([getattr(cfg, f) for f in _KFIELDS]).encode())
    f = os.path.join(d, h.hexdigest() + '.npy')
    if os.path.exists(f):
        return np.load(f)
    k = estimate_kernel_l0(yc, cfg, vc, hc)
    os.makedirs(d, exist_ok=True)
    np.save(f + '.tmp.npy', k)
    os.replace(f + '.tmp.npy', f)
    return k


def l0_final_only(img, k, cfg):
    """Final non-blind step of the L0 pipeline with a given kernel (the mild-blur gate keeps the input)."""
    if cfg.gate and kernel_radius(k) < cfg.gate:
        return img.copy()
    g = _gray(img)
    y = srgb_to_lin(g) if cfg.linear else g
    valid, hi = _clip_masks(img, cfg)
    bg, pol, con = estimate_polarity(y) if (cfg.final_polarity or cfg.final_norm) else (0.0, 1, 1.0)
    shift, sign = (bg, pol) if cfg.final_polarity else (0.0, 1)
    cf = con if cfg.final_norm else 1.0  # thresholds of the final priors relative to the text contrast
    x = shift + (sign * cf) * _final_deconv(((sign / cf) * (y - shift)).astype(np.float32), k, cfg, valid, hi)
    return _recolor(img, g, lin_to_srgb(x) if cfg.linear else np.clip(x, 0, 1))


def ocr_confidence(img):
    """Blind quality score of a text image: mean Tesseract word confidence weighted by word length
    (same engine settings as screenocr.ocr.tesseract). Uses no ground truth."""
    import pytesseract
    d = pytesseract.image_to_data(img, lang='eng', config='--oem 1 --psm 3', output_type=pytesseract.Output.DICT)
    num = den = 0.0
    for t, c in zip(d['text'], d['conf']):
        t = t.strip()
        if t and float(c) >= 0:
            num += float(c) * len(t)
            den += len(t)
    return num / den if den else 0.0


def l0_deblur(img, cfg, return_kernel=False):
    """Full L0 text-deblurring pipeline (blind kernel + final deconvolution) on the luminance."""
    k = l0_kernel(img, cfg)
    if cfg.consistency:
        k2 = l0_kernel(img, cfg, second=True)
        if kernel_ncc(k, k2) < cfg.consistency:
            k = min((k, k2), key=kernel_radius)
    out = l0_final_only(img, k, cfg)
    return (out, k) if return_kernel else out


PAN = L0Cfg()  # published algorithm and parameters
# Screen adaptation. Kernel stage: polarity-aware domain + clipped-pixel handling (kernel accuracy on
# train: tuning/kernels). Final stage: L0 intensity + gradient prior in linear light with the background
# mapped to 0 and the text contrast to 1, weights selected on 24 train photos (results/blur/tuning/
# l0_final2_screen.csv, l0_final3_*.csv; CER 0.359 published final -> 0.254). The 2.5-px mild-blur gate was
# set by design: train has no sharp photos to validate it on (on the 24 photos it was CER-neutral, 0.258).
ADAPTED = L0Cfg(kdomain='screen', linear=True, sat=True, final='l0', final_polarity=True, final_norm=True,
                lam_l0=1e-2, lam_l0_pix=1e-2, gate=2.5)
# CONTROL (added after the audit; no screen-specific change): the published pipeline (sRGB, published
# kernel stage and TV + L0 ringing-removal final step) with only its two final-step weights re-tuned on
# the SAME 24 train photos as ADAPTED, plus the same mild-blur gate. ADAPTED vs PAN_TUNED isolates the
# screen-specific changes from generic re-tuning (tuning/l0_final_pantuned.csv, l0_final_pantuned2.csv:
# lam_tv {1e-3, 3e-3, 1e-2, 3e-2} x lam_l0 {1e-4, 2e-4, 5e-4, 2e-3, 1e-2}, best interior point
# lam_tv 3e-3, lam_l0 5e-4: CER 0.395 published -> 0.366, 0.367 with the gate; ADAPTED: 0.258).
PAN_TUNED = replace(PAN, lam_tv=3e-3, lam_l0=5e-4, gate=2.5)
# Re-tuned no-polarity ablation: final intensity weight re-selected for the domain without background
# referencing on the same 24 train photos (tuning/l0_final_nopolrt.csv: lam_pix 0 / 3e-3 / 1e-2 / 3e-2 ->
# CER 0.346 / 0.385 / 0.413 / 0.459): without background referencing the intensity prior only hurts.
NOPOL_RT = replace(ADAPTED, kdomain='srgb', final_polarity=False, lam_l0_pix=0.0)
# Non-blind reference: the final step of ADAPTED with the true PSF and no gate. The ADAPTED weights were
# also the best of {3e-3, 1e-2}^2 with the true PSF (tuning/l0_final_oraclel0.csv: CER 0.162).
ORACLE_L0 = replace(ADAPTED, gate=0.0)


def image_key(img):
    """Content hash of an input image (lets the driver match logged kernels to samples without the
    methods ever reading the record)."""
    import hashlib
    return hashlib.md5(np.ascontiguousarray(img).tobytes()).hexdigest()[:16]


def _log_kernel(img, name, k):
    """If $DEBLUR_KLOG is set, save the blind kernel estimate for the kernel-accuracy analysis."""
    d = os.environ.get('DEBLUR_KLOG')
    if d:
        os.makedirs(os.path.join(d, name), exist_ok=True)
        np.save(os.path.join(d, name, image_key(img) + '.npy'), k)


def _l0_method(img, cfg, name):
    out, k = l0_deblur(img, cfg, return_kernel=True)
    _log_kernel(img, name, k)
    return out


def text_l0(img, rec=None):
    """Pan et al. CVPR 2014 as published (UNADAPTED)."""
    return _l0_method(img, PAN, 'text_l0')


def text_l0_adapted(img, rec=None):
    """Pan et al. 2014 modified for screen text (polarity, clipping, linear light, final step, gate)."""
    return _l0_method(img, ADAPTED, 'text_l0_adapted')


def text_l0_adapted_ocrsel(img, rec=None):
    """text_l0_adapted + blind output selection: keep the input photo when Tesseract's mean word
    confidence is higher on it than on the deblurred page (a no-reference "do no harm" check for mildly
    blurred pages, where the kernel estimate is often too large; no ground truth is used). Caveat:
    Tesseract is also the evaluation engine, so the engine is in the selection loop."""
    out = text_l0_adapted(img)
    if np.array_equal(out, img):  # the mild-blur gate already kept the input
        return out
    return out if ocr_confidence(out) >= ocr_confidence(img) else img.copy()


def text_l0_adapted_nopol(img, rec=None):
    """Ablation: the adapted pipeline without polarity / background referencing of the intensity prior
    (keeps the weights tuned for the background-referenced domain)."""
    return _l0_method(img, replace(ADAPTED, kdomain='srgb', final_polarity=False), 'text_l0_adapted_nopol')


def text_l0_adapted_nopol_rt(img, rec=None):
    """Ablation, re-tuned: no polarity handling, final intensity weight re-tuned for that domain."""
    return _l0_method(img, NOPOL_RT, 'text_l0_adapted_nopol_rt')


def text_l0_tuned(img, rec=None):
    """CONTROL: Pan et al. as published + generic changes only (re-tuned final weights, mild-blur gate)."""
    return _l0_method(img, PAN_TUNED, 'text_l0_tuned')


def oracle_l0(img, rec):
    """Non-blind: the final L0 step of text_l0_adapted with the TRUE PSF (no gate)."""
    return l0_final_only(img, oracle_psf(rec), ORACLE_L0)


# ---------------------------------------------------------------- 4. learned deblurring (NAFNet-style)

NET_PATH = os.path.join(ROOT, 'models', 'deblur_net.pt')
_NET = None


def make_net(width=24, enc=(1, 1, 2), mid=2, dec=(1, 1, 1)):
    """Small NAFNet (Chen et al., ECCV 2022) U-Net: NAF blocks (LayerNorm, depthwise conv,
    SimpleGate, simplified channel attention), 3 down/up levels, global residual (predicts the
    correction to the blurred RGB input). A lossless 2x2 pixel-unshuffle stem / pixel-shuffle head
    lets the whole U-Net run at half resolution (~4x cheaper CPU inference on 1920-px pages)."""
    import torch
    import torch.nn as nn

    class LayerNorm2d(nn.Module):
        def __init__(self, c):
            super().__init__()
            self.w = nn.Parameter(torch.ones(1, c, 1, 1))
            self.b = nn.Parameter(torch.zeros(1, c, 1, 1))

        def forward(self, x):
            mu = x.mean(1, keepdim=True)
            var = (x - mu).pow(2).mean(1, keepdim=True)
            return (x - mu) / torch.sqrt(var + 1e-6) * self.w + self.b

    class NAFBlock(nn.Module):
        def __init__(self, c):
            super().__init__()
            self.n1, self.n2 = LayerNorm2d(c), LayerNorm2d(c)
            self.c1 = nn.Conv2d(c, 2 * c, 1)
            self.c2 = nn.Conv2d(2 * c, 2 * c, 3, padding=1, groups=2 * c)
            self.sca = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Conv2d(c, c, 1))
            self.c3 = nn.Conv2d(c, c, 1)
            self.c4 = nn.Conv2d(c, 2 * c, 1)
            self.c5 = nn.Conv2d(c, c, 1)
            self.beta = nn.Parameter(torch.zeros(1, c, 1, 1))
            self.gamma = nn.Parameter(torch.zeros(1, c, 1, 1))

        def forward(self, x):
            y = self.c2(self.c1(self.n1(x)))
            a, b = y.chunk(2, 1)
            y = a * b  # SimpleGate
            y = self.c3(y * self.sca(y))
            x = x + y * self.beta
            a, b = self.c4(self.n2(x)).chunk(2, 1)
            return x + self.c5(a * b) * self.gamma

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.intro = nn.Conv2d(12, width, 3, padding=1)
            self.ending = nn.Conv2d(width, 12, 3, padding=1)
            self.encs, self.downs, self.ups, self.decs = (nn.ModuleList() for _ in range(4))
            c = width
            for n in enc:
                self.encs.append(nn.Sequential(*[NAFBlock(c) for _ in range(n)]))
                self.downs.append(nn.Conv2d(c, 2 * c, 2, stride=2))
                c *= 2
            self.mid = nn.Sequential(*[NAFBlock(c) for _ in range(mid)])
            for n in dec:
                self.ups.append(nn.Sequential(nn.Conv2d(c, 2 * c, 1, bias=False), nn.PixelShuffle(2)))
                c //= 2
                self.decs.append(nn.Sequential(*[NAFBlock(c) for _ in range(n)]))

        def forward(self, inp):
            x = self.intro(nn.functional.pixel_unshuffle(inp, 2))
            skips = []
            for e, d in zip(self.encs, self.downs):
                x = e(x)
                skips.append(x)
                x = d(x)
            x = self.mid(x)
            for u, d, s in zip(self.ups, self.decs, skips[::-1]):
                x = d(u(x) + s)
            return nn.functional.pixel_shuffle(self.ending(x), 2) + inp

    return Net()


def _load_net():
    """Lazily load the network once per process. Device: $DEBLUR_DEVICE ('cpu' default, the safe
    choice inside multiprocessing workers; 'mps' only for a single-process evaluation)."""
    global _NET
    if _NET is None:
        import torch
        torch.set_num_threads(int(os.environ.get('DEBLUR_THREADS', '2')))
        ck = torch.load(NET_PATH, map_location='cpu', weights_only=False)
        net = make_net(**ck.get('arch', {}))
        net.load_state_dict(ck['state'])
        _NET = net.eval().to(os.environ.get('DEBLUR_DEVICE', 'cpu'))
    return _NET


def ai_deblur(img, rec=None, tile=256, overlap=48, batch=8):
    """NAFNet-style network, tiled CPU inference (tiles = training crop size, so the channel-attention
    statistics match training) with linear blending in the overlaps."""
    import torch
    net = _load_net()
    rgb = img if img.ndim == 3 else np.repeat(img[..., None], 3, 2)
    H, W = rgb.shape[:2]
    x = rgb.astype(np.float32) / 255.0
    step = tile - overlap
    ys = list(range(0, max(H - tile, 0) + 1, step))
    xs = list(range(0, max(W - tile, 0) + 1, step))
    if ys[-1] + tile < H:
        ys.append(H - tile)
    if xs[-1] + tile < W:
        xs.append(W - tile)
    r = np.minimum(np.arange(tile) + 1, overlap) / overlap
    w1 = np.minimum(r, r[::-1]).astype(np.float32)
    wt = np.outer(w1, w1)[..., None]
    acc = np.zeros((H, W, 3), np.float32)
    wacc = np.zeros((H, W, 1), np.float32)
    pos = [(a, b) for a in ys for b in xs]
    dev = next(net.parameters()).device
    with torch.no_grad():
        for i in range(0, len(pos), batch):
            pb = pos[i:i + batch]
            t = torch.from_numpy(np.stack([x[a:a + tile, b:b + tile] for a, b in pb])).permute(0, 3, 1, 2)
            o = net(t.to(dev)).permute(0, 2, 3, 1).cpu().numpy()
            for (a, b), oi in zip(pb, o):
                acc[a:a + tile, b:b + tile] += oi * wt
                wacc[a:a + tile, b:b + tile] += wt
    out = np.clip(acc / np.maximum(wacc, 1e-6) * 255 + 0.5, 0, 255).astype(np.uint8)
    return out if img.ndim == 3 else cv2.cvtColor(out, cv2.COLOR_RGB2GRAY)

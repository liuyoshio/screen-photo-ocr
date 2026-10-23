"""Diagnostic for SmartDoc-QA lighting L3 (NOTES 3.8): on the frontal single-distortion photos
the rectified page is read *worse* than the raw photo. Hypothesis: L3 has a strong shading gradient
across the page; Tesseract binarizes globally (Otsu), and the dark desk around the page in the raw
photo keeps the threshold low, while on the rectified crop the threshold rises and the dim half of
the page turns black. Check: OCR of the raw photo, of the rectified page, and of the rectified page
after a simple shading normalisation (divide by a large Gaussian blur); plus both Otsu thresholds.

usage: python experiments/persp_smartdoc_l3.py   (-> logs/persp_smartdoc_l3_check.log via tee)
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import metrics as M, ocr, simulate as S  # noqa: E402
from screenocr.methods import perspective as P  # noqa: E402

SD = os.path.join(P.ROOT, 'data', 'smartdoc_qa', 'Dataset SmartDoc-QA')

if __name__ == '__main__':
    for d in (10, 8, 1):
        path = os.path.join(SD, 'Captured_Images', 'Samsung_phone', 'Images', f'S_Img_Android_D{d}_L3_r35_a0_b0.jpg')
        gt = open(os.path.join(SD, 'Ground_truth', f'page_{d}.txt'), encoding='utf-8-sig').read()
        ph = cv2.imread(path)[..., ::-1].copy()
        det = P.screen_adapted(ph)
        rect = cv2.rotate(S.rectify(ph, det['corners'], 2400, aspect=det['aspect']), cv2.ROTATE_90_CLOCKWISE)
        g = cv2.cvtColor(rect, cv2.COLOR_RGB2GRAY).astype(np.float32)
        flat = np.clip(g / (cv2.GaussianBlur(g, (0, 0), 40) + 1) * 200, 0, 255).astype(np.uint8)  # remove the shading
        raw = cv2.rotate(ph, cv2.ROTATE_90_CLOCKWISE)
        otsu_raw, _ = cv2.threshold(cv2.cvtColor(raw, cv2.COLOR_RGB2GRAY), 0, 255, cv2.THRESH_OTSU)
        otsu_rect, _ = cv2.threshold(g.astype(np.uint8), 0, 255, cv2.THRESH_OTSU)
        print(f'D{d} L3: CER raw {M.cer(gt, ocr.tesseract(raw)):.3f}  rectified {M.cer(gt, ocr.tesseract(rect)):.3f}  '
              f'rectified+flattened {M.cer(gt, ocr.tesseract(flat)):.3f}  | Otsu threshold raw {otsu_raw:.0f} rect {otsu_rect:.0f}; '
              f'page gray p5/p50/p95 {np.percentile(g, 5):.0f}/{np.percentile(g, 50):.0f}/{np.percentile(g, 95):.0f}',
              flush=True)

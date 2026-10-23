"""OCR engines: Tesseract 5 (LSTM) and EasyOCR (CRAFT + CRNN)."""
import numpy as np
import pytesseract

_easy = None


def tesseract(img, psm=3):
    """img: HxW or HxWx3 uint8 (RGB). Returns recognised text."""
    return pytesseract.image_to_string(img, lang='eng', config=f'--oem 1 --psm {psm}')


def _easy_reader():
    global _easy
    if _easy is None:
        import easyocr
        _easy = easyocr.Reader(['en'], gpu=False, verbose=False)
    return _easy


def easyocr_text(img):
    """Run EasyOCR and rebuild reading order by clustering boxes into lines."""
    res = _easy_reader().readtext(np.ascontiguousarray(img), paragraph=False)
    if not res:
        return ''
    items = []
    for box, txt, _ in res:
        b = np.array(box)
        items.append((b[:, 1].mean(), b[:, 0].min(), b[:, 1].max() - b[:, 1].min(), txt))
    items.sort()
    lines, cur = [], [items[0]]
    for it in items[1:]:
        if abs(it[0] - np.mean([c[0] for c in cur])) < 0.5 * max(it[2], cur[-1][2]):
            cur.append(it)
        else:
            lines.append(cur)
            cur = [it]
    lines.append(cur)
    return '\n'.join(' '.join(t for *_, t in sorted(l, key=lambda c: c[1])) for l in lines)


ENGINES = {'tesseract': tesseract, 'easyocr': easyocr_text}

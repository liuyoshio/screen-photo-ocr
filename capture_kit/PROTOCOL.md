# Real-photo capture protocol (final presentation, Dec 2026)

Goal: about 20 phone photos per member of our own pages shown on a real screen, so that every method
can be scored on real data (the course requires our own data). This takes about one hour per person.

## 1. Show the pages

1. `git pull`, then open `capture_kit/viewer.html` in Chrome or Safari (double-click the file).
2. The viewer preselects the page shape closest to your screen (`mbp` = MacBook, `dell` = 16:9,
   `r16x10` = 16:10, `r3x2` = 3:2). Keep it unless your screen is a different shape.
3. Press **Start**: the page fills the screen. **→ / ←** or a click changes the page, **F** toggles full
   screen, **I** shows the page id again. The page id (P01-P30) appears for 1.5 s after each change, in
   the lower right corner; wait until it has disappeared before you take the photo.
4. Turn off Night Shift / True Tone / f.lux if you can, and note the screen brightness you use.
   If your screen shape is not listed: `python capture_kit/make_pages.py --screen <name> <W>x<H>` with
   the screen's logical resolution, then reload the viewer.

## 2. Take the photos

- Phone camera app, main 1x lens, no zoom, no Portrait mode or filters, flash off. HEIC or JPEG are both fine.
- The **whole screen and some of its frame** must be in the photo, with a little room around it.
- Use mostly the **evaluation pages P07-P30**. Pages **P01-P06** are the tuning pages: we may adapt our
  methods on photos of them, so their photos are never used for reported numbers. Take 1 tuning photo
  per condition and the rest on evaluation pages.
- Use **dark and light pages about equally** (dark: P02 P04 P06 P08 P10 P12 P14 P16 P18 P20 P22 P24;
  the rest are light). Dark pages are where our methods differ most.
- Do not crop, rotate, edit or delete photos afterwards. Bad photos are data too.

| Who | Condition (in the file name) | How | Photos |
|---|---|---|---|
| A Zhuohan | `angle0`, `angle15`, `angle30`, `angle45` | turn the phone sideways around the screen (horizontal angle), same distance | 4 each = 16 |
| B Yibo | `defocus-mild`, `defocus-strong` | tap to focus on something closer than the screen (your hand, a pen), or lock focus (long press) on a near object, then aim at the screen | 4 each |
| | `shake-mild`, `shake-strong` | dim room, move the phone while you press the shutter | 4 each = 16 |
| C Jiawei | `window`, `lamp`, `ceiling`, `lowbright` | a bright window behind you; a desk lamp shining on the screen; a ceiling light reflected in the screen; screen brightness at the lowest usable level. A glossy screen if anyone has one | 4 each (2 dark, 2 light) = 16 |
| Everyone | `combo` | about 25 degrees sideways **and** a visible reflection **and** a little hand shake | 4 |

## 3. Hand them in

Rename every photo to `<member>_<shape>_<condition>_<nn>.<ext>`:

- `member`: `A` (Zhuohan), `B` (Yibo) or `C` (Jiawei);
- `shape`: the page shape chosen in the viewer, `mbp`, `dell`, `r16x10` or `r3x2` (it decides the
  ground-truth text);
- `condition`: one of the names in the table above (`angle30`, `shake-strong`, `lamp`, `combo`, ...);
- `nn`: 01, 02, ... counted within that condition;
- `ext`: keep the phone's format, `heic` or `jpg`;
- optional: the page id at the end, `_P08`, if you noted it (pages are also found automatically).

Only letters, digits, `_` and `-`: no spaces, no Chinese characters. Examples: `A_mbp_angle30_03.heic`,
`B_dell_shake-strong_02.jpg`, `C_mbp_lamp_04_P08.heic`, `A_mbp_combo_01.heic`.

Put your photos in one folder named after you (`A/`, `B/`, `C/`) with a file `notes.txt`: phone model,
screen model, screen size and resolution, matte or glossy, screen brightness.

Upload the member folder to the team's shared folder (see docs/STATUS.md). The photos cannot be
regenerated: keep your originals until the report is submitted.

## How the photos are scored

`python experiments/eval_photo.py <photo> ...` finds the page, runs every detector, illumination and
deblurring method, and appends Tesseract CER and word F1 to `results/real/spot_check.csv`.

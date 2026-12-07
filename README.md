# Screen Photo OCR

ECE 253 course project: improve text recognition in smartphone photos of computer screens by
correcting perspective distortion, reflections and uneven lighting, and blur.

## 1. How to run

Run all commands from the `screen-photo-ocr/` directory. The trained models are included in
`models/`; retraining is not required.

### Install dependencies

Use Python 3.12 and Tesseract 5 with English language data. On macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
brew install tesseract
```

The original experiments used Python 3.12.12 and Tesseract 5.5.2. HEIC input is converted using
macOS `sips`; on other systems, convert the photos to JPEG or PNG first.

### Run on our real photos

The original photos are stored separately from the repository. Copy them from the team's shared
storage into `data/real/`, keeping the member folders and photo names:

```text
data/real/
├── Zhuohan/    # P01_1.HEIC, P01_2.HEIC, ...
└── Yibo/       # p01_01.jpg, p01_02.jpg, ...
```

Run one photo first:

```bash
python experiments/run_pipeline.py real data/real/Zhuohan/P07_1.HEIC \
  --screen mbp --workers 1
```

Then run the full collection and print the summary:

```bash
python experiments/run_pipeline.py real \
  data/real/Zhuohan/*.[Hh][Ee][Ii][Cc] data/real/Yibo/*.jpg \
  --screen mbp --workers 1
python experiments/run_pipeline.py summary
```

Both members displayed the `mbp` capture pages, so use `--screen mbp` for this collection.
The script obtains the page ID from the filename and reads its reference text from
`capture_kit/pages/mbp/`. For a photo with a different name, specify its page explicitly with
`--page capture_kit/pages/mbp/P07.json`.

The comparison runner evaluates the raw photo, classical methods, our screen adaptations,
neural methods, and combinations with individual steps removed or reordered. To run only selected
comparisons, append an option such as `--only none ours_A ours_noB learned`.
The three-stage mixed pipeline from presentation slide 14 has a separate Python example in
[Section 4](#4-pipeline).

Outputs:

- `results/real/pipeline.csv`: CER, WER, word F1, and processing time for each photo and pipeline.
- `scratch/pipeline/<photo name>/<pipeline>.jpg`: processed images.
- The summary prints results for the 96 evaluation photos separately from the tuning photos.

Running the same photo and pipeline again replaces its CSV row and output image. Other CSV rows
are retained. CER and WER are better when lower; word F1 is better when higher.

### Run on synthetic data

Copy the original `data/synth/` folder, or generate the test sets on macOS:

```bash
python -m screenocr.datasets test
```

Generation uses macOS system fonts and Python's standard-library text. Use the original software
versions or copy the original data when comparing against the saved results.

Check the combined pipeline experiments on three samples, then run the full test set:

```bash
python experiments/run_pipeline.py combo --split test --n 3 --workers 1
python experiments/run_pipeline.py combo --split test --workers 1
```

The CSVs are saved as `results/combo/pipeline_test__n3.csv` and
`results/combo/pipeline_test.csv`, respectively. Repeating a command replaces its corresponding CSV.
For environment and data-generation details, see [docs/SETUP.md](docs/SETUP.md).

## 2. Datasets

### Synthetic screen photos

We render seven page styles: light documents, web pages, dark code, light code, terminals, slides,
and spreadsheets. The simulator adds perspective distortion, defocus or motion blur, reflections,
and uneven lighting. Each sample includes the reference text and simulation parameters; the blur,
lighting, and combined sets also include a clean reference image.

| Study | Training pool | Development | Test |
|---|---:|---:|---:|
| Perspective | 2,000 | 120 | 120 |
| Blur | 1,200 | Validation split from training pool | 180 |
| Reflections and lighting | 1,200 | 72 | 180 |
| Combined distortions | - | 120 | 60 |

Files are stored in `data/synth/{train,dev,test}/<study>/`. Training and development data are used
to fit models and choose parameters; test data are used for evaluation.

### SmartDoc-QA

We use a 150-photo subset of [SmartDoc-QA](https://zenodo.org/records/5293201), covering Samsung-phone
images of documents D1-D10 under different lighting, blur, and perspective conditions. Each study
uses the relevant portion of this subset. Text transcriptions provide the OCR reference answers.
Download the subset with:

```bash
python tools/fetch_smartdoc_subset.py data/smartdoc_qa
```

Source: N. Nayef et al., *SmartDoc-QA: A Dataset for Quality Assessment of Smartphone Captured
Document Images - Single and Multiple Distortions*, CBDAR 2015. The dataset is licensed under
CC BY 4.0.

### Our screen-photo collection

We collected 120 photos: two members each photographed 30 displayed pages twice, using two phones
and two laptop screens. The collection contains oblique views, reflections, uneven lighting,
defocus, and background clutter.

- **P01-P06:** 24 photos reserved for parameter tuning.
- **P07-P30:** 96 photos used for evaluation.

Photos belong in `data/real/Zhuohan/` and `data/real/Yibo/`. The corresponding screen pages and
reference text are included in `capture_kit/pages/mbp/`. The viewer is
`capture_kit/viewer.html`. This collection has known text, but no manually annotated screen corners.

## 3. Project structure

```text
screen-photo-ocr/
├── screenocr/
│   ├── methods/
│   │   ├── perspective.py    # Screen detection and perspective correction
│   │   ├── illumination.py   # Reflection and lighting correction
│   │   └── deblur.py         # Classical and neural deblurring
│   ├── corpus.py             # Source text for synthetic pages
│   ├── render.py             # Screen-page rendering
│   ├── simulate.py           # Camera distortions and rectification
│   ├── datasets.py           # Dataset generation and loading
│   ├── ocr.py                # Tesseract and EasyOCR interfaces
│   ├── metrics.py            # Text and image-quality metrics
│   └── evalkit.py            # Evaluation utilities
├── experiments/              # Evaluation drivers and model-training scripts
├── models/                   # Trained perspective, lighting, and deblur networks
├── capture_kit/              # Display pages, reference text, and capture viewer
├── tools/                    # SmartDoc-QA downloader
├── results/                  # Evaluation CSVs, tables, and analysis
├── report/                   # Reports, presentation sources, and figures
├── docs/                     # Setup and project documentation
├── data/                     # Separately downloaded, copied, or generated data
├── scratch/                  # Generated preview and processed images
└── requirements.txt          # Python dependencies
```

`data/` and `scratch/` are created locally and are not included in a fresh checkout.

## 4. Pipeline

The final presentation (slide 14) combines our classical perspective and lighting methods with
our neural deblurring model:

```text
Phone photo
    -> Straighten the screen       (our classical method)
    -> Correct reflections/light   (our classical method)
    -> Deblur                      (our neural network)
    -> Tesseract OCR
    -> Recognized text
```

| Step | Implementation | Purpose |
|---|---|---|
| Straighten | `perspective.screen_adapted` + `simulate.rectify` | Detect the screen boundary and warp it to a rectangle |
| Correct lighting | `illumination.screen_adapted_full` | Reduce reflections and normalize the page background |
| Deblur | `deblur.ai_deblur` | Restore text using the NAFNet-style model in `models/deblur_net.pt` |
| Recognize | `ocr.tesseract` | Extract the text from the enhanced image |

The comparison runner's `ours` option uses classical deblurring (`text_l0_adapted`), while
`ours_noB` stops after lighting correction. Neither option is the mixed pipeline above.
To run that mixed pipeline on one photo using the existing methods:

```bash
python - <<'PY'
from pathlib import Path
import numpy as np
from PIL import Image
from experiments.eval_photo import load_photo, to_camera_scale
from screenocr import ocr, simulate
from screenocr.methods import perspective, illumination, deblur

photo_path = Path("data/real/Zhuohan/P07_1.HEIC")
photo, _ = to_camera_scale(load_photo(str(photo_path)))
corners = perspective.screen_adapted(photo)["corners"]
straight = simulate.rectify(
    photo, np.asarray(corners, dtype=np.float64), 1920, aspect=1512 / 982
)
balanced = illumination.screen_adapted_full(straight, None)
enhanced = deblur.ai_deblur(balanced, None)
text = ocr.tesseract(enhanced)

out = Path("scratch/mixed_pipeline") / photo_path.stem
out.mkdir(parents=True, exist_ok=True)
Image.fromarray(enhanced).save(out / "enhanced.png")
(out / "ocr.txt").write_text(text, encoding="utf-8")
print(text)
print(f"Saved image and text to {out}")
PY
```

Replace `photo_path` with the desired input. The aspect ratio `1512 / 982` is that of our displayed
`mbp` pages; change it to the displayed page's ratio for other capture setups. This example saves
the enhanced image and recognized text separately from the comparison CSVs.

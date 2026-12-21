# Edge Workload Bench

**[Compare the transcripts in your browser](https://alishbasaqlain.github.io/edge-workload-bench/)** · [Run a benchmark](#run-the-laptop-benchmark) · [Inspect the data](examples/ocr-study.json)

I built this to compare the work I do on a laptop, from parsing orders to writing a batch to SQLite. Each run includes a count of correct results alongside the timings.

## One letter broke the lookup

On the first order, Tesseract read `SIM-000000` as `SIM-O00000`. The total was right. Looking up the order by that reference would still fail.

I rendered the same 24 fictional orders at three text sizes and ran Tesseract on all 72 images. At **24 px**, average text similarity was **99.80%**, but **5 of 24 references were wrong**.

| Text size | Mean similarity | Exact transcripts | Exact references | Exact totals |
| --- | ---: | ---: | ---: | ---: |
| 16 px | 99.86% | 17/24 | 24/24 | 23/24 |
| 24 px | 99.80% | 19/24 | 19/24 | 24/24 |
| 32 px | 99.59% | 15/24 | 15/24 | 24/24 |

I'd choose 16 px for matching these particular references. If I picked the most exact transcripts instead, I'd choose 24 px. Six of the 16 px misses were spacing differences with all five fields intact. The seventh added a comma to a total.

[Scoring code](edgebench/ocr_study.py) · [Recalculate the results in tests](tests/test_ocr_study.py)

### Reproduce the OCR experiment

Install Tesseract with English data and use Python 3.10 or newer. These results came from a Linux sandbox with Python 3.12.16, Tesseract 5.5.0 and Pillow 13.0.0.

```sh
python -m pip install "Pillow>=10.1"
python -m edgebench.ocr_study
python -m edgebench.ocr_view results/ocr-study.json
```

Open `results/ocr-view.html` to compare each transcript with its source. The report works offline. The study uses seed 42, Pillow's default font, a white 900 × 320 canvas and Tesseract page segmentation mode 6. The study uses one clean layout with many leading zeroes. Scans, other fonts and different language data could change the outcome.

The scorer ignores case and collapses whitespace. Whole transcripts still distinguish `Quantity:9` from `Quantity: 9`. The field check splits each line at the colon and trims the value. A missing, repeated or incorrect field fails that check. Similarity is the mean of Python's SequenceMatcher ratios across orders.

## Run the laptop benchmark

The core benchmark and tests use only the standard library. They exercise file I/O, concurrent parsing with SQLite writes and a Python compilation workload. Each uses answers calculated from the original order data.

```sh
git clone https://github.com/alishbasaqlain/edge-workload-bench.git
cd edge-workload-bench
python -m edgebench run --profile smoke --repeats 3 --label "Baseline" --output results/base.json
python -m edgebench report results/base.json --output results/base.html
python -m unittest discover -s tests -v
```

Open `results/base.html` locally. The three profiles are `smoke` (24 orders), `standard` (250) and `extended` (1,000). Optional workloads use smaller subsets. [Example sandbox run](examples/sandbox-smoke.json)

- Add `--ocr` to time the original 24 px OCR workload.
- Add `--model YOUR_INSTALLED_TAG` to test a locally installed Ollama model. Use the exact tag from `ollama list` and disable cloud inference on the server. The client only connects to loopback and never downloads a model.
- Install `psutil` for optional memory and battery readings. Missing readings stay blank.

### Compare two runs

Keep the code revision, Python version, seed, profile, repeat count, power mode and backend settings the same. Save the second run as `results/candidate.json`.

```sh
python -m edgebench compare results/base.json results/candidate.json
```

The ratio is baseline median time divided by candidate median time. Read it alongside the exact checks. A faster run can make more errors. [Measurement protocol and wall meter instructions](docs/protocol.md)

I haven't measured two physical laptops or run an installed language model for the published examples. The OCR results above only compare text sizes.

[Cross-platform checks](https://github.com/alishbasaqlain/edge-workload-bench/actions/workflows/verify.yml) · [MIT license](LICENSE)

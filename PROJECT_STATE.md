# Published runs

| Experiment | Evidence | Scope |
| --- | --- | --- |
| OCR at three text sizes | [72 transcripts](examples/ocr-study.json) and [offline verification](tests/test_ocr_study.py) | Linux, 24 generated orders repeated at each size |
| Initial smoke run | [JSON](examples/sandbox-smoke.json) and [offline HTML](examples/sandbox-smoke.html) | Linux, 24 orders and two OCR images per repeat, two repeats |
| Core portability | [GitHub Actions](https://github.com/alishbasaqlain/edge-workload-bench/actions/workflows/verify.yml) | Python 3.10 and 3.12 on Linux, Windows and macOS. Tests rescore the saved transcripts without invoking Tesseract. |

The next comparison needs two physical machines running the same revision under recorded power conditions. The existing examples contain no local model, external energy or physical laptop comparison results.

# Edge Workload Bench

A reproducible, local-first evaluation of AI-capable computers using synthetic business documents and realistic development workloads. Built to answer a practical question: can commodity laptops replace some cloud computation without sacrificing correctness or usability?

**Status:** baseline harness under development; no laptop performance claims yet.

## Quick start

Python 3.10+; the core benchmark has no external dependencies.

```sh
python -m edgebench run --profile smoke --output results/smoke.json
python -m unittest discover -s tests -v
```

The benchmark never loads real customer documents or sends them to external services. Reports are local and excluded from Git.

See [protocol](docs/protocol.md) and [requirements](docs/requirements.md).

## Real backends (explicit opt-in)

- OCR: install Tesseract (with English data) separately, and Pillow 10.1+.
- Models: install Ollama separately, disable cloud functionality on the server, explicitly install a local model yourself, then pass its exact installed tag. The harness does not download models or expose a remote URL option.
- Resource sampling: optional psutil reports sampled parent RSS, system available RAM and available battery context.

```sh
python -m pip install "Pillow>=10.1" psutil
python -m edgebench run --profile smoke --ocr --output results/ocr.json
python -m edgebench run --profile smoke --model YOUR_INSTALLED_TAG --output results/local-model.json
```

The optional model workload uses concurrent real local requests and independently checks structured extraction accuracy. An absent backend is skipped when not requested and marked failed if explicitly requested. Model timing is not a CPU or GPU energy measurement. The synthetic developer mix compiles and checks Python code alongside document processing; it isn't a Docker benchmark.

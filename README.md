# Edge Workload Bench

**Can affordable developer laptops replace some cloud AI computation without sacrificing correctness?**

Edge Workload Bench is a small, privacy-first benchmarking tool for real engineering workloads. It produces transparent, repeatable results instead of a single opaque hardware score.

[Measurement protocol](docs/protocol.md) · [Example run report](examples/sandbox-smoke.html) · [Example raw measurements](examples/sandbox-smoke.json) · [Requirements](docs/requirements.md)

> **Evidence status:** core and actual Tesseract OCR verified in a development sandbox. No physical Dell or RTX Spark laptop measurements yet. The example is explicitly labelled a sandbox run; an actual local model was not available there.

## What it measures

| Workload | What runs | Outcome |
|---|---|---|
| Document intelligence | Generate and parse fictional orders, local filesystem operations | exact field checks, wall time, records/s |
| Workflow concurrency | Deterministic task workers, transactional SQLite writes | correctness, throughput, resource sampling |
| Developer mix | Synthetic Python compilation/execution alongside the workflow | correctness, median wall time, throughput |
| OCR (opt-in) | Tesseract over generated document images | exact matches, normalized text similarity, images/s |
| Local AI (opt-in) | Concurrent installed Ollama model requests with structured extraction | accuracy, request throughput, backend decode tokens/s |
| Energy (optional) | External wall-meter reading annotation | measured session energy in joules; scope recorded |

```mermaid
flowchart LR
  A[Seeded fictional corpus] --> B[Workload runners]
  A --> C[Independent answers]
  B --> D[Timing + resource samples]
  B --> E[Correctness checks]
  C --> E
  D --> F[Versioned JSON]
  E --> F
  F --> G[Offline HTML report]
  F --> H[Like-for-like comparison]
```

## Run it

Requires Python 3.10+. Clone the repo and run from the project directory (no paid service, account, or extra dependency is required for core workloads).

```sh
git clone https://github.com/alishbasaqlain/edge-workload-bench.git
cd edge-workload-bench
python -m edgebench run --profile smoke --repeats 3 --label "My laptop" --output results/baseline.json
python -m edgebench report results/baseline.json --output results/baseline.html
python -m unittest discover -s tests -v
```

Open the generated HTML in a browser. Results are local by default and ignored by Git. Only use a non-sensitive device label, not serial numbers or hostnames.

Profiles: smoke (24 records), standard (250), extended (1,000). Run smoke first; do not benchmark malfunctioning or electrically damaged equipment. No test uses personal documents or client files.

## Optional actual backends

Install Tesseract with English data separately. Pillow 10.1+ is required for generated OCR images; psutil adds optional system RAM and battery context.

```sh
python -m pip install "Pillow>=10.1" psutil
python -m edgebench run --profile smoke --ocr --output results/ocr.json
```

For genuine model evaluation, separately install Ollama, disable cloud functionality on the server, and manually install a local model. Use the exact installed tag shown by `ollama list`; the harness connects only to loopback, blocks redirects, rejects known cloud/remote model metadata, and never pulls a model. The local runtime must itself be configured to perform inference locally.

```sh
python -m edgebench run --profile smoke --model YOUR_INSTALLED_TAG --output results/model.json
```

The model is identified by digest, quantization and runtime version. Backend generation timing and extraction accuracy are separate. The synthetic worker benchmark is not a claim about autonomous LLM agents; the local-model workload exercises actual concurrent model workers.

## Compare two devices

Repeat the same profile, seed, repeat count, Python version, power mode and backend versions/model digest on each device. Report labels can be different.

```sh
python -m edgebench compare results/baseline.json results/candidate.json --output results/comparison.json
```

Comparison refuses mismatched core settings and excludes failed, skipped or backend-incompatible rows. A speedup above 1 means lower median wall time, not a better result at any accuracy or an overall laptop ranking.

For genuine wall energy, attach an independently measured external meter reading from just before and after the **entire benchmark session**. Use cumulative Wh values from the meter, not rated charger wattage or estimated battery drain.

```sh
python -m edgebench record-meter results/baseline.json --initial-wh 10 --final-wh 10.5 --instrument "Example meter model" --output results/baseline-meter.json
```

The numbers above are illustrative syntax only. Energy is unknown without measurement. The entire session includes startup and background loads; laptop energy is distinct from package energy. Power mode and sensor readings need comparable conditions.

## Engineering notes

Python standard library core; optional psutil, Pillow, Tesseract and Ollama. Synthetic inputs are seeded; corpus hash and runtime settings are recorded. Measurements are repeated, timing and correctness retained separately, reports are escaped and never upload data. Tests cover independent expected values, invalid records, skipped/unavailable backends, model counters, incompatible comparisons, and report safety.

See [verification status](PROJECT_STATE.md). Licensed under MIT.

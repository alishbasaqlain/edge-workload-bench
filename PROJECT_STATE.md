# Project checkpoint — 2026-12-19

Scope: independent synthetic device benchmark, not a vendor endorsement or McMaster research project.
- P0-1 local synthetic benchmark + JSON/HTML: PASS (Python 3.12 development sandbox).
- P0-2 compare matching reports + optional adapter behavior: PASS for comparison, actual Tesseract smoke and adapter tests; real Ollama inference NOT RUN (no installed runtime/model).
- P0-3 remote publishing: PASS. Implementation revision d14b0c433424e98d35fff474ffb11e5e1eb4c320 verified; 20/20 remote Git blob hashes matched tested files. GitHub Actions run [50511915339](https://github.com/alishbasaqlain/edge-workload-bench/actions/runs/50511915339) succeeded for all six Windows/macOS/Linux × Python 3.10/3.12 jobs. This checkpoint is documentation-only.

Evidence: 27 tests passed; extended run independently validated 2,000/2,000 checks per deterministic workload. Commands: `python -m unittest discover -s tests -v`; `python -m edgebench run --profile smoke --ocr --repeats 2`; `python -m edgebench compare results/example.json results/repeat.json`; `python -m edgebench report examples/sandbox-smoke.json`.
Example: actual development sandbox measurements, not measurements on a Dell. Exact OCR 2/4 aggregated checks, deterministic workloads 48/48. See JSON for timing, not a device ranking.
Core is stdlib; optional psutil/Pillow/Tesseract/Ollama require local installation. No paid services or client data used. Cross-platform CI verified core workloads and standard-library tests; optional real OCR was exercised in the Linux sandbox only.
Unresolved: real Dell laptop baseline pending safe hardware inspection and local execution; RTX Spark hardware not available; energy needs independent instrument readings; no actual local LLM results yet.
Next: inspect crackling hardware before running benchmark on Dell, then record same configuration on prospective evaluation device. Keep reports local until reviewed.

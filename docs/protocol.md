# Measurement protocol

Use the same Python version, benchmark revision, profile, seed, repeat count and optional backend/model configuration. Record power mode, whether plugged in, and battery state manually. Close unrelated applications; allow equal settling time; compare on a stable surface. Do not test damaged equipment. Run multiple repeats; report median wall time and throughput, rather than cherry-picking a fastest run.

Synthetic documents are generated deterministically and expected answers derive from the original structured fields before the text is parsed. No real document or user data is needed. Concurrent agent-style tasks are deterministic pipeline workers, not LLM agents; model throughput is measured separately when an actual local Ollama runtime is explicitly selected.

CPU time is process time of the coordinator (not a system-wide power estimate). Optional sensor metrics are reported only when available and with scope. Memory, energy, and temperature are not inferred from CPU load. External watt-meter values should be independently measured and recorded with instrumentation details; this harness does not claim watt/hour measurement.

Reference machine: Dell Inspiron 15 3530, Intel Core i5-1334U, reported 16 GB RAM. These are user-described specifications; an actual baseline run on that physical machine is pending. Cloud execution is smoke verification only, not a Dell measurement.

Implementation choices: Python standard library for reproducible core; optional psutil (BSD-3-Clause) for portable memory and sensors; local Ollama JSON API (MIT) for application-level inference metrics; Tesseract CLI (Apache-2.0) for OCR. llama.cpp llama-bench is a useful dedicated microbenchmark but omits aspects of application-level work. Do not auto-install any model or backend. See links to [psutil](https://github.com/giampaolo/psutil), [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md), [Tesseract](https://github.com/tesseract-ocr/tesseract), [llama-bench](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench). 

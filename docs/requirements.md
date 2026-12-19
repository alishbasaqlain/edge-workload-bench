# Requirements & acceptance gates

Mission: a developer can run a reproducible synthetic workload suite on a laptop, obtain machine-readable measurements, and compare a subsequent run without confusing synthetic tasks with actual model performance.

| ID | Requirement | Acceptance evidence |
|---|---|---|
| R01 | Generate only deterministic fictional records from a fixed seed; no personal files or network needed for core suite. | Corpus fingerprint repeatability and privacy tests. |
| R02 | Execute document processing and concurrent deterministic agent-style workflow with independent expected outcomes; report latency, throughput and correctness. | End-to-end smoke run and golden-record assertions. |
| R03 | Record run context, wall clock, repeat count, workload version, hardware capability; unknown sensors are null, never inferred. | Schema and missing-capability tests. |
| R04 | Optional genuine local model inference and OCR, only when explicitly invoked and installed locally; label skipped/failure. | Adapter-level tests and real OCR smoke run when available. |
| R05 | Compare like-for-like runs only; produce readable offline summary; do not rank incomparable or failed workloads. | Comparison tests. |
| R06 | Bounded workload sizes, timeouts and atomic output; no paid API, automatic download or private data. | Negative input and fault cases. |

P0 gates: (1) fresh checkout smoke run produces valid report with independently checked output; (2) optional backend behavior and comparison validate; (3) public GitHub main contains tested revision and instructions. Dell run is a separate physical-device dependency, not evidence available from cloud.

No promised performance or sponsorship outcome. No stress tests on a potentially electrically damaged device. No automatic publication of results.

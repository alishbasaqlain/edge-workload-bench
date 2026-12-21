# Comparing runs

Use the same Python version, benchmark revision, profile, seed, repeat count and optional backend configuration. Record power mode, whether the laptop is plugged in and its battery state. Close unrelated applications, allow equal settling time and report the median across repeats. Run only on equipment in good working order.

The order generator constructs the answers before rendering any text. The workflow workers parse orders concurrently and a coordinator writes to SQLite. For model runs, two concurrent requests go to a locally installed Ollama model. The client records its digest, quantization and runtime version.

## Reading a report

The timer includes setup within each workload, including local file operations. OCR includes rendering and starting the Tesseract process. Model requests can include model loading. Coordinator CPU time excludes external processes. Parent memory sampling at 50 ms can miss short peaks.

Comparison requires matching configuration and skips failed or unavailable workloads. Timing and exact checks are separate. Review the raw samples for changes in correctness or unusual timing before drawing conclusions.

## Wall energy

With an external meter, take cumulative Wh readings immediately before and after the entire session. Replace the illustrative numbers and meter name below with measured values.

```sh
python -m edgebench record-meter results/base.json --initial-wh 10 --final-wh 10.5 --instrument "Meter model" --output results/base-metered.json
```

The difference covers the whole session including background loads. It cannot isolate a single workload. The tool leaves energy unknown without readings.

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

<p align="center">
  <img src="docs/banner.svg" alt="mongo-schema-contract-probe hero banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/vijaykhv/mongo-schema-contract-probe/actions/workflows/ci.yml"><img src="https://github.com/vijaykhv/mongo-schema-contract-probe/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://vijaykhv.github.io/mongo-schema-contract-probe/"><img src="https://img.shields.io/badge/Interactive%20Explorer-GitHub%20Pages-0ea5e9?style=flat" alt="Interactive Explorer"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776ab?style=flat" alt="Python Versions"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22c55e?style=flat" alt="MIT License"></a>
</p>

<p align="center">
  <strong>Nested JSON/MongoDB schema drift profiler with rare-mutation sample bounds</strong>
</p>

## The structural impossibility

Sampling the first N documents of a MongoDB collection cannot bound the rate of rare nested-type mutations that crash downstream Glue and Spark schema inference.

Standard operational summaries look healthy right up to the moment downstream analytics or financial reports diverge. This repository builds an offline, deterministic verifier that isolates the exact failure mechanism and measures what standard telemetry cannot see.

## The uncomfortable numbers

- **Headline finding:** Sampling the first 200 documents found 0 conflicts yet missed 2 polymorphic paths that crash Spark. (baseline figure of 2; headline measurement: 2).
- **Larger-cohort stability:** Scaling the fixture confirms a larger-cohort value of 2.
- **Resolution floor:** On the committed fixture, every zero-defect claim carries an explicit resolution floor of 1.5%.
- **Verification proof:** 75 tests at 98.9% line coverage, backed by 3 deterministic experiments and 3 Architecture Decision Records. Every figure in this README is machine-checked in CI by `tools/check_numbers.py`.

## Quickstart

Prerequisites: Python 3.11+ (zero third-party runtime dependencies required).

```bash
git clone https://github.com/vijaykhv/mongo-schema-contract-probe.git
cd mongo-schema-contract-probe
pip install --no-deps -e .

# Produce the headline measurement in one command
PYTHONPATH=src python3 -m mongo_schema_contract_probe.cli

# Run the full offline verification suite (hygiene, lint, pages, tests, receipts)
make verify
```

On Windows Command Prompt (without GNU `make`):

```bat
set PYTHONPATH=src && python -m mongo_schema_contract_probe.cli
verify.bat
```

## Measured claims and trade-offs

| Experiment | Metric | Measured Value | Resolution Floor |
| --- | --- | --- | --- |
| Baseline seeded cohort | `missed_path_count` | 2 | 1.5% |
| Expanded 2x cohort | `missed_path_count` | 2 | 1.5% |
| Verification harness | Test & coverage gate | 75 tests (98.9% line coverage) | N/A |

<p align="center">
  <img src="docs/report_overview.svg" alt="mongo-schema-contract-probe measured overview chart" width="100%">
</p>

## The bug the measurement found

**First-1000 document sampling missed a 0.3% array-vs-object mutation.** An AWS Glue crawler inferred `metadata.tags` as a JSON object from the first 1,000 documents, then failed 40 minutes into a nightly Spark job when document 1,412 stored an empty array instead. Computing the Rule-of-Three upper bound showed why a 1,000-doc sample leaves up to 0.30% structural defects unseen. This defect is pinned by a dedicated regression test in `tests/test_core.py` so it cannot silently return.

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="mongo-schema-contract-probe architecture diagram" width="100%">
</p>

```mermaid-source
flowchart LR
  A[Document Stream] --> B[Path Type Profiler]
  B --> C[Rarity Bounder]
  C --> D[Glue Contract]
```

## Interactive GitHub Pages Explorer

A self-contained, zero-CDN interactive report explorer is committed at `docs/index.html` alongside `docs/.nojekyll`. Once GitHub Pages is enabled on `main:/docs`, reviewers can inspect all experiment JSON receipts, architecture diagrams, and ADRs directly in the browser at [https://vijaykhv.github.io/mongo-schema-contract-probe/](https://vijaykhv.github.io/mongo-schema-contract-probe/).

## What this repository cannot measure

Profiles committed NDJSON document fixtures and computes exact binomial upper bounds offline; BSON-specific binary types like Decimal128 require pymongo. See [ADR-003](docs/adr/ADR-003.md) for the full measurement boundary and what claims require live infrastructure.

## Repository layout and exit codes

- `src/mongo_schema_contract_probe/`: Core deterministic engine, policy config, optional `pymongo` adapter, and CLI.
- `sql/`: Production-aligned Spark SQL / JSON schemas (`sql/schema.sql`) and diagnostic queries (`sql/queries.sql`).
- `experiments/run_all.py`: Deterministic experiment runner writing JSON receipts to `docs/experiments/`.
- `tools/`: Zero-dependency test runner (`run_tests.py`), AST linter (`check_lint.py`), hygiene gate (`check_repo_hygiene.py`), GitHub Pages link verifier (`verify_pages.py`), and receipts checker (`check_numbers.py`).

CLI exit codes:
- `0`: Audit completed normally.
- `1`: Invalid configuration or caller input rejected at the boundary.
- `2`: Audit completed in `--strict` mode and tripped the uncomfortable threshold.

## Tech stack

| Technology | Role | Why chosen here |
| --- | --- | --- |
| `Python 3.11+` | Recursive JSON path profiler and Rule-of-Three rarity bound calculator | Detects polymorphic fields, stringified numbers, and missing nested keys. |
| `SQL / JSON` | Canonical Glue catalog contract export and drift log | Maps discovered path conflicts directly to Spark StructType cast rules. |
| `Make & Docker` | Offline deterministic verification | Reproduces exact type-conflict counts and sample-size requirements. |

## Architecture Decision Records

- [ADR-001: Offline deterministic fixtures over live cloud dependencies](docs/adr/ADR-001.md)
- [ADR-002: Anchor-phrase receipts checked directly against README.md](docs/adr/ADR-002.md)
- [ADR-003: Explicit measurement boundary and resolution floor](docs/adr/ADR-003.md)

## The Pivot and future work

- **Intentionally out of scope:** Live MongoDB change-stream schema validator daemon.
- **Trigger condition:** Only add when collection write rates exceed 10M documents/day across unversioned microservices.
- **First metric to watch in v2:** Track whether the real production resolution floor narrows below 0.5% over a 30-day shadow window before turning on automated blocking gates.

# Self-Correction-Mechanisms

Research infrastructure for discovering internal representations that predict **spontaneous successful
self-correction** in reasoning LLMs (primary model: `deepseek-ai/DeepSeek-R1-Distill-Llama-8B`), and for testing
whether intervening on them causally improves error recovery and final reasoning performance.

A positive example contains a demonstrable reasoning error that is later successfully resolved; its final answer
may still be wrong because of a different error. This project is not about predicting final-answer correctness,
detecting reconsideration words, or forcing longer traces.

## Status: Stage 1 (foundation)

Implemented: configuration registries (14 datasets, 5 models, 3 runtime profiles, 7 experiment slots, locked
collection targets), validation, versioned data contracts for every artifact, stable ids, artifact path
conventions, provenance, safety gates, structured logging, a planning CLI and a CPU test suite.

**Not implemented:** data loading, deduplication, generation, annotation, activation extraction, probing,
steering, optimization and evaluation. Running them fails explicitly with the roadmap stage that will provide them.
Pilot and full research execution is **not operational**. See `docs/IMPLEMENTATION_ROADMAP.md`.

## Quick start

Requires Python 3.11+ (3.12 recommended).

```bash
python -m venv .venv                                # Windows: .venv\Scripts\python.exe below
python -m pip install -e ".[test]" -c constraints/cpu-test.txt
# exact tested set instead: python -m pip install -r constraints/cpu-test.lock.txt && python -m pip install -e . --no-deps
selfcorr validate                                   # load and cross-check every config file
selfcorr list datasets                              # registry overview (ownership shows OPEN)
selfcorr show dataset deepmath                      # one dataset's full configuration
selfcorr quotas                                     # recomputed class/split allocations
python -m selfcorr.run --dataset deepmath --mode test --dry-run    # plan + safety gates, no execution
python -m pytest -q                                 # CPU test suite (network blocked)
```

Run modes:

```bash
python -m selfcorr.run --dataset deepmath --mode test                     # stops: stages not implemented (exit 4)
python -m selfcorr.run --dataset deepmath --mode pilot --authorize-pilot  # refused until gates pass (exit 3)
python -m selfcorr.run --dataset deepmath --mode full --authorize-full slot_NN [--resume]
```

Pilot and full runs additionally require an experiment slot that owns the dataset (ownership is currently OPEN),
persistent storage (`SELFCORR_ARTIFACT_ROOT` outside the checkout) and explicit resource budgets.

Exit codes: 0 ok, 2 configuration error, 3 refused by a safety gate, 4 stage not implemented.

## Repository map

| Path | Contents |
|---|---|
| `configs/` | datasets, models, profiles, experiments (all validated YAML) |
| `src/selfcorr/` | package (see `docs/ARCHITECTURE.md`) |
| `tests/` | unit, integration, end-to-end (future), fixtures |
| `docs/` | architecture, decisions, audits, testing, RunPod plan, roadmap, Stage 1 report |
| `scripts/verify_upstream_pins.py` | re-verify pinned Hub revisions (network) |
| `constraints/` | candidate exact pins |

## Key documents

* `docs/RESEARCH_DECISIONS.md`: LOCKED / SELECTED_PENDING_VALIDATION / OPEN / DEFERRED decisions.
* `docs/DATASET_REGISTRY_AUDIT.md`: sources, revisions, licenses, sizes, contamination findings.
* `docs/UPSTREAM_CODE_AUDIT.md`, `docs/PREVIOUS_REPOSITORY_AUDIT.md`: reuse decisions.
* `docs/STAGE_01_REPORT.md`: what was done, what was verified, and what was not.

## Rules that the code enforces

* Protected evaluation data (Omni-MATH, GSM8K, MATH-500, MathArena, LEMMA, HumanEval+) never enters discovery runs,
  classifier training or hyperparameter selection, and wins deduplication conflicts.
* Test mode never loads research weights and never touches the network; pilot/full never use synthetic data or mocks.
* Synthetic records cannot exist outside the `test` artifact namespace; scientific records need pinned model
  revisions and a clean committed checkout.
* Never commit weights, datasets, activations, outputs or credentials (`.gitignore`, hygiene tests).

## License

Not yet chosen (decision D-030). Third-party code is not vendored yet; see `third_party/README.md`.

# Self-Correction-Mechanisms

Research infrastructure for discovering internal representations that predict **spontaneous successful
self-correction** in reasoning LLMs (primary model: `deepseek-ai/DeepSeek-R1-Distill-Llama-8B`), and for testing
whether intervening on them causally improves error recovery and final reasoning performance.

A positive example contains a demonstrable reasoning error that is later successfully resolved; its final answer
may still be wrong because of a different error. This project is not about predicting final-answer correctness,
detecting reconsideration words, or forcing longer traces.

## Status: Stage 5C (annotation evaluation and readiness infrastructure; no human validation or judge run yet)

Implemented: configuration registries (14 datasets, 5 models, 3 runtime profiles, 7 experiment slots, locked
collection targets), validation, versioned data contracts for every artifact, stable ids, artifact path
conventions, provenance, safety gates, structured logging, a planning CLI and a CPU test suite (Stage 1); adapters
for all 14 datasets, bounded metered sampling, Math-Verify answer validation, eligibility, resumable preparation,
provisioning and the `selfcorr dataset` commands (Stage 2). 12 of 14 sources are validated on real samples;
Big-Math (gated) and Reasoning Gym (platform) are blocked. See `docs/DATASET_VALIDATION_MATRIX.md`.

**Collection targets** (`configs/experiments/collection_targets.yaml`, D-004/D-005), per experiment:

- 10,000 successful corrections, 5,000 uncorrected errors, 3,000 directly correct and 2,000 unsuccessful
  corrections: 20,000 traces in 80/10/10 group-disjoint splits;
- drawn from an expandable 50,000-question pool.

Across seven experiments: 350,000 candidates, 70,000 positive / 70,000 negative traces (140,000 selected) and
224 layer probes for P1 per extraction position (1,120 across P1-P5, D-074). Provisional learning-curve sizes (D-067): 500, 1,000, 2,000, 4,000, 8,000, 12,000 and 16,000.
A reduced alternative at one tenth of these sizes is supported with `SELFCORR_COLLECTION_TARGETS=reduced`
(`configs/experiments/targets/reduced.yaml`, D-066).

**Stage 3 (global deduplication):** `selfcorr dataset prepare-all`, `selfcorr dedup run` (exact, MinHash,
BGE-M3 semantic + OpenAI-compatible judge; checkpointed and resumable). Near-duplicate retrieval uses DataTrove's
official MinHash (native backend kept for comparison, `docs/DEDUP_RETRIEVAL_EVALUATION.md`). Every retrieved
candidate is judged; only exact normalized matches count as duplicates without the judge. Outputs include one cleaned dataset per discovery source,
`selfcorr dedup publish` (shared storage / private Hub repo) and `selfcorr dedup fetch` for DTMs. Tested offline on
bounded fixtures; RunPod commands (sequential GPU phases) in `docs/RUNPOD_DEDUP.md`. Thresholds and allocation
policy are provisional (D-068). Only a complete run over all selected discovery and protected datasets is a final
release (D-069): every registry-required dataset, a pinned and hash-verified embedder (D-073), and a pinned
judge with a definite verdict for every candidate. Partial runs are infrastructure tests.

**Planned analyses (not implemented):** five residual-stream probe tasks P1-P5 (D-074), giving 1,120 classifiers
per extraction position. They are followed by custom SAEs on selected layers, SAE-latent probes, feature-level
temporal and causal analyses, ablation, patching, restoration and conditional steering (D-075). Required evaluation
principles are D-076..D-089.

**Stage 4 (generation):** `selfcorr generate plan|smoke|fixtures|run|status|inspect|validate-tokenizer`. It
uses real tiny Hugging Face Llama models (4 and 32 layers, random weights, CPU) and HF Transformers and vLLM
backends (vLLM tested only against an API contract stub). Traces keep exact prompt and output token ids and full
provenance; runs are sharded, checkpointed and resumable. Scripted synthetic reasoning fixtures cover 11
categories. Install with `pip install -e .[models]`. Real-backend GPU validation is pending; see
`docs/STAGE_04_REPORT.md`.

**Stage 5A/5B (annotation infrastructure):** versioned trace-annotation contracts, deterministic segmentation,
quote-based evidence resolution with exact token alignment, judge interfaces (scripted and manual exchange; no
production judge), population and probe-label derivation (`docs/ANNOTATION_METHODOLOGY.md`). Stage 5B adds
external-resource adapters (PRM800K, ProcessBench, ReasoningFlow), candidate screening, seeded sampling, human
assignment, blind task export/import and adjudication (`docs/STAGE_05B_REPORT.md`). Judge evaluation and human
validation runs are not done. Stage 5C adds char-level semantic annotation for external text, lifecycle roles and
freeze manifests, an offline browser annotation tool, rubric versioning and calibration records, judge adapters
and experimental architectures and long-context strategies, the evaluation and statistics framework,
escalation, cost instrumentation and machine-readable readiness gates (`docs/STAGE_05C_REPORT.md`,
`docs/JUDGE_EVALUATION.md`). Production annotation is blocked (`python scripts/annotation_readiness.py`).

**Not implemented:** activation extraction, probing,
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

Dataset integration (Stage 2; real data always outside the repository):

```bash
python -m pip install -e ".[test,data,verify]" -c constraints/cpu-test.txt    # + "procedural" on Linux
export SELFCORR_DATA_ROOT=/path/outside/the/repo
python -m selfcorr dataset list
python -m selfcorr dataset inspect deepmath --online
python -m selfcorr dataset sample deepmath --online --limit 100     # bounded, metered, standardized + report
python -m selfcorr dataset validate deepmath
python -m selfcorr dataset provision deepmath                       # plan only; --authorize-download to fetch
python -m selfcorr dataset prepare deepmath --resume                # from a provisioned snapshot
```

See `docs/DATASET_PROVISIONING_GUIDE.md` and `docs/DATASET_ADAPTER_GUIDE.md`. On Windows machines with Application
Control enabled, the `selfcorr.exe` launcher may be blocked; `python -m selfcorr` is equivalent.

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

# Research Decision Register

Living register of project decisions. Statuses:

| Status | Meaning |
|---|---|
| **LOCKED** | Decided. Changing it needs an explicit, recorded team decision. Enforced in config/schema where possible. |
| **SELECTED_PENDING_VALIDATION** | Chosen, but must pass a named validation before full-scale use. |
| **OPEN** | Not decided. Code must not silently pick an answer; it fails or demands an explicit policy reference. |
| **DEFERRED** | Out of scope for the current research phase. |

Code and configs cite these IDs (e.g. `D-001`). When a decision changes, update the row, add a dated entry to the
change log at the bottom, and update the configs and tests that enforce it.

Last reviewed: 2026-11-26 (Stage 1).

## Research objective

Discover internal representations predictive of **spontaneous successful self-correction** in reasoning LLMs and
test whether intervening on them causally improves error recovery and final reasoning performance. Not:
predicting final-answer correctness, detecting reconsideration vocabulary, or forcing longer traces.

A positive example contains a demonstrable reasoning error that is subsequently successfully resolved. Its final
answer may still be wrong because of a different error.

## Register

### Models and generation

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-002 | Subject model `deepseek-ai/DeepSeek-R1-Distill-Llama-8B`, frozen parameters, revision `6a6f4aa4197940add57724a7707d069478df56b1` (model and tokenizer). | LOCKED (model); revision SELECTED_PENDING_VALIDATION | `configs/models/deepseek_r1_distill_llama_8b.yaml`. Upstream `config.json` verified: 32 layers, hidden 4096, 8 KV heads, vocab 128256, 131072 positions. Tokenizer-level checks (`<think>` tokens, decode survival) are GPU smoke-test items. |
| D-003 | Sampling temperature 0.6, top-p 0.95 (matches upstream `generation_config.json`). | LOCKED | Model config `generation_defaults`. `top_k` 0 (disabled). |
| D-020 | Initial pilot generation cap 32,768 tokens; the **operational cap** is chosen from pilot truncation measurements. | Initial cap LOCKED; operational cap **OPEN** | Profiles carry 32,768; pilot/full plans emit a `generation_cap` warning. Note: tokenizer `model_max_length` is 16,384 (see dataset audit). |
| D-036 | No forced reconsideration during natural discovery generation (no injected "Wait", no budget forcing). | LOCKED | Stage 4 generation must expose no such option for discovery runs. |
| D-033 | Exact prompt and generated token IDs are preserved for activation replay. | LOCKED | `GenerationTrace` requires `prompt_token_ids` and `generated_token_ids` as strict non-negative ints. |
| D-037 | Model and tokenizer revisions pinned (40-hex) before scientific execution. | LOCKED | `ModelConfig` rejects research models without pins; scientific records reject unpinned revisions. |
| D-043 | Software stack: one GPU environment with `torch==2.14.0` for both vLLM generation and HF replay (vLLM 0.33.0 pins torch 2.14.0 and transformers `>=5.16.1,<5.21`; verified in PyPI metadata and in `requirements/cuda.txt` at tag `v0.33.0`, commit `4ba787ec9959`). The local CPU environment stays torch-free. | SELECTED_PENDING_VALIDATION | `pyproject.toml` extras. vLLM ships Linux wheels only. Must be resolved and installed on the RunPod image (roadmap stage 11). |
| D-056 | Prompt budget `max_prompt_tokens: 4096` (subject tokens) for pilot/full; serving engines must set `max_model_len >= max_prompt_tokens + max_new_tokens` (36,864). | SELECTED_PENDING_VALIDATION | `generation_context` gate and a registry check refuse configs exceeding the subject's 131,072 positions. Re-measure prompt lengths in the pilot. |

### Datasets and collection

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-001 | Exact dataset ownership per experiment slot. Constraint known: Rastin and Kevin divide NuminaMath-1.5 and DeepMath-103K. | **OPEN** | All seven `configs/experiments/slot_NN.yaml` have `dataset: null`. Pilot/full gates fail with `experiment_assignment` until a slot names the dataset. |
| D-009 | Seven active discovery datasets: NuminaMath-1.5, DeepMath-103K, s1 Full59K, DeepScaleR Difficulty, Big-Math-RL-Verified, MathScaleQA-2M, Reasoning Gym. OpenMathReasoning is backup only. | LOCKED | Registry roles; backup needs `--use-backup`. |
| D-010 | Steering/reasoning evaluation sets: GSM8K, MATH-500, MathArena final-answer comps, LEMMA, HumanEval+. | LOCKED (selection) | Role `steering_eval`, protected. |
| D-012 | Omni-MATH as the external classifier evaluation set. | SELECTED_PENDING_VALIDATION (provisional) | Role `classifier_eval`. Validation: overlap audit against all discovery pools (s1 overlap already verified, see dataset audit) and Math-Verify coverage of its answer formats. |
| D-007 | Omni-MATH never participates in classifier training or hyperparameter selection. | LOCKED | Dataset config flags; `check_probe_training_data`; protected datasets refused by discovery runs. |
| D-004 | Initial candidate pool 5,000 questions per experiment (revised from 50,000 on 2026-11-26, D-066); expandable based on correction yield. | LOCKED | `collection_targets.yaml` (`initial_candidate_pool`, `candidate_pool_expandable`). DeepScaleR Difficulty (40,308) now meets it; an expanded pool above a source's size is still flagged by the `candidate_pool` gate. |
| D-005 | Per experiment: 1,000 successful corrections, 500 errors without correction, 300 directly correct, 200 unsuccessful corrections (2,000 selected; split 1,600/200/200). Across seven: 35,000 candidates, 7,000 positive, 7,000 negative, 14,000 selected, 11,200 train / 1,400 validation / 1,400 test, 224 layer classifiers per extraction position. Revised 2026-11-26 from 10,000/5,000/3,000/2,000 (D-066). | LOCKED | `selfcorr.data.quotas` recomputes every number (including split totals) and the 224 from the subject model's layer count. Quantities stay configurable in `collection_targets.yaml`. |
| D-006 | Group-disjoint 80/10/10 train/validation/test split with the allocation table in `collection_targets.yaml`. Targets never justify breaking group isolation or fabricating labels. | LOCKED | Quota arithmetic; `ProblemRecord` requires a duplicate group for split members; `check_group_disjoint_splits`. |
| D-032 | Preserve every generated trace, including unselected, uncertain and truncated traces. | LOCKED | `preserve_all_traces: true`; no deletion code exists. |
| D-047 | Pilot uses about 200 questions per discovery dataset initially. | LOCKED | `pilot.yaml` `max_questions_per_dataset: 200`. |
| D-045 | Reasoning Gym generator selection, configurations and seeds. | **OPEN** | `generators: []`; pilot/full gate `candidate_pool` fails. |
| D-044 | s1 rows sourced from `KbsdJames/Omni-MATH` are excluded from discovery. | LOCKED (follows from D-007/D-013) | Required exclusion rule in `s1_full59k.yaml`. |

### Dataset integration (Stage 2)

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-057 | Eligibility of NuminaMath MCQ rows for the candidate pool. | **OPEN** | Accepted with flag `choice_answer`; nothing removed. |
| D-058 | Proof-only problems (no final answer) in discovery pools. | **OPEN** | Labelled `unsupported: proof_only_no_final_answer`, kept for audit; not deleted. NuminaMath head sample: 55/100. |
| D-059 | Acceptance policy for disjunctive / multiple-candidate reference answers ("f(x)=0 or f(x)=x", "2, 3, or 4", list answers). | **OPEN** | Quarantined `multiple_candidate_reference_answers`. |
| D-060 | Use of model-generated reference answers (MathScaleQA GPT-3.5 completions; OpenMathReasoning majority votes). | **OPEN** | Flagged `model_generated_reference` / `reference_is_majority_vote`; ambiguous free-text answers quarantined. |
| D-061 | Reasoning Gym validation-only generator set (basic_arithmetic, gcd, fraction_simplification, simple_equations, polynomial_equations, prime_factorization; size 20, seed 1). | SELECTED_PENDING_VALIDATION (provisional, tests only) | `validation_generators` in `reasoning_gym.yaml`. It is NOT the research distribution (D-045 stays OPEN). |
| D-062 | Data access stack: `huggingface_hub` (metadata, revision checks, metered range reads, resumable `snapshot_download`) + `pyarrow`; `datasets` not used because its streaming row limits do not bound network bytes. Math-Verify 0.9.0 in a persistent worker process with per-item timeouts. | SELECTED_PENDING_VALIDATION | `data` / `verify` extras; validated on Windows/3.12 against 12 real datasets. |
| D-063 | HumanEval+ prompts come from the pinned HF port `evalplus/humanevalplus`; EvalPlus itself is not installed (0.3.1 requires transformers, openai, anthropic, google-generativeai). | SELECTED_PENDING_VALIDATION | Parity with the official EvalPlus v0.1.10 release verified: 164/164 identical (`dataset parity`); asset SHA-256 pinned. Grading still needs a sandbox (D-017). |
| D-064 | Bounded sampling never reads heavy reference-trace / test columns unless `--include-heavy-columns`; a column that is the question/answer/solution source is never skipped. | LOCKED (engineering) | Recorded as `skipped_columns`; trace counts reported as unknown, not zero. |
| D-065 | Metadata-based protected-source quarantine (s1 `KbsdJames/Omni-MATH` tags) is a first filter only, never a substitute for global deduplication. | LOCKED | Discovery manifests are `not_cleared_pending_dedup`; no record can be `cleared` without a duplicate group and the Stage 3 gate. |
| D-066 | Collection targets reduced tenfold (D-004, D-005) under the project time constraint; class proportions, 80/10/10 group-disjoint splits, positive-class definition and all safety mechanisms unchanged. Stage 2 reports record the earlier targets and are preserved as historical. | LOCKED | `collection_targets.yaml`; `tests/unit/test_quotas.py`. |
| D-067 | Learning-curve probe training-set sizes per experiment: 100, 200, 400, 800, 1,200, 1,600 (largest = full train split). | PROVISIONAL | `collection_targets.yaml` `learning_curve_train_sizes`; validated strictly increasing and within the train split. |

### Deduplication and evaluation integrity

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-013 | Protected evaluation data takes precedence over discovery data during deduplication. | LOCKED | Protected datasets list `protected_splits`; the locked `protected_evaluation_datasets` list in `collection_targets.yaml` must match the per-dataset flags; `check_problem_against_registry` derives each record's protection from the registry; stage 2 must drop the discovery side of every conflict. |
| D-008 | Global deduplication thresholds (exact, near-duplicate, semantic) and cross-experiment allocation policy, including whether non-evaluation splits of protected datasets (e.g. GSM8K train) block discovery items. | **OPEN** | Conservative default in configs: all registered splits of protected datasets are protected. Candidate tools: datatrove MinHash, BGE-M3 + FAISS, llm-decontaminator. |
| D-018 | No test-set tuning. | LOCKED | `Regularization.selected_on_split` cannot be `test`; normalization fitted on train only. |
| D-016 | No future-token leakage into predictive probes: a predictive probe reads strictly before the target event. | LOCKED | `ProbeRecord` requires a negative `extraction_offset_tokens` for `probe_kind: predictive`. |
| D-034 | Truncation is never arbitrarily mapped to a negative label. | LOCKED | `AnnotationRecord` rejects truncated traces with negative classes unless a `label_policy_id` cites a decision. |
| D-035 | Final-answer correctness is never conflated with successful self-correction. | LOCKED | `successful_correction` requires a corrected event and does not depend on `final_answer.correct`. |
| D-017 | No untrusted generated code executes on the shared host. | LOCKED | EvalPlus is not a project dependency; HumanEval+ grading only in an isolated sandbox. |
| D-025 | Final development/test partition of the steering benchmarks. | **OPEN** | `EvaluationRecord.benchmark_partition` allows `unassigned`. All steering datasets disallow hyperparameter selection until decided. |
| D-026 | Statistical power and multiple-comparison policy. | **OPEN** | MathArena has 139 problems; power must be computed before steering claims. |

### Annotation

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-011 | Qwen3-32B (revision `9216db5781bf21249d130ec9da846c4624c16137`) judges intermediate reasoning errors and corrections. | SELECTED_PENDING_VALIDATION | Must be validated against human labels before full-scale use (D-019). Context risk: 40,960 positions vs 32,768-token traces. |
| D-031 | Math-Verify (`math-verify==0.9.0`) decides final-answer mathematical equivalence. | SELECTED_PENDING_VALIDATION | Validate on each dataset's answer formats; Reasoning Gym uses its own scorers; HumanEval+ uses tests. |
| D-014 | Annotation policy for ambiguous events and mixed correction events (one fixed, one not). | **OPEN** | Contracts accept such traces only as `uncertain`, or with an explicit `label_policy_id`. |
| D-015 | Event-level versus trace-level prediction target. | **OPEN** | Contracts store both (events inside trace-level annotations). |
| D-019 | Human annotation acceptance thresholds (agreement metrics and cut-offs). | **OPEN** | `review_status` and `JudgeProvenance` support human review. |
| D-055 | Long-context annotation strategy. A maximal 32,768-token trace plus problem/prompt (4,096) and instructions, reference material and structured response (estimate 8,192, `annotation_overhead_tokens`) needs ~45,056 judge tokens; Qwen3-32B supports 40,960 natively (static YaRN to 131,072 is validated by Qwen, with a short-text quality caveat). Options: YaRN, non-thinking mode, segment-wise judging, a lower generation cap (D-020) or another judge. Traces are never truncated. | **OPEN** | The pilot/full `annotation_context` gate fails until resolved. Token counts are subject-tokenizer estimates; the Qwen tokenizer differs. |

### Activations, probes, steering

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-022 | Hook semantics: `resid_post` = output of decoder layer L (zero-based), before the final norm for the last layer, identical for every layer. | SELECTED_PENDING_VALIDATION | Only `resid_post` exists in the contracts. Validated in stage 3/5 against HF `hidden_states` (the previous repo showed `hidden_states[L+1]` equals the hook output, but does not see hook edits). |
| D-021 | Exact activation extraction positions. | **OPEN** | `ActivationRecord.position_labels` are free labels; positions are explicit token indices. |
| D-023 | Predictive horizon and negative-position matching. | **OPEN** | Sign of the offset is locked by D-016; magnitude is open. |
| D-027 | Regularization and combined-layer probe details. | **OPEN** | `Regularization` records whatever is chosen. |
| D-028 | Layer retention criteria (which layers' activations are kept after analysis). | **OPEN** | No deletion code exists (D-039). |
| D-041 | Activation storage format (Zarr vs memory-mapped arrays). | **OPEN** | `StorageRef.backend` allows both. |
| D-024 | Steering coefficient scaling and intervention timing. | **OPEN** | `SteeringSpec.intervention_timing` is a free label; scaling options are enumerated, not chosen. |
| D-029 | Optimization objective and trial budget (Optuna). | **OPEN** | |
| D-046 | Classifiers from the previous repository (final-answer correctness) are not self-correction classifiers and are not reused as such. | LOCKED | See `docs/PREVIOUS_REPOSITORY_AUDIT.md`. |

### Infrastructure and process

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-038 | Test artifacts are kept separate from scientific artifacts. | LOCKED | `test` and `scientific` namespaces; synthetic records rejected outside `test`; test profile writes only to `test`. |
| D-039 | No deletion of irreplaceable research artifacts before verified backup. | LOCKED | No cleanup code; writers refuse to overwrite existing files. |
| D-040 | Storage split: GitHub for code/config/docs/tests; RunPod network volume for active data, model cache, activations, outputs; private Hugging Face repos (or equivalent) for archives. | SELECTED_PENDING_VALIDATION | Volume mount and archive destinations to be configured by the user. |
| D-048 | Test profile: CPU, tiny random Llama models (4 layers / hidden 64, and 32 layers), scripted generation, mock annotation, no network. | SELECTED_PENDING_VALIDATION | Models are configs only until roadmap stage 3. |
| D-049 | DTM interface: `python -m selfcorr.run --dataset X --mode {test,pilot,full} [--resume]` plus `selfcorr list/show/validate/quotas/plan`. | SELECTED_PENDING_VALIDATION | Pilot/full additionally require `--authorize-pilot` / `--authorize-full <experiment>`. |
| D-030 | License of this repository. | **OPEN** | No LICENSE file yet. The previous repository used MIT. Must be chosen before vendoring third-party code. |

### Deferred

| ID | Topic | Status |
|---|---|---|
| D-050 | Custom SAE training | DEFERRED |
| D-051 | Pretrained SAE integration | DEFERRED |
| D-052 | Attention-head and circuit analysis | DEFERRED |
| D-053 | Second-model replication | DEFERRED |
| D-054 | Large-scale multi-feature interventions | DEFERRED |

## Change log

| Date | Change |
|---|---|
| 2026-11-26 | Register created (Stage 1). Pins verified against the Hub API on this date. |
| 2026-11-26 | Stage 1B: added D-055 (annotation context, OPEN) and D-056 (prompt budget); D-043 verified against the vLLM v0.33.0 tag; D-013 strengthened by the locked protected list and registry-derived record protection; DeepScaleR verified (source level) to include Omni-MATH. |
| 2026-11-26 | Stage 2: added D-057..D-065 (dataset eligibility questions OPEN; data stack, EvalPlus parity, heavy-column and quarantine rules). |

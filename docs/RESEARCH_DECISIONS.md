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

Self-correction is analysed as three components: error recognition, correction timing and successful correction
execution (D-071). Objectives include conditional feature steering, which intervenes only when an error state is
detected (D-070). Features come from linear probes and from custom SAEs trained on selected layers before DTM
release (D-050). Steering is compared against prompting-based self-correction and computation-matched baselines
(D-072).

## Register

### Models and generation

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-002 | Subject model `deepseek-ai/DeepSeek-R1-Distill-Llama-8B`, frozen parameters, revision `6a6f4aa4197940add57724a7707d069478df56b1` (model and tokenizer). | LOCKED (model); revision SELECTED_PENDING_VALIDATION | `configs/models/deepseek_r1_distill_llama_8b.yaml`. Upstream `config.json` verified: 32 layers, hidden 4096, 8 KV heads, vocab 128256, 131072 positions. Tokenizer-level checks (`<think>` tokens, decode survival) are GPU smoke-test items. |
| D-003 | Sampling temperature 0.6, top-p 0.95 (matches upstream `generation_config.json`). | LOCKED | Model config `generation_defaults`. `top_k` 0 (disabled). |
| D-020 | Initial pilot generation cap 32,768 tokens; the **operational cap** is chosen from pilot truncation measurements. | Initial cap LOCKED; operational cap **OPEN** | Profiles carry 32,768; pilot/full plans emit a `generation_cap` warning. Note: tokenizer `model_max_length` is 16,384 (see dataset audit). |
| D-036 | No forced reconsideration during natural discovery generation (no injected "Wait", no budget forcing). | LOCKED | Stage 4: no backend or CLI option inserts text or forces continuation; `check_template` rejects templates containing reconsideration words; the vLLM backend passes `ignore_eos=False`, `stop=None`, `min_p=0`, `repetition_penalty=1`. |
| D-033 | Exact prompt and generated token IDs are preserved for activation replay. | LOCKED | `GenerationTrace` requires `prompt_token_ids` and `generated_token_ids` as strict non-negative ints. |
| D-090 | Discovery prompt template `deepseek_r1_math_v1`: no system prompt; user turn `{question}\n\nPlease reason step by step, and put your final answer within \boxed{}.` (DeepSeek-R1 usage recommendation); the tokenizer's own chat template adds `<｜Assistant｜><think>\n`. Verified against the pinned tokenizer `6a6f4aa4` (2026-11-28, tokenizer files only): suffix exact at text and token level `[128012, 128013, 198]`, `<think>`/`</think>` single tokens (128013/128014) surviving `skip_special_tokens`, BOS once; pad = EOS = 128001. **Tokenizer loading corrected 2026-11-30:** the 2026-11-28 check covered only the suffix and special tokens and missed that transformers 5.20.2 `AutoTokenizer` rebuilds this tokenizer (`tokenizer_class: LlamaTokenizerFast`) as `LlamaTokenizer` with a Metaspace/SentencePiece-style pipeline instead of the serialized byte-level one (upstream: huggingface/transformers#45488, #49252, #50448), changing ids and decoded text. `load_research_tokenizer` now uses the generic `PreTrainedTokenizerFast` (`TokenizersBackend`) on `tokenizer.json` + `tokenizer_config.json`, and refuses files whose SHA-256 differ from `tokenizer_files_sha256` or whose loaded pipeline differs from `tokenizers.Tokenizer.from_file`. Re-validated on the pinned files: 76/76 parity cases against the raw reference (encoding, decoding, noncanonical ids, whitespace, Unicode/LaTeX/CJK/emoji, truncated multibyte, specials, single BOS, chat template vs direct encoding, batch padding both sides, save/reload) plus the template check. `VLLMBackend` refuses to start if vLLM's own tokenizer disagrees with this one on the probe set. This is tokenizer parity only: vLLM incremental detokenization and pretrained generation/replay parity remain open GPU items. | SELECTED_PENDING_VALIDATION (provisional) | `configs/generation/default.yaml`; the template hash (our template + chat template) enters every trace and the run key; `selfcorr generate validate-tokenizer [--local-dir]`; `generation.models.load_research_tokenizer`, `generation.tokenizer_parity`; `tests/unit/test_tokenizer_loading.py`, `tests/realdata/test_deepseek_tokenizer_loading.py`. |
| D-091 | Number of independent generations per question for collection. | **OPEN** | Default 1 in test mode; pilot/full require an explicit `--samples-per-question`. Each sample gets its own 63-bit seed derived from (base seed, experiment, problem, sample index). |
| D-092 | Sampling semantics. Research: temperature 0.6, top-p 0.95, top-k disabled (0), no min-p, repetition penalty 1, initial pilot cap 32,768 (operational cap OPEN, D-020), prompt budget 4,096, serving context ≥ prompt + output. Each vLLM request carries its own seed (`seed_scope: request`). HF backend: `batch_size=1` seeds each sequence (`request`); larger batches share one seed (`batch`) and are not batch-invariant. The merged `GenerationConfig` is recorded per trace, and a Hub `generation_config` that would change a requested value stops the run. | LOCKED (semantics) | `selfcorr.generation.backends`; `GenerationTrace.effective_sampling`, `effective_seed` and `seed_scope`. |
| D-093 | Interventions run only on the HF Transformers backend (in-process forward hooks on decoder layers, with a per-row `BatchLayout`). vLLM runs the model in engine workers with CUDA graphs and a paged KV cache, so ordinary hooks do not apply and `VLLMBackend` refuses an intervention. Steering, patching and replay use HF (teacher-forced replay of `GenerationTrace.full_token_ids`). | LOCKED (architecture) | `selfcorr.generation.interventions`. Any vLLM-side mechanism needs its own validation. |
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
| D-004 | Initial candidate pool 50,000 questions per experiment where feasible; expandable based on correction yield. | LOCKED | `collection_targets.yaml`. Feasibility flag: DeepScaleR Difficulty has 40,308 problems (flagged by the `candidate_pool` gate). Reduced alternative (5,000) in `targets/reduced.yaml` (D-066). |
| D-005 | Per experiment: 10,000 successful corrections, 5,000 errors without correction, 3,000 directly correct, 2,000 unsuccessful corrections (20,000 selected; split 16,000/2,000/2,000). Across seven: 350,000 candidates, 70,000 positive, 70,000 negative, 140,000 selected, 112,000 train / 14,000 validation / 14,000 test, 224 layer classifiers per extraction position. | LOCKED | `selfcorr.data.quotas` recomputes every number (including split totals) and the 224 from the subject model's layer count. Restored 2026-11-28 after a temporary reduction (D-066). |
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
| D-066 | Reduced collection targets (one tenth of D-004/D-005: 1,000/500/300/200 per experiment, 2,000 selected, 5,000-question pool; across seven 7,000 positive / 7,000 negative, 11,200/1,400/1,400 splits, 224 probes; learning curve 100-1,600) are a supported **alternative**, not the active set. The active set is D-004/D-005 (restored 2026-11-28). | LOCKED (alternative) | `configs/experiments/targets/reduced.yaml`, selected with `SELFCORR_COLLECTION_TARGETS=reduced` or `Registry.load(collection_targets="reduced")`; the variant changes the config digest recorded in every manifest. |
| D-067 | Learning-curve probe training-set sizes per experiment: 500, 1,000, 2,000, 4,000, 8,000, 12,000, 16,000 (largest = full train split). | PROVISIONAL | `collection_targets.yaml` `learning_curve_train_sizes`; validated strictly increasing and within the train split. |
| D-068 | Global dedup defaults (`configs/dedup/global.yaml`, schema 2):<br>- **Normalization:** NFKC/lowercase/whitespace; exact matches on normalized text are the only duplicates accepted without the judge.<br>- **MinHash** (candidate retrieval only): DataTrove 0.10.1 official `MinhashDedupSignature`/`MinhashDedupBuckets` by default, with math-safe settings (word/symbol 3-grams, 14×8, no number/punctuation normalization). The native char-5 MinHash stays available for comparison.<br>- **Semantic retrieval:** BGE-M3 cosine top-10 ≥ 0.85.<br>- **Judge:** every MinHash and semantic candidate goes to the OpenAI-compatible judge (auto-accept null). Unjudged or uncertain protected pairs count as duplicates and discovery pairs as distinct, in infrastructure runs only.<br>- **Allocation:** within-dataset `keep_one`; cross-experiment clusters are kept by the first dataset in `allocation_priority`, with blocked sources and the backup last.<br>- **Splits:** by salted group hash at 80/10/10.<br>Protected precedence (D-013) is not configurable. | PROVISIONAL (refines D-008, which stays OPEN) | Embedding model `BAAI/bge-m3` pinned at `5617a9f61b028005a4858fdac845db406aefb181` (Hub `main`, MIT). Controlled retrieval comparison in `docs/DEDUP_RETRIEVAL_EVALUATION.md` (not full scale). `selfcorr.dedup.engine`, `selfcorr.dedup.minhash`; `tests/unit/test_dedup.py`. |
| D-069 | Only a complete, fully verified global dedup run is a final release. It requires:<br>- scientific inputs;<br>- every discovery dataset required by the experiment registry, i.e. each slot's assigned dataset or, while D-001 is OPEN, its candidates (currently all seven `discovery` datasets);<br>- every protected evaluation dataset;<br>- exact, MinHash and semantic dedup all enabled;<br>- a pinned embedder loaded from hash-verified local files;<br>- a judge (not `--verifier none`) with a pinned 40-hex revision that has completed with a definite verdict for every candidate pair (no uncertain or unverified pairs);<br>- no auto-accept.<br>Partial or fixture runs are `infrastructure_test`. Nothing substitutes one dataset for another: a replacement (e.g. for Big-Math) requires a recorded decision and a registry edit, and backup datasets never count. | LOCKED | `engine.release_status`, `engine.required_discovery_datasets`. Manifests carry `release` and full provenance: embedder, MinHash backend/version, judge spec (model, revision, prompt sha256, decoding, parser), judge fingerprint, server-reported model list, thresholds, and the `verification.jsonl` sha256. A changed judge invalidates the judge/resolve/export results; any other configuration, input or embedder change produces a new run id. publish/fetch/`iter_cleaned` refuse non-final output without `--infrastructure-test` / `allow_infrastructure_test`. |
| D-073 | Embedding model loading safety. BGE-M3 at the pinned revision publishes weights only as pickle (`pytorch_model.bin`). Only the dense-model files are downloaded, each verified against its pinned size and LFS sha256 or Git blob id from Hub metadata. The model is loaded from that local copy with Hub access off, through torch's weights-only unpickler (`TORCH_FORCE_WEIGHTS_ONLY_LOAD=1`, torch ≥ 2.6). The colbert/sparse `.pt` heads and the community ONNX export are not used. `model.safetensors` exists only on 16 unmerged PR refs of unverified provenance and is **not approved**. | LOCKED (policy) | `semantic.embedding_files` in `configs/dedup/global.yaml`; `backends.verify_model_files`, `SentenceTransformerEmbedder.prepare_files`; a run without a verified manifest cannot be final. A project-made safetensors conversion of the verified `.bin` would need a recorded decision (not done). |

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
| D-070 | Conditional feature steering is a research objective: intervene on a self-correction feature/direction only when a detector (probe or SAE feature) indicates an error state, compared with unconditional steering. | SELECTED (objective) | Trigger signal, threshold and timing are OPEN (with D-024). Not implemented. |
| D-071 | Self-correction is analysed as three distinct components: **error recognition** (the model internally registers an error), **correction timing** (when the correction begins relative to the error), and **successful correction execution** (the correction actually resolves the error). Probes, features and steering results are reported per component. | SELECTED | Operational definitions and labels per component are OPEN (relates to D-014, D-015, D-023); annotation contracts must be able to carry all three before Stage 4 full use. |
| D-072 | Evaluation plan includes prompting-based self-correction baselines (e.g. explicit "check your work"/reflection prompts) and computation-matched baselines (equal generated-token or compute budget without steering) alongside steering results. | SELECTED (plan) | Exact prompts, budget-matching rule and statistics are OPEN (with D-024, D-026). |
| D-050 | Custom SAE training is **in scope before DTM release**. SAEs are trained on layers selected after the residual-stream probe analysis; each DTM trains their own SAE using shared, configurable infrastructure. | SELECTED (scope) | **DEFERRED until the residual-stream probe stage is complete:** SAE architecture, sparsity mechanism, training corpus and hyperparameters. Not implemented; layer selection depends on D-028/D-074. Roadmap stage 6b. |
| D-074 | Five residual-stream linear probe tasks (all 32 layers, seven discovery experiments):<br>- **P1:** predict successful self-correction (primary, original task);<br>- **P2:** detect an existing reasoning error;<br>- **P3:** predict subsequent error recognition;<br>- **P4:** predict subsequent reconsideration;<br>- **P5:** predict successful recovery given an error.<br>The complete sweep is 5 × 32 × 7 = **1,120 classifiers per extraction position**, before any additional configurations. | SELECTED (scope) | **OPEN:** label definitions, prediction horizons, eligible populations and matching rules per task. The tasks need not share examples (P5, for instance, is conditioned on an error). `collection_targets.yaml` still sizes P1 (224 = 7 × 32 per position); collection quotas for P2-P5 are OPEN. Not implemented. Relates to D-021, D-023, D-071. |
| D-075 | After residual-stream probing:<br>- train custom SAEs on the selected layers (D-050);<br>- train probes on SAE latent activations;<br>- analyse individual feature activations;<br>- investigate temporal feature ordering;<br>- investigate feature-level causal interactions;<br>- support feature ablation, activation patching and restoration experiments;<br>- investigate conditional steering (D-070). | SELECTED (plan) | Methods and parameters OPEN; not implemented. Roadmap stages 6b-7. |

### Infrastructure and process

| ID | Decision | Status | Enforcement / notes |
|---|---|---|---|
| D-038 | Test artifacts are kept separate from scientific artifacts. | LOCKED | `test` and `scientific` namespaces; synthetic records rejected outside `test`; test profile writes only to `test`. |
| D-039 | No deletion of irreplaceable research artifacts before verified backup. | LOCKED | No cleanup code; writers refuse to overwrite existing files. |
| D-040 | Storage split: GitHub for code/config/docs/tests; RunPod network volume for active data, model cache, activations, outputs; private Hugging Face repos (or equivalent) for archives. | SELECTED_PENDING_VALIDATION | Volume mount and archive destinations to be configured by the user. |
| D-048 | Test profile: CPU, tiny random Llama models (4 layers / hidden 64, and 32 layers), scripted generation, mock annotation, no network. | SELECTED_PENDING_VALIDATION | Models are configs only until roadmap stage 3. |
| D-049 | DTM interface: `python -m selfcorr.run --dataset X --mode {test,pilot,full} [--resume]` plus `selfcorr list/show/validate/quotas/plan`. | SELECTED_PENDING_VALIDATION | Pilot/full additionally require `--authorize-pilot` / `--authorize-full <experiment>`. |
| D-030 | License of this repository. | **OPEN** | No LICENSE file yet. The previous repository used MIT. Must be chosen before vendoring third-party code. |

### Required evaluation design principles

| ID | Principle | Status | Notes |
|---|---|---|---|
| D-076 | No future-token leakage: features, probes and steering triggers at position t use only activations and tokens up to t. | LOCKED (requirement) | Enforced when positions/horizons are implemented (D-021, D-023). |
| D-077 | Protected, untouched final test datasets: never used for training, feature discovery, selection, threshold or hyperparameter tuning. | LOCKED (requirement) | Extends D-007/D-013; protected sets frozen by hash in every dedup run. |
| D-078 | Problem- and duplicate-group isolation across train/validation/test. | LOCKED (requirement) | D-006; `duplicate_group_id` and group-hash splits from global dedup. |
| D-079 | Separate data for SAE training, feature discovery, feature selection and final evaluation. | LOCKED (requirement) | Partition scheme OPEN (with D-050). |
| D-080 | Human validation of judge annotations before full-scale use. | LOCKED (requirement) | D-019 thresholds OPEN. |
| D-081 | Lexical, length, position and difficulty controls for every probe and feature result. | LOCKED (requirement) | Control design OPEN. |
| D-082 | Random-label and random-direction controls. | LOCKED (requirement) | Shuffled-label probes; norm-matched random directions (stage 7). |
| D-083 | Cross-dataset generalization: train on one discovery experiment, evaluate on the others. | LOCKED (requirement) | Seven experiments make a 7 × 7 transfer matrix possible. |
| D-084 | Prompting-based self-correction and computation-matched baselines for every intervention. | LOCKED (requirement) | D-072. |
| D-085 | Measure unnecessary corrections (changing a correct step) and harmful corrections (correct → incorrect), not only successful ones. | LOCKED (requirement) | Outcome definitions OPEN. |
| D-086 | Paired baseline/intervention outcome matrices: per problem, correct→correct, correct→wrong, wrong→correct and wrong→wrong. | LOCKED (requirement) | |
| D-087 | Confidence intervals and appropriate multiple-comparison corrections for all reported comparisons. | LOCKED (requirement) | Policy details OPEN (D-026). |
| D-088 | Causal claims require intervention evidence (ablation, patching, steering with controls); activation correlation alone supports only predictive claims. | LOCKED (requirement) | |
| D-089 | Reports separate behavioural observations from hypothesized internal mechanisms. | LOCKED (requirement) | |

### Deferred

| ID | Topic | Status |
|---|---|---|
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
| 2026-11-28 | D-004/D-005 restored to 10,000/5,000/3,000/2,000 (50,000 pool); reduced set kept as alternative (D-066); D-067 learning curve 500-16,000; D-068 BGE-M3 pin and datatrove disclosure; added D-069 (final-release rule), D-070 (conditional steering), D-071 (recognition / timing / execution), D-072 (prompting and computation-matched baselines); D-050 custom SAE training moved from Deferred into scope (details OPEN). |
| 2026-11-28 | Stage 3 final corrections: DataTrove MinHash integrated as the default retrieval backend (native kept); all retrieval candidates judged; D-068/D-069 revised (verified, registry-derived completeness, judge provenance and invalidation); added D-073 (embedding loading safety), D-074 (probe tasks P1-P5, 1,120 classifiers per position), D-075 (post-probe SAE/feature analyses), D-076..D-089 (required evaluation design principles); D-050 SAE details deferred until the probe stage is complete. |
| 2026-11-28 | Stage 4: added D-090 (prompt template, provisional, verified against the pinned tokenizer), D-091 (samples per question, OPEN), D-092 (sampling and seed semantics), D-093 (interventions HF-only); D-036 enforcement recorded. |
| 2026-11-30 | Stage 4 tokenizer-loader correction: D-090 updated (AutoTokenizer pipeline replacement, generic `tokenizer.json` loader with hash and pipeline checks, vLLM tokenizer probe; re-validated on the pinned files). |

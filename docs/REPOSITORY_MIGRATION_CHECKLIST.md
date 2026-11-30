# Repository Migration Checklist (prepared in Stage 5C; migration not performed)

After Stage 5C, the owner will move the validated source tree into a new clean Git repository. This checklist
lists what must hold before and after the move. Nothing here creates a repository, rewrites history or deletes
anything.

## 1. Content to carry over

- [ ] `src/selfcorr/` (including `annotation/human/webtool_assets/`), `configs/`, `tests/`, `scripts/`, `docs/`,
      `constraints/`, `third_party/` (README only), `pyproject.toml`, `README.md`, `.gitignore`, `.env.example`,
      `.github/workflows/`.
- [ ] Scientific decision records: `docs/RESEARCH_DECISIONS.md` (D-001 … D-130 with change log) and the stage
      reports `docs/STAGE_0*_REPORT.md`. Keep them verbatim; they document why the code is as it is.
- [ ] Methodology and protocols: `ANNOTATION_METHODOLOGY.md`, `JUDGE_EVALUATION.md`, `HUMAN_ANNOTATION_GUIDE.md`,
      `INTERVENTION_RECORD_FORMAT.md`, `docs/rubrics/` (+ `configs/annotation/rubrics.yaml`, whose hashes must still
      verify).
- [ ] Upstream attribution and licence notes: `docs/UPSTREAM_CODE_AUDIT.md`, `docs/ANNOTATION_UPSTREAM_AUDIT.md`,
      `docs/DATASET_REGISTRY_AUDIT.md`, the pinned revisions in `configs/`. No third-party code is vendored, so no
      LICENSE/NOTICE files need to be copied; keep the audits that say so.

## 2. Content that must not move

- [ ] Downloaded data, model weights, tokenizer files, Hugging Face caches, activations, artifacts (`/artifacts/`,
      `/data/`, `/models/`, `*.safetensors`, `*.bin`, `*.parquet`, …). They are already git-ignored and must stay
      outside the new repository.
- [ ] Virtual environments (`.venv*`), `__pycache__`, `.pytest_cache`, temporary files (`*.tmp`), local `.env`.
- [ ] Agent or editor metadata, conversation logs, scratch paths. A Stage 0 scan found none tracked; re-run the
      scan in §4.
- [ ] Human annotation stores and participant files. They are research data with pseudonymous ids, belong in
      private storage (D-040), and are not source.

## 3. Reproducibility

- [ ] Python ≥ 3.11 (validated on 3.12.10). Install `pip install -e ".[test]" -c constraints/cpu-test.txt`, plus
      extras per stage (`data`, `verify`, `models`, `dedup`) with their constraints files.
- [ ] Optional tools: Node.js (only for the browser-logic tests; they skip without it). No other system
      dependency for the offline suite.
- [ ] Configs are found via `SELFCORR_CONFIG_DIR` or the checkout (`config.loader.find_config_dir`); no absolute
      paths in code, configs or docs (`tests/unit/test_repo_hygiene.py`).
- [ ] Pinned revisions (models, tokenizer, datasets, upstream code, external annotation resources) and recorded
      hashes travel with the configs.
- [ ] D-030 (project licence) is still OPEN. Decide it before publishing the new repository.

## 4. Verification in the new repository

- [ ] Secret and privacy scan: `pytest tests/unit/test_repo_hygiene.py tests/unit/test_repository_inventory.py` and
      `python scripts/repository_inventory.py --json` (exit 0 = no blocking finding).
- [ ] Regenerate `docs/REPOSITORY_INVENTORY.md` (`--write-markdown`) and compare file counts with the pre-migration
      inventory.
- [ ] `git grep -nIiE 'co-authored|generated with'` returns nothing. Commit messages carry the human author only
      (owner preference).
- [ ] Complete offline suite: `pytest` (network- and browser-marked tests are deselected by default). Optional:
      `pytest -m browser` (local Chrome/Edge, headless) and `pytest -m network` (bounded real samples). Record the counts and compare
      them with the last report (Stage 5C: see `docs/STAGE_05C_REPORT.md`).
- [ ] CI: `.github/workflows/` runs the offline suite. Confirm that it passes on the new remote; CI has no GPU and
      no network-marked tests.
- [ ] `python scripts/annotation_readiness.py` reports the same blockers as before the move.
- [ ] Rubric registry verifies (`verify_rubric`), so the documents were not altered in transit (the hash is
      line-ending independent).

## 5. Licences and attribution (audited 2026-11-30)

| Item | Licence / status | Obligation |
|---|---|---|
| This project | **D-030 OPEN**: no LICENSE file | Decide before the new repository is made public; until then it is all-rights-reserved by default. |
| Vendored third-party code | none (`third_party/README.md` only) | none; keep the audits that record this |
| Upstream designs referenced (ProcessBench, Tagged_Span_Annotation, ReasoningFlow code: no licence; PRM800K MIT; SPARE Apache-2.0; GenPRM MIT; ThinkPRM MIT; ppi_py MIT; previous Self-Correction-Steering repository) | recorded in `docs/UPSTREAM_CODE_AUDIT.md`, `docs/ANNOTATION_UPSTREAM_AUDIT.md`, `docs/PREVIOUS_REPOSITORY_AUDIT.md` | keep the citations and pinned revisions; reimplemented, never copied |
| External annotation data (PRM800K MIT; ProcessBench, ReasoningFlow Apache-2.0 data cards) | read locally, never committed | attribution/NOTICE only if data are ever redistributed (not planned) |
| Discovery and evaluation datasets | `docs/DATASET_REGISTRY_AUDIT.md` | data stay outside the repository (D-040) |
| Model and tokenizer pins (DeepSeek-R1-Distill-Llama-8B, Qwen3-32B, BGE-M3) | pins in `configs/models/`; licences in the dataset/upstream audits | weights never committed |
| Python dependencies (constraints files) | all permissive: MIT, BSD-2/3, Apache-2.0, ISC, PSF-2.0; tqdm MPL-2.0 AND MIT | none while dependencies are installed, not bundled |
| Optional tools | Node.js (tests only), Chrome/Edge (opt-in browser test), Label Studio (not installed, Apache-2.0) | none |

## 6. Findings from the Stage 5C verification scan (for the owner's decision; nothing removed)

- No credentials, personal absolute paths, agent configuration, automatic AI attribution, temporary artifacts,
  downloaded model/dataset files or files over 1 MB among the files Git would carry.
- **Personal names:** seven team members' full names appear as experiment-slot owners
  (`configs/experiments/slot_0*.yaml`, `tests/unit/test_experiments.py`). D-001 names two of them. This is
  legitimate project metadata; decide whether it belongs in a public repository.
- **Repository URLs:** the old remote `RastinAghighi/Self-Correction-Mechanisms` appears in clone instructions
  (`docs/DATASET_PROVISIONING_GUIDE.md`, `docs/RUNPOD_DEPLOYMENT_PLAN.md`); update them to the new remote. Mentions
  in stage reports and provenance notes (`Self-Correction-Steering @ 4e7238c`) are historical records and stay.
- Generic environment-variable paths (`%LOCALAPPDATA%`) in the Stage 1/2 reports are not personal and stay.

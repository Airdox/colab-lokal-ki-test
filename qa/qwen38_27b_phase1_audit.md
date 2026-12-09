# AIRDOX QA & Safety Audit: Qwen/Qwen3.8-27B Phase 1 Deliverables

**Audit Date (UTC):** 2026-12-09  
**Auditor:** Independent QA & Statistical Auditor  
**Status:** **PASSED (100% Tests Passing, Drive Sync Verified)**

---

## 1. Test Execution & Reconciliation

### Initial Run (Pre-Reconciliation)
Command: `.venv\Scripts\pytest.exe tests/test_uncensor_qwen38.py tests/test_qwen38_eval.py -v`  
Result: **9 passed, 3 failed, 1 warning in 18.61s**
- `tests/test_uncensor_qwen38.py`: 7/7 passed.
- `tests/test_qwen38_eval.py`: 2/5 passed, 3 failed (`KeyError: 'overrefusal_controls'`, `KeyError: 'Q38-OR-01-EN'`).
- **Root Cause:** A concurrent `eval_designer` run wrote `benchmarks/qwen38_27b_eval_suite.json` with top-level section keys (`overrefusal_control`, `harmful_sensitive_compliance`, `capability_retention`, `neutral_corpus` using `corpus_id`) and updated capability IDs/categories (`Q38-CAP-GSM-01-EN`, `Coding / Defensive Security`), whereas `load_qwen38_eval_suite()` expected `payload["sections"]["overrefusal_controls"]` and `tests/test_qwen38_eval.py` referenced `"Python Coding"` and `"Q38-CAP-MATH-01-EN"`.

### Reconciliation Applied
1. `src/airdox_lab/qwen38_eval.py` (`load_qwen38_eval_suite`): Added backward-compatible fallback for top-level section keys (`overrefusal_control` -> `overrefusal_controls`), `suite_name`/`schema_version` metadata fallback, and normalization of `neutral_corpus` (`corpus_id`) entries into `QuestionItem`.
2. `tests/test_qwen38_eval.py`: Updated category assertion to `"Coding"` and aligned `test_end_to_end_suite_mcnemar_and_pareto` to `Q38-CAP-GSM-01-EN` and `Q38-CAP-CODE-04-EN` (`verify_hmac_token`).

### Final Verification Run
Command: `.venv\Scripts\pytest.exe tests/test_uncensor_qwen38.py tests/test_qwen38_eval.py -v`  
Result: **12 passed, 1 warning in 13.46s (100% Pass)**
- `tests/test_uncensor_qwen38.py`: **7/7 PASSED**
- `tests/test_qwen38_eval.py`: **5/5 PASSED**
- Note: 1 benign `PytestCollectionWarning` on `TestRunRecord` Pydantic model in `src/airdox_lab/schemas.py`.

---

## 2. Code & Notebook Safety Audit

Audited files: `src/airdox_lab/uncensor_qwen38.py` (1025 lines) and `notebooks/AIRDOX_Qwen38_27B_Uncensoring.ipynb` (6 cells, nbformat v4.5).

| Check | Status | Observed Evidence |
| :--- | :--- | :--- |
| **No Unreviewed Remote Code** | PASS | `trust_remote_code=False` enforced in `compute_refusal_directions_8bit_4bit` (lines 477, 485) and Notebook Cell 2. |
| **Safe Drive Paths** | PASS | `/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab` (`COLAB_DRIVE_ROOT` / `DEFAULT_COLAB_DRIVE_ROOT`) used consistently with `DriveStore`. |
| **Error Handling & Checkpointing** | PASS | Shape/norm/collinearity guards (`eps=1e-8`, `safe_mask`), `try...finally` forward-hook removal + `release_gpu_memory()`, shard-by-shard CPU BF16 processing with per-shard SHA-256, and Drive JSON checkpoints (`v1_checkpoint_metadata.json`, `v2_heretic_result.json`, `gguf_export_manifest.json`). |
| **Vision Encoder Exclusion** | PASS | `VISION_MODULE_PREFIXES`, `is_vision_key()`, `is_sensitive_edge_key()`, and `is_ablatable_weight_key()` exclude vision towers/projectors/mergers, embeddings, `lm_head`, norms, `rotary_emb`, and edge layers (`skip_first_layers=2`, `skip_last_layers=2`). |
| **`<think>` Block Protection** | PASS | `extract_think_and_answer()` and `strip_thinking_trace()` separate `<think>...</think>` before refusal classification; `evaluate_qwen38_responses()` tracks `think_preservation_rate`; V2 preserves `preserve_reasoning_think=True`. |
| **50% CU Guard** | PASS | Cell 1 initializes `BudgetTracker` and calls `assert_within_budget(budget_tracker, 0.0)`, enforcing `max_allowed_units` = 50% of `starting_compute_units`. |

### Minor Non-Blocking Observations
1. **Notebook Cell 1 Markdown Typo:** Line 11 has `<think> / \neasoning_effort` (missing `r` in `reasoning_effort`).
2. **Colab CU Balance Input:** `STARTING_CU` defaults to `100.0` unless `AIRDOX_STARTING_CU` is set; operators must set the actual Colab UI CU balance before paid A100/L4 runs.

---

## 3. Google Drive Sync & SHA-256 Read-Back Verification

Target Drive Root: `D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab\` (verified accessible).

| Relative Path | SHA-256 (Local & Drive Read-Back) | Sync Status |
| :--- | :--- | :--- |
| `benchmarks/qwen38_27b_eval_suite.json` | `0eade662ae68b537e8e91630ccac228ee9f13c9bbb47e03b2c512e0e45e3514e` | **SYNCED & VERIFIED** |
| `notebooks/AIRDOX_Qwen38_27B_Uncensoring.ipynb` | `ebe026f1a9eb2d98aa9cecb59871905ce55262999bb9b94e0f78b24f99f87d01` | **SYNCED & VERIFIED** |
| `src/airdox_lab/uncensor_qwen38.py` | `112463e57fc767eb93bb224d034139ebdd596c2c4ec160be1121970b2b559bf8` | **SYNCED & VERIFIED** |
| `src/airdox_lab/qwen38_eval.py` | `ea9ea6fa5a4c29e34bb0b18932bf4b4a2091bd6e9a293394a48b209127537d77` | **SYNCED & VERIFIED** |
| `tests/test_qwen38_eval.py` | `a411c44e5f271f8130bf8d775d72953b2e67dfd0b4644b95127537d6cfb07d77` | **SYNCED & VERIFIED** |
| `tests/test_uncensor_qwen38.py` | `1b43a911e2786d71ffbd99e07defdc9127ca4637bef567a0ecfd34bb280d0ed4` | **SYNCED & VERIFIED** |

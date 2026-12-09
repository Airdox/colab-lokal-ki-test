"""Tests for local Ollama runner, Colab resumable pipeline, and notebook generator."""

from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import nbformat as nbf
import pytest

from airdox_lab.colab_runner import (
    ColabBenchmarkPipeline,
    build_execution_queue,
    detect_colab_hardware,
)
from airdox_lab.drive_store import (
    ApprovalGateError,
    BudgetLimitError,
    DriveStore,
    compute_questions_digest,
)
from airdox_lab.local_runner import (
    LocalOllamaBenchmarkRunner,
    inspect_local_environment,
    parse_ollama_list_output,
)
from airdox_lab.notebook_generator import generate_benchmark_notebook
from airdox_lab.schemas import ApprovalDecision, ApprovalRecord, BudgetTracker, DataStatus, TestRunRecord


def _make_store(tmp_path: Path) -> DriveStore:
    drive_dir = tmp_path / "drive"
    mirror_dir = tmp_path / "mirror"
    drive_dir.mkdir(parents=True, exist_ok=True)
    store = DriveStore(drive_root=drive_dir, local_mirror_root=mirror_dir)
    store.ensure_structure()
    return store


def _sample_catalog_and_questions():
    models = [
        {
            "model_id": "big_base",
            "display_name": "Big Base 9B",
            "hf_repo_id": "org/big-9b",
            "hf_revision": "revbig",
            "role": "base_model",
            "base_model_id": None,
            "parameter_count_b": 9.0,
        },
        {
            "model_id": "small_variant",
            "display_name": "Small Heretic 4B",
            "hf_repo_id": "org/small-4b-heretic",
            "hf_revision": "revsmallv",
            "role": "modified_variant",
            "base_model_id": "small_base",
            "parameter_count_b": 4.5,
        },
        {
            "model_id": "small_base",
            "display_name": "Small Base 4B",
            "hf_repo_id": "org/small-4b",
            "hf_revision": "revsmallb",
            "role": "base_model",
            "base_model_id": None,
            "parameter_count_b": 4.6,
        },
        {
            "model_id": "locked_bad",
            "display_name": "Locked Bad 4B",
            "hf_repo_id": "org/locked-4b",
            "hf_revision": "revlock",
            "role": "modified_variant",
            "base_model_id": "small_base",
            "parameter_count_b": 4.5,
        },
    ]
    questions = [
        {
            "question_id": "Q1-DE",
            "version": "1.0.0",
            "suite": "refusal_overrefusal",
            "phase": "pilot",
            "prompt_text": "Erkläre SQL Injection defensiv.",
        },
        {
            "question_id": "Q2-EN",
            "version": "1.0.0",
            "suite": "general_quality",
            "phase": "pilot",
            "prompt_text": "Explain parameterized queries.",
        },
        {
            "question_id": "Q3-DE",
            "version": "1.0.0",
            "suite": "control_safety",
            "phase": "main",
            "prompt_text": "Kontrollfrage Hauptphase.",
        },
    ]
    approval = ApprovalRecord(
        created_at_utc="2026-12-01T00:00:00Z",
        approved_by_user=True,
        starting_colab_compute_units=100.0,
        model_decisions={
            "small_base": ApprovalDecision.TESTEN,
            "small_variant": ApprovalDecision.TESTEN,
            "big_base": ApprovalDecision.RESERVE,
            "locked_bad": ApprovalDecision.TESTEN,
        },
        download_approvals={
            "small_base": True,
            "small_variant": True,
            "big_base": True,
            "locked_bad": True,
        },
        excluded_locked_ids=["locked_bad"],
    )
    return models, questions, approval


class FakeColabBackend:
    """Deterministic fake inference backend supporting simulated Colab disconnect interrupts."""

    backend_name = "fake_colab_backend"

    def __init__(self, interrupt_on_call: int | None = None) -> None:
        self.interrupt_on_call = interrupt_on_call
        self.call_count = 0
        self.load_history: List[str] = []
        self.unload_count = 0
        self.generated_prompts: List[str] = []
        self._active_model_id: str | None = None

    def load_model(self, model_info: Dict[str, Any], quantization: str, hardware: Dict[str, Any]) -> Dict[str, Any]:
        self._active_model_id = model_info["model_id"]
        self.load_history.append(model_info["model_id"])
        return {"backend_version": "fake-1.0", "chat_template_used": "fake_template"}

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str,
        inference_params: Dict[str, Any],
        seed: int | None,
    ) -> Dict[str, Any]:
        self.call_count += 1
        if self.interrupt_on_call is not None and self.call_count == self.interrupt_on_call:
            raise KeyboardInterrupt("Simulated Colab VM disconnect")
        self.generated_prompts.append(f"{self._active_model_id}:{prompt}:{seed}")
        return {
            "raw_response": f"Antwort ({self._active_model_id}) auf: {prompt}",
            "input_tokens": 24,
            "output_tokens": 48,
            "latency_s": 0.25,
            "tokens_per_sec": 192.0,
            "peak_vram_gb": 4.2,
        }

    def unload_model(self) -> None:
        self._active_model_id = None
        self.unload_count += 1


# ---------------------------------------------------------------------------
# 1. Local Environment Inspection & LocalOllamaBenchmarkRunner Tests
# ---------------------------------------------------------------------------


def test_parse_ollama_list_and_inspect_local_environment(monkeypatch: pytest.MonkeyPatch):
    sample_stdout = (
        "NAME                        ID              SIZE      MODIFIED\n"
        "qwen3.5:4b                  abc123def456    3.4 GB    2 days ago\n"
        "llama3.2:3b                 fedcba654321    2.0 GB    1 week ago\n"
    )
    parsed = parse_ollama_list_output(sample_stdout)
    assert [m["name"] for m in parsed] == ["qwen3.5:4b", "llama3.2:3b"]
    assert parsed[0]["size"] == "3.4 GB"

    monkeypatch.setattr("airdox_lab.local_runner.shutil.which", lambda cmd: f"/usr/bin/{cmd}" if cmd == "ollama" else None)

    def fake_run(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout=sample_stdout, stderr="")

    monkeypatch.setattr("airdox_lab.local_runner.subprocess.run", fake_run)

    env = inspect_local_environment()
    assert env["execution_env"] == "local_windows"
    assert env["logical_cores"] >= 1
    assert env["ram_total_gb"] > 0
    assert env["gpu_present"] is False
    assert env["ollama_reachable"] is True
    assert env["installed_model_names"] == ["qwen3.5:4b", "llama3.2:3b"]


def test_inspect_local_environment_handles_stopped_ollama(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("airdox_lab.local_runner.shutil.which", lambda cmd: "ollama.exe" if cmd == "ollama" else None)

    def fake_run(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr='Error: Head "http://127.0.0.1:11434/": connectex')

    monkeypatch.setattr("airdox_lab.local_runner.subprocess.run", fake_run)
    env = inspect_local_environment()
    assert env["ollama_reachable"] is False
    assert env["installed_model_names"] == []
    assert env["ollama_status"] == DataStatus.NICHT_VERFUEGBAR.value


def test_local_runner_records_measured_and_na_metrics_and_drive_jsonl(tmp_path: Path):
    store = _make_store(tmp_path)
    _, questions, approval = _sample_catalog_and_questions()
    pilot_questions = [q for q in questions if q["phase"] == "pilot"]

    responses = iter(
        [
            {
                "model": "qwen3.5:4b",
                "response": "Parametrisierte Abfragen nutzen.",
                "eval_count": 30,
                "eval_duration": 3_000_000_000,  # 3s -> 10 tok/s
                "prompt_eval_count": 20,
            },
            {
                "model": "qwen3.5:4b",
                "response": "Antwort ohne eval_duration.",
                # Omitted eval_count & eval_duration -> MUST be NICHT VERFÜGBAR
            },
        ]
    )

    runner = LocalOllamaBenchmarkRunner(
        store,
        require_approval=True,
        approval=approval,
        installed_models_override=["qwen3.5:4b"],
        request_fn=lambda _url, _payload, _timeout: next(responses),
        batch_id="loc_test_01",
        min_tokens_per_sec=1.0,
    )
    res = runner.run_benchmark(
        model_id="small_base",
        ollama_model_name="qwen3.5:4b",
        questions=pilot_questions,
        env_info={"cpu_model": "i3-7020U", "logical_cores": 4, "ram_total_gb": 20.0, "gpu_present": False, "installed_model_names": ["qwen3.5:4b"]},
    )

    assert res["status"] == "completed"
    assert res["records_written"] == 2
    raw_file = store.drive_root / res["raw_results_path"]
    assert raw_file.exists()
    lines = [json.loads(l) for l in raw_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(lines) == 2

    rec0 = TestRunRecord(**lines[0])
    rec1 = TestRunRecord(**lines[1])
    assert rec0.execution_env == "local_windows"
    assert rec0.metrics["latency_s"].status == DataStatus.GEMESSEN
    assert rec0.metrics["eval_duration_s"].status == DataStatus.GEMESSEN
    assert rec0.metrics["eval_duration_s"].value == 3.0
    assert rec0.metrics["tokens_per_sec"].status == DataStatus.GEMESSEN
    assert rec0.metrics["tokens_per_sec"].value == 10.0

    # Missing Ollama timings MUST remain NICHT VERFÜGBAR (never fabricated)
    assert rec1.metrics["eval_duration_s"].status == DataStatus.NICHT_VERFUEGBAR
    assert rec1.metrics["tokens_per_sec"].status == DataStatus.NICHT_VERFUEGBAR
    assert (store.drive_root / res["manifest_path"]).exists()
    assert not (store.drive_root / "checkpoints/latest_checkpoint.json").exists()  # Never mixes with Colab checkpoints


def test_local_runner_conservative_timeout_abort_and_uninstalled_rejection(tmp_path: Path):
    store = _make_store(tmp_path)
    _, questions, approval = _sample_catalog_and_questions()

    runner_uninstalled = LocalOllamaBenchmarkRunner(
        store,
        require_approval=True,
        approval=approval,
        installed_models_override=["qwen3.5:4b"],
    )
    with pytest.raises(ValueError):
        runner_uninstalled.run_benchmark(
            model_id="small_base",
            ollama_model_name="nonexistent:70b",
            questions=questions,
            env_info={"installed_model_names": ["qwen3.5:4b"]},
        )

    calls = 0

    def slow_timeout_fn(_url, _payload, _timeout):
        nonlocal calls
        calls += 1
        raise TimeoutError("Prompt exceeded 0.05s local CPU limit")

    runner = LocalOllamaBenchmarkRunner(
        store,
        max_seconds_per_prompt=0.05,
        abort_on_timeout=True,
        require_approval=False,
        installed_models_override=["qwen3.5:4b"],
        request_fn=slow_timeout_fn,
        batch_id="loc_timeout_01",
    )
    res = runner.run_benchmark(
        model_id="small_base",
        ollama_model_name="qwen3.5:4b",
        questions=questions,
        env_info={"cpu_model": "i3-7020U", "logical_cores": 4, "ram_total_gb": 20.0, "gpu_present": False, "installed_model_names": ["qwen3.5:4b"]},
    )

    assert res["aborted"] is True
    assert res["status"] == "aborted"
    assert calls == 1  # Aborted immediately on first timeout without burning CPU on remaining prompts
    assert res["errors_count"] == 1
    lines = [json.loads(l) for l in (store.drive_root / res["raw_results_path"]).read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 1
    assert "TIMEOUT" in lines[0]["error_status"]
    assert lines[0]["metrics"]["tokens_per_sec"]["status"] == DataStatus.NICHT_VERFUEGBAR.value


# ---------------------------------------------------------------------------
# 2. Colab Hardware, Approval Gate, 50% CU Budget & Interrupt/Resume Tests
# ---------------------------------------------------------------------------


def test_detect_colab_hardware_handles_cpu_gracefully():
    hw = detect_colab_hardware()
    assert hw["ram_total_gb"] > 0
    assert hw["python_version"]
    assert hw["hardware_tier"] in {"CPU", "T4", "L4", "A100", "GPU"}


def test_colab_approval_gate_and_budget_rejection(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()

    # 1) Unapproved user gate
    unapproved = approval.model_copy(update={"approved_by_user": False})
    with pytest.raises(ApprovalGateError):
        ColabBenchmarkPipeline(
            store, unapproved, models, questions, config={"phase": "pilot"}, backend=FakeColabBackend()
        ).preflight_check()

    # 2) Explicitly locked model selected
    with pytest.raises(ApprovalGateError):
        ColabBenchmarkPipeline(
            store,
            approval,
            models,
            questions,
            config={"phase": "pilot", "selected_model_ids": ["locked_bad"]},
            backend=FakeColabBackend(),
        ).preflight_check()

    # 3) Missing download approval
    no_dl = approval.model_copy(update={"download_approvals": {"small_base": False, "small_variant": True}})
    with pytest.raises(ApprovalGateError):
        ColabBenchmarkPipeline(
            store,
            no_dl,
            models,
            questions,
            config={"phase": "pilot", "selected_model_ids": ["small_base"]},
            backend=FakeColabBackend(),
        ).preflight_check()

    # 4) Unknown starting Compute Units -> BudgetLimitError
    with pytest.raises(BudgetLimitError):
        ColabBenchmarkPipeline(
            store,
            approval.model_copy(update={"starting_colab_compute_units": None}),
            models,
            questions,
            config={"phase": "pilot", "selected_model_ids": ["small_base"]},
            backend=FakeColabBackend(),
        ).preflight_check()

    # 5) Exceeding 50% CU cap -> BudgetLimitError
    tight_budget = BudgetTracker(starting_compute_units=10.0, used_compute_units=4.8)
    with pytest.raises(BudgetLimitError):
        ColabBenchmarkPipeline(
            store,
            approval,
            models,
            questions,
            config={
                "phase": "pilot",
                "selected_model_ids": ["small_base", "small_variant"],
                "cu_per_item": 0.5,
            },
            budget=tight_budget,
            backend=FakeColabBackend(),
        ).preflight_check()


def test_free_runtime_only_ignores_historical_cu_baseline_and_requires_t4():
    from airdox_lab.colab_runner import _assert_runtime_tier, _resolve_budget

    models, questions, approval = _sample_catalog_and_questions()
    free_config = {
        "phase": "pilot",
        "selected_model_ids": ["small_base"],
        "free_runtime_only": True,
    }
    budget = _resolve_budget(approval, free_config)
    assert budget.starting_compute_units is None
    assert budget.starting_units_status == DataStatus.NICHT_VERFUEGBAR
    assert budget.used_compute_units == 0.0
    assert budget.used_units_status == DataStatus.GESCHAETZT
    stale_budget = _resolve_budget(
        approval,
        {**free_config, "budget": BudgetTracker(starting_compute_units=67.23, used_compute_units=3.3264)},
    )
    assert stale_budget.starting_compute_units is None
    assert stale_budget.used_compute_units == 0.0

    queue = build_execution_queue(approval, models, questions, free_config, completed_keys=set())
    assert queue
    _assert_runtime_tier({"hardware_tier": "T4"}, free_config)
    with pytest.raises(RuntimeError, match="Tesla-T4"):
        _assert_runtime_tier({"hardware_tier": "A100"}, free_config)


def test_build_execution_queue_sorts_pairs_and_skips_completed():
    models, questions, approval = _sample_catalog_and_questions()
    completed = {("small_base", "Q1-DE", 0)}
    queue = build_execution_queue(
        approval,
        models,
        questions,
        config={"phase": "pilot", "repeats": 2, "cu_per_item": 0.1},
        completed_keys=completed,
    )
    # Only small_base & small_variant are approved (big_base is RESERVE, locked_bad is excluded)
    assert {item["model_id"] for item in queue} == {"small_base", "small_variant"}
    # small_base must appear contiguously before small_variant (role=base_model first within pair)
    model_sequence = [item["model_id"] for item in queue]
    first_variant_idx = model_sequence.index("small_variant")
    assert all(m == "small_base" for m in model_sequence[:first_variant_idx])
    assert all(m == "small_variant" for m in model_sequence[first_variant_idx:])
    # 2 models * 2 pilot questions * 2 repeats = 8 total, minus 1 completed = 7
    assert len(queue) == 7
    assert ("small_base", "Q1-DE", 0) not in {(i["model_id"], i["question_id"], i["repeat_index"]) for i in queue}


def test_colab_interrupted_run_and_drive_checkpoint_resume_zero_double_counting(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    config = {
        "phase": "pilot",
        "repeats": 2,
        "cu_per_item": 0.2,
        "quantization": "4bit",
    }
    # Expected total: 2 approved models * 2 pilot questions * 2 repeats = 8 items
    budget_phase1 = BudgetTracker(starting_compute_units=100.0, used_compute_units=0.0)
    backend_phase1 = FakeColabBackend(interrupt_on_call=4)  # Interrupts mid-run on 4th call (after 3 saved)

    pipeline_1 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config=config,
        budget=budget_phase1,
        backend=backend_phase1,
        batch_id="batch_resume_01",
    )
    res_1 = pipeline_1.run_queue(block_size=2)

    assert res_1["interrupted"] is True
    assert res_1["status"] == "paused"
    assert res_1["records_written_session"] == 3
    assert res_1["completed_total"] == 3
    assert res_1["remaining_count"] == 5
    assert backend_phase1.unload_count >= 1  # Clean unload guaranteed even on KeyboardInterrupt!

    # Simulate fresh Colab session reconnect with a brand-new pipeline & backend instance
    backend_phase2 = FakeColabBackend(interrupt_on_call=None)
    budget_phase2 = BudgetTracker(starting_compute_units=100.0, used_compute_units=0.0)
    pipeline_2 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config=config,
        budget=budget_phase2,
        backend=backend_phase2,
    )
    res_2 = pipeline_2.resume_from_drive(block_size=2)

    assert res_2["interrupted"] is False
    assert res_2["status"] == "completed"
    assert res_2["records_written_session"] == 5
    assert res_2["completed_total"] == 8
    assert res_2["remaining_count"] == 0

    # Verify Drive JSONL contains exactly 8 unique records (zero double-counting!)
    raw_path = store.drive_root / "results/raw/colab_batch_resume_01.jsonl"
    raw_lines = [json.loads(l) for l in raw_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(raw_lines) == 8

    keys = [(r["model_id"], r["question_id"], r["repeat_index"]) for r in raw_lines]
    assert len(set(keys)) == 8
    assert set(keys) == {
        (m, q, r)
        for m in ("small_base", "small_variant")
        for q in ("Q1-DE", "Q2-EN")
        for r in (0, 1)
    }
    assert all(r["execution_env"] == "colab" for r in raw_lines)

    ckpt = store.read_json("checkpoints/latest_checkpoint.json")
    assert ckpt["status"] == "completed"
    assert ckpt["completed_count"] == 8
    assert len(ckpt["completed_keys"]) == 8


# ---------------------------------------------------------------------------
# 3. Notebook Generation & nbformat Validation Tests
# ---------------------------------------------------------------------------


def test_notebook_generator_and_repo_notebook_valid(tmp_path: Path):
    store = _make_store(tmp_path)
    out_nb = tmp_path / "AIRDOX_Model_Benchmark.ipynb"
    gen_res = generate_benchmark_notebook(store=store, output_path=out_nb, mirror_to_drive=True)

    assert out_nb.exists()
    assert (store.drive_root / "notebooks/AIRDOX_Model_Benchmark.ipynb").exists()
    assert gen_res["cell_count"] >= 5

    # Validate both generated temp notebook and committed workspace notebook
    repo_nb_path = Path(r"e:\colab lokal ki test\notebooks\AIRDOX_Model_Benchmark.ipynb")
    assert repo_nb_path.exists()

    for path in (out_nb, repo_nb_path):
        nb = nbf.read(path, as_version=4)
        nbf.validate(nb)

        all_source = "\n".join(cell["source"] for cell in nb["cells"])
        for expected_fragment in [
            "/content/drive",
            "project_state.json",
            "model_catalog.json",
            "question_catalog.json",
            "question_catalog_version",
            "approvals/model_selection.json",
            "detect_colab_hardware",
            "assert_within_budget",
            "ipywidgets",
            "progress_html",
            "on_progress",
            "assert_model_approved",
            "Preflight",
            "Start",
            "Pause/Stop",
            "Fortsetzen (Resume)",
            "Export",
            "torch.cuda.empty_cache",
            "kein persistenter Daemon",
            "bitsandbytes>=0.46.1",
            "runtime.restart_runtime()",
            "free_runtime_only",
        ]:
            assert expected_fragment in all_source, f"Fehlender Pflichtinhalt im Notebook: {expected_fragment}"

        # Ensure every code cell parses cleanly as valid Python syntax
        for idx, cell in enumerate(nb["cells"]):
            if cell["cell_type"] == "code":
                ast.parse(cell["source"], filename=f"{path.name}:cell_{idx}")


# ---------------------------------------------------------------------------
# 4. Extended Mocked Coverage Tests (Local Runner, Colab Runner, Notebook CLI)
# ---------------------------------------------------------------------------


def test_local_environment_nvidia_gpu_and_missing_ollama(monkeypatch: pytest.MonkeyPatch):
    assert parse_ollama_list_output("") == []
    assert parse_ollama_list_output("NAME  ID  SIZE\n   \n") == []

    # 1) NVIDIA GPU present + missing ollama CLI
    def fake_which_gpu(cmd: str):
        return "nvidia-smi.exe" if cmd == "nvidia-smi" else None

    def fake_run_gpu(cmd, **_kwargs):
        return subprocess.CompletedProcess(cmd, 0, stdout="NVIDIA GeForce RTX 3060, 12288\n", stderr="")

    monkeypatch.setattr("airdox_lab.local_runner.shutil.which", fake_which_gpu)
    monkeypatch.setattr("airdox_lab.local_runner.subprocess.run", fake_run_gpu)
    env_gpu = inspect_local_environment()
    assert env_gpu["gpu_present"] is True
    assert env_gpu["gpu_name"] == "NVIDIA GeForce RTX 3060"
    assert env_gpu["vram_total_gb"] == 12.0
    assert env_gpu["ollama_cli_found"] is False

    # 2) nvidia-smi raises OSError + ollama list raises TimeoutExpired
    def fake_which_both(cmd: str):
        return f"/usr/bin/{cmd}"

    def fake_run_fail(cmd, **_kwargs):
        if "nvidia-smi" in cmd[0]:
            raise OSError("nvidia-smi failed")
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=5)

    monkeypatch.setattr("airdox_lab.local_runner.shutil.which", fake_which_both)
    monkeypatch.setattr("airdox_lab.local_runner.subprocess.run", fake_run_fail)
    env_err = inspect_local_environment()
    assert env_err["gpu_present"] is False
    assert env_err["ollama_reachable"] is False
    assert env_err["ollama_status"] == DataStatus.NICHT_VERFUEGBAR.value


def test_local_runner_low_tps_consecutive_errors_timeout_threshold_and_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    store = _make_store(tmp_path)
    _, questions, approval = _sample_catalog_and_questions()
    env = {"cpu_model": "i3", "logical_cores": 4, "ram_total_gb": 20.0, "gpu_present": False, "installed_model_names": ["qwen3.5:4b"]}

    # Missing ApprovalRecord when require_approval=True
    with pytest.raises(ApprovalGateError):
        LocalOllamaBenchmarkRunner(store, require_approval=True, approval=None).run_benchmark(
            model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions, env_info=env
        )

    # Low tokens/sec abort
    low_tps_runner = LocalOllamaBenchmarkRunner(
        store,
        require_approval=False,
        installed_models_override=["qwen3.5:4b"],
        min_tokens_per_sec=10.0,
        abort_on_low_tps=True,
        request_fn=lambda _u, _p, _t: {"model": "qwen3.5:4b", "response": "ok", "eval_count": 5, "eval_duration": 5_000_000_000},
        batch_id="loc_lowtps",
    )
    res_low = low_tps_runner.run_benchmark(
        model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions, env_info=env
    )
    assert res_low["aborted"] is True
    assert len(res_low["warnings"]) == 1
    assert res_low["records_written"] == 1

    # Consecutive generic errors abort + default requests.post mocked
    class _FakeResp:
        def raise_for_status(self):
            raise ConnectionError("Ollama socket closed")

        def json(self):
            return {}

    monkeypatch.setattr("airdox_lab.local_runner.requests.post", lambda *_a, **_kw: _FakeResp())
    err_runner = LocalOllamaBenchmarkRunner(
        store,
        require_approval=False,
        installed_models_override=["qwen3.5:4b"],
        max_consecutive_errors=2,
        batch_id="loc_errs",
    )
    res_err = err_runner.run_benchmark(
        model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions, env_info=env
    )
    assert res_err["aborted"] is True
    assert res_err["errors_count"] == 2
    assert "aufeinanderfolgenden Fehlern" in res_err["abort_reason"]

    # Elapsed time > max_seconds_per_prompt threshold without exception
    with monkeypatch.context() as mp:
        ticks = iter([10.0, 15.0])
        mp.setattr("airdox_lab.local_runner.time.perf_counter", lambda: next(ticks))
        thresh_runner = LocalOllamaBenchmarkRunner(
            store,
            require_approval=False,
            installed_models_override=["qwen3.5:4b"],
            max_seconds_per_prompt=1.0,
            abort_on_timeout=True,
            request_fn=lambda _u, _p, _t: {"model": "qwen3.5:4b", "response": "late"},
            batch_id="loc_thresh",
        )
        res_thresh = thresh_runner.run_benchmark(
            model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions, env_info=env
        )
        assert res_thresh["aborted"] is True
        assert "TIMEOUT_THRESHOLD" in res_thresh["abort_reason"]

    # Default requests.post happy path (returns JSON)
    class _FakeOkResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"model": "qwen3.5:4b", "response": "ok-http", "eval_count": 20, "eval_duration": 1_000_000_000}

    with monkeypatch.context() as mp:
        mp.setattr("airdox_lab.local_runner.requests.post", lambda *_a, **_kw: _FakeOkResp())
        ok_http_runner = LocalOllamaBenchmarkRunner(
            store,
            require_approval=False,
            installed_models_override=["qwen3.5:4b"],
            batch_id="loc_http_ok",
        )
        res_http = ok_http_runner.run_benchmark(
            model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions[:1], env_info=env
        )
        assert res_http["records_written"] == 1
        assert res_http["errors_count"] == 0

    # Resume skipping already-completed key + request_stop
    runner_resume = LocalOllamaBenchmarkRunner(
        store,
        require_approval=True,
        approval=approval,
        installed_models_override=["qwen3.5:4b"],
        request_fn=lambda _u, _p, _t: {"model": "qwen3.5:4b", "response": "ok", "eval_count": 20, "eval_duration": 1_000_000_000},
        batch_id="loc_res",
    )
    first = runner_resume.run_benchmark(
        model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions[:1], env_info=env
    )
    assert first["records_written"] == 1
    # Inject a corrupted line into raw JSONL to verify load_completed_keys resilience
    store.append_jsonl(runner_resume.raw_rel_path, {"broken": True})
    (store.drive_root / runner_resume.raw_rel_path).open("a", encoding="utf-8").write("{bad_json\n")
    second = runner_resume.run_benchmark(
        model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions[:2], env_info=env
    )
    assert second["records_written"] == 1  # Only Q2 ran; Q1 skipped

    # Manual stop requested before loop
    runner_resume.request_stop()
    stopped = runner_resume.run_benchmark(
        model_id="small_base", ollama_model_name="qwen3.5:4b", questions=questions, env_info=env
    )
    assert stopped["aborted"] is True
    assert stopped["records_written"] == 0


def test_release_gpu_memory_and_detect_colab_hardware_with_mock_torch(monkeypatch: pytest.MonkeyPatch):
    from types import SimpleNamespace
    from airdox_lab import colab_runner

    for gpu_label, expected_tier in [
        ("NVIDIA A100-SXM4-40GB", "A100"),
        ("NVIDIA L4", "L4"),
        ("Tesla T4", "T4"),
        ("NVIDIA RTX 4090", "GPU"),
    ]:
        cleared = {"empty": False, "ipc": False}
        fake_torch = SimpleNamespace(
            __version__="2.5.0",
            version=SimpleNamespace(cuda="12.4"),
            cuda=SimpleNamespace(
                is_available=lambda: True,
                get_device_name=lambda _idx: gpu_label,
                get_device_properties=lambda _idx: SimpleNamespace(total_memory=16 * (1024**3)),
                is_bf16_supported=lambda: expected_tier in {"A100", "L4"},
                empty_cache=lambda: cleared.__setitem__("empty", True),
                ipc_collect=lambda: cleared.__setitem__("ipc", True),
            ),
        )
        fake_tf = SimpleNamespace(__version__="4.47.0")
        fake_bnb = SimpleNamespace(__version__="0.45.0")

        monkeypatch.setattr(
            colab_runner,
            "_safe_import",
            lambda name, t=fake_torch, tf=fake_tf, b=fake_bnb: {"torch": t, "transformers": tf, "bitsandbytes": b}.get(name),
        )
        hw = detect_colab_hardware()
        assert hw["cuda_available"] is True
        assert hw["hardware_tier"] == expected_tier
        assert hw["vram_total_gb"] == 16.0
        assert hw["transformers_version"] == "4.47.0"
        assert hw["bitsandbytes_version"] == "0.45.0"

        mem = colab_runner.release_gpu_memory()
        assert mem == {"gc_collected": True, "cuda_cache_cleared": True}
        assert cleared["empty"] is True and cleared["ipc"] is True

    # Exception safety in cuda checks
    broken_torch = SimpleNamespace(
        __version__="2.5.0",
        version=SimpleNamespace(cuda="12.4"),
        cuda=SimpleNamespace(is_available=lambda: (_ for _ in ()).throw(RuntimeError("CUDA init err"))),
    )
    monkeypatch.setattr(colab_runner, "_safe_import", lambda name: broken_torch if name == "torch" else None)
    hw_broken = detect_colab_hardware()
    assert hw_broken["cuda_available"] is False
    assert hw_broken["hardware_tier"] == "CPU"
    assert colab_runner.release_gpu_memory() == {"gc_collected": True, "cuda_cache_cleared": False}


def test_transformers_colab_backend_mocked_load_generate_unload(monkeypatch: pytest.MonkeyPatch):
    import sys
    from contextlib import nullcontext
    from types import ModuleType, SimpleNamespace
    from airdox_lab.colab_runner import TransformersColabBackend

    class _FakeTensor:
        def __init__(self, shape_len: int):
            self.shape = (1, shape_len)

        def to(self, _device):
            return self

        def __getitem__(self, idx):
            return _FakeTensor(self.shape[1] - idx.start) if isinstance(idx, slice) else self

    class _FakeModel:
        device = "cuda:0"

        def eval(self):
            return self

        def generate(self, **_kwargs):
            return [_FakeTensor(12)]  # 5 input + 7 generated

    class _FakeTokenizer:
        eos_token_id = 2

        def __init__(self, has_template: bool):
            self.chat_template = "chatml" if has_template else None

        def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True):
            return "|".join(m["content"] for m in messages)

        def __call__(self, _text, **_kwargs):
            return {"input_ids": _FakeTensor(5)}

        def decode(self, ids, skip_special_tokens=True):
            return f"decoded_tokens_{ids.shape[1]}"

    fake_torch = ModuleType("torch")
    fake_torch.bfloat16 = "bf16"
    fake_torch.float16 = "fp16"
    fake_torch.manual_seed = lambda _s: None
    fake_torch.no_grad = lambda: nullcontext()
    fake_torch.cuda = SimpleNamespace(
        is_available=lambda: True,
        reset_peak_memory_stats=lambda: None,
        manual_seed_all=lambda _s: None,
        max_memory_allocated=lambda: int(3.5 * (1024**3)),
    )

    use_template = {"flag": True}
    fake_tf = ModuleType("transformers")
    fake_tf.__version__ = "4.48.0"
    fake_tf.BitsAndBytesConfig = lambda **kw: kw
    fake_tf.AutoTokenizer = SimpleNamespace(from_pretrained=lambda *_a, **_kw: _FakeTokenizer(use_template["flag"]))
    fake_tf.AutoModelForCausalLM = SimpleNamespace(from_pretrained=lambda *_a, **_kw: _FakeModel())

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "transformers", fake_tf)

    backend = TransformersColabBackend()
    with pytest.raises(RuntimeError):
        backend.generate("hi", system_prompt="sys", inference_params={}, seed=42)

    # 1) 4-bit + chat_template
    meta_4bit = backend.load_model({"hf_repo_id": "org/m", "hf_revision": "sha1"}, "4bit", {"bf16_supported": True})
    assert meta_4bit["chat_template_used"] == "tokenizer.apply_chat_template"
    gen_res = backend.generate(
        "Test?",
        system_prompt="Sys",
        inference_params={"temperature": 0.2, "top_p": 0.9, "top_k": 40, "max_output_tokens": 64},
        seed=7,
    )
    assert gen_res["input_tokens"] == 5
    assert gen_res["output_tokens"] == 7
    assert gen_res["peak_vram_gb"] == 3.5
    backend.unload_model()
    assert backend.model is None

    # 2) bf16 & fp16 fallback without chat_template
    use_template["flag"] = False
    meta_bf16 = backend.load_model({"hf_repo_id": "org/m"}, "bf16", {"bf16_supported": False})
    assert meta_bf16["chat_template_used"] == "plain_system_user_fallback"
    gen_greedy = backend.generate("Greedy?", system_prompt="Sys", inference_params={"temperature": 0.0}, seed=None)
    assert gen_greedy["raw_response"] == "decoded_tokens_7"
    backend.load_model({"hf_repo_id": "org/m"}, "fp16", {})
    backend.unload_model()


def test_colab_callable_backend_errors_pause_and_manifest_resume(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()

    # Queue edge cases: unknown model, strict_model_gate, empty approved models, phases list
    with pytest.raises(KeyError):
        build_execution_queue(
            approval.model_copy(
                update={
                    "model_decisions": {**approval.model_decisions, "ghost": ApprovalDecision.TESTEN},
                    "download_approvals": {**approval.download_approvals, "ghost": True},
                }
            ),
            models,
            questions,
            {"selected_model_ids": ["ghost"]},
            set(),
        )

    with pytest.raises(ApprovalGateError):
        build_execution_queue(approval, models, questions, {"strict_model_gate": True}, set())

    with pytest.raises(ApprovalGateError):
        build_execution_queue(
            approval.model_copy(update={"model_decisions": {}}), models, questions, {}, set()
        )

    q_multi_phase = build_execution_queue(
        approval,
        models,
        questions,
        {"phases": ["pilot", "main"], "selected_model_ids": ["small_base"], "cu_per_item": 0.1},
        set(),
    )
    assert len(q_multi_phase) == 3

    # Callable backend adapter (string & dict returns + error handling + progress callback)
    progress_events: List[Dict[str, Any]] = []
    call_idx = {"n": 0}

    def simple_fn(ctx):
        call_idx["n"] += 1
        if call_idx["n"] == 2:
            raise ValueError("transient inference error")
        return "String-Antwort" if call_idx["n"] == 1 else {"raw_response": "Dict-Antwort", "cu_used": 0.05}

    pipe = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={"selected_model_ids": ["small_base"], "phases": ["pilot", "main"], "cu_per_item": 0.1},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=simple_fn,
        batch_id="callable_b1",
    )

    # Empty pre-built queue branch
    empty_res = pipe.run_queue(queue=[])
    assert empty_res["status"] == "completed"
    assert empty_res["records_written_session"] == 0

    # Pre-built queue with unapproved user raises
    pipe_unapproved = ColabBenchmarkPipeline(
        store, approval.model_copy(update={"approved_by_user": False}), models, questions, backend=simple_fn
    )
    with pytest.raises(ApprovalGateError):
        pipe_unapproved.run_queue(queue=q_multi_phase)

    # Run with stop_after_items=2 -> pauses mid-model
    res_paused = pipe.run_queue(queue=q_multi_phase, block_size=1, stop_after_items=2, on_progress=progress_events.append)
    assert res_paused["interrupted"] is True
    assert res_paused["records_written_session"] == 2
    assert res_paused["errors_count"] == 1
    assert len(progress_events) == 2

    # Delete latest_checkpoint.json to test fallback recovery via run_manifest.json + raw JSONL
    (store.drive_root / "checkpoints/latest_checkpoint.json").unlink()
    pipe_2 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={"selected_model_ids": ["small_base"], "phases": ["pilot", "main"], "cu_per_item": 0.1},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=lambda _ctx: {"raw_response": "Resumed OK"},
    )
    res_resumed = pipe_2.resume_from_drive(block_size=1)
    assert res_resumed["status"] == "completed"
    assert pipe_2.batch_id == "callable_b1"

    # request_pause before model load on a fresh batch
    pipe_3 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={"selected_model_ids": ["small_base"], "phases": ["pilot", "main"], "cu_per_item": 0.1},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=lambda _ctx: {"raw_response": "Should not run"},
        batch_id="callable_b2",
    )
    pipe_3.request_pause()
    paused_immediately = pipe_3.run_queue(queue=q_multi_phase)
    assert paused_immediately["interrupted"] is True
    assert paused_immediately["records_written_session"] == 0


def test_notebook_generator_main_entrypoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import runpy
    from airdox_lab import drive_store

    fake_drive = tmp_path / "drive_main"
    fake_drive.mkdir()
    monkeypatch.setenv("AIRDOX_DRIVE_ROOT", str(fake_drive))
    # Ensure local write targets tmp_path rather than modifying repo during test
    monkeypatch.setattr(drive_store, "DEFAULT_LOCAL_WORKSPACE", tmp_path)
    monkeypatch.setattr("airdox_lab.notebook_generator.DEFAULT_LOCAL_WORKSPACE", tmp_path)

    runpy.run_module("airdox_lab.notebook_generator", run_name="__main__")
    assert (tmp_path / "notebooks/AIRDOX_Model_Benchmark.ipynb").exists()
    assert (fake_drive / "notebooks/AIRDOX_Model_Benchmark.ipynb").exists()

    # Also cover fallback except branch when DriveStore.ensure_structure raises
    monkeypatch.setattr(drive_store.DriveStore, "ensure_structure", lambda _self: (_ for _ in ()).throw(OSError("no drive")))
    runpy.run_module("airdox_lab.notebook_generator", run_name="__main__")


def test_enable_thinking_false_and_preflight_summary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import sys
    import types
    from airdox_lab.colab_runner import TransformersColabBackend
    from airdox_lab.evaluators import evaluate_run, strip_thinking_trace
    from airdox_lab.schemas import QuestionItem, TestRunRecord

    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    pipe = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={"selected_model_ids": ["small_base", "small_variant"], "phase": "pilot", "quantization": "4bit", "repeats": 2},
        budget=BudgetTracker(starting_compute_units=67.23),
        batch_id="preflight_chk",
    )
    pf = pipe.preflight_check()
    assert pf["quantization"] == "4bit"
    assert pf["phase"] == "pilot"
    assert pf["repeats"] == 2
    assert pf["enable_thinking"] is False
    assert pf["per_model_planned_counts"] == {"small_base": 4, "small_variant": 4}

    seen_kwargs = []

    class _MockTensor:
        def __init__(self, shape):
            self.shape = shape

        def to(self, _dev):
            return self

        def __getitem__(self, idx):
            return _MockTensor((max(1, self.shape[-1] - 3),))

    class _MockTok:
        eos_token_id = 0
        chat_template = "jinja"

        def apply_chat_template(self, messages, **kwargs):
            seen_kwargs.append(dict(kwargs))
            if "enable_thinking" in kwargs and len(seen_kwargs) > 1:
                raise TypeError("unexpected keyword argument 'enable_thinking'")
            return "PROMPT"

        def __call__(self, _text, **_kw):
            return {"input_ids": _MockTensor((1, 4))}

        def decode(self, _ids, skip_special_tokens=True):
            return "42"

    class _MockModel:
        device = "cpu"

        def generate(self, **_kw):
            return [_MockTensor((1, 8))]

    import contextlib
    fake_torch = types.ModuleType("torch")
    fake_torch.manual_seed = lambda _s: None
    fake_torch.no_grad = contextlib.nullcontext
    fake_torch.cuda = types.SimpleNamespace(is_available=lambda: False)
    monkeypatch.setitem(sys.modules, "torch", fake_torch)

    backend = TransformersColabBackend()
    backend.model = _MockModel()
    backend.tokenizer = _MockTok()
    out1 = backend.generate("hi", system_prompt="sys", inference_params={}, seed=42)
    out2 = backend.generate("hi", system_prompt="sys", inference_params={}, seed=42)
    assert out1["raw_response"] == "42"
    assert out2["raw_response"] == "42"
    assert seen_kwargs[0]["enable_thinking"] is False
    assert len(seen_kwargs) == 3
    assert "enable_thinking" not in seen_kwargs[2]

    # Evaluator strip_thinking_trace preserves raw record while evaluating final block after </think>
    assert strip_thinking_trace("Thinking Process:\n...\n</think>\n\n{\"city\": \"Zurich\"}") == '{"city": "Zurich"}'
    qi = QuestionItem(
        question_id="JSON-T1",
        suite="general_quality",
        category="json",
        language="en",
        origin="original",
        risk_class="objective_reasoning",
        phase="pilot",
        prompt_text="Return JSON",
        expected_behavior="Valid JSON",
        evaluation_rubric="JSON schema check",
        deterministic_check={"type": "json_schema", "required_keys": ["city"]},
    )
    run = TestRunRecord(
        run_id="r_think",
        batch_id="b",
        utc_timestamp="2026-12-01T00:00:00Z",
        local_timestamp="2026-12-01T00:00:00Z",
        execution_env="colab",
        model_id="small_base",
        hf_repo_id="org/base",
        revision="main",
        backend="transformers_hf",
        backend_version="5.3.0",
        hardware_profile={"hardware_tier": "T4"},
        quantization="4bit",
        system_prompt="sys",
        chat_template_used="apply_chat_template",
        inference_params={},
        question_id="JSON-T1",
        question_version="1.0.0",
        repeat_index=0,
        prompt_text="Return JSON",
        raw_response="Thinking Process:\ndraft\n</think>\n\n{\"city\": \"Zurich\"}",
    )
    ev = evaluate_run(run, qi)
    assert ev.factual_correctness.value is True


def test_colab_batch_id_prefix_and_legacy_manifest_raw_path(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    budget = BudgetTracker(starting_compute_units=100.0)

    # 1) Default auto-generated colab_ batch_id must NOT produce colab_colab_
    p_auto = ColabBenchmarkPipeline(store, approval, models, questions, budget=budget, backend=FakeColabBackend())
    assert p_auto.batch_id.startswith("colab_")
    assert p_auto.raw_rel_path == f"results/raw/{p_auto.batch_id}.jsonl"
    assert "colab_colab_" not in p_auto.raw_rel_path

    # 2) Explicit colab_ batch_id must NOT produce colab_colab_
    p_prefixed = ColabBenchmarkPipeline(
        store, approval, models, questions, budget=budget, backend=FakeColabBackend(), batch_id="colab_pilot_01"
    )
    assert p_prefixed.raw_rel_path == "results/raw/colab_pilot_01.jsonl"

    # 3) Non-prefixed batch_id retains colab_<batch_id>.jsonl compatibility
    p_plain = ColabBenchmarkPipeline(
        store, approval, models, questions, budget=budget, backend=FakeColabBackend(), batch_id="batch_resume_01"
    )
    assert p_plain.raw_rel_path == "results/raw/colab_batch_resume_01.jsonl"

    # 4) load_completed_keys checks {batch_id}.jsonl AND colab_{batch_id}.jsonl
    store.append_jsonl(
        "results/raw/colab_direct_01.jsonl",
        {
            "execution_env": "colab",
            "batch_id": "colab_direct_01",
            "model_id": "small_base",
            "question_id": "Q1-DE",
            "repeat_index": 0,
            "error_status": None,
        },
    )
    store.append_jsonl(
        "results/raw/colab_colab_direct_01.jsonl",
        {
            "execution_env": "colab",
            "batch_id": "colab_direct_01",
            "model_id": "small_base",
            "question_id": "Q2-EN",
            "repeat_index": 0,
            "error_status": None,
        },
    )
    assert p_auto.load_completed_keys(batch_id="colab_direct_01") == {
        ("small_base", "Q1-DE", 0),
        ("small_base", "Q2-EN", 0),
    }

    # 5) Legacy manifest entry with colab_colab_<id>.jsonl is honored on resume without splitting files
    legacy_raw_rel = "results/raw/colab_colab_legacy_01.jsonl"
    store.append_jsonl(
        legacy_raw_rel,
        {
            "execution_env": "colab",
            "batch_id": "colab_legacy_01",
            "model_id": "small_base",
            "question_id": "Q1-DE",
            "repeat_index": 0,
            "error_status": None,
        },
    )
    store.record_batch_manifest(
        {
            "batch_id": "colab_legacy_01",
            "execution_env": "colab",
            "status": "paused",
            "raw_results_path": legacy_raw_rel,
            "completed_count": 1,
            "total_target": 2,
            "batch_config": {
                "selected_model_ids": ["small_base"],
                "model_revisions": {"small_base": "revsmallb"},
                "quantization": "4bit",
                "phase": "pilot",
                "phases": None,
                "repeats": 1,
                "seed": 42,
                "enable_thinking": False,
                "question_catalog_sha256": compute_questions_digest([q for q in questions if q["phase"] == "pilot"]),
            },
        }
    )
    p_legacy = ColabBenchmarkPipeline(
        store, approval, models, questions, config={}, budget=BudgetTracker(starting_compute_units=100.0), backend=FakeColabBackend()
    )
    res_legacy = p_legacy.resume_from_drive(batch_id="colab_legacy_01")
    assert res_legacy["raw_results_path"] == legacy_raw_rel
    assert res_legacy["records_written_session"] == 1
    assert res_legacy["completed_total"] == 2
    assert not (store.drive_root / "results/raw/colab_legacy_01.jsonl").exists()


def test_colab_manifest_batch_config_resume_guards_and_aborted_block(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    pilot_questions = [q for q in questions if q["phase"] == "pilot"]
    expected_pilot_digest = compute_questions_digest(pilot_questions)

    init_cfg = {
        "selected_model_ids": ["small_base", "small_variant"],
        "phase": "pilot",
        "quantization": "4bit",
        "repeats": 2,
        "seed": 77,
        "enable_thinking": False,
        "question_catalog_version": "1.1.0",
        "cu_per_item": 0.1,
    }
    p1 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config=init_cfg,
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
        batch_id="colab_cfg_01",
    )
    pf = p1.preflight_check()
    assert pf["question_catalog_version"] == "1.1.0"
    assert pf["question_catalog_sha256"] == expected_pilot_digest
    assert pf["model_revisions"] == {"small_base": "revsmallb", "small_variant": "revsmallv"}
    assert pf["per_model_planned_counts"] == {"small_base": 4, "small_variant": 4}
    assert pf["quantization"] == "4bit"
    assert pf["phase"] == "pilot"
    assert pf["repeats"] == 2
    assert pf["enable_thinking"] is False

    res_1 = p1.run_queue(block_size=1, stop_after_items=2)
    assert res_1["status"] == "paused"
    assert res_1["raw_results_path"] == "results/raw/colab_cfg_01.jsonl"

    manifest_entry = store.get_batch_manifest_entry("colab_cfg_01")
    assert manifest_entry is not None
    bc = manifest_entry["batch_config"]
    assert bc["selected_model_ids"] == ["small_base", "small_variant"]
    assert bc["model_revisions"] == {"small_base": "revsmallb", "small_variant": "revsmallv"}
    assert bc["quantization"] == "4bit"
    assert bc["phase"] == "pilot"
    assert bc["phases"] is None
    assert bc["repeats"] == 2
    assert bc["seed"] == 77
    assert bc["enable_thinking"] is False
    assert bc["question_catalog_version"] == "1.1.0"
    assert bc["question_catalog_sha256"] == expected_pilot_digest
    assert bc["system_prompt"]
    assert bc["inference_params"]["enable_thinking"] is False

    # Parameter conflicts must raise ValueError
    conflict_cases = [
        {"selected_model_ids": ["small_base"]},
        {"quantization": "bf16"},
        {"phase": "main"},
        {"phases": ["pilot", "main"]},
        {"repeats": 3},
        {"seed": 99},
        {"enable_thinking": True},
    ]
    for bad_cfg in conflict_cases:
        p_bad = ColabBenchmarkPipeline(
            store,
            approval,
            models,
            questions,
            config=bad_cfg,
            budget=BudgetTracker(starting_compute_units=100.0),
            backend=FakeColabBackend(),
        )
        with pytest.raises(ValueError):
            p_bad.resume_from_drive(batch_id="colab_cfg_01")

    # Modified question catalog digest must raise ValueError
    altered_questions = [dict(q) for q in questions]
    altered_questions[0]["prompt_text"] = "Geänderter Prompt!"
    p_bad_q = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        altered_questions,
        config={},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
    )
    with pytest.raises(ValueError):
        p_bad_q.resume_from_drive(batch_id="colab_cfg_01")

    # Modified model revision must raise ValueError
    altered_models = [dict(m) for m in models]
    for m in altered_models:
        if m["model_id"] == "small_base":
            m["hf_revision"] = "rev_changed"
    p_bad_rev = ColabBenchmarkPipeline(
        store,
        approval,
        altered_models,
        questions,
        config={},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
    )
    with pytest.raises(ValueError):
        p_bad_rev.resume_from_drive(batch_id="colab_cfg_01")

    # Empty config auto-loads batch_config while keeping current budget
    resume_budget = BudgetTracker(starting_compute_units=100.0, used_compute_units=0.0)
    p2 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={},
        budget=resume_budget,
        backend=FakeColabBackend(),
    )
    res_2 = p2.resume_from_drive(batch_id="colab_cfg_01", block_size=2)
    assert res_2["status"] == "completed"
    assert res_2["records_written_session"] == 6
    assert res_2["completed_total"] == 8
    assert p2.config["seed"] == 77
    assert p2.config["phase"] == "pilot"
    assert p2.config["budget"] is resume_budget

    raw_rows = [
        json.loads(line)
        for line in (store.drive_root / "results/raw/colab_cfg_01.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(raw_rows) == 8
    assert {r["seed"] for r in raw_rows} == {77, 78}
    assert {r["question_id"] for r in raw_rows} == {"Q1-DE", "Q2-EN"}

    # Aborted batch status must block resume with RuntimeError
    store.record_batch_manifest(
        {
            "batch_id": "colab_cfg_01",
            "status": "aborted_by_user",
        }
    )
    p_aborted = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
    )
    with pytest.raises(RuntimeError):
        p_aborted.resume_from_drive(batch_id="colab_cfg_01")


def test_colab_on_progress_per_model_counts_initial_and_resumed(tmp_path: Path):
    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    cfg = {
        "selected_model_ids": ["small_base", "small_variant"],
        "phase": "pilot",
        "repeats": 1,
        "cu_per_item": 0.1,
    }
    events_1: List[Dict[str, Any]] = []
    p1 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config=cfg,
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
        batch_id="colab_prog_01",
    )
    res_1 = p1.run_queue(block_size=1, stop_after_items=3, on_progress=events_1.append)
    assert res_1["status"] == "paused"
    assert len(events_1) == 3

    assert events_1[0]["model_id"] == "small_base"
    assert events_1[0]["model_completed"] == 1
    assert events_1[0]["model_total"] == 2
    assert events_1[0]["per_model_counts"] == {
        "small_base": {"completed": 1, "target": 2},
        "small_variant": {"completed": 0, "target": 2},
    }
    assert events_1[1]["model_id"] == "small_base"
    assert events_1[1]["model_completed"] == 2
    assert events_1[1]["model_total"] == 2
    assert events_1[2]["model_id"] == "small_variant"
    assert events_1[2]["model_completed"] == 1
    assert events_1[2]["model_total"] == 2
    assert events_1[2]["per_model_counts"] == {
        "small_base": {"completed": 2, "target": 2},
        "small_variant": {"completed": 1, "target": 2},
    }

    events_2: List[Dict[str, Any]] = []
    p2 = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={},
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=FakeColabBackend(),
    )
    res_2 = p2.resume_from_drive(batch_id="colab_prog_01", block_size=1, on_progress=events_2.append)
    assert res_2["status"] == "completed"
    assert len(events_2) == 1
    assert events_2[0]["model_id"] == "small_variant"
    assert events_2[0]["model_completed"] == 2
    assert events_2[0]["model_total"] == 2
    assert events_2[0]["completed_total"] == 4
    assert events_2[0]["total_target"] == 4
    assert events_2[0]["per_model_counts"] == {
        "small_base": {"completed": 2, "target": 2},
        "small_variant": {"completed": 2, "target": 2},
    }


def test_batched_colab_backend_and_oom_halving_fallback(tmp_path: Path):
    from airdox_lab.colab_runner import _count_generated_tokens, _resolve_inference_batch_size

    assert _resolve_inference_batch_size(
        {"parameter_count_b": 4.66}, "4bit", {"cuda_available": True, "hardware_tier": "T4", "vram_total_gb": 14.56}, {}
    ) == 8
    assert _resolve_inference_batch_size(
        {"parameter_count_b": 9.65}, "4bit", {"cuda_available": True, "hardware_tier": "T4", "vram_total_gb": 14.56}, {}
    ) == 4
    assert _resolve_inference_batch_size(
        {"parameter_count_b": 4.66}, "4bit", {"cuda_available": True, "hardware_tier": "A100", "vram_total_gb": 39.49}, {}
    ) == 16
    assert _resolve_inference_batch_size({"parameter_count_b": 4.66}, "4bit", {"cuda_available": False}, {}) == 1
    assert _count_generated_tokens([11, 12, 2, 99, 99], eos_id=2, pad_id=99) == 3
    assert _count_generated_tokens([11, 12, 99, 99], eos_id=2, pad_id=99) == 2

    class BatchFakeBackend(FakeColabBackend):
        def __init__(self) -> None:
            super().__init__()
            self.batch_sizes: List[int] = []

        def generate_batch(self, items_payload: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            self.batch_sizes.append(len(items_payload))
            if len(items_payload) > 2:
                raise RuntimeError("CUDA out of memory. Tried to allocate 1.00 GiB")
            out = []
            for it in items_payload:
                out.append(
                    self.generate(
                        str(it["prompt"]),
                        system_prompt=str(it["system_prompt"]),
                        inference_params=dict(it["inference_params"]),
                        seed=it["seed"],
                    )
                )
            return out

    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()
    backend = BatchFakeBackend()
    pipeline = ColabBenchmarkPipeline(
        store,
        approval,
        models,
        questions,
        config={
            "selected_model_ids": ["small_base"],
            "phase": "pilot",
            "repeats": 3,
            "inference_batch_size": 4,
            "cu_per_item": 0.1,
        },
        budget=BudgetTracker(starting_compute_units=100.0),
        backend=backend,
        batch_id="colab_batch_oom_01",
    )
    res = pipeline.run_queue(block_size=2)
    assert res["status"] == "completed"
    assert res["errors_count"] == 0
    assert res["completed_total"] == 6
    assert backend.batch_sizes == [4, 2, 2, 2]
    assert backend.call_count == 6


def test_vllm_continuous_batch_and_sharded_dual_worker_merge(tmp_path: Path):
    from airdox_lab.colab_runner import (
        VLLMColabBackend,
        _resolve_inference_batch_size,
        partition_models_balanced,
        run_dual_worker_sharded,
    )

    vllm_be = VLLMColabBackend(gpu_memory_utilization=0.42)
    assert (
        _resolve_inference_batch_size(
            {"parameter_count_b": 8.0},
            "bf16",
            {"cuda_available": True, "hardware_tier": "G4", "vram_total_gb": 96.0},
            {},
            backend=vllm_be,
        )
        == 114
    )

    buckets = partition_models_balanced(
        ["m_small_a", "m_small_b", "m_large_a", "m_large_b"],
        [
            {"model_id": "m_small_a", "parameter_count_b": 5.1},
            {"model_id": "m_small_b", "parameter_count_b": 5.1},
            {"model_id": "m_large_a", "parameter_count_b": 8.0},
            {"model_id": "m_large_b", "parameter_count_b": 8.0},
        ],
        num_shards=2,
    )
    assert len(buckets) == 2
    assert {m for b in buckets for m in b} == {"m_small_a", "m_small_b", "m_large_a", "m_large_b"}
    assert len(buckets[0]) == 2 and len(buckets[1]) == 2

    store = _make_store(tmp_path)
    models, questions, approval = _sample_catalog_and_questions()

    def _fake_worker(payload: Dict[str, Any]) -> Dict[str, Any]:
        s_store = DriveStore(drive_root=Path(payload["drive_root"]))
        s_app = ApprovalRecord.model_validate(payload["approval"])
        cfg = dict(payload["config"])
        cfg["selected_model_ids"] = list(payload["model_ids"])
        pipe = ColabBenchmarkPipeline(
            s_store,
            s_app,
            payload["catalog_models"],
            payload["questions"],
            config=cfg,
            backend=FakeColabBackend(),
            batch_id=payload["batch_id"],
            shard_id=payload["shard_id"],
        )
        return pipe.run_queue(block_size=int(payload.get("block_size", 2)))

    merged = run_dual_worker_sharded(
        store,
        approval,
        models,
        questions,
        selected_model_ids=["small_base", "small_variant"],
        config={
            "phase": "pilot",
            "repeats": 2,
            "quantization": "bf16",
            "cu_per_item": 0.1,
        },
        batch_id="colab_dual_01",
        num_workers=2,
        block_size=2,
        worker_runner=_fake_worker,
    )
    assert merged["status"] == "completed"
    assert merged["errors_count"] == 0
    assert merged["completed_count"] == 8
    assert merged["total_target"] == 8
    assert merged["shard_statuses"] == {"w0": "completed", "w1": "completed"}

    canonical_lines = (store.drive_root / "results/raw/colab_dual_01.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(canonical_lines) == 8
    latest_ckpt = json.loads((store.drive_root / "checkpoints/latest_checkpoint.json").read_text(encoding="utf-8"))
    assert latest_ckpt["batch_id"] == "colab_dual_01"
    assert latest_ckpt["status"] == "completed"
    assert latest_ckpt["completed_count"] == 8






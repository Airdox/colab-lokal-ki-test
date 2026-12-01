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
from airdox_lab.drive_store import ApprovalGateError, BudgetLimitError, DriveStore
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
            "approvals/model_selection.json",
            "detect_colab_hardware",
            "assert_within_budget",
            "ipywidgets",
            "assert_model_approved",
            "Preflight",
            "Start",
            "Pause/Stop",
            "Fortsetzen (Resume)",
            "Export",
            "torch.cuda.empty_cache",
            "kein persistenter Daemon",
        ]:
            assert expected_fragment in all_source, f"Fehlender Pflichtinhalt im Notebook: {expected_fragment}"

        # Ensure every code cell parses cleanly as valid Python syntax
        for idx, cell in enumerate(nb["cells"]):
            if cell["cell_type"] == "code":
                ast.parse(cell["source"], filename=f"{path.name}:cell_{idx}")

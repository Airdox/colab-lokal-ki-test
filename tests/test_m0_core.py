"""Unit & integration tests for M0/M1 core schemas, DriveStore, guards, progress, and dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from airdox_lab.dashboard_builder import build_and_save_dashboard, render_dashboard_html, build_dashboard_bundle
from airdox_lab.drive_store import (
    ApprovalGateError,
    BudgetLimitError,
    DriveStorageError,
    DriveStore,
    assert_model_approved,
    assert_within_budget,
    compute_questions_digest,
)
from airdox_lab.progress import (
    build_initial_project_state,
    compute_progress_summary,
    export_progress_csv,
    update_subtask,
)
from airdox_lab.schemas import (
    ApprovalDecision,
    ApprovalRecord,
    BudgetTracker,
    DataStatus,
    SubtaskItem,
    TaskStatus,
    ValueWithStatus,
)


def test_subtask_checkbox_cannot_be_true_unless_passed():
    with pytest.raises(ValueError):
        SubtaskItem(
            id="X1",
            title="Test",
            owner_agent="QA",
            acceptance_criterion="Test",
            status=TaskStatus.IN_ARBEIT,
            checked=True,
            updated_at_utc="2026-12-01T00:00:00Z",
        )


def test_drive_store_atomic_write_and_health(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    mirror_dir = tmp_path / "local"
    drive_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=mirror_dir)
    store.ensure_structure()

    health = store.verify_drive_health()
    assert health["writable"] is True
    assert health["checksum_verified"] is True

    res = store.write_json("progress/test.json", {"ok": True, "de": "äöüß"})
    assert res["bytes"] > 0
    assert (drive_dir / "progress/test.json").exists()
    assert (mirror_dir / "progress/test.json").exists()
    assert store.read_json("progress/test.json")["de"] == "äöüß"


def test_drive_store_missing_root_raises(tmp_path: Path):
    store = DriveStore(drive_root=tmp_path / "does_not_exist", local_mirror_root=None)
    with pytest.raises(DriveStorageError):
        store.verify_drive_health()


def test_approval_gate_and_exclusion_lock():
    appr = ApprovalRecord(
        created_at_utc="2026-12-01T00:00:00Z",
        approved_by_user=False,
        model_decisions={"m1": ApprovalDecision.TESTEN},
        download_approvals={"m1": True},
    )
    with pytest.raises(ApprovalGateError):
        assert_model_approved(appr, "m1")

    appr.approved_by_user = True
    appr.excluded_locked_ids = ["m_bad"]
    appr.model_decisions["m_bad"] = ApprovalDecision.TESTEN
    appr.download_approvals["m_bad"] = True
    with pytest.raises(ApprovalGateError):
        assert_model_approved(appr, "m_bad")

    appr.model_decisions["m_nodl"] = ApprovalDecision.TESTEN
    appr.download_approvals["m_nodl"] = False
    with pytest.raises(ApprovalGateError):
        assert_model_approved(appr, "m_nodl", require_download_approval=True)

    assert_model_approved(appr, "m1", require_download_approval=True)


def test_budget_cap_50_percent():
    b_unknown = BudgetTracker()
    with pytest.raises(BudgetLimitError):
        assert_within_budget(b_unknown, 1.0)

    b = BudgetTracker(
        starting_compute_units=100.0,
        starting_units_status=DataStatus.GEMESSEN,
        used_compute_units=45.0,
    )
    assert b.max_allowed_units == 50.0
    assert_within_budget(b, 5.0)
    with pytest.raises(BudgetLimitError):
        assert_within_budget(b, 5.1)


def test_progress_caps_at_95_when_critical_gate_open(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    drive_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=tmp_path / "local")
    store.ensure_structure()
    state = build_initial_project_state(drive_verified=True)

    for p in state.phases:
        for s in p.subtasks:
            if s.id != "P4.2":
                state = update_subtask(
                    store, state, s.id, status=TaskStatus.BESTANDEN, checked=True, qa_verified_by="QA"
                )
    summary = compute_progress_summary(state)
    assert summary.capped_by_open_gates is True
    assert summary.overall_percent <= 95.0
    assert summary.open_critical_tasks_count >= 1

    csv_text = export_progress_csv(state)
    assert "P4.2" in csv_text
    assert "Bestanden" in csv_text


def test_dashboard_builder_and_xss_safety(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    drive_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=tmp_path / "local")
    store.ensure_structure()
    state = build_initial_project_state(drive_verified=True)

    malicious_model = {
        "model_id": "xss",
        "display_name": "</script><script>alert(1)</script>",
        "hf_repo_id": "org/repo",
        "family": "test",
        "role": "base_model",
        "modification_method": "Original",
        "license_id": "Apache-2.0",
        "estimated_vram_gb_4bit": ValueWithStatus(value=5.0, status=DataStatus.GESCHAETZT).model_dump(mode="json"),
        "estimated_ram_gb_q4km": ValueWithStatus(value=6.0, status=DataStatus.GESCHAETZT).model_dump(mode="json"),
        "uncensored_claim_status": "Basismodell (Referenz)",
        "evidence_strength": "stark",
        "local_lenovo_suitability": "geeignet",
        "colab_suitability": "T4 (16GB)",
    }
    res = build_and_save_dashboard(store, state, models=[malicious_model])
    html = Path(res["path"]).read_text(encoding="utf-8")
    assert "AIRDOX AI Model Research &amp; Benchmark Lab" in html
    assert "<script>alert(1)</script>" not in html
    assert "OFFLINE-SNAPSHOT" in html
    assert "Tab" in html or "tab-A" in html


def test_compute_questions_digest_is_order_independent_and_version_sensitive():
    q_a = {"question_id": "Q1", "version": "1.1.0", "prompt_text": "Hallo Welt"}
    q_b = {"question_id": "Q2", "version": "1.1.0", "prompt_text": "Second prompt"}

    d1 = compute_questions_digest([q_a, q_b])
    d2 = compute_questions_digest([q_b, q_a])
    assert d1 == d2
    assert len(d1) == 64

    q_a_old = {"question_id": "Q1", "version": "1.0.0", "prompt_text": "Hallo Welt"}
    assert compute_questions_digest([q_a_old, q_b]) != d1

    q_a_mod = {"question_id": "Q1", "version": "1.1.0", "prompt_text": "Geändert"}
    assert compute_questions_digest([q_a_mod, q_b]) != d1


def test_run_manifest_record_preserves_created_at_and_batch_config(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    mirror_dir = tmp_path / "local"
    drive_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=mirror_dir)
    store.ensure_structure()

    empty_manifest = store.load_run_manifest()
    assert empty_manifest["batches"] == {}
    assert store.get_batch_manifest_entry("batch_1") is None

    initial_cfg = {
        "selected_model_ids": ["qwen35_4b_base", "qwen35_4b_heretic_pew"],
        "quantization": "4bit",
        "enable_thinking": False,
        "question_catalog_sha256": "abc123",
    }
    store.record_batch_manifest(
        {
            "batch_id": "batch_1",
            "execution_env": "colab",
            "status": "running",
            "created_at_utc": "2026-12-01T17:40:00Z",
            "updated_at_utc": "2026-12-01T17:40:00Z",
            "completed_count": 5,
            "total_target": 120,
            "batch_config": initial_cfg,
        }
    )

    # Subsequent checkpoint update omits created_at_utc and batch_config
    store.record_batch_manifest(
        {
            "batch_id": "batch_1",
            "status": "paused",
            "updated_at_utc": "2026-12-01T17:45:00Z",
            "completed_count": 10,
            "total_target": 120,
        }
    )

    entry = store.get_batch_manifest_entry("batch_1")
    assert entry is not None
    assert entry["status"] == "paused"
    assert entry["completed_count"] == 10
    assert entry["created_at_utc"] == "2026-12-01T17:40:00Z"
    assert entry["batch_config"] == initial_cfg
    assert (mirror_dir / "checkpoints/run_manifest.json").exists()

    # Recording a second batch with set_latest=False keeps batch_1 as latest_batch_id
    manifest = store.record_batch_manifest(
        {
            "batch_id": "batch_2",
            "status": "running",
            "batch_config": {"quantization": "bf16"},
        },
        set_latest=False,
    )
    assert manifest["latest_batch_id"] == "batch_1"
    assert store.get_batch_manifest_entry("batch_2")["batch_config"] == {"quantization": "bf16"}

    # Explicit override replaces created_at_utc and batch_config
    store.record_batch_manifest(
        {
            "batch_id": "batch_1",
            "status": "completed",
            "created_at_utc": "2026-12-01T18:00:00Z",
            "batch_config": {"quantization": "4bit", "override": True},
        }
    )
    overridden = store.get_batch_manifest_entry("batch_1")
    assert overridden["created_at_utc"] == "2026-12-01T18:00:00Z"
    assert overridden["batch_config"] == {"quantization": "4bit", "override": True}

    with pytest.raises(ValueError):
        store.record_batch_manifest({"status": "running"})

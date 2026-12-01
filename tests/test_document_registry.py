"""Unit & integration tests for document_registry, sync status, decision contexts, and state enrichment."""

from __future__ import annotations

import json
import os
from pathlib import Path

from airdox_lab.document_registry import (
    MAX_FULL_CONTENT_CHARS,
    P42_BLOCKED_TASK_IDS,
    P42_EVIDENCE_DOC_IDS,
    build_decision_contexts,
    build_document_registry,
    compute_sync_status,
    enrich_project_state_with_decisions_and_docs,
)
from airdox_lab.drive_store import DriveStore
from airdox_lab.progress import build_initial_project_state
from airdox_lab.schemas import DataStatus, DriveSyncStatus, SubtaskItem, TaskStatus


def _set_mtime(path: Path, epoch_seconds: float) -> None:
    os.utime(path, (epoch_seconds, epoch_seconds))


def test_compute_sync_status_all_seven_states(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    local_dir = tmp_path / "local"
    drive_dir.mkdir()
    local_dir.mkdir()

    # 1. SYNCHRONISIERT (identical SHA-256)
    d_sync = drive_dir / "same.md"
    l_sync = local_dir / "same.md"
    d_sync.write_text("# Identisch\näöüß", encoding="utf-8")
    l_sync.write_text("# Identisch\näöüß", encoding="utf-8")
    assert compute_sync_status(d_sync, l_sync, drive_accessible=True) == DriveSyncStatus.SYNCHRONISIERT

    # 2. SYNC_AUSSTEHEND (different hash, local newer than drive)
    d_pend = drive_dir / "pending.md"
    l_pend = local_dir / "pending.md"
    d_pend.write_text("alt", encoding="utf-8")
    l_pend.write_text("neu lokal", encoding="utf-8")
    _set_mtime(d_pend, 1_700_000_000)
    _set_mtime(l_pend, 1_700_000_500)
    assert compute_sync_status(d_pend, l_pend, drive_accessible=True) == DriveSyncStatus.SYNC_AUSSTEHEND

    # 3. VERALTET (different hash, drive newer than local)
    d_out = drive_dir / "outdated.md"
    l_out = local_dir / "outdated.md"
    d_out.write_text("neu auf drive", encoding="utf-8")
    l_out.write_text("alt lokal", encoding="utf-8")
    _set_mtime(l_out, 1_700_000_000)
    _set_mtime(d_out, 1_700_000_500)
    assert compute_sync_status(d_out, l_out, drive_accessible=True) == DriveSyncStatus.VERALTET

    # 4. DRIVE_VERFUEGBAR (only drive exists)
    d_only = drive_dir / "drive_only.json"
    d_only.write_text("{}", encoding="utf-8")
    assert compute_sync_status(d_only, local_dir / "missing.json", drive_accessible=True) == DriveSyncStatus.DRIVE_VERFUEGBAR

    # 5. LOKAL_VERFUEGBAR (only local exists)
    l_only = local_dir / "local_only.json"
    l_only.write_text("{}", encoding="utf-8")
    assert compute_sync_status(drive_dir / "missing.json", l_only, drive_accessible=True) == DriveSyncStatus.LOKAL_VERFUEGBAR

    # 6. NICHT_VERFUEGBAR (neither exists)
    assert compute_sync_status(drive_dir / "none1.md", local_dir / "none2.md", drive_accessible=True) == DriveSyncStatus.NICHT_VERFUEGBAR
    assert compute_sync_status(None, None, drive_accessible=False) == DriveSyncStatus.NICHT_VERFUEGBAR

    # 7. ZUGRIFF_ERFORDERLICH (drive inaccessible while local exists)
    assert compute_sync_status(drive_dir / "missing.md", l_only, drive_accessible=False) == DriveSyncStatus.ZUGRIFF_ERFORDERLICH


def test_build_document_registry_discovers_artifacts_sources_and_truncates(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    local_dir = tmp_path / "local"
    drive_dir.mkdir()
    local_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=local_dir)
    store.ensure_structure()

    # Write core artifacts to both Drive & local
    store.write_text("research/model_research_report.md", "# Deep Research I\nVolltextbericht.")
    store.write_json("research/model_catalog.json", {"models": [{"model_id": "m1"}], "pairs": []})
    store.write_json("research/sources.json", {"sources": []})
    store.write_json("research/community_analysis.json", {"summary": "ok"})
    store.write_text("methodology/research_report.md", "# Methodik\nDetails.")
    store.write_text("methodology/experiment_plan.md", "# Experimentplan")
    store.write_json("methodology/power_analysis.json", {"summary": "DEFF=1.4"})
    store.write_json("methodology/question_catalog.json", {"questions": []})
    store.write_text("qa/research_methodology_audit.md", "# Audit\nBestanden.")
    store.write_text("docs/architecture.md", "# Architektur")
    store.write_text("docs/user_guide.md", "# Benutzerhandbuch")
    store.write_text("README.md", "# README")
    store.write_json("requirements/acceptance_matrix.json", {"criteria": []})
    store.write_json("agents/agent_assignments.json", {"agents": []})
    store.write_json("notebooks/AIRDOX_Model_Benchmark.ipynb", {"cells": []})
    store.write_json("progress/project_state.json", {"current_milestone": "M4"})

    # Extra discovered files in Drive-only and local-only
    store.write_text("reports/interim_note.md", "# Zwischenbericht", mirror=False)
    (local_dir / "logs" / "extra_diag.json").write_text('{"status": "ok"}', encoding="utf-8")
    (local_dir / "checkpoints" / "ckpt_01.json").write_text('{"step": 1}', encoding="utf-8")

    # Huge file (> 350 KB) to verify clean truncation
    huge_html = "<html>" + ("X" * (MAX_FULL_CONTENT_CHARS + 5000)) + "</html>"
    store.write_text("reports/huge_export.html", huge_html)

    # Deliberately do NOT create approvals/model_selection.json -> must be registered as NICHT_VERFUEGBAR
    assert not (drive_dir / "approvals/model_selection.json").exists()

    state = build_initial_project_state(drive_verified=True)
    sources = [
        {
            "source_id": "SRC-HF-QWEN35-4B",
            "title": "Qwen/Qwen3.5-4B",
            "url": "https://huggingface.co/Qwen/Qwen3.5-4B",
            "source_type": "huggingface_model_card",
            "published_date": "2026-03-02",
            "retrieved_date": "2026-12-01",
            "credibility_rating": "hoch",
            "notes": "Offizielles Basismodell",
        },
        {
            "source_id": "SRC-ARXIV-2512-13655",
            "title": "Abliteration Study",
            "url": "https://arxiv.org/abs/2512.13655",
            "source_type": "arxiv_paper",
            "published_date": "2025-12-15",
            "retrieved_date": "2026-12-01",
            "credibility_rating": "hoch",
            "notes": "Empirische Analyse",
        },
    ]

    docs = build_document_registry(store, state, sources=sources)
    by_id = {d.doc_id: d for d in docs}

    expected_keys = [
        "research/model_research_report.md",
        "research/model_catalog.json",
        "research/sources.json",
        "research/community_analysis.json",
        "methodology/research_report.md",
        "methodology/experiment_plan.md",
        "methodology/power_analysis.json",
        "methodology/question_catalog.json",
        "qa/research_methodology_audit.md",
        "docs/architecture.md",
        "docs/user_guide.md",
        "README.md",
        "requirements/acceptance_matrix.json",
        "agents/agent_assignments.json",
        "notebooks/AIRDOX_Model_Benchmark.ipynb",
        "progress/project_state.json",
        "approvals/model_selection.json",
        "reports/interim_note.md",
        "logs/extra_diag.json",
        "checkpoints/ckpt_01.json",
        "reports/huge_export.html",
        "SRC-HF-QWEN35-4B",
        "SRC-ARXIV-2512-13655",
    ]
    for key in expected_keys:
        assert key in by_id, f"Fehlendes Dokument in Registry: {key}"

    # Verify sync statuses
    assert by_id["research/model_research_report.md"].sync_status == DriveSyncStatus.SYNCHRONISIERT
    assert by_id["research/model_research_report.md"].sha256 is not None
    assert "Volltextbericht." in (by_id["research/model_research_report.md"].full_content or "")
    assert by_id["approvals/model_selection.json"].sync_status == DriveSyncStatus.NICHT_VERFUEGBAR
    assert by_id["approvals/model_selection.json"].full_content is None
    assert by_id["reports/interim_note.md"].sync_status == DriveSyncStatus.DRIVE_VERFUEGBAR
    assert by_id["logs/extra_diag.json"].sync_status == DriveSyncStatus.LOKAL_VERFUEGBAR

    # Verify truncation on > 350 KB file
    huge_doc = by_id["reports/huge_export.html"]
    assert huge_doc.full_content is not None
    assert len(huge_doc.full_content) < len(huge_html)
    assert "gekürzt" in huge_doc.full_content

    # Verify external source fields
    ext_doc = by_id["SRC-HF-QWEN35-4B"]
    assert ext_doc.doc_type == "Externe Quelle"
    assert ext_doc.content_format == "external"
    assert ext_doc.external_url == "https://huggingface.co/Qwen/Qwen3.5-4B"
    assert ext_doc.owner_agent
    assert ext_doc.created_at_utc.endswith("Z")
    assert ext_doc.updated_at_utc.endswith("Z")


def test_build_document_registry_drive_inaccessible_marks_local_access_required(tmp_path: Path):
    local_dir = tmp_path / "local"
    local_dir.mkdir()
    (local_dir / "README.md").write_text("# Lokal vorhanden", encoding="utf-8")

    # Drive root does not exist -> drive_accessible = False
    store = DriveStore(drive_root=tmp_path / "unmounted_drive", local_mirror_root=local_dir)
    state = build_initial_project_state(drive_verified=False)

    docs = build_document_registry(store, state, sources=[])
    by_id = {d.doc_id: d for d in docs}

    assert by_id["README.md"].sync_status == DriveSyncStatus.ZUGRIFF_ERFORDERLICH
    assert by_id["approvals/model_selection.json"].sync_status == DriveSyncStatus.NICHT_VERFUEGBAR


def test_build_decision_contexts_all_four_tasks_and_p42_ten_points():
    catalog_path = Path("research/model_catalog.json")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    models = catalog["models"]
    pairs = catalog["pairs"]

    contexts = build_decision_contexts(models=models, pairs=pairs, health={"checksum_verified": True})
    assert set(contexts.keys()) == {"P4.2", "P6.1", "P7.1", "P7.2"}

    p42 = contexts["P4.2"]
    assert p42.what_to_decide
    assert p42.why_necessary
    assert p42.estimated_costs_resources
    assert p42.recommended_option == "OPT-P1-CORE"
    assert p42.recommendation_rationale
    assert p42.downstream_impact
    assert p42.evidence_doc_ids == P42_EVIDENCE_DOC_IDS
    assert p42.blocked_task_ids == P42_BLOCKED_TASK_IDS

    # Recommended options & pair options present with pros/cons and GESCHÄTZT CU
    option_ids = {o.option_id for o in p42.options}
    assert "OPT-P1-CORE" in option_ids
    assert "PAIR-QWEN35-4B-HERETIC" in option_ids
    for opt in p42.options:
        assert opt.pros
        assert opt.cons
        assert opt.estimated_cost_cu.status == DataStatus.GESCHAETZT
        assert opt.estimated_cost_cu.value is not None

    uncertainties_joined = " ".join(p42.uncertainties)
    assert "NICHT VERFÜGBAR" in uncertainties_joined
    assert "15-pp" in uncertainties_joined or "15 pp" in uncertainties_joined

    # Check P6.1, P7.1, P7.2 have complete 10-point structure
    for tid in ("P6.1", "P7.1", "P7.2"):
        ctx = contexts[tid]
        assert ctx.what_to_decide
        assert ctx.why_necessary
        assert len(ctx.options) >= 2
        assert ctx.recommended_option in {o.option_id for o in ctx.options}
        assert ctx.uncertainties
        assert ctx.evidence_doc_ids
        assert ctx.downstream_impact


def test_enrich_project_state_with_decisions_and_docs_against_workspace(tmp_path: Path):
    workspace = Path(".").resolve()
    catalog = json.loads((workspace / "research/model_catalog.json").read_text(encoding="utf-8"))
    models = catalog["models"]
    pairs = catalog["pairs"]

    # Use a temporary Drive mirror containing a couple synced files + real local workspace
    drive_dir = tmp_path / "drive"
    drive_dir.mkdir()
    store = DriveStore(drive_root=drive_dir, local_mirror_root=workspace)
    state = build_initial_project_state(drive_verified=True)

    # Set realistic evidence_paths on P1.1, P1.2, P4.1
    for phase in state.phases:
        for sub in phase.subtasks:
            if sub.id == "P1.1":
                sub.evidence_paths = ["src/airdox_lab/schemas.py", "docs/architecture.md"]
            elif sub.id == "P1.2":
                sub.evidence_paths = ["src/airdox_lab/drive_store.py", "logs/"]
            elif sub.id == "P4.1":
                sub.evidence_paths = ["qa/research_methodology_audit.md"]

    # Add a synthetic extra approval subtask to verify fallback decision_context
    state.phases[0].subtasks.append(
        SubtaskItem(
            id="P1.99",
            title="Synthetische Testfreigabe",
            owner_agent="QA",
            status=TaskStatus.OFFEN,
            requires_user_approval=True,
            acceptance_criterion="Test",
            evidence_paths=["README.md"],
            updated_at_utc=state.last_updated_utc,
        )
    )

    docs = build_document_registry(store, state)
    enriched = enrich_project_state_with_decisions_and_docs(store, state, docs, models, pairs)

    subtasks = {sub.id: sub for phase in enriched.phases for sub in phase.subtasks}

    # Evidence path matching
    assert "docs/architecture.md" in subtasks["P1.1"].document_ids
    assert "src/airdox_lab/schemas.py" in subtasks["P1.1"].document_ids
    assert "qa/research_methodology_audit.md" in subtasks["P4.1"].document_ids
    assert "approvals/model_selection.json" in subtasks["P4.2"].document_ids
    for ev_id in P42_EVIDENCE_DOC_IDS:
        assert ev_id in subtasks["P4.2"].document_ids

    # Every requires_user_approval subtask has a DecisionContext; non-approval tasks stay None
    for sub in subtasks.values():
        if sub.requires_user_approval:
            assert sub.decision_context is not None, f"Fehlender DecisionContext bei {sub.id}"
        else:
            assert sub.decision_context is None, f"Unerwarteter DecisionContext bei {sub.id}"

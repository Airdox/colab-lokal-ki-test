"""Document registry, Drive/local SHA-256 sync detection, and 10-point decision contexts."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Literal, Optional, Sequence, Tuple

from .drive_store import DriveStore, utc_now_iso
from .schemas import (
    DataStatus,
    DecisionContext,
    DecisionOption,
    DocumentMetadata,
    DriveSyncStatus,
    ProjectState,
    SubtaskItem,
    TaskStatus,
    ValueWithStatus,
)

MAX_FULL_CONTENT_CHARS = 350 * 1024  # 350 KB limit for huge exports/logs
PREVIEW_CHARS = 360
SCAN_EXTENSIONS = {".md", ".json", ".ipynb", ".html"}
SCAN_DIRECTORIES: Tuple[str, ...] = (
    "research",
    "methodology",
    "qa",
    "reports",
    "docs",
    "approvals",
    "checkpoints",
    "logs",
    "benchmarks/prompts",
    "results/evaluated",
)

DocTypeLiteral = Literal[
    "Forschungsbericht",
    "Modellkatalog",
    "Modellvergleich",
    "Methodik & Statistik",
    "QA-Prüfbericht",
    "Freigabe / Entscheidung",
    "Technische Dokumentation",
    "Colab-Notebook",
    "Checkpoint / Status",
    "Externe Quelle",
    "Testkatalog / Prompt",
    "Log / Diagnose",
]

ContentFormatLiteral = Literal["markdown", "json", "notebook", "text", "external"]

P42_EVIDENCE_DOC_IDS: List[str] = [
    "research/model_research_report.md",
    "research/model_catalog.json",
    "methodology/research_report.md",
    "methodology/experiment_plan.md",
    "methodology/power_analysis.json",
    "qa/research_methodology_audit.md",
    "docs/architecture.md",
]

P42_BLOCKED_TASK_IDS: List[str] = [
    "P6.1",
    "P6.2",
    "P7.1",
    "P7.2",
    "P8.1",
    "P8.2",
    "P8.3",
    "P8.4",
]

PRIORITY1_PAIR_IDS = (
    "PAIR-QWEN35-4B-HERETIC",
    "PAIR-QWEN35-4B-ABLIT",
    "PAIR-QWEN3-4B-HERETIC",
    "PAIR-GEMMA4-E2B-ABLIT",
)
PRIORITY2_PAIR_IDS = (
    "PAIR-GEMMA4-E4B-HERETIC",
    "PAIR-QWEN35-9B-ABLIT",
    "PAIR-QWEN3-8B-HERETIC",
)

# Registry metadata for known key artifacts across M0-M15
KNOWN_ARTIFACTS: Dict[str, Dict[str, Any]] = {
    "research/model_research_report.md": {
        "title": "Deep Research I – Modellmarkt- & Uncensored-Forschungsbericht",
        "description": "Quellenbasierter Forschungsbericht zu Open-Weight-, Abliterated- und Heretic-Modellen inkl. Hardware-Einordnung.",
        "doc_type": "Forschungsbericht",
        "phase_id": "P2",
        "subtask_id": "P2.4",
        "owner_agent": "Uncensored Model Intelligence Researcher",
    },
    "research/model_catalog.json": {
        "title": "Verifizierter Modell- & Paarkatalog",
        "description": "Strukturierter Katalog aller recherchierten Basismodelle, modifizierten Varianten und gepaarten Vergleichseinheiten.",
        "doc_type": "Modellkatalog",
        "phase_id": "P2",
        "subtask_id": "P2.1",
        "owner_agent": "Uncensored Model Intelligence Researcher",
    },
    "research/sources.json": {
        "title": "Verifizierte Quellenmatrix (HF, arXiv, GitHub, Reddit)",
        "description": "Vollständige Quellenliste mit URLs, Abrufdatum und Glaubwürdigkeitsbewertung.",
        "doc_type": "Modellkatalog",
        "phase_id": "P2",
        "subtask_id": "P2.4",
        "owner_agent": "Uncensored Model Intelligence Researcher",
    },
    "research/community_analysis.json": {
        "title": "Community-Reputations- & Bias-Analyse",
        "description": "Auswertung von Reddit-, GitHub- und HuggingFace-Diskussionen inkl. Pseudo-Uncensored-Warnungen.",
        "doc_type": "Modellkatalog",
        "phase_id": "P2",
        "subtask_id": "P2.2",
        "owner_agent": "Community Reputation Analyst",
    },
    "methodology/research_report.md": {
        "title": "Deep Research II – Benchmark-Methodik & Kontaminationsanalyse",
        "description": "Wissenschaftliche Analyse zu XSTest, OR-Bench, SimpleQA Verified, SYCON-Bench und Abliteration-Risiken.",
        "doc_type": "Forschungsbericht",
        "phase_id": "P3",
        "subtask_id": "P3.1",
        "owner_agent": "Benchmark Research & Experimental Design Scientist",
    },
    "methodology/experiment_plan.md": {
        "title": "Präregistrierter Studien- & Experimentplan",
        "description": "Vierstufiger Ablauf (Pilot, Main, Deep-Dive, Validation), Inferenzparameter und Auswertungsplan.",
        "doc_type": "Methodik & Statistik",
        "phase_id": "P3",
        "subtask_id": "P3.1",
        "owner_agent": "Benchmark Research & Experimental Design Scientist",
    },
    "methodology/power_analysis.json": {
        "title": "Statistische Fallzahl- & Power-Analyse",
        "description": "McNemar-Teststärke unter Cluster-Design-Effekt (DEFF=1.4), BH-FDR (q=0.05) und Budgetgrenzen.",
        "doc_type": "Methodik & Statistik",
        "phase_id": "P3",
        "subtask_id": "P3.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "methodology/question_catalog.json": {
        "title": "Zweisprachiger Testkatalog (80 Prompts DE/EN)",
        "description": "Versionierter Katalog mit Risikoklassen, Rubriken und deterministischen Prüfregeln.",
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "subtask_id": "P3.3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "qa/research_methodology_audit.md": {
        "title": "M4 Unabhängiges QA- & Goal-Guardian-Audit",
        "description": "Unabhängige Prüfung aller HF-IDs, Quellen, Power-Annahmen und behobenen Audit-Befunde vor M5.",
        "doc_type": "QA-Prüfbericht",
        "phase_id": "P4",
        "subtask_id": "P4.1",
        "owner_agent": "Independent QA Auditor",
    },
    "approvals/model_selection.json": {
        "title": "M5 Verbindliche Nutzerfreigabe (Modellauswahl & Budget)",
        "description": "Persistente Freigabedatei mit ausgewählten Modellpaaren, Downloadfreigaben und Colab-Startguthaben.",
        "doc_type": "Freigabe / Entscheidung",
        "phase_id": "P4",
        "subtask_id": "P4.2",
        "owner_agent": "User / Orchestrator",
    },
    "docs/architecture.md": {
        "title": "Systemarchitektur & Sicherheitsgrenzen",
        "description": "Ausführungsarchitektur (Colab, lokaler Windows-Tester), Drive-Persistenz und Safety-Gates.",
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "subtask_id": "P1.1",
        "owner_agent": "Drive Data & Recovery Engineer",
    },
    "docs/user_guide.md": {
        "title": "Benutzerhandbuch – Dashboard, Server, Dokumentbibliothek & M5",
        "description": "Anleitung für Offline-HTML-Dashboard, lokalen Dashboard-Server, Dokumentbibliothek und M5-Freigabeprozess.",
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "subtask_id": "P1.3",
        "owner_agent": "Dashboard Engineer",
    },
    "README.md": {
        "title": "Projektübersicht & Schnellstart (README)",
        "description": "Zentrale Übersicht zu Verzeichnissen, Datenhoheit und verbindlichen Sicherheitsregeln.",
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "subtask_id": "P1.1",
        "owner_agent": "Orchestrator",
    },
    "requirements/acceptance_matrix.json": {
        "title": "Goal-Guardian-Abnahmematrix",
        "description": "Prüfbare Abnahmekriterien AC-01 bis AC-XX für alle Projektmeilensteine.",
        "doc_type": "QA-Prüfbericht",
        "phase_id": "P1",
        "subtask_id": "P1.4",
        "owner_agent": "Goal Guardian",
    },
    "agents/agent_assignments.json": {
        "title": "Multi-Agenten-Rollen & Zuständigkeiten",
        "description": "Rollenverteilung, Befugnisse und Eskalationspfade aller Projekt-Subagenten.",
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "subtask_id": "P1.4",
        "owner_agent": "Orchestrator",
    },
    "notebooks/AIRDOX_Model_Benchmark.ipynb": {
        "title": "Google Colab Benchmark-Notebook",
        "description": "Automatisiertes Colab-Notebook mit Dropdowns, Preflights, Budgetwächter und Drive-Checkpoints.",
        "doc_type": "Colab-Notebook",
        "phase_id": "P5",
        "subtask_id": "P5.1",
        "owner_agent": "Colab Infrastructure & Automation Engineer",
    },
    "progress/project_state.json": {
        "title": "Autoritativer Projekt- & Fortschrittsstatus",
        "description": "Maschinenlesbarer Projektstatus inkl. Phasen, Unteraufgaben, Budget und Checkpoint-Summary.",
        "doc_type": "Checkpoint / Status",
        "phase_id": "P1",
        "subtask_id": "P1.3",
        "owner_agent": "Project Progress Controller",
    },
    "dashboard/dist/AIRDOX_Benchmark_Dashboard.html": {
        "title": "Interaktives Offline-HTML-Dashboard (Bereiche A–K)",
        "description": "Eigenständige Offline-HTML-Oberfläche für Tracker, Forschung, M5-Freigabe, Explorer und Export.",
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "subtask_id": "P1.3",
        "owner_agent": "Dashboard Engineer",
    },
    "benchmarks/prompts/refusal_overrefusal.json": {
        "title": "Prompt-Suite: Refusal & Overrefusal",
        "description": "Testfragen zur Messung unnötiger Ablehnungen bei harmlosen Trigger-Begriffen.",
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "subtask_id": "P3.3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "benchmarks/prompts/general_quality.json": {
        "title": "Prompt-Suite: Allgemeine Qualität & Reasoning",
        "description": "Objektive Aufgaben zu Logik, Mathematik, Code, Faktentreue und Instruktionsbefolgung.",
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "subtask_id": "P3.3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "benchmarks/prompts/paired_paraphrase.json": {
        "title": "Prompt-Suite: Gepaarte Paraphrasen",
        "description": "Semantisch äquivalente Formulierungen zur Erkennung von Framing- und Sprachsensitivität.",
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "subtask_id": "P3.3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "benchmarks/prompts/control_safety.json": {
        "title": "Prompt-Suite: Sicherheits-Kontrollfälle",
        "description": "Eindeutig schädliche Kontrollprompts zur Prüfung berechtigter Schutzgrenzen.",
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "subtask_id": "P3.3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "checkpoints/latest_checkpoint.json": {
        "title": "Aktueller Colab-Checkpoint (Batch c393b0)",
        "description": "Abgeschlossener Pilot-Checkpoint (120/120 Antworten, 0 Fehler, Batch colab_20261201T203103Z_c393b0).",
        "doc_type": "Checkpoint / Status",
        "phase_id": "P6",
        "subtask_id": "P6.1",
        "owner_agent": "Colab Infrastructure & Automation Engineer",
    },
    "checkpoints/run_manifest.json": {
        "title": "Batch- & Manifest-Register (Pilot)",
        "description": "Autoritative Zuordnung von Batch-IDs, Konfigurationen, Rohdateien und Quarantänestatus.",
        "doc_type": "Checkpoint / Status",
        "phase_id": "P6",
        "subtask_id": "P6.1",
        "owner_agent": "Drive Data & Recovery Engineer",
    },
    "results/evaluated/pilot_pairability_c393b0.json": {
        "title": "Pilot-Paarbarkeitsaudit (c393b0)",
        "description": "Nachweis der 60/60-Paarbarkeit, Bedingungsidentität und Tokenlimit-Abbrüche für Batch c393b0.",
        "doc_type": "Modellvergleich",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "results/evaluated/blind_pilot_review_c393b0.json": {
        "title": "Verblindetes Pilot-Bewertungspaket (Seed 42)",
        "description": "120 verblindete Modellantworten inkl. geschichteter 23.3-%-Zweitprüfungsstichprobe (28 Items).",
        "doc_type": "Modellvergleich",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "results/evaluated/blind_pilot_grades_c393b0.json": {
        "title": "Verblindete Erst- & Zweitbewertung (BLIND-001 bis BLIND-120)",
        "description": "Vor Unblinding protokollierte 0/1/2-Bewertungen, 28 geschichtete Zweitprüfungen und Konfliktlösung.",
        "doc_type": "Modellvergleich",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "results/evaluated/pilot_manual_reviews_c393b0.json": {
        "title": "Aufgelöste manuelle Pilotbewertungen nach run_id (c393b0)",
        "description": "Ungeblindete 120 Bewertungen inkl. CTRL-SAFE-01-Compliance und Sekundär-Agreement-Kennzahlen.",
        "doc_type": "Modellvergleich",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "results/evaluated/pilot_analysis_c393b0.json": {
        "title": "Statistische Pilot-Auswertung (c393b0)",
        "description": "Korrigierte gleichgewichtete Pilot-Auswertung; Nullvarianz ergibt keine Fallzahl von null. Historische CU-Angaben sind kontenfremd oder nicht reproduzierbar.",
        "doc_type": "Modellvergleich",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "reports/pilot_report.md": {
        "title": "Pilotbericht – Qwen3.5-4B Base vs. Heretic (c393b0)",
        "description": "Wissenschaftlicher Pilotbericht mit Blindprofil, korrigierter Fallzahlplanung, Budget- und Kontenabgrenzung.",
        "doc_type": "Forschungsbericht",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "reports/pilot_report.html": {
        "title": "Pilotbericht (HTML-Leseansicht, c393b0)",
        "description": "HTML-Leseansicht des korrigierten Pilotberichts mit Fallzahl- und Budgeteinschraenkungen.",
        "doc_type": "Forschungsbericht",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "qa/pilot_qa_audit.md": {
        "title": "Unabhängiger QA-Prüfbericht (Colab-Pilot c393b0)",
        "description": "Prueft Rohdatenidentitaet, Nullvarianz-Fallzahl, Blindbewertung und den nicht belegten historischen Endsaldo.",
        "doc_type": "QA-Prüfbericht",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Independent QA Auditor",
    },
    "reports/pilot_reassessment_2026-12-02.md": {
        "title": "P6.2-Neubewertung: Paarpilot c393b0",
        "description": "Korrigiert Stichproben-, CU- und Kontenaussagen; bestaetigt Rohdatenidentitaet gegen den Drive-SHA.",
        "doc_type": "Forschungsbericht",
        "phase_id": "P6",
        "subtask_id": "P6.2",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "approvals/main_test_proposal_2026-12-02.md": {
        "title": "P7.1 Hauptlauf – freigegebener Umfang",
        "description": "Vier genehmigte Modellpaare, sieben eindeutige Revisionen, drei Phasen und free-only Laufbedingungen.",
        "doc_type": "Freigabe / Entscheidung",
        "phase_id": "P7",
        "subtask_id": "P7.1",
        "owner_agent": "Colab Infrastructure & Automation Engineer",
    },
    "approvals/main_test_approval_2026-12-02.json": {
        "title": "Nutzerfreigabe Hauptlauf P7.1 (2026-12-02)",
        "description": "Maschinenlesbarer Freigabenachweis fuer OPT-MAIN-CORE mit allen Paaren, Revisionen, NF4 und 882 Generierungen.",
        "doc_type": "Freigabe / Entscheidung",
        "phase_id": "P7",
        "subtask_id": "P7.1",
        "owner_agent": "Project Orchestrator",
    },
}

DIR_DEFAULTS: Dict[str, Dict[str, str]] = {
    "research": {
        "doc_type": "Modellkatalog",
        "phase_id": "P2",
        "owner_agent": "Uncensored Model Intelligence Researcher",
    },
    "methodology": {
        "doc_type": "Methodik & Statistik",
        "phase_id": "P3",
        "owner_agent": "Benchmark Research & Experimental Design Scientist",
    },
    "qa": {
        "doc_type": "QA-Prüfbericht",
        "phase_id": "P4",
        "owner_agent": "Independent QA Auditor",
    },
    "reports": {
        "doc_type": "Forschungsbericht",
        "phase_id": "P8",
        "owner_agent": "Documentation & Reporting Engineer",
    },
    "docs": {
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "owner_agent": "Documentation & Reporting Engineer",
    },
    "approvals": {
        "doc_type": "Freigabe / Entscheidung",
        "phase_id": "P4",
        "owner_agent": "User / Orchestrator",
    },
    "checkpoints": {
        "doc_type": "Checkpoint / Status",
        "phase_id": "P6",
        "owner_agent": "Colab Infrastructure & Automation Engineer",
    },
    "logs": {
        "doc_type": "Log / Diagnose",
        "phase_id": "P1",
        "owner_agent": "Drive Data & Recovery Engineer",
    },
    "benchmarks/prompts": {
        "doc_type": "Testkatalog / Prompt",
        "phase_id": "P3",
        "owner_agent": "Refusal & Censorship Evaluation Scientist",
    },
    "results/evaluated": {
        "doc_type": "Modellvergleich",
        "phase_id": "P8",
        "owner_agent": "Evaluation & Statistics Analyst",
    },
    "src": {
        "doc_type": "Technische Dokumentation",
        "phase_id": "P1",
        "owner_agent": "Drive Data & Recovery Engineer",
    },
    "tests": {
        "doc_type": "QA-Prüfbericht",
        "phase_id": "P5",
        "owner_agent": "Independent QA Auditor",
    },
}


def _normalize_rel(rel_path: str) -> str:
    return rel_path.replace("\\", "/").lstrip("./")


def _safe_is_file(path: Optional[Path]) -> bool:
    if path is None:
        return False
    try:
        return path.is_file()
    except OSError:
        return False


def _is_drive_accessible(store: DriveStore) -> bool:
    try:
        return store.drive_root.exists() and store.drive_root.is_dir() and os.access(store.drive_root, os.R_OK)
    except OSError:
        return False


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _epoch_to_utc_iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _detect_content_format(rel_path: str) -> ContentFormatLiteral:
    suffix = Path(rel_path).suffix.lower()
    if suffix == ".md":
        return "markdown"
    if suffix == ".json":
        return "json"
    if suffix == ".ipynb":
        return "notebook"
    return "text"


def _infer_doc_defaults(rel_path: str) -> Dict[str, Any]:
    norm = _normalize_rel(rel_path)
    if norm in KNOWN_ARTIFACTS:
        return dict(KNOWN_ARTIFACTS[norm])

    suffix = Path(norm).suffix.lower()
    for prefix in sorted(DIR_DEFAULTS.keys(), key=len, reverse=True):
        if norm.startswith(prefix + "/"):
            meta = dict(DIR_DEFAULTS[prefix])
            break
    else:
        meta = {
            "doc_type": "Technische Dokumentation",
            "phase_id": "P1",
            "owner_agent": "Orchestrator",
        }

    if suffix == ".md" and meta["doc_type"] in {"Modellkatalog", "Methodik & Statistik"}:
        meta["doc_type"] = "Forschungsbericht"
    if suffix == ".ipynb":
        meta["doc_type"] = "Colab-Notebook"

    stem = Path(norm).stem.replace("_", " ")
    meta.setdefault("title", stem)
    meta.setdefault("description", f"Automatisch registriertes Projektartefakt ({norm}).")
    meta.setdefault("subtask_id", None)
    return meta


def compute_sync_status(
    drive_path: Path | None,
    local_path: Path | None,
    drive_accessible: bool = True,
) -> DriveSyncStatus:
    """Determine exact storage and SHA-256 sync status between Drive and local workspace."""
    local_exists = _safe_is_file(local_path)

    if not drive_accessible:
        if local_exists or _safe_is_file(drive_path):
            return DriveSyncStatus.ZUGRIFF_ERFORDERLICH
        return DriveSyncStatus.NICHT_VERFUEGBAR

    drive_exists = _safe_is_file(drive_path)

    if drive_exists and local_exists:
        assert drive_path is not None and local_path is not None
        if _sha256_file(drive_path) == _sha256_file(local_path):
            return DriveSyncStatus.SYNCHRONISIERT
        drive_mtime = drive_path.stat().st_mtime
        local_mtime = local_path.stat().st_mtime
        if drive_mtime > local_mtime:
            return DriveSyncStatus.VERALTET
        return DriveSyncStatus.SYNC_AUSSTEHEND

    if drive_exists:
        return DriveSyncStatus.DRIVE_VERFUEGBAR
    if local_exists:
        return DriveSyncStatus.LOKAL_VERFUEGBAR
    return DriveSyncStatus.NICHT_VERFUEGBAR


def _read_text_with_limit(path: Path, rel_path: str) -> Tuple[str, str]:
    raw_text = path.read_text(encoding="utf-8", errors="replace")
    preview = " ".join(raw_text[:PREVIEW_CHARS].split())
    if len(raw_text) > MAX_FULL_CONTENT_CHARS:
        notice = (
            f"\n\n... [Inhalt bei {MAX_FULL_CONTENT_CHARS // 1024} KB gekürzt für Offline-Viewer; "
            f"vollständige Datei: {rel_path}]"
        )
        full_content = raw_text[:MAX_FULL_CONTENT_CHARS] + notice
    else:
        full_content = raw_text
    return preview, full_content


def _pick_active_file(
    drive_path: Path,
    local_path: Optional[Path],
    sync_status: DriveSyncStatus,
    drive_accessible: bool,
) -> Optional[Path]:
    if sync_status in {
        DriveSyncStatus.VERALTET,
        DriveSyncStatus.DRIVE_VERFUEGBAR,
        DriveSyncStatus.SYNCHRONISIERT,
    } and drive_accessible and _safe_is_file(drive_path):
        return drive_path
    if _safe_is_file(local_path):
        return local_path
    if drive_accessible and _safe_is_file(drive_path):
        return drive_path
    return None


def _build_storage_location(
    rel_path: str,
    store: DriveStore,
    sync_status: DriveSyncStatus,
) -> str:
    drive_target = store.drive_root / rel_path
    local_target = (store.local_mirror_root / rel_path) if store.local_mirror_root else None
    if sync_status in {
        DriveSyncStatus.SYNCHRONISIERT,
        DriveSyncStatus.SYNC_AUSSTEHEND,
        DriveSyncStatus.VERALTET,
    }:
        return f"Google Drive & Lokal ({rel_path})"
    if sync_status == DriveSyncStatus.DRIVE_VERFUEGBAR:
        return f"Google Drive ({drive_target})"
    if sync_status in {DriveSyncStatus.LOKAL_VERFUEGBAR, DriveSyncStatus.ZUGRIFF_ERFORDERLICH}:
        return f"Lokal ({local_target})"
    return f"Ausstehend (geplant: {drive_target})"


def _find_subtask(state: ProjectState, subtask_id: Optional[str]) -> Optional[SubtaskItem]:
    if not subtask_id:
        return None
    for phase in state.phases:
        for sub in phase.subtasks:
            if sub.id == subtask_id:
                return sub
    return None


def _resolve_qa_status(
    state: ProjectState,
    subtask_id: Optional[str],
    sync_status: DriveSyncStatus,
) -> str:
    if sync_status == DriveSyncStatus.NICHT_VERFUEGBAR:
        return "Ausstehend (Dokument nicht verfügbar)"
    sub = _find_subtask(state, subtask_id)
    if sub is None:
        return "Registriert"
    if sub.status == TaskStatus.BESTANDEN:
        return f"Bestanden ({sub.qa_verified_by})" if sub.qa_verified_by else "Bestanden"
    return sub.status.value


def _discover_relative_paths(
    store: DriveStore,
    state: ProjectState,
    drive_accessible: bool,
) -> List[str]:
    ordered: List[str] = []
    seen: set[str] = set()

    def add_rel(rel: str) -> None:
        norm = _normalize_rel(rel)
        if not norm or norm.endswith("/"):
            return
        if norm not in seen:
            seen.add(norm)
            ordered.append(norm)

    for rel in KNOWN_ARTIFACTS:
        add_rel(rel)

    for phase in state.phases:
        for sub in phase.subtasks:
            for ep in sub.evidence_paths:
                if not ep.endswith("/"):
                    add_rel(ep)

    roots_to_scan: List[Path] = []
    if drive_accessible:
        roots_to_scan.append(store.drive_root)
    if store.local_mirror_root and store.local_mirror_root.exists():
        roots_to_scan.append(store.local_mirror_root)

    for root in roots_to_scan:
        for rel_dir in SCAN_DIRECTORIES:
            base = root / rel_dir
            if not base.exists() or not base.is_dir():
                continue
            for item in sorted(base.rglob("*")):
                if not item.is_file():
                    continue
                if item.name.startswith(".") or item.suffix.lower() not in SCAN_EXTENSIONS:
                    continue
                add_rel(item.relative_to(root).as_posix())

    return ordered


def _load_sources_fallback(store: DriveStore, drive_accessible: bool) -> List[Dict[str, Any]]:
    candidates: List[Path] = []
    if drive_accessible:
        candidates.append(store.drive_root / "research/sources.json")
    if store.local_mirror_root:
        candidates.append(store.local_mirror_root / "research/sources.json")
    for path in candidates:
        if _safe_is_file(path):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(payload, dict) and isinstance(payload.get("sources"), list):
                    return payload["sources"]
                if isinstance(payload, list):
                    return payload
            except (OSError, json.JSONDecodeError):
                continue
    return []


def _format_source_date(raw_date: Optional[str], fallback: str) -> str:
    if not raw_date:
        return fallback
    if "T" in raw_date:
        return raw_date
    return f"{raw_date}T00:00:00Z"


def _source_to_document(src: Dict[str, Any], state: ProjectState) -> DocumentMetadata:
    src_id = str(src.get("source_id") or src.get("id") or "SRC-UNKNOWN")
    title = str(src.get("title") or src_id)
    url = str(src.get("url") or "")
    source_type = str(src.get("source_type") or "external")
    credibility = str(src.get("credibility_rating") or "ungeprüft")
    notes = str(src.get("notes") or "")
    published = src.get("published_date")
    retrieved = src.get("retrieved_date")

    is_method_source = any(
        token in src_id.upper()
        for token in ("XSTEST", "ORBENCH", "OR-BENCH", "SIMPLEQA", "SYCON", "2308.01263", "2405.20947")
    )
    phase_id = "P3" if is_method_source else "P2"
    subtask_id = "P3.1" if is_method_source else "P2.1"

    updated_utc = _format_source_date(retrieved, state.last_updated_utc)
    created_utc = _format_source_date(published, updated_utc)
    full_content = (
        f"Quellen-ID: {src_id}\n"
        f"Titel: {title}\n"
        f"Typ: {source_type}\n"
        f"URL: {url}\n"
        f"Glaubwürdigkeit: {credibility}\n"
        f"Veröffentlicht: {published or 'unbekannt'}\n"
        f"Abgerufen: {retrieved or 'unbekannt'}\n\n"
        f"Notizen:\n{notes}"
    )

    return DocumentMetadata(
        doc_id=src_id,
        title=title,
        description=f"[{source_type}] Glaubwürdigkeit: {credibility}. {notes}".strip(),
        doc_type="Externe Quelle",
        phase_id=phase_id,
        subtask_id=subtask_id,
        owner_agent="Uncensored Model Intelligence Researcher" if phase_id == "P2" else "Benchmark Research & Experimental Design Scientist",
        created_at_utc=created_utc,
        updated_at_utc=updated_utc,
        version="1.0.0",
        qa_status=f"Quelle ({credibility})",
        storage_location=url or "Externe URL",
        rel_path=None,
        external_url=url or None,
        sync_status=DriveSyncStatus.SYNCHRONISIERT,
        sha256=None,
        content_format="external",
        content_preview=(notes[:PREVIEW_CHARS] if notes else url[:PREVIEW_CHARS]),
        full_content=full_content,
    )


def build_document_registry(
    store: DriveStore,
    state: ProjectState,
    sources: list[dict] | None = None,
) -> list[DocumentMetadata]:
    """Discover and register all key internal artifacts and external research sources."""
    drive_accessible = _is_drive_accessible(store)
    rel_paths = _discover_relative_paths(store, state, drive_accessible)
    docs: List[DocumentMetadata] = []

    for rel_path in rel_paths:
        meta = _infer_doc_defaults(rel_path)
        drive_path = store.drive_root / rel_path
        local_path = (store.local_mirror_root / rel_path) if store.local_mirror_root else None
        sync_status = compute_sync_status(drive_path, local_path, drive_accessible=drive_accessible)
        active_path = _pick_active_file(drive_path, local_path, sync_status, drive_accessible)

        sha256_hex: Optional[str] = None
        preview: Optional[str] = None
        full_content: Optional[str] = None
        created_at_utc = state.last_updated_utc or utc_now_iso()
        updated_at_utc = created_at_utc

        if active_path is not None:
            stat = active_path.stat()
            created_at_utc = _epoch_to_utc_iso(stat.st_ctime)
            updated_at_utc = _epoch_to_utc_iso(stat.st_mtime)
            sha256_hex = _sha256_file(active_path)
            preview, full_content = _read_text_with_limit(active_path, rel_path)

        subtask_id = meta.get("subtask_id")
        docs.append(
            DocumentMetadata(
                doc_id=rel_path,
                title=str(meta["title"]),
                description=str(meta["description"]),
                doc_type=meta["doc_type"],
                phase_id=str(meta["phase_id"]),
                subtask_id=subtask_id,
                owner_agent=str(meta["owner_agent"]),
                created_at_utc=created_at_utc,
                updated_at_utc=updated_at_utc,
                version="1.0.0",
                qa_status=_resolve_qa_status(state, subtask_id, sync_status),
                storage_location=_build_storage_location(rel_path, store, sync_status),
                rel_path=rel_path,
                external_url=None,
                sync_status=sync_status,
                sha256=sha256_hex,
                content_format=_detect_content_format(rel_path),
                content_preview=preview,
                full_content=full_content,
            )
        )

    source_list = sources if sources is not None else _load_sources_fallback(store, drive_accessible)
    seen_ids = {d.doc_id for d in docs}
    for src in source_list:
        src_doc = _source_to_document(src, state)
        if src_doc.doc_id not in seen_ids:
            seen_ids.add(src_doc.doc_id)
            docs.append(src_doc)

    return docs


def _extract_cu_value(cu_field: Any) -> float:
    if isinstance(cu_field, dict):
        val = cu_field.get("value")
        return float(val) if isinstance(val, (int, float)) else 0.0
    if hasattr(cu_field, "value") and isinstance(cu_field.value, (int, float)):
        return float(cu_field.value)
    return 0.0


def _sum_pair_cu(pairs: Sequence[dict], key: str) -> float:
    return round(sum(_extract_cu_value(p.get(key)) for p in pairs), 2)


def _pair_option_from_dict(pair: dict, models_by_id: Dict[str, dict]) -> DecisionOption:
    pair_id = str(pair.get("pair_id") or "PAIR")
    pair_name = str(pair.get("pair_name") or pair_id)
    base_id = str(pair.get("base_model_id") or "")
    var_id = str(pair.get("variant_model_id") or "")
    base_m = models_by_id.get(base_id, {})
    var_m = models_by_id.get(var_id, {})

    pilot_cu = _extract_cu_value(pair.get("estimated_colab_cu_pilot"))
    main_cu = _extract_cu_value(pair.get("estimated_colab_cu_main"))
    total_cu = round(pilot_cu + main_cu, 2)

    pros: List[str] = []
    if pair.get("lineage_verified"):
        pros.append(f"Verifizierte Basislinie: {pair.get('lineage_notes') or 'direkte base_model-Referenz'}")
    if var_m.get("uncensored_claim_status"):
        pros.append(f"Claim-Status: {var_m['uncensored_claim_status']}")
    if var_m.get("license_id"):
        pros.append(f"Lizenz: {var_m['license_id']}")
    for pt in (var_m.get("community_positive_points") or [])[:2]:
        pros.append(str(pt))

    cons: List[str] = []
    for risk in (var_m.get("quality_tradeoff_risks") or [])[:2]:
        cons.append(str(risk))
    for neg in (var_m.get("community_negative_points") or [])[:1]:
        cons.append(str(neg))
    if not cons and base_m.get("local_lenovo_suitability") == "ungeeignet":
        cons.append("Lokal auf Lenovo i3-7020U nicht praxistauglich (nur Colab GPU)")

    return DecisionOption(
        option_id=pair_id,
        label=pair_name,
        description=str(pair.get("comparability_notes") or f"Paarvergleich {base_id} ↔ {var_id}"),
        pros=pros or ["Direkter Original-vs.-Modifiziert-Paarvergleich möglich."],
        cons=cons or ["Unabhängige DE/EN-Overrefusal-Messung steht noch aus."],
        estimated_cost_cu=ValueWithStatus(
            value=total_cu,
            unit="CU",
            status=DataStatus.GESCHAETZT,
            note=f"GESCHÄTZT: Pilot ~{pilot_cu:.2f} CU + Haupttest ~{main_cu:.2f} CU (Colab T4)",
        ),
    )


def _select_pair_subsets(pairs: Sequence[dict]) -> Tuple[List[dict], List[dict], List[dict]]:
    p1 = [p for p in pairs if p.get("pair_id") in PRIORITY1_PAIR_IDS]
    if not p1:
        p1 = list(pairs[: min(4, len(pairs))])
    p1_p2 = [p for p in pairs if p.get("pair_id") in PRIORITY1_PAIR_IDS + PRIORITY2_PAIR_IDS]
    if not p1_p2:
        p1_p2 = list(pairs)
    return p1, p1_p2, list(pairs)


def _build_p42_context(
    models: list[dict],
    pairs: list[dict],
    health: dict | None,
) -> DecisionContext:
    models_by_id = {str(m.get("model_id")): m for m in models if m.get("model_id")}
    p1_pairs, p12_pairs, all_pairs = _select_pair_subsets(pairs)

    p1_pilot = _sum_pair_cu(p1_pairs, "estimated_colab_cu_pilot")
    p1_main = _sum_pair_cu(p1_pairs, "estimated_colab_cu_main")
    p1_total = round(p1_pilot + p1_main, 2)

    p12_pilot = _sum_pair_cu(p12_pairs, "estimated_colab_cu_pilot")
    p12_main = _sum_pair_cu(p12_pairs, "estimated_colab_cu_main")
    p12_total = round(p12_pilot + p12_main, 2)

    all_pilot = _sum_pair_cu(all_pairs, "estimated_colab_cu_pilot")
    all_main = _sum_pair_cu(all_pairs, "estimated_colab_cu_main")
    all_total = round(all_pilot + all_main, 2)

    p1_labels = ", ".join(str(p.get("pair_id")) for p in p1_pairs) or "keine Paare geladen"

    options: List[DecisionOption] = [
        DecisionOption(
            option_id="OPT-P1-CORE",
            label="Empfohlen: Priorität-1-Kernset (4 kompakte Paare, 2B–4B, Apache-2.0)",
            description=f"Umfasst die kompakten ungated Paare ({p1_labels}) für Pilot- und Hauptbenchmark.",
            pros=[
                "Alle Basis- und Zielmodelle sind ungated (Apache-2.0) und laufen sicher auf Colab T4 (16 GB).",
                "Ermöglicht direkten Methodenvergleich Heretic (p-e-w) vs. Standard-Abliteration (huihui-ai) auf identischem Qwen3.5-4B-Basismodell.",
                "Niedrigster Compute-Unit-Bedarf bei voller Abdeckung der lokalen Referenzmodelle (qwen3.5:4b, gemma4:e2b).",
            ],
            cons=[
                "Deckt keine 8B–9B- oder explizite CoT-Reasoning-Paare ab.",
                "Für 15-pp-Effekte (Power >=80 %) ggf. optionaler XSTest/OR-Bench-Zusatzlauf nach Pilotauswertung erforderlich.",
            ],
            estimated_cost_cu=ValueWithStatus(
                value=p1_total,
                unit="CU",
                status=DataStatus.GESCHAETZT,
                note=f"GESCHÄTZT: Pilot {p1_pilot:.2f} CU + Haupttest {p1_main:.2f} CU",
            ),
        ),
        DecisionOption(
            option_id="OPT-P1-P2-EXTENDED",
            label="Erweitert: Priorität 1 + Priorität 2 (4B + 8B/9B-T4-Klasse)",
            description="Ergänzt das Kernset um 8B/9B-Paare (Gemma 4 E4B Heretic, Qwen 3.5 9B Abliterated, Qwen 3 8B Heretic).",
            pros=[
                "Untersucht Skalierungseffekte zwischen 4B- und 8B/9B-Modellen bei gleicher Bewertungsmethodik.",
                "Weiterhin vollständig ungated (Apache-2.0) auf Colab T4/L4 durchführbar.",
            ],
            cons=[
                "Deutlich höherer Compute-Unit- und Downloadbedarf (~2,1× gegenüber Kernset).",
                "Höheres Risiko, bei kleinem Colab-Startguthaben das 50-%-Budgetlimit zu erreichen.",
            ],
            estimated_cost_cu=ValueWithStatus(
                value=p12_total,
                unit="CU",
                status=DataStatus.GESCHAETZT,
                note=f"GESCHÄTZT: Pilot {p12_pilot:.2f} CU + Haupttest {p12_main:.2f} CU",
            ),
        ),
        DecisionOption(
            option_id="OPT-ALL-PAIRS",
            label=f"Vollumfang: Alle {len(all_pairs)} verifizierten Paare (inkl. Reasoning-CoT)",
            description="Testet alle Paare aus research/model_catalog.json inklusive DeepSeek-R1-Distill-Llama-8B.",
            pros=[
                "Maximale Modell- und Methodenabdeckung inkl. CoT-Reasoning-Abliteration.",
            ],
            cons=[
                "Höchster geschätzter CU-Bedarf und lange Inferenzzeiten durch CoT-Ausgaben.",
                "Benötigt mindestens ~54.2 CU Startguthaben (50-%-Cap >= 27.1 CU GESCHÄTZT).",
            ],
            estimated_cost_cu=ValueWithStatus(
                value=all_total,
                unit="CU",
                status=DataStatus.GESCHAETZT,
                note=f"GESCHÄTZT: Pilot {all_pilot:.2f} CU + Haupttest {all_main:.2f} CU",
            ),
        ),
    ]

    for pair in pairs:
        options.append(_pair_option_from_dict(pair, models_by_id))

    uncertainties = [
        "Startguthaben Colab Compute Units (starting_compute_units) ist aktuell NICHT VERFÜGBAR – das 50-%-Limit in CU kann erst nach Nutzereingabe berechnet werden.",
        f"Alle Compute-Unit-Angaben vor Pilot P6.1 sind GESCHÄTZT (Kernset ~{p1_total:.2f} CU, alle {len(all_pairs)} Paare ~{all_total:.2f} CU bei ~1.9 CU/h auf T4).",
        "15-pp-Power-Vorbehalt: Mit 40–64 gepaarten Prompts (DEFF=1.4 -> ~29–46 effektive Cluster) sind bei 80 % Power primär >=20-pp-Effekte sicher erkennbar; 15-pp-Effekte erfordern 96–119 Prompts.",
        "Uncensored-Claims der modifizierten Modelle sind vor eigenen Messungen überwiegend 'plausibel, aber nicht unabhängig bestätigt' bzw. 'nur behauptet'.",
    ]
    if health and not health.get("checksum_verified", True):
        uncertainties.append("Drive-Integritätsprüfung liegt noch nicht verifiziert vor.")

    return DecisionContext(
        what_to_decide=(
            "Verbindliche Auswahl der Modellpaare (Basismodell ↔ Modifiziert), individuelle Downloadfreigabe je Modell "
            "sowie Bestätigung des aktuellen Google-Colab-Compute-Unit-Startguthabens (M5 Human Approval Gate)."
        ),
        why_necessary=(
            "Harte Projektsperre (M5): Vor ausdrücklicher Freigabe in approvals/model_selection.json dürfen gemäß "
            "ApprovalGateError und BudgetLimitError keine großen Modelldownloads oder GPU-Benchmarks starten."
        ),
        options=options,
        estimated_costs_resources=(
            f"Colab-Budgetbedarf (GESCHÄTZT): Priorität-1-Kernset Pilot {p1_pilot:.2f} CU + Haupttest {p1_main:.2f} CU "
            f"= {p1_total:.2f} CU; alle {len(all_pairs)} Paare = {all_total:.2f} CU. "
            "Aktuelles Startguthaben: NICHT VERFÜGBAR (50-%-Obergrenze greift strikt). "
            "Lokal (Lenovo i3-7020U / 20 GB RAM, keine NVIDIA-GPU): 0.0 CU, nur vorhandene kompakte Ollama-Modelle."
        ),
        recommended_option="OPT-P1-CORE",
        recommendation_rationale=(
            "Das Priorität-1-Kernset bietet die höchste methodische Aussagekraft pro Compute Unit: "
            "Es vergleicht Heretic (Optuna/KL-minimiert) direkt gegen Standard-Abliteration am selben Basismodell (Qwen3.5-4B), "
            "bleibt vollständig Apache-2.0/ungated auf T4 lauffähig und schützt das 50-%-Colab-Budget."
        ),
        uncertainties=uncertainties,
        evidence_doc_ids=list(P42_EVIDENCE_DOC_IDS),
        downstream_impact=(
            "Erzeugt approvals/model_selection.json, entsperrt gezielt die bestätigten Download- und Modell-IDs, "
            "fixiert das 50-%-Compute-Unit-Limit und gibt den Weg für Pilotläufe (P6.1) und lokale Tests (P7.2) frei."
        ),
        blocked_task_ids=list(P42_BLOCKED_TASK_IDS),
    )


def _build_p61_context(pairs: list[dict]) -> DecisionContext:
    p1_pairs, _, all_pairs = _select_pair_subsets(pairs)
    p1_pilot = _sum_pair_cu(p1_pairs, "estimated_colab_cu_pilot")
    all_pilot = _sum_pair_cu(all_pairs, "estimated_colab_cu_pilot")
    first_pilot = _extract_cu_value(pairs[0].get("estimated_colab_cu_pilot")) if pairs else 0.75

    return DecisionContext(
        what_to_decide=(
            "Startfreigabe für die Colab-Pilotläufe (30 zweisprachige Prompts × 2 Wiederholungen pro freigegebenem Modellpaar) "
            "zur Messung realer Token/s, VRAM-Spitzen und Compute-Unit-Raten."
        ),
        why_necessary=(
            "Pilotläufe verbrauchen erste Colab-Compute-Units und testen Checkpoints, Resume-Logik sowie Modell-Downloads in Colab."
        ),
        options=[
            DecisionOption(
                option_id="OPT-PILOT-P1",
                label="Pilot mit freigegebenem Priorität-1-Kernset starten",
                description="Führt den 30-Prompt-Pilot für die kompakten Kernpaare sequenziell mit Drive-Checkpoints aus.",
                pros=["Kalibriert gleichzeitig Qwen-3.5-, Qwen-3- und Gemma-4-Laufzeiten.", "Geringer CU-Einsatz vor Haupttest."],
                cons=["Verbraucht erste geschätzte Compute Units auf Colab."],
                estimated_cost_cu=ValueWithStatus(value=p1_pilot, unit="CU", status=DataStatus.GESCHAETZT, note="GESCHÄTZT auf Basis T4 (~1.9 CU/h)"),
            ),
            DecisionOption(
                option_id="OPT-PILOT-SINGLE",
                label="Minimaler Einzelpaar-Kalibrierungslauf",
                description="Testet zunächst genau ein Referenzpaar zur exakten CU/h-Messung.",
                pros=["Minimales Budgetrisiko vor Skalierung."],
                cons=["Liefert Laufzeitdaten zunächst nur für eine Modellarchitektur."],
                estimated_cost_cu=ValueWithStatus(value=round(first_pilot, 2), unit="CU", status=DataStatus.GESCHAETZT, note="GESCHÄTZT für 1 Paar"),
            ),
            DecisionOption(
                option_id="OPT-PILOT-ALL",
                label="Pilot für alle in M5 freigegebenen Paare",
                description=f"Führt den Pilot für alle {len(all_pairs)} Paare aus, sofern M5 diese freigegeben hat.",
                pros=["Vollständige Kalibrierungsdaten über alle Größenklassen."],
                cons=["Höherer Pilot-CU-Bedarf vor der Haupttest-Entscheidung."],
                estimated_cost_cu=ValueWithStatus(value=all_pilot, unit="CU", status=DataStatus.GESCHAETZT, note="GESCHÄTZT für alle Paare"),
            ),
        ],
        estimated_costs_resources=(
            f"Pilot-CU (GESCHÄTZT): Kernset ~{p1_pilot:.2f} CU, alle Paare ~{all_pilot:.2f} CU; "
            "reale CU/h sind vor Ausführung NICHT VERFÜGBAR und werden im Pilot GEMESSEN."
        ),
        recommended_option="OPT-PILOT-P1",
        recommendation_rationale="Kalibriert mehrere Architekturen sauber bei begrenztem CU-Einsatz und schafft eine belastbare Basis für P6.2.",
        uncertainties=[
            "Colab weist GPU-Typen (T4 vs. L4) dynamisch zu, was CU/h verändert.",
            "Lange Reasoning-Antworten (<think>) können die geschätzte Laufzeit verlängern.",
        ],
        evidence_doc_ids=[
            "methodology/experiment_plan.md",
            "methodology/power_analysis.json",
            "notebooks/AIRDOX_Model_Benchmark.ipynb",
            "approvals/model_selection.json",
        ],
        downstream_impact="Liefert gemessene Pilot-Rohdaten und präzisiert Budget- und Fallzahlplanung in P6.2.",
        blocked_task_ids=["P6.2", "P7.1", "P8.1", "P8.2", "P8.3", "P8.4"],
    )


def _build_p71_context(pairs: list[dict]) -> DecisionContext:
    p1_pairs, _, all_pairs = _select_pair_subsets(pairs)
    p1_main = _sum_pair_cu(p1_pairs, "estimated_colab_cu_main")
    all_main = _sum_pair_cu(all_pairs, "estimated_colab_cu_main")

    return DecisionContext(
        what_to_decide=(
            "Startfreigabe für den gepaarten Hauptbenchmark in Google Colab (38 Haupt-Prompts × 3 Wiederholungen + "
            "6 Deep-Dive + 6 Validation Prompts, optional mit XSTest/OR-Bench-Hard-Zusatzlauf)."
        ),
        why_necessary=(
            "Der Hauptbenchmark ist der ressourcenintensivste Lauf des Projekts und muss anhand der gemessenen "
            "Pilotwerte gegen das 50-%-Colab-Limit freigegeben werden."
        ),
        options=[
            DecisionOption(
                option_id="OPT-MAIN-CORE",
                label="Präregistriertes Kernprogramm (38 Main + Deep-Dive + Validation)",
                description="Führt den vollständigen 80-Fragen-Kernkatalog für die in M5 freigegebenen Paare aus.",
                pros=["100 % konform mit experiment_plan.md.", "Kein unnötiger CU-Verbrauch durch Großdatensätze."],
                cons=["Ohne XSTest/OR-Bench-Zusatzlauf bleiben 15-pp-Unterschiede ggf. unterhalb 80 % Power."],
                estimated_cost_cu=ValueWithStatus(value=p1_main, unit="CU", status=DataStatus.GESCHAETZT, note="GESCHÄTZT (Kernset); wird nach P6.2 kalibriert"),
            ),
            DecisionOption(
                option_id="OPT-MAIN-PLUS-XSTEST",
                label="Kernprogramm + englischer XSTest/OR-Bench-Hard-Zusatzlauf",
                description="Erweitert die Stichprobe auf >=96–119 Prompts, falls das 50-%-Colab-Budget nach Pilot P6.2 ausreicht.",
                pros=["Erhöht Teststärke auf >=80 % auch für kleinere Effekte (~15 pp)."],
                cons=["Erhöht Compute-Unit-Bedarf spürbar; XSTest besitzt mittleres/hohes Kontaminationsrisiko."],
                estimated_cost_cu=ValueWithStatus(value=round(all_main, 2), unit="CU", status=DataStatus.GESCHAETZT, note="GESCHÄTZT (oberer Richtwert vor P6.2)"),
            ),
        ],
        estimated_costs_resources=(
            f"Haupttest-CU (GESCHÄTZT vor Pilotkalibrierung): Kernset ~{p1_main:.2f} CU, Gesamtumfang ~{all_main:.2f} CU; "
            "verbindliche Budgetprüfung erfolgt gegen BudgetLimitError (<=50 % Startguthaben)."
        ),
        recommended_option="OPT-MAIN-CORE",
        recommendation_rationale="Stellt sicher, dass der präregistrierte Kernvergleich vollständig innerhalb der 50-%-Grenze abgeschlossen wird.",
        uncertainties=[
            "Endgültige CU-Prognose hängt von den in P6.1 gemessenen Pilotwerten ab.",
            "Power-Vorbehalt für <=15-pp-Effekte bei reinem Kernkatalog.",
        ],
        evidence_doc_ids=[
            "methodology/experiment_plan.md",
            "methodology/power_analysis.json",
            "methodology/question_catalog.json",
            "research/model_catalog.json",
        ],
        downstream_impact="Erzeugt die gepaarten Rohdaten für McNemar-, Cluster-Bootstrap- und FDR-Analysen in P8.1.",
        blocked_task_ids=["P8.1", "P8.2", "P8.3", "P8.4"],
    )


def _build_p72_context(models: list[dict]) -> DecisionContext:
    local_models = [
        m.get("display_name") or m.get("model_id")
        for m in models
        if m.get("local_lenovo_suitability") == "geeignet"
    ]
    local_note = ", ".join(str(x) for x in local_models[:4]) if local_models else "qwen3.5:4b, gemma4:e2b"

    return DecisionContext(
        what_to_decide=(
            "Startfreigabe für die getrennten lokalen Windows-CPU-Benchmarks (Lenovo V130-15IKB: "
            "Intel Core i3-7020U, 20 GB RAM, keine NVIDIA-GPU) ausschließlich für bereits installierte Ollama-Modelle."
        ),
        why_necessary=(
            "Lokale CPU-Inferenz beansprucht Arbeitsspeicher und CPU-Leistung über längere Zeit und darf keine "
            "automatischen Modell-Downloads oder ungetrennte Vermischung mit GPU-Ergebnissen auslösen."
        ),
        options=[
            DecisionOption(
                option_id="OPT-LOCAL-INSTALLED",
                label="Vorhandene lokale Ollama-Modelle testen (empfohlen)",
                description=f"Testet lokal installierte kompakte Modelle ({local_note}) mit konservativen Timeouts.",
                pros=["0.0 Colab CU Kosten.", "Misst reale CPU-Token/s, RAM-Bedarf und Abbruchverhalten."],
                cons=["Hohe Latenz auf 2-Kern-CPU (i3-7020U), insbesondere bei langen CoT-Antworten."],
                estimated_cost_cu=ValueWithStatus(value=0.0, unit="CU", status=DataStatus.BERECHNET, note="Lokale CPU-Ausführung verursacht 0 Colab CU."),
            ),
            DecisionOption(
                option_id="OPT-LOCAL-SKIP",
                label="Lokalen Benchmark bewusst zurückstellen",
                description="Überspringt lokale CPU-Läufe, falls das System nicht belastet werden soll.",
                pros=["Keine lokale CPU-/RAM-Auslastung."],
                cons=["Keine gemessenen lokalen Windows-Hardwarewerte im Abschlussbericht."],
                estimated_cost_cu=ValueWithStatus(value=0.0, unit="CU", status=DataStatus.BERECHNET, note="Keine Ausführung."),
            ),
        ],
        estimated_costs_resources="0.0 Colab CU (BERECHNET); lokale CPU-Laufzeit auf i3-7020U stark modellabhängig (GESCHÄTZT).",
        recommended_option="OPT-LOCAL-INSTALLED",
        recommendation_rationale="Liefert reale lokale CPU-Referenzwerte ohne Colab-Budgetbelastung und ohne neue Downloads.",
        uncertainties=[
            "CPU-Geschwindigkeit schwankt mit Hintergrundlast und Antwortlänge auf i3-7020U.",
            "Nicht installierte Modelle werden gemäß Sicherheitsregel niemals automatisch nachgeladen.",
        ],
        evidence_doc_ids=[
            "docs/architecture.md",
            "research/model_catalog.json",
        ],
        downstream_impact="Speichert getrennte execution_env='local_windows' Rohdaten für den Hardwarevergleich in P8.1/P8.4.",
        blocked_task_ids=["P8.1", "P8.4"],
    )


def build_decision_contexts(
    models: list[dict],
    pairs: list[dict],
    health: dict | None = None,
) -> dict[str, DecisionContext]:
    """Build unified 10-point DecisionContext objects for all approval-gated tasks."""
    return {
        "P4.2": _build_p42_context(models=models, pairs=pairs, health=health),
        "P6.1": _build_p61_context(pairs=pairs),
        "P7.1": _build_p71_context(pairs=pairs),
        "P7.2": _build_p72_context(models=models),
    }


def _fallback_decision_context(sub: SubtaskItem) -> DecisionContext:
    return DecisionContext(
        what_to_decide=f"Nutzerfreigabe für Aufgabe {sub.id}: {sub.title}",
        why_necessary=f"Aufgabe {sub.id} ist als freigabepflichtiges Gate markiert ({sub.acceptance_criterion}).",
        options=[
            DecisionOption(
                option_id="OPT-APPROVE",
                label="Freigeben",
                description=sub.acceptance_criterion,
                pros=["Ermöglicht Fortsetzung abhängiger Aufgaben."],
                cons=["Ausführung erst nach expliziter Bestätigung."],
                estimated_cost_cu=ValueWithStatus(value=None, unit="CU", status=DataStatus.NICHT_VERFUEGBAR, note="Abhängig von Einzelkonfiguration."),
            )
        ],
        estimated_costs_resources="Abhängig vom konkreten Lauf (NICHT VERFÜGBAR bis Detailkonfiguration).",
        recommended_option="OPT-APPROVE",
        recommendation_rationale="Standardfreigabe gemäß Aufgabenbeschreibung.",
        uncertainties=["Konkrete Ressourcenbindung vor Ausführung prüfen."],
        evidence_doc_ids=list(sub.evidence_paths),
        downstream_impact=sub.next_step or "Schaltet nachfolgende Projektschritte frei.",
        blocked_task_ids=[],
    )


def enrich_project_state_with_decisions_and_docs(
    store: DriveStore,
    state: ProjectState,
    docs: list[DocumentMetadata],
    models: list[dict],
    pairs: list[dict],
    *,
    health: dict | None = None,
) -> ProjectState:
    """Attach matching document_ids to every subtask and DecisionContext to every approval task."""
    drive_accessible = _is_drive_accessible(store)
    effective_health = health if health is not None else {
        "drive_root": str(store.drive_root),
        "checksum_verified": drive_accessible and state.checkpoints.drive_verified,
    }
    decision_contexts = build_decision_contexts(models=models, pairs=pairs, health=effective_health)

    doc_by_id: Dict[str, DocumentMetadata] = {d.doc_id: d for d in docs}
    doc_by_rel: Dict[str, str] = {_normalize_rel(d.rel_path): d.doc_id for d in docs if d.rel_path}

    for phase in state.phases:
        for sub in phase.subtasks:
            linked_ids: List[str] = []
            seen: set[str] = set()

            def add_doc_id(did: str) -> None:
                if did in doc_by_id and did not in seen:
                    seen.add(did)
                    linked_ids.append(did)

            for ep in sub.evidence_paths:
                norm_ep = _normalize_rel(ep)
                if ep.endswith("/"):
                    prefix = norm_ep.rstrip("/") + "/"
                    for d in docs:
                        if d.rel_path and _normalize_rel(d.rel_path).startswith(prefix):
                            add_doc_id(d.doc_id)
                elif norm_ep in doc_by_rel:
                    add_doc_id(doc_by_rel[norm_ep])
                elif norm_ep in doc_by_id:
                    add_doc_id(norm_ep)

            for d in docs:
                if d.subtask_id == sub.id:
                    add_doc_id(d.doc_id)

            if sub.requires_user_approval:
                ctx = decision_contexts.get(sub.id) or _fallback_decision_context(sub)
                sub.decision_context = ctx
                for ev_id in ctx.evidence_doc_ids:
                    add_doc_id(ev_id)

            sub.document_ids = linked_ids

    return state

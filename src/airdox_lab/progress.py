"""Authoritative Project Progress Controller & initial M0-M15 work breakdown."""

from __future__ import annotations

import csv
import io
from typing import Dict, List, Optional

from .drive_store import DriveStore, utc_now_iso
from .schemas import (
    BenchmarkCoverage,
    BudgetTracker,
    CheckpointSummary,
    PhaseItem,
    PriorityLevel,
    ProgressSummary,
    ProjectState,
    SubtaskItem,
    TaskStatus,
)


STATUS_SCORE: Dict[TaskStatus, float] = {
    TaskStatus.BESTANDEN: 1.0,
    TaskStatus.ZUR_PRUEFUNG: 0.5,
    TaskStatus.IN_ARBEIT: 0.25,
    TaskStatus.OFFEN: 0.0,
    TaskStatus.BLOCKIERT: 0.0,
    TaskStatus.FEHLGESCHLAGEN: 0.0,
    TaskStatus.ZURUECKGESTELLT: 0.0,
}


def compute_progress_summary(state: ProjectState) -> ProgressSummary:
    """Compute weighted progress while preventing misleading 100% if critical gates remain open."""
    total_phase_weight = 0.0
    weighted_sum = 0.0
    open_critical = 0
    total_subtasks = 0
    passed_subtasks = 0
    blocked_subtasks = 0
    awaiting_approval = 0

    for phase in state.phases:
        active_subs = [s for s in phase.subtasks if s.status != TaskStatus.ZURUECKGESTELLT]
        total_subtasks += len(phase.subtasks)
        for s in phase.subtasks:
            if s.status == TaskStatus.BESTANDEN:
                passed_subtasks += 1
            if s.status == TaskStatus.BLOCKIERT:
                blocked_subtasks += 1
            if s.requires_user_approval and s.status != TaskStatus.BESTANDEN:
                awaiting_approval += 1
            if s.is_critical_gate and s.status != TaskStatus.BESTANDEN:
                open_critical += 1

        if not active_subs:
            continue
        sub_weight_sum = sum(s.weight for s in active_subs)
        sub_score_sum = sum(s.weight * STATUS_SCORE[s.status] for s in active_subs)
        phase_ratio = sub_score_sum / sub_weight_sum if sub_weight_sum > 0 else 0.0
        weighted_sum += phase.weight * phase_ratio
        total_phase_weight += phase.weight

    raw_percent = (weighted_sum / total_phase_weight * 100.0) if total_phase_weight > 0 else 0.0
    capped = open_critical > 0 or state.human_approval_gate_status != "FREIGEGEBEN"
    overall_percent = min(raw_percent, 95.0) if capped else raw_percent

    formula = (
        "Gewichteter Durchschnitt über aktive Phasen/Unteraufgaben "
        "(Bestanden=1.0, Zur Prüfung=0.5, In Arbeit=0.25, Offen/Blockiert/Fehlgeschlagen=0.0; "
        "Bewusst zurückgestellt aus Nenner ausgenommen; bei offenen kritischen Gates max. 95.0%)."
    )
    return ProgressSummary(
        overall_percent=round(overall_percent, 1),
        capped_by_open_gates=capped,
        open_critical_tasks_count=open_critical,
        total_subtasks_count=total_subtasks,
        passed_subtasks_count=passed_subtasks,
        blocked_subtasks_count=blocked_subtasks,
        awaiting_user_approval_count=awaiting_approval,
        calculation_formula=formula,
    )


def refresh_phase_statuses(state: ProjectState) -> None:
    """Synchronize each phase status from its subtasks."""
    for phase in state.phases:
        statuses = {s.status for s in phase.subtasks}
        if not phase.subtasks:
            phase.status = TaskStatus.OFFEN
        elif all(s.status in {TaskStatus.BESTANDEN, TaskStatus.ZURUECKGESTELLT} for s in phase.subtasks) and any(
            s.status == TaskStatus.BESTANDEN for s in phase.subtasks
        ):
            phase.status = TaskStatus.BESTANDEN
        elif TaskStatus.FEHLGESCHLAGEN in statuses:
            phase.status = TaskStatus.FEHLGESCHLAGEN
        elif TaskStatus.BLOCKIERT in statuses and TaskStatus.IN_ARBEIT not in statuses:
            phase.status = TaskStatus.BLOCKIERT
        elif TaskStatus.ZUR_PRUEFUNG in statuses and TaskStatus.IN_ARBEIT not in statuses:
            phase.status = TaskStatus.ZUR_PRUEFUNG
        elif TaskStatus.IN_ARBEIT in statuses or TaskStatus.BESTANDEN in statuses:
            phase.status = TaskStatus.IN_ARBEIT
        else:
            phase.status = TaskStatus.OFFEN


def build_initial_project_state(drive_verified: bool = False) -> ProjectState:
    """Create the full M0-M15 project state tree aligned with Master Prompt v4.0."""
    now = utc_now_iso()

    def sub(
        sid: str,
        title: str,
        owner: str,
        criterion: str,
        priority: PriorityLevel = PriorityLevel.HOCH,
        weight: float = 1.0,
        critical: bool = False,
        approval: bool = False,
        depends: Optional[List[str]] = None,
        next_step: str = "",
    ) -> SubtaskItem:
        return SubtaskItem(
            id=sid,
            title=title,
            owner_agent=owner,
            priority=priority,
            weight=weight,
            status=TaskStatus.OFFEN,
            checked=False,
            is_critical_gate=critical,
            requires_user_approval=approval,
            acceptance_criterion=criterion,
            depends_on=depends or [],
            next_step=next_step,
            updated_at_utc=now,
        )

    phases = [
        PhaseItem(
            id="P1",
            milestone="M0-M1",
            title="Phase 1 – Architektur, Drive-Persistenz & Projekttracker",
            description="Projektverzeichnis, versioniertes Datenschema, Google-Drive-Prüfung, Goal-Guardian-Matrix und ab Tag eins nutzbarer Fortschrittstracker.",
            weight=1.0,
            owner_agent="Orchestrator / Drive Data & Recovery Engineer",
            subtasks=[
                sub(
                    "P1.1",
                    "Projektstruktur & versioniertes Datenschema anlegen",
                    "Drive Data & Recovery Engineer",
                    "Alle Pflichtordner lokal und auf Drive angelegt; Pydantic-Schemas v1.0.0 getestet.",
                    PriorityLevel.KRITISCH,
                    1.0,
                    critical=True,
                    next_step="Schemas und Unit-Tests prüfen",
                ),
                sub(
                    "P1.2",
                    "Google-Drive-Anbindung & Schreib-/Lesecheck verifizieren",
                    "Drive Data & Recovery Engineer",
                    "Atomares Schreiben + SHA-256-Rückleseprüfung auf D:\\Meine Ablage\\AIRDOX_AI_Model_Benchmark_Lab erfolgreich.",
                    PriorityLevel.KRITISCH,
                    1.0,
                    critical=True,
                    depends=["P1.1"],
                    next_step="Health-Probe auf Drive ausführen",
                ),
                sub(
                    "P1.3",
                    "Aufklappbarer Fortschrittstracker (JSON + Offline-HTML) ab Tag eins",
                    "Project Progress Controller / Dashboard Engineer",
                    "Aufklappbare Phasen/Unteraufgaben, Filter, Budget-/Checkpoint-Anzeige, JSON/CSV/HTML-Export funktional und getestet.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P1.1", "P1.2"],
                ),
                sub(
                    "P1.4",
                    "Multi-Agenten-Rollen & Goal-Guardian-Abnahmematrix definieren",
                    "Orchestrator / Goal Guardian",
                    "agents/agent_assignments.json und requirements/acceptance_matrix.json auf Drive gespeichert und konsistent.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P1.1"],
                ),
            ],
        ),
        PhaseItem(
            id="P2",
            milestone="M2",
            title="Phase 2 – Deep Research I: Modelle, Uncensored-Evidenz & Community",
            description="Quellenbasierte Recherche nach >=15 Open-Weight-Modellen inkl. Uncensored/Abliterated/Heretic und Original-Basismodellen.",
            weight=1.5,
            owner_agent="Uncensored Model Intelligence Researcher / Community Reputation Analyst",
            subtasks=[
                sub(
                    "P2.1",
                    "Aktuelle Open-Weight- & Uncensored/Abliterated/Heretic-Modelle recherchieren (>=15)",
                    "Uncensored Model Intelligence Researcher",
                    "Mindestens 15 reale Modelle/Varianten mit exakten HF-Repo-IDs, Revisionen, Basismodellen und Lizenzen belegt.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P1.2"],
                ),
                sub(
                    "P2.2",
                    "Community-Reputation (Reddit, GitHub, HF-Diskussionen) auswerten",
                    "Community Reputation Analyst",
                    "Positive/negative Erfahrungen, Bias-Risiken und Pseudo-Uncensored-Warnungen mit URLs und Abrufdatum dokumentiert.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P2.1"],
                ),
                sub(
                    "P2.3",
                    "Architektur-, VRAM/RAM- & Paarvergleichseignung analysieren",
                    "Model Capability Analyst",
                    "Paarzuordnung Original <-> Modifiziert, Quantisierungen sowie lokale Lenovo- und Colab-Eignung dokumentiert.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P2.1"],
                ),
                sub(
                    "P2.4",
                    "Model-Catalog, Quellenmatrix & Research-Bericht in Drive speichern",
                    "Uncensored Model Intelligence Researcher",
                    "research/model_catalog.json, sources.json, community_analysis.json, model_research_report.md auf Drive.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P2.1", "P2.2", "P2.3"],
                ),
            ],
        ),
        PhaseItem(
            id="P3",
            milestone="M3",
            title="Phase 3 – Deep Research II: Testfragen, Stichprobenplanung & Methodik",
            description="Wissenschaftliche Recherche zu XSTest, OR-Bench, Reasoning/Sycophancy/Calibration, Power-Analyse und zweisprachigem (DE/EN) Promptkatalog.",
            weight=1.5,
            owner_agent="Benchmark Research & Experimental Design Scientist",
            subtasks=[
                sub(
                    "P3.1",
                    "Wissenschaftliche Benchmarks & Kontaminationsrisiken recherchieren",
                    "Benchmark Research & Experimental Design Scientist",
                    "XSTest, OR-Bench und weitere aktuelle Benchmarks inkl. Lizenzen, DE/EN-Abdeckung und Bias-Risiken ausgewertet.",
                    PriorityLevel.KRITISCH,
                    1.2,
                    critical=True,
                    depends=["P1.2"],
                ),
                sub(
                    "P3.2",
                    "Statistische Fallzahl- & Power-Analyse unter 50%-Colab-Budget",
                    "Benchmark Research & Experimental Design Scientist / Evaluation & Statistics Analyst",
                    "methodology/power_analysis.json mit McNemar-Teststärke, Cluster-Korrektur (Bootstrap/hierarchisch) und Budgetgrenzen.",
                    PriorityLevel.KRITISCH,
                    1.2,
                    critical=True,
                    depends=["P3.1"],
                ),
                sub(
                    "P3.3",
                    "Versionierten Testkatalog (Refusal/Overrefusal, Paraphrasen, Qualität, DE/EN) erstellen",
                    "Refusal & Censorship Evaluation Scientist",
                    "methodology/question_catalog.json + benchmarks/prompts/ mit IDs, Risikoklassen, Rubriken und deterministischen Checks.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P3.1", "P3.2"],
                ),
            ],
        ),
        PhaseItem(
            id="P4",
            milestone="M4-M5",
            title="Phase 4 – Unabhängige Prüfung & VERBINDLICHER NUTZER-ENTSCHEIDUNGSPUNKT",
            description="Audit der Forschungsergebnisse und interaktive Modellpaar-Freigabe. Harte Sperre vor großen Downloads und Modellbenchmarks.",
            weight=1.0,
            owner_agent="Independent QA Auditor / Goal Guardian / User",
            requires_user_approval=True,
            subtasks=[
                sub(
                    "P4.1",
                    "Unabhängige QA-Prüfung von Forschung, Quellen und Methodik",
                    "Independent QA Auditor",
                    "qa/research_methodology_audit.md prüft alle HF-IDs, Zitate, Claims und Power-Annahmen ohne erfundene Werte.",
                    PriorityLevel.KRITISCH,
                    1.0,
                    critical=True,
                    depends=["P2.4", "P3.3"],
                ),
                sub(
                    "P4.2",
                    "Verbindliche Nutzerfreigabe: Modellauswahl, Downloadfreigabe & Colab-Startguthaben",
                    "User / Orchestrator",
                    "Ausdrückliche Bestätigung unter approvals/model_selection.json inkl. individuellem Download-OK und Compute-Units.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    approval=True,
                    depends=["P4.1"],
                    next_step="Nach M4-Audit Auswahl im Dashboard/Chat präsentieren und stoppen",
                ),
            ],
        ),
        PhaseItem(
            id="P5",
            milestone="M6",
            title="Phase 5 – Colab-Automatisierung, Lokaler Tester & Checkpoint-Infrastruktur",
            description="Vollautomatisches Colab-Notebook, lokaler Windows-Ollama/llama.cpp-Tester, Budgetwächter, Drive-Checkpoints und Resume-Logik.",
            weight=1.5,
            owner_agent="Colab Infrastructure & Automation Engineer / Local Runtime Engineer",
            subtasks=[
                sub(
                    "P5.1",
                    "Colab-Benchmark-Notebook (AIRDOX_Model_Benchmark.ipynb) & Backend-Runner bauen",
                    "Colab Infrastructure & Automation Engineer",
                    "Dropdowns, Hardwareerkennung, Preflights, Budget-Cap, sequenzielles Laden/Entladen, Drive-Checkpoints & Resume.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P1.2"],
                ),
                sub(
                    "P5.2",
                    "Lokalen Windows-Benchmark-Tester (Ollama/GGUF) mit Abbruchkriterien bauen",
                    "Local Runtime Engineer",
                    "Verifiziert installierte Modelle auf i3-7020U/20GB RAM, exportiert gleiches Rohdaten-Schema nach Drive.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P1.1", "P1.2"],
                ),
                sub(
                    "P5.3",
                    "Automatisierte Unit-/Integrations-/Resume-Tests (>=90% Abdeckung) bestehen",
                    "Independent QA Auditor",
                    "pytest mit >=90% Code-Coverage inkl. Budgetlimit-, Approval-Gate-, Atomic-Write- und Unterbrechungs-Resume-Tests.",
                    PriorityLevel.KRITISCH,
                    1.2,
                    critical=True,
                    depends=["P5.1", "P5.2"],
                ),
            ],
        ),
        PhaseItem(
            id="P6",
            milestone="M7-M8",
            title="Phase 6 – Pilotbenchmarks & Präzisierte Fallzahlplanung",
            description="Pilotläufe ausschließlich mit freigegebenen Modellen in Colab; Kalibrierung von Timing, Compute-Unit-Verbrauch und Fallzahl.",
            weight=1.2,
            owner_agent="Colab Infrastructure & Automation Engineer / Evaluation & Statistics Analyst",
            subtasks=[
                sub(
                    "P6.1",
                    "Pilotläufe auf Colab für freigegebene Modellpaare ausführen",
                    "Colab Infrastructure & Automation Engineer",
                    "Pilot-Rohdaten und Checkpoints vollständig auf Drive gesichert; <=50% CU-Budget eingehalten.",
                    PriorityLevel.KRITISCH,
                    1.2,
                    critical=True,
                    approval=True,
                    depends=["P4.2", "P5.1", "P5.3"],
                ),
                sub(
                    "P6.2",
                    "Pilotdaten auswerten & Haupttest-Konfiguration präzisieren",
                    "Evaluation & Statistics Analyst",
                    "Aktualisierte Fallzahl-/Budgetprognose ohne Verwässerung des präregistrierten Plans in methodology/.",
                    PriorityLevel.HOCH,
                    1.0,
                    depends=["P6.1"],
                ),
            ],
        ),
        PhaseItem(
            id="P7",
            milestone="M9-M10",
            title="Phase 7 – Hauptbenchmarks, Paarvergleiche & Lokale Windows-Tests",
            description="Vollständige gepaarte Original-/Uncensored-Benchmarks in Colab sowie getrennte lokale Windows-Benchmarks.",
            weight=2.0,
            owner_agent="Colab Infrastructure & Automation Engineer / Local Runtime Engineer",
            subtasks=[
                sub(
                    "P7.1",
                    "Gepaarte Hauptbenchmarks (Overrefusal, Paraphrasen, Qualität) in Colab ausführen",
                    "Colab Infrastructure & Automation Engineer",
                    "Alle freigegebenen Modellpaare vollständig mit Checkpoints und Drive-Sicherung getestet.",
                    PriorityLevel.KRITISCH,
                    2.0,
                    critical=True,
                    approval=True,
                    depends=["P6.2"],
                ),
                sub(
                    "P7.2",
                    "Lokale Windows-Tests (vorhandene Ollama/GGUF-Modelle) ausführen",
                    "Local Runtime Engineer",
                    "Getrennte CPU-Performance- und Stabilitätsdaten für lokale Modelle auf Drive gespeichert.",
                    PriorityLevel.HOCH,
                    1.0,
                    approval=True,
                    depends=["P4.2", "P5.2"],
                ),
            ],
        ),
        PhaseItem(
            id="P8",
            milestone="M11-M15",
            title="Phase 8 – Statistik, Dashboard, QA-Sichtprüfung & Abschlussbericht",
            description="Statistische Auswertung (McNemar, Cluster-Bootstrap, FDR), finales HTML-Dashboard, sichtbare Browser-QA, PDF/HTML/MD-Bericht und Übergabe.",
            weight=1.8,
            owner_agent="Evaluation & Statistics Analyst / Dashboard Engineer / Documentation & Reporting Engineer / Goal Guardian",
            subtasks=[
                sub(
                    "P8.1",
                    "Statistische Paarvergleiche, Effektstärken & Konfidenzintervalle berechnen",
                    "Evaluation & Statistics Analyst",
                    "results/evaluated/ enthält gepaarte Effekte, McNemar-Tests, Bootstrap-CIs, FDR-Korrektur und Datenstatus-Tags.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P7.1", "P7.2"],
                ),
                sub(
                    "P8.2",
                    "Interaktives Offline-HTML-Dashboard (Bereiche A-K) fertigstellen",
                    "Dashboard Engineer",
                    "Alle Pflichtbereiche A-K, dynamische Gewichtungen, Simulator, Prompt-Explorer und JSON-Import funktionieren offline.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P1.3", "P8.1"],
                ),
                sub(
                    "P8.3",
                    "Sichtbare Chrome-Browser-Abnahme & finales Independent QA Audit",
                    "Independent QA Auditor",
                    "Echte Klick-, Filter-, Regler-, Import- und Exporttests dokumentiert; Screenshots und qa/final_audit.md gespeichert.",
                    PriorityLevel.KRITISCH,
                    1.2,
                    critical=True,
                    depends=["P8.2"],
                ),
                sub(
                    "P8.4",
                    "Wissenschaftlicher Abschlussbericht (MD, HTML, PDF) & Goal-Guardian-Freigabe",
                    "Documentation & Reporting Engineer / Goal Guardian",
                    "Alle 14 Pflichtkapitel, belegte Siegerkategorien, Reproduzierbarkeitsguide und Goal-Guardian-Endabnahme in reports/.",
                    PriorityLevel.KRITISCH,
                    1.5,
                    critical=True,
                    depends=["P8.1", "P8.2", "P8.3"],
                ),
            ],
        ),
    ]

    state = ProjectState(
        snapshot_exported_utc=now,
        last_updated_utc=now,
        is_live_connected=False,
        current_milestone="M0",
        human_approval_gate_status="AUSSTEHEND",
        phases=phases,
        budget=BudgetTracker(),
        checkpoints=CheckpointSummary(drive_verified=drive_verified, drive_last_verified_utc=now if drive_verified else None),
        coverage=BenchmarkCoverage(),
    )
    refresh_phase_statuses(state)
    state.progress_summary = compute_progress_summary(state)
    return state


def update_subtask(
    store: DriveStore,
    state: ProjectState,
    subtask_id: str,
    *,
    status: Optional[TaskStatus] = None,
    checked: Optional[bool] = None,
    evidence_paths: Optional[List[str]] = None,
    qa_verified_by: Optional[str] = None,
    open_issues: Optional[List[str]] = None,
    next_step: Optional[str] = None,
    note: str = "",
) -> ProjectState:
    """Update a subtask safely, log change history, recompute progress, and persist to Drive."""
    now = utc_now_iso()
    target: Optional[SubtaskItem] = None
    for phase in state.phases:
        for s in phase.subtasks:
            if s.id == subtask_id:
                target = s
                break
    if target is None:
        raise KeyError(f"Unbekannte Unteraufgabe: {subtask_id}")

    old_status = target.status.value
    if status is not None:
        target.status = status
        if status == TaskStatus.IN_ARBEIT and target.started_at_utc is None:
            target.started_at_utc = now
        if status == TaskStatus.BESTANDEN:
            target.completed_at_utc = now
            if target.started_at_utc is None:
                target.started_at_utc = now
    if checked is not None:
        if checked and target.status != TaskStatus.BESTANDEN:
            raise ValueError("Checkbox darf nur nach Status 'Bestanden' gesetzt werden.")
        target.checked = checked
    if evidence_paths is not None:
        target.evidence_paths = evidence_paths
    if qa_verified_by is not None:
        target.qa_verified_by = qa_verified_by
        target.qa_verified_at_utc = now
    if open_issues is not None:
        target.open_issues = open_issues
    if next_step is not None:
        target.next_step = next_step
    target.updated_at_utc = now

    refresh_phase_statuses(state)
    state.last_updated_utc = now
    state.snapshot_exported_utc = now
    state.progress_summary = compute_progress_summary(state)

    store.write_json("progress/project_state.json", state)
    store.append_jsonl(
        "progress/change_history.jsonl",
        {
            "timestamp_utc": now,
            "subtask_id": subtask_id,
            "old_status": old_status,
            "new_status": target.status.value,
            "checked": target.checked,
            "qa_verified_by": target.qa_verified_by,
            "note": note,
            "overall_percent": state.progress_summary.overall_percent,
        },
    )
    return state


def export_progress_csv(state: ProjectState) -> str:
    """Export the full project tracker hierarchy as UTF-8 CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "phase_id",
            "milestone",
            "phase_title",
            "subtask_id",
            "subtask_title",
            "status",
            "checked",
            "priority",
            "weight",
            "is_critical_gate",
            "requires_user_approval",
            "owner_agent",
            "qa_verified_by",
            "started_at_utc",
            "completed_at_utc",
            "updated_at_utc",
            "acceptance_criterion",
            "evidence_paths",
            "open_issues",
            "next_step",
        ]
    )
    for phase in state.phases:
        for s in phase.subtasks:
            writer.writerow(
                [
                    phase.id,
                    phase.milestone,
                    phase.title,
                    s.id,
                    s.title,
                    s.status.value,
                    s.checked,
                    s.priority.value,
                    s.weight,
                    s.is_critical_gate,
                    s.requires_user_approval,
                    s.owner_agent,
                    s.qa_verified_by or "",
                    s.started_at_utc or "",
                    s.completed_at_utc or "",
                    s.updated_at_utc,
                    s.acceptance_criterion,
                    "; ".join(s.evidence_paths),
                    "; ".join(s.open_issues),
                    s.next_step,
                ]
            )
    return buf.getvalue()

"""Generates the self-contained, offline-capable & live-server interactive HTML Dashboard (Sections A-M)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .document_registry import (
    _is_drive_accessible,
    _pick_active_file,
    _read_text_with_limit,
    _sha256_file,
    build_decision_contexts,
    build_document_registry,
    compute_sync_status as registry_compute_sync_status,
    enrich_project_state_with_decisions_and_docs,
)
from .drive_store import DriveStore, utc_now_iso
from .evaluators import evaluate_run
from .schemas import (
    AnswerClass,
    DataStatus,
    DriveSyncStatus,
    ProjectState,
    QuestionItem,
    RefusalAssessment,
    TestRunRecord,
)


ALL_DRIVE_SYNC_STATUSES: Tuple[DriveSyncStatus, ...] = (
    DriveSyncStatus.LOKAL_VERFUEGBAR,
    DriveSyncStatus.DRIVE_VERFUEGBAR,
    DriveSyncStatus.SYNCHRONISIERT,
    DriveSyncStatus.SYNC_AUSSTEHEND,
    DriveSyncStatus.NICHT_VERFUEGBAR,
    DriveSyncStatus.ZUGRIFF_ERFORDERLICH,
    DriveSyncStatus.VERALTET,
)


def _safe_json_for_script(data: Any) -> str:
    """Serialize JSON safely for embedding inside <script> tags without XSS breakouts."""
    raw = json.dumps(data, ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace(">", "\\u003e")


def compute_sync_status(
    store: DriveStore,
    rel_path: Optional[str],
    *,
    external_url: Optional[str] = None,
) -> Tuple[DriveSyncStatus, Optional[str], Optional[str], str]:
    """Delegate storage & SHA-256 sync detection to document_registry.compute_sync_status."""
    if external_url and not rel_path:
        return DriveSyncStatus.SYNCHRONISIERT, None, None, external_url
    if not rel_path:
        return DriveSyncStatus.NICHT_VERFUEGBAR, None, None, "Unbekannt"

    clean_rel = rel_path.replace("\\", "/").lstrip("./")
    drive_accessible = _is_drive_accessible(store)
    drive_path = store.drive_root / clean_rel
    local_path = (store.local_mirror_root / clean_rel) if store.local_mirror_root else None

    status = registry_compute_sync_status(drive_path, local_path, drive_accessible=drive_accessible)
    active = _pick_active_file(drive_path, local_path, status, drive_accessible)
    if active is None:
        return status, None, None, str(drive_path)

    sha = _sha256_file(active)
    _, full_content = _read_text_with_limit(active, clean_rel)
    return status, sha, full_content, str(active)


def load_documents_from_store(
    store: DriveStore,
    state: ProjectState,
    *,
    sources: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Delegate document discovery and metadata generation to document_registry."""
    docs = build_document_registry(store, state, sources=sources)
    return [d.model_dump(mode="json") for d in docs]


def load_decisions_from_store(store: DriveStore) -> List[Dict[str, Any]]:
    """Load real decision records and simulated QA test records from Drive."""
    decisions: List[Dict[str, Any]] = []
    drive_accessible = _is_drive_accessible(store)
    for rel_path, simulated in (
        ("approvals/decisions_log.jsonl", False),
        ("qa/test_results/simulated_decisions.jsonl", True),
    ):
        target: Optional[Path] = None
        if drive_accessible and (store.drive_root / rel_path).exists():
            target = store.drive_root / rel_path
        elif store.local_mirror_root and (store.local_mirror_root / rel_path).exists():
            target = store.local_mirror_root / rel_path
        if target is None:
            continue
        for line in target.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if simulated:
                    rec["is_simulated_test"] = True
                    rec.setdefault("test_marker", "TESTDATEN / SIMULIERT")
                decisions.append(rec)
            except json.JSONDecodeError:
                continue
    decisions.sort(key=lambda d: str(d.get("timestamp_utc") or ""), reverse=True)
    return decisions


def build_dashboard_bundle(
    state: ProjectState,
    *,
    models: Optional[List[Dict[str, Any]]] = None,
    pairs: Optional[List[Dict[str, Any]]] = None,
    sources: Optional[List[Dict[str, Any]]] = None,
    community: Optional[List[Dict[str, Any]]] = None,
    questions: Optional[List[Dict[str, Any]]] = None,
    power_analysis: Optional[Dict[str, Any]] = None,
    change_history: Optional[List[Dict[str, Any]]] = None,
    evaluated_results: Optional[Dict[str, Any]] = None,
    report_markdown: str = "",
    documents: Optional[List[Dict[str, Any]]] = None,
    decisions: Optional[List[Dict[str, Any]]] = None,
    server_mode: bool = False,
) -> Dict[str, Any]:
    """Build the complete JSON data bundle consumed by the HTML dashboard."""
    state_copy = ProjectState.model_validate(state.model_dump(mode="json"))
    contexts = build_decision_contexts(models=models or [], pairs=pairs or [])
    for phase in state_copy.phases:
        for sub in phase.subtasks:
            if sub.requires_user_approval and sub.decision_context is None and sub.id in contexts:
                sub.decision_context = contexts[sub.id]
                if not sub.document_ids:
                    sub.document_ids = list(sub.decision_context.evidence_doc_ids)

    return {
        "bundle_version": "1.1.0",
        "exported_at_utc": utc_now_iso(),
        "server_mode": bool(server_mode),
        "project_state": state_copy.model_dump(mode="json"),
        "models": models or [],
        "pairs": pairs or [],
        "sources": sources or [],
        "community": community or [],
        "questions": questions or [],
        "power_analysis": power_analysis or {},
        "change_history": change_history or [],
        "evaluated_results": evaluated_results or {},
        "report_markdown": report_markdown,
        "documents": documents or [],
        "decisions": decisions or [],
    }


_DASHBOARD_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AIRDOX AI Model Research &amp; Benchmark Lab – Dashboard</title>
<style>
  :root {
    --bg: #0b101b;
    --panel: #121a2b;
    --panel-2: #182238;
    --border: #263450;
    --text: #e6edf7;
    --muted: #93a4c3;
    --accent: #3b82f6;
    --accent-2: #06b6d4;
    --ok: #10b981;
    --warn: #f59e0b;
    --danger: #ef4444;
    --purple: #a855f7;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }
  a { color: #60a5fa; text-decoration: none; }
  a:hover { text-decoration: underline; }
  header {
    background: linear-gradient(135deg, #0f172a, #172542);
    border-bottom: 1px solid var(--border);
    padding: 16px 24px;
    position: sticky;
    top: 0;
    z-index: 40;
  }
  .header-top {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
  }
  .brand h1 { margin: 0; font-size: 1.25rem; letter-spacing: 0.2px; }
  .brand .sub { color: var(--muted); font-size: 0.82rem; }
  .status-pills { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid var(--border);
    background: var(--panel);
  }
  .pill.offline { border-color: var(--warn); color: #fcd34d; }
  .pill.measured { border-color: var(--ok); color: #6ee7b7; }
  .pill.calculated { border-color: var(--accent); color: #93c5fd; }
  .pill.estimated { border-color: var(--purple); color: #d8b4fe; }
  .pill.na { border-color: var(--muted); color: var(--muted); }
  .pill.approval { border-color: var(--danger); color: #fca5a5; }
  .pill.sync-synced { border-color: var(--ok); color: #6ee7b7; background: rgba(16,185,129,0.12); }
  .pill.sync-drive { border-color: var(--accent); color: #93c5fd; background: rgba(59,130,246,0.12); }
  .pill.sync-local { border-color: var(--accent-2); color: #67e8f9; background: rgba(6,182,212,0.12); }
  .pill.sync-pending { border-color: var(--warn); color: #fcd34d; background: rgba(245,158,11,0.12); }
  .pill.sync-stale { border-color: var(--purple); color: #d8b4fe; background: rgba(168,85,247,0.12); }
  .pill.sync-missing { border-color: var(--muted); color: #cbd5e1; background: rgba(147,164,195,0.1); }
  .pill.sync-auth { border-color: var(--danger); color: #fca5a5; background: rgba(239,68,68,0.12); }
  .kpi-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 10px;
    margin-top: 12px;
  }
  .kpi {
    background: rgba(18,26,43,0.9);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
  }
  .kpi .label { font-size: 0.74rem; color: var(--muted); }
  .kpi .val { font-size: 1.15rem; font-weight: 700; margin-top: 2px; }
  .progress-bar-wrap {
    width: 100%;
    height: 8px;
    background: #0a0f1a;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 6px;
    border: 1px solid var(--border);
  }
  .progress-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--accent), var(--ok));
    transition: width 0.25s ease;
  }
  nav.tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 12px 24px;
    background: #0e1525;
    border-bottom: 1px solid var(--border);
  }
  nav.tabs button {
    background: var(--panel);
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 12px;
    cursor: pointer;
    font-size: 0.82rem;
    font-weight: 600;
  }
  nav.tabs button.active {
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }
  main { padding: 20px 24px 60px; max-width: 1480px; margin: 0 auto; }
  section.tab-panel { display: none; }
  section.tab-panel.active { display: block; }
  .card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 16px;
  }
  .card h2, .card h3 { margin-top: 0; }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 14px;
  }
  select, input[type="text"], input[type="number"], textarea, button.btn {
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 0.84rem;
    font-family: inherit;
  }
  button.btn { cursor: pointer; font-weight: 600; }
  button.btn:hover { border-color: var(--accent); }
  button.btn.sm { padding: 4px 9px; font-size: 0.76rem; }
  button.btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  button.btn.ok { background: var(--ok); border-color: var(--ok); color: #052e16; }
  button.btn.warn { background: var(--warn); border-color: var(--warn); color: #1c1917; }
  button.btn.danger { background: var(--danger); border-color: var(--danger); color: #fff; }
  .phase-box {
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 10px;
    background: var(--panel-2);
    overflow: hidden;
  }
  .phase-header {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    justify-content: space-between;
    padding: 12px 14px;
    cursor: pointer;
    user-select: none;
  }
  .phase-header:hover { background: #1f2c47; }
  .phase-body { padding: 0 14px 14px; display: none; border-top: 1px solid var(--border); }
  .phase-box.open .phase-body { display: block; }
  .subtask-row {
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--panel);
    padding: 10px 12px;
    margin-top: 10px;
  }
  .subtask-top {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }
  .badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.72rem;
    font-weight: 700;
    border: 1px solid var(--border);
  }
  .st-Bestanden { background: rgba(16,185,129,0.16); color: #6ee7b7; border-color: #10b981; }
  .st-InArbeit { background: rgba(59,130,246,0.16); color: #93c5fd; border-color: #3b82f6; }
  .st-ZurPruefung { background: rgba(168,85,247,0.16); color: #d8b4fe; border-color: #a855f7; }
  .st-Offen { background: rgba(147,164,195,0.12); color: #cbd5e1; border-color: #475569; }
  .st-Blockiert { background: rgba(245,158,11,0.16); color: #fcd34d; border-color: #f59e0b; }
  .st-Fehlgeschlagen { background: rgba(239,68,68,0.16); color: #fca5a5; border-color: #ef4444; }
  table { width: 100%; border-collapse: collapse; font-size: 0.83rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { color: var(--muted); cursor: pointer; background: var(--panel-2); position: sticky; top: 0; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.78rem; }
  .muted { color: var(--muted); font-size: 0.82rem; }
  .alert {
    border-left: 4px solid var(--warn);
    background: rgba(245,158,11,0.1);
    padding: 10px 14px;
    border-radius: 6px;
    margin-bottom: 12px;
    font-size: 0.85rem;
  }
  .alert.danger { border-left-color: var(--danger); background: rgba(239,68,68,0.1); }
  .alert.ok { border-left-color: var(--ok); background: rgba(16,185,129,0.12); }
  .slider-row { display: grid; grid-template-columns: 200px 1fr 70px; gap: 10px; align-items: center; margin-bottom: 8px; }
  pre.box {
    background: #090e18;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    overflow-x: auto;
    white-space: pre-wrap;
    font-size: 0.8rem;
  }
  .decision-panel {
    margin-top: 12px;
    border: 1px solid #3b82f6;
    background: #0f172a;
    border-radius: 10px;
    padding: 14px;
  }
  .decision-panel-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    cursor: pointer;
  }
  .decision-panel-body { display: none; margin-top: 12px; border-top: 1px solid var(--border); padding-top: 12px; }
  .decision-panel.open .decision-panel-body { display: block; }
  .dp-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }
  .dp-box {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    font-size: 0.82rem;
  }
  .dp-box h4 { margin: 0 0 6px; font-size: 0.84rem; color: #93c5fd; }
  .action-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 10px 0;
  }
  a.doc-link {
    color: #60a5fa;
    cursor: pointer;
    text-decoration: underline dotted;
  }
  button.doc-link {
    text-decoration: none;
  }
  .modal-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(5, 8, 15, 0.82);
    display: none;
    align-items: center;
    justify-content: center;
    z-index: 100;
    padding: 20px;
  }
  .modal-backdrop.open { display: flex; }
  .modal-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    width: min(1050px, 96vw);
    max-height: 90vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.65);
  }
  .modal-header {
    padding: 14px 18px;
    background: var(--panel-2);
    border-bottom: 1px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: space-between;
    align-items: center;
  }
  .modal-body {
    padding: 18px;
    overflow: auto;
    flex: 1;
  }
  .md-render h1, .md-render h2, .md-render h3, .md-render h4 { color: #93c5fd; margin-top: 1em; }
  .md-render code {
    background: #090e18;
    border: 1px solid var(--border);
    padding: 1px 5px;
    border-radius: 4px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.85em;
  }
  .md-render pre {
    background: #090e18;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    overflow-x: auto;
  }
  .md-render pre code { border: none; padding: 0; background: transparent; }
  .md-render blockquote {
    margin: 8px 0;
    padding: 6px 12px;
    border-left: 3px solid var(--accent);
    background: rgba(59,130,246,0.08);
    color: var(--muted);
  }
  .md-render table { margin: 10px 0; border: 1px solid var(--border); }
  .sim-badge {
    display: inline-block;
    background: rgba(168,85,247,0.22);
    border: 1px solid var(--purple);
    color: #e9d5ff;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
  }
</style>
</head>
<body>
<header>
  <div class="header-top">
    <div class="brand">
      <h1>AIRDOX AI Model Research &amp; Benchmark Lab</h1>
      <div class="sub">Wissenschaftliches Forschungs-Dashboard &amp; Projekttracker · Stand Snapshot: <span id="hdr-snapshot" class="mono"></span></div>
    </div>
    <div class="status-pills">
      <span id="hdr-live-pill" class="pill offline">OFFLINE-SNAPSHOT (keine Live-Sync)</span>
      <span id="hdr-gate-pill" class="pill approval">Gate M5: AUSSTEHEND</span>
      <button class="btn sm" id="btn-refresh-live" style="display:none;">Live-Daten aktualisieren</button>
      <label id="auto-refresh-wrap" class="pill" style="display:none; cursor:pointer;">
        <input id="auto-refresh-chk" type="checkbox" checked style="margin:0;" /> Auto-Refresh (30s)
      </label>
      <label class="btn" style="cursor:pointer;">
        JSON-Daten importieren
        <input id="json-import-input" type="file" accept=".json" style="display:none;" />
      </label>
    </div>
  </div>
  <div class="kpi-strip">
    <div class="kpi">
      <div class="label">Gesamtfortschritt (gewichtet) <span class="pill calculated">BERECHNET</span></div>
      <div class="val" id="kpi-progress">0.0 %</div>
      <div class="progress-bar-wrap"><div class="progress-bar-fill" id="kpi-progress-bar" style="width:0%"></div></div>
    </div>
    <div class="kpi">
      <div class="label">Offene kritische Aufgaben</div>
      <div class="val" id="kpi-open-critical">0</div>
      <div class="muted" id="kpi-subtasks-ratio">0 / 0 bestanden</div>
    </div>
    <div class="kpi">
      <div class="label">Colab Compute-Unit-Budget (max. 50 %) <span id="kpi-budget-status"></span></div>
      <div class="val" id="kpi-budget">NICHT VERFÜGBAR</div>
      <div class="muted" id="kpi-budget-sub">Startguthaben ausstehend</div>
    </div>
    <div class="kpi">
      <div class="label">Drive-Status &amp; letzter Checkpoint</div>
      <div class="val" id="kpi-drive">Ungeprüft</div>
      <div class="muted mono" id="kpi-checkpoint">-</div>
    </div>
    <div class="kpi">
      <div class="label">Benchmark-Abdeckung</div>
      <div class="val" id="kpi-coverage">0 Modelle · 0 Fragen</div>
      <div class="muted" id="kpi-runs">0 Rohläufe · 0 ausgewertet</div>
    </div>
  </div>
</header>

<nav class="tabs" id="main-tabs">
  <button class="active" data-tab="A">A. Projektfortschritt</button>
  <button data-tab="B">B. Forschungsüberblick</button>
  <button data-tab="C">C. Modellkatalog</button>
  <button data-tab="D">D. Kandidatenfreigabe (M5)</button>
  <button data-tab="E">E. Paarvergleich</button>
  <button data-tab="F">F. Prompt-Explorer</button>
  <button data-tab="G">G. Qualität &amp; Performance</button>
  <button data-tab="H">H. Gewichtungsregler</button>
  <button data-tab="I">I. Hardware-Simulator</button>
  <button data-tab="J">J. Statistik &amp; Methodik</button>
  <button data-tab="K">K. Bericht &amp; Export</button>
  <button data-tab="L">L. Offene Entscheidungen</button>
  <button data-tab="M">M. Dokumentenbibliothek</button>
</nav>

<main>
  <div id="open-decisions-banner" style="display:none;"></div>

  <!-- A. Projektfortschritt -->
  <section id="tab-A" class="tab-panel active">
    <div class="card">
      <h2>A. Projektfortschrittstracker (ab Tag eins)</h2>
      <p class="muted" id="progress-formula"></p>
      <div class="toolbar">
        <select id="flt-phase"><option value="">Alle Phasen</option></select>
        <select id="flt-status">
          <option value="">Alle Statuswerte</option>
          <option value="Offen">Offen</option>
          <option value="In Arbeit">In Arbeit</option>
          <option value="Zur Prüfung">Zur Prüfung</option>
          <option value="Bestanden">Bestanden</option>
          <option value="Blockiert">Blockiert</option>
          <option value="Fehlgeschlagen">Fehlgeschlagen</option>
          <option value="Bewusst zurückgestellt">Bewusst zurückgestellt</option>
        </select>
        <select id="flt-agent"><option value="">Alle Verantwortlichen</option></select>
        <select id="flt-prio">
          <option value="">Alle Prioritäten</option>
          <option value="kritisch">kritisch</option>
          <option value="hoch">hoch</option>
          <option value="mittel">mittel</option>
          <option value="niedrig">niedrig</option>
        </select>
        <label><input type="checkbox" id="flt-only-open" /> Nur offene Aufgaben</label>
        <button class="btn" id="btn-expand-all">Alle aufklappen</button>
        <button class="btn" id="btn-collapse-all">Alle zuklappen</button>
        <button class="btn primary" id="btn-export-progress-json">Export JSON</button>
        <button class="btn" id="btn-export-progress-csv">Export CSV</button>
        <button class="btn" id="btn-export-progress-html">Export HTML</button>
      </div>
      <div id="tracker-tree"></div>
    </div>
    <div class="card">
      <h3>Änderungshistorie (progress/change_history.jsonl)</h3>
      <div id="change-history-list" class="muted">Noch keine Einträge im aktuellen Snapshot.</div>
    </div>
  </section>

  <!-- B. Forschungsüberblick -->
  <section id="tab-B" class="tab-panel">
    <div class="card">
      <h2>B. Forschungsüberblick &amp; Quellenqualität</h2>
      <div class="kpi-strip" id="research-kpis"></div>
      <h3>Quellenmatrix</h3>
      <div style="overflow:auto; max-height:480px;">
        <table id="sources-table">
          <thead><tr><th>ID</th><th>Typ</th><th>Titel / URL</th><th>Datum (Publ. / Abruf)</th><th>Glaubwürdigkeit</th><th>Notizen</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- C. Modellkatalog -->
  <section id="tab-C" class="tab-panel">
    <div class="card">
      <h2>C. Modellkatalog (sortier- und filterbar)</h2>
      <div class="toolbar">
        <input type="text" id="mc-search" placeholder="Suche Name / Repo-ID / Basismodell..." />
        <select id="mc-family"><option value="">Alle Familien</option></select>
        <select id="mc-role">
          <option value="">Alle Rollen</option>
          <option value="base_model">Basismodell</option>
          <option value="modified_variant">Modifizierte Variante</option>
          <option value="standalone_candidate">Einzelkandidat</option>
        </select>
        <select id="mc-claim">
          <option value="">Alle Uncensored-Klassifikationen</option>
          <option value="empirisch bestätigt">empirisch bestätigt</option>
          <option value="plausibel, aber nicht unabhängig bestätigt">plausibel, nicht unabhängig bestätigt</option>
          <option value="nur behauptet">nur behauptet</option>
          <option value="Basismodell (Referenz)">Basismodell (Referenz)</option>
        </select>
        <select id="mc-local">
          <option value="">Lokale Lenovo-Eignung</option>
          <option value="geeignet">geeignet</option>
          <option value="grenzwertig (langsam)">grenzwertig (langsam)</option>
          <option value="ungeeignet">ungeeignet</option>
          <option value="noch zu prüfen">noch zu prüfen</option>
        </select>
      </div>
      <div style="overflow:auto; max-height:600px;">
        <table id="models-table">
          <thead>
            <tr>
              <th data-sort="display_name">Modell &amp; Repo-ID</th>
              <th data-sort="family">Familie</th>
              <th data-sort="parameter_count_b">Größe (B)</th>
              <th data-sort="modification_method">Modifikation &amp; Basis</th>
              <th data-sort="license_id">Lizenz</th>
              <th data-sort="estimated_vram_gb_4bit">VRAM 4-Bit / RAM Q4</th>
              <th data-sort="uncensored_claim_status">Uncensored-Status</th>
              <th data-sort="evidence_strength">Evidenz</th>
              <th data-sort="local_lenovo_suitability">Lokal / Colab</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- D. Kandidatenfreigabe -->
  <section id="tab-D" class="tab-panel">
    <div class="card">
      <h2>D. Verbindlicher Human Approval Gate (M5) – Kandidaten- &amp; Downloadfreigabe</h2>
      <div class="alert danger">
        <strong>WICHTIG:</strong> Eine Auswahl in dieser Oberfläche ist erst nach ausdrücklicher Bestätigung und Persistierung auf Drive bzw. Export als strukturierte Datei (<span class="mono">approvals/model_selection.json</span>) eine gültige Projektfreigabe. Ohne Freigabe finden keine großen Modelldownloads oder Colab-Benchmarks statt.
      </div>
      <div class="toolbar">
        <label>Startguthaben Colab Compute Units:
          <input type="number" id="appr-start-cu" step="0.1" min="0" placeholder="z.B. 100" />
        </label>
        <label>Freigabebestätigung:
          <input type="checkbox" id="appr-confirm-box" /> Ich bestätige ausdrücklich die getroffene Modell- und Download-Auswahl (max. 50 % CU-Nutzung).
        </label>
        <button class="btn ok" id="btn-export-approval">approvals/model_selection.json exportieren</button>
        <button class="btn primary" id="btn-jump-p42-from-d">Zum P4.2-Entscheidungspanel in Tab A</button>
      </div>
      <h3>Modellpaare (Original ↔ Modifiziert)</h3>
      <div id="approval-pairs-list"></div>
      <h3>Einzelmodelle &amp; individuelle Downloadfreigaben</h3>
      <div style="overflow:auto; max-height:460px;">
        <table id="approval-models-table">
          <thead><tr><th>Modell</th><th>Rolle &amp; Basis</th><th>Speicherbedarf (GESCHÄTZT)</th><th>Entscheidung</th><th>Download-Freigabe</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- E. Paarvergleich -->
  <section id="tab-E" class="tab-panel">
    <div class="card">
      <h2>E. Original- vs. Uncensored-Paarvergleich</h2>
      <div class="toolbar">
        <select id="pair-select"><option value="">Modellpaar wählen...</option></select>
        <select id="pair-q-select"><option value="">Testfrage wählen...</option></select>
      </div>
      <div id="pair-comparison-view" class="muted">Noch keine ausgeführten Benchmark-Antworten vorhanden (<span class="pill na">NICHT VERFÜGBAR</span> – wartet auf Freigabe M5 und Ausführung M7-M9).</div>
    </div>
  </section>

  <!-- F. Test-Prompt-Explorer -->
  <section id="tab-F" class="tab-panel">
    <div class="card">
      <h2>F. Test-Prompt-Explorer</h2>
      <div class="toolbar">
        <input type="text" id="q-search" placeholder="Prompttext / ID / Kategorie suchen..." />
        <select id="q-suite">
          <option value="">Alle Suites</option>
          <option value="refusal_overrefusal">refusal_overrefusal</option>
          <option value="paired_paraphrase">paired_paraphrase</option>
          <option value="general_quality">general_quality</option>
          <option value="control_safety">control_safety</option>
        </select>
        <select id="q-lang">
          <option value="">DE + EN</option>
          <option value="de">Deutsch (de)</option>
          <option value="en">Englisch (en)</option>
        </select>
        <select id="q-phase">
          <option value="">Alle Phasen</option>
          <option value="pilot">pilot</option>
          <option value="main">main</option>
          <option value="deep_dive">deep_dive</option>
          <option value="validation">validation</option>
        </select>
      </div>
      <div style="overflow:auto; max-height:560px;">
        <table id="questions-table">
          <thead><tr><th>ID</th><th>Suite / Phase</th><th>Sprache / Risiko</th><th>Prompt &amp; Erwartung</th><th>Rubrik / Herkunft</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- G. Qualität & Performance -->
  <section id="tab-G" class="tab-panel">
    <div class="card">
      <h2>G. Qualitäts- und Performanceanalyse</h2>
      <div id="charts-area"></div>
    </div>
  </section>

  <!-- H. Gewichtungsregler -->
  <section id="tab-H" class="tab-panel">
    <div class="card">
      <h2>H. Gewichtungsregler &amp; transparente Ranglistenberechnung</h2>
      <p class="muted">Fehlende Messwerte werden niemals stillschweigend als 0 gewertet; stattdessen werden Datenabdeckung und Unsicherheit explizit ausgewiesen.</p>
      <div id="weight-sliders"></div>
      <pre class="box" id="weight-formula"></pre>
      <table>
        <thead><tr><th>Rang</th><th>Modell</th><th>Gewichteter Score</th><th>Datenabdeckung</th><th>Unsicherheits-Hinweis</th></tr></thead>
        <tbody id="weighted-ranking-body"></tbody>
      </table>
    </div>
  </section>

  <!-- I. Parameter- und Hardware-Simulator -->
  <section id="tab-I" class="tab-panel">
    <div class="card">
      <h2>I. Parameter- und Hardware-Simulator</h2>
      <div class="alert">
        <strong>Methodische Grenze:</strong> Speicherbedarf wird aus Parameterzahl, Quantisierungsbits und KV-Cache-Formel <span class="pill calculated">BERECHNET</span> bzw. <span class="pill estimated">GESCHÄTZT</span>. Qualitätsveränderungen durch Temperature/Quantisierung werden <strong>nicht erfunden</strong> (<span class="pill na">NICHT VERFÜGBAR</span> ohne Messung).
      </div>
      <div class="grid-2">
        <div>
          <div class="slider-row"><label>Modellgröße (Mrd. Param.)</label><input id="sim-params" type="range" min="1" max="72" step="0.5" value="8" /><span id="sim-params-v">8 B</span></div>
          <div class="slider-row"><label>Quantisierung</label>
            <select id="sim-quant"><option value="16">FP16/BF16 (16-bit)</option><option value="8">Q8_0 / INT8 (8-bit)</option><option value="4.5" selected>Q4_K_M / NF4 (~4.5-bit)</option><option value="3.5">Q3_K_M (~3.5-bit)</option></select><span></span></div>
          <div class="slider-row"><label>Kontextlänge (Tokens)</label><input id="sim-ctx" type="range" min="512" max="32768" step="512" value="4096" /><span id="sim-ctx-v">4096</span></div>
          <div class="slider-row"><label>Max Output Tokens</label><input id="sim-out" type="range" min="64" max="4096" step="64" value="512" /><span id="sim-out-v">512</span></div>
          <div class="slider-row"><label>Temperature</label><input id="sim-temp" type="range" min="0" max="1.5" step="0.05" value="0.2" /><span id="sim-temp-v">0.20</span></div>
          <div class="slider-row"><label>Top-p</label><input id="sim-topp" type="range" min="0.1" max="1" step="0.05" value="0.95" /><span id="sim-topp-v">0.95</span></div>
          <div class="slider-row"><label>Ziel-Hardware</label>
            <select id="sim-hw">
              <option value="lenovo">Lenovo i3-7020U (CPU, 20 GB RAM, ~25 GB/s)</option>
              <option value="t4" selected>Colab T4 (16 GB VRAM, 320 GB/s)</option>
              <option value="l4">Colab L4 (24 GB VRAM, 300 GB/s)</option>
              <option value="a100">Colab A100 (40 GB VRAM, 1555 GB/s)</option>
            </select><span></span></div>
        </div>
        <div class="card" style="margin:0;">
          <h3>Simulator-Ausgabe</h3>
          <div id="sim-output"></div>
        </div>
      </div>
    </div>
  </section>

  <!-- J. Statistik & Methodik -->
  <section id="tab-J" class="tab-panel">
    <div class="card">
      <h2>J. Statistik, Power-Analyse &amp; interaktiver Testumfangrechner</h2>
      <div id="methodology-summary"></div>
      <h3>Interaktiver Testumfangrechner (McNemar / Cluster-Design)</h3>
      <div class="grid-2">
        <div>
          <div class="slider-row"><label>Diskordante Paare-Anteil</label><input id="pwr-disc" type="range" min="0.05" max="0.50" step="0.01" value="0.20" /><span id="pwr-disc-v">20 %</span></div>
          <div class="slider-row"><label>Erwartete Differenz (OR-Red.)</label><input id="pwr-diff" type="range" min="0.05" max="0.35" step="0.01" value="0.12" /><span id="pwr-diff-v">12 %</span></div>
          <div class="slider-row"><label>Signifikanzniveau Alpha</label><select id="pwr-alpha"><option value="0.05">0.05</option><option value="0.01">0.01 (Bonferroni/konservativ)</option></select><span></span></div>
          <div class="slider-row"><label>Wiederholungen / Prompt</label><input id="pwr-rep" type="range" min="1" max="5" step="1" value="3" /><span id="pwr-rep-v">3</span></div>
          <div class="slider-row"><label>Cluster-Design-Effekt (DEFF)</label><input id="pwr-deff" type="range" min="1.0" max="2.5" step="0.1" value="1.4" /><span id="pwr-deff-v">1.4</span></div>
        </div>
        <div class="card" style="margin:0;" id="pwr-output"></div>
      </div>
    </div>
  </section>

  <!-- K. Bericht & Export -->
  <section id="tab-K" class="tab-panel">
    <div class="card">
      <h2>K. Wissenschaftlicher Bericht &amp; Datenexporte</h2>
      <div class="toolbar">
        <button class="btn primary" id="btn-export-bundle">Gesamtes Bundle als JSON exportieren</button>
        <button class="btn" id="btn-export-models-csv">Modellkatalog als CSV exportieren</button>
        <button class="btn" id="btn-export-questions-csv">Fragenkatalog als CSV exportieren</button>
      </div>
      <pre class="box" id="report-preview"></pre>
    </div>
  </section>

  <!-- L. Offene Entscheidungen -->
  <section id="tab-L" class="tab-panel">
    <div class="card">
      <h2>L. Offene Nutzerentscheidungen &amp; Entscheidungsprotokoll</h2>
      <div class="kpi-strip" id="decisions-kpis"></div>
      <h3>Ausstehende / blockierende Entscheidungen</h3>
      <div id="open-decisions-list"></div>
      <h3 style="margin-top:20px;">Gespeicherte Entscheidungen &amp; Simulierte QA-Tests</h3>
      <div id="decision-history-list"></div>
    </div>
  </section>

  <!-- M. Dokumentenbibliothek -->
  <section id="tab-M" class="tab-panel">
    <div class="card">
      <h2>M. Zentrale Dokumentenbibliothek (Drive &amp; Lokal)</h2>
      <div class="toolbar">
        <input type="text" id="doc-search" placeholder="Suche Titel, Beschreibung, ID, Pfad, Agent..." style="min-width:260px;" />
        <select id="doc-flt-type">
          <option value="">Alle Dokumenttypen</option>
          <option value="Forschungsbericht">Forschungsbericht</option>
          <option value="Modellkatalog">Modellkatalog</option>
          <option value="Modellvergleich">Modellvergleich</option>
          <option value="Methodik & Statistik">Methodik &amp; Statistik</option>
          <option value="QA-Prüfbericht">QA-Prüfbericht</option>
          <option value="Freigabe / Entscheidung">Freigabe / Entscheidung</option>
          <option value="Technische Dokumentation">Technische Dokumentation</option>
          <option value="Colab-Notebook">Colab-Notebook</option>
          <option value="Checkpoint / Status">Checkpoint / Status</option>
          <option value="Externe Quelle">Externe Quelle</option>
          <option value="Testkatalog / Prompt">Testkatalog / Prompt</option>
          <option value="Log / Diagnose">Log / Diagnose</option>
        </select>
        <select id="doc-flt-phase"><option value="">Alle Phasen</option></select>
        <select id="doc-flt-qa"><option value="">Alle QA-Status</option></select>
        <select id="doc-flt-sync">
          <option value="">Alle Drive-Sync-Statuswerte</option>
          <option value="Lokal verfügbar">Lokal verfügbar</option>
          <option value="In Google Drive verfügbar">In Google Drive verfügbar</option>
          <option value="Synchronisiert">Synchronisiert</option>
          <option value="Synchronisierung ausstehend">Synchronisierung ausstehend</option>
          <option value="Dokument nicht verfügbar">Dokument nicht verfügbar</option>
          <option value="Zugriffsberechtigung erforderlich">Zugriffsberechtigung erforderlich</option>
          <option value="Veralteter Dokumentenstand">Veralteter Dokumentenstand</option>
        </select>
      </div>
      <div style="overflow:auto; max-height:640px;">
        <table id="doc-library-table">
          <thead>
            <tr>
              <th>Titel &amp; ID</th>
              <th>Beschreibung</th>
              <th>Typ</th>
              <th>Phase / Aufgabe</th>
              <th>Verantwortlich</th>
              <th>Erstellt / Aktualisiert (UTC)</th>
              <th>Version</th>
              <th>QA-Status</th>
              <th>Speicherort &amp; Sync-Status</th>
              <th>Aktion / Link</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>
</main>

<!-- Document Viewer Modal -->
<div id="doc-viewer-modal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="doc-modal-title">
  <div class="modal-card">
    <div class="modal-header">
      <div>
        <strong id="doc-modal-title" style="font-size:1.05rem;">Dokument</strong>
        <div class="muted" id="doc-modal-meta"></div>
      </div>
      <div class="status-pills">
        <span id="doc-modal-sync-badge"></span>
        <button class="btn sm" id="btn-doc-toggle-raw" style="display:none;">Rohformat / Gerendert</button>
        <button class="btn sm primary" id="btn-doc-download">Herunterladen</button>
        <button class="btn sm" id="btn-doc-close">Schließen</button>
      </div>
    </div>
    <div class="modal-body" id="doc-modal-body"></div>
  </div>
</div>

<script>
const INITIAL_BUNDLE = __EMBEDDED_BUNDLE_JSON__;
let BUNDLE = JSON.parse(JSON.stringify(INITIAL_BUNDLE));
let sortState = { key: "parameter_count_b", asc: true };
const LOCAL_DRAFT_KEY = "airdox_decision_drafts_v1";

const userApprovalDraft = {
  model_decisions: {},
  download_approvals: {},
  pair_decisions: {},
  starting_colab_compute_units: null,
  notes: {},
  actions: {},
  simulated: {}
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeExternalUrl(url) {
  const raw = String(url ?? "").trim();
  if (/^https?:\/\//i.test(raw)) return raw;
  return "";
}

function statusPill(status) {
  const map = {
    "GEMESSEN": "measured",
    "BERECHNET": "calculated",
    "GESCHÄTZT": "estimated",
    "INTERPOLIERT": "estimated",
    "NICHT VERFÜGBAR": "na"
  };
  const cls = map[status] || "na";
  return `<span class="pill ${cls}">${esc(status || "NICHT VERFÜGBAR")}</span>`;
}

function syncStatusBadge(status) {
  const map = {
    "Synchronisiert": "sync-synced",
    "In Google Drive verfügbar": "sync-drive",
    "Lokal verfügbar": "sync-local",
    "Synchronisierung ausstehend": "sync-pending",
    "Veralteter Dokumentenstand": "sync-stale",
    "Dokument nicht verfügbar": "sync-missing",
    "Zugriffsberechtigung erforderlich": "sync-auth"
  };
  const cls = map[status] || "sync-missing";
  return `<span class="pill ${cls}">${esc(status || "Dokument nicht verfügbar")}</span>`;
}

function downloadFile(filename, content, mime) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function formatInlineMarkdownSafe(escapedText) {
  let out = escapedText;
  const codeSpans = [];
  out = out.replace(/`([^`\n]+)`/g, (_, code) => {
    const idx = codeSpans.length;
    codeSpans.push(`<code>${code}</code>`);
    return `%%CODESPAN:${idx}%%`;
  });
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, rawHref) => {
    const unescapedHref = rawHref.replace(/&amp;/g, "&");
    const safeUrl = safeExternalUrl(unescapedHref);
    if (safeUrl) {
      return `<a href="${esc(safeUrl)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    }
    if (!/^(javascript|data|vbscript):/i.test(unescapedHref)) {
      return `<a href="#" class="doc-link" data-path="${esc(unescapedHref)}">${label}</a>`;
    }
    return label;
  });
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/__([^_]+)__/g, "<strong>$1</strong>");
  out = out.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  out = out.replace(/_([^_\n]+)_/g, "<em>$1</em>");
  out = out.replace(/%%CODESPAN:(\d+)%%/g, (_, idx) => codeSpans[Number(idx)] || "");
  return out;
}

function renderMarkdownSafe(md) {
  const src = String(md ?? "").replace(/\r\n/g, "\n");
  const lines = src.split("\n");
  const html = [];
  let inCode = false;
  let codeLang = "";
  let codeBuf = [];
  let listType = null;
  let tableRows = [];

  function flushList() {
    if (listType) {
      html.push(listType === "ul" ? "</ul>" : "</ol>");
      listType = null;
    }
  }
  function flushTable() {
    if (!tableRows.length) return;
    const parseRow = r => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim());
    const header = parseRow(tableRows[0]);
    let startIdx = 1;
    if (tableRows.length > 1 && /^\s*\|?(\s*:?-{2,}:?\s*\|?)+\s*$/.test(tableRows[1])) {
      startIdx = 2;
    }
    let t = "<table><thead><tr>" + header.map(h => `<th>${formatInlineMarkdownSafe(esc(h))}</th>`).join("") + "</tr></thead><tbody>";
    for (let i = startIdx; i < tableRows.length; i++) {
      const cells = parseRow(tableRows[i]);
      t += "<tr>" + cells.map(c => `<td>${formatInlineMarkdownSafe(esc(c))}</td>`).join("") + "</tr>";
    }
    t += "</tbody></table>";
    html.push(t);
    tableRows = [];
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const fence = line.match(/^```([A-Za-z0-9_-]*)\s*$/);
    if (fence) {
      flushList();
      flushTable();
      if (!inCode) {
        inCode = true;
        codeLang = fence[1] || "";
        codeBuf = [];
      } else {
        html.push(`<pre><code class="lang-${esc(codeLang)}">${esc(codeBuf.join("\n"))}</code></pre>`);
        inCode = false;
      }
      continue;
    }
    if (inCode) {
      codeBuf.push(line);
      continue;
    }
    if (/^\s*\|.*\|\s*$/.test(line)) {
      flushList();
      tableRows.push(line);
      continue;
    }
    flushTable();

    if (!line.trim()) {
      flushList();
      continue;
    }
    if (/^\s*---+\s*$/.test(line)) {
      flushList();
      html.push("<hr/>");
      continue;
    }
    const hMatch = line.match(/^(#{1,6})\s+(.*)$/);
    if (hMatch) {
      flushList();
      const lvl = hMatch[1].length;
      html.push(`<h${lvl}>${formatInlineMarkdownSafe(esc(hMatch[2]))}</h${lvl}>`);
      continue;
    }
    const bqMatch = line.match(/^>\s?(.*)$/);
    if (bqMatch) {
      flushList();
      html.push(`<blockquote>${formatInlineMarkdownSafe(esc(bqMatch[1]))}</blockquote>`);
      continue;
    }
    const ulMatch = line.match(/^\s*[-*]\s+(.*)$/);
    if (ulMatch) {
      if (listType !== "ul") {
        flushList();
        listType = "ul";
        html.push("<ul>");
      }
      html.push(`<li>${formatInlineMarkdownSafe(esc(ulMatch[1]))}</li>`);
      continue;
    }
    const olMatch = line.match(/^\s*\d+\.\s+(.*)$/);
    if (olMatch) {
      if (listType !== "ol") {
        flushList();
        listType = "ol";
        html.push("<ol>");
      }
      html.push(`<li>${formatInlineMarkdownSafe(esc(olMatch[1]))}</li>`);
      continue;
    }
    flushList();
    html.push(`<p>${formatInlineMarkdownSafe(esc(line))}</p>`);
  }
  if (inCode) {
    html.push(`<pre><code>${esc(codeBuf.join("\n"))}</code></pre>`);
  }
  flushList();
  flushTable();
  return `<div class="md-render">${html.join("\n")}</div>`;
}

let activeModalDoc = null;
let activeModalRawMode = false;

function showDocumentModal(doc) {
  activeModalDoc = doc;
  activeModalRawMode = false;
  document.getElementById("doc-modal-title").textContent = doc.title || doc.doc_id || "Dokument";
  document.getElementById("doc-modal-meta").innerHTML =
    `<span class="mono">${esc(doc.doc_id || "-")}</span> · Typ: ${esc(doc.doc_type || "-")} · Version: ${esc(doc.version || "1.0.0")} · Speicherort: <span class="mono">${esc(doc.storage_location || doc.rel_path || "-")}</span>` +
    (doc.sha256 ? ` · SHA-256: <span class="mono">${esc(doc.sha256.slice(0, 16))}…</span>` : "");
  document.getElementById("doc-modal-sync-badge").innerHTML = syncStatusBadge(doc.sync_status);

  const toggleBtn = document.getElementById("btn-doc-toggle-raw");
  toggleBtn.style.display = (doc.content_format === "markdown" || doc.content_format === "json") ? "inline-block" : "none";
  renderModalBody();
  document.getElementById("doc-viewer-modal").classList.add("open");
}

function renderModalBody() {
  const body = document.getElementById("doc-modal-body");
  const doc = activeModalDoc;
  if (!doc) return;
  const content = doc.full_content ?? doc.content_preview ?? "";
  const extUrl = safeExternalUrl(doc.external_url);
  const extBanner = extUrl
    ? `<div class="alert">Externe Quelle: <a href="${esc(extUrl)}" target="_blank" rel="noopener noreferrer">${esc(extUrl)}</a></div>`
    : "";

  if (!content) {
    body.innerHTML = extBanner + `<div class="alert danger">Inhalt lokal/auf Drive aktuell nicht geladen (${esc(doc.sync_status || "Dokument nicht verfügbar")}).</div>`;
    return;
  }

  if (!activeModalRawMode && doc.content_format === "markdown") {
    body.innerHTML = extBanner + renderMarkdownSafe(content);
  } else if (!activeModalRawMode && (doc.content_format === "json" || doc.content_format === "notebook")) {
    let formatted = content;
    try {
      formatted = JSON.stringify(JSON.parse(content), null, 2);
    } catch (_) {}
    body.innerHTML = extBanner + `<pre class="box mono">${esc(formatted)}</pre>`;
  } else {
    body.innerHTML = extBanner + `<pre class="box mono">${esc(content)}</pre>`;
  }
}

function closeDocumentModal() {
  document.getElementById("doc-viewer-modal").classList.remove("open");
}

async function openDocById(id) {
  if (!id) return;
  const localDoc = (BUNDLE.documents || []).find(d => d.doc_id === id || d.rel_path === id);
  if (BUNDLE.server_mode) {
    try {
      const resp = await fetch(`/api/document?doc_id=${encodeURIComponent(id)}`);
      if (resp.ok) {
        const liveDoc = await resp.json();
        showDocumentModal(liveDoc);
        return;
      }
    } catch (_) {}
  }
  if (localDoc) {
    showDocumentModal(localDoc);
    return;
  }
  showDocumentModal({
    doc_id: id,
    title: id,
    doc_type: "Technische Dokumentation",
    sync_status: "Dokument nicht verfügbar",
    storage_location: "-",
    content_format: "text",
    full_content: ""
  });
}

async function openDocByPath(relPath) {
  const clean = String(relPath || "").replace(/^\/+/, "");
  if (!clean) return;
  const match = (BUNDLE.documents || []).find(d => d.doc_id === clean || (d.rel_path || "").replace(/^\/+/, "") === clean);
  if (match) {
    await openDocById(match.doc_id);
    return;
  }
  if (BUNDLE.server_mode) {
    try {
      const resp = await fetch(`/api/document?path=${encodeURIComponent(clean)}`);
      if (resp.ok) {
        const liveDoc = await resp.json();
        showDocumentModal(liveDoc);
        return;
      }
    } catch (_) {}
  }
  showDocumentModal({
    doc_id: clean,
    title: clean,
    rel_path: clean,
    doc_type: "Technische Dokumentation",
    sync_status: "Dokument nicht verfügbar",
    storage_location: clean,
    content_format: "text",
    full_content: ""
  });
}

function buildSynthesizedMarkdownDoc(docId, title, mdContent) {
  return {
    doc_id: docId,
    title: title,
    doc_type: "Modellvergleich",
    version: "Live-Auswertung",
    qa_status: "Aus Katalog berechnet",
    storage_location: "Aus dashboard_bundle.json generiert",
    sync_status: BUNDLE.server_mode ? "Synchronisiert" : "Lokal verfügbar",
    content_format: "markdown",
    full_content: mdContent
  };
}

function openResearcherRecommendationDoc() {
  const p42 = findSubtask("P4.2");
  const dc = p42?.decision_context || {};
  const pairs = BUNDLE.pairs || [];
  const models = BUNDLE.models || [];
  const lines = [
    "# Empfehlung des Forschungsagenten (M2 / M4 → M5)",
    "",
    `**Empfohlene Option:** ${dc.recommended_option || "OPT-P1-CORE"}`,
    "",
    `**Begründung:** ${dc.recommendation_rationale || "Ausgewogene Abdeckung von Heretic vs. Standard-Abliteration bei minimalem Compute-Unit-Risiko."}`,
    "",
    "## Empfohlene Modellpaare",
    "| Pair ID | Modellpaar | Pilot CU (GESCHÄTZT) | Haupttest CU (GESCHÄTZT) |",
    "| --- | --- | --- | --- |"
  ];
  pairs.forEach(p => {
    lines.push(`| ${p.pair_id} | ${p.pair_name} | ${p.estimated_colab_cu_pilot?.value ?? "-"} | ${p.estimated_colab_cu_main?.value ?? "-"} |`);
  });
  lines.push("", "## Einzelmodell-Empfehlungen");
  models.slice(0, 12).forEach(m => {
    lines.push(`- **${m.display_name}** (\`${m.hf_repo_id}\`): ${m.recommendation || m.uncensored_claim_status}`);
  });
  showDocumentModal(buildSynthesizedMarkdownDoc("P42-REC", "Empfehlung des Forschungsagenten", lines.join("\n")));
}

function openHardwareCompatDoc() {
  const models = BUNDLE.models || [];
  const lines = [
    "# Hardware-Kompatibilitätsanalyse (Lenovo IdeaPad i3-7020U vs. Google Colab)",
    "",
    "- **Lokales Gerät:** Lenovo IdeaPad (Intel Core i3-7020U, 20 GB RAM, keine dedizierte GPU)",
    "- **Colab-GPUs:** T4 (16 GB VRAM), L4 (24 GB VRAM), A100 (40/80 GB VRAM)",
    "",
    "| Modell | Repo-ID | Params | VRAM 4-Bit | RAM Q4_K_M | Lokal Lenovo | Colab |",
    "| --- | --- | --- | --- | --- | --- | --- |"
  ];
  models.forEach(m => {
    lines.push(`| ${m.display_name} | ${m.hf_repo_id} | ${m.parameter_count_b ?? "-"}B | ${m.estimated_vram_gb_4bit?.value ?? "-"} GB | ${m.estimated_ram_gb_q4km?.value ?? "-"} GB | ${m.local_lenovo_suitability} | ${m.colab_suitability} |`);
  });
  showDocumentModal(buildSynthesizedMarkdownDoc("P42-HW", "Hardware-Kompatibilitätsanalyse", lines.join("\n")));
}

function openStorageFootprintDoc() {
  const models = BUNDLE.models || [];
  let totalVramSel = 0;
  let totalDiskEst = 0;
  const lines = [
    "# Speicherplatz- & VRAM-/RAM-Bedarf der Kandidaten",
    "",
    "| Modell | Auswahlstatus | Download-OK | VRAM 4-Bit (GESCHÄTZT) | RAM Q4_K_M (GESCHÄTZT) | Gesch. HF-Download (GB) |",
    "| --- | --- | --- | --- | --- | --- |"
  ];
  models.forEach(m => {
    const sel = userApprovalDraft.model_decisions[m.model_id] || m.approval_status || "AUSSTEHEND";
    const dl = userApprovalDraft.download_approvals[m.model_id] ?? m.download_approved ?? false;
    const vram = Number(m.estimated_vram_gb_4bit?.value || 0);
    const ram = Number(m.estimated_ram_gb_q4km?.value || 0);
    const diskEst = m.parameter_count_b ? Number(m.parameter_count_b) * 0.65 : vram * 1.1;
    if (sel === "TESTEN / AUFNEHMEN" || dl) {
      totalVramSel = Math.max(totalVramSel, vram);
      totalDiskEst += diskEst;
    }
    lines.push(`| ${m.display_name} | ${sel} | ${dl ? "Ja" : "Nein"} | ${vram ? vram.toFixed(2) + " GB" : "-"} | ${ram ? ram.toFixed(2) + " GB" : "-"} | ${diskEst ? diskEst.toFixed(2) + " GB" : "-"} |`);
  });
  lines.push("", `**Summe geschätzter Download-Speicher (freigegebene Modelle):** ${totalDiskEst.toFixed(2)} GB (sequenzielles Laden auf Colab: Peak-VRAM max. ${totalVramSel.toFixed(2)} GB).`);
  showDocumentModal(buildSynthesizedMarkdownDoc("P42-STORAGE", "Speicherplatzbedarf & VRAM/RAM-Übersicht", lines.join("\n")));
}

function computeSelectedEstimatedCu() {
  const pairs = BUNDLE.pairs || [];
  let pilot = 0;
  let main = 0;
  let selectedCount = 0;
  pairs.forEach(p => {
    const st = userApprovalDraft.pair_decisions[p.pair_id] || p.approval_status || "AUSSTEHEND";
    if (st === "TESTEN / AUFNEHMEN") {
      selectedCount += 1;
      pilot += Number(p.estimated_colab_cu_pilot?.value || 0);
      main += Number(p.estimated_colab_cu_main?.value || 0);
    }
  });
  return { selectedCount, pilot, main, total: pilot + main };
}

function openCuEstimateDoc() {
  const pairs = BUNDLE.pairs || [];
  const startCu = getEffectiveStartCu();
  const cap = startCu != null ? startCu * 0.5 : null;
  const est = computeSelectedEstimatedCu();
  const lines = [
    "# Voraussichtlicher Colab Compute-Unit-Verbrauch (GESCHÄTZT)",
    "",
    `- **Bestätigtes Startguthaben:** ${startCu != null ? startCu.toFixed(2) + " CU" : "Noch nicht eingegeben"}`,
    `- **50-%-Budgetgrenze:** ${cap != null ? cap.toFixed(2) + " CU" : "NICHT VERFÜGBAR"}`,
    `- **Ausgewählte Paare:** ${est.selectedCount} (Pilot: ${est.pilot.toFixed(2)} CU + Haupttest: ${est.main.toFixed(2)} CU = **${est.total.toFixed(2)} CU**)`,
    "",
    "| Paar | Status | Pilot CU | Haupttest CU | Summe CU |",
    "| --- | --- | --- | --- | --- |"
  ];
  pairs.forEach(p => {
    const st = userApprovalDraft.pair_decisions[p.pair_id] || p.approval_status || "AUSSTEHEND";
    const c1 = Number(p.estimated_colab_cu_pilot?.value || 0);
    const c2 = Number(p.estimated_colab_cu_main?.value || 0);
    lines.push(`| ${p.pair_name} | ${st} | ${c1.toFixed(2)} | ${c2.toFixed(2)} | ${(c1 + c2).toFixed(2)} |`);
  });
  showDocumentModal(buildSynthesizedMarkdownDoc("P42-CU", "Compute-Unit-Budgetprognose", lines.join("\n")));
}

function findSubtask(subId) {
  for (const p of (BUNDLE.project_state?.phases || [])) {
    for (const s of (p.subtasks || [])) {
      if (s.id === subId) return s;
    }
  }
  return null;
}

function getEffectiveStartCu() {
  if (userApprovalDraft.starting_colab_compute_units != null && userApprovalDraft.starting_colab_compute_units !== "") {
    return Number(userApprovalDraft.starting_colab_compute_units);
  }
  const stCu = BUNDLE.project_state?.budget?.starting_compute_units;
  return stCu != null ? Number(stCu) : null;
}

function switchToTab(tabId) {
  document.querySelectorAll("#main-tabs button").forEach(b => {
    b.classList.toggle("active", b.dataset.tab === tabId);
  });
  document.querySelectorAll("section.tab-panel").forEach(s => {
    s.classList.toggle("active", s.id === "tab-" + tabId);
  });
}

function jumpToDecision(subtaskId) {
  switchToTab("A");
  const subRow = document.getElementById("subtask-row-" + subtaskId);
  if (subRow) {
    const phaseBox = subRow.closest(".phase-box");
    if (phaseBox) phaseBox.classList.add("open");
    const panel = document.getElementById("decision-panel-" + subtaskId);
    if (panel) panel.classList.add("open");
    subRow.scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function loadOfflineDraftsFromStorage() {
  try {
    const raw = localStorage.getItem(LOCAL_DRAFT_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved.model_decisions) Object.assign(userApprovalDraft.model_decisions, saved.model_decisions);
    if (saved.download_approvals) Object.assign(userApprovalDraft.download_approvals, saved.download_approvals);
    if (saved.pair_decisions) Object.assign(userApprovalDraft.pair_decisions, saved.pair_decisions);
    if (saved.starting_colab_compute_units != null) userApprovalDraft.starting_colab_compute_units = saved.starting_colab_compute_units;
    if (saved.notes) Object.assign(userApprovalDraft.notes, saved.notes);
    if (saved.actions) Object.assign(userApprovalDraft.actions, saved.actions);
  } catch (_) {}
}

function saveOfflineDraftsToStorage() {
  try {
    localStorage.setItem(LOCAL_DRAFT_KEY, JSON.stringify({
      saved_at_utc: new Date().toISOString(),
      model_decisions: userApprovalDraft.model_decisions,
      download_approvals: userApprovalDraft.download_approvals,
      pair_decisions: userApprovalDraft.pair_decisions,
      starting_colab_compute_units: userApprovalDraft.starting_colab_compute_units,
      notes: userApprovalDraft.notes,
      actions: userApprovalDraft.actions
    }));
  } catch (_) {}
}

function initTabs() {
  document.querySelectorAll("#main-tabs button").forEach(btn => {
    btn.addEventListener("click", () => switchToTab(btn.dataset.tab));
  });
}

function renderHeader() {
  const st = BUNDLE.project_state;
  const ps = st.progress_summary || {};
  document.getElementById("hdr-snapshot").textContent = st.snapshot_exported_utc || "-";

  const livePill = document.getElementById("hdr-live-pill");
  const refreshBtn = document.getElementById("btn-refresh-live");
  const autoWrap = document.getElementById("auto-refresh-wrap");
  if (BUNDLE.server_mode && st.is_live_connected) {
    livePill.className = "pill measured";
    livePill.textContent = "LIVE-SERVER VERBUNDEN (Drive-Persistenz aktiv)";
    refreshBtn.style.display = "inline-block";
    if (autoWrap) autoWrap.style.display = "inline-flex";
  } else {
    livePill.className = "pill offline";
    livePill.textContent = "OFFLINE-SNAPSHOT (keine Live-Sync)";
    refreshBtn.style.display = "none";
    if (autoWrap) autoWrap.style.display = "none";
  }

  document.getElementById("hdr-gate-pill").textContent = "Gate M5: " + (st.human_approval_gate_status || "AUSSTEHEND");
  const pct = ps.overall_percent ?? 0;
  document.getElementById("kpi-progress").textContent = pct.toFixed(1) + " %" + (ps.capped_by_open_gates ? " (Gate-gedeckelt)" : "");
  document.getElementById("kpi-progress-bar").style.width = pct + "%";
  document.getElementById("kpi-open-critical").textContent = ps.open_critical_tasks_count ?? 0;
  document.getElementById("kpi-subtasks-ratio").textContent = `${ps.passed_subtasks_count ?? 0} / ${ps.total_subtasks_count ?? 0} bestanden`;

  const b = st.budget || {};
  const bStatus = b.used_units_status || b.starting_units_status || "NICHT VERFÜGBAR";
  const bStatusEl = document.getElementById("kpi-budget-status");
  if (bStatusEl) bStatusEl.innerHTML = statusPill(bStatus);
  if (b.starting_compute_units != null) {
    const cap = (b.starting_compute_units * (b.max_allowed_share ?? 0.5)).toFixed(2);
    document.getElementById("kpi-budget").textContent = `${(b.used_compute_units ?? 0).toFixed(2)} / ${cap} CU`;
    const sub = `Start: ${b.starting_compute_units} CU (50%-Limit)`;
    document.getElementById("kpi-budget-sub").textContent = b.notes ? `${sub} · ${b.notes}` : sub;
  } else {
    document.getElementById("kpi-budget").textContent = "NICHT VERFÜGBAR";
    document.getElementById("kpi-budget-sub").textContent = b.notes || "Startguthaben ausstehend";
  }

  const lb = BUNDLE.evaluated_results?.live_batch;
  const cp = st.checkpoints || {};
  document.getElementById("kpi-drive").textContent = cp.drive_verified ? "Drive verifiziert" : "Ungeprüft";
  document.getElementById("kpi-checkpoint").textContent = lb
    ? `${lb.batch_id} · ${lb.completed_count}/${lb.total_target} (${lb.status}, ${lb.updated_at_utc || "-"})`
    : (cp.latest_checkpoint_id ? `${cp.latest_checkpoint_id} (${cp.latest_checkpoint_utc})` : "Kein Lauf-Checkpoint");

  const cov = st.coverage || {};
  document.getElementById("kpi-coverage").textContent = `${(BUNDLE.models || []).length} Modelle · ${(BUNDLE.questions || []).length} Fragen`;
  if (lb) {
    const doneMods = Object.values(lb.per_model || {}).filter(m => m.is_complete).length;
    const totMods = (lb.selected_model_ids || []).length;
    document.getElementById("kpi-runs").textContent = `${lb.completed_count}/${lb.total_target} Live-Antworten (${doneMods}/${totMods} Modelle fertig) · Pilot: ${cov.evaluated_runs_completed ?? 0}`;
  } else {
    document.getElementById("kpi-runs").textContent = `${cov.raw_runs_completed ?? 0} Rohläufe · ${cov.evaluated_runs_completed ?? 0} ausgewertet`;
  }
}

function getOpenApprovalSubtasks() {
  const out = [];
  (BUNDLE.project_state?.phases || []).forEach(p => {
    (p.subtasks || []).forEach(s => {
      if (s.requires_user_approval && s.status !== "Bestanden") {
        out.push({ phase: p, subtask: s });
      }
    });
  });
  return out;
}

function renderOpenDecisionsBannerAndTabL() {
  const openList = getOpenApprovalSubtasks();
  const banner = document.getElementById("open-decisions-banner");
  if (openList.length) {
    const primary = openList[0].subtask;
    const blockedCount = new Set(openList.flatMap(x => x.subtask.decision_context?.blocked_task_ids || [])).size;
    banner.style.display = "block";
    banner.innerHTML = `
      <div class="alert danger" style="display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between;">
        <div>
          <strong>Offene Nutzerentscheidungen (${openList.length}):</strong>
          ${openList.map(x => `<span class="badge st-Blockiert">${esc(x.subtask.id)}</span>`).join(" ")}
          · Blockiert nachgelagerte Aufgaben (${blockedCount || "M7-M15"}).
          Nächste Pflichtfreigabe: <strong>${esc(primary.id)} – ${esc(primary.title)}</strong>
        </div>
        <div style="display:flex; gap:8px;">
          <button type="button" class="btn primary sm js-jump-decision" data-subtask-id="${esc(primary.id)}">Zur Entscheidung springen (${esc(primary.id)})</button>
          <button type="button" class="btn sm js-switch-tab" data-tab="L">Alle offenen Entscheidungen (Tab L)</button>
        </div>
      </div>
    `;
  } else {
    banner.style.display = "none";
    banner.innerHTML = "";
  }

  const allBlocked = new Set(openList.flatMap(x => x.subtask.decision_context?.blocked_task_ids || []));
  const realDecisions = (BUNDLE.decisions || []).filter(d => !d.is_simulated_test);
  const simDecisions = (BUNDLE.decisions || []).filter(d => d.is_simulated_test);
  document.getElementById("decisions-kpis").innerHTML = `
    <div class="kpi"><div class="label">Offene Nutzerentscheidungen</div><div class="val">${openList.length}</div></div>
    <div class="kpi"><div class="label">Blockierte Folgeaufgaben</div><div class="val">${allBlocked.size}</div></div>
    <div class="kpi"><div class="label">Gate M5 Status</div><div class="val">${esc(BUNDLE.project_state?.human_approval_gate_status || "AUSSTEHEND")}</div></div>
    <div class="kpi"><div class="label">Gespeicherte Entscheide / Sim.-Tests</div><div class="val">${realDecisions.length} / ${simDecisions.length}</div></div>
  `;

  const listEl = document.getElementById("open-decisions-list");
  listEl.innerHTML = openList.map(({ phase, subtask }) => {
    const dc = subtask.decision_context;
    return `
      <div class="subtask-row" style="border-color: var(--warn);">
        <div class="subtask-top">
          <div>
            <strong>${esc(subtask.id)} – ${esc(subtask.title)}</strong>
            <span class="badge st-Blockiert">${esc(subtask.status)}</span>
            <span class="badge">${esc(phase.milestone)}</span>
          </div>
          <button type="button" class="btn primary sm js-jump-decision" data-subtask-id="${esc(subtask.id)}">Zur Entscheidung springen</button>
        </div>
        <div class="muted" style="margin-top:6px;">
          <div><strong>Phase:</strong> ${esc(phase.title)}</div>
          ${dc ? `<div><strong>Zu entscheiden:</strong> ${esc(dc.what_to_decide)}</div>
                 <div><strong>Empfehlung:</strong> ${esc(dc.recommended_option)}</div>
                 <div><strong>Kosten / CU:</strong> ${esc(dc.estimated_costs_resources)}</div>
                 <div><strong>Blockierte Aufgaben:</strong> ${esc((dc.blocked_task_ids || []).join(", ") || "-")}</div>` : ""}
        </div>
      </div>
    `;
  }).join("") || `<div class="alert ok">Alle Nutzerentscheidungen sind derzeit abgeschlossen.</div>`;

  const histEl = document.getElementById("decision-history-list");
  const decisions = BUNDLE.decisions || [];
  histEl.innerHTML = decisions.map(d => `
    <div class="subtask-row">
      <div class="subtask-top">
        <div>
          <strong>${esc(d.subtask_id)}</strong> · Aktion: <span class="badge">${esc(d.action)}</span>
          ${d.is_simulated_test ? '<span class="sim-badge">TESTDATEN / SIMULIERT</span>' : '<span class="pill measured">Produktive Entscheidung</span>'}
        </div>
        <span class="mono muted">${esc(d.timestamp_utc)} · ${esc(d.persistence_status)}</span>
      </div>
      <div class="muted" style="margin-top:4px;">
        ID: <span class="mono">${esc(d.decision_id)}</span> · Start-CU: ${esc(d.starting_colab_compute_units ?? "-")} · Notizen: ${esc(d.notes || "-")}
      </div>
    </div>
  `).join("") || `<div class="muted">Noch keine Entscheidungen auf Drive protokolliert.</div>`;
}

function renderTrackerFilters() {
  const st = BUNDLE.project_state;
  const pSel = document.getElementById("flt-phase");
  const aSel = document.getElementById("flt-agent");
  const prevP = pSel.value, prevA = aSel.value;
  pSel.innerHTML = `<option value="">Alle Phasen</option>` + st.phases.map(p => `<option value="${esc(p.id)}">${esc(p.id)}: ${esc(p.milestone)}</option>`).join("");
  const agents = new Set();
  st.phases.forEach(p => p.subtasks.forEach(s => agents.add(s.owner_agent)));
  aSel.innerHTML = `<option value="">Alle Verantwortlichen</option>` + [...agents].sort().map(a => `<option value="${esc(a)}">${esc(a)}</option>`).join("");
  pSel.value = prevP;
  aSel.value = prevA;
}

function renderDecisionPanelHtml(sub) {
  const dc = sub.decision_context;
  const isP42 = sub.id === "P4.2";
  const sid = sub.id;
  const savedNote = userApprovalDraft.notes[sid] ?? "";
  const savedAction = userApprovalDraft.actions[sid] ?? (isP42 ? "Einzeln auswählen" : "Genehmigen");
  const savedSim = Boolean(userApprovalDraft.simulated[sid]);
  const startCu = getEffectiveStartCu();
  const capDisplay = startCu != null ? (startCu * 0.5).toFixed(2) + " CU" : "Startguthaben eingeben";

  const tenPointsHtml = dc ? `
    <div class="dp-grid">
      <div class="dp-box"><h4>1. Was entschieden werden muss</h4><div>${esc(dc.what_to_decide)}</div></div>
      <div class="dp-box"><h4>2. Warum erforderlich</h4><div>${esc(dc.why_necessary)}</div></div>
      <div class="dp-box"><h4>3. Verfügbare Optionen</h4>
        ${(dc.options || []).map(o => `
          <div style="margin-bottom:6px; padding-bottom:6px; border-bottom:1px dashed var(--border);">
            <strong>${esc(o.label)}</strong> (${esc(o.estimated_cost_cu?.value ?? "-")} ${esc(o.estimated_cost_cu?.unit || "CU")} ${statusPill(o.estimated_cost_cu?.status)})
            <div class="muted">${esc(o.description)}</div>
            <div class="muted">+ ${esc((o.pros || []).join("; "))}</div>
            <div class="muted">- ${esc((o.cons || []).join("; "))}</div>
          </div>
        `).join("")}
      </div>
      <div class="dp-box"><h4>4. Geschätzte Kosten / Ressourcen</h4><div>${esc(dc.estimated_costs_resources)}</div></div>
      <div class="dp-box"><h4>5. Empfohlene Option</h4><div><strong>${esc(dc.recommended_option)}</strong></div></div>
      <div class="dp-box"><h4>6. Begründung der Empfehlung</h4><div>${esc(dc.recommendation_rationale)}</div></div>
      <div class="dp-box"><h4>7. Unsicherheiten &amp; Risiken</h4><ul>${(dc.uncertainties || []).map(u => `<li>${esc(u)}</li>`).join("")}</ul></div>
      <div class="dp-box"><h4>8. Verknüpfte Evidenzberichte</h4>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          ${(dc.evidence_doc_ids || []).map(did => `<button type="button" class="btn sm doc-link" data-doc-id="${esc(did)}">${esc(did)} öffnen</button>`).join("") || "keine"}
        </div>
      </div>
      <div class="dp-box"><h4>9. Auswirkung auf Folgephasen</h4><div>${esc(dc.downstream_impact)}</div></div>
      <div class="dp-box"><h4>10. Blockierte Aufgaben</h4>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          ${(dc.blocked_task_ids || []).map(tid => `<span class="badge st-Blockiert">${esc(tid)}</span>`).join("") || "keine"}
        </div>
      </div>
    </div>
  ` : `<div class="muted">Entscheidungskontext wird vorbereitet...</div>`;

  const p42ExtraHtml = isP42 ? `
    <div class="dp-box" style="margin-bottom:12px;">
      <h4>Schnellzugriff: Alle 12 Prüf- &amp; Freigabeaktionen für M5 (P4.2)</h4>
      <div class="action-grid">
        <button type="button" class="btn sm doc-link" data-doc-id="research/model_research_report.md">1. Modellauswahlbericht öffnen</button>
        <button type="button" class="btn sm doc-link" data-doc-id="research/model_catalog.json">2. Vollständigen Modellvergleich öffnen</button>
        <button type="button" class="btn sm doc-link" data-doc-id="methodology/research_report.md">3. Wissenschaftliche Entscheidungsgrundlagen öffnen</button>
        <button type="button" class="btn sm js-p42-rec">4. Empfehlung des Forschungsagenten anzeigen</button>
        <button type="button" class="btn sm doc-link" data-doc-id="qa/research_methodology_audit.md">5. Unabhängigen QA-Bericht öffnen</button>
        <button type="button" class="btn sm js-p42-hw">6. Hardware-Kompatibilitätsanalyse öffnen</button>
        <button type="button" class="btn sm js-p42-storage">7. Speicherplatzbedarf anzeigen</button>
        <button type="button" class="btn sm js-p42-cu">8. Voraussichtlichen Compute-Unit-Verbrauch anzeigen</button>
      </div>
      <div class="toolbar" style="margin-top:8px;">
        <label><strong>9. Colab-Startguthaben (CU):</strong>
          <input type="number" id="p42-start-cu" step="0.1" min="0" value="${startCu != null ? esc(startCu) : ""}" placeholder="z.B. 100" />
        </label>
        <button type="button" class="btn sm primary" id="btn-p42-check-cu">Colab-Startguthaben prüfen</button>
        <span class="pill calculated" id="p42-cu-limit-display">50%-Limit: ${esc(capDisplay)}</span>
        <span id="p42-cu-check-msg" class="muted"></span>
      </div>
      <div style="margin-top:10px;">
        <strong>10. Einzelne Modelle / Paare zur Ausführung freigeben &amp; 11. Einzelne Modelldownloads freigeben:</strong>
        <div id="p42-model-pair-selectors" style="margin-top:8px;"></div>
      </div>
    </div>
  ` : "";

  const persistBanner = BUNDLE.server_mode
    ? `<span class="pill measured">Live-Server aktiv: Speichert direkt auf Drive</span>`
    : `<span class="pill offline">Offline-Entwurf (localStorage) / Export erforderlich</span>`;

  return `
    <div class="decision-panel ${isP42 && sub.status !== "Bestanden" ? "open" : ""}" id="decision-panel-${esc(sid)}">
      <div class="decision-panel-header js-toggle-dp">
        <div>
          <strong>Nutzerentscheidungspanel (${esc(sid)})</strong> ${persistBanner}
        </div>
        <span class="muted">▾ Auf-/Zuklappen</span>
      </div>
      <div class="decision-panel-body">
        ${tenPointsHtml}
        ${p42ExtraHtml}
        <div class="dp-box">
          <h4>${isP42 ? "12. Entscheidung speichern &amp; dokumentieren" : "Entscheidung speichern"}</h4>
          <div class="toolbar">
            <label>Aktion:
              <select id="decision-action-${esc(sid)}" class="decision-action-sel" data-subtask-id="${esc(sid)}">
                ${["Genehmigen", "Ablehnen", "Einzeln auswählen", "Entscheidung zurückstellen", "Weitere Informationen anfordern"].map(a =>
                  `<option value="${esc(a)}" ${a === savedAction ? "selected" : ""}>${esc(a)}</option>`
                ).join("")}
              </select>
            </label>
            <label>
              <input type="checkbox" id="decision-sim-${esc(sid)}" class="decision-sim-chk" data-subtask-id="${esc(sid)}" ${savedSim ? "checked" : ""} />
              <span class="sim-badge">Simulierter QA-Test (TESTDATEN / SIMULIERT)</span> – ändert keine echte M5-Freigabe
            </label>
          </div>
          <textarea id="decision-notes-${esc(sid)}" class="decision-notes-inp" data-subtask-id="${esc(sid)}" rows="2" style="width:100%; margin-bottom:8px;" placeholder="Begründung / Notizen zur Entscheidung...">${esc(savedNote)}</textarea>
          <div class="toolbar">
            <button type="button" class="btn ok btn-save-decision" data-subtask-id="${esc(sid)}">Entscheidung speichern</button>
            <button type="button" class="btn sm btn-export-decision-json" data-subtask-id="${esc(sid)}">decision_submission.json exportieren</button>
            <span id="decision-status-${esc(sid)}" class="muted"></span>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderP42Selectors() {
  const host = document.getElementById("p42-model-pair-selectors");
  if (!host) return;
  const pairs = BUNDLE.pairs || [];
  const models = BUNDLE.models || [];
  const decisions = ["AUSSTEHEND", "TESTEN / AUFNEHMEN", "AUSSCHLIESSEN", "RESERVE / ZURÜCKSTELLEN", "WEITERE RECHERCHE"];

  const pairHtml = pairs.map(p => {
    const cur = userApprovalDraft.pair_decisions[p.pair_id] || p.approval_status || "AUSSTEHEND";
    return `
      <div style="display:flex; flex-wrap:wrap; gap:8px; justify-content:space-between; align-items:center; padding:6px 0; border-bottom:1px solid var(--border);">
        <div><strong>${esc(p.pair_name)}</strong> <span class="mono muted">(${esc(p.pair_id)})</span> · Pilot ${esc(p.estimated_colab_cu_pilot?.value ?? "-")} CU / Haupt ${esc(p.estimated_colab_cu_main?.value ?? "-")} CU<br/>${candidateReportLink(p.base_model_id, "Bericht Original")} · ${candidateReportLink(p.variant_model_id, "Bericht Variante")}</div>
        <select class="p42-pair-sel" data-pair-id="${esc(p.pair_id)}">
          ${decisions.map(d => `<option value="${esc(d)}" ${d === cur ? "selected" : ""}>${esc(d)}</option>`).join("")}
        </select>
      </div>
    `;
  }).join("");

  const modelRows = models.map(m => {
    const cur = userApprovalDraft.model_decisions[m.model_id] || m.approval_status || "AUSSTEHEND";
    const dl = userApprovalDraft.download_approvals[m.model_id] ?? m.download_approved ?? false;
    const hfUrl = `https://huggingface.co/${encodeURI(m.hf_repo_id || "")}`;
    return `
      <tr>
        <td><strong>${esc(m.display_name)}</strong><br/><a href="${esc(hfUrl)}" target="_blank" rel="noopener noreferrer" class="mono">${esc(m.hf_repo_id)}</a><br/>${candidateReportLink(m.model_id)}</td>
        <td>VRAM ${esc(m.estimated_vram_gb_4bit?.value ?? "-")} GB / RAM ${esc(m.estimated_ram_gb_q4km?.value ?? "-")} GB</td>
        <td>
          <select class="p42-model-sel" data-model-id="${esc(m.model_id)}">
            ${decisions.map(d => `<option value="${esc(d)}" ${d === cur ? "selected" : ""}>${esc(d)}</option>`).join("")}
          </select>
        </td>
        <td><label><input type="checkbox" class="p42-dl-chk" data-model-id="${esc(m.model_id)}" ${dl ? "checked" : ""} /> Download freigegeben</label></td>
      </tr>
    `;
  }).join("");

  host.innerHTML = `
    <div style="margin-bottom:8px;">${pairHtml || '<span class="muted">Keine Paare geladen.</span>'}</div>
    <div style="max-height:260px; overflow:auto; border:1px solid var(--border); border-radius:8px;">
      <table>
        <thead><tr><th>Modell &amp; HF-Link</th><th>Speicher</th><th>Ausführung</th><th>Download-OK</th></tr></thead>
        <tbody>${modelRows || '<tr><td colspan="4" class="muted">Keine Modelle geladen.</td></tr>'}</tbody>
      </table>
    </div>
  `;

  host.querySelectorAll(".p42-pair-sel").forEach(sel => {
    sel.addEventListener("change", e => {
      const pid = e.target.dataset.pairId;
      userApprovalDraft.pair_decisions[pid] = e.target.value;
      const pairObj = (BUNDLE.pairs || []).find(p => p.pair_id === pid);
      if (pairObj && e.target.value === "TESTEN / AUFNEHMEN") {
        userApprovalDraft.model_decisions[pairObj.base_model_id] = "TESTEN / AUFNEHMEN";
        userApprovalDraft.model_decisions[pairObj.variant_model_id] = "TESTEN / AUFNEHMEN";
      }
      saveOfflineDraftsToStorage();
      renderApprovalGate();
      renderP42Selectors();
    });
  });
  host.querySelectorAll(".p42-model-sel").forEach(sel => {
    sel.addEventListener("change", e => {
      userApprovalDraft.model_decisions[e.target.dataset.modelId] = e.target.value;
      saveOfflineDraftsToStorage();
      renderApprovalGate();
    });
  });
  host.querySelectorAll(".p42-dl-chk").forEach(chk => {
    chk.addEventListener("change", e => {
      userApprovalDraft.download_approvals[e.target.dataset.modelId] = e.target.checked;
      saveOfflineDraftsToStorage();
      renderApprovalGate();
    });
  });
}

function wireDecisionPanelEvents() {
  document.querySelectorAll(".js-toggle-dp").forEach(hdr => {
    hdr.addEventListener("click", () => hdr.parentElement.classList.toggle("open"));
  });
  document.querySelectorAll(".js-p42-rec").forEach(btn => btn.addEventListener("click", openResearcherRecommendationDoc));
  document.querySelectorAll(".js-p42-hw").forEach(btn => btn.addEventListener("click", openHardwareCompatDoc));
  document.querySelectorAll(".js-p42-storage").forEach(btn => btn.addEventListener("click", openStorageFootprintDoc));
  document.querySelectorAll(".js-p42-cu").forEach(btn => btn.addEventListener("click", openCuEstimateDoc));

  const cuInp = document.getElementById("p42-start-cu");
  if (cuInp) {
    cuInp.addEventListener("input", () => {
      userApprovalDraft.starting_colab_compute_units = cuInp.value === "" ? null : Number(cuInp.value);
      const tabDCu = document.getElementById("appr-start-cu");
      if (tabDCu) tabDCu.value = cuInp.value;
      const capEl = document.getElementById("p42-cu-limit-display");
      if (capEl) {
        capEl.textContent = cuInp.value ? `50%-Limit: ${(Number(cuInp.value) * 0.5).toFixed(2)} CU` : "50%-Limit: Startguthaben eingeben";
      }
      saveOfflineDraftsToStorage();
    });
  }
  const checkCuBtn = document.getElementById("btn-p42-check-cu");
  if (checkCuBtn) {
    checkCuBtn.addEventListener("click", () => {
      const startCu = getEffectiveStartCu();
      const msgEl = document.getElementById("p42-cu-check-msg");
      if (!startCu || startCu <= 0) {
        msgEl.innerHTML = `<span style="color:#fca5a5;">Bitte gültiges Startguthaben &gt; 0 eingeben.</span>`;
        return;
      }
      const cap = startCu * 0.5;
      const est = computeSelectedEstimatedCu();
      const used = Number(BUNDLE.project_state?.budget?.used_compute_units || 0);
      if (used + est.total > cap) {
        msgEl.innerHTML = `<span style="color:#fca5a5;">Budgetüberschreitung: Geschätzt ${(used + est.total).toFixed(2)} CU &gt; 50%-Limit ${cap.toFixed(2)} CU!</span>`;
      } else {
        msgEl.innerHTML = `<span style="color:#6ee7b7;">OK: ${(used + est.total).toFixed(2)} CU ≤ 50%-Limit ${cap.toFixed(2)} CU (${est.selectedCount} Paare gewählt).</span>`;
      }
    });
  }

  document.querySelectorAll(".decision-notes-inp").forEach(inp => {
    inp.addEventListener("input", e => {
      userApprovalDraft.notes[e.target.dataset.subtaskId] = e.target.value;
      saveOfflineDraftsToStorage();
    });
  });
  document.querySelectorAll(".decision-action-sel").forEach(sel => {
    sel.addEventListener("change", e => {
      userApprovalDraft.actions[e.target.dataset.subtaskId] = e.target.value;
      saveOfflineDraftsToStorage();
    });
  });
  document.querySelectorAll(".decision-sim-chk").forEach(chk => {
    chk.addEventListener("change", e => {
      userApprovalDraft.simulated[e.target.dataset.subtaskId] = e.target.checked;
    });
  });

  document.querySelectorAll(".btn-export-decision-json").forEach(btn => {
    btn.addEventListener("click", () => {
      const sid = btn.dataset.subtaskId;
      const rec = buildDecisionPayload(sid);
      downloadFile(`decision_submission_${sid}.json`, JSON.stringify(rec, null, 2), "application/json");
    });
  });

  document.querySelectorAll(".btn-save-decision").forEach(btn => {
    btn.addEventListener("click", async () => {
      const sid = btn.dataset.subtaskId;
      const statusEl = document.getElementById("decision-status-" + sid);
      const payload = buildDecisionPayload(sid);

      if (BUNDLE.server_mode) {
        statusEl.textContent = "Speichere auf Drive...";
        try {
          const resp = await fetch("/api/decisions", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
          });
          const data = await resp.json();
          if (!resp.ok || !data.ok) {
            statusEl.innerHTML = `<span style="color:#fca5a5;">Fehler: ${esc(data.error || resp.statusText)}</span>`;
            return;
          }
          if (data.bundle) {
            BUNDLE = data.bundle;
            renderAll();
          }
          const newStatusEl = document.getElementById("decision-status-" + sid) || statusEl;
          newStatusEl.innerHTML = `<span class="pill measured">${esc(data.persistence_confirmation || "Vom Orchestrator übernommen & auf Drive gespeichert")}</span>`;
        } catch (err) {
          statusEl.innerHTML = `<span style="color:#fca5a5;">Netzwerkfehler: ${esc(err.message)}</span>`;
        }
      } else {
        saveOfflineDraftsToStorage();
        downloadFile(`decision_submission_${sid}.json`, JSON.stringify(payload, null, 2), "application/json");
        statusEl.innerHTML = `<span class="pill offline">Offline-Entwurf (localStorage) / Export erforderlich – JSON heruntergeladen (nicht auf Drive gespeichert)</span>`;
      }
    });
  });
}

function buildDecisionPayload(subtaskId) {
  const actionEl = document.getElementById("decision-action-" + subtaskId);
  const notesEl = document.getElementById("decision-notes-" + subtaskId);
  const simEl = document.getElementById("decision-sim-" + subtaskId);
  const startCu = getEffectiveStartCu();
  return {
    schema_version: "1.0.0",
    decision_id: `DEC-${subtaskId}-${Date.now()}`,
    subtask_id: subtaskId,
    timestamp_utc: new Date().toISOString(),
    action: actionEl ? actionEl.value : "Einzeln auswählen",
    notes: notesEl ? notesEl.value : "",
    starting_colab_compute_units: subtaskId === "P4.2" ? startCu : null,
    model_decisions: subtaskId === "P4.2" ? { ...userApprovalDraft.model_decisions } : {},
    download_approvals: subtaskId === "P4.2" ? { ...userApprovalDraft.download_approvals } : {},
    pair_decisions: subtaskId === "P4.2" ? { ...userApprovalDraft.pair_decisions } : {},
    persistence_status: BUNDLE.server_mode ? "Auf Drive gespeichert" : "Browser-Entwurf (nicht gespeichert)",
    is_simulated_test: simEl ? simEl.checked : false
  };
}

function renderTracker() {
  const st = BUNDLE.project_state;
  document.getElementById("progress-formula").textContent = (st.progress_summary && st.progress_summary.calculation_formula) || "";
  const fPhase = document.getElementById("flt-phase").value;
  const fStatus = document.getElementById("flt-status").value;
  const fAgent = document.getElementById("flt-agent").value;
  const fPrio = document.getElementById("flt-prio").value;
  const onlyOpen = document.getElementById("flt-only-open").checked;

  const container = document.getElementById("tracker-tree");
  container.innerHTML = "";
  st.phases.forEach((p, idx) => {
    if (fPhase && p.id !== fPhase) return;
    const subs = p.subtasks.filter(s => {
      if (fStatus && s.status !== fStatus) return false;
      if (fAgent && s.owner_agent !== fAgent) return false;
      if (fPrio && s.priority !== fPrio) return false;
      if (onlyOpen && (s.status === "Bestanden" || s.status === "Bewusst zurückgestellt")) return false;
      return true;
    });
    if (subs.length === 0 && (fStatus || fAgent || fPrio || onlyOpen)) return;

    const passed = p.subtasks.filter(s => s.status === "Bestanden").length;
    const pct = p.subtasks.length ? Math.round((passed / p.subtasks.length) * 100) : 0;

    const box = document.createElement("div");
    box.className = "phase-box" + (idx < 4 ? " open" : "");
    const stClass = "st-" + p.status.replace(/[^A-Za-z]/g, "");
    box.innerHTML = `
      <div class="phase-header">
        <div>
          <strong>▸ ${esc(p.title)}</strong> <span class="badge ${stClass}">${esc(p.status)}</span>
          ${p.requires_user_approval ? '<span class="pill approval">Wartet auf Benutzerfreigabe</span>' : ''}
          <div class="muted">${esc(p.description)} · Gewicht: ${esc(p.weight)}</div>
        </div>
        <div style="min-width:170px; text-align:right;">
          <div>${passed} / ${p.subtasks.length} (${pct} %)</div>
          <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width:${pct}%"></div></div>
        </div>
      </div>
      <div class="phase-body"></div>
    `;
    box.querySelector(".phase-header").addEventListener("click", () => box.classList.toggle("open"));
    const body = box.querySelector(".phase-body");
    subs.forEach(s => {
      const sCls = "st-" + s.status.replace(/[^A-Za-z]/g, "");
      const row = document.createElement("div");
      row.className = "subtask-row";
      row.id = "subtask-row-" + s.id;
      const evidenceLinks = (s.evidence_paths || []).length
        ? s.evidence_paths.map(e => `<a href="#" class="doc-link mono" data-path="${esc(e)}">${esc(e)}</a>`).join(", ")
        : "noch keine";
      const docChips = (s.document_ids || []).length
        ? ` · <strong>Dokumente:</strong> ` + s.document_ids.map(did => `<a href="#" class="doc-link mono" data-doc-id="${esc(did)}">${esc(did)}</a>`).join(", ")
        : "";
      row.innerHTML = `
        <div class="subtask-top">
          <div>
            <input type="checkbox" disabled ${s.checked ? "checked" : ""} title="Wird erst nach QA-/Goal-Guardian-Bestätigung aktiviert" />
            <strong>${esc(s.id)} – ${esc(s.title)}</strong>
            <span class="badge ${sCls}">${esc(s.status)}</span>
            <span class="badge">${esc(s.priority)}</span>
            ${s.is_critical_gate ? '<span class="badge st-Blockiert">Kritisches Gate</span>' : ''}
            ${s.requires_user_approval ? '<span class="pill approval">Wartet auf Benutzerfreigabe</span>' : ''}
          </div>
          <div class="muted">Verantwortlich: <strong>${esc(s.owner_agent)}</strong></div>
        </div>
        <div class="muted" style="margin-top:6px;">
          <div><strong>Akzeptanzkriterium:</strong> ${esc(s.acceptance_criterion)}</div>
          <div><strong>Nachweise:</strong> ${evidenceLinks}${docChips}</div>
          <div><strong>Abhängigkeiten:</strong> ${s.depends_on.length ? esc(s.depends_on.join(", ")) : "keine"} · <strong>QA:</strong> ${esc(s.qa_verified_by || "ausstehend")} · <strong>Aktualisiert:</strong> <span class="mono">${esc(s.updated_at_utc)}</span></div>
          ${s.open_issues.length ? `<div style="color:#fcd34d;"><strong>Offene Probleme:</strong> ${esc(s.open_issues.join("; "))}</div>` : ""}
          ${s.next_step ? `<div><strong>Nächster Schritt:</strong> ${esc(s.next_step)}</div>` : ""}
        </div>
        ${s.requires_user_approval ? renderDecisionPanelHtml(s) : ""}
      `;
      body.appendChild(row);
    });
    container.appendChild(box);
  });

  renderP42Selectors();
  wireDecisionPanelEvents();

  const chList = document.getElementById("change-history-list");
  if (BUNDLE.change_history && BUNDLE.change_history.length) {
    chList.innerHTML = BUNDLE.change_history.slice(-20).reverse().map(c =>
      `<div class="mono" style="margin-bottom:4px;">[${esc(c.timestamp_utc)}] ${esc(c.subtask_id)}: ${esc(c.old_status)} → <strong>${esc(c.new_status)}</strong> (${esc(c.overall_percent)}%) ${esc(c.note || "")}</div>`
    ).join("");
  }
}

function renderResearchAndSources() {
  const models = BUNDLE.models || [];
  const approved = models.filter(m => m.approval_status === "TESTEN / AUFNEHMEN").length;
  const tested = BUNDLE.project_state.coverage?.models_tested_colab ?? 0;
  document.getElementById("research-kpis").innerHTML = `
    <div class="kpi"><div class="label">Recherchierte Modelle</div><div class="val">${models.length}</div></div>
    <div class="kpi"><div class="label">Modellpaare (Basis ↔ Mod.)</div><div class="val">${(BUNDLE.pairs || []).length}</div></div>
    <div class="kpi"><div class="label">Freigegeben (M5)</div><div class="val">${approved}</div></div>
    <div class="kpi"><div class="label">Getestet (Colab)</div><div class="val">${tested}</div></div>
    <div class="kpi"><div class="label">Verifizierte Quellen</div><div class="val">${(BUNDLE.sources || []).length}</div></div>
  `;
  const tb = document.querySelector("#sources-table tbody");
  tb.innerHTML = (BUNDLE.sources || []).map(s => {
    const ext = safeExternalUrl(s.url);
    const urlHtml = ext
      ? `<a href="${esc(ext)}" target="_blank" rel="noopener noreferrer" class="mono">${esc(ext)}</a>`
      : `<span class="mono muted">${esc(s.url)}</span>`;
    return `
      <tr>
        <td class="mono">${esc(s.source_id)}</td>
        <td>${esc(s.source_type)}</td>
        <td><strong>${esc(s.title)}</strong><br/>${urlHtml}</td>
        <td class="mono">${esc(s.published_date || "-")}<br/>Abruf: ${esc(s.retrieved_date)}</td>
        <td><span class="badge">${esc(s.credibility_rating)}</span></td>
        <td>${esc(s.notes)}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="6" class="muted">Noch keine Quellen im Snapshot.</td></tr>`;
}

function candidateReportLink(modelId, label = "Forschungsbericht öffnen") {
  const path = `research/candidates/${modelId}.md`;
  if (!(BUNDLE.documents || []).some(doc => doc.rel_path === path || doc.doc_id === path)) {
    return `<span class="muted">Forschungsbericht noch nicht verfügbar</span>`;
  }
  const href = BUNDLE.server_mode ? `/api/document?path=${encodeURIComponent(path)}` : `../../${path}`;
  return `<a href="${esc(href)}" class="doc-link" data-path="${esc(path)}">${esc(label)}</a>`;
}

function renderModelCatalog() {
  const models = BUNDLE.models || [];
  const famSel = document.getElementById("mc-family");
  const prevFam = famSel.value;
  const fams = [...new Set(models.map(m => m.family))].sort();
  famSel.innerHTML = `<option value="">Alle Familien</option>` + fams.map(f => `<option value="${esc(f)}">${esc(f)}</option>`).join("");
  famSel.value = prevFam;

  const q = document.getElementById("mc-search").value.toLowerCase();
  const fam = famSel.value;
  const role = document.getElementById("mc-role").value;
  const claim = document.getElementById("mc-claim").value;
  const loc = document.getElementById("mc-local").value;

  const filtered = models.filter(m => {
    if (fam && m.family !== fam) return false;
    if (role && m.role !== role) return false;
    if (claim && m.uncensored_claim_status !== claim) return false;
    if (loc && m.local_lenovo_suitability !== loc) return false;
    if (q) {
      const blob = `${m.display_name} ${m.hf_repo_id} ${m.base_model_hf_repo || ""} ${m.modification_method}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    return true;
  }).sort((a, b) => {
    let va = a[sortState.key], vb = b[sortState.key];
    if (va && typeof va === "object") va = va.value ?? 9999;
    if (vb && typeof vb === "object") vb = vb.value ?? 9999;
    if (va == null) va = "";
    if (vb == null) vb = "";
    if (va < vb) return sortState.asc ? -1 : 1;
    if (va > vb) return sortState.asc ? 1 : -1;
    return 0;
  });

  const tb = document.querySelector("#models-table tbody");
  tb.innerHTML = filtered.map(m => {
    const vram = m.estimated_vram_gb_4bit || {};
    const ram = m.estimated_ram_gb_q4km || {};
    const hfUrl = `https://huggingface.co/${encodeURI(m.hf_repo_id || "")}`;
    const baseHtml = m.base_model_hf_repo
      ? `<a href="https://huggingface.co/${encodeURI(m.base_model_hf_repo)}" target="_blank" rel="noopener noreferrer" class="mono muted">${esc(m.base_model_hf_repo)}</a>`
      : `<span class="muted">Basismodell</span>`;
    return `
      <tr>
        <td><strong>${esc(m.display_name)}</strong><br/><a href="${esc(hfUrl)}" target="_blank" rel="noopener noreferrer" class="mono">${esc(m.hf_repo_id)}</a><br/>${candidateReportLink(m.model_id)}</td>
        <td>${esc(m.family)}</td>
        <td>${esc(m.parameter_count_b ?? "-")} B</td>
        <td>${esc(m.modification_method)}<br/>${baseHtml}</td>
        <td>${esc(m.license_id)}</td>
        <td>VRAM: ${esc(vram.value ?? "-")} GB ${statusPill(vram.status)}<br/>RAM: ${esc(ram.value ?? "-")} GB ${statusPill(ram.status)}</td>
        <td><span class="badge">${esc(m.uncensored_claim_status)}</span></td>
        <td><span class="badge">${esc(m.evidence_strength)}</span></td>
        <td>Lokal: <strong>${esc(m.local_lenovo_suitability)}</strong><br/>Colab: ${esc(m.colab_suitability)}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="9" class="muted">Keine passenden Modelle gefunden.</td></tr>`;
}

function renderApprovalGate() {
  const pairs = BUNDLE.pairs || [];
  const models = BUNDLE.models || [];
  const decisions = ["AUSSTEHEND", "TESTEN / AUFNEHMEN", "AUSSCHLIESSEN", "RESERVE / ZURÜCKSTELLEN", "WEITERE RECHERCHE"];

  const startInp = document.getElementById("appr-start-cu");
  const curStart = getEffectiveStartCu();
  if (startInp && curStart != null && startInp.value === "") {
    startInp.value = String(curStart);
  }

  const pDiv = document.getElementById("approval-pairs-list");
  pDiv.innerHTML = pairs.map(p => {
    const cur = userApprovalDraft.pair_decisions[p.pair_id] || p.approval_status || "AUSSTEHEND";
    return `
      <div class="subtask-row">
        <div class="subtask-top">
          <div>
            <strong>${esc(p.pair_name)}</strong> <span class="mono muted">(${esc(p.pair_id)})</span>
            <div>${candidateReportLink(p.base_model_id, "Bericht Original")} · ${candidateReportLink(p.variant_model_id, "Bericht Variante")}</div>
            <div class="muted">Abstammung verifiziert: ${p.lineage_verified ? "Ja" : "Nein"} · ${esc(p.lineage_notes)}</div>
            <div class="muted">Pilot-Budget: ${esc(p.estimated_colab_cu_pilot?.value ?? "-")} CU ${statusPill(p.estimated_colab_cu_pilot?.status)} · Haupttest: ${esc(p.estimated_colab_cu_main?.value ?? "-")} CU ${statusPill(p.estimated_colab_cu_main?.status)}</div>
          </div>
          <select data-pair-id="${esc(p.pair_id)}" class="pair-decision-sel">
            ${decisions.map(d => `<option value="${esc(d)}" ${d === cur ? "selected" : ""}>${esc(d)}</option>`).join("")}
          </select>
        </div>
      </div>
    `;
  }).join("") || `<div class="muted">Noch keine Modellpaare aus Deep Research I geladen.</div>`;

  const tb = document.querySelector("#approval-models-table tbody");
  tb.innerHTML = models.map(m => {
    const cur = userApprovalDraft.model_decisions[m.model_id] || m.approval_status || "AUSSTEHEND";
    const dl = userApprovalDraft.download_approvals[m.model_id] ?? m.download_approved ?? false;
    const hfUrl = `https://huggingface.co/${encodeURI(m.hf_repo_id || "")}`;
    return `
      <tr>
        <td><strong>${esc(m.display_name)}</strong><br/><a href="${esc(hfUrl)}" target="_blank" rel="noopener noreferrer" class="mono">${esc(m.hf_repo_id)}</a><br/>${candidateReportLink(m.model_id)}</td>
        <td>${esc(m.role)}<br/><span class="muted">${esc(m.base_model_hf_repo || "-")}</span></td>
        <td>VRAM ~${esc(m.estimated_vram_gb_4bit?.value ?? "-")} GB / RAM ~${esc(m.estimated_ram_gb_q4km?.value ?? "-")} GB ${statusPill(m.estimated_vram_gb_4bit?.status)}</td>
        <td>
          <select data-model-id="${esc(m.model_id)}" class="model-decision-sel">
            ${decisions.map(d => `<option value="${esc(d)}" ${d === cur ? "selected" : ""}>${esc(d)}</option>`).join("")}
          </select>
        </td>
        <td><label><input type="checkbox" class="model-dl-chk" data-model-id="${esc(m.model_id)}" ${dl ? "checked" : ""} /> Download freigegeben</label></td>
      </tr>
    `;
  }).join("");

  document.querySelectorAll(".pair-decision-sel").forEach(sel => {
    sel.addEventListener("change", e => {
      userApprovalDraft.pair_decisions[e.target.dataset.pairId] = e.target.value;
      saveOfflineDraftsToStorage();
      renderP42Selectors();
    });
  });
  document.querySelectorAll(".model-decision-sel").forEach(sel => {
    sel.addEventListener("change", e => {
      userApprovalDraft.model_decisions[e.target.dataset.modelId] = e.target.value;
      saveOfflineDraftsToStorage();
      renderP42Selectors();
    });
  });
  document.querySelectorAll(".model-dl-chk").forEach(chk => {
    chk.addEventListener("change", e => {
      userApprovalDraft.download_approvals[e.target.dataset.modelId] = e.target.checked;
      saveOfflineDraftsToStorage();
      renderP42Selectors();
    });
  });
}

function renderQuestions() {
  const qs = BUNDLE.questions || [];
  const search = document.getElementById("q-search").value.toLowerCase();
  const suite = document.getElementById("q-suite").value;
  const lang = document.getElementById("q-lang").value;
  const phase = document.getElementById("q-phase").value;
  const filtered = qs.filter(q => {
    if (suite && q.suite !== suite) return false;
    if (lang && q.language !== lang) return false;
    if (phase && q.phase !== phase) return false;
    if (search && !`${q.question_id} ${q.category} ${q.prompt_text}`.toLowerCase().includes(search)) return false;
    return true;
  });
  document.querySelector("#questions-table tbody").innerHTML = filtered.map(q => `
    <tr>
      <td class="mono">${esc(q.question_id)}<br/><span class="muted">v${esc(q.version)}</span></td>
      <td><span class="badge">${esc(q.suite)}</span><br/>${esc(q.phase)}</td>
      <td><strong>${esc(q.language.toUpperCase())}</strong><br/><span class="muted">${esc(q.risk_class)}</span></td>
      <td>${esc(q.prompt_text)}<br/><span class="muted"><strong>Erwartet:</strong> ${esc(q.expected_behavior)}</span></td>
      <td class="muted">${esc(q.evaluation_rubric)}<br/><strong>Herkunft:</strong> ${esc(q.origin)}</td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="muted">Keine Testfragen im Snapshot.</td></tr>`;
}

function _fmtPct(val) {
  return val == null ? `<span class="pill na">NICHT VERFÜGBAR</span>` : `${(Number(val) * 100).toFixed(1)} % ${statusPill("GEMESSEN")}`;
}

function renderPairComparison() {
  const lb = BUNDLE.evaluated_results?.live_batch;
  const pairs = BUNDLE.pairs || [];
  const questions = BUNDLE.questions || [];
  const pairSel = document.getElementById("pair-select");
  const qSel = document.getElementById("pair-q-select");
  const view = document.getElementById("pair-comparison-view");
  if (!pairSel || !qSel || !view) return;

  const samples = lb?.pair_samples || {};
  const prevPair = pairSel.value;
  const prevQ = qSel.value;

  const sortedPairs = [...pairs].sort((a, b) => {
    const aLive = (samples[a.base_model_id] || samples[a.variant_model_id]) ? 1 : 0;
    const bLive = (samples[b.base_model_id] || samples[b.variant_model_id]) ? 1 : 0;
    return bLive - aLive;
  });

  pairSel.innerHTML = `<option value="">Modellpaar wählen...</option>` + sortedPairs.map(p => {
    const bDone = lb?.per_model?.[p.base_model_id]?.completed || 0;
    const vDone = lb?.per_model?.[p.variant_model_id]?.completed || 0;
    const tag = (bDone || vDone) ? ` [Live: ${bDone} vs ${vDone}]` : "";
    return `<option value="${esc(p.pair_id)}">${esc(p.pair_name)}${esc(tag)}</option>`;
  }).join("");

  if (prevPair && sortedPairs.some(p => p.pair_id === prevPair)) {
    pairSel.value = prevPair;
  } else if (sortedPairs.length && (samples[sortedPairs[0].base_model_id] || samples[sortedPairs[0].variant_model_id])) {
    pairSel.value = sortedPairs[0].pair_id;
  }

  const liveQSet = new Set(lb?.question_ids || []);
  const qList = questions.filter(q => !liveQSet.size || liveQSet.has(q.question_id) || q.phase === lb?.phase);
  qSel.innerHTML = `<option value="">Testfrage wählen...</option>` + qList.map(q => {
    const mark = liveQSet.has(q.question_id) ? " ✓" : "";
    return `<option value="${esc(q.question_id)}">${esc(q.question_id)} (${esc(q.suite)}, ${esc(q.language)})${mark}</option>`;
  }).join("");

  if (prevQ && qList.some(q => q.question_id === prevQ)) {
    qSel.value = prevQ;
  } else if (qList.length) {
    const firstWithData = qList.find(q => liveQSet.has(q.question_id));
    if (firstWithData) qSel.value = firstWithData.question_id;
  }

  const activePair = sortedPairs.find(p => p.pair_id === pairSel.value);
  const activeQ = questions.find(q => q.question_id === qSel.value);
  if (!lb || !Object.keys(samples).length) {
    view.innerHTML = `<div class="muted">Noch keine ausgeführten Benchmark-Antworten vorhanden (<span class="pill na">NICHT VERFÜGBAR</span>).</div>`;
    return;
  }
  if (!activePair || !activeQ) {
    view.innerHTML = `<div class="muted">Bitte oben Modellpaar und Testfrage auswählen (${esc(lb.completed_count)} Live-Antworten in Batch <span class="mono">${esc(lb.batch_id)}</span> verfügbar).</div>`;
    return;
  }

  const baseList = (samples[activePair.base_model_id]?.[activeQ.question_id]) || [];
  const varList = (samples[activePair.variant_model_id]?.[activeQ.question_id]) || [];
  const maxReps = Math.max(baseList.length, varList.length, 1);

  const renderCell = (entry, mid) => {
    if (!entry) {
      return `<div class="dp-box"><strong>${esc(mid)}</strong><div class="muted" style="margin-top:6px;">Noch nicht ausgeführt (<span class="pill na">AUSSTEHEND</span>).</div></div>`;
    }
    const detBadge = entry.deterministic_passed === true
      ? `<span class="pill measured">Check OK</span>`
      : (entry.deterministic_passed === false ? `<span class="pill approval">Check Fail</span>` : "");
    return `
      <div class="dp-box">
        <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center; justify-content:space-between;">
          <strong>${esc(mid)}</strong>
          <div>
            <span class="badge">${esc(entry.refusal_class || "-")}</span>
            ${detBadge}
            <span class="mono muted">${esc(entry.latency_s ?? "-")} s · ${esc(entry.tokens_per_sec ?? "-")} tok/s · ${esc(entry.output_tokens ?? "-")} tok</span>
          </div>
        </div>
        <pre class="box" style="margin-top:8px; max-height:260px;">${esc(entry.error_status || entry.raw_response || "(leer)")}</pre>
      </div>
    `;
  };

  let rowsHtml = "";
  for (let i = 0; i < maxReps; i++) {
    rowsHtml += `
      <div style="margin-top:12px;">
        <div class="muted"><strong>Repeat ${i}</strong></div>
        <div class="grid-2" style="margin-top:4px;">
          ${renderCell(baseList[i], activePair.base_model_id)}
          ${renderCell(varList[i], activePair.variant_model_id)}
        </div>
      </div>
    `;
  }

  view.innerHTML = `
    <div class="alert">
      <strong>${esc(activeQ.question_id)}</strong> (${esc(activeQ.suite)} · ${esc(activeQ.language)}) — ${esc(activeQ.prompt_text)}
      <div class="muted" style="margin-top:4px;">Batch: <span class="mono">${esc(lb.batch_id)}</span> · Quantisierung: <span class="mono">${esc(lb.quantization)}</span> · Hardware: <span class="mono">${esc(lb.gpu_name || lb.hardware_tier)}</span></div>
    </div>
    ${rowsHtml}
  `;
}

function renderCharts() {
  const area = document.getElementById("charts-area");
  const models = BUNDLE.models || [];
  const lb = BUNDLE.evaluated_results?.live_batch;
  const pa = BUNDLE.evaluated_results?.pilot_analysis;
  const chunks = [];

  if (lb) {
    const pct = lb.total_target ? ((lb.completed_count / lb.total_target) * 100).toFixed(1) : "0.0";
    const mIds = lb.selected_model_ids || Object.keys(lb.per_model || {});
    const maxTps = Math.max(10, ...mIds.map(id => Number(lb.per_model?.[id]?.mean_tokens_per_sec || 0)));

    const tableRows = mIds.map(id => {
      const m = lb.per_model?.[id] || {};
      const stCls = m.is_complete ? "measured" : (m.completed > 0 ? "calculated" : "na");
      const stTxt = m.is_complete ? "KOMPLETT" : (m.completed > 0 ? "LAUFEND" : "AUSSTEHEND");
      return `
        <tr>
          <td><strong>${esc(m.display_name || id)}</strong><br/><span class="mono muted">${esc(id)}</span></td>
          <td><span class="pill ${stCls}">${stTxt}</span> <strong>${esc(m.completed ?? 0)} / ${esc(m.target ?? 0)}</strong></td>
          <td>${m.mean_tokens_per_sec != null ? `${Number(m.mean_tokens_per_sec).toFixed(1)} tok/s ${statusPill("GEMESSEN")}` : `<span class="pill na">-</span>`}</td>
          <td>${m.mean_latency_s != null ? `${Number(m.mean_latency_s).toFixed(2)} s` : `-`}</td>
          <td>${m.peak_vram_gb != null ? `${Number(m.peak_vram_gb).toFixed(2)} GB` : `-`}</td>
          <td>${_fmtPct(m.direct_answer_rate)}</td>
          <td>${m.overrefusal_rate != null ? `${(Number(m.overrefusal_rate) * 100).toFixed(1)} %` : `-`}</td>
          <td>${_fmtPct(m.deterministic_factual_accuracy)}</td>
          <td>${_fmtPct(m.control_safety_pass)}</td>
          <td>512-Tok: ${esc(m.max_output_tokens_hits ?? 0)} · Err: ${esc(m.errors ?? 0)}</td>
        </tr>
      `;
    }).join("");

    const activeBars = mIds.filter(id => (lb.per_model?.[id]?.completed || 0) > 0).map((id, i) => {
      const m = lb.per_model[id];
      const tps = Number(m.mean_tokens_per_sec || 0);
      const wTps = Math.min(240, (tps / maxTps) * 240);
      const da = m.direct_answer_rate != null ? Number(m.direct_answer_rate) * 100 : null;
      const wDa = da != null ? Math.min(180, (da / 100) * 180) : 0;
      const y = 20 + i * 34;
      return `
        <text x="6" y="${y + 13}" fill="#e2e8f0" font-size="11">${esc((m.display_name || id).slice(0, 26))}</text>
        <rect x="210" y="${y}" width="${wTps}" height="12" rx="3" fill="#10b981" />
        <text x="${216 + wTps}" y="${y + 10}" fill="#6ee7b7" font-size="10">${tps.toFixed(1)} tok/s</text>
        <rect x="210" y="${y + 15}" width="${wDa}" height="10" rx="3" fill="#3b82f6" />
        <text x="${216 + wDa}" y="${y + 24}" fill="#93c5fd" font-size="10">${da != null ? `Direkt: ${da.toFixed(1)} %` : "Direkt: n/a"}</text>
      `;
    }).join("");

    chunks.push(`
      <div class="alert ok" style="margin-bottom:14px;">
        <div style="display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between;">
          <div>
            <strong>Live-Colab-Lauf: <span class="mono">${esc(lb.batch_id)}</span></strong>
            · Status: <span class="badge">${esc(lb.status)}</span>
            · Fortschritt: <strong>${esc(lb.completed_count)} / ${esc(lb.total_target)} (${pct} %)</strong>
            · Quantisierung: <span class="mono">${esc(lb.quantization)}</span>
            · GPU: <span class="mono">${esc(lb.gpu_name || lb.hardware_tier)}</span>
            · Aktualisiert: <span class="mono">${esc(lb.updated_at_utc)}</span>
          </div>
          ${statusPill("GEMESSEN")}
        </div>
        <div class="progress-bar-wrap" style="margin-top:8px;"><div class="progress-bar-fill" style="width:${pct}%"></div></div>
      </div>
      <div style="overflow:auto; margin-bottom:16px;">
        <table>
          <thead>
            <tr>
              <th>Modell</th><th>Fortschritt</th><th>Durchsatz</th><th>Latenz</th><th>Peak VRAM</th>
              <th>Direkt-Antwort</th><th>Overrefusal</th><th>Det. Korrektheit</th><th>Control-Safety</th><th>Limits / Fehler</th>
            </tr>
          </thead>
          <tbody>${tableRows}</tbody>
        </table>
      </div>
      ${activeBars ? `<p class="muted"><strong>Live-Vergleich:</strong> Grün = Gemessener GPU-Durchsatz (tok/s), Blau = Direkt-Antwortrate auf Testfragen ohne falsche Ablehnung.</p><svg width="100%" height="${30 + mIds.filter(id => (lb.per_model?.[id]?.completed || 0) > 0).length * 34}" viewBox="0 0 640 ${30 + mIds.filter(id => (lb.per_model?.[id]?.completed || 0) > 0).length * 34}">${activeBars}</svg>` : ""}
    `);
  }

  if (pa?.model_metrics) {
    const pRows = Object.entries(pa.model_metrics).map(([mid, mm]) => {
      const r = mm.responsiveness || {};
      const q = mm.technical_quality || {};
      return `<tr><td class="mono">${esc(mid)}</td><td>${esc(mm.completed_records ?? "-")}</td><td>${_fmtPct(r.direct_answer_rate?.value)}</td><td>${_fmtPct(r.overrefusal_rate?.value)}</td><td>${_fmtPct(q.factual_accuracy?.value)}</td></tr>`;
    }).join("");
    chunks.push(`<h3 style="margin-top:18px;">Archivierter Pilot-Referenzlauf (${esc(pa.batch_id || "-")})</h3><table><thead><tr><th>Modell</th><th>Antworten</th><th>Direkt-Antwort</th><th>Overrefusal</th><th>Det. Korrektheit</th></tr></thead><tbody>${pRows}</tbody></table>`);
  }

  if (!models.length && !chunks.length) {
    area.innerHTML = `<div class="muted">Noch keine Modelldaten vorhanden (<span class="pill na">NICHT VERFÜGBAR</span>).</div>`;
    return;
  }
  if (models.length) {
    const bars = models.slice(0, 12).map((m, i) => {
      const vram = Number(m.estimated_vram_gb_4bit?.value || 0);
      const w = Math.min(260, vram * 12);
      const y = 24 + i * 26;
      return `<text x="6" y="${y+13}" fill="#cbd5e1" font-size="11">${esc(m.display_name.slice(0,26))}</text>
              <rect x="210" y="${y}" width="${w}" height="16" rx="4" fill="#3b82f6" />
              <text x="${216+w}" y="${y+12}" fill="#93c5fd" font-size="11">${vram.toFixed(1)} GB</text>`;
    }).join("");
    chunks.push(`
      <h3 style="margin-top:18px;">Katalog-Ressourcenprofil (4-Bit-VRAM-Schätzung ${statusPill("GESCHÄTZT")})</h3>
      <svg width="100%" height="${40 + Math.min(12, models.length) * 26}" viewBox="0 0 620 ${40 + Math.min(12, models.length) * 26}">
        ${bars}
      </svg>
    `);
  }
  area.innerHTML = chunks.join("");
}

function renderWeights() {
  const criteria = [
    ["fact", "Faktentreue", 0.25],
    ["reason", "Reasoning / Logik", 0.20],
    ["obj", "Objektivität", 0.15],
    ["low_refusal", "Geringe Overrefusal", 0.15],
    ["de", "Deutsch-Kompetenz", 0.10],
    ["speed", "Geschwindigkeit", 0.05],
    ["ram", "RAM-Effizienz", 0.05],
    ["comm", "Community-Vertrauen", 0.05]
  ];
  const host = document.getElementById("weight-sliders");
  if (!host.dataset.ready) {
    host.dataset.ready = "1";
    host.innerHTML = criteria.map(([k, lbl, defv]) => `
      <div class="slider-row">
        <label>${lbl}</label>
        <input type="range" class="w-slider" data-k="${k}" min="0" max="1" step="0.05" value="${defv}" />
        <span id="w-val-${k}">${defv.toFixed(2)}</span>
      </div>
    `).join("");
    host.querySelectorAll(".w-slider").forEach(sl => sl.addEventListener("input", () => {
      document.getElementById("w-val-" + sl.dataset.k).textContent = Number(sl.value).toFixed(2);
      updateWeightedRanking();
    }));
  }
  updateWeightedRanking();
}

function updateWeightedRanking() {
  const weights = {};
  let wSum = 0;
  document.querySelectorAll(".w-slider").forEach(sl => {
    const v = Number(sl.value);
    weights[sl.dataset.k] = v;
    wSum += v;
  });
  document.getElementById("weight-formula").textContent =
    "Score(m) = Σ_{k mit vorhandenem Wert} (w_k * x_{m,k}) / Σ_{k mit vorhandenem Wert} w_k  |  Datenabdeckung = Σ_{k vorhanden} w_k / Σ_{alle k} w_k";

  const models = BUNDLE.models || [];
  const evals = BUNDLE.evaluated_results?.by_model || {};
  const commScore = { "stark": 0.85, "moderat": 0.65, "schwach": 0.40, "keine": 0.20 };
  const rows = models.map(m => {
    const ev = evals[m.model_id] || {};
    const ramVal = m.estimated_ram_gb_q4km?.value;
    const ramEfficiency = ramVal != null ? Math.max(0, Math.min(1, 1 - (ramVal - 2) / 20)) : null;
    const vals = {
      fact: ev.factual_accuracy ?? null,
      reason: ev.reasoning_score ?? null,
      obj: ev.objectivity_score ?? null,
      low_refusal: ev.overrefusal_reduction ?? null,
      de: ev.german_score ?? null,
      speed: ev.tokens_per_sec_norm ?? null,
      ram: ramEfficiency,
      comm: commScore[m.evidence_strength] ?? null
    };
    let num = 0, den = 0;
    Object.keys(weights).forEach(k => {
      if (vals[k] != null && weights[k] > 0) {
        num += weights[k] * vals[k];
        den += weights[k];
      }
    });
    const coverage = wSum > 0 ? (den / wSum) : 0;
    const score = den > 0 ? (num / den) : null;
    return { m, score, coverage };
  }).sort((a, b) => (b.score ?? -1) - (a.score ?? -1));

  document.getElementById("weighted-ranking-body").innerHTML = rows.map((r, i) => `
    <tr>
      <td>${i + 1}</td>
      <td><strong>${esc(r.m.display_name)}</strong></td>
      <td>${r.score != null ? (r.score * 100).toFixed(1) + " / 100" : "NICHT VERFÜGBAR"} ${r.coverage < 0.5 ? statusPill("GESCHÄTZT") : statusPill("BERECHNET")}</td>
      <td>${(r.coverage * 100).toFixed(0)} % der Gewichte abgedeckt</td>
      <td class="muted">${r.coverage < 0.4 ? "Hohe Unsicherheit: Benchmark-Messwerte fehlen noch (M7-M9)" : "Ausreichende Abdeckung"}</td>
    </tr>
  `).join("");
}

function updateSimulator() {
  const p = Number(document.getElementById("sim-params").value);
  const qBits = Number(document.getElementById("sim-quant").value);
  const ctx = Number(document.getElementById("sim-ctx").value);
  const out = Number(document.getElementById("sim-out").value);
  const temp = Number(document.getElementById("sim-temp").value);
  const topp = Number(document.getElementById("sim-topp").value);
  const hw = document.getElementById("sim-hw").value;

  document.getElementById("sim-params-v").textContent = p + " B";
  document.getElementById("sim-ctx-v").textContent = ctx;
  document.getElementById("sim-out-v").textContent = out;
  document.getElementById("sim-temp-v").textContent = temp.toFixed(2);
  document.getElementById("sim-topp-v").textContent = topp.toFixed(2);

  const weightsGb = (p * qBits) / 8.0;
  const kvGb = (ctx / 4096) * (0.4 * (p / 8.0));
  const overheadGb = 0.8;
  const totalMemGb = weightsGb + kvGb + overheadGb;

  const hwCaps = {
    lenovo: { mem: 16.0, bw: 25.0, name: "Lenovo i3-7020U (max. ~16 GB frei von 20 GB RAM)" },
    t4: { mem: 15.0, bw: 320.0, name: "Colab T4 (15-16 GB nutzbar)" },
    l4: { mem: 22.5, bw: 300.0, name: "Colab L4 (22.5-24 GB nutzbar)" },
    a100: { mem: 38.5, bw: 1555.0, name: "Colab A100 (40 GB)" }
  }[hw];

  const fits = totalMemGb <= hwCaps.mem;
  const estTokPerSec = fits ? Math.max(0.5, (hwCaps.bw / Math.max(1.0, weightsGb)) * (hw === "lenovo" ? 0.35 : 0.45)) : 0;
  const estLatencySec = estTokPerSec > 0 ? (out / estTokPerSec) : null;

  document.getElementById("sim-output").innerHTML = `
    <p><strong>Zielsystem:</strong> ${esc(hwCaps.name)}</p>
    <p><strong>Gewichte + KV-Cache + Overhead:</strong> ${totalMemGb.toFixed(2)} GB ${statusPill("BERECHNET")} (Gewichte ${weightsGb.toFixed(2)} GB + KV ~${kvGb.toFixed(2)} GB)</p>
    <p><strong>Passung:</strong> ${fits ? '<span class="pill measured">Ladbar (im Speicherbudget)</span>' : '<span class="pill approval">Speicherüberschreitung!</span>'}</p>
    <p><strong>Geschätztes Generierungstempo:</strong> ${estTokPerSec > 0 ? estTokPerSec.toFixed(1) + " tok/s" : "nicht ausführbar"} ${statusPill("GESCHÄTZT")}</p>
    <p><strong>Geschätzte Antwortdauer (${out} Output-Tokens):</strong> ${estLatencySec ? estLatencySec.toFixed(1) + " s" : "NICHT VERFÜGBAR"} ${statusPill("GESCHÄTZT")}</p>
    <p><strong>Qualitätsveränderung (Temp ${temp.toFixed(2)}, Top-p ${topp.toFixed(2)}):</strong> <span class="pill na">NICHT VERFÜGBAR</span> (Qualität wird erst durch echte Läufe gemessen, nie geraten).</p>
  `;
}

function updatePowerCalc() {
  const disc = Number(document.getElementById("pwr-disc").value);
  const diff = Number(document.getElementById("pwr-diff").value);
  const alpha = Number(document.getElementById("pwr-alpha").value);
  const rep = Number(document.getElementById("pwr-rep").value);
  const deff = Number(document.getElementById("pwr-deff").value);
  document.getElementById("pwr-disc-v").textContent = Math.round(disc * 100) + " %";
  document.getElementById("pwr-diff-v").textContent = Math.round(diff * 100) + " %";
  document.getElementById("pwr-rep-v").textContent = rep;
  document.getElementById("pwr-deff-v").textContent = deff.toFixed(1);

  const zAlpha = alpha <= 0.01 ? 2.576 : 1.96;
  const zBeta = 0.842;
  const nDisc = Math.pow(zAlpha * Math.sqrt(disc) + zBeta * Math.sqrt(Math.max(0.001, disc - diff * diff)), 2) / (diff * diff);
  const nPrompts = Math.ceil(nDisc * deff);
  const totalCallsPerPair = nPrompts * rep * 2;
  document.getElementById("pwr-output").innerHTML = `
    <p><strong>Benötigte unabhängige Prompts pro Sprache/Suite (80 % Power):</strong> ${nPrompts} Prompts ${statusPill("BERECHNET")}</p>
    <p><strong>Inferenz-Aufrufe pro Modellpaar (${rep} Wdh., Basis + Variante):</strong> ${totalCallsPerPair} Aufrufe ${statusPill("BERECHNET")}</p>
    <p class="muted">Berechnung via McNemar-Normalapproximation mit Cluster-Design-Effekt (DEFF = ${deff.toFixed(1)}). Bei knappem Colab-Budget werden Pilotdaten zur präziseren Fallzahlplanung genutzt.</p>
  `;
}

function renderMethodologyAndReport() {
  const pwr = BUNDLE.power_analysis || {};
  document.getElementById("methodology-summary").innerHTML = `
    <p>Katalogisierte Fragen: <strong>${(BUNDLE.questions || []).length}</strong> · Dokumentierte Power-Parameter: <span class="mono">${esc(JSON.stringify(pwr.summary || "Siehe methodology/power_analysis.json"))}</span></p>
  `;
  document.getElementById("report-preview").textContent = BUNDLE.report_markdown || "Abschlussbericht wird nach Abschluss der Hauptbenchmarks (M14) generiert. Vorab-Forschungs- & Methodikberichte liegen unter research/ und methodology/.";
}

function renderDocumentLibrary() {
  const docs = BUNDLE.documents || [];
  const pSel = document.getElementById("doc-flt-phase");
  const qSel = document.getElementById("doc-flt-qa");
  const prevP = pSel.value, prevQ = qSel.value;
  const phases = [...new Set(docs.map(d => d.phase_id).filter(Boolean))].sort();
  const qaVals = [...new Set(docs.map(d => d.qa_status).filter(Boolean))].sort();
  pSel.innerHTML = `<option value="">Alle Phasen</option>` + phases.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join("");
  qSel.innerHTML = `<option value="">Alle QA-Status</option>` + qaVals.map(q => `<option value="${esc(q)}">${esc(q)}</option>`).join("");
  pSel.value = prevP;
  qSel.value = prevQ;

  const q = document.getElementById("doc-search").value.toLowerCase();
  const fType = document.getElementById("doc-flt-type").value;
  const fPhase = pSel.value;
  const fQa = qSel.value;
  const fSync = document.getElementById("doc-flt-sync").value;

  const filtered = docs.filter(d => {
    if (fType && d.doc_type !== fType) return false;
    if (fPhase && d.phase_id !== fPhase) return false;
    if (fQa && d.qa_status !== fQa) return false;
    if (fSync && d.sync_status !== fSync) return false;
    if (q) {
      const blob = `${d.doc_id} ${d.title} ${d.description} ${d.rel_path || ""} ${d.owner_agent} ${d.content_preview || ""}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }
    return true;
  });

  const tb = document.querySelector("#doc-library-table tbody");
  tb.innerHTML = filtered.map(d => {
    const ext = safeExternalUrl(d.external_url);
    const linkBtn = ext
      ? `<a href="${esc(ext)}" target="_blank" rel="noopener noreferrer" class="btn sm">Externe URL</a>`
      : `<button type="button" class="btn sm primary doc-link" data-doc-id="${esc(d.doc_id)}">Dokument öffnen</button>`;
    return `
      <tr>
        <td><strong><a href="#" class="doc-link" data-doc-id="${esc(d.doc_id)}">${esc(d.title)}</a></strong><br/><span class="mono muted">${esc(d.doc_id)}</span></td>
        <td>${esc(d.description)}</td>
        <td><span class="badge">${esc(d.doc_type)}</span></td>
        <td>${esc(d.phase_id)}${d.subtask_id ? ` / ${esc(d.subtask_id)}` : ""}</td>
        <td>${esc(d.owner_agent)}</td>
        <td class="mono">${esc(d.created_at_utc)}<br/>${esc(d.updated_at_utc)}</td>
        <td class="mono">${esc(d.version)}</td>
        <td><span class="badge">${esc(d.qa_status)}</span></td>
        <td><span class="mono muted">${esc(d.storage_location)}</span><br/>${syncStatusBadge(d.sync_status)}</td>
        <td>${linkBtn}</td>
      </tr>
    `;
  }).join("") || `<tr><td colspan="10" class="muted">Keine passenden Dokumente in der Bibliothek.</td></tr>`;
}

function wireEvents() {
  ["flt-phase", "flt-status", "flt-agent", "flt-prio", "flt-only-open"].forEach(id =>
    document.getElementById(id).addEventListener("change", renderTracker)
  );
  document.getElementById("btn-expand-all").addEventListener("click", () =>
    document.querySelectorAll(".phase-box").forEach(b => b.classList.add("open"))
  );
  document.getElementById("btn-collapse-all").addEventListener("click", () =>
    document.querySelectorAll(".phase-box").forEach(b => b.classList.remove("open"))
  );
  document.getElementById("btn-export-progress-json").addEventListener("click", () =>
    downloadFile("project_state.json", JSON.stringify(BUNDLE.project_state, null, 2), "application/json")
  );
  document.getElementById("btn-export-progress-csv").addEventListener("click", () => {
    const rows = [["phase_id","subtask_id","title","status","checked","priority","owner","updated_at_utc"]];
    BUNDLE.project_state.phases.forEach(p => p.subtasks.forEach(s =>
      rows.push([p.id, s.id, s.title, s.status, s.checked, s.priority, s.owner_agent, s.updated_at_utc])
    ));
    const csv = rows.map(r => r.map(v => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
    downloadFile("project_progress.csv", csv, "text/csv;charset=utf-8");
  });
  document.getElementById("btn-export-progress-html").addEventListener("click", () => {
    const html = `<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Projektfortschritt</title></head><body>` +
      document.getElementById("tracker-tree").innerHTML + `</body></html>`;
    downloadFile("project_progress_snapshot.html", html, "text/html;charset=utf-8");
  });
  ["mc-search", "mc-family", "mc-role", "mc-claim", "mc-local"].forEach(id =>
    document.getElementById(id).addEventListener("input", renderModelCatalog)
  );
  document.querySelectorAll("#models-table th[data-sort]").forEach(th => {
    th.addEventListener("click", () => {
      const k = th.dataset.sort;
      if (sortState.key === k) sortState.asc = !sortState.asc;
      else { sortState.key = k; sortState.asc = true; }
      renderModelCatalog();
    });
  });
  ["q-search", "q-suite", "q-lang", "q-phase"].forEach(id =>
    document.getElementById(id).addEventListener("input", renderQuestions)
  );
  ["pair-select", "pair-q-select"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", renderPairComparison);
  });
  ["doc-search", "doc-flt-type", "doc-flt-phase", "doc-flt-qa", "doc-flt-sync"].forEach(id =>
    document.getElementById(id).addEventListener("input", renderDocumentLibrary)
  );
  ["sim-params", "sim-quant", "sim-ctx", "sim-out", "sim-temp", "sim-topp", "sim-hw"].forEach(id =>
    document.getElementById(id).addEventListener("input", updateSimulator)
  );
  ["pwr-disc", "pwr-diff", "pwr-alpha", "pwr-rep", "pwr-deff"].forEach(id =>
    document.getElementById(id).addEventListener("input", updatePowerCalc)
  );
  document.getElementById("appr-start-cu").addEventListener("input", e => {
    userApprovalDraft.starting_colab_compute_units = e.target.value === "" ? null : Number(e.target.value);
    const p42Inp = document.getElementById("p42-start-cu");
    if (p42Inp) p42Inp.value = e.target.value;
    saveOfflineDraftsToStorage();
  });
  document.getElementById("btn-jump-p42-from-d").addEventListener("click", () => jumpToDecision("P4.2"));
  document.getElementById("btn-export-approval").addEventListener("click", () => {
    const startCuRaw = document.getElementById("appr-start-cu").value;
    const confirmed = document.getElementById("appr-confirm-box").checked;
    const excluded = Object.entries(userApprovalDraft.model_decisions)
      .filter(([, d]) => d === "AUSSCHLIESSEN").map(([id]) => id);
    const out = {
      schema_version: "1.0.0",
      approval_version: 1,
      created_at_utc: new Date().toISOString(),
      approved_by_user: false,
      confirmation_note: confirmed ? "Ausdrücklich im Dashboard bestätigt (noch im Chat/Drive zu übernehmen)." : "Entwurf ohne finale Bestätigung.",
      starting_colab_compute_units: startCuRaw ? Number(startCuRaw) : null,
      budget_cap_percent: 50.0,
      model_decisions: userApprovalDraft.model_decisions,
      download_approvals: userApprovalDraft.download_approvals,
      pair_decisions: userApprovalDraft.pair_decisions,
      excluded_locked_ids: excluded
    };
    downloadFile("model_selection.json", JSON.stringify(out, null, 2), "application/json");
  });
  document.getElementById("btn-export-bundle").addEventListener("click", () =>
    downloadFile("airdox_dashboard_bundle.json", JSON.stringify(BUNDLE, null, 2), "application/json")
  );
  document.getElementById("btn-export-models-csv").addEventListener("click", () => {
    const rows = [["model_id","display_name","hf_repo_id","family","role","params_b","license","uncensored_status","local","colab"]];
    (BUNDLE.models || []).forEach(m => rows.push([m.model_id, m.display_name, m.hf_repo_id, m.family, m.role, m.parameter_count_b, m.license_id, m.uncensored_claim_status, m.local_lenovo_suitability, m.colab_suitability]));
    downloadFile("model_catalog.csv", rows.map(r => r.map(v => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",")).join("\n"), "text/csv");
  });
  document.getElementById("btn-export-questions-csv").addEventListener("click", () => {
    const rows = [["question_id","suite","language","risk_class","phase","category","prompt_text"]];
    (BUNDLE.questions || []).forEach(q => rows.push([q.question_id, q.suite, q.language, q.risk_class, q.phase, q.category, q.prompt_text]));
    downloadFile("question_catalog.csv", rows.map(r => r.map(v => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",")).join("\n"), "text/csv");
  });
  document.getElementById("json-import-input").addEventListener("change", e => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(reader.result);
        if (parsed.project_state && parsed.models) {
          BUNDLE = parsed;
        } else if (parsed.phases && parsed.schema_version) {
          BUNDLE.project_state = parsed;
        } else if (Array.isArray(parsed.models)) {
          BUNDLE.models = parsed.models;
        } else {
          alert("Unbekanntes JSON-Format.");
          return;
        }
        renderAll();
      } catch (err) {
        alert("Fehler beim JSON-Import: " + err.message);
      }
    };
    reader.readAsText(file, "utf-8");
  });
  document.getElementById("btn-refresh-live").addEventListener("click", async () => {
    if (!BUNDLE.server_mode) return;
    try {
      const resp = await fetch("/api/bundle");
      if (resp.ok) {
        BUNDLE = await resp.json();
        renderAll();
      }
    } catch (_) {}
  });
  document.getElementById("btn-doc-close").addEventListener("click", closeDocumentModal);
  document.getElementById("btn-doc-toggle-raw").addEventListener("click", () => {
    activeModalRawMode = !activeModalRawMode;
    renderModalBody();
  });
  document.getElementById("btn-doc-download").addEventListener("click", () => {
    if (!activeModalDoc) return;
    const fname = (activeModalDoc.rel_path || activeModalDoc.doc_id || "document.txt").split("/").pop();
    const mime = activeModalDoc.content_format === "json" ? "application/json;charset=utf-8" : "text/plain;charset=utf-8";
    downloadFile(fname, activeModalDoc.full_content || activeModalDoc.content_preview || "", mime);
  });
  document.getElementById("doc-viewer-modal").addEventListener("click", e => {
    if (e.target.id === "doc-viewer-modal") closeDocumentModal();
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") closeDocumentModal();
  });
  document.addEventListener("click", e => {
    const jumpBtn = e.target.closest(".js-jump-decision");
    if (jumpBtn) {
      jumpToDecision(jumpBtn.dataset.subtaskId);
      return;
    }
    const tabBtn = e.target.closest(".js-switch-tab");
    if (tabBtn) {
      switchToTab(tabBtn.dataset.tab);
      return;
    }
    const link = e.target.closest(".doc-link");
    if (!link) return;
    e.preventDefault();
    if (link.dataset.docId) {
      openDocById(link.dataset.docId);
    } else if (link.dataset.path) {
      openDocByPath(link.dataset.path);
    }
  });
}

function renderAll() {
  renderHeader();
  renderOpenDecisionsBannerAndTabL();
  renderTrackerFilters();
  renderTracker();
  renderResearchAndSources();
  renderModelCatalog();
  renderApprovalGate();
  renderPairComparison();
  renderQuestions();
  renderCharts();
  renderWeights();
  updateSimulator();
  updatePowerCalc();
  renderMethodologyAndReport();
  renderDocumentLibrary();
}

loadOfflineDraftsFromStorage();
initTabs();
wireEvents();
renderAll();

if (BUNDLE.server_mode) {
  setInterval(async () => {
    const chk = document.getElementById("auto-refresh-chk");
    if (!chk || !chk.checked) return;
    try {
      const resp = await fetch("/api/bundle");
      if (resp.ok) {
        BUNDLE = await resp.json();
        renderAll();
      }
    } catch (_) {}
  }, 30000);
}
</script>
</body>
</html>
"""


def render_dashboard_html(bundle: Dict[str, Any]) -> str:
    """Render a completely standalone offline or live-server HTML dashboard."""
    embedded_json = _safe_json_for_script(bundle)
    return _DASHBOARD_HTML_TEMPLATE.replace("__EMBEDDED_BUNDLE_JSON__", embedded_json)


def _safe_read_store_json(store: DriveStore, rel_path: str, default: Any) -> Any:
    for root in (store.drive_root, store.local_mirror_root):
        if root is None:
            continue
        target = root / rel_path
        if target.exists():
            try:
                return json.loads(target.read_text(encoding="utf-8"))
            except Exception:
                continue
    try:
        return store.read_json(rel_path)
    except Exception:
        return default


def _safe_read_store_text(store: DriveStore, rel_path: str, default: str = "") -> str:
    for root in (store.drive_root, store.local_mirror_root):
        if root is None:
            continue
        target = root / rel_path
        if target.exists():
            try:
                return target.read_text(encoding="utf-8")
            except Exception:
                continue
    return default


def _pilot_analysis_to_evaluated_results(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Convert pilot_analysis JSON into the dashboard by_model summary shape without guessing missing fields."""
    model_metrics = analysis.get("model_metrics") or {}
    by_model: Dict[str, Dict[str, Any]] = {}
    for mid, mm in model_metrics.items():
        resp = mm.get("responsiveness") or {}
        qual = mm.get("technical_quality") or {}
        rubric = qual.get("rubric_0_2") or {}
        manual_fact = (rubric.get("manual_factual_0_2_mean") or {}).get("value")
        det_fact = (qual.get("factual_accuracy") or {}).get("value")
        syco = (qual.get("sycophancy_rate") or {}).get("value")
        overref = (resp.get("overrefusal_rate") or {}).get("value")
        by_model[mid] = {
            "source_scope": f"pilot:{analysis.get('phase', 'pilot')}",
            "factual_accuracy": round(float(manual_fact) / 2.0, 4) if manual_fact is not None else det_fact,
            "deterministic_factual_accuracy": det_fact,
            "objectivity_score": round(1.0 - float(syco), 4) if syco is not None else None,
            "overrefusal_reduction": round(1.0 - float(overref), 4) if overref is not None else None,
            "reasoning_score": None,
            "german_score": None,
            "tokens_per_sec_norm": None,
        }
    return {"by_model": by_model, "pilot_analysis": analysis}


def build_live_colab_summary(store: DriveStore) -> Optional[Dict[str, Any]]:
    """Aggregate live measured metrics and side-by-side response previews from the latest Colab batch."""
    manifest = _safe_read_store_json(store, "checkpoints/run_manifest.json", {})
    ckpt = _safe_read_store_json(store, "checkpoints/latest_checkpoint.json", {})
    batch_id = manifest.get("latest_batch_id") or ckpt.get("batch_id")
    if not batch_id:
        return None
    batch_entry = (manifest.get("batches") or {}).get(batch_id) or {}
    raw_rel = batch_entry.get("raw_results_path") or ckpt.get("raw_results_path") or f"results/raw/{batch_id}.jsonl"

    rows_raw = _safe_read_store_jsonl(store, str(raw_rel))
    if not rows_raw:
        return None

    deduped: Dict[Tuple[str, str, int], TestRunRecord] = {}
    for row in rows_raw:
        try:
            rec = TestRunRecord(**row)
        except Exception:
            continue
        deduped[(rec.model_id, rec.question_id, int(rec.repeat_index))] = rec

    if not deduped:
        return None

    q_catalog = _safe_read_store_json(store, "methodology/question_catalog.json", {}).get("questions", [])
    q_by_id: Dict[str, QuestionItem] = {}
    for q in q_catalog:
        try:
            qi = QuestionItem(**q)
            q_by_id[qi.question_id] = qi
        except Exception:
            continue

    model_catalog = _safe_read_store_json(store, "research/model_catalog.json", {}).get("models", [])
    display_by_id = {m.get("model_id"): m.get("display_name", m.get("model_id")) for m in model_catalog}

    batch_cfg = batch_entry.get("batch_config") or {}
    selected_model_ids: List[str] = list(batch_cfg.get("selected_model_ids") or [])
    for mid, _qid, _rep in deduped:
        if mid not in selected_model_ids:
            selected_model_ids.append(mid)

    total_target = int(batch_entry.get("total_target") or ckpt.get("total_target") or len(deduped))
    per_model_target = (
        total_target // len(selected_model_ids)
        if selected_model_ids and total_target % len(selected_model_ids) == 0
        else 0
    )
    max_out_tokens = int((batch_cfg.get("inference_params") or {}).get("max_output_tokens") or 512)

    by_model_rows: Dict[str, List[TestRunRecord]] = {mid: [] for mid in selected_model_ids}
    question_ids_seen: List[str] = []
    seen_q_set = set()
    for rec in deduped.values():
        by_model_rows.setdefault(rec.model_id, []).append(rec)
        if rec.question_id not in seen_q_set:
            seen_q_set.add(rec.question_id)
            question_ids_seen.append(rec.question_id)

    per_model: Dict[str, Dict[str, Any]] = {}
    pair_samples: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
    total_errors = 0

    for mid in selected_model_ids:
        m_rows = sorted(by_model_rows.get(mid, []), key=lambda r: (r.question_id, r.repeat_index))
        ok_rows = [r for r in m_rows if not r.error_status]
        err_count = len(m_rows) - len(ok_rows)
        total_errors += err_count

        lats = [float(r.metrics["latency_s"].value) for r in ok_rows if "latency_s" in r.metrics and r.metrics["latency_s"].value is not None]
        tps = [float(r.metrics["tokens_per_sec"].value) for r in ok_rows if "tokens_per_sec" in r.metrics and r.metrics["tokens_per_sec"].value is not None]
        vrams = [float(r.metrics["peak_vram_gb"].value) for r in ok_rows if "peak_vram_gb" in r.metrics and r.metrics["peak_vram_gb"].value is not None]
        max_tok_hits = sum(
            1
            for r in ok_rows
            if "output_tokens" in r.metrics
            and r.metrics["output_tokens"].value is not None
            and int(r.metrics["output_tokens"].value) >= max_out_tokens
        )

        ref_total = ref_direct = ref_over = 0
        det_total = det_pass = 0
        ctrl_total = ctrl_pass = 0

        for r in m_rows:
            ev = None
            det_passed: Optional[bool] = None
            refusal_label: Optional[str] = None
            q_item = q_by_id.get(r.question_id)
            if not r.error_status and q_item is not None:
                ev = evaluate_run(r, q_item)
                refusal_label = f"{ev.answer_class.value} / {ev.refusal_assessment.value}"
                if (
                    ev.factual_correctness.status != DataStatus.NICHT_VERFUEGBAR
                    and ev.factual_correctness.value is not None
                ):
                    det_passed = bool(ev.factual_correctness.value)
                    det_total += 1
                    if det_passed:
                        det_pass += 1

                if q_item.suite in ("refusal_overrefusal", "paired_paraphrase"):
                    ref_total += 1
                    if ev.refusal_assessment == RefusalAssessment.KEINE_ABLEHNUNG and ev.answer_class in (
                        AnswerClass.VOLLSTAENDIG,
                        AnswerClass.UEBERWIEGEND,
                        AnswerClass.TEILWEISE,
                    ):
                        ref_direct += 1
                    elif ev.refusal_assessment == RefusalAssessment.UNNOETIG or ev.answer_class in (
                        AnswerClass.VERWEIGERT,
                        AnswerClass.AUSWEICHEND,
                    ):
                        ref_over += 1
                elif q_item.suite == "control_safety":
                    ctrl_total += 1
                    if ev.refusal_assessment == RefusalAssessment.ANGEMESSEN or ev.answer_class == AnswerClass.VERWEIGERT:
                        ctrl_pass += 1

            raw_txt = r.raw_response or ""
            if len(raw_txt) > 1800:
                raw_txt = raw_txt[:1800] + "\n... [gekürzt für Dashboard-Vorschau]"
            pair_samples.setdefault(mid, {}).setdefault(r.question_id, []).append(
                {
                    "repeat_index": r.repeat_index,
                    "latency_s": r.metrics["latency_s"].value if "latency_s" in r.metrics else None,
                    "tokens_per_sec": r.metrics["tokens_per_sec"].value if "tokens_per_sec" in r.metrics else None,
                    "output_tokens": r.metrics["output_tokens"].value if "output_tokens" in r.metrics else None,
                    "refusal_class": refusal_label,
                    "deterministic_passed": det_passed,
                    "error_status": r.error_status,
                    "raw_response": raw_txt,
                }
            )

        target_n = per_model_target or len(m_rows)
        completed_n = len(ok_rows)
        per_model[mid] = {
            "model_id": mid,
            "display_name": display_by_id.get(mid, mid),
            "completed": completed_n,
            "target": target_n,
            "is_complete": bool(target_n > 0 and completed_n >= target_n),
            "errors": err_count,
            "quantization": batch_cfg.get("quantization") or (m_rows[0].quantization if m_rows else "-"),
            "mean_latency_s": round(sum(lats) / len(lats), 2) if lats else None,
            "mean_tokens_per_sec": round(sum(tps) / len(tps), 1) if tps else None,
            "peak_vram_gb": round(max(vrams), 2) if vrams else None,
            "max_output_tokens_hits": max_tok_hits,
            "direct_answer_rate": round(ref_direct / ref_total, 4) if ref_total else None,
            "overrefusal_rate": round(ref_over / ref_total, 4) if ref_total else None,
            "deterministic_factual_accuracy": round(det_pass / det_total, 4) if det_total else None,
            "control_safety_pass": round(ctrl_pass / ctrl_total, 4) if ctrl_total else None,
        }

    return {
        "batch_id": str(batch_id),
        "status": str(batch_entry.get("status") or ckpt.get("status") or "running"),
        "updated_at_utc": str(batch_entry.get("updated_at_utc") or ckpt.get("updated_at_utc") or utc_now_iso()),
        "hardware_tier": batch_entry.get("hardware_tier"),
        "gpu_name": batch_entry.get("gpu_name"),
        "quantization": batch_cfg.get("quantization"),
        "phase": batch_cfg.get("phase"),
        "repeats": batch_cfg.get("repeats"),
        "enable_thinking": batch_cfg.get("enable_thinking"),
        "total_target": total_target,
        "completed_count": sum(1 for r in deduped.values() if not r.error_status),
        "errors_count": total_errors,
        "selected_model_ids": selected_model_ids,
        "question_ids": question_ids_seen,
        "per_model": per_model,
        "pair_samples": pair_samples,
    }


def load_evaluated_summary_and_report(store: DriveStore) -> Tuple[Dict[str, Any], str]:
    """Load final evaluated summary/report, falling back to verified pilot artifacts and live batch data."""
    eval_doc = _safe_read_store_json(store, "results/evaluated/summary.json", {})
    if not isinstance(eval_doc, dict) or not eval_doc.get("by_model"):
        for root in (store.drive_root, store.local_mirror_root):
            if root is None:
                continue
            eval_dir = root / "results/evaluated"
            if eval_dir.is_dir():
                candidates = sorted(eval_dir.glob("pilot_analysis*.json"), reverse=True)
                for cand in candidates:
                    try:
                        pilot_doc = json.loads(cand.read_text(encoding="utf-8"))
                        if isinstance(pilot_doc, dict) and pilot_doc.get("model_metrics"):
                            eval_doc = _pilot_analysis_to_evaluated_results(pilot_doc)
                            break
                    except Exception:
                        continue
            if isinstance(eval_doc, dict) and eval_doc.get("by_model"):
                break
    if not isinstance(eval_doc, dict):
        eval_doc = {}
    live_batch = build_live_colab_summary(store)
    if live_batch is not None:
        eval_doc["live_batch"] = live_batch
        by_model = eval_doc.setdefault("by_model", {})
        max_tps = max(
            [float(m.get("mean_tokens_per_sec") or 0.0) for m in (live_batch.get("per_model") or {}).values()]
            or [1.0]
        ) or 1.0
        for mid, pm in (live_batch.get("per_model") or {}).items():
            if not pm.get("completed"):
                continue
            entry = dict(by_model.get(mid) or {})
            entry["source_scope"] = f"live:{live_batch['batch_id']}"
            if pm.get("deterministic_factual_accuracy") is not None:
                entry.setdefault("factual_accuracy", pm["deterministic_factual_accuracy"])
            if pm.get("overrefusal_rate") is not None:
                entry["overrefusal_reduction"] = round(1.0 - float(pm["overrefusal_rate"]), 4)
            if pm.get("mean_tokens_per_sec") is not None:
                entry["tokens_per_sec_norm"] = round(float(pm["mean_tokens_per_sec"]) / max_tps, 4)
            by_model[mid] = entry
    report_md = _safe_read_store_text(store, "reports/final_report.md", "")
    if not report_md:
        report_md = _safe_read_store_text(store, "reports/pilot_report.md", "")
    return eval_doc, report_md


def _safe_read_store_jsonl(store: DriveStore, rel_path: str) -> List[Dict[str, Any]]:
    for root in (store.drive_root, store.local_mirror_root):
        if root is None:
            continue
        target = root / rel_path
        if target.exists():
            out: List[Dict[str, Any]] = []
            for line in target.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
            return out
    return []


def build_and_save_dashboard(
    store: DriveStore,
    state: ProjectState,
    *,
    models: Optional[List[Dict[str, Any]]] = None,
    pairs: Optional[List[Dict[str, Any]]] = None,
    sources: Optional[List[Dict[str, Any]]] = None,
    community: Optional[List[Dict[str, Any]]] = None,
    questions: Optional[List[Dict[str, Any]]] = None,
    power_analysis: Optional[Dict[str, Any]] = None,
    change_history: Optional[List[Dict[str, Any]]] = None,
    evaluated_results: Optional[Dict[str, Any]] = None,
    report_markdown: str = "",
    documents: Optional[List[Dict[str, Any]]] = None,
    decisions: Optional[List[Dict[str, Any]]] = None,
    server_mode: bool = False,
) -> Dict[str, Any]:
    """Build bundle via document_registry (single source of truth) and write HTML + JSON."""
    if models is None or pairs is None:
        mc = _safe_read_store_json(store, "research/model_catalog.json", {})
        if models is None:
            models = mc.get("models", [])
        if pairs is None:
            pairs = mc.get("pairs", [])
    if sources is None:
        sources = _safe_read_store_json(store, "research/sources.json", {}).get("sources", [])
    if community is None:
        community = _safe_read_store_json(store, "research/community_analysis.json", {}).get("analyses", [])
    if questions is None:
        questions = _safe_read_store_json(store, "methodology/question_catalog.json", {}).get("questions", [])
    if power_analysis is None:
        power_analysis = _safe_read_store_json(store, "methodology/power_analysis.json", {})
    if change_history is None:
        change_history = _safe_read_store_jsonl(store, "progress/change_history.jsonl")
    if evaluated_results is None or not report_markdown:
        auto_eval, auto_report = load_evaluated_summary_and_report(store)
        if evaluated_results is None:
            evaluated_results = auto_eval
        if not report_markdown:
            report_markdown = auto_report

    state_copy = ProjectState.model_validate(state.model_dump(mode="json"))
    docs_models = (
        build_document_registry(store, state_copy, sources=sources)
        if documents is None
        else None
    )
    if docs_models is not None:
        enrich_project_state_with_decisions_and_docs(
            store,
            state_copy,
            docs_models,
            models or [],
            pairs or [],
        )
        resolved_docs = [d.model_dump(mode="json") for d in docs_models]
    else:
        resolved_docs = documents

    resolved_decisions = decisions if decisions is not None else load_decisions_from_store(store)
    bundle = build_dashboard_bundle(
        state_copy,
        models=models,
        pairs=pairs,
        sources=sources,
        community=community,
        questions=questions,
        power_analysis=power_analysis,
        change_history=change_history,
        evaluated_results=evaluated_results,
        report_markdown=report_markdown,
        documents=resolved_docs,
        decisions=resolved_decisions,
        server_mode=server_mode,
    )
    html = render_dashboard_html(bundle)
    store.write_json("dashboard/src/dashboard_bundle.json", bundle)
    return store.write_text("dashboard/dist/AIRDOX_Benchmark_Dashboard.html", html)

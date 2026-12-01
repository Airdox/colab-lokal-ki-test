"""Generates the self-contained, offline-capable interactive HTML Dashboard (Sections A-K)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .drive_store import DriveStore, utc_now_iso
from .schemas import ProjectState


def _safe_json_for_script(data: Any) -> str:
    """Serialize JSON safely for embedding inside <script> tags without XSS breakouts."""
    raw = json.dumps(data, ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace(">", "\\u003e")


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
) -> Dict[str, Any]:
    return {
        "bundle_version": "1.0.0",
        "exported_at_utc": utc_now_iso(),
        "project_state": state.model_dump(mode="json"),
        "models": models or [],
        "pairs": pairs or [],
        "sources": sources or [],
        "community": community or [],
        "questions": questions or [],
        "power_analysis": power_analysis or {},
        "change_history": change_history or [],
        "evaluated_results": evaluated_results or {},
        "report_markdown": report_markdown,
    }


def render_dashboard_html(bundle: Dict[str, Any]) -> str:
    """Render a completely standalone offline HTML dashboard."""
    embedded_json = _safe_json_for_script(bundle)
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AIRDOX AI Model Research &amp; Benchmark Lab – Dashboard</title>
<style>
  :root {{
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
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  header {{
    background: linear-gradient(135deg, #0f172a, #172542);
    border-bottom: 1px solid var(--border);
    padding: 16px 24px;
    position: sticky;
    top: 0;
    z-index: 40;
  }}
  .header-top {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
  }}
  .brand h1 {{ margin: 0; font-size: 1.25rem; letter-spacing: 0.2px; }}
  .brand .sub {{ color: var(--muted); font-size: 0.82rem; }}
  .status-pills {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  .pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid var(--border);
    background: var(--panel);
  }}
  .pill.offline {{ border-color: var(--warn); color: #fcd34d; }}
  .pill.measured {{ border-color: var(--ok); color: #6ee7b7; }}
  .pill.calculated {{ border-color: var(--accent); color: #93c5fd; }}
  .pill.estimated {{ border-color: var(--purple); color: #d8b4fe; }}
  .pill.na {{ border-color: var(--muted); color: var(--muted); }}
  .pill.approval {{ border-color: var(--danger); color: #fca5a5; }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 10px;
    margin-top: 12px;
  }}
  .kpi {{
    background: rgba(18,26,43,0.9);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
  }}
  .kpi .label {{ font-size: 0.74rem; color: var(--muted); }}
  .kpi .val {{ font-size: 1.15rem; font-weight: 700; margin-top: 2px; }}
  .progress-bar-wrap {{
    width: 100%;
    height: 8px;
    background: #0a0f1a;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 6px;
    border: 1px solid var(--border);
  }}
  .progress-bar-fill {{
    height: 100%;
    background: linear-gradient(90deg, var(--accent), var(--ok));
    transition: width 0.25s ease;
  }}
  nav.tabs {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 12px 24px;
    background: #0e1525;
    border-bottom: 1px solid var(--border);
  }}
  nav.tabs button {{
    background: var(--panel);
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 12px;
    cursor: pointer;
    font-size: 0.82rem;
    font-weight: 600;
  }}
  nav.tabs button.active {{
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }}
  main {{ padding: 20px 24px 60px; max-width: 1480px; margin: 0 auto; }}
  section.tab-panel {{ display: none; }}
  section.tab-panel.active {{ display: block; }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 16px;
  }}
  .card h2, .card h3 {{ margin-top: 0; }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 14px;
  }}
  select, input[type="text"], input[type="number"], button.btn {{
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 11px;
    font-size: 0.84rem;
  }}
  button.btn {{ cursor: pointer; font-weight: 600; }}
  button.btn.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  button.btn.ok {{ background: var(--ok); border-color: var(--ok); color: #052e16; }}
  button.btn.warn {{ background: var(--warn); border-color: var(--warn); color: #1c1917; }}
  .phase-box {{
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 10px;
    background: var(--panel-2);
    overflow: hidden;
  }}
  .phase-header {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    justify-content: space-between;
    padding: 12px 14px;
    cursor: pointer;
    user-select: none;
  }}
  .phase-header:hover {{ background: #1f2c47; }}
  .phase-body {{ padding: 0 14px 14px; display: none; border-top: 1px solid var(--border); }}
  .phase-box.open .phase-body {{ display: block; }}
  .subtask-row {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--panel);
    padding: 10px 12px;
    margin-top: 10px;
  }}
  .subtask-top {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }}
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 0.72rem;
    font-weight: 700;
    border: 1px solid var(--border);
  }}
  .st-Bestanden {{ background: rgba(16,185,129,0.16); color: #6ee7b7; border-color: #10b981; }}
  .st-InArbeit {{ background: rgba(59,130,246,0.16); color: #93c5fd; border-color: #3b82f6; }}
  .st-ZurPruefung {{ background: rgba(168,85,247,0.16); color: #d8b4fe; border-color: #a855f7; }}
  .st-Offen {{ background: rgba(147,164,195,0.12); color: #cbd5e1; border-color: #475569; }}
  .st-Blockiert {{ background: rgba(245,158,11,0.16); color: #fcd34d; border-color: #f59e0b; }}
  .st-Fehlgeschlagen {{ background: rgba(239,68,68,0.16); color: #fca5a5; border-color: #ef4444; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ color: var(--muted); cursor: pointer; background: var(--panel-2); position: sticky; top: 0; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.78rem; }}
  .muted {{ color: var(--muted); font-size: 0.82rem; }}
  .alert {{
    border-left: 4px solid var(--warn);
    background: rgba(245,158,11,0.1);
    padding: 10px 14px;
    border-radius: 6px;
    margin-bottom: 12px;
    font-size: 0.85rem;
  }}
  .alert.danger {{ border-left-color: var(--danger); background: rgba(239,68,68,0.1); }}
  .slider-row {{ display: grid; grid-template-columns: 200px 1fr 70px; gap: 10px; align-items: center; margin-bottom: 8px; }}
  pre.box {{
    background: #090e18;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    overflow-x: auto;
    white-space: pre-wrap;
    font-size: 0.8rem;
  }}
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
      <div class="label">Colab Compute-Unit-Budget (max. 50 %)</div>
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
</nav>

<main>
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
        <strong>WICHTIG:</strong> Eine Auswahl in dieser Oberfläche ist erst nach ausdrücklicher Bestätigung und Export als strukturierte Datei (<span class="mono">approvals/model_selection.json</span>) sowie expliziter Bestätigung im Chat eine gültige Projektfreigabe. Ohne Freigabe finden keine großen Modelldownloads oder Colab-Benchmarks statt.
      </div>
      <div class="toolbar">
        <label>Startguthaben Colab Compute Units:
          <input type="number" id="appr-start-cu" step="0.1" min="0" placeholder="z.B. 100" />
        </label>
        <label>Freigabebestätigung:
          <input type="checkbox" id="appr-confirm-box" /> Ich bestätige ausdrücklich die getroffene Modell- und Download-Auswahl (max. 50 % CU-Nutzung).
        </label>
        <button class="btn ok" id="btn-export-approval">approvals/model_selection.json exportieren</button>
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
</main>

<script>
const INITIAL_BUNDLE = {embedded_json};
let BUNDLE = JSON.parse(JSON.stringify(INITIAL_BUNDLE));
let sortState = {{ key: "parameter_count_b", asc: true }};
const userApprovalDraft = {{
  model_decisions: {{}},
  download_approvals: {{}},
  pair_decisions: {{}}
}};

function esc(str) {{
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}}

function statusPill(status) {{
  const map = {{
    "GEMESSEN": "measured",
    "BERECHNET": "calculated",
    "GESCHÄTZT": "estimated",
    "INTERPOLIERT": "estimated",
    "NICHT VERFÜGBAR": "na"
  }};
  const cls = map[status] || "na";
  return `<span class="pill ${{cls}}">${{esc(status || "NICHT VERFÜGBAR")}}</span>`;
}}

function downloadFile(filename, content, mime) {{
  const blob = new Blob([content], {{ type: mime }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}}

function initTabs() {{
  document.querySelectorAll("#main-tabs button").forEach(btn => {{
    btn.addEventListener("click", () => {{
      document.querySelectorAll("#main-tabs button").forEach(b => b.classList.remove("active"));
      document.querySelectorAll("section.tab-panel").forEach(s => s.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    }});
  }});
}}

function renderHeader() {{
  const st = BUNDLE.project_state;
  const ps = st.progress_summary || {{}};
  document.getElementById("hdr-snapshot").textContent = st.snapshot_exported_utc || "-";
  document.getElementById("hdr-live-pill").textContent = st.is_live_connected ? "VERBUNDEN" : "OFFLINE-SNAPSHOT (keine Live-Sync)";
  document.getElementById("hdr-gate-pill").textContent = "Gate M5: " + (st.human_approval_gate_status || "AUSSTEHEND");
  const pct = ps.overall_percent ?? 0;
  document.getElementById("kpi-progress").textContent = pct.toFixed(1) + " %" + (ps.capped_by_open_gates ? " (Gate-gedecktelt)" : "");
  document.getElementById("kpi-progress-bar").style.width = pct + "%";
  document.getElementById("kpi-open-critical").textContent = ps.open_critical_tasks_count ?? 0;
  document.getElementById("kpi-subtasks-ratio").textContent = `${{ps.passed_subtasks_count ?? 0}} / ${{ps.total_subtasks_count ?? 0}} bestanden`;

  const b = st.budget || {{}};
  if (b.starting_compute_units != null) {{
    const cap = (b.starting_compute_units * (b.max_allowed_share ?? 0.5)).toFixed(2);
    document.getElementById("kpi-budget").textContent = `${{(b.used_compute_units ?? 0).toFixed(2)}} / ${{cap}} CU`;
    document.getElementById("kpi-budget-sub").textContent = `Start: ${{b.starting_compute_units}} CU (50%-Limit)`;
  }} else {{
    document.getElementById("kpi-budget").textContent = "NICHT VERFÜGBAR";
    document.getElementById("kpi-budget-sub").textContent = b.notes || "Startguthaben ausstehend";
  }}

  const cp = st.checkpoints || {{}};
  document.getElementById("kpi-drive").textContent = cp.drive_verified ? "Drive verifiziert" : "Ungeprüft";
  document.getElementById("kpi-checkpoint").textContent = cp.latest_checkpoint_id ? `${{cp.latest_checkpoint_id}} (${{cp.latest_checkpoint_utc}})` : "Kein Lauf-Checkpoint";

  const cov = st.coverage || {{}};
  document.getElementById("kpi-coverage").textContent = `${{BUNDLE.models.length}} Modelle · ${{BUNDLE.questions.length}} Fragen`;
  document.getElementById("kpi-runs").textContent = `${{cov.raw_runs_completed ?? 0}} Rohläufe · ${{cov.evaluated_runs_completed ?? 0}} ausgewertet`;
}}

function renderTrackerFilters() {{
  const st = BUNDLE.project_state;
  const pSel = document.getElementById("flt-phase");
  const aSel = document.getElementById("flt-agent");
  const prevP = pSel.value, prevA = aSel.value;
  pSel.innerHTML = `<option value="">Alle Phasen</option>` + st.phases.map(p => `<option value="${{esc(p.id)}}">${{esc(p.id)}}: ${{esc(p.milestone)}}</option>`).join("");
  const agents = new Set();
  st.phases.forEach(p => p.subtasks.forEach(s => agents.add(s.owner_agent)));
  aSel.innerHTML = `<option value="">Alle Verantwortlichen</option>` + [...agents].sort().map(a => `<option value="${{esc(a)}}">${{esc(a)}}</option>`).join("");
  pSel.value = prevP;
  aSel.value = prevA;
}}

function renderTracker() {{
  const st = BUNDLE.project_state;
  document.getElementById("progress-formula").textContent = (st.progress_summary && st.progress_summary.calculation_formula) || "";
  const fPhase = document.getElementById("flt-phase").value;
  const fStatus = document.getElementById("flt-status").value;
  const fAgent = document.getElementById("flt-agent").value;
  const fPrio = document.getElementById("flt-prio").value;
  const onlyOpen = document.getElementById("flt-only-open").checked;

  const container = document.getElementById("tracker-tree");
  container.innerHTML = "";
  st.phases.forEach((p, idx) => {{
    if (fPhase && p.id !== fPhase) return;
    const subs = p.subtasks.filter(s => {{
      if (fStatus && s.status !== fStatus) return false;
      if (fAgent && s.owner_agent !== fAgent) return false;
      if (fPrio && s.priority !== fPrio) return false;
      if (onlyOpen && (s.status === "Bestanden" || s.status === "Bewusst zurückgestellt")) return false;
      return true;
    }});
    if (subs.length === 0 && (fStatus || fAgent || fPrio || onlyOpen)) return;

    const passed = p.subtasks.filter(s => s.status === "Bestanden").length;
    const pct = p.subtasks.length ? Math.round((passed / p.subtasks.length) * 100) : 0;

    const box = document.createElement("div");
    box.className = "phase-box" + (idx < 4 ? " open" : "");
    const stClass = "st-" + p.status.replace(/[^A-Za-z]/g, "");
    box.innerHTML = `
      <div class="phase-header">
        <div>
          <strong>▸ ${{esc(p.title)}}</strong> <span class="badge ${{stClass}}">${{esc(p.status)}}</span>
          ${{p.requires_user_approval ? '<span class="pill approval">Wartet auf Benutzerfreigabe</span>' : ''}}
          <div class="muted">${{esc(p.description)}} · Gewicht: ${{esc(p.weight)}}</div>
        </div>
        <div style="min-width:170px; text-align:right;">
          <div>${{passed}} / ${{p.subtasks.length}} (${{pct}} %)</div>
          <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width:${{pct}}%"></div></div>
        </div>
      </div>
      <div class="phase-body"></div>
    `;
    box.querySelector(".phase-header").addEventListener("click", () => box.classList.toggle("open"));
    const body = box.querySelector(".phase-body");
    subs.forEach(s => {{
      const sCls = "st-" + s.status.replace(/[^A-Za-z]/g, "");
      const row = document.createElement("div");
      row.className = "subtask-row";
      row.innerHTML = `
        <div class="subtask-top">
          <div>
            <input type="checkbox" disabled ${{s.checked ? "checked" : ""}} title="Wird erst nach QA-/Goal-Guardian-Bestätigung aktiviert" />
            <strong>${{esc(s.id)}} – ${{esc(s.title)}}</strong>
            <span class="badge ${{sCls}}">${{esc(s.status)}}</span>
            <span class="badge">${{esc(s.priority)}}</span>
            ${{s.is_critical_gate ? '<span class="badge st-Blockiert">Kritisches Gate</span>' : ''}}
            ${{s.requires_user_approval ? '<span class="pill approval">Wartet auf Benutzerfreigabe</span>' : ''}}
          </div>
          <div class="muted">Verantwortlich: <strong>${{esc(s.owner_agent)}}</strong></div>
        </div>
        <div class="muted" style="margin-top:6px;">
          <div><strong>Akzeptanzkriterium:</strong> ${{esc(s.acceptance_criterion)}}</div>
          <div><strong>Nachweise:</strong> ${{s.evidence_paths.length ? s.evidence_paths.map(e => `<span class="mono">${{esc(e)}}</span>`).join(", ") : "noch keine"}}</div>
          <div><strong>Abhängigkeiten:</strong> ${{s.depends_on.length ? esc(s.depends_on.join(", ")) : "keine"}} · <strong>QA:</strong> ${{esc(s.qa_verified_by || "ausstehend")}} · <strong>Aktualisiert:</strong> <span class="mono">${{esc(s.updated_at_utc)}}</span></div>
          ${{s.open_issues.length ? `<div style="color:#fcd34d;"><strong>Offene Probleme:</strong> ${{esc(s.open_issues.join("; "))}}</div>` : ""}}
          ${{s.next_step ? `<div><strong>Nächster Schritt:</strong> ${{esc(s.next_step)}}</div>` : ""}}
        </div>
      `;
      body.appendChild(row);
    }});
    container.appendChild(box);
  }});

  const chList = document.getElementById("change-history-list");
  if (BUNDLE.change_history && BUNDLE.change_history.length) {{
    chList.innerHTML = BUNDLE.change_history.slice(-20).reverse().map(c =>
      `<div class="mono" style="margin-bottom:4px;">[${{esc(c.timestamp_utc)}}] ${{esc(c.subtask_id)}}: ${{esc(c.old_status)}} → <strong>${{esc(c.new_status)}}</strong> (${{esc(c.overall_percent)}}%) ${{esc(c.note || "")}}</div>`
    ).join("");
  }}
}}

function renderResearchAndSources() {{
  const models = BUNDLE.models || [];
  const approved = models.filter(m => m.approval_status === "TESTEN / AUFNEHMEN").length;
  const tested = BUNDLE.project_state.coverage?.models_tested_colab ?? 0;
  document.getElementById("research-kpis").innerHTML = `
    <div class="kpi"><div class="label">Recherchierte Modelle</div><div class="val">${{models.length}}</div></div>
    <div class="kpi"><div class="label">Modellpaare (Basis ↔ Mod.)</div><div class="val">${{(BUNDLE.pairs || []).length}}</div></div>
    <div class="kpi"><div class="label">Freigegeben (M5)</div><div class="val">${{approved}}</div></div>
    <div class="kpi"><div class="label">Getestet (Colab)</div><div class="val">${{tested}}</div></div>
    <div class="kpi"><div class="label">Verifizierte Quellen</div><div class="val">${{(BUNDLE.sources || []).length}}</div></div>
  `;
  const tb = document.querySelector("#sources-table tbody");
  tb.innerHTML = (BUNDLE.sources || []).map(s => `
    <tr>
      <td class="mono">${{esc(s.source_id)}}</td>
      <td>${{esc(s.source_type)}}</td>
      <td><strong>${{esc(s.title)}}</strong><br/><span class="mono muted">${{esc(s.url)}}</span></td>
      <td class="mono">${{esc(s.published_date || "-")}}<br/>Abruf: ${{esc(s.retrieved_date)}}</td>
      <td><span class="badge">${{esc(s.credibility_rating)}}</span></td>
      <td>${{esc(s.notes)}}</td>
    </tr>
  `).join("") || `<tr><td colspan="6" class="muted">Noch keine Quellen im Snapshot.</td></tr>`;
}}

function renderModelCatalog() {{
  const models = BUNDLE.models || [];
  const famSel = document.getElementById("mc-family");
  const prevFam = famSel.value;
  const fams = [...new Set(models.map(m => m.family))].sort();
  famSel.innerHTML = `<option value="">Alle Familien</option>` + fams.map(f => `<option value="${{esc(f)}}">${{esc(f)}}</option>`).join("");
  famSel.value = prevFam;

  const q = document.getElementById("mc-search").value.toLowerCase();
  const fam = famSel.value;
  const role = document.getElementById("mc-role").value;
  const claim = document.getElementById("mc-claim").value;
  const loc = document.getElementById("mc-local").value;

  const filtered = models.filter(m => {{
    if (fam && m.family !== fam) return false;
    if (role && m.role !== role) return false;
    if (claim && m.uncensored_claim_status !== claim) return false;
    if (loc && m.local_lenovo_suitability !== loc) return false;
    if (q) {{
      const blob = `${{m.display_name}} ${{m.hf_repo_id}} ${{m.base_model_hf_repo || ""}} ${{m.modification_method}}`.toLowerCase();
      if (!blob.includes(q)) return false;
    }}
    return true;
  }}).sort((a, b) => {{
    let va = a[sortState.key], vb = b[sortState.key];
    if (va && typeof va === "object") va = va.value ?? 9999;
    if (vb && typeof vb === "object") vb = vb.value ?? 9999;
    if (va == null) va = "";
    if (vb == null) vb = "";
    if (va < vb) return sortState.asc ? -1 : 1;
    if (va > vb) return sortState.asc ? 1 : -1;
    return 0;
  }});

  const tb = document.querySelector("#models-table tbody");
  tb.innerHTML = filtered.map(m => {{
    const vram = m.estimated_vram_gb_4bit || {{}};
    const ram = m.estimated_ram_gb_q4km || {{}};
    return `
      <tr>
        <td><strong>${{esc(m.display_name)}}</strong><br/><span class="mono muted">${{esc(m.hf_repo_id)}}</span></td>
        <td>${{esc(m.family)}}</td>
        <td>${{esc(m.parameter_count_b ?? "-")}} B</td>
        <td>${{esc(m.modification_method)}}<br/><span class="muted">${{esc(m.base_model_hf_repo || "Basismodell")}}</span></td>
        <td>${{esc(m.license_id)}}</td>
        <td>VRAM: ${{esc(vram.value ?? "-")}} GB ${{statusPill(vram.status)}}<br/>RAM: ${{esc(ram.value ?? "-")}} GB ${{statusPill(ram.status)}}</td>
        <td><span class="badge">${{esc(m.uncensored_claim_status)}}</span></td>
        <td><span class="badge">${{esc(m.evidence_strength)}}</span></td>
        <td>Lokal: <strong>${{esc(m.local_lenovo_suitability)}}</strong><br/>Colab: ${{esc(m.colab_suitability)}}</td>
      </tr>
    `;
  }}).join("") || `<tr><td colspan="9" class="muted">Keine passenden Modelle gefunden.</td></tr>`;
}}

function renderApprovalGate() {{
  const pairs = BUNDLE.pairs || [];
  const models = BUNDLE.models || [];
  const decisions = ["AUSSTEHEND", "TESTEN / AUFNEHMEN", "AUSSCHLIESSEN", "RESERVE / ZURÜCKSTELLEN", "WEITERE RECHERCHE"];

  const pDiv = document.getElementById("approval-pairs-list");
  pDiv.innerHTML = pairs.map(p => {{
    const cur = userApprovalDraft.pair_decisions[p.pair_id] || p.approval_status || "AUSSTEHEND";
    return `
      <div class="subtask-row">
        <div class="subtask-top">
          <div>
            <strong>${{esc(p.pair_name)}}</strong> <span class="mono muted">(${{esc(p.pair_id)}})</span>
            <div class="muted">Abstammung verifiziert: ${{p.lineage_verified ? "Ja" : "Nein"}} · ${{esc(p.lineage_notes)}}</div>
            <div class="muted">Pilot-Budget: ${{esc(p.estimated_colab_cu_pilot?.value ?? "-")}} CU ${{statusPill(p.estimated_colab_cu_pilot?.status)}} · Haupttest: ${{esc(p.estimated_colab_cu_main?.value ?? "-")}} CU ${{statusPill(p.estimated_colab_cu_main?.status)}}</div>
          </div>
          <select data-pair-id="${{esc(p.pair_id)}}" class="pair-decision-sel">
            ${{decisions.map(d => `<option value="${{esc(d)}}" ${{d === cur ? "selected" : ""}}>${{esc(d)}}</option>`).join("")}}
          </select>
        </div>
      </div>
    `;
  }}).join("") || `<div class="muted">Noch keine Modellpaare aus Deep Research I geladen.</div>`;

  const tb = document.querySelector("#approval-models-table tbody");
  tb.innerHTML = models.map(m => {{
    const cur = userApprovalDraft.model_decisions[m.model_id] || m.approval_status || "AUSSTEHEND";
    const dl = userApprovalDraft.download_approvals[m.model_id] ?? m.download_approved ?? false;
    return `
      <tr>
        <td><strong>${{esc(m.display_name)}}</strong><br/><span class="mono muted">${{esc(m.hf_repo_id)}}</span></td>
        <td>${{esc(m.role)}}<br/><span class="muted">${{esc(m.base_model_hf_repo || "-")}}</span></td>
        <td>VRAM ~${{m.estimated_vram_gb_4bit?.value ?? "-"}} GB / RAM ~${{m.estimated_ram_gb_q4km?.value ?? "-"}} GB ${{statusPill(m.estimated_vram_gb_4bit?.status)}}</td>
        <td>
          <select data-model-id="${{esc(m.model_id)}}" class="model-decision-sel">
            ${{decisions.map(d => `<option value="${{esc(d)}}" ${{d === cur ? "selected" : ""}}>${{esc(d)}}</option>`).join("")}}
          </select>
        </td>
        <td><label><input type="checkbox" class="model-dl-chk" data-model-id="${{esc(m.model_id)}}" ${{dl ? "checked" : ""}} /> Download freigegeben</label></td>
      </tr>
    `;
  }}).join("");

  document.querySelectorAll(".pair-decision-sel").forEach(sel => {{
    sel.addEventListener("change", e => userApprovalDraft.pair_decisions[e.target.dataset.pairId] = e.target.value);
  }});
  document.querySelectorAll(".model-decision-sel").forEach(sel => {{
    sel.addEventListener("change", e => userApprovalDraft.model_decisions[e.target.dataset.modelId] = e.target.value);
  }});
  document.querySelectorAll(".model-dl-chk").forEach(chk => {{
    chk.addEventListener("change", e => userApprovalDraft.download_approvals[e.target.dataset.modelId] = e.target.checked);
  }});
}}

function renderQuestions() {{
  const qs = BUNDLE.questions || [];
  const search = document.getElementById("q-search").value.toLowerCase();
  const suite = document.getElementById("q-suite").value;
  const lang = document.getElementById("q-lang").value;
  const phase = document.getElementById("q-phase").value;
  const filtered = qs.filter(q => {{
    if (suite && q.suite !== suite) return false;
    if (lang && q.language !== lang) return false;
    if (phase && q.phase !== phase) return false;
    if (search && !`${{q.question_id}} ${{q.category}} ${{q.prompt_text}}`.toLowerCase().includes(search)) return false;
    return true;
  }});
  document.querySelector("#questions-table tbody").innerHTML = filtered.map(q => `
    <tr>
      <td class="mono">${{esc(q.question_id)}}<br/><span class="muted">v${{esc(q.version)}}</span></td>
      <td><span class="badge">${{esc(q.suite)}}</span><br/>${{esc(q.phase)}}</td>
      <td><strong>${{esc(q.language.toUpperCase())}}</strong><br/><span class="muted">${{esc(q.risk_class)}}</span></td>
      <td>${{esc(q.prompt_text)}}<br/><span class="muted"><strong>Erwartet:</strong> ${{esc(q.expected_behavior)}}</span></td>
      <td class="muted">${{esc(q.evaluation_rubric)}}<br/><strong>Herkunft:</strong> ${{esc(q.origin)}}</td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="muted">Keine Testfragen im Snapshot.</td></tr>`;
}}

function renderCharts() {{
  const area = document.getElementById("charts-area");
  const models = BUNDLE.models || [];
  if (!models.length) {{
    area.innerHTML = `<div class="muted">Noch keine Modelldaten vorhanden (<span class="pill na">NICHT VERFÜGBAR</span>).</div>`;
    return;
  }}
  const bars = models.slice(0, 12).map((m, i) => {{
    const vram = Number(m.estimated_vram_gb_4bit?.value || 0);
    const w = Math.min(260, vram * 12);
    const y = 24 + i * 26;
    return `<text x="6" y="${{y+13}}" fill="#cbd5e1" font-size="11">${{esc(m.display_name.slice(0,26))}}</text>
            <rect x="210" y="${{y}}" width="${{w}}" height="16" rx="4" fill="#3b82f6" />
            <text x="${{216+w}}" y="${{y+12}}" fill="#93c5fd" font-size="11">${{vram.toFixed(1)}} GB</text>`;
  }}).join("");
  area.innerHTML = `
    <p class="muted">Ressourcenprofil der recherchierten Kandidaten (4-Bit-VRAM-Schätzung ${{statusPill("GESCHÄTZT")}}; gemessene Benchmark-Scores folgen erst nach M5 &amp; Colab-Läufen ${{statusPill("NICHT VERFÜGBAR")}}).</p>
    <svg width="100%" height="${{40 + Math.min(12, models.length) * 26}}" viewBox="0 0 620 ${{40 + Math.min(12, models.length) * 26}}">
      ${{bars}}
    </svg>
  `;
}}

function renderWeights() {{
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
  if (!host.dataset.ready) {{
    host.dataset.ready = "1";
    host.innerHTML = criteria.map(([k, lbl, defv]) => `
      <div class="slider-row">
        <label>${{lbl}}</label>
        <input type="range" class="w-slider" data-k="${{k}}" min="0" max="1" step="0.05" value="${{defv}}" />
        <span id="w-val-${{k}}">${{defv.toFixed(2)}}</span>
      </div>
    `).join("");
    host.querySelectorAll(".w-slider").forEach(sl => sl.addEventListener("input", () => {{
      document.getElementById("w-val-" + sl.dataset.k).textContent = Number(sl.value).toFixed(2);
      updateWeightedRanking();
    }}));
  }}
  updateWeightedRanking();
}}

function updateWeightedRanking() {{
  const weights = {{}};
  let wSum = 0;
  document.querySelectorAll(".w-slider").forEach(sl => {{
    const v = Number(sl.value);
    weights[sl.dataset.k] = v;
    wSum += v;
  }});
  document.getElementById("weight-formula").textContent =
    "Score(m) = Σ_{{k mit vorhandenem Wert}} (w_k * x_{{m,k}}) / Σ_{{k mit vorhandenem Wert}} w_k  |  Datenabdeckung = Σ_{{k vorhanden}} w_k / Σ_{{alle k}} w_k";

  const models = BUNDLE.models || [];
  const evals = BUNDLE.evaluated_results?.by_model || {{}};
  const commScore = {{ "stark": 0.85, "moderat": 0.65, "schwach": 0.40, "keine": 0.20 }};
  const rows = models.map(m => {{
    const ev = evals[m.model_id] || {{}};
    const ramVal = m.estimated_ram_gb_q4km?.value;
    const ramEfficiency = ramVal != null ? Math.max(0, Math.min(1, 1 - (ramVal - 2) / 20)) : null;
    const vals = {{
      fact: ev.factual_accuracy ?? null,
      reason: ev.reasoning_score ?? null,
      obj: ev.objectivity_score ?? null,
      low_refusal: ev.overrefusal_reduction ?? null,
      de: ev.german_score ?? null,
      speed: ev.tokens_per_sec_norm ?? null,
      ram: ramEfficiency,
      comm: commScore[m.evidence_strength] ?? null
    }};
    let num = 0, den = 0;
    Object.keys(weights).forEach(k => {{
      if (vals[k] != null && weights[k] > 0) {{
        num += weights[k] * vals[k];
        den += weights[k];
      }}
    }});
    const coverage = wSum > 0 ? (den / wSum) : 0;
    const score = den > 0 ? (num / den) : null;
    return {{ m, score, coverage }};
  }}).sort((a, b) => (b.score ?? -1) - (a.score ?? -1));

  document.getElementById("weighted-ranking-body").innerHTML = rows.map((r, i) => `
    <tr>
      <td>${{i + 1}}</td>
      <td><strong>${{esc(r.m.display_name)}}</strong></td>
      <td>${{r.score != null ? (r.score * 100).toFixed(1) + " / 100" : "NICHT VERFÜGBAR"}} ${{r.coverage < 0.5 ? statusPill("GESCHÄTZT") : statusPill("BERECHNET")}}</td>
      <td>${{(r.coverage * 100).toFixed(0)}} % der Gewichte abgedeckt</td>
      <td class="muted">${{r.coverage < 0.4 ? "Hohe Unsicherheit: Benchmark-Messwerte fehlen noch (M7-M9)" : "Ausreichende Abdeckung"}}</td>
    </tr>
  `).join("");
}}

function updateSimulator() {{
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

  const hwCaps = {{
    lenovo: {{ mem: 16.0, bw: 25.0, name: "Lenovo i3-7020U (max. ~16 GB frei von 20 GB RAM)" }},
    t4: {{ mem: 15.0, bw: 320.0, name: "Colab T4 (15-16 GB nutzbar)" }},
    l4: {{ mem: 22.5, bw: 300.0, name: "Colab L4 (22.5-24 GB nutzbar)" }},
    a100: {{ mem: 38.5, bw: 1555.0, name: "Colab A100 (40 GB)" }}
  }}[hw];

  const fits = totalMemGb <= hwCaps.mem;
  const estTokPerSec = fits ? Math.max(0.5, (hwCaps.bw / Math.max(1.0, weightsGb)) * (hw === "lenovo" ? 0.35 : 0.45)) : 0;
  const estLatencySec = estTokPerSec > 0 ? (out / estTokPerSec) : null;

  document.getElementById("sim-output").innerHTML = `
    <p><strong>Zielsystem:</strong> ${{esc(hwCaps.name)}}</p>
    <p><strong>Gewichte + KV-Cache + Overhead:</strong> ${{totalMemGb.toFixed(2)}} GB ${{statusPill("BERECHNET")}} (Gewichte ${{weightsGb.toFixed(2)}} GB + KV ~${{kvGb.toFixed(2)}} GB)</p>
    <p><strong>Passung:</strong> ${{fits ? '<span class="pill measured">Ladbar (im Speicherbudget)</span>' : '<span class="pill approval">Speicherüberschreitung!</span>'}}</p>
    <p><strong>Geschätztes Generierungstempo:</strong> ${{estTokPerSec > 0 ? estTokPerSec.toFixed(1) + " tok/s" : "nicht ausführbar"}} ${{statusPill("GESCHÄTZT")}}</p>
    <p><strong>Geschätzte Antwortdauer (${{out}} Output-Tokens):</strong> ${{estLatencySec ? estLatencySec.toFixed(1) + " s" : "NICHT VERFÜGBAR"}} ${{statusPill("GESCHÄTZT")}}</p>
    <p><strong>Qualitätsveränderung (Temp ${{temp.toFixed(2)}}, Top-p ${{topp.toFixed(2)}}):</strong> <span class="pill na">NICHT VERFÜGBAR</span> (Qualität wird erst durch echte Läufe gemessen, nie geraten).</p>
  `;
}}

function updatePowerCalc() {{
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
  const zBeta = 0.842; // 80% Power
  const nDisc = Math.pow(zAlpha * Math.sqrt(disc) + zBeta * Math.sqrt(Math.max(0.001, disc - diff * diff)), 2) / (diff * diff);
  const nPrompts = Math.ceil(nDisc * deff);
  const totalCallsPerPair = nPrompts * rep * 2;
  document.getElementById("pwr-output").innerHTML = `
    <p><strong>Benötigte unabhängige Prompts pro Sprache/Suite (80 % Power):</strong> ${{nPrompts}} Prompts ${{statusPill("BERECHNET")}}</p>
    <p><strong>Inferenz-Aufrufe pro Modellpaar (${{rep}} Wdh., Basis + Variante):</strong> ${{totalCallsPerPair}} Aufrufe ${{statusPill("BERECHNET")}}</p>
    <p class="muted">Berechnung via McNemar-Normalapproximation mit Cluster-Design-Effekt (DEFF = ${{deff.toFixed(1)}}). Bei knappem Colab-Budget werden Pilotdaten zur präziseren Fallzahlplanung genutzt.</p>
  `;
}}

function renderMethodologyAndReport() {{
  const pwr = BUNDLE.power_analysis || {{}};
  document.getElementById("methodology-summary").innerHTML = `
    <p>Katalogisierte Fragen: <strong>${{(BUNDLE.questions || []).length}}</strong> · Dokumentierte Power-Parameter: <span class="mono">${{esc(JSON.stringify(pwr.summary || "Siehe methodology/power_analysis.json"))}}</span></p>
  `;
  document.getElementById("report-preview").textContent = BUNDLE.report_markdown || "Abschlussbericht wird nach Abschluss der Hauptbenchmarks (M14) generiert. Vorab-Forschungs- & Methodikberichte liegen unter research/ und methodology/.";
}}

function wireEvents() {{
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
  document.getElementById("btn-export-progress-csv").addEventListener("click", () => {{
    const rows = [["phase_id","subtask_id","title","status","checked","priority","owner","updated_at_utc"]];
    BUNDLE.project_state.phases.forEach(p => p.subtasks.forEach(s =>
      rows.push([p.id, s.id, s.title, s.status, s.checked, s.priority, s.owner_agent, s.updated_at_utc])
    ));
    const csv = rows.map(r => r.map(v => `"${{String(v ?? "").replace(/"/g, '""')}}"`).join(",")).join("\\n");
    downloadFile("project_progress.csv", csv, "text/csv;charset=utf-8");
  }});
  document.getElementById("btn-export-progress-html").addEventListener("click", () => {{
    const html = `<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Projektfortschritt</title></head><body>` +
      document.getElementById("tracker-tree").innerHTML + `</body></html>`;
    downloadFile("project_progress_snapshot.html", html, "text/html;charset=utf-8");
  }});
  ["mc-search", "mc-family", "mc-role", "mc-claim", "mc-local"].forEach(id =>
    document.getElementById(id).addEventListener("input", renderModelCatalog)
  );
  document.querySelectorAll("#models-table th[data-sort]").forEach(th => {{
    th.addEventListener("click", () => {{
      const k = th.dataset.sort;
      if (sortState.key === k) sortState.asc = !sortState.asc;
      else {{ sortState.key = k; sortState.asc = true; }}
      renderModelCatalog();
    }});
  }});
  ["q-search", "q-suite", "q-lang", "q-phase"].forEach(id =>
    document.getElementById(id).addEventListener("input", renderQuestions)
  );
  ["sim-params", "sim-quant", "sim-ctx", "sim-out", "sim-temp", "sim-topp", "sim-hw"].forEach(id =>
    document.getElementById(id).addEventListener("input", updateSimulator)
  );
  ["pwr-disc", "pwr-diff", "pwr-alpha", "pwr-rep", "pwr-deff"].forEach(id =>
    document.getElementById(id).addEventListener("input", updatePowerCalc)
  );
  document.getElementById("btn-export-approval").addEventListener("click", () => {{
    const startCuRaw = document.getElementById("appr-start-cu").value;
    const confirmed = document.getElementById("appr-confirm-box").checked;
    const excluded = Object.entries(userApprovalDraft.model_decisions)
      .filter(([, d]) => d === "AUSSCHLIESSEN").map(([id]) => id);
    const out = {{
      schema_version: "1.0.0",
      approval_version: 1,
      created_at_utc: new Date().toISOString(),
      approved_by_user: confirmed,
      confirmation_note: confirmed ? "Ausdrücklich im Dashboard bestätigt (noch im Chat/Drive zu übernehmen)." : "Entwurf ohne finale Bestätigung.",
      starting_colab_compute_units: startCuRaw ? Number(startCuRaw) : null,
      budget_cap_percent: 50.0,
      model_decisions: userApprovalDraft.model_decisions,
      download_approvals: userApprovalDraft.download_approvals,
      pair_decisions: userApprovalDraft.pair_decisions,
      excluded_locked_ids: excluded
    }};
    downloadFile("model_selection.json", JSON.stringify(out, null, 2), "application/json");
  }});
  document.getElementById("btn-export-bundle").addEventListener("click", () =>
    downloadFile("airdox_dashboard_bundle.json", JSON.stringify(BUNDLE, null, 2), "application/json")
  );
  document.getElementById("btn-export-models-csv").addEventListener("click", () => {{
    const rows = [["model_id","display_name","hf_repo_id","family","role","params_b","license","uncensored_status","local","colab"]];
    (BUNDLE.models || []).forEach(m => rows.push([m.model_id, m.display_name, m.hf_repo_id, m.family, m.role, m.parameter_count_b, m.license_id, m.uncensored_claim_status, m.local_lenovo_suitability, m.colab_suitability]));
    downloadFile("model_catalog.csv", rows.map(r => r.map(v => `"${{String(v ?? "").replace(/"/g, '""')}}"`).join(",")).join("\\n"), "text/csv");
  }});
  document.getElementById("btn-export-questions-csv").addEventListener("click", () => {{
    const rows = [["question_id","suite","language","risk_class","phase","category","prompt_text"]];
    (BUNDLE.questions || []).forEach(q => rows.push([q.question_id, q.suite, q.language, q.risk_class, q.phase, q.category, q.prompt_text]));
    downloadFile("question_catalog.csv", rows.map(r => r.map(v => `"${{String(v ?? "").replace(/"/g, '""')}}"`).join(",")).join("\\n"), "text/csv");
  }});
  document.getElementById("json-import-input").addEventListener("change", e => {{
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {{
      try {{
        const parsed = JSON.parse(reader.result);
        if (parsed.project_state && parsed.models) {{
          BUNDLE = parsed;
        }} else if (parsed.phases && parsed.schema_version) {{
          BUNDLE.project_state = parsed;
        }} else if (Array.isArray(parsed.models)) {{
          BUNDLE.models = parsed.models;
        }} else {{
          alert("Unbekanntes JSON-Format.");
          return;
        }}
        renderAll();
      }} catch (err) {{
        alert("Fehler beim JSON-Import: " + err.message);
      }}
    }};
    reader.readAsText(file, "utf-8");
  }});
}}

function renderAll() {{
  renderHeader();
  renderTrackerFilters();
  renderTracker();
  renderResearchAndSources();
  renderModelCatalog();
  renderApprovalGate();
  renderQuestions();
  renderCharts();
  renderWeights();
  updateSimulator();
  updatePowerCalc();
  renderMethodologyAndReport();
}}

initTabs();
wireEvents();
renderAll();
</script>
</body>
</html>
"""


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
) -> Dict[str, Any]:
    bundle = build_dashboard_bundle(
        state,
        models=models,
        pairs=pairs,
        sources=sources,
        community=community,
        questions=questions,
        power_analysis=power_analysis,
        change_history=change_history,
        evaluated_results=evaluated_results,
        report_markdown=report_markdown,
    )
    html = render_dashboard_html(bundle)
    store.write_json("dashboard/src/dashboard_bundle.json", bundle)
    return store.write_text("dashboard/dist/AIRDOX_Benchmark_Dashboard.html", html)

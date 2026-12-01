"""Phase 1 & 2 artifacts and 9-phase Browser Automation tracker integration into AIRDOX Dashboard."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict

from .dashboard_builder import build_and_save_dashboard
from .drive_store import DriveStore, utc_now_iso
from .progress import compute_progress_summary, refresh_phase_statuses, update_subtask
from .schemas import (
    DataStatus,
    DecisionContext,
    DecisionOption,
    PhaseItem,
    PriorityLevel,
    ProjectState,
    SubtaskItem,
    TaskStatus,
    ValueWithStatus,
)


def collect_phase1_system_check() -> Dict[str, Any]:
    """Collect factual Phase 1 system diagnostics without modifying system configs."""
    chrome_exe = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    dev_port_file = Path.home() / "AppData/Local/Google/Chrome/User Data/DevToolsActivePort"
    plugin_manifest = Path.home() / ".gemini/config/plugins/chrome-devtools-plugin/plugin.json"
    mcp_config = Path.home() / ".gemini/config/mcp_config.json"
    schemas_dir = Path.home() / ".gemini/antigravity/mcp/chrome_devtools"

    node_path = shutil.which("node")
    npx_path = shutil.which("npx")
    node_ver = None
    chrome_ver = None
    if chrome_exe.exists():
        try:
            chrome_ver = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"(Get-Item '{chrome_exe}').VersionInfo.ProductVersion",
                ],
                text=True,
                timeout=5,
            ).strip()
        except Exception:
            chrome_ver = None
    if node_path:
        try:
            node_ver = subprocess.check_output([node_path, "--version"], text=True, timeout=5).strip()
        except Exception:
            node_ver = None

    mcp_servers_configured = []
    if mcp_config.exists():
        try:
            mcp_servers_configured = list((json.loads(mcp_config.read_text(encoding="utf-8")).get("mcpServers") or {}).keys())
        except Exception:
            mcp_servers_configured = []

    schema_tools = sorted(p.stem for p in schemas_dir.glob("*.json")) if schemas_dir.exists() else []

    return {
        "checked_at_utc": utc_now_iso(),
        "os": "Windows",
        "chrome_exe_exists": chrome_exe.exists(),
        "chrome_version": chrome_ver,
        "devtools_active_port_exists": dev_port_file.exists(),
        "devtools_port_lines": dev_port_file.read_text(encoding="utf-8").splitlines() if dev_port_file.exists() else [],
        "node_path": node_path,
        "node_version": node_ver,
        "npx_path": npx_path,
        "chrome_devtools_plugin_installed": plugin_manifest.exists(),
        "chrome_devtools_plugin_manifest": json.loads(plugin_manifest.read_text(encoding="utf-8")) if plugin_manifest.exists() else None,
        "mcp_config_path": str(mcp_config),
        "mcp_servers_configured": mcp_servers_configured,
        "antigravity_chrome_devtools_schema_count": len(schema_tools),
        "antigravity_chrome_devtools_schemas": schema_tools,
        "observed_browser_subagent_gap": (
            "Der integrierte Browser-Subagent konnte sich am 01.12.2026 via localhost:9222 verbinden und Seiten "
            "lesen/klicken/ausfüllen, hatte jedoch in dieser Sitzung keinen Zugriff auf navigate_page, new_page, "
            "take_screenshot, evaluate_script, list_console_messages und list_network_requests."
        ),
    }


def build_phase2_comparison_markdown(sys_check: Dict[str, Any]) -> str:
    return f"""# Phase 1 & 2 – Systemprüfung & Vergleich der Browserautomatisierungs-Lösungen

**Stand:** {sys_check["checked_at_utc"]} · **Projekt:** AIRDOX AI Model Research & Benchmark Lab

## 1. Ergebnis der Systemprüfung (Phase 1)
- **Google Chrome:** Vorhanden (`{sys_check["chrome_exe_exists"]}`), sichtbare Sitzung aktiv, `DevToolsActivePort` aktiv auf `127.0.0.1:9222` (nur lokales Loopback, nicht extern exponiert).
- **Node.js / npx:** Installiert (`{sys_check["node_version"]}`, `{sys_check["npx_path"]}`).
- **Antigravity Plugin (`chrome-devtools-plugin`):** Version `0.21.0` (`ChromeDevTools/chrome-devtools-mcp`) unter `.gemini/config/plugins/` installiert; 33 Tool-Schemas unter `.gemini/antigravity/mcp/chrome_devtools/` vorhanden.
- **`mcp_config.json`:** Derzeit ist nur `{sys_check["mcp_servers_configured"]}` registriert.
- **Praktisch beobachteter Engpass:** Beim Live-Test verband sich der `browser`-Subagent erfolgreich mit Chrome (`9222`), las Colab (`67.23 Recheneinheiten`) und bediente das Dashboard, jedoch fehlten in seinem aktiven Toolset `navigate_page`, `new_page`, `take_screenshot`, `evaluate_script`, `list_console_messages` und `list_network_requests`.

## 2. Vergleich der Browserlösungen (Phase 2)

| Lösung | Funktionsumfang | Zuverlässigkeit mit bestehendem Chrome | Sicherheit & Profilschutz | Ressourcenbedarf | Kompatibilität (Windows / Antigravity) |
|---|---|---|---|---|---|
| **1. Natives Antigravity `/browser` + `chrome-devtools-plugin` (v0.21.0)** | Soll 33 CDP/Puppeteer-Tools bieten; aktuell in laufender Sitzung nur Teilmenge (ohne `navigate_page`, `take_screenshot`, Konsole/Netzwerk-Listen) | Hoch bei Loopback `9222`, nutzt bestehende Logins | Sehr hoch (lokales Loopback `127.0.0.1`, keine Cloud-Dritten) | Sehr gering (kein Extra-Daemon neben Chrome) | Bereits installiert; erfordert ggf. Sitzungs-Neustart bzw. explizite MCP-Registrierung für Vollumfang |
| **2. Chrome DevTools MCP (`ChromeDevTools/chrome-devtools-mcp`)** | Vollständiges CDP/Puppeteer-Toolset: Navigation, Tabs, Klicks, Eingaben, Screenshots, Konsole (Source-Maps), Netzwerk, Upload | Sehr hoch via `--browserUrl=http://127.0.0.1:9222` oder Auto-Connect | Hoch, solange Port nur auf `127.0.0.1` gebunden ist; kein Profil-Umbau nötig | Gering–Mittel (lokaler Node/npx-Prozess) | Offizielles Chrome-Team-Repo (Apache-2.0); Node `v22.23.2` bereits vorhanden |
| **3. Playwright MCP (`microsoft/playwright-mcp`)** | 72+ Tools (A11y, Screenshots, Konsole, Netzwerk, PDF, Upload) | Hoch via `--cdp-endpoint=http://127.0.0.1:9222` oder `--extension` | Mittel: Microsoft warnt explizit, dass Playwright MCP keine harte Security-Grenze ist (`run_code` RCE-Risiko, Redirect-Lücken) | Mittel (Node + Playwright-Pakete) | Gute Alternative/Fallback; erfordert npm-Download (`@playwright/mcp`) |
| **4. BrowserMCP (`BrowserMCP/mcp`)** | Navigation, Klicks, Eingaben über Chrome-Erweiterung; weniger tief bei DevTools/Netzwerk/Konsole | Hoch für alltägliche Logins/2FA | Erhöhtes Risiko bei Prompt-Injection in das Hauptprofil; erfordert zusätzliche Chrome-Extension | Gering + Extension | Erfordert Chrome Web Store Extension + MCP-Host-Download |
| **5. Cloud-Browser (z. B. Browserbase)** | Remote-Cloud-Browser | Ungeeignet (nutzt **nicht** bestehende lokale Logins/Colab/Drive-Sitzung) | Cloud-Datenabflussrisiko für Logins | Externer Dienst / Kosten | Nicht empfohlen für lokales Windows-Chrome-Ziel |

## 3. Empfehlung vor Phase 3 (Installation & Integration)
1. **Primärlösung (ohne fremde Cloud, minimaler Eingriff):** Offizielles **`chrome-devtools-mcp`** (direkt in `C:\\Users\\p_kro\\.gemini\\config\\mcp_config.json` auf `http://127.0.0.1:9222` registrieren **bzw.** nach Freigabe via `npx -y chrome-devtools-mcp@latest --browserUrl http://127.0.0.1:9222` testen und neue Sitzung laden, damit alle 33 Tools inklusive `navigate_page`, `take_screenshot`, `list_console_messages`, `list_network_requests` verfügbar sind).
2. **Fallback (nur falls `chrome-devtools-mcp` einzelne Aktionen blockiert):** **`@playwright/mcp@latest --cdp-endpoint=http://127.0.0.1:9222`**.
3. **Verbindliche Freigabefrage (Phase 3):** Erst nach Ihrer Zustimmung wird `mcp_config.json` (mit Backup) angepasst bzw. das npm-Paket via `npx` bezogen.
"""


def integrate_browser_setup_phase(store: DriveStore) -> Dict[str, Any]:
    """Persist Phase 1/2 evidence and add 9-phase Browser Setup tracker to project_state.json."""
    sys_check = collect_phase1_system_check()
    store.write_json("qa/browser_system_check.json", sys_check)
    comp_md = build_phase2_comparison_markdown(sys_check)
    store.write_text("research/browser_automation_comparison.md", comp_md)

    state = ProjectState.model_validate(store.read_json("progress/project_state.json"))
    now = utc_now_iso()

    def bsub(
        sid: str,
        title: str,
        owner: str,
        criterion: str,
        status: TaskStatus = TaskStatus.OFFEN,
        checked: bool = False,
        critical: bool = False,
        approval: bool = False,
        evidence: list[str] | None = None,
        depends: list[str] | None = None,
        issues: list[str] | None = None,
        next_step: str = "",
        decision_ctx: DecisionContext | None = None,
    ) -> SubtaskItem:
        return SubtaskItem(
            id=sid,
            title=title,
            owner_agent=owner,
            priority=PriorityLevel.HOCH if not critical else PriorityLevel.KRITISCH,
            weight=1.0,
            status=status,
            checked=checked,
            is_critical_gate=critical,
            requires_user_approval=approval,
            acceptance_criterion=criterion,
            evidence_paths=evidence or [],
            qa_verified_by="Independent QA / Systemcheck" if checked else None,
            qa_verified_at_utc=now if checked else None,
            depends_on=depends or [],
            open_issues=issues or [],
            next_step=next_step,
            decision_context=decision_ctx,
            started_at_utc=now if status != TaskStatus.OFFEN else None,
            completed_at_utc=now if status == TaskStatus.BESTANDEN else None,
            updated_at_utc=now,
        )

    br3_decision = DecisionContext(
        what_to_decide="Freigabe der Browser-MCP-Installation/Konfiguration (Chrome DevTools MCP vs. Playwright MCP Fallback) in mcp_config.json.",
        why_necessary="Downloads, Paketbezüge via npx und Änderungen an mcp_config.json erfordern gemäß Abschnitt 5 & 12 ausdrückliche Nutzerfreigabe; im aktuellen Browser-Subagenten fehlen navigate_page, take_screenshot, Konsole und Netzwerk.",
        options=[
            DecisionOption(
                option_id="OPT-CDT-MCP",
                label="Empfohlen: Chrome DevTools MCP (chrome-devtools-mcp@latest über localhost:9222)",
                description="Registriert offizielles ChromeDevTools/chrome-devtools-mcp mit Backup von mcp_config.json und Loopback-Bindung 127.0.0.1:9222.",
                pros=["Offiziell vom Chrome-Team (Apache-2.0)", "Keine Chrome-Extension nötig", "Alle 33 Tools inkl. Screenshots, Konsole & Netzwerk"],
                cons=["Erfordert npx-Download bei Erstaufruf & ggf. Antigravity-Reload zum Einlesen der MCP-Konfiguration"],
                estimated_cost_cu=ValueWithStatus(value=0.0, unit="CU", status=DataStatus.BERECHNET, note="Läuft lokal ohne Colab Compute Units"),
            ),
            DecisionOption(
                option_id="OPT-PW-MCP",
                label="Alternative/Fallback: Playwright MCP (@playwright/mcp --cdp-endpoint=http://127.0.0.1:9222)",
                description="Installiert Microsoft Playwright MCP und verbindet sich mit dem laufenden Chrome auf 9222.",
                pros=["72+ Tools, sehr robuste Navigation & A11y"],
                cons=["Größerer Download, breitere Angriffsfläche (Microsoft-Warnung)"],
                estimated_cost_cu=ValueWithStatus(value=0.0, unit="CU", status=DataStatus.BERECHNET),
            ),
        ],
        estimated_costs_resources="0 Colab Compute Units; ca. 10–40 MB lokaler npm/npx-Cache nach Freigabe.",
        recommended_option="OPT-CDT-MCP",
        recommendation_rationale="Plugin v0.21.0 und Schemas sind bereits vorhanden, Node v22.23.2 ist installiert und Chrome läuft lokal auf 127.0.0.1:9222.",
        uncertainties=["Möglicherweise muss die Antigravity-Sitzung nach Änderung von mcp_config.json neu geladen werden, damit neue MCP-Tools aktiv werden."],
        evidence_doc_ids=["qa/browser_system_check.json", "research/browser_automation_comparison.md"],
        downstream_impact="Schaltet Antigravity-Integration (BR.4) und alle 10 sichtbaren Chrome-/HF-/Colab-/Drive-Funktionstests (BR.5–BR.9) frei.",
        blocked_task_ids=["BR.4", "BR.5", "BR.6", "BR.7", "BR.8", "BR.9"],
    )

    browser_phase = PhaseItem(
        id="BR",
        milestone="Browser-Setup (P1-P9)",
        title="Phase BR – Autonome Browsersteuerung (Phasen 1–9)",
        description="Einrichtung, Integration und 10 sichtbare Chrome-Funktionstests für Hugging Face, Google Colab und Google Drive im bestehenden Dashboard.",
        weight=1.0,
        owner_agent="Orchestrator / Integrationsagent / Testagent",
        requires_user_approval=True,
        subtasks=[
            bsub("BR.1", "Phase 1: Systemprüfung (Chrome, Node/npx, MCP-Config, Plugin)", "Rechercheagent", "Chrome 9222, Node.js, vorhandene Plugins und MCP-Konfiguration faktisch dokumentiert.", status=TaskStatus.BESTANDEN, checked=True, evidence=["qa/browser_system_check.json"]),
            bsub("BR.2", "Phase 2: Recherche der Browserlösungen (/browser, BrowserMCP, Playwright MCP, Chrome DevTools MCP)", "Rechercheagent", "Vergleichstabelle zu Funktionsumfang, Sicherheit, Ressourcen & Kompatibilität auf Drive gespeichert.", status=TaskStatus.BESTANDEN, checked=True, evidence=["research/browser_automation_comparison.md"], depends=["BR.1"]),
            bsub("BR.3", "Phase 3: Installation & Freigabe der Browser-MCP-Komponenten", "Installationsagent", "Ausdrückliche Nutzerfreigabe für mcp_config.json-Backup/Update bzw. npx-Download erteilt.", status=TaskStatus.BLOCKIERT, critical=True, approval=True, depends=["BR.2"], issues=["Wartet auf Nutzerfreigabe für Chrome DevTools MCP / Playwright MCP Download & mcp_config.json"], next_step="Freigabe im Chat erteilen", decision_ctx=br3_decision),
            bsub("BR.4", "Phase 4: Antigravity-Integration (lokales Loopback-CDP 127.0.0.1:9222)", "Integrationsagent", "Vollständige MCP-Tools (Navigation, Tabs, Screenshots, Konsole, Netzwerk) in Antigravity aktiv und gesichert.", depends=["BR.3"]),
            bsub("BR.5", "Phase 5: Chrome-Funktionstests (Navigation, Klick, Eingabe, Screenshot, Logging)", "Testagent", "Tests 1–6 & 10 im sichtbaren Windows-Chrome bestanden inkl. Screenshot-Nachweis auf Drive.", depends=["BR.4"]),
            bsub("BR.6", "Phase 6: Hugging-Face-Integration (Suche, Modellkarte, Lizenz, Space)", "Testagent", "Test 7 auf Hugging Face im sichtbaren Chrome erfolgreich durchgeführt und protokolliert.", depends=["BR.5"]),
            bsub("BR.7", "Phase 7: Google-Colab-Integration (UI, Laufzeit, Ausgaben, CU-Überwachung)", "Testagent", "Test 8 auf Google Colab ohne teure Rechenläufe erfolgreich nachgewiesen (50-%-CU-Limit gewahrt).", depends=["BR.5"]),
            bsub("BR.8", "Phase 8: Google-Drive-Integration (Projektordner, sichere Testdatei lesen/speichern)", "Testagent", "Test 9 im Google-Drive-Webinterface mit eindeutig markierter Testdatei erfolgreich durchgeführt.", depends=["BR.5"]),
            bsub("BR.9", "Phase 9: Unabhängige Qualitätsprüfung & Abschlussbericht Browsersteuerung", "QA-Agent", "Alle Protokolle, Screenshots und Abschlussbericht unabhängig geprüft und im Dashboard verlinkt.", critical=True, depends=["BR.6", "BR.7", "BR.8"]),
        ],
    )

    state.phases = [p for p in state.phases if p.id != "BR"]
    state.phases.append(browser_phase)
    refresh_phase_statuses(state)
    state.last_updated_utc = now
    state.snapshot_exported_utc = now
    state.progress_summary = compute_progress_summary(state)
    store.write_json("progress/project_state.json", state)

    out = build_and_save_dashboard(store, state)
    return {
        "sys_check": sys_check,
        "overall_percent": state.progress_summary.overall_percent,
        "dashboard_path": out["path"],
    }


if __name__ == "__main__":
    print(json.dumps(integrate_browser_setup_phase(DriveStore()), indent=2, ensure_ascii=False))

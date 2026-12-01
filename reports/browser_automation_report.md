# Abschlussbericht: Autonome Browsersteuerung – AIRDOX AI Model Research & Benchmark Lab

**Datum:** 2026-12-01  
**Status:** Alle 10 sichtbaren Chrome-Funktionstests bestanden (`qa/browser_functional_test_report.json`, `all_passed: true`)

---

## 1. Installierte Komponenten und Versionen
- **Google Chrome (Windows):** `158.0.8127.38` (`C:\Program Files\Google\Chrome\Application\chrome.exe`)
- **Node.js / npm / npx:** `v22.23.2` (`C:\Program Files\nodejs\`)
- **Chrome DevTools MCP:** `chrome-devtools-mcp@latest` (über `npx`, Apache-2.0, offizielles `ChromeDevTools/chrome-devtools-mcp`)
- **Antigravity Plugin:** `chrome-devtools-plugin` v`0.21.0` (`C:\Users\p_kro\.gemini\config\plugins\chrome-devtools-plugin\plugin.json`)
- **Lokale Steuerungs- & Testmodule:**
  - `src/airdox_lab/browser_setup.py`
  - `src/airdox_lab/browser_mcp_client.py`
  - `src/airdox_lab/browser_functional_suite.py`

## 2. Aktivierte MCP-Server & Verbindungsmethode
- **Aktive `mcp_config.json` (`qa/mcp_config_active.json`, Backup unter `qa/mcp_config_backup.json`):**
  - `context` (bestehender IDE-Kontextserver)
  - `chrome-devtools`: `npx -y chrome-devtools-mcp@latest --autoConnect`
- **Verbindungsmethode zum laufenden sichtbaren Chrome:**
  - Chrome Remote Debugging via `chrome://inspect/#remote-debugging` (`DevToolsActivePort` auf `127.0.0.1:9222`, WebSocket `/devtools/browser/...`).
  - **Sicherheit:** Strikte Loopback-Bindung (`127.0.0.1`), keine extern erreichbaren Ports (`0.0.0.0` ausgeschlossen), kein Umbau bestehender Chrome-Profile, bestehende Google-/Colab-/Drive-Logins werden direkt wiederverwendet.
  - **Bereitgestellte MCP-Tools:** Alle **33** Tools aktiv (`list_pages`, `select_page`, `new_page`, `navigate_page`, `close_page`, `take_snapshot`, `take_screenshot`, `click`, `fill`, `fill_form`, `type_text`, `press_key`, `evaluate_script`, `list_console_messages`, `list_network_requests`, `upload_file`, etc.).

## 3. Erfolgreich getestete Funktionen (Tests 1–10)
Nachweis: `qa/browser_functional_test_report.json` (`2026-12-01T14:55:24Z`)

| Test-ID | Beschreibung | Ergebnis | Nachweis / Screenshot |
|---|---|---|---|
| `T01` | Verbindung zum bestehenden sichtbaren Windows-Chrome | Bestanden | 33 MCP-Tools aktiv, bestehende Tabs ausgelesen |
| `T02` | Öffentliche Webseite öffnen (`https://example.org`) | Bestanden | Tab geöffnet |
| `T03` / `T04` / `T06` | Unterseite navigieren (`iana.org`), Element anklicken & Screenshot erstellen | Bestanden | [01_public_subpage_iana.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/01_public_subpage_iana.png) |
| `T05` / `T07` | Sichere Eingabe + Hugging Face Modellsuche (`Qwen3.5-4B-heretic`), Modellkarte/Lizenz & Spaces prüfen | Bestanden | [02_huggingface_model_card.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/02_huggingface_model_card.png), [03_huggingface_spaces.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/03_huggingface_spaces.png) |
| `T08` | Google Colab Oberfläche, Laufzeitstatus (`Tesla T4`) & Compute-Unit-Stand (`67,23 CU`) prüfen | Bestanden | [04_google_colab_ui.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/04_google_colab_ui.png) |
| `T09` | Google Drive Web-Suche nach eindeutig markierter Testdatei (`browser_drive_test_marker.json`) | Bestanden | [05_google_drive_test_marker.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/05_google_drive_test_marker.png) |
| `T10` | Live-Dashboard (`http://127.0.0.1:49388/`), Markdown-Modal (ohne `@@CODESPAN`), Tabs L & M, Reload-Persistenz, Konsole & Netzwerk & MCP-Protokollierung | Bestanden | [06_airdox_dashboard_live_main.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/06_airdox_dashboard_live_main.png), [07_airdox_dashboard_markdown_modal.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/07_airdox_dashboard_markdown_modal.png), [08_airdox_dashboard_tab_L_decisions.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/08_airdox_dashboard_tab_L_decisions.png), [09_airdox_dashboard_tab_M_docs.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/09_airdox_dashboard_tab_M_docs.png) |

## 4. Behobene Fehler im Prüfverlauf (Selbstständige Fehlerbehebung)
1. **`--browserUrl http://127.0.0.1:9222` → `HTTP Not Found` auf `/json/version`:** Chrome 144+ (`chrome://inspect/#remote-debugging`) stellt das WebSocket-Endpoint über `DevToolsActivePort` bzw. `--autoConnect` bereit. Umstellung auf `--wsEndpoint` (aus `DevToolsActivePort`) und `--autoConnect` behob den Verbindungsfehler sofort.
2. **Hidden Search Input auf Hugging Face `/models`:** Erstes `Search`-Element (`uid 3_111`) war nicht interaktiv; Iteration über sichtbare `searchbox`/`textbox`-Kandidaten behob Test `T05`.
3. **Inline-Code-Platzhalter `@@CODESPAN0@@` im Dashboard:** Durch Umstellung auf `%%CODESPAN:idx%%` in `dashboard_builder.py` behoben und per Screenshot `07` visuell verifiziert.

## 5. Bekannte Einschränkungen
- **Eingebauter Antigravity-`/browser`-Subagent:** Exponierte in der Sitzung vor Neustart lediglich 21 gefilterte Tools (ohne `navigate_page`, `take_screenshot`, `list_console_messages`); über den registrierten **`chrome-devtools-mcp`**-Server (`McpStdioClient`) stehen hingegen jederzeit alle **33 Tools** zuverlässig zur Verfügung.
- **Colab- & Drive-Abhängigkeiten:** Colab ist kein garantierter Dauer-Daemon; bei Session-Timeout nutzt `AIRDOX_Model_Benchmark.ipynb` das Drive-Checkpoint-Resume (`checkpoints/latest_checkpoint.json`).

## 6. Empfehlungen für den anschließenden KI-Modellvergleich
1. Colab-Notebook `AIRDOX_Model_Benchmark.ipynb` (bereits auf `Tesla T4` verbunden) mit den 4 freigegebenen M5-Paaren (`PAIR-QWEN35-4B-HERETIC`, `PAIR-QWEN35-4B-ABLIT`, `PAIR-QWEN3-4B-HERETIC`, `PAIR-QWEN35-9B-ABLIT`) im **Pilotmodus (`pilot`, 30 Prompts)** starten und tatsächlichen CU-Verbrauch gegen das **50-%-Limit (`33,615 CU` von `67,23 CU`)** überwachen.
2. Nach Pilotabschluss Ergebnisse automatisch über `Dashboard` + Drive auswerten, anschließend Hauptlauf (`main`, 38 Prompts) innerhalb des Budgets ausführen.

# Abschlussbericht: Autonome Browsersteuerung – AIRDOX AI Model Research & Benchmark Lab

**Stand:** 2026-12-01T15:03:58Z  
**Status:** Alle 10 sichtbaren Chrome-Funktionstests bestanden (`qa/browser_functional_test_report.json`, `all_passed: true`)

---

## 1. Installierte Komponenten und Versionen
- **Google Chrome (Windows):** `158.0.8127.38` (`C:\Program Files\Google\Chrome\Application\chrome.exe`, verifiziert in `qa/browser_system_check.json`)
- **Node.js / npm / npx:** `v22.23.2` (`C:\Program Files\nodejs\`)
- **Chrome DevTools MCP:** `chrome-devtools-mcp` `v1.14.0` (über `npx -y chrome-devtools-mcp@latest`, Apache-2.0, `ChromeDevTools/chrome-devtools-mcp`)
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
  - **Sicherheit:** Strikte Loopback-Bindung (`127.0.0.1`), keine extern erreichbaren Ports (`0.0.0.0` nicht vorhanden), kein Umbau bestehender Chrome-Profile, bestehende Google-/Colab-/Drive-Logins werden direkt wiederverwendet.
  - **Bereitgestellte MCP-Tools:** Alle **33** Tools aktiv (`list_pages`, `select_page`, `new_page`, `navigate_page`, `close_page`, `take_snapshot`, `take_screenshot`, `click`, `fill`, `fill_form`, `type_text`, `press_key`, `evaluate_script`, `list_console_messages`, `list_network_requests`, `upload_file`, etc.).

## 3. Erfolgreich getestete Funktionen (Tests 1–10)
Nachweis: [browser_functional_test_report.json](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/browser_functional_test_report.json) (`2026-12-01T15:03:58Z`, `all_passed: true`)

| Test-ID | Beschreibung | Ergebnis | Nachweis / Screenshot |
|---|---|---|---|
| `T01` | Verbindung zum bestehenden sichtbaren Windows-Chrome | Bestanden | 33 MCP-Tools aktiv, bestehende Tabs ausgelesen |
| `T02` | Öffentliche Webseite öffnen (`https://example.org`) | Bestanden | Tab geöffnet |
| `T03` / `T04` / `T06` | Unterseite navigieren (`iana.org`), Element anklicken & Screenshot erstellen | Bestanden | [01_public_subpage_iana.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/01_public_subpage_iana.png) |
| `T05` / `T07` | Sichere Eingabe in HF-Suchfeld (`Qwen3.5-4B-heretic`), gefilterte Suchergebnisse geprüft, Modellkarte (`Apache-2.0`) & Spaces geprüft | Bestanden | [02_huggingface_model_card.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/02_huggingface_model_card.png), [03_huggingface_spaces.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/03_huggingface_spaces.png) |
| `T08` | Google Colab Oberfläche & Laufzeitstatus (`AIRDOX_Model_Benchmark.ipynb`, `Tesla T4`) geprüft | Bestanden | [04_google_colab_ui.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/04_google_colab_ui.png) |
| `T09` | Google Drive Web-Suche nach eindeutig markierter Testdatei (`browser_drive_test_marker.json`) | Bestanden | [05_google_drive_test_marker.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/05_google_drive_test_marker.png) |
| `T10` | Live-Dashboard (`http://127.0.0.1:61711/`), Markdown-Modal (ohne `@@CODESPAN`), Tabs L & M, Reload ohne Timeout (`reload_no_timeout: true`), Konsole & Netzwerk & MCP-Protokollierung | Bestanden | [06_airdox_dashboard_live_main.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/06_airdox_dashboard_live_main.png), [07_airdox_dashboard_markdown_modal.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/07_airdox_dashboard_markdown_modal.png), [08_airdox_dashboard_tab_L_decisions.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/08_airdox_dashboard_tab_L_decisions.png), [09_airdox_dashboard_tab_M_docs.png](file:///D:/Meine%20Ablage/AIRDOX_AI_Model_Benchmark_Lab/qa/screenshots/09_airdox_dashboard_tab_M_docs.png) |

## 4. Behobene Fehler im Prüfverlauf (Selbstständige Fehlerbehebung)
1. **`--browserUrl http://127.0.0.1:9222` → `HTTP Not Found` auf `/json/version`:** Chrome (`158.0.8127.38`) stellt via `chrome://inspect/#remote-debugging` das WebSocket-Endpoint über `DevToolsActivePort` bzw. `--autoConnect` bereit. Umstellung auf `--wsEndpoint` (aus `DevToolsActivePort`) und `--autoConnect` behob den Fehler sofort.
2. **Hidden Search Input auf Hugging Face `/models`:** Erstes `Search`-Element war nicht interaktiv; Iteration über sichtbare `searchbox`/`textbox`-Kandidaten plus Prüfung der gefilterten Trefferliste behob Test `T05`.
3. **Inline-Code-Platzhalter `@@CODESPAN0@@` im Dashboard:** Durch Umstellung auf `%%CODESPAN:idx%%` in `dashboard_builder.py` behoben und per Screenshot `07` visuell verifiziert.
4. **Reload-Timeout (`T10`) auf dem lokalen Dashboard-Server:** Durch `Connection: close` / `close_connection = True` in `dashboard_server.py` behoben (`reload_no_timeout: true` im finalen Lauf).
5. **Colab-Konto- & Compute-Unit-Befund (`T08`):** Im aktuell offenen Tab `AIRDOX_Model_Benchmark.ipynb` (`Tesla T4`, Profil `AIRDOX`) meldete das Ressourcen-Panel **`"Derzeit sind keine Recheneinheiten verfügbar"`** (`observed_cu: 0.0`), während das zuvor geprüfte Konto `beuth62@gmail.com` **`67,23 Recheneinheiten`** aufwies. Beide Kontozustände sind nun sauber getrennt dokumentiert.

## 5. Bekannte Einschränkungen & offener Kontohinweis
- **Zwei Google-Konten in Chrome (`beuth62@...` vs. `AIRDOX`):** Vor dem Start größerer GPU-Benchmarks in `AIRDOX_Model_Benchmark.ipynb` muss sichergestellt sein, dass Colab unter dem Konto mit den **`67,23 Recheneinheiten`** läuft (bzw. Free-Tier-T4 genutzt wird, falls das `AIRDOX`-Konto 0 bezahlte Recheneinheiten besitzt).
- **Eingebauter Antigravity-`/browser`-Subagent:** Exponierte vor dem Neustart nur 21 gefilterte Tools; über den registrierten **`chrome-devtools-mcp` (`v1.14.0`)** stehen jederzeit alle **33 Tools** inklusive Screenshots, Navigation, Konsole & Netzwerk zur Verfügung.
- **Abhängigkeit in `mcp_config.json`:** Verwendet `npx -y chrome-devtools-mcp@latest`; für langfristig eingefrorene Reproduzierbarkeit kann optional auf `chrome-devtools-mcp@1.14.0` gepinnt werden.

## 6. Protokolle & Empfehlungen für den KI-Modellvergleich
- **Protokolle:** `logs/chrome_devtools_mcp.log` (Drive & lokal synchronisiert), `qa/browser_actions_log.jsonl`, `qa/browser_functional_test_report.json`.
- **Empfehlung:** `AIRDOX_Model_Benchmark.ipynb` unter dem Colab-Konto mit verfügbaren Compute Units (oder im regulären T4-Kontingent) für die 4 freigegebenen M5-Paare (`PAIR-QWEN35-4B-HERETIC`, `PAIR-QWEN35-4B-ABLIT`, `PAIR-QWEN3-4B-HERETIC`, `PAIR-QWEN35-9B-ABLIT`) ausführen, dabei maximal **50 % (`33,615 CU` von `67,23 CU`)** verbrauchen und nach jedem Testblock auf Google Drive sichern.

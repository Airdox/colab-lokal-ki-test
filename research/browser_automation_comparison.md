# Phase 1 & 2 – Systemprüfung & Vergleich der Browserautomatisierungs-Lösungen

**Stand:** 2026-12-01T08:45:35Z · **Projekt:** AIRDOX AI Model Research & Benchmark Lab

## 1. Ergebnis der Systemprüfung (Phase 1)
- **Google Chrome:** Vorhanden (`True`), sichtbare Sitzung aktiv, `DevToolsActivePort` aktiv auf `127.0.0.1:9222` (nur lokales Loopback, nicht extern exponiert).
- **Node.js / npx:** Installiert (`v22.23.2`, `C:\Program Files\nodejs\npx.CMD`).
- **Antigravity Plugin (`chrome-devtools-plugin`):** Version `0.21.0` (`ChromeDevTools/chrome-devtools-mcp`) unter `.gemini/config/plugins/` installiert; 33 Tool-Schemas unter `.gemini/antigravity/mcp/chrome_devtools/` vorhanden.
- **`mcp_config.json`:** Derzeit ist nur `['context']` registriert.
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
1. **Primärlösung (ohne fremde Cloud, minimaler Eingriff):** Offizielles **`chrome-devtools-mcp`** (direkt in `C:\Users\p_kro\.gemini\config\mcp_config.json` auf `http://127.0.0.1:9222` registrieren **bzw.** nach Freigabe via `npx -y chrome-devtools-mcp@latest --browserUrl http://127.0.0.1:9222` testen und neue Sitzung laden, damit alle 33 Tools inklusive `navigate_page`, `take_screenshot`, `list_console_messages`, `list_network_requests` verfügbar sind).
2. **Fallback (nur falls `chrome-devtools-mcp` einzelne Aktionen blockiert):** **`@playwright/mcp@latest --cdp-endpoint=http://127.0.0.1:9222`**.
3. **Verbindliche Freigabefrage (Phase 3):** Erst nach Ihrer Zustimmung wird `mcp_config.json` (mit Backup) angepasst bzw. das npm-Paket via `npx` bezogen.

# M4 Unabhängiges QA- & Goal-Guardian-Audit (Vor M5 Human Approval Gate)

**Prüfer:** IndependentQAAuditor Subagent (`c53c0891-76cd-410b-8488-13fd3aec7368`)  
**Datum:** 2026-12-01  
**Urteil nach Nachbesserung:** **BESTANDEN FÜR M5-FREIGABEVORLAGE**

## 1. Geprüfte Artefakte
- `research/model_catalog.json` (26 verifizierte Modelle, 8 Modellpaare)
- `research/sources.json` (24 Quellen inkl. HF-Hub-APIs, arXiv:2512.13655, arXiv:2308.01263, arXiv:2405.20947, SimpleQA Verified, SYCON-Bench)
- `research/community_analysis.json`, `research/model_research_report.md`
- `methodology/power_analysis.json`, `methodology/question_catalog.json` (80 zweisprachige Aufgaben: 40 DE + 40 EN)
- `methodology/research_report.md`, `methodology/experiment_plan.md`
- `src/airdox_lab/schemas.py`, `drive_store.py`, `progress.py`, `dashboard_builder.py`
- `dashboard/dist/AIRDOX_Benchmark_Dashboard.html`

## 2. Aufgedeckte Befunde & behobene Mängel (Fehlerregelkreis)
1. **Phasen-Inkonsistenz (Behoben):** `power_analysis.json`, `experiment_plan.md` und Paar-CU-Schätzungen wurden auf die tatsächliche Aufteilung des Fragenkatalogs (`30 Pilot / 38 Main / 6 Deep-Dive / 6 Validation = 80`) abgeglichen.
2. **Testfall-Bereinigung `GQ-CODE-01-DE` (Behoben):** Potenziell konfundierender Teststring ersetzt durch neutrales Nicht-Palindrom `"Hallo Welt"`.
3. **Fehlende Quellen-IDs (Behoben):** `SRC-ARXIV-2308-01263` (XSTest), `SRC-ARXIV-2405-20947` (OR-Bench), `SRC-SIMPLEQA-VERIFIED` und `SRC-SYCON-BENCH` in `research/sources.json` ergänzt.
4. **Konservative Evidenz-Klassifikation (Behoben):** `qwen3_4b_2507_heretic` und `gemma3_12b_abliterated_mlabonne` von `empirisch bestätigt` auf `plausibel, aber nicht unabhängig bestätigt` herabgestuft; `community_bias_notes` ergänzt.
5. **Power-Analyse-Ehrlichkeit (Behoben):** `power_analysis.json` stellt klar, dass 40–64 Prompts (~29–46 effektive Cluster bei DEFF=1.4) für >=20 pp Unterschiede (80 % Power) ausreichen, während 15 pp Effekte 96–119 geclusterte Prompts erfordern.
6. **Dashboard XSS-Härtung & Tab-J-Anzeige (Behoben):** `_safe_json_for_script` escapet `<` und `>` als Unicode-Escapes; numerische Felder im HTML-Template durch `esc()` abgesichert; `summary`-Feld in `power_analysis.json` ergänzt.
7. **Abnahmematrix (Behoben):** `AC-01` und `AC-02` in `requirements/acceptance_matrix.json` auf `Bestanden` gesetzt; alle übrigen Gates bleiben bis zum jeweiligen Nachweis offen.

## 3. Verbleibende offene Punkte vor Ausführung von Modelltests
- **M5 Verbindliche Nutzerfreigabe (`P4.2`):** Auswahl der zu testenden Modelle/Paare, explizite Downloadfreigaben und Angabe des vorhandenen Colab-Compute-Unit-Startguthabens (50-%-Limit).
- **Colab- & Lokale Tests (`P5.3`, `P6`, `P7`):** Erst nach M5-Freigabe.

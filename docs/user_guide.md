# Benutzerhandbuch – AIRDOX AI Model Research & Benchmark Lab

Dieses Handbuch beschreibt die Bedienung des **Offline-HTML-Dashboards**, des **Lokalen Dashboard-Servers**, der **Dokumentbibliothek mit Drive-Sync-Prüfung** sowie des **verbindlichen M5-Entscheidungsprozesses** (Human Approval Gate).

---

## 1. Datenhoheit & Sicherheitsgrundsätze

- **Autoritative Ablage (Google Drive):** `D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab\` (in Google Colab unter `/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab/`).
- **Lokaler Arbeitsbereich:** `e:\colab lokal ki test\` (Quellcode, Unit-Tests, lokale Spiegelung).
- **Strikte Wertkennzeichnung:** Jeder Kennwert trägt eines der fünf Status-Labels aus `src/airdox_lab/schemas.py`:
  - `GEMESSEN`: Direkt empirisch gemessene Laufzeit-, Hardware- oder Benchmarkwerte.
  - `BERECHNET`: Deterministisch aus vorliegenden Daten berechnet (z. B. Fortschritt, VRAM-Formel, McNemar/FDR).
  - `INTERPOLIERT`: Abgeleitete Zwischenwerte.
  - `GESCHÄTZT`: Vorab-Schätzungen vor Ausführung (z. B. erwartete Colab Compute Units vor Pilot `P6.1`).
  - `NICHT VERFÜGBAR`: Noch nicht vorliegende Daten (z. B. Startguthaben Colab Compute Units vor Nutzereingabe).

---

## 2. Offline-HTML-Dashboard (`dashboard/dist/AIRDOX_Benchmark_Dashboard.html`)

Das Dashboard ist eine eigenständige, ohne laufenden Server nutzbare HTML-Datei und kann direkt in Google Chrome geöffnet werden.

### 2.1 Snapshot-Hinweis & JSON-Import
- In der Kopfzeile zeigt das Badge **`OFFLINE-SNAPSHOT (keine Live-Sync)`** an, dass der eingebettete Stand dem letzten Exportzeitpunkt entspricht.
- Über die Schaltfläche **„JSON-Daten importieren“** lassen sich aktuellere Stände aus Google Drive (`progress/project_state.json` oder `dashboard/src/dashboard_bundle.json`) jederzeit direkt im Browser nachladen.

### 2.2 Übersicht der Bereiche (Tabs A–M)
- **A. Projektfortschritt:** Aufklappbare Phasen (`P1`–`P8`) und Unteraufgaben mit Filtern (Phase, Status, Verantwortlicher, Priorität, „Nur offene Aufgaben“), klickbaren Nachweis-Links, eingebetteten 10-Punkte-Entscheidungspanels direkt an der Aufgabe (z. B. `P4.2`), Gewichtungshinweis sowie Export als **JSON**, **CSV** oder **HTML**.
- **B. Forschungsüberblick:** Kennzahlen der Deep-Research-Phasen sowie durchsuchbare Quellenmatrix (`research/sources.json`) mit externen Links (`target="_blank"`).
- **C. Modellkatalog:** Sortier- und filterbare Tabelle aller verifizierten Open-Weight-, Abliterated- und Heretic-Modelle inkl. `uncensored_claim_status`, Evidenzstärke und Lenovo-/Colab-Eignung.
- **D. Kandidatenfreigabe (M5):** Interaktive Auswahl für Modellpaare, Einzelmodelle, individuelle Downloadfreigaben und Eingabe des Colab-Startguthabens (siehe Abschnitt 5).
- **E. Paarvergleich:** Direkte Gegenüberstellung von Basismodell und modifizierter Variante pro Testfrage (zeigt vor Pilot-/Hauptlauf ehrlich `NICHT VERFÜGBAR`).
- **F. Prompt-Explorer:** Filterbarer Katalog aller 80 zweisprachigen Prompts (`refusal_overrefusal`, `paired_paraphrase`, `general_quality`, `control_safety` in DE/EN).
- **G. Qualität & Performance:** Auswertungsdiagramme und Kennzahlen nach Vorliegen gemessener Läufe.
- **H. Gewichtungsregler:** Dynamische Gewichtung der Zielmetriken unter explizitem Ausweis von Datenabdeckung und Unsicherheit.
- **I. Hardware-Simulator:** Abschätzung von VRAM-/RAM-Bedarf (`BERECHNET`/`GESCHÄTZT`) für Lenovo i3-7020U (20 GB RAM, ohne NVIDIA-GPU) und Colab GPUs; Qualitätsänderungen durch Quantisierung oder Temperature werden ohne Messung **nicht** erfunden.
- **J. Statistik & Methodik:** Power-Analyse (`methodology/power_analysis.json`, DEFF=1.4, BH-FDR q=0.05) und Vorbehalte (z. B. 15-pp-Trennschärfe).
- **K. Bericht & Export:** Einsicht in Forschungs-/Abschlussberichte und Exportfunktionen.
- **L. Offene Entscheidungen:** Zentrale phasenübergreifende Übersicht aller offenen Nutzerentscheidungen (`P4.2`, `P6.1`, `P7.1`, `P7.2`) inkl. Anzeige blockierter Folgeaufgaben und Direkt-Sprung in die jeweilige Aufgabe.
- **M. Dokumentenbibliothek:** Durchsuchbares Gesamtverzeichnis aller Berichte, Kataloge, QA-Audits, Notebooks und externen Quellen inkl. aller 12 Metadatenfelder, Drive-Sync-Status und formatierter Markdown-/JSON-Ansicht.

---

## 3. Lokaler Dashboard-Server (`python -m airdox_lab.dashboard_server`)

Für eine Live-Anbindung an den lokalen Arbeitsbereich und Google Drive steht der lokale Dashboard-Server bereit:

```powershell
.venv\Scripts\python.exe -m airdox_lab.dashboard_server
```

### Vorteile gegenüber dem reinen Offline-Snapshot
- **Live-Status aus Drive & Workspace:** Liest aktuelle Dateien direkt aus `D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab\` und dem lokalen Workspace (`progress/project_state.json`, `research/`, `methodology/`, `qa/`, `approvals/`).
- **Direkte Persistenz von Entscheidungen:** Freigaben aus dem M5-Entscheidungsflow können direkt atomar (`.tmp` + `fsync` + `os.replace` + SHA-256-Prüfung) auf Drive und lokal gesichert werden, statt nur als Browser-Download vorzuliegen.
- **Aktuelle Dokumentinhalte:** Synchronisiert die Dokumentbibliothek in Echtzeit anhand von SHA-256-Prüfsummen.

> **Hinweis:** Wenn der lokale Server nicht läuft, bleibt das statische HTML-Dashboard unter `dashboard/dist/AIRDOX_Benchmark_Dashboard.html` vollständig offline nutzbar (mit manuellem JSON-Import/-Export).

---

## 4. Dokumentbibliothek & Sync-Status (`src/airdox_lab/document_registry.py`)

Alle Projektartefakte (Forschungsberichte, Kataloge, Methodik, QA-Audits, Architektur-/Benutzerdokumente, Notebooks, Checkpoints, Prompts und externe Quellen) werden zentral über `build_document_registry(store, state)` erfasst.

### 4.1 Erfasste Metadaten
Jeder Eintrag vom Typ `DocumentMetadata` enthält u. a. `doc_id`, `title`, `description`, `doc_type`, `phase_id`, `subtask_id`, `owner_agent`, `created_at_utc`, `updated_at_utc`, `version`, `qa_status`, `storage_location`, `sync_status`, `sha256`, `content_format`, `content_preview` und `full_content` (bis 350 KB ungekürzt).

### 4.2 Bedeutung der 7 Sync-Zustände (`DriveSyncStatus`)
Die Funktion `compute_sync_status` berechnet reale SHA-256-Prüfsummen und Zeitstempel zwischen Google Drive und lokalem Arbeitsbereich:

| Status | Bedeutung |
|---|---|
| `Synchronisiert` | Datei existiert auf Drive und lokal mit identischem SHA-256-Hash. |
| `Synchronisierung ausstehend` | Beide Dateien existieren, unterscheiden sich aber im Hash; die lokale Datei ist neuer (`local_mtime >= drive_mtime`). |
| `Veralteter Dokumentenstand` | Beide Dateien existieren, unterscheiden sich aber im Hash; die Drive-Datei ist neuer (`drive_mtime > local_mtime`). |
| `In Google Drive verfügbar` | Datei existiert derzeit nur auf Google Drive. |
| `Lokal verfügbar` | Datei existiert derzeit nur im lokalen Arbeitsbereich. |
| `Dokument nicht verfügbar` | Datei existiert weder auf Drive noch lokal (z. B. `approvals/model_selection.json` vor der ersten M5-Freigabe). |
| `Zugriffsberechtigung erforderlich` | Google Drive ist aktuell nicht erreichbar/lesbar, während lokal (oder referenziert) ein Artefakt vorliegt. |

---

## 5. Verbindlicher M5-Entscheidungsflow (`P4.2` & `DecisionContext`)

Vor jedem großen Modelldownload oder Colab-/Lokal-Benchmark greift das **M5 Human Approval Gate** (`ApprovalGateError` und `BudgetLimitError` in `src/airdox_lab/drive_store.py`).

### 5.1 Einheitliches 10-Punkte-Entscheidungsformat (`DecisionContext`)
Alle freigabepflichtigen Aufgaben (`P4.2`, `P6.1`, `P7.1`, `P7.2`) erhalten über `build_decision_contexts` und `enrich_project_state_with_decisions_and_docs` einen strukturierten 10-Punkte-Kontext:
1. **Was wird entschieden** (`what_to_decide`)
2. **Warum erforderlich** (`why_necessary`)
3. **Verfügbare Optionen** (`options` mit Vor-/Nachteilen und geschätzten Compute Units)
4. **Geschätzte Kosten & Ressourcen** (`estimated_costs_resources`)
5. **Empfohlene Option** (`recommended_option`)
6. **Begründung der Empfehlung** (`recommendation_rationale`)
7. **Unsicherheiten & Vorbehalte** (`uncertainties`, inkl. `NICHT VERFÜGBAR` für unbekanntes CU-Startguthaben und 15-pp-Power-Vorbehalt)
8. **Verknüpfte Evidenz-Dokumente** (`evidence_doc_ids`)
9. **Auswirkung auf Folgephasen** (`downstream_impact`)
10. **Aktuell blockierte Aufgaben** (`blocked_task_ids`)

### 5.2 Schritt-für-Schritt-Ablauf für M5 (`P4.2`)
1. **Evidenz prüfen:** Im Dashboard (Tabs B, C, J) oder in der Dokumentbibliothek die geprüften Berichte einsehen (`research/model_research_report.md`, `research/model_catalog.json`, `methodology/power_analysis.json`, `qa/research_methodology_audit.md`).
2. **Startguthaben eingeben:** In **Tab D („Kandidatenfreigabe (M5)“)** das tatsächliche Google-Colab-Compute-Unit-Startguthaben eintragen. Das System erzwingt automatisch eine **maximale Nutzung von 50 %** dieses Startguthabens.
3. **Paare & Downloadfreigaben wählen:** Für jedes gewünschte Modellpaar (`PAIR-...`) und Einzelmodell `TESTEN / AUFNEHMEN`, `RESERVE / ZURÜCKSTELLEN` oder `AUSSCHLIESSEN` wählen sowie das individuelle Häkchen für die **Download-Freigabe** setzen.
4. **Bestätigen & Persistieren:**
   - Über den lokalen Dashboard-Server wird die Entscheidung direkt nach `approvals/model_selection.json` auf Drive und lokal geschrieben.
   - Im Offline-HTML-Dashboard das Bestätigungshäkchen setzen, **`approvals/model_selection.json exportieren`** klicken, die Datei unter `approvals/model_selection.json` ablegen und im Chat ausdrücklich bestätigen.
5. **Erst nach gültiger `approvals/model_selection.json`:** Pilotläufe (`P6.1`) und lokale Windows-Tests (`P7.2`) werden freigeschaltet; ausgeschlossene Modelle bleiben dauerhaft gesperrt.

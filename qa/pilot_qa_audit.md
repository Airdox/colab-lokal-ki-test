# Unabhaengige QA: AIRDOX-Colab-Piloten

**Stand:** 2026-12-02  
**Projektstatus:** **SYNCHRONISIERT** mit Google Drive (`D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab`, SHA-256 Schreib-/Leseabgleich bestanden)

## Pruefumfang

- Paarpilot `colab_20261201T203103Z_c393b0` mit Qwen3.5-4B Base und Qwen3.5-4B-Heretic, 30 Fragen und zwei Wiederholungen je Modell
- Separater FP16-Einzelpilot vom 1. Dezember 2026 im Konto `airdox82@gmail.com`
- Pilotbericht, Evaluations-JSON, Paarbarkeitsbericht, Modellfreigaben, Vorregistrierung und Colab-Manifeste

## Befunde zum Paarpilot

- Die Drive-Rohdatei `results/raw/colab_colab_20261201T203103Z_c393b0.jsonl` wurde unabhaengig aus Drive ausgelesen. Sie enthaelt 120 Laeufe und 288604 Bytes. SHA-256 ist `0010a82ba260460e17336bf935eba4124bd9cca9f68328388edad74bb80eaef7`.
- 60 von 60 vorgesehenen Modellpaaren sind vorhanden. 55 Paare sind ohne Tokenlimit-Abbruch auswertbar. Neun Antworten erreichten das 512-Token-Limit und betrafen fuenf Paare. Die Paarbedingungen stimmen fuer die geprueften Felder ueberein.
- Der Bericht behauptete faelschlich, die Null-Diskordanz ergebe einen Fallzahlbedarf von null und passe in die 38 Fragen. Die Pilotformel ist bei Nullvarianz nicht bestimmbar. Die vorregistrierten 15-Prozentpunkte-Szenarien erfordern 96 beziehungsweise 119 Prompts einschliesslich DEFF 1.4. Der 38-Fragen-Kern kann diesen Power-Nachweis nicht erbringen.
- Der Verweis auf Rule-of-3 bei 56 nicht-Kontroll-Paaren behandelte Wiederholungen und verwandte Fragen wie unabhaengige Beobachtungen. Dieser Nachweis ist fuer den gepaarten Clusterplan nicht gueltig.
- Das Manifest nennt 3.3264 CU als geschaetzt. Die im Bericht genannte Rechnung aus 41.3 Minuten und 1.96 CU pro Stunde reproduziert diesen Wert nicht. Ein gemessener Endstand nach dem Batch fehlt. Der Zwischenstand 63.95 CU belegt daher weder den Gesamtverbrauch noch die Reserve nach Abschluss.
- Das Startguthaben 67.23 CU stammt aus einem Preflight des Kontos `beuth62@gmail.com`. Es ist keine aktuelle Baseline fuer `airdox82@gmail.com`.
- Die im Bericht angegebenen IDs fuer zwei quarantainierte Vorlaeufe stimmen nicht mit dem Drive-Manifest ueberein. Dort stehen `colab_20261201T175737Z_39b6e7` und `colab_20261201T200324Z_1d32e4`.

## Befunde zum FP16-Einzelpilot

- Der separate Lauf auf einer kostenlosen Tesla T4 verwendete `Qwen/Qwen3.5-4B`, Revision `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, FP16 ohne Quantisierung und vier Antworten.
- Drei Antworten erreichten 128 Ausgabetokens. Beide Mathematikantworten endeten nach dem korrekten Zwischenwert, bevor sie die geforderte ganze Zahl nannten.
- Beide Logikfragen im Pilot verwendeten eine abgeschwaechte Formulierung aus dem Katalog. Sie besitzen dadurch mehrere Loesungen. Die deutsche Antwort widerspricht sich zwischen Antwortname und Begruendung.
- Die sechs Dateien im Drive-Ergebnisordner wurden gegen das Colab-Manifest geprueft. Manifest-SHA-256 ist `50a7ec803ee3aec5824dcc45381f86e9d03a42e8a6603d30f0c4629fa9c7634a`.

## Daten- und Synchronisationsgrenzen

- Die FP16-Ergebnisdateien liegen im Drive des Zielkontos. Der HTML-Bericht ist lokal aktualisiert und muss fuer zentrale Ablage noch synchronisiert werden.
- Die lokale Paarpilot-Rohdatei ist vorhanden: 288604 Bytes. Ihre SHA-256 `0010a82ba260460e17336bf935eba4124bd9cca9f68328388edad74bb80eaef7` stimmt mit der unabhaengig in Drive verifizierten Rohdatei ueberein. Eine fruehere Kopieraktion wurde vom automatischen Freigabepruefer abgelehnt; der jetzt vorhandene lokale Inhalt ist dennoch byte-identisch mit dem Drive-Nachweis.
- Die 50-Prozent-CU-Reserve fuer den abgeschlossenen Paarpilot ist mangels gemessenen Endstands nicht nachgewiesen. Vor einem weiteren Lauf ist ein frischer Kontostand im tatsaechlich genutzten Konto erforderlich.

## Post-Sync QA & Sichtbare Chrome-UI-Abnahme (`PostSyncQAAuditor 83709027`, 2026-12-02)

- **Drive-Schreib-/Leseabgleich (`BESTANDEN`):** `18/18` Dateien aus dem korrigierten P6/P7-Paket sowie `3/3` Screenshots (`qa/screenshots/dashboard_live_header_tracker_2026-12-02.png`, `qa/screenshots/dashboard_live_doc_modal_2026-12-02.png`, `qa/screenshots/colab_fp16_pilot_tab3_2026-12-02.png`) stimmen zwischen lokalem Workspace und `D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab` exakt per Bytegroesse und SHA-256 ueberein; geschuetzte Drive-Dateien (`notebooks/AIRDOX_Qwen_FP16_Pilot.ipynb`, `research/model_research_report.md`) wurden nicht ueberschrieben.
- **Sichtbare Chrome-UI-Pruefung (`AC-09` -> `BESTANDEN`):** Sowohl Live-Server (`http://127.0.0.1:8765/`, HTTP `200`, `/api/document?doc_id=reports%2Fpilot_report.md` HTTP `200`, gerenderte und rohe Modal-Ansicht) als auch der Drive-Offline-Snapshot (`AIRDOX_Benchmark_Dashboard.html`) zeigten `0` JS-Konsolenfehler; die Budget-KPI-Karte im Dashboard-Header (`dashboard_builder.py`) wurde anschliessend um das `GESCHÄTZT`-Badge und die Konten-/Endsaldo-Notiz ergaenzt.
- **Testabdeckung & Restluecken (`AC-10` -> weiter `Offen`):** `pytest --cov=airdox_lab` erreichte `68 passed` bei `83%` Gesamtabdeckung (`4430` Statements, `747` verfehlt; Kernmodule `92%-100%`, CLI-/One-off-Module `0%`, Schwelle `>=90.0%` aus `requirements/acceptance_matrix.json` noch nicht erreicht).
- **Entscheidung fuer den naechsten Schritt:** `P6.2` ist nach Drive-Synchronisation und Post-Sync-QA **`Bestanden`**. `P6.1` verbleibt wegen des fehlenden gemessenen CU-Endsaldos auf `beuth62@gmail.com` ehrlich auf `Zur Prüfung` (bzw. unter explizitem Kontostand-Vorbehalt). `P7.1` bleibt `In Arbeit`: der Nutzer hat `OPT-MAIN-CORE` (`DEC-P7.1-20261202-044245Z`, `882` Generierungen auf kostenloser T4) freigegeben; vor dem ersten Modelllauf ist weiter der sichtbare Colab-Preflight von `notebooks/AIRDOX_Model_Benchmark.ipynb` (`Zellen 1-3`, kostenlose T4 unter `airdox82@gmail.com`, Drive-R/W, `bitsandbytes>=0.46.1`) erforderlich. (`colab_fp16_pilot_tab3_2026-12-02.png` belegt eine aktive kostenlose T4 auf Tab 3 fuer `AIRDOX_Qwen_FP16_Pilot.ipynb` mit `!`-Warnung an Zelle `[1]`, jedoch noch keinen `AIRDOX_Model_Benchmark.ipynb`-Preflight.)

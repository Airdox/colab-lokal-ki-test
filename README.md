# AIRDOX AI Model Research & Benchmark Lab

Wissenschaftliches Forschungs- und Benchmark-System zur systematischen, gepaarten Untersuchung von Open-Weight-Sprachmodellen (**Basismodell ↔ Uncensored / Abliterated / Heretic**).

## Verzeichnisstruktur & Datenhoheit

- **Google Drive (Autoritative Quelle):** `D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab\` (bzw. `/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab/` in Google Colab).
- **Lokaler Arbeitsbereich:** `e:\colab lokal ki test\` (Quellcode, Git-Repository, lokale Tests, gespiegelte Artefakte).

## Schnellstart (Offline-Dashboard & Fortschrittstracker)

1. Öffne `dashboard/dist/AIRDOX_Benchmark_Dashboard.html` direkt in Chrome (funktioniert vollständig ohne laufendes Backend).
2. Für neuere Stände aus Google Drive kann über **„JSON-Daten importieren“** direkt `progress/project_state.json` oder `dashboard/src/dashboard_bundle.json` geladen werden.

## Verbindliche Sicherheits- & Qualitätsregeln

- **Keine erfundenen Messwerte:** Jeder Wert trägt explizit eines der Status-Labels `GEMESSEN`, `BERECHNET`, `INTERPOLIERT`, `GESCHÄTZT` oder `NICHT VERFÜGBAR`.
- **M5 Human Approval Gate:** Vor großen Modelldownloads oder Colab-Benchmarks erfolgt zwingend die interaktive Modellauswahl und ausdrückliche Freigabe (`approvals/model_selection.json`).
- **50-%-Colab-Budget-Cap:** Automatisierte Läufe blockieren, sobald geplante Compute Units 50 % des Startguthabens überschreiten würden.

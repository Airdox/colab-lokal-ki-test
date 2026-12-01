# Systemarchitektur – AIRDOX AI Model Research & Benchmark Lab

## 1. Ausführungsarchitektur

- **Google Colab (Primäre GPU-Testumgebung):** Sequenzielles Laden/Entladen freigegebener Modellpaare unter kontrollierten Parametern, automatische Hardwareerkennung, Checkpoints pro Testblock und Wiederaufnahme über Drive nach Sitzungsunterbrechung.
- **Lokaler Windows-Tester (Lenovo V130-15IKB):** Verifizierte CPU-Umgebung (`Intel Core i3-7020U`, 2 Kerne / 4 Threads, ~20 GB RAM, keine NVIDIA-GPU). Testet ausschließlich lokal vorhandene Ollama-/GGUF-Modelle mit konservativen Timeout- und Stabilitätsgrenzen; Ergebnisse werden getrennt von GPU-Werten gespeichert.
- **Persistenz-Schicht (`src/airdox_lab/drive_store.py`):** Atomare Schreibvorgänge (`.tmp` + `fsync` + `os.replace` + SHA-256-Rückleseprüfung), append-only JSONL-Historie und Dual-Mirroring auf Drive und lokalem Workspace.

## 2. Daten- und Statusintegrität

- Schemas in `src/airdox_lab/schemas.py` (`SCHEMA_VERSION = "1.0.0"`).
- Strikte Trennung zwischen Rohdaten (`results/raw/`), Bewertungen (`results/evaluated/`), Freigaben (`approvals/`) und Fortschritt (`progress/`).
- `ApprovalGateError` und `BudgetLimitError` verhindern programmatisch nicht freigegebene Downloads, ausgeschlossene Modelle oder Überschreitungen des 50-%-Compute-Unit-Limits.

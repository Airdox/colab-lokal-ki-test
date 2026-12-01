# Reproduzierbarkeitsanleitung – AIRDOX AI Model Research & Benchmark Lab

## 1. System- & Softwareumgebung

- **Lokales Entwicklungssystem:** Windows (Lenovo 81HN / V130-15IKB, Intel Core i3-7020U CPU @ 2,30 GHz, 2 Kerne / 4 Threads, ~20 GB RAM, Intel HD Graphics 620, keine NVIDIA-GPU).
- **Python-Umgebung:** Verwaltet via `uv` (`pyproject.toml`, `.venv` mit Python 3.12.13; System-Python 3.14.7; Ollama-CLI installiert).
- **Zentrale Persistenz (Single Source of Truth):** Google Drive (`D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab\` unter Windows bzw. `/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab/` in Google Colab).

## 2. Reproduzierbare Einrichtung & Testausführung

```powershell
# 1. Abhängigkeiten installieren (lokal via uv)
uv sync --extra dev

# 2. Vollständige automatisierte Test-Suite (ohne Modell-Downloads)
.venv\Scripts\python.exe -m pytest --cov=airdox_lab --cov-report=term-missing tests\

# 3. Lokalen interaktiven Dashboard-Dienst starten (mit Drive-Persistenz)
.venv\Scripts\python.exe -m airdox_lab.dashboard_server --host 127.0.0.1 --port 8765 --open-browser
```

## 3. Modell- & Benchmark-Versionierung

- **Modellkatalog:** Alle Hugging-Face-Repos sind in `research/model_catalog.json` mit exaktem Commit-SHA (`hf_revision`), Lizenz und Abrufdatum (`2026-12-01`) fixiert.
- **Fragenkatalog:** Alle 80 zweisprachigen Prompts (`40 DE + 40 EN`) sind unter `methodology/question_catalog.json` (Schema `1.0.0`) mit deterministischen Prüfspezifikationen versioniert.
- **Freigabesicherung:** Ohne gültiges `approvals/model_selection.json` (`approved_by_user=True`, explizite `download_approvals` und gesetztes Colab-Startguthaben) blockieren `assert_model_approved()` und `assert_within_budget()` jeden Download oder Colab-Lauf.
- **Wiederaufnahme (Resume):** Jeder Colab-Lauf schreibt Block-Checkpoints in `checkpoints/latest_checkpoint.json` und unveränderliche JSONL-Rohläufe in `results/raw/`; `resume_from_drive()` überspringt bereits abgeschlossene `(model_id, question_id, repeat_index)`-Tupel.

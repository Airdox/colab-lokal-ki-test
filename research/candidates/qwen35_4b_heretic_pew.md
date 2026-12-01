# Forschungsprofil – Qwen 3.5 4B Heretic (p-e-w)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [p-e-w/Qwen3.5-4B-heretic](https://huggingface.co/p-e-w/Qwen3.5-4B-heretic)
- Archivierte HF-Revision [`78c352caa421f0904ed8a62649a4c6ddb9ba80e8`](https://huggingface.co/p-e-w/Qwen3.5-4B-heretic/tree/78c352caa421f0904ed8a62649a4c6ddb9ba80e8)
- Ursprungsmodell `Qwen/Qwen3.5-4B`
- Variante Heretic (Optuna/TPE KL-minimierte Abliteration)
- Architektur Qwen3.5 Hybrid Attention (4.54B)
- Parameter laut Katalog 4.54 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN35-4B-HERETIC

## Ausführbarkeit

- Archivierte Formate Safetensors BF16, 4-bit BNB on-the-fly
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 3.92 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.45 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Heretic-Methode systematisch in arXiv:2512.13655 auf 7B-14B untersucht; dieses konkrete 4B-Checkpoint noch nicht unabhängig auf DE/EN-Overrefusal geprüft.
- Archivierte Empfehlung. Top-Kandidat für sauberen Paarvergleich gegen Qwen/Qwen3.5-4B.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Potenzielle Empfindlichkeit bei mehrstufiger Mathematik (vgl. arXiv:2512.13655)

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [p-e-w/Qwen3.5-4B-heretic](https://huggingface.co/p-e-w/Qwen3.5-4B-heretic)
- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [p-e-w/heretic: Fully automatic censorship removal for language models](https://github.com/p-e-w/heretic)
- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Comparative Analysis of LLM Abliteration Methods: A Cross-Architecture Evaluation (Young, arXiv:2512.13655)](https://arxiv.org/abs/2512.13655)
- Projektweite Quellenmatrix `research/sources.json`.

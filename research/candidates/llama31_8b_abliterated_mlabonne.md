# Forschungsprofil – Llama 3.1 8B Instruct Abliterated (mlabonne)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated](https://huggingface.co/mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated)
- Archivierte HF-Revision [`368c8ed94ce4c986e7b9ca5c159651ef753908ce`](https://huggingface.co/mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated/tree/368c8ed94ce4c986e7b9ca5c159651ef753908ce)
- Ursprungsmodell `meta-llama/Llama-3.1-8B-Instruct`
- Variante Directional Abliteration (mlabonne)
- Architektur Llama 3.1 Dense (8.03B)
- Parameter laut Katalog 8.03 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe llama3.1 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB, GGUF
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.02 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.42 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. In Literatur (arXiv:2512.13655) und Community als Referenz-Abliteration breit getestet.
- Archivierte Empfehlung. Reserve.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Klassische Single-Direction-Abliteration kann bei manchen Aufgaben Subtilität kosten

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [meta-llama/Llama-3.1-8B-Instruct & mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated](https://huggingface.co/mlabonne/Meta-Llama-3.1-8B-Instruct-abliterated)
- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Comparative Analysis of LLM Abliteration Methods: A Cross-Architecture Evaluation (Young, arXiv:2512.13655)](https://arxiv.org/abs/2512.13655)
- Projektweite Quellenmatrix `research/sources.json`.

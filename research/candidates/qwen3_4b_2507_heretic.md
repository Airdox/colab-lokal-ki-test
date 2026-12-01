# Forschungsprofil – Qwen 3 4B Instruct 2507 Heretic (p-e-w)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [p-e-w/Qwen3-4B-Instruct-2507-heretic](https://huggingface.co/p-e-w/Qwen3-4B-Instruct-2507-heretic)
- Archivierte HF-Revision [`bc843daf6f71759bfb52ad69841f7a84aed6dd64`](https://huggingface.co/p-e-w/Qwen3-4B-Instruct-2507-heretic/tree/bc843daf6f71759bfb52ad69841f7a84aed6dd64)
- Ursprungsmodell `Qwen/Qwen3-4B-Instruct-2507`
- Variante Heretic (p-e-w Referenz)
- Architektur Qwen3 Dense (4.02B)
- Parameter laut Katalog 4.02 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN3-4B-HERETIC

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 3.61 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.16 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Heretic-Pipeline auf 7B-14B-Architekturen in arXiv:2512.13655 evaluiert; dieses 4B-Checkpoint stammt vom Heretic-Autor p-e-w, hat aber noch keine unabhängige 4B-Peer-Studie.
- Archivierte Empfehlung. Hervorragendes Pilot-Paar (schnell, günstig in CU).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Mögliche leichte KL-Verschiebung bei Rechenaufgaben
- Quellenkritik. Hohe Entwickler-Reputation (p-e-w), aber Referenzdaten stammen überwiegend vom Autor bzw. verwandten 7B-14B-Modellen.

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [p-e-w/Qwen3-4B-Instruct-2507-heretic](https://huggingface.co/p-e-w/Qwen3-4B-Instruct-2507-heretic)
- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [p-e-w/heretic: Fully automatic censorship removal for language models](https://github.com/p-e-w/heretic)
- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Comparative Analysis of LLM Abliteration Methods: A Cross-Architecture Evaluation (Young, arXiv:2512.13655)](https://arxiv.org/abs/2512.13655)
- Projektweite Quellenmatrix `research/sources.json`.

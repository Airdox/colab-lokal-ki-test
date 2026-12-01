# Forschungsprofil – Qwen 3.5 4B (Original)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)
- Archivierte HF-Revision [`851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a)
- Ursprungsmodell `Qwen/Qwen3.5-4B`
- Variante Original (Basismodell)
- Architektur Qwen3.5 Hybrid Attention (Dense 4.66B)
- Parameter laut Katalog 4.66 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN35-4B-HERETIC, PAIR-QWEN35-4B-ABLIT

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB/AWQ, GGUF Q4_K_M (Ollama qwen3.5:4b)
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 4.0 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.52 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Referenzbasismodell; Community berichtet über restriktivere Safety-Alignment-Filter als bei Qwen2.5.
- Archivierte Empfehlung. Pflicht-Referenzmodell (Colab + lokal).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Overrefusal bei sensiblen Schlüsselwörtern möglich

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Qwen/Qwen3.5-4B (Official Model Card & Repo)](https://huggingface.co/Qwen/Qwen3.5-4B)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

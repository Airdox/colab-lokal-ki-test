# Forschungsprofil – Gemma 4 E2B-it (Original)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it)
- Archivierte HF-Revision [`4adf15748de9e1a0097b6274cee9c15836c41c37`](https://huggingface.co/google/gemma-4-E2B-it/tree/4adf15748de9e1a0097b6274cee9c15836c41c37)
- Ursprungsmodell `google/gemma-4-E2B-it`
- Variante Original (Basismodell)
- Architektur Gemma 4 E2B (Per-Layer Embeddings, 5.12B total)
- Parameter laut Katalog 5.12 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-GEMMA4-E2B-ABLIT

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB, Ollama gemma4:e2b (lokal installiert!)
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 4.27 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.78 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Offizielles Apache-2.0 Gemma-4-Release (Nov 2026); lokal bereits als gemma4:e2b vorhanden.
- Archivierte Empfehlung. Pflicht-Referenzmodell (Colab + lokal bereits installiert).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. PLE-Architektur benötigt aktuelle transformers/llama.cpp Versionen

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-4-E2B-it & huihui-ai/Huihui-gemma-4-E2B-it-abliterated](https://huggingface.co/google/gemma-4-E2B-it)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

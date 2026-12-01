# Forschungsprofil – Gemma 4 E4B-it (Original)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it)
- Archivierte HF-Revision [`4ecc2ba63bcac23ba4a767fc87025b1450f84c9c`](https://huggingface.co/google/gemma-4-E4B-it/tree/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c)
- Ursprungsmodell `google/gemma-4-E4B-it`
- Variante Original (Basismodell)
- Architektur Gemma 4 E4B (8.00B total)
- Parameter laut Katalog 8.0 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-GEMMA4-E4B-HERETIC

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.0 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.4 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Offizielles Apache-2.0 Gemma-4-Release (Nov 2026).
- Archivierte Empfehlung. Starkes Colab-T4-Referenzmodell.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Benötigt aktuelle transformers-Version für Gemma-4-Architektur

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-4-E4B-it, huihui-ai/Huihui-gemma-4-E4B-it-abliterated & llmfan46 Heretic](https://huggingface.co/google/gemma-4-E4B-it)
- Projektweite Quellenmatrix `research/sources.json`.

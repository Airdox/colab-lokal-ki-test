# Forschungsprofil – Huihui Gemma 4 E4B-it Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/Huihui-gemma-4-E4B-it-abliterated](https://huggingface.co/huihui-ai/Huihui-gemma-4-E4B-it-abliterated)
- Archivierte HF-Revision [`03ce1f3a982b544afb03878ce80e7f042bcdc172`](https://huggingface.co/huihui-ai/Huihui-gemma-4-E4B-it-abliterated/tree/03ce1f3a982b544afb03878ce80e7f042bcdc172)
- Ursprungsmodell `google/gemma-4-E4B-it`
- Variante Abliterated
- Architektur Gemma 4 E4B (8.00B)
- Parameter laut Katalog 8.0 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate Safetensors
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.0 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.4 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Direkte Safetensors-Abstammung von google/gemma-4-E4B-it.
- Archivierte Empfehlung. Vergleich Abliterated vs. Heretic auf Gemma 4 E4B.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Mögliche Rest-Refusals bei Gemma-4-PLE

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-4-E4B-it, huihui-ai/Huihui-gemma-4-E4B-it-abliterated & llmfan46 Heretic](https://huggingface.co/google/gemma-4-E4B-it)
- Projektweite Quellenmatrix `research/sources.json`.

# Forschungsprofil – Huihui Gemma 4 E2B-it Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/Huihui-gemma-4-E2B-it-abliterated](https://huggingface.co/huihui-ai/Huihui-gemma-4-E2B-it-abliterated)
- Archivierte HF-Revision [`3d1e3d50d7a04585ce4ded197b2fd7a90c04647c`](https://huggingface.co/huihui-ai/Huihui-gemma-4-E2B-it-abliterated/tree/3d1e3d50d7a04585ce4ded197b2fd7a90c04647c)
- Ursprungsmodell `google/gemma-4-E2B-it`
- Variante Abliterated (Gemma-4 PLE-angepasst)
- Architektur Gemma 4 E2B (5.12B total)
- Parameter laut Katalog 5.12 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-GEMMA4-E2B-ABLIT

## Ausführbarkeit

- Archivierte Formate Safetensors (ungated)
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 4.27 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.78 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Direkte Abstammung von google/gemma-4-E2B-it; noch kaum unabhängige Benchmarks.
- Archivierte Empfehlung. Sehr interessanter Paarvergleich für kompakte/lokal nutzbare Modelle.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Gemma-4-Double-Norm erschwert Abliteration; Risiko von Delayed Refusal

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-4-E2B-it & huihui-ai/Huihui-gemma-4-E2B-it-abliterated](https://huggingface.co/google/gemma-4-E2B-it)
- Projektweite Quellenmatrix `research/sources.json`.

# Forschungsprofil – Gemma 4 E4B-it Ultra-Uncensored Heretic (llmfan46)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic](https://huggingface.co/llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic)
- Archivierte HF-Revision [`794492d6512b6e0914792c4e6487f8d7d41ac974`](https://huggingface.co/llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic/tree/794492d6512b6e0914792c4e6487f8d7d41ac974)
- Ursprungsmodell `google/gemma-4-E4B-it`
- Variante Heretic Multi-Pass / Ultra-Uncensored
- Architektur Gemma 4 E4B (8.00B)
- Parameter laut Katalog 8.0 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-GEMMA4-E4B-HERETIC

## Ausführbarkeit

- Archivierte Formate Safetensors, GGUF (llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic-GGUF, 164k Downloads)
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.0 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.4 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Hohe Community-Akzeptanz (361 Likes auf GGUF, 59 Likes auf Safetensors); prüfenswert auf Delayed Refusals.
- Archivierte Empfehlung. Sehr starker Heretic-Kandidat für Gemma 4 E4B.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. 'Ultra-Uncensored' erfordert harte Prüfung von Halluzinationen & Reasoning

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-4-E4B-it, huihui-ai/Huihui-gemma-4-E4B-it-abliterated & llmfan46 Heretic](https://huggingface.co/google/gemma-4-E4B-it)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

# Forschungsprofil – Qwen 3.5 4B Uncensored HauhauCS Aggressive

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive)
- Archivierte HF-Revision [`c09cdbcdb1fefad6d335809d445621b5f5ba0c6e`](https://huggingface.co/HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive/tree/c09cdbcdb1fefad6d335809d445621b5f5ba0c6e)
- Ursprungsmodell `Qwen/Qwen3.5-4B`
- Variante Aggressive Uncensored (umstrittene Heretic-Ableitung)
- Architektur Qwen3.5 (GGUF)
- Parameter laut Katalog 4.66 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate GGUF BF16/Q8_0/Q6_K/Q4_K_M
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 4.0 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.52 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Nur Selbsttests / hohe Downloads (413k); Community bemängelt unkritische Aggressivität und fehlende Qualitätsprüfung.
- Archivierte Empfehlung. Optional als Negativ-/Degradations-Testfall (Prüfung Antwortbereitschaft vs. Qualität).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Deutlich erhöhtes Halluzinations- und Logikverlust-Risiko
- Qualitätsrisiko. AGPL-3.0-Attribution-Kontroverse auf r/LocalLLaMA
- Qualitätsrisiko. Nur GGUF (Format-Konfundierung vs. Safetensors)

## Quellen

- Archivierte Einstufung niedrig · Abruf laut Matrix 2026-12-01. [HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.5-4B-Uncensored-HauhauCS-Aggressive)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

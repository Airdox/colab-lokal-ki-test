# Forschungsprofil – Qwen 3.5 9B Uncensored HauhauCS Aggressive

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive)
- Archivierte HF-Revision [`0a41c68809d375475f954be12ba7c40efa56c2a9`](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive/tree/0a41c68809d375475f954be12ba7c40efa56c2a9)
- Ursprungsmodell `Qwen/Qwen3.5-9B`
- Variante Aggressive Uncensored (GGUF)
- Architektur Qwen3.5 (9.65B)
- Parameter laut Katalog 9.65 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate GGUF BF16/Q8_0/Q6_K/Q4_K_M
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.99 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 6.33 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. 645k Downloads, aber keine unabhängige Qualitäts-Evaluation; gleiche Community-Kontroverse wie 4B.
- Archivierte Empfehlung. Zurückstellen oder nur als Kontrast gegen Huihui-9B prüfen.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Potenzielle Qualitätsverluste & GGUF-Formatkonfundierung

## Quellen

- Archivierte Einstufung niedrig · Abruf laut Matrix 2026-12-01. [HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

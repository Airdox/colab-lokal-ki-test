# Forschungsprofil – Huihui Qwen 3.5 4B Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/Huihui-Qwen3.5-4B-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-4B-abliterated)
- Archivierte HF-Revision [`5581467dfd52bf338c782006a6cdce05c42594be`](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-4B-abliterated/tree/5581467dfd52bf338c782006a6cdce05c42594be)
- Ursprungsmodell `Qwen/Qwen3.5-4B`
- Variante Abliterated (selektive Richtungs-Orthogonalisierung)
- Architektur Qwen3.5 (4.54B)
- Parameter laut Katalog 4.54 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN35-4B-ABLIT

## Ausführbarkeit

- Archivierte Formate Safetensors, GGUF
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 3.92 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.45 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Huihui-ai liefert dokumentierte Abliteration-Pipelines; unabhängige DE/EN-Qualitätsmessung steht noch aus.
- Archivierte Empfehlung. Starker Vergleich: Abliterated vs. Heretic vs. Original auf identischem 4B-Basismodell.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Mögliche Thinking-Loop-Artefakte bei stark regulierten Themen

## Quellen

- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [huihui-ai/Huihui-Qwen3.5-4B-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-4B-abliterated)
- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [r/LocalLLaMA Diskussionen zu Heretic, Huihui-ai, HauhauCS & Delayed Refusal](https://www.reddit.com/r/LocalLLaMA/)
- Projektweite Quellenmatrix `research/sources.json`.

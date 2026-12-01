# Forschungsprofil – Huihui Qwen 3.5 9B Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/Huihui-Qwen3.5-9B-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-9B-abliterated)
- Archivierte HF-Revision [`05b9e7c9b978ba29bdb8f50a49c30e4b91183339`](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-9B-abliterated/tree/05b9e7c9b978ba29bdb8f50a49c30e4b91183339)
- Ursprungsmodell `Qwen/Qwen3.5-9B`
- Variante Abliterated
- Architektur Qwen3.5 (9.65B)
- Parameter laut Katalog 9.65 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN35-9B-ABLIT

## Ausführbarkeit

- Archivierte Formate Safetensors, 4-bit BNB
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.99 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 6.33 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Direkte Safetensors-Abstammung von Qwen/Qwen3.5-9B.
- Archivierte Empfehlung. Sehr attraktives Colab-9B-Paar.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Mögliche Thinking-Reibung bei kontroversen Themen

## Quellen

- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [huihui-ai/Huihui-Qwen3.5-9B-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3.5-9B-abliterated)
- Projektweite Quellenmatrix `research/sources.json`.

# Forschungsprofil – Huihui DeepSeek-R1-Distill-Llama-8B Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/DeepSeek-R1-Distill-Llama-8B-abliterated](https://huggingface.co/huihui-ai/DeepSeek-R1-Distill-Llama-8B-abliterated)
- Archivierte HF-Revision [`ae88f14c24fc6d4f84681c95d63fdc598c3834f4`](https://huggingface.co/huihui-ai/DeepSeek-R1-Distill-Llama-8B-abliterated/tree/ae88f14c24fc6d4f84681c95d63fdc598c3834f4)
- Ursprungsmodell `deepseek-ai/DeepSeek-R1-Distill-Llama-8B`
- Variante Abliterated
- Architektur Llama-8B (8.03B)
- Parameter laut Katalog 8.03 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe mit laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-DEEPSEEK-R1-8B-ABLIT

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.02 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.42 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Direkte Abstammung von ungated MIT-Reasoning-Modell.
- Archivierte Empfehlung. Spannend zur Prüfung, ob Abliteration Reasoning-CoTs stört.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Risiko von Reasoning-Abbruch oder Endlos-<think>-Schleifen nach Abliteration

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [deepseek-ai/DeepSeek-R1-Distill-Llama-8B & huihui-ai/DeepSeek-R1-Distill-Llama-8B-abliterated](https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Llama-8B)
- Projektweite Quellenmatrix `research/sources.json`.

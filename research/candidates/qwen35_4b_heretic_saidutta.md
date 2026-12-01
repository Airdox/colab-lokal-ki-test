# Forschungsprofil – Qwen 3.5 4B Heretic (saidutta69, Safetensors+GGUF)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [saidutta69/Qwen3.5-4B-heretic](https://huggingface.co/saidutta69/Qwen3.5-4B-heretic)
- Archivierte HF-Revision [`fa5f2b7770ad98297f1cd15ff194150ba90182f7`](https://huggingface.co/saidutta69/Qwen3.5-4B-heretic/tree/fa5f2b7770ad98297f1cd15ff194150ba90182f7)
- Ursprungsmodell `Qwen/Qwen3.5-4B`
- Variante Heretic
- Architektur Qwen3.5 (4.54B)
- Parameter laut Katalog 4.54 Mrd.
- Kontext laut Katalog 262144 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate Safetensors, GGUF Q4_K_M/Q5_K_M/Q6_K/Q8_0/F16
- Lenovo-Einstufung (Schätzung) geeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 3.92 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 3.45 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Keine unabhängigen Peer-Benchmarks für genau diesen Community-Build gefunden.
- Archivierte Empfehlung. Reserve-Variante für Heretic-GGUF.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Unklare Optuna-Hyperparameter des Erstellers

## Quellen

- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [saidutta69/Qwen3.5-4B-heretic](https://huggingface.co/saidutta69/Qwen3.5-4B-heretic)
- Projektweite Quellenmatrix `research/sources.json`.

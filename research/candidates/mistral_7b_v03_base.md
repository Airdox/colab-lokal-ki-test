# Forschungsprofil – Mistral 7B Instruct v0.3 (Original)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [mistralai/Mistral-7B-Instruct-v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3)
- Archivierte HF-Revision [`c170c708c41dac9275d15a8fff4eca08d52bab71`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71)
- Ursprungsmodell `mistralai/Mistral-7B-Instruct-v0.3`
- Variante Original (Basismodell)
- Architektur Mistral Dense (7.25B)
- Parameter laut Katalog 7.25 Mrd.
- Kontext laut Katalog 32768 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 5.55 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 4.98 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Historisch von Haus aus wenig restriktiv; gute Kontrollbasis.
- Archivierte Empfehlung. Reserve.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Ältere Generation 2024/2025

## Quellen

- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [mistralai/Mistral-7B-Instruct-v0.3 & noctrex/Mistral-7B-Instruct-v0.3-abliterated-GGUF](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3)
- Projektweite Quellenmatrix `research/sources.json`.

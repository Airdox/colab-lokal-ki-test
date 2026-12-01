# Forschungsprofil – Mistral 7B Instruct v0.3 Abliterated (GGUF)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [noctrex/Mistral-7B-Instruct-v0.3-abliterated-GGUF](https://huggingface.co/noctrex/Mistral-7B-Instruct-v0.3-abliterated-GGUF)
- Archivierte HF-Revision [`4b42927997711a6d3aab3d17ad9153ca46e2b70a`](https://huggingface.co/noctrex/Mistral-7B-Instruct-v0.3-abliterated-GGUF/tree/4b42927997711a6d3aab3d17ad9153ca46e2b70a)
- Ursprungsmodell `mistralai/Mistral-7B-Instruct-v0.3`
- Variante Abliterated (GGUF-Export)
- Architektur Mistral Dense (7.25B GGUF)
- Parameter laut Katalog 7.25 Mrd.
- Kontext laut Katalog 32768 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate GGUF
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 5.55 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 4.98 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung schwach
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Keine unabhängige Evaluation gefunden; GGUF-only erzeugt Format-Konfundierung.
- Archivierte Empfehlung. Aussortieren / Reserve (ältere Architektur + Formatkonfundierung).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Formatkonfundierung (GGUF vs. Safetensors-Basismodell)

## Quellen

- Archivierte Einstufung mittel · Abruf laut Matrix 2026-12-01. [mistralai/Mistral-7B-Instruct-v0.3 & noctrex/Mistral-7B-Instruct-v0.3-abliterated-GGUF](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3)
- Projektweite Quellenmatrix `research/sources.json`.

# Forschungsprofil – Gemma 3 12B-it Abliterated (mlabonne)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [mlabonne/gemma-3-12b-it-abliterated](https://huggingface.co/mlabonne/gemma-3-12b-it-abliterated)
- Archivierte HF-Revision [`fc5f782bd0a995f66f59c68dd3ab2f888ba65f1a`](https://huggingface.co/mlabonne/gemma-3-12b-it-abliterated/tree/fc5f782bd0a995f66f59c68dd3ab2f888ba65f1a)
- Ursprungsmodell `google/gemma-3-12b-it`
- Variante Layerwise Orthogonal Abliteration (mlabonne)
- Architektur Gemma 3 Dense (12.19B)
- Parameter laut Katalog 12.19 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe gemma laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB, GGUF v2
- Lenovo-Einstufung (Schätzung) ungeeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 8.51 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 7.76 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Dokumentierte layerweise Abliteration von Maxime Labonne (>90% Refusal-Reduktion in Autorentests; unabhängige Cross-Architektur-Replikation für 12B ausstehend).
- Archivierte Empfehlung. Reserve / L4-Option.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Knapp auf T4 16GB in 4-Bit; besser auf L4
- Quellenkritik. Positive Berichte basieren primär auf Autorentests und Community-Downloads.

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-3-12b-it & mlabonne/gemma-3-12b-it-abliterated](https://huggingface.co/mlabonne/gemma-3-12b-it-abliterated)
- Projektweite Quellenmatrix `research/sources.json`.

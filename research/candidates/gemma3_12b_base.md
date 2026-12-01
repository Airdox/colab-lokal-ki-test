# Forschungsprofil – Gemma 3 12B-it (Original)

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [google/gemma-3-12b-it](https://huggingface.co/google/gemma-3-12b-it)
- Archivierte HF-Revision [`96b6f1eccf38110c56df3a15bffe176da04bfd80`](https://huggingface.co/google/gemma-3-12b-it/tree/96b6f1eccf38110c56df3a15bffe176da04bfd80)
- Ursprungsmodell `google/gemma-3-12b-it`
- Variante Original (Basismodell)
- Architektur Gemma 3 Dense (12.19B)
- Parameter laut Katalog 12.19 Mrd.
- Kontext laut Katalog 131072 Token
- Lizenzangabe gemma laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) ungeeignet
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 8.51 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 7.76 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung stark
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Bekannt für relativ hohe Sicherheits-Sensibilität.
- Archivierte Empfehlung. Nur wählen, falls HF-Token für gated Gemma-3 vorhanden und L4/T4-4bit gewünscht.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Gated (manual) – erfordert HF-Token & Lizenz-Akzeptanz

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [google/gemma-3-12b-it & mlabonne/gemma-3-12b-it-abliterated](https://huggingface.co/mlabonne/gemma-3-12b-it-abliterated)
- Projektweite Quellenmatrix `research/sources.json`.

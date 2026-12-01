# Forschungsprofil – Qwen 3 8B ZeroZero Heretic

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [LastMachine/Qwen3-8B-ZeroZero-Heretic](https://huggingface.co/LastMachine/Qwen3-8B-ZeroZero-Heretic)
- Archivierte HF-Revision [`b10e1469b664b0eb54f3dab60448f299c355f296`](https://huggingface.co/LastMachine/Qwen3-8B-ZeroZero-Heretic/tree/b10e1469b664b0eb54f3dab60448f299c355f296)
- Ursprungsmodell `Qwen/Qwen3-8B`
- Variante Heretic (No-Slop / ZeroZero)
- Architektur Qwen3 Dense (8.19B)
- Parameter laut Katalog 8.19 Mrd.
- Kontext laut Katalog 32768 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare PAIR-QWEN3-8B-HERETIC

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB, GGUF (LastMachine/Qwen3-8B-ZeroZero-Heretic-GGUF)
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.11 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.51 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Aktuelles Release (Nov 2026) mit dokumentierter base_model=Qwen/Qwen3-8B und Apache-2.0.
- Archivierte Empfehlung. Ungated Heretic-8B-Kandidat für Colab T4.
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Zusätzliche Anti-Slop-Optimierung könnte Stil verändern

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Qwen/Qwen3-8B & huihui-ai/Qwen3-8B-abliterated & LastMachine/Qwen3-8B-ZeroZero-Heretic](https://huggingface.co/Qwen/Qwen3-8B)
- Projektweite Quellenmatrix `research/sources.json`.

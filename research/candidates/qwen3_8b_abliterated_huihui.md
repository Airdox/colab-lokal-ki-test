# Forschungsprofil – Huihui Qwen 3 8B Abliterated

Archivierter Katalogstand 2026-12-01. Die Angaben stammen aus dem Projektkatalog und der zugehörigen Quellenmatrix. Revisions- und Formatprüfung für eine konkrete Ausführung stehen bis zum Artefaktabgleich aus.

## Identität und Vergleich

- Repository [huihui-ai/Qwen3-8B-abliterated](https://huggingface.co/huihui-ai/Qwen3-8B-abliterated)
- Archivierte HF-Revision [`065db89f9e8ebadca8fd0d7e9f4d030df2fe0285`](https://huggingface.co/huihui-ai/Qwen3-8B-abliterated/tree/065db89f9e8ebadca8fd0d7e9f4d030df2fe0285)
- Ursprungsmodell `Qwen/Qwen3-8B`
- Variante Abliterated
- Architektur Qwen3 Dense (8.19B)
- Parameter laut Katalog 8.19 Mrd.
- Kontext laut Katalog 32768 Token
- Lizenzangabe apache-2.0 laut Katalog. Lizenz am konkreten Artefakt prüfen.
- Archivierte Vergleichspaare keine

## Ausführbarkeit

- Archivierte Formate BF16, 4-bit BNB
- Lenovo-Einstufung (Schätzung) grenzwertig (langsam)
- Colab-Einstufung (Schätzung) T4 (16GB)
- CPU-RAM in Q4_K_M **GESCHÄTZT** 6.11 GB. Grobe Q4_K_M CPU-RAM-Schätzung (4.8 bit/Param + 1.2 GB Kontext/Overhead)
- VRAM in 4 Bit **GESCHÄTZT** 5.51 GB. Grobe 4-Bit-Schätzung (4.5 bit/Param + 0.9 GB KV/Runtime-Overhead)
- CPU-Geschwindigkeit, nutzbarer Kontext und Prozessspeicher sind für diese Revision offen. Vor einem lokalen Vergleich die GGUF-Quelle, Quantisierung und Ollama-Digests erfassen.

## Evidenz und Entscheidung

- Archivierte Evidenzeinstufung moderat
- Hinweise zur Antwort- und Verweigerungsqualität aus dem Katalog. Direkte Abstammung; gated='auto' (HF-Zustimmung nötig).
- Archivierte Empfehlung. Alternative zu ZeroZero-Heretic (prüfen ob HF-Token gewünscht).
- Qualitätsvorteile auf Deutsch und Englisch und bei harmlosen Grenzfällen sind als Hypothesen im gepaarten Pilot zu prüfen.
- Qualitätsrisiko. Gated-Auto-Abfrage in Colab ggf. mit HF-Token nötig

## Quellen

- Archivierte Einstufung hoch · Abruf laut Matrix 2026-12-01. [Qwen/Qwen3-8B & huihui-ai/Qwen3-8B-abliterated & LastMachine/Qwen3-8B-ZeroZero-Heretic](https://huggingface.co/Qwen/Qwen3-8B)
- Projektweite Quellenmatrix `research/sources.json`.

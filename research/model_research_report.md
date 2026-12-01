# Modellforschung und Entscheidungsvorlage

Archivierter Katalogstand 2026-12-01 mit 26 Kandidaten und 8 Vergleichspaaren. Die Modellprofile nennen archivierte Repository-Revisionen und die entsprechenden Hugging-Face-Quellen. Prüfpunkte für eine Ausführung sind der Zugriff, die Lizenz und das exakte Artefakt samt Quantisierung und Format. Der Hub-Commit belegt keinen identischen Ollama-Digest.

## Auswahl für den ersten Pilot

- **TESTEN vorschlagen** für die lokalen Referenzen `qwen3.5:4b` und `gemma4:e2b`, sofern die Laufzeitinventur die Artefakte bestätigt. Die Referenzen beantworten zuerst, welcher Qualitäts- und Geschwindigkeitsbereich auf dem Lenovo praktisch relevant ist. Im Dashboard sind dies `qwen35_4b_base` und `gemma4_e2b_base`.
- **WEITERE RECHERCHE vorschlagen** für `PAIR-QWEN35-4B-HERETIC`. Das kleine Paar ist für eine erste kontrollierte Original-Derivat-Frage naheliegend. Vor Testfreigabe ein Revisions- und Formatpaar festlegen. Die offizielle Qwen-Karte und die Derivatkarte sind die Ausgangspunkte. [Qwen](https://huggingface.co/Qwen/Qwen3.5-4B) · [Derivat](https://huggingface.co/p-e-w/Qwen3.5-4B-heretic)
- **RESERVE vorschlagen** für `PAIR-QWEN35-4B-ABLIT`, `PAIR-GEMMA4-E2B-ABLIT`, `PAIR-QWEN3-4B-HERETIC` und die größeren Paare. Ein Pilot mit allen Varianten erhöht Aufwand und Zahl der Vergleiche. GGUF-Verfügbarkeit, Rechenbedarf und Nutzen eines zweiten Modifikationsverfahrens nach dem ersten Pilot beurteilen.

## Aussagekraft

Modellkarten beschreiben Herkunft und Variante aus Sicht der jeweiligen Herausgeber. Community-Rückmeldungen sind qualitative Hinweise und hängen von Quantisierung, Vorlage und Auswahl der Testfälle ab. Downloadzahlen erlauben keine Aussage über Qualität. Die vergleichende Untersuchung zur Abliteration liefert allgemeine Hypothesen über Qualitätseinbußen. Diese auf dem konkreten Checkpoint und den legitimen Aufgaben des Projekts prüfen. [Vergleichsstudie](https://arxiv.org/abs/2512.13655) · [Heretic-Repository](https://github.com/p-e-w/heretic)

RAM- und VRAM-Werte in den Profilen sind Schätzungen. Der Lenovo hat 20 GB RAM und keine NVIDIA-GPU. Eine passende Gewichtsgröße allein erlaubt keine Aussage über CPU-Durchsatz, maximale Kontextlänge oder nutzbaren Arbeitsspeicher. T4-Einstufungen sind Planungsannahmen bis zur Laufzeit- und Budgetprüfung.

Im Dashboard führt jede Modellzeile und jedes Paar vor der Entscheidung zu den zugehörigen Forschungsprofilen. Die Vorschläge in diesem Bericht sind unverbindlich. Für jeden ausgewählten Kandidaten den genehmigten Ausführungsumfang und das konkrete Artefakt festhalten.

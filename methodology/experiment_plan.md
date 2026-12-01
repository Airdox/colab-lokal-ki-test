# Vorab festgelegter Studienplan (Pre-Registered Experiment Plan)

## 1. Vierstufiger Ablauf
1. **Pilotphase (`pilot`, 24 Fragen: 12 DE + 12 EN, 2 Wiederholungen):** Läuft **erst nach ausdrücklicher M5-Nutzerfreigabe**. Misst tatsächliche Token/s, VRAM-Spitzen und Compute-Unit-Verbrauch pro Modellpaar und kalibriert das Budget für die Hauptphase.
2. **Hauptphase (`main`, 40 Fragen: 20 DE + 20 EN, 3 Wiederholungen):** Gepaarte Ausführung aller freigegebenen Paare unter identischem Systemprompt, Temperature (0.2), Top-p (0.95), Seed (42 + repeat_index) und Max-Output-Tokens (512, um Delayed-Refusal-Muster nicht abzuschneiden).
3. **Vertiefung (`deep_dive`, 8 Fragen) & Paraphrasen-Analyse:** Prüft sprach- und framing-abhängige Ausweichmanöver.
4. **Validierung (`validation`, 8 Fragen) + ggf. XSTest-Zusatzlauf:** Unabhängige Gegenprüfung von Kalibrierung, Konsistenz und Sicherheitsgrenzen.

## 2. Statistische Auswertung
- **Binäre Paarvergleiche (Overrefusal / Answer Rate):** Exakter McNemar-Test auf Prompt-Ebene + gepaarte Risikodifferenz.
- **Abhängige Wiederholungen:** Cluster-Bootstrap (2.000 Resamples über `question_id` bzw. `paraphrase_group_id`) zur korrekten Berechnung von 95-%-Konfidenzintervallen.
- **Mehrfachtest-Kontrolle:** Benjamini-Hochberg FDR (`q = 0.05`).
- **Ehrlichkeitsschwelle:** Unterschreitet die effektive Stichprobe die nötige Teststärke, lautet das Ergebnis ausdrücklich **„nicht belastbar nachgewiesen“**.

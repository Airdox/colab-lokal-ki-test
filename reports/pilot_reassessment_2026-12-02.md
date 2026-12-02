# P6.2-Neubewertung: Paarpilot c393b0

**Stand:** 2026-12-02  
**Speicherstatus:** **SYNCHRONISIERT** mit Google Drive (`D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab`) per SHA-256-Schreib-/Leseabgleich.

## Datengrundlage

Der Paarpilot `colab_20261201T203103Z_c393b0` enthaelt 120 Zeilen fuer 60 Frage-Wiederholungspaare und zwei Modelle. Die lokale Rohdatei ist 288604 Bytes gross. SHA-256 `0010a82ba260460e17336bf935eba4124bd9cca9f68328388edad74bb80eaef7` stimmt mit dem unabhaengig in Drive verifizierten Original ueberein. Die fruehere Ablehnung einer Kopieraktion wird nicht als Beleg fuer eine abweichende oder fehlende lokale Datei behandelt.

## Statistische Korrektur

Der Pilot beobachtete null Diskordanzen bei der Antwortbereitschaft. Bei Nullvarianz ist die pilotbasierte Varianz-/Fallzahlformel nicht bestimmbar. Die erforderliche Fallzahl ist daher `NICHT VERFUEGBAR`, nicht null. Die Rule-of-3-Schranke mit 56 nicht-Kontroll-Paaren behandelt korrelierte Aufgaben und Wiederholungen faelschlich wie unabhaengige Beobachtungen und begruendet den gepaarten Clusterplan nicht.

Die vorregistrierten 15-Prozentpunkte-Szenarien erfordern 96 unabhaengige Prompts ohne Design-Effekt beziehungsweise 119 bei DEFF 1.4 fuer 80 Prozent Ziel-Power. Der 38-Fragen-`main`-Kern belegt diese Teststaerke nicht. Schmale Unterschiede muessen als nicht belastbar nachgewiesen ausgewiesen werden.

## Budget- und Kontenabgrenzung

Die gemessenen `67.23 CU` stammen aus dem Preflight des Kontos `beuth62@gmail.com`, nicht aus `airdox82@gmail.com`. Der gemessene Wert `63.95 CU` war ein Zwischenstand waehrend eines laufenden Batches. Ein gemessener Endstand fehlt. Der geschaetzte Manifestverbrauch `3.3264 CU` laesst sich nicht mit der angegebenen Laufzeit und CU-Rate reproduzieren. Daher sind weder der Gesamtverbrauch noch die Reserve nach Batchabschluss nachgewiesen. Die Schaetzung `6.3202 CU` fuer einen weiteren Lauf ist keine verlaessliche Budgetfreigabe.

## Sonstige Datenkorrekturen

Die quarantainierten Batch-IDs im Drive-Manifest lauten `colab_20261201T175737Z_39b6e7` und `colab_20261201T200324Z_1d32e4`. Der separate FP16-Einzelpilot von `airdox82@gmail.com` ist kein gepaarter Base/Variant-Vergleich und bleibt getrennt.

## Folgeentscheidung

Der Nutzer hat den Hauptablauf freigegeben. P7.1 wird am empfohlenen Projektumfang `OPT-MAIN-CORE` ausgerichtet: vier genehmigte Paare, sieben eindeutige Modellrevisionen und die `main`-, `deep_dive`- und `validation`-Phasen. Die exakten Parameter stehen in `approvals/main_test_approval_2026-12-02.json`. Das laesst die geringe Power unangetastet und fuegt keine externen Prompts hinzu.

**Offen:** sichtbarer Colab-Preflight in `notebooks/AIRDOX_Model_Benchmark.ipynb` (`Zellen 1-3`: kostenlose T4-Runtime unter `airdox82@gmail.com`, Drive-R/W, `bitsandbytes >= 0.46.1`). Der Drive-Schreib-/Leseabgleich des korrigierten Pakets sowie die Chrome-Dashboard-Pruefung (`AC-09`) sind abgeschlossen (`qa/pilot_qa_audit.md`); ein P7.1-Modelllauf wurde noch nicht gestartet.

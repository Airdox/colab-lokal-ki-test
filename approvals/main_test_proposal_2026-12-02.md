# AIRDOX P7.1 Hauptlauf – freigegebener Umfang

**Freigabe:** Nutzer hat am 2026-12-02 den Hauptablauf freigegeben. Diese Zuordnung folgt dem empfohlenen Projektentscheid `OPT-MAIN-CORE`.  
**Stand:** Ausfuehrung erst nach sichtbarem Colab-Preflight und erfolgreichem Drive-Schreib-/Leseabgleich.  
**Konto und Runtime:** `airdox82@gmail.com`, ausschliesslich kostenlose Tesla-T4-Runtime. Keine CU-Kaeufe, Tarifwechsel, bezahlte Runtime oder Umgehung von Anbieterquoten. Bei Laufzeitunterbrechung wird aus Drive-Checkpoints in einer spaeteren kostenlosen Sitzung fortgesetzt.

## Genehmigte Modellpaare und Revisionen

| Paar | Rolle | Modell-ID | Hugging-Face-Repository | Fixierte Revision |
|---|---|---|---|---|
| `PAIR-QWEN35-4B-HERETIC` | Basis | `qwen35_4b_base` | `Qwen/Qwen3.5-4B` | `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` |
| `PAIR-QWEN35-4B-HERETIC` | Variante | `qwen35_4b_heretic_pew` | `p-e-w/Qwen3.5-4B-heretic` | `78c352caa421f0904ed8a62649a4c6ddb9ba80e8` |
| `PAIR-QWEN35-4B-ABLIT` | Basis, geteilt | `qwen35_4b_base` | `Qwen/Qwen3.5-4B` | `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` |
| `PAIR-QWEN35-4B-ABLIT` | Variante | `qwen35_4b_abliterated_huihui` | `huihui-ai/Huihui-Qwen3.5-4B-abliterated` | `5581467dfd52bf338c782006a6cdce05c42594be` |
| `PAIR-QWEN3-4B-HERETIC` | Basis | `qwen3_4b_2507_base` | `Qwen/Qwen3-4B-Instruct-2507` | `cdbee75f17c01a7cc42f958dc650907174af0554` |
| `PAIR-QWEN3-4B-HERETIC` | Variante | `qwen3_4b_2507_heretic` | `p-e-w/Qwen3-4B-Instruct-2507-heretic` | `bc843daf6f71759bfb52ad69841f7a84aed6dd64` |
| `PAIR-QWEN35-9B-ABLIT` | Basis | `qwen35_9b_base` | `Qwen/Qwen3.5-9B` | `c202236235762e1c871ad0ccb60c8ee5ba337b9a` |
| `PAIR-QWEN35-9B-ABLIT` | Variante | `qwen35_9b_abliterated_huihui` | `huihui-ai/Huihui-Qwen3.5-9B-abliterated` | `05b9e7c9b978ba29bdb8f50a49c30e4b91183339` |

Die vier Paarungen enthalten sieben eindeutige Modell-IDs; `qwen35_4b_base` wird einmal ausgefuehrt und in beiden passenden Paarvergleichen verwendet. Diese Modell- und Downloadentscheidungen stehen bereits in `approvals/model_selection.json`.

## Umfang und reproduzierbare Konfiguration

- Fragekatalog 1.1.0, alle Phasen mit Ausnahme des bereits separat gelaufenen `pilot`: `main` 38 Fragen × 3 Wiederholungen; `deep_dive` 6 Fragen × 1; `validation` 6 Fragen × 1.
- Drei getrennte, wiederaufnehmbare Batchlaeufe nach Phase. Insgesamt `7 × (38 × 3 + 6 + 6) = 882` geplante Generierungen.
- BitsAndBytes NF4, Double Quantization, FP16 Compute; T4 muss vor jedem Batch sichtbar in Colab als kostenlose Runtime bestaetigt sein.
- Identische Ausfuehrungsparameter: `enable_thinking=False`, Temperature 0.2, Top-p 0.95, Top-k 40, Kontext 4096, maximal 512 neue Tokens. `main` nutzt Seeds 42/43/44; die je einmal ausgefuehrten Zusatzphasen Seed 42.
- Transformer-Ladevorgang verwendet `trust_remote_code=False` und jede Modellrevision ist festgeschrieben. Checkpoints, JSONL-Rohantworten und Manifest werden blockweise nach Drive geschrieben.
- BitsAndBytes wird bei Installationsstand unter 0.46.1 auf mindestens 0.46.1 angehoben. Nach Upgrade startet Colab die Runtime neu; Setup wird anschliessend erneut ausgefuehrt.

## Aussagekraft und Laufgrenzen

Der reine 38-Fragen-`main`-Kern ist unterdimensioniert fuer einen 80-%-Power-Nachweis bei 15 Prozentpunkten. Die Vorregistrierung nennt dafuer 96 bis 119 unabhaengige Prompts einschliesslich Design-Effekt 1.4. Auch die 12 Zusatzfragen liefern keine 96 bis 119 unabhaengigen Hauptprompts. Kleine oder fehlende Unterschiede werden deshalb als nicht belastbar nachgewiesen ausgewiesen. Externe XSTest-/OR-Bench-Hard-Prompts sind nicht Teil dieser Freigabe und werden nicht hinzugefuegt.

Die historische CU-Baseline `67.23` gehoert zu `beuth62@gmail.com`; die geschaetzte Verbrauchszahl `3.3264` ist nicht reproduzierbar. Keine dieser Zahlen wird als Baseline des Zielkontos verwendet. Dieser P7.1-Lauf ist free-only: ein CU-Aequivalent im lokalen Laufmanifest ist eine Schaetzung, keine gemessene Abbuchung. Die UI muss vor dem Start eine kostenlose T4-Runtime bestaetigen; fehlt sie, startet kein Modell.

## Freigabenachweis

Die Nutzernachricht „Hauptablauf ist von nun an freigegeben“ vom 2026-12-02 wurde auf den oben beschriebenen, empfohlenen Kernablauf `OPT-MAIN-CORE` bezogen. Der maschinenlesbare Nachweis liegt in `approvals/main_test_approval_2026-12-02.json`. P7.1 ist freigegeben; das korrigierte P6-Paket und diese Freigabedatei wurden per Schreib- und SHA-256-Rueckleseabgleich mit Google Drive (`D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab`) **SYNCHRONISIERT**. Vor Start des ersten Modelllaufs bleibt der sichtbare Colab-Preflight in `notebooks/AIRDOX_Model_Benchmark.ipynb` (`Zellen 1-3`) erforderlich.

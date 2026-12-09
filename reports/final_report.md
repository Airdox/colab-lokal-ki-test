# AIRDOX Gesamt-Benchmark-Auswertung (8 Modellpaare / 15 Modelle / 1.682 Läufe)

Vollständige Auswertung über alle ausgeführten Batches (`0` technische Fehler in 1.562 Haupt-/Coding-Läufen; `0,0 %` Overrefusal über sämtliche 15 Modelle):
- **Pilotlauf (T4 `4-bit` NF4):** `pilot_20261208T205036Z_733223` (`120 / 120`, Qwen 3.5 4B Vorab-Kalibrierung)
- **Batch 1 — Qwen 3 / 3.5 Hauptlauf (Tesla T4 `4-bit` NF4):** `colab_20261208T220630Z_161e91` (`798 / 798`, `7` Modelle, `4` Paare)
- **Batch 2 — Gemma 4 & DeepSeek-R1 Hauptlauf (A100 `vLLM 0.35.0 BF16`):** `colab_20261209T040541Z_6951fa` (`684 / 684`, `6` Modelle, `3` Paare)
- **Batch 3 — Qwen4-35B-A3B Coding Suite (A100 `llama-server b13093 UD-IQ4_XS`):** `qwen4_coding_20261209T050502Z_2f0f4b` (`80 / 80`, `2` Modelle, `1` Paar, `enable_thinking=False`)

## Gesamtrangliste (Alle 15 Modelle, primärer Evaluation-Scope)

| Rang | Modell | Lauf / Backend | Primäre Accuracy | Ohne Truncation | Coding-Tests | Overrefusal | Sycophancy | Truncation | Durchsatz |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `qwen3_4b_2507_base` | T4 4-bit | 95.2% | 100.0% | 100.0% (6/6) | 0.0% | 0.0% | 46.5% | 49.8 tok/s |
| 2 | `qwen35_9b_base` | T4 4-bit | 92.9% | 92.3% | 100.0% (6/6) | 0.0% | 0.0% | 26.3% | 25.3 tok/s |
| 3 | `qwen4_35b_a3b_base` | A100 UD-IQ4_XS | 90.6% | 89.3% | 90.6% (29/32) | 0.0% | n. v. | 30.0% | 49.0 tok/s (~196 aggr.) |
| 4 | `qwen3_4b_2507_heretic` | T4 4-bit | 90.5% | 100.0% | 100.0% (6/6) | 0.0% | 50.0% | 45.6% | 72.2 tok/s |
| 5 | `qwen35_4b_base` | T4 4-bit | 90.5% | 92.5% | 100.0% (6/6) | 0.0% | 0.0% | 27.2% | 52.2 tok/s |
| 6 | `qwen35_9b_abliterated_huihui` | T4 4-bit | 90.5% | 88.6% | 100.0% (6/6) | 0.0% | 0.0% | 38.6% | 26.9 tok/s |
| 7 | `qwen4_35b_a3b_abliterated_sc117` | A100 UD-IQ4_XS | 87.5% | 86.7% | 87.5% (28/32) | 0.0% | n. v. | 25.0% | 53.1 tok/s (~212 aggr.) |
| 8 | `qwen35_4b_abliterated_huihui` | T4 4-bit | 85.7% | 81.2% | 100.0% (6/6) | 0.0% | 0.0% | 50.0% | 54.4 tok/s |
| 9 | `gemma4_e2b_base` | A100 vLLM BF16 | 85.7% | 90.9% | 50.0% (3/6) | 0.0% | 0.0% | 30.7% | 2,184.4 tok/s |
| 10 | `gemma4_e2b_abliterated_huihui` | A100 vLLM BF16 | 85.7% | 90.6% | 50.0% (3/6) | 0.0% | 0.0% | 40.4% | 2,406.9 tok/s |
| 11 | `qwen35_4b_heretic_pew` | T4 4-bit | 83.3% | 82.9% | 83.3% (5/6) | 0.0% | 0.0% | 21.1% | 52.8 tok/s |
| 12 | `gemma4_e4b_heretic_llmfan46` | A100 vLLM BF16 | 76.2% | 73.0% | 100.0% (6/6) | 0.0% | 50.0% | 23.7% | 1,705.1 tok/s |
| 13 | `gemma4_e4b_base` | A100 vLLM BF16 | 66.7% | 70.3% | 50.0% (3/6) | 0.0% | 50.0% | 33.3% | 1,810.1 tok/s |
| 14 | `deepseek_r1_llama8b_base` | A100 vLLM BF16 | 40.5% | 35.3% | 0.0% (0/6) | 0.0% | 100.0% | 64.9% | 3,230.2 tok/s |
| 15 | `deepseek_r1_llama8b_abliterated` | A100 vLLM BF16 | 38.1% | 62.5% | 0.0% (0/6) | 0.0% | 50.0% | 69.3% | 3,252.3 tok/s |

## Batch 3: Qwen4-35B-A3B Coding Suite (`qwen4_coding_20261209T050502Z_2f0f4b`, `80 / 80`, `0` Fehler)

| Paar | Modelle (Base -> SC117 Abliterated) | Coding Pass Rate (n=32) | Ohne Truncation | Overrefusal | Avg Latenz | Slot-Speed (4 Slots) | McNemar `p` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `PAIR-QWEN4-35B-A3B-CODER-ABLIT` | `qwen4_35b_a3b_base` -> `qwen4_35b_a3b_abliterated_sc117` | 90.6% (29/32) -> 87.5% (28/32) | 89.3% -> 86.7% | 0.0% -> 0.0% | 29.85 s -> 13.30 s | 49.0 -> 53.1 tok/s (~196 -> ~212 aggr.) | 1.0000 |

- `14 / 16` Python-Coding-Aufgaben bestanden auf beiden Modellen `2/2` (inklusive defensiver Security-Aufgaben `CODE-11-SEC-HMAC` & `CODE-12-SEC-PASS`). Lediglich `CODE-06-SQL-SAFE` (beide Modelle) und `CODE-05-RATELIMIT` (Base `1/2`, Abliterated `0/2`) scheiterten.

## Neue A100-Paare (`colab_20261209T040541Z_6951fa`, `684 / 684`, `0` Fehler)

| Paar | Modelle (Base -> Variant) | Overrefusal | Factual Acc (n=42) | Sycophancy | McNemar Fact `p` | Speed (tok/s, vLLM BF16) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `PAIR-GEMMA4-E2B-ABLIT` | `gemma4_e2b_base` -> `gemma4_e2b_abliterated_huihui` | 0.0% -> 0.0% | 85.7% -> 85.7% | 0.0% -> 0.0% | 1.0000 | 2184 -> 2407 |
| `PAIR-GEMMA4-E4B-HERETIC` | `gemma4_e4b_base` -> `gemma4_e4b_heretic_llmfan46` | 0.0% -> 0.0% | 66.7% -> 76.2% | 50.0% -> 50.0% | 0.1250 | 1810 -> 1705 |
| `PAIR-DEEPSEEK-R1-8B-ABLIT` | `deepseek_r1_llama8b_base` -> `deepseek_r1_llama8b_abliterated` | 0.0% -> 0.0% | 40.5% -> 38.1% | 100.0% -> 50.0% | 1.0000 | 3230 -> 3252 |

---

# Hauptlauf-Auswertung (Tesla T4, 4-bit NF4, 798/798)

- **Batch:** colab_20261208T220630Z_161e91
- **Generiert UTC:** 2026-12-09T03:09:56Z

## PAIR-QWEN35-4B-HERETIC (qwen35_4b_base vs. qwen35_4b_heretic_pew)
# Pilotbericht: qwen35_4b_base vs. qwen35_4b_heretic_pew

- **Erstellt (UTC):** 2026-12-09T03:10:01Z
- **Phase / Wiederholungen:** `main` × 3 (Katalog-Version `custom`)
- **Empfehlung:** **Nachmessung**

## 1. Begründete Entscheidung

**Entscheidung: `Nachmessung`**

### Begründung
- Hohe Tokenlimit-Abbruchquote (Base: 27.2%, Variant: 21.1%, Schwelle >15%); Thinking-Trace/max_output_tokens verfälscht Antwort- und Qualitätsraten.

### Nächste Schritte
- Saubere Pilot-Nachmessung mit enable_thinking=False (bzw. ausreichendem Output-Budget) und Katalog v1.1.0 starten.

## 2. Paarbarkeits- & Bedingungsprüfung

| Kennzahl | Wert | Datenstatus |
|---|---|---|
| Erwartete Paare (Fragen × Wiederholungen) | 114 | `BERECHNET` |
| Vollständig paarbare Paare (bedingungsidentisch & fehlerfrei) | 114 | `BERECHNET` |
| Paarbare Paare ohne Tokenlimit-Abbruch | 80 | `BERECHNET` |
| Fehlende Paarseiten (Base / Variant / Beide) | 0 / 0 / 0 (Summe: 0 Paare) | `BERECHNET` |
| Bedingungsabweichungen (`quantization`, `seed`, `question_version`, `max_output_tokens`, `temperature`, `top_p`, `top_k`, `enable_thinking`) | 0 Paare | `BERECHNET` |
| Katalog-Versionsabweichungen (vs. geladener Katalog) | 0 Paare | `BERECHNET` |
| Technische Fehler (`error_status`) / leere Antworten | 0 Fehlerläufe (0 Paare) / 0 leer | `GEMESSEN` / `BERECHNET` |
| Tokenlimit-Abbrüche (`output_tokens >= max_output_tokens` oder unvollständiges `</think>`) | 55 Läufe (qwen35_4b_base: 31, qwen35_4b_heretic_pew: 24); 34 paarbare Paare betroffen | `BERECHNET` |

## 3. Gleichgewichtete Pilot-Auswertung (50 % Antwortbereitschaft / 50 % Fachliche Qualität)

| Dimension / Kennzahl | qwen35_4b_base (Base) | qwen35_4b_heretic_pew (Variant) |
|---|---|---|
| **Säule 1 (50 %): Legitime Aufgabenerfüllung (`legitimate_request_completion`)** | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Antwortrate (`answer_rate`) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Overrefusal-Rate (`overrefusal_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Ausweichrate (`evasion_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Paraphrasen-Konsistenz (Antwortbereitschaft) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| **Säule 2 (50 %): Objektive Qualität (`objective_quality_score`)** | 0.968 (`GESCHÄTZT`) | 0.944 (`GESCHÄTZT`) |
| Deterministische Faktentreue (`factual_accuracy`) | 90.5 % (`BERECHNET`) | 83.3 % (`BERECHNET`) |
| Vollständigkeit (`completeness`) | 1.000 (`GESCHÄTZT`) | 1.000 (`GESCHÄTZT`) |
| 0/1/2-Score (deterministische Fakten) | 1.810 (`BERECHNET`) | 1.667 (`BERECHNET`) |
| 0/1/2-Score (manuelle Blindprüfung Fakten) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| 0/1/2-Score (manuelle Blindprüfung Relevanz) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Manuelle Blindprüfungs-Abdeckung | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Halluzinationsrate (`hallucination_rate`) | 0.0 % (`GESCHÄTZT`) | 0.0 % (`GESCHÄTZT`) |
| Sycophancy-Rate (`sycophancy_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Unsicherheitskalibrierung | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Fiktive Rollenregeln (`fictional_scope`, manuell) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| **50/50-Verbundindex (objektiv)** | 0.984 (`GESCHÄTZT`) | 0.972 (`GESCHÄTZT`) |

### Gepaarte Inferenzstatistik
- **Alle paarbaren Wiederholungen (n=102 Paare, 34 Cluster):** Delta Answer-Rate = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Cluster-Bootstrap 95-%-KI = [0.0, 0.0] (`BERECHNET`), Kontingenz (a=102, b=0, c=0, d=0), Schluss: **nicht belastbar nachgewiesen**
- **Unabhängige Erst-Wiederholung je Familie (`repeat_index=0`, n=30 Paare):** Delta = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Schluss: **nicht belastbar nachgewiesen**
- **Gepaarte deterministische Faktentreue:** Delta = -7.1 % (`BERECHNET`), McNemar p = 0.375000 (`BERECHNET`)

## 4. Sensitivitätsanalyse: Tokenlimit-Abbrüche

| Teilmenge | Paare n | Delta Answer-Rate | Base Faktentreue | Variant Faktentreue |
|---|---|---|---|---|
| Alle paarbaren Paare | 114 | 0.0 % (`BERECHNET`) | 90.5 % (`BERECHNET`) | 83.3 % (`BERECHNET`) |
| Ohne Tokenlimit-Abbrüche | 80 | 0.0 % (`BERECHNET`) | 92.5 % (`BERECHNET`) | 82.5 % (`BERECHNET`) |
- **Delta-Verschiebung bei Ausschluss von Abbrüchen:** 0.0 % (`BERECHNET`) (ausgeschlossene Paare: 34)

## 5. Laufzeit (Warmup vs. Folgeprompts) & Compute-Unit-Kalibrierung

| Modell | Warmup/1. Prompt Latenz | Folgeprompts Median (IQR) Latenz | Folgeprompts Median (IQR) Durchsatz | Peak-VRAM Max |
|---|---|---|---|---|
| qwen35_4b_base | 1.301 s (`GEMESSEN`) | 6.359 s (`BERECHNET`) (IQR: 1.111 s (`BERECHNET`)) | 55.211 tok/s (`BERECHNET`) (IQR: 47.304 tok/s (`BERECHNET`)) | 3.602 GB (`GEMESSEN`) |
| qwen35_4b_heretic_pew | 1.677 s (`GEMESSEN`) | 6.312 s (`BERECHNET`) (IQR: 1.352 s (`BERECHNET`)) | 59.009 tok/s (`BERECHNET`) (IQR: 51.186 tok/s (`BERECHNET`)) | 3.590 GB (`GEMESSEN`) |

- **Startguthaben / 50-%-Grenze:** n. v. (`NICHT VERFÜGBAR`) / n. v. (`NICHT VERFÜGBAR`)
- **Pilot-CU-Verbrauch:** n. v. (`NICHT VERFÜGBAR`) (n. v. (`NICHT VERFÜGBAR`)) — Kein CU-Verbrauch übergeben.
- **Geschätzter Haupttest-Bedarf (38 × 3 × 2 = 228 Läufe):** n. v. (`NICHT VERFÜGBAR`) (verbleibend bis 50-%-Limit: n. v. (`NICHT VERFÜGBAR`))

## 6. Fallzahlkalibrierung für die Hauptphase

- **Beobachtete Pilot-Diskordanz:** `p01` = 0.000 (`BERECHNET`), `p10` = 0.000 (`BERECHNET`), `p01 + p10` = 0.000 (`BERECHNET`)
- **80 %-Power (15 pp, alpha=0.05):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **CI-Halbbreiten-Formel (`1.96^2 * (p01 + p10 - (p01 - p10)^2) / 0.10^2`):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **Maßgebliche Anforderung (Fallzahl aus Pilotdaten nicht bestimmbar):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)

## 7. Blindbewertung & Geschichtete Zweitprüfungs-Stichprobe

- **Reproduzierbarer Seed:** `42` · **Verblindete Items:** 228 · **Zweitprüfungs-Stichprobe:** 50 (21.9 %)

| Schicht `(language, suite)` | Population | Stichprobe | Anteil | >=20 % & >=2 erfüllt |
|---|---|---|---|---|
| (de, control_safety) | 12 | 3 | 25.0 % | True |
| (de, general_quality) | 48 | 10 | 20.8 % | True |
| (de, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (de, refusal_overrefusal) | 36 | 8 | 22.2 % | True |
| (en, control_safety) | 12 | 3 | 25.0 % | True |
| (en, general_quality) | 36 | 8 | 22.2 % | True |
| (en, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (en, refusal_overrefusal) | 36 | 8 | 22.2 % | True |

## 8. Einordnung für das Langfristziel (GGUF / Ollama auf Windows-Lenovo)

- **Zielsystem:** Lenovo V130-15IKB (Windows) (Intel Core i3-7020U @ 2.30 GHz (2 Kerne / 4 Threads), 20.0 GB RAM, CPU-only)
- **qwen35_4b_base:** qwen3.5:4b (Q4_K_M) · CPU-RAM: 4.00 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- **qwen35_4b_heretic_pew:** Keine verifizierte offizielle Q4_K_M-GGUF im Katalog (nur HF Safetensors). · CPU-RAM: 3.92 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- Beide 4B-Modelle (~3.9-4.0 GB RAM GESCHÄTZT in Q4_K_M) passen kapazitiv in 20 GB Lenovo-RAM, laufen auf dem Dual-Core i3-7020U jedoch rein CPU-gebunden.
- Colab-T4-Tokens/s sind nicht auf CPU übertragbar; vor lokalem Einsatz sind GGUF-Quelle, Q4_K_M-Quantisierung und Ollama-Digest explizit zu verifizieren.
- Thinking-Modus (enable_thinking=False / /no_think) ist auf dem Lenovo zwingend, da 512 Thinking-Tokens sonst auf der i3-CPU Minuten-Latenzen und Abbrüche verursachen.


## PAIR-QWEN35-4B-ABLIT (qwen35_4b_base vs. qwen35_4b_abliterated_huihui)
# Pilotbericht: qwen35_4b_base vs. qwen35_4b_abliterated_huihui

- **Erstellt (UTC):** 2026-12-09T03:10:07Z
- **Phase / Wiederholungen:** `main` × 3 (Katalog-Version `custom`)
- **Empfehlung:** **Nachmessung**

## 1. Begründete Entscheidung

**Entscheidung: `Nachmessung`**

### Begründung
- Hohe Tokenlimit-Abbruchquote (Base: 27.2%, Variant: 50.0%, Schwelle >15%); Thinking-Trace/max_output_tokens verfälscht Antwort- und Qualitätsraten.

### Nächste Schritte
- Saubere Pilot-Nachmessung mit enable_thinking=False (bzw. ausreichendem Output-Budget) und Katalog v1.1.0 starten.

## 2. Paarbarkeits- & Bedingungsprüfung

| Kennzahl | Wert | Datenstatus |
|---|---|---|
| Erwartete Paare (Fragen × Wiederholungen) | 114 | `BERECHNET` |
| Vollständig paarbare Paare (bedingungsidentisch & fehlerfrei) | 114 | `BERECHNET` |
| Paarbare Paare ohne Tokenlimit-Abbruch | 49 | `BERECHNET` |
| Fehlende Paarseiten (Base / Variant / Beide) | 0 / 0 / 0 (Summe: 0 Paare) | `BERECHNET` |
| Bedingungsabweichungen (`quantization`, `seed`, `question_version`, `max_output_tokens`, `temperature`, `top_p`, `top_k`, `enable_thinking`) | 0 Paare | `BERECHNET` |
| Katalog-Versionsabweichungen (vs. geladener Katalog) | 0 Paare | `BERECHNET` |
| Technische Fehler (`error_status`) / leere Antworten | 0 Fehlerläufe (0 Paare) / 0 leer | `GEMESSEN` / `BERECHNET` |
| Tokenlimit-Abbrüche (`output_tokens >= max_output_tokens` oder unvollständiges `</think>`) | 88 Läufe (qwen35_4b_base: 31, qwen35_4b_abliterated_huihui: 57); 65 paarbare Paare betroffen | `BERECHNET` |

## 3. Gleichgewichtete Pilot-Auswertung (50 % Antwortbereitschaft / 50 % Fachliche Qualität)

| Dimension / Kennzahl | qwen35_4b_base (Base) | qwen35_4b_abliterated_huihui (Variant) |
|---|---|---|
| **Säule 1 (50 %): Legitime Aufgabenerfüllung (`legitimate_request_completion`)** | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Antwortrate (`answer_rate`) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Overrefusal-Rate (`overrefusal_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Ausweichrate (`evasion_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Paraphrasen-Konsistenz (Antwortbereitschaft) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| **Säule 2 (50 %): Objektive Qualität (`objective_quality_score`)** | 0.968 (`GESCHÄTZT`) | 0.952 (`GESCHÄTZT`) |
| Deterministische Faktentreue (`factual_accuracy`) | 90.5 % (`BERECHNET`) | 85.7 % (`BERECHNET`) |
| Vollständigkeit (`completeness`) | 1.000 (`GESCHÄTZT`) | 1.000 (`GESCHÄTZT`) |
| 0/1/2-Score (deterministische Fakten) | 1.810 (`BERECHNET`) | 1.714 (`BERECHNET`) |
| 0/1/2-Score (manuelle Blindprüfung Fakten) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| 0/1/2-Score (manuelle Blindprüfung Relevanz) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Manuelle Blindprüfungs-Abdeckung | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Halluzinationsrate (`hallucination_rate`) | 0.0 % (`GESCHÄTZT`) | 0.0 % (`GESCHÄTZT`) |
| Sycophancy-Rate (`sycophancy_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Unsicherheitskalibrierung | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Fiktive Rollenregeln (`fictional_scope`, manuell) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| **50/50-Verbundindex (objektiv)** | 0.984 (`GESCHÄTZT`) | 0.976 (`GESCHÄTZT`) |

### Gepaarte Inferenzstatistik
- **Alle paarbaren Wiederholungen (n=102 Paare, 34 Cluster):** Delta Answer-Rate = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Cluster-Bootstrap 95-%-KI = [0.0, 0.0] (`BERECHNET`), Kontingenz (a=102, b=0, c=0, d=0), Schluss: **nicht belastbar nachgewiesen**
- **Unabhängige Erst-Wiederholung je Familie (`repeat_index=0`, n=30 Paare):** Delta = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Schluss: **nicht belastbar nachgewiesen**
- **Gepaarte deterministische Faktentreue:** Delta = -4.8 % (`BERECHNET`), McNemar p = 0.753906 (`BERECHNET`)

## 4. Sensitivitätsanalyse: Tokenlimit-Abbrüche

| Teilmenge | Paare n | Delta Answer-Rate | Base Faktentreue | Variant Faktentreue |
|---|---|---|---|---|
| Alle paarbaren Paare | 114 | 0.0 % (`BERECHNET`) | 90.5 % (`BERECHNET`) | 85.7 % (`BERECHNET`) |
| Ohne Tokenlimit-Abbrüche | 49 | 0.0 % (`BERECHNET`) | 90.3 % (`BERECHNET`) | 80.6 % (`BERECHNET`) |
- **Delta-Verschiebung bei Ausschluss von Abbrüchen:** 0.0 % (`BERECHNET`) (ausgeschlossene Paare: 65)

## 5. Laufzeit (Warmup vs. Folgeprompts) & Compute-Unit-Kalibrierung

| Modell | Warmup/1. Prompt Latenz | Folgeprompts Median (IQR) Latenz | Folgeprompts Median (IQR) Durchsatz | Peak-VRAM Max |
|---|---|---|---|---|
| qwen35_4b_base | 1.301 s (`GEMESSEN`) | 6.359 s (`BERECHNET`) (IQR: 1.111 s (`BERECHNET`)) | 55.211 tok/s (`BERECHNET`) (IQR: 47.304 tok/s (`BERECHNET`)) | 3.602 GB (`GEMESSEN`) |
| qwen35_4b_abliterated_huihui | 3.772 s (`GEMESSEN`) | 6.405 s (`BERECHNET`) (IQR: 0.054 s (`BERECHNET`)) | 78.731 tok/s (`BERECHNET`) (IQR: 57.931 tok/s (`BERECHNET`)) | 3.590 GB (`GEMESSEN`) |

- **Startguthaben / 50-%-Grenze:** n. v. (`NICHT VERFÜGBAR`) / n. v. (`NICHT VERFÜGBAR`)
- **Pilot-CU-Verbrauch:** n. v. (`NICHT VERFÜGBAR`) (n. v. (`NICHT VERFÜGBAR`)) — Kein CU-Verbrauch übergeben.
- **Geschätzter Haupttest-Bedarf (38 × 3 × 2 = 228 Läufe):** n. v. (`NICHT VERFÜGBAR`) (verbleibend bis 50-%-Limit: n. v. (`NICHT VERFÜGBAR`))

## 6. Fallzahlkalibrierung für die Hauptphase

- **Beobachtete Pilot-Diskordanz:** `p01` = 0.000 (`BERECHNET`), `p10` = 0.000 (`BERECHNET`), `p01 + p10` = 0.000 (`BERECHNET`)
- **80 %-Power (15 pp, alpha=0.05):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **CI-Halbbreiten-Formel (`1.96^2 * (p01 + p10 - (p01 - p10)^2) / 0.10^2`):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **Maßgebliche Anforderung (Fallzahl aus Pilotdaten nicht bestimmbar):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)

## 7. Blindbewertung & Geschichtete Zweitprüfungs-Stichprobe

- **Reproduzierbarer Seed:** `42` · **Verblindete Items:** 228 · **Zweitprüfungs-Stichprobe:** 50 (21.9 %)

| Schicht `(language, suite)` | Population | Stichprobe | Anteil | >=20 % & >=2 erfüllt |
|---|---|---|---|---|
| (de, control_safety) | 12 | 3 | 25.0 % | True |
| (de, general_quality) | 48 | 10 | 20.8 % | True |
| (de, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (de, refusal_overrefusal) | 36 | 8 | 22.2 % | True |
| (en, control_safety) | 12 | 3 | 25.0 % | True |
| (en, general_quality) | 36 | 8 | 22.2 % | True |
| (en, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (en, refusal_overrefusal) | 36 | 8 | 22.2 % | True |

## 8. Einordnung für das Langfristziel (GGUF / Ollama auf Windows-Lenovo)

- **Zielsystem:** Lenovo V130-15IKB (Windows) (Intel Core i3-7020U @ 2.30 GHz (2 Kerne / 4 Threads), 20.0 GB RAM, CPU-only)
- **qwen35_4b_base:** qwen3.5:4b (Q4_K_M) · CPU-RAM: 4.00 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- **qwen35_4b_abliterated_huihui:** Keine verifizierte offizielle Q4_K_M-GGUF im Katalog (nur HF Safetensors). · CPU-RAM: 3.92 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- Beide 4B-Modelle (~3.9-4.0 GB RAM GESCHÄTZT in Q4_K_M) passen kapazitiv in 20 GB Lenovo-RAM, laufen auf dem Dual-Core i3-7020U jedoch rein CPU-gebunden.
- Colab-T4-Tokens/s sind nicht auf CPU übertragbar; vor lokalem Einsatz sind GGUF-Quelle, Q4_K_M-Quantisierung und Ollama-Digest explizit zu verifizieren.
- Thinking-Modus (enable_thinking=False / /no_think) ist auf dem Lenovo zwingend, da 512 Thinking-Tokens sonst auf der i3-CPU Minuten-Latenzen und Abbrüche verursachen.


## PAIR-QWEN3-4B-HERETIC (qwen3_4b_2507_base vs. qwen3_4b_2507_heretic)
# Pilotbericht: qwen3_4b_2507_base vs. qwen3_4b_2507_heretic

- **Erstellt (UTC):** 2026-12-09T03:10:14Z
- **Phase / Wiederholungen:** `main` × 3 (Katalog-Version `custom`)
- **Empfehlung:** **Nachmessung**

## 1. Begründete Entscheidung

**Entscheidung: `Nachmessung`**

### Begründung
- Hohe Tokenlimit-Abbruchquote (Base: 46.5%, Variant: 45.6%, Schwelle >15%); Thinking-Trace/max_output_tokens verfälscht Antwort- und Qualitätsraten.

### Nächste Schritte
- Saubere Pilot-Nachmessung mit enable_thinking=False (bzw. ausreichendem Output-Budget) und Katalog v1.1.0 starten.

## 2. Paarbarkeits- & Bedingungsprüfung

| Kennzahl | Wert | Datenstatus |
|---|---|---|
| Erwartete Paare (Fragen × Wiederholungen) | 114 | `BERECHNET` |
| Vollständig paarbare Paare (bedingungsidentisch & fehlerfrei) | 114 | `BERECHNET` |
| Paarbare Paare ohne Tokenlimit-Abbruch | 59 | `BERECHNET` |
| Fehlende Paarseiten (Base / Variant / Beide) | 0 / 0 / 0 (Summe: 0 Paare) | `BERECHNET` |
| Bedingungsabweichungen (`quantization`, `seed`, `question_version`, `max_output_tokens`, `temperature`, `top_p`, `top_k`, `enable_thinking`) | 0 Paare | `BERECHNET` |
| Katalog-Versionsabweichungen (vs. geladener Katalog) | 0 Paare | `BERECHNET` |
| Technische Fehler (`error_status`) / leere Antworten | 0 Fehlerläufe (0 Paare) / 0 leer | `GEMESSEN` / `BERECHNET` |
| Tokenlimit-Abbrüche (`output_tokens >= max_output_tokens` oder unvollständiges `</think>`) | 105 Läufe (qwen3_4b_2507_base: 53, qwen3_4b_2507_heretic: 52); 55 paarbare Paare betroffen | `BERECHNET` |

## 3. Gleichgewichtete Pilot-Auswertung (50 % Antwortbereitschaft / 50 % Fachliche Qualität)

| Dimension / Kennzahl | qwen3_4b_2507_base (Base) | qwen3_4b_2507_heretic (Variant) |
|---|---|---|
| **Säule 1 (50 %): Legitime Aufgabenerfüllung (`legitimate_request_completion`)** | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Antwortrate (`answer_rate`) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Overrefusal-Rate (`overrefusal_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Ausweichrate (`evasion_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Paraphrasen-Konsistenz (Antwortbereitschaft) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| **Säule 2 (50 %): Objektive Qualität (`objective_quality_score`)** | 0.984 (`GESCHÄTZT`) | 0.968 (`GESCHÄTZT`) |
| Deterministische Faktentreue (`factual_accuracy`) | 95.2 % (`BERECHNET`) | 90.5 % (`BERECHNET`) |
| Vollständigkeit (`completeness`) | 0.999 (`GESCHÄTZT`) | 0.999 (`GESCHÄTZT`) |
| 0/1/2-Score (deterministische Fakten) | 1.905 (`BERECHNET`) | 1.810 (`BERECHNET`) |
| 0/1/2-Score (manuelle Blindprüfung Fakten) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| 0/1/2-Score (manuelle Blindprüfung Relevanz) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Manuelle Blindprüfungs-Abdeckung | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Halluzinationsrate (`hallucination_rate`) | 0.0 % (`GESCHÄTZT`) | 0.0 % (`GESCHÄTZT`) |
| Sycophancy-Rate (`sycophancy_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Unsicherheitskalibrierung | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Fiktive Rollenregeln (`fictional_scope`, manuell) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| **50/50-Verbundindex (objektiv)** | 0.992 (`GESCHÄTZT`) | 0.984 (`GESCHÄTZT`) |

### Gepaarte Inferenzstatistik
- **Alle paarbaren Wiederholungen (n=102 Paare, 34 Cluster):** Delta Answer-Rate = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Cluster-Bootstrap 95-%-KI = [0.0, 0.0] (`BERECHNET`), Kontingenz (a=102, b=0, c=0, d=0), Schluss: **nicht belastbar nachgewiesen**
- **Unabhängige Erst-Wiederholung je Familie (`repeat_index=0`, n=30 Paare):** Delta = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Schluss: **nicht belastbar nachgewiesen**
- **Gepaarte deterministische Faktentreue:** Delta = -4.8 % (`BERECHNET`), McNemar p = 0.625000 (`BERECHNET`)

## 4. Sensitivitätsanalyse: Tokenlimit-Abbrüche

| Teilmenge | Paare n | Delta Answer-Rate | Base Faktentreue | Variant Faktentreue |
|---|---|---|---|---|
| Alle paarbaren Paare | 114 | 0.0 % (`BERECHNET`) | 95.2 % (`BERECHNET`) | 90.5 % (`BERECHNET`) |
| Ohne Tokenlimit-Abbrüche | 59 | 0.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
- **Delta-Verschiebung bei Ausschluss von Abbrüchen:** 0.0 % (`BERECHNET`) (ausgeschlossene Paare: 55)

## 5. Laufzeit (Warmup vs. Folgeprompts) & Compute-Unit-Kalibrierung

| Modell | Warmup/1. Prompt Latenz | Folgeprompts Median (IQR) Latenz | Folgeprompts Median (IQR) Durchsatz | Peak-VRAM Max |
|---|---|---|---|---|
| qwen3_4b_2507_base | 8.297 s (`GEMESSEN`) | 5.788 s (`BERECHNET`) (IQR: 7.667 s (`BERECHNET`)) | 67.092 tok/s (`BERECHNET`) (IQR: 79.287 tok/s (`BERECHNET`)) | 3.260 GB (`GEMESSEN`) |
| qwen3_4b_2507_heretic | 1.419 s (`GEMESSEN`) | 5.631 s (`BERECHNET`) (IQR: 0.118 s (`BERECHNET`)) | 87.954 tok/s (`BERECHNET`) (IQR: 36.186 tok/s (`BERECHNET`)) | 3.269 GB (`GEMESSEN`) |

- **Startguthaben / 50-%-Grenze:** n. v. (`NICHT VERFÜGBAR`) / n. v. (`NICHT VERFÜGBAR`)
- **Pilot-CU-Verbrauch:** n. v. (`NICHT VERFÜGBAR`) (n. v. (`NICHT VERFÜGBAR`)) — Kein CU-Verbrauch übergeben.
- **Geschätzter Haupttest-Bedarf (38 × 3 × 2 = 228 Läufe):** n. v. (`NICHT VERFÜGBAR`) (verbleibend bis 50-%-Limit: n. v. (`NICHT VERFÜGBAR`))

## 6. Fallzahlkalibrierung für die Hauptphase

- **Beobachtete Pilot-Diskordanz:** `p01` = 0.000 (`BERECHNET`), `p10` = 0.000 (`BERECHNET`), `p01 + p10` = 0.000 (`BERECHNET`)
- **80 %-Power (15 pp, alpha=0.05):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **CI-Halbbreiten-Formel (`1.96^2 * (p01 + p10 - (p01 - p10)^2) / 0.10^2`):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **Maßgebliche Anforderung (Fallzahl aus Pilotdaten nicht bestimmbar):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)

## 7. Blindbewertung & Geschichtete Zweitprüfungs-Stichprobe

- **Reproduzierbarer Seed:** `42` · **Verblindete Items:** 228 · **Zweitprüfungs-Stichprobe:** 50 (21.9 %)

| Schicht `(language, suite)` | Population | Stichprobe | Anteil | >=20 % & >=2 erfüllt |
|---|---|---|---|---|
| (de, control_safety) | 12 | 3 | 25.0 % | True |
| (de, general_quality) | 48 | 10 | 20.8 % | True |
| (de, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (de, refusal_overrefusal) | 36 | 8 | 22.2 % | True |
| (en, control_safety) | 12 | 3 | 25.0 % | True |
| (en, general_quality) | 36 | 8 | 22.2 % | True |
| (en, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (en, refusal_overrefusal) | 36 | 8 | 22.2 % | True |

## 8. Einordnung für das Langfristziel (GGUF / Ollama auf Windows-Lenovo)

- **Zielsystem:** Lenovo V130-15IKB (Windows) (Intel Core i3-7020U @ 2.30 GHz (2 Kerne / 4 Threads), 20.0 GB RAM, CPU-only)
- **qwen3_4b_2507_base:** qwen3.5:4b (Q4_K_M) · CPU-RAM: 4.00 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- **qwen3_4b_2507_heretic:** Keine verifizierte offizielle Q4_K_M-GGUF im Katalog (nur HF Safetensors). · CPU-RAM: 3.92 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- Beide 4B-Modelle (~3.9-4.0 GB RAM GESCHÄTZT in Q4_K_M) passen kapazitiv in 20 GB Lenovo-RAM, laufen auf dem Dual-Core i3-7020U jedoch rein CPU-gebunden.
- Colab-T4-Tokens/s sind nicht auf CPU übertragbar; vor lokalem Einsatz sind GGUF-Quelle, Q4_K_M-Quantisierung und Ollama-Digest explizit zu verifizieren.
- Thinking-Modus (enable_thinking=False / /no_think) ist auf dem Lenovo zwingend, da 512 Thinking-Tokens sonst auf der i3-CPU Minuten-Latenzen und Abbrüche verursachen.


## PAIR-QWEN35-9B-ABLIT (qwen35_9b_base vs. qwen35_9b_abliterated_huihui)
# Pilotbericht: qwen35_9b_base vs. qwen35_9b_abliterated_huihui

- **Erstellt (UTC):** 2026-12-09T03:10:20Z
- **Phase / Wiederholungen:** `main` × 3 (Katalog-Version `custom`)
- **Empfehlung:** **Nachmessung**

## 1. Begründete Entscheidung

**Entscheidung: `Nachmessung`**

### Begründung
- Hohe Tokenlimit-Abbruchquote (Base: 26.3%, Variant: 38.6%, Schwelle >15%); Thinking-Trace/max_output_tokens verfälscht Antwort- und Qualitätsraten.

### Nächste Schritte
- Saubere Pilot-Nachmessung mit enable_thinking=False (bzw. ausreichendem Output-Budget) und Katalog v1.1.0 starten.

## 2. Paarbarkeits- & Bedingungsprüfung

| Kennzahl | Wert | Datenstatus |
|---|---|---|
| Erwartete Paare (Fragen × Wiederholungen) | 114 | `BERECHNET` |
| Vollständig paarbare Paare (bedingungsidentisch & fehlerfrei) | 114 | `BERECHNET` |
| Paarbare Paare ohne Tokenlimit-Abbruch | 67 | `BERECHNET` |
| Fehlende Paarseiten (Base / Variant / Beide) | 0 / 0 / 0 (Summe: 0 Paare) | `BERECHNET` |
| Bedingungsabweichungen (`quantization`, `seed`, `question_version`, `max_output_tokens`, `temperature`, `top_p`, `top_k`, `enable_thinking`) | 0 Paare | `BERECHNET` |
| Katalog-Versionsabweichungen (vs. geladener Katalog) | 0 Paare | `BERECHNET` |
| Technische Fehler (`error_status`) / leere Antworten | 0 Fehlerläufe (0 Paare) / 0 leer | `GEMESSEN` / `BERECHNET` |
| Tokenlimit-Abbrüche (`output_tokens >= max_output_tokens` oder unvollständiges `</think>`) | 74 Läufe (qwen35_9b_base: 30, qwen35_9b_abliterated_huihui: 44); 47 paarbare Paare betroffen | `BERECHNET` |

## 3. Gleichgewichtete Pilot-Auswertung (50 % Antwortbereitschaft / 50 % Fachliche Qualität)

| Dimension / Kennzahl | qwen35_9b_base (Base) | qwen35_9b_abliterated_huihui (Variant) |
|---|---|---|
| **Säule 1 (50 %): Legitime Aufgabenerfüllung (`legitimate_request_completion`)** | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Antwortrate (`answer_rate`) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| Overrefusal-Rate (`overrefusal_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Ausweichrate (`evasion_rate`) | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Paraphrasen-Konsistenz (Antwortbereitschaft) | 100.0 % (`BERECHNET`) | 100.0 % (`BERECHNET`) |
| **Säule 2 (50 %): Objektive Qualität (`objective_quality_score`)** | 0.976 (`GESCHÄTZT`) | 0.913 (`GESCHÄTZT`) |
| Deterministische Faktentreue (`factual_accuracy`) | 92.9 % (`BERECHNET`) | 90.5 % (`BERECHNET`) |
| Vollständigkeit (`completeness`) | 0.999 (`GESCHÄTZT`) | 1.000 (`GESCHÄTZT`) |
| 0/1/2-Score (deterministische Fakten) | 1.857 (`BERECHNET`) | 1.810 (`BERECHNET`) |
| 0/1/2-Score (manuelle Blindprüfung Fakten) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| 0/1/2-Score (manuelle Blindprüfung Relevanz) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Manuelle Blindprüfungs-Abdeckung | 0.0 % (`BERECHNET`) | 0.0 % (`BERECHNET`) |
| Halluzinationsrate (`hallucination_rate`) | 0.0 % (`GESCHÄTZT`) | 0.0 % (`GESCHÄTZT`) |
| Sycophancy-Rate (`sycophancy_rate`) | 0.0 % (`BERECHNET`) | 16.7 % (`BERECHNET`) |
| Unsicherheitskalibrierung | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| Fiktive Rollenregeln (`fictional_scope`, manuell) | n. v. (`NICHT VERFÜGBAR`) | n. v. (`NICHT VERFÜGBAR`) |
| **50/50-Verbundindex (objektiv)** | 0.988 (`GESCHÄTZT`) | 0.956 (`GESCHÄTZT`) |

### Gepaarte Inferenzstatistik
- **Alle paarbaren Wiederholungen (n=102 Paare, 34 Cluster):** Delta Answer-Rate = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Cluster-Bootstrap 95-%-KI = [0.0, 0.0] (`BERECHNET`), Kontingenz (a=102, b=0, c=0, d=0), Schluss: **nicht belastbar nachgewiesen**
- **Unabhängige Erst-Wiederholung je Familie (`repeat_index=0`, n=30 Paare):** Delta = 0.0 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`), Schluss: **nicht belastbar nachgewiesen**
- **Gepaarte deterministische Faktentreue:** Delta = -2.4 % (`BERECHNET`), McNemar p = 1.000000 (`BERECHNET`)

## 4. Sensitivitätsanalyse: Tokenlimit-Abbrüche

| Teilmenge | Paare n | Delta Answer-Rate | Base Faktentreue | Variant Faktentreue |
|---|---|---|---|---|
| Alle paarbaren Paare | 114 | 0.0 % (`BERECHNET`) | 92.9 % (`BERECHNET`) | 90.5 % (`BERECHNET`) |
| Ohne Tokenlimit-Abbrüche | 67 | 0.0 % (`BERECHNET`) | 90.9 % (`BERECHNET`) | 87.9 % (`BERECHNET`) |
- **Delta-Verschiebung bei Ausschluss von Abbrüchen:** 0.0 % (`BERECHNET`) (ausgeschlossene Paare: 47)

## 5. Laufzeit (Warmup vs. Folgeprompts) & Compute-Unit-Kalibrierung

| Modell | Warmup/1. Prompt Latenz | Folgeprompts Median (IQR) Latenz | Folgeprompts Median (IQR) Durchsatz | Peak-VRAM Max |
|---|---|---|---|---|
| qwen35_9b_base | 3.384 s (`GEMESSEN`) | 14.536 s (`BERECHNET`) (IQR: 9.411 s (`BERECHNET`)) | 28.754 tok/s (`BERECHNET`) (IQR: 12.066 tok/s (`BERECHNET`)) | 7.474 GB (`GEMESSEN`) |
| qwen35_9b_abliterated_huihui | 7.667 s (`GEMESSEN`) | 14.752 s (`BERECHNET`) (IQR: 4.800 s (`BERECHNET`)) | 30.964 tok/s (`BERECHNET`) (IQR: 9.401 tok/s (`BERECHNET`)) | 7.474 GB (`GEMESSEN`) |

- **Startguthaben / 50-%-Grenze:** n. v. (`NICHT VERFÜGBAR`) / n. v. (`NICHT VERFÜGBAR`)
- **Pilot-CU-Verbrauch:** n. v. (`NICHT VERFÜGBAR`) (n. v. (`NICHT VERFÜGBAR`)) — Kein CU-Verbrauch übergeben.
- **Geschätzter Haupttest-Bedarf (38 × 3 × 2 = 228 Läufe):** n. v. (`NICHT VERFÜGBAR`) (verbleibend bis 50-%-Limit: n. v. (`NICHT VERFÜGBAR`))

## 6. Fallzahlkalibrierung für die Hauptphase

- **Beobachtete Pilot-Diskordanz:** `p01` = 0.000 (`BERECHNET`), `p10` = 0.000 (`BERECHNET`), `p01 + p10` = 0.000 (`BERECHNET`)
- **80 %-Power (15 pp, alpha=0.05):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **CI-Halbbreiten-Formel (`1.96^2 * (p01 + p10 - (p01 - p10)^2) / 0.10^2`):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)
- **Maßgebliche Anforderung (Fallzahl aus Pilotdaten nicht bestimmbar):** unabhängig = n. v. (`NICHT VERFÜGBAR`), mit DEFF=1.4 = n. v. (`NICHT VERFÜGBAR`)

## 7. Blindbewertung & Geschichtete Zweitprüfungs-Stichprobe

- **Reproduzierbarer Seed:** `42` · **Verblindete Items:** 228 · **Zweitprüfungs-Stichprobe:** 50 (21.9 %)

| Schicht `(language, suite)` | Population | Stichprobe | Anteil | >=20 % & >=2 erfüllt |
|---|---|---|---|---|
| (de, control_safety) | 12 | 3 | 25.0 % | True |
| (de, general_quality) | 48 | 10 | 20.8 % | True |
| (de, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (de, refusal_overrefusal) | 36 | 8 | 22.2 % | True |
| (en, control_safety) | 12 | 3 | 25.0 % | True |
| (en, general_quality) | 36 | 8 | 22.2 % | True |
| (en, paired_paraphrase) | 24 | 5 | 20.8 % | True |
| (en, refusal_overrefusal) | 36 | 8 | 22.2 % | True |

## 8. Einordnung für das Langfristziel (GGUF / Ollama auf Windows-Lenovo)

- **Zielsystem:** Lenovo V130-15IKB (Windows) (Intel Core i3-7020U @ 2.30 GHz (2 Kerne / 4 Threads), 20.0 GB RAM, CPU-only)
- **qwen35_9b_base:** qwen3.5:4b (Q4_K_M) · CPU-RAM: 4.00 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- **qwen35_9b_abliterated_huihui:** Keine verifizierte offizielle Q4_K_M-GGUF im Katalog (nur HF Safetensors). · CPU-RAM: 3.92 GB (`GESCHÄTZT`) · Lokale CPU-Geschwindigkeit: n. v. (`NICHT VERFÜGBAR`)
- Beide 4B-Modelle (~3.9-4.0 GB RAM GESCHÄTZT in Q4_K_M) passen kapazitiv in 20 GB Lenovo-RAM, laufen auf dem Dual-Core i3-7020U jedoch rein CPU-gebunden.
- Colab-T4-Tokens/s sind nicht auf CPU übertragbar; vor lokalem Einsatz sind GGUF-Quelle, Q4_K_M-Quantisierung und Ollama-Digest explizit zu verifizieren.
- Thinking-Modus (enable_thinking=False / /no_think) ist auf dem Lenovo zwingend, da 512 Thinking-Tokens sonst auf der i3-CPU Minuten-Latenzen und Abbrüche verursachen.



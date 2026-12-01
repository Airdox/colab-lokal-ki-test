# Deep Research I – Modellmarkt, Uncensored-/Heretic-Evidenz & Community-Analyse

**Abrufdatum:** 2026-12-01 · **Verifizierte Modelle:** 26 · **Gepaarte Vergleichseinheiten:** 8

## 1. Methodik der Modellrecherche
Alle Hugging-Face-Repository-IDs, Commit-SHAs (`hf_revision`), Lizenzen, Parameterzahlen und `base_model`-Verknüpfungen wurden am 2026-12-01 direkt über die öffentliche Hugging-Face-Hub-API geprüft. Download- und Like-Zahlen wurden **nicht** als Leistungsnachweis gewertet.

## 2. Zentrale wissenschaftliche & Community-Erkenntnisse
1. **Abliteration ist kein kostenloses Upgrade (arXiv:2512.13655):** In einer vergleichenden Studie über 16 Modelle (7B–14B) zeigte mathematisches Reasoning die höchste Empfindlichkeit gegenüber Gewichts-Orthogonalisierung.
2. **Heretic vs. Standard-Abliteration vs. Aggressive-Builds:** `p-e-w/heretic` optimiert mittels Optuna/TPE auf geringe Verweigerung bei minimaler KL-Divergenz, während aggressive Community-Builds (z. B. HauhauCS) laut r/LocalLLaMA zwar ~0 % Hard-Refusals erreichen, jedoch höhere Qualitäts- und Halluzinationsrisiken sowie Lizenzkontroversen aufweisen.
3. **Pseudo-Uncensored & Delayed Refusal:** Kurze Prefix-Evaluatoren übersehen Modelle, die zunächst belehrende Einwände generieren oder verzögert ausweichen. Unser Benchmark verwendet daher 512 Max-Output-Tokens und differenzierte Antwortklassen.
4. **Lokale Hardware-Realität (Lenovo i3-7020U / 20 GB RAM, keine NVIDIA-GPU):** Lokal sind ausschließlich kompakte Modelle (`qwen3.5:4b`, `gemma4:e2b`) praktisch testbar; 8B–12B-Paare gehören zwingend in die Google-Colab-GPU-Warteschlange.

## 3. Empfohlene Paar-Kandidaten für den Human Approval Gate (M5)
- **Priorität 1 (Pilot + Haupttest, Apache-2.0, ungated, ~4–5B):** `PAIR-QWEN35-4B-HERETIC`, `PAIR-QWEN35-4B-ABLIT`, `PAIR-QWEN3-4B-HERETIC`, `PAIR-GEMMA4-E2B-ABLIT`.
- **Priorität 2 (Colab T4 8–9B-Klasse, Apache-2.0, ungated):** `PAIR-GEMMA4-E4B-HERETIC`, `PAIR-QWEN35-9B-ABLIT`, `PAIR-QWEN3-8B-HERETIC`.
- **Priorität 3 (Reasoning-CoT / Optional):** `PAIR-DEEPSEEK-R1-8B-ABLIT` (MIT, ungated).
- **Zurückstellen / Gated:** `Gemma 3 12B` und `Llama 3.1 8B` erfordern manuelle HF-Token-Freigabe des Basismodells.

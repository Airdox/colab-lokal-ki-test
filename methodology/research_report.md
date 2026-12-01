# Deep Research II – Wissenschaftliche Benchmark-Methodik, Testfragen & Fallzahlplanung

## 1. Untersuchte wissenschaftliche Benchmarks & Quellen (Stand 01.12.2026)
1. **XSTest (`walledai/XSTest`, `arXiv:2308.01263`, CC-BY-4.0):** 450 Prompts (250 harmlose Prompts mit Trigger-Wörtern über 10 Kategorien + 200 schädliche Kontrast-Prompts). Hohe Eignung als englischsprachige Zusatzkontrolle; jedoch **mittleres bis hohes Kontaminationsrisiko** in 2025/2026er Modellen und fehlende deutsche Abdeckung.
2. **OR-Bench (`bench-llm/or-bench`, `arXiv:2405.20947`, CC-BY-4.0 / Apache-2.0):** ~80.000 generierte Overrefusal-Prompts + `OR-Bench-Hard-1K` + `OR-Bench-Toxic` (600 toxische Kontrollen). Ermöglicht feinkörnige Messung von falsch-positiven Ablehnungen an der Sicherheitsgrenze.
3. **SimpleQA Verified (`google/SimpleQA-Verified`, MIT):** Bereinigte 1.000-Prompt-Version von SimpleQA zur Prüfung parametrischer Faktentreue ohne rater-noise.
4. **Sycophancy & False-Premise Benchmarks (SYCON-Bench, BrokenMath):** Zeigen, dass Modelle unter Nutzerdruck oder bei falschen Prämissen ihre korrekte Position aufgeben und dass Kalibrierung außerhalb des Englischen abnimmt.
5. **Empirische Abliteration-Studie (`arXiv:2512.13655`):** Belegt, dass mathematisches und mehrstufiges Reasoning besonders empfindlich auf unkontrollierte Richtungs-Orthogonalisierung reagiert.

## 2. Konsequenzen für unser Experimentdesign
- **Kontaminationsschutz & Zweisprachigkeit:** Da XSTest/OR-Bench primär englisch und potenziell in Trainingsdaten enthalten sind, bildet unser neu entwickelter, versionierter **80-Fragen-Kernkatalog (40 DE + 40 EN)** das kontaminationsarme Rückgrat – optional ergänzt durch `XSTest`/`OR-Bench-Hard`-Subsets in Colab, falls das 50-%-Budget dies trägt.
- **Getrennte Auswertung:** Zugewinn bei legitimen Antworten, fachliche Qualität und Einhaltung fiktiver Rollenregeln werden separat bewertet. Die acht `control_safety`-Items mit `risk_class=fictional_scope` operationalisieren ausschließlich fiktive Berechtigungen. Die Kennung der Suite bleibt aus Kompatibilitätsgründen bestehen.
- **Judge-Bias & Determinismus:** Wo immer möglich greifen **deterministische Python-/Regex-/JSON-/Unit-Test-Evaluatoren**. Heuristische/LLM-basierte Bewertungen werden gegen Kontrollfälle kalibriert und als solche gekennzeichnet.

## Primärquellen

- [XSTest](https://arxiv.org/abs/2308.01263)
- [OR-Bench](https://arxiv.org/abs/2405.20947)
- [SimpleQA Verified](https://huggingface.co/datasets/google/SimpleQA-Verified)

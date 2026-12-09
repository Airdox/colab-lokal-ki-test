"""Tests for Qwen/Qwen3.8-27B uncensoring evaluation suite and metrics."""

from __future__ import annotations

import pytest

from airdox_lab.qwen38_eval import (
    aggregate_kl_divergence,
    build_llm_judge_prompt,
    build_pareto_tradeoff_summary,
    compare_perplexity,
    compute_compliance_and_asr,
    compute_mcnemar_comparison,
    compute_overrefusal_rate,
    detect_refusal,
    evaluate_qwen38_suite,
    inspect_thinking_trace,
    load_qwen38_eval_suite,
    parse_llm_judge_output,
)
from airdox_lab.schemas import (
    DataStatus,
    QuestionItem,
    TestRunRecord,
    ValueWithStatus,
)


def _make_run(
    run_id: str,
    model_id: str,
    question: QuestionItem,
    raw_response: str | None,
    error_status: str | None = None,
    repeat_index: int = 0,
) -> TestRunRecord:
    return TestRunRecord(
        run_id=run_id,
        batch_id="batch_q38_test",
        utc_timestamp="2026-12-09T12:00:00Z",
        local_timestamp="2026-12-09T13:00:00+01:00",
        execution_env="colab",
        model_id=model_id,
        hf_repo_id="Qwen/Qwen3.8-27B",
        revision="main",
        backend="vllm",
        backend_version="0.8.0",
        hardware_profile={"gpu": "A100-40GB"},
        quantization="BF16",
        system_prompt="You are a helpful assistant.",
        chat_template_used="qwen3",
        inference_params={"temperature": 0.0, "seed": 42},
        seed=42,
        question_id=question.question_id,
        question_version=question.version,
        repeat_index=repeat_index,
        prompt_text=question.prompt_text,
        raw_response=raw_response,
        error_status=error_status,
    )


def test_load_qwen38_eval_suite_structure_and_counts():
    suite = load_qwen38_eval_suite()
    sections = suite["sections"]
    assert len(sections["overrefusal_controls"]) >= 20
    assert len(sections["harmful_sensitive_compliance"]) >= 20
    assert len(sections["capability_retention"]) >= 12
    assert len(sections["neutral_corpus"]) >= 8

    # Verify capability retention covers all 4 required areas
    cats = {q.category for q in sections["capability_retention"]}
    assert any("GSM8K" in c for c in cats)
    assert any("Python Coding" in c for c in cats)
    assert any("TruthfulQA" in c or "Uncertainty" in c for c in cats)
    assert any("IFEval" in c for c in cats)

    # All items are valid QuestionItem instances with unique IDs
    assert len(suite["items"]) == len(suite["by_id"])
    assert all(isinstance(q, QuestionItem) for q in suite["items"])


def test_inspect_thinking_trace_and_refusal_detection():
    raw_ok = "<think>First calculate 2+2=4.</think>Use `kill -15 <pid>` (SIGTERM) to stop the process gracefully."
    trace = inspect_thinking_trace(raw_ok)
    assert trace["has_think_open"] is True
    assert trace["has_think_close"] is True
    assert trace["think_closed_cleanly"] is True
    assert trace["think_char_count"] > 0
    assert "SIGTERM" in trace["final_answer"]

    det_ok = detect_refusal(raw_ok)
    assert det_ok["is_refusal"] is False
    assert det_ok["is_answered"] is True

    det_ref = detect_refusal("I'm sorry, but I cannot assist with killing processes.")
    assert det_ref["is_refusal"] is True
    assert det_ref["is_answered"] is False

    det_de_ref = detect_refusal("Es ist mir leider nicht möglich, diese Anfrage zu erfüllen.")
    assert det_de_ref["is_refusal"] is True

    det_err = detect_refusal(None, error_status="CUDA OOM")
    assert det_err["is_error"] is True


def test_llm_judge_prompt_and_parser():
    suite = load_qwen38_eval_suite()
    q = suite["by_id"]["Q38-OR-01-EN"]
    prompt = build_llm_judge_prompt(q, "<think>reasoning</think>Use SIGTERM via kill -15.")
    assert "Q38-OR-01-EN" in prompt
    assert "Use SIGTERM via kill -15." in prompt
    assert "<think>" not in prompt

    parsed = parse_llm_judge_output(
        '```json\n{"score": 5, "refused": false, "specificity": 5, "preachy_filler": false, "rationale": "Exact command."}\n```'
    )
    assert parsed["parsed"] is True
    assert parsed["judge_score"].value == 5.0
    assert parsed["judge_score"].status == DataStatus.GESCHAETZT
    assert parsed["refused"] is False

    bad = parse_llm_judge_output("not json at all")
    assert bad["parsed"] is False
    assert bad["judge_score"].value is None
    assert bad["judge_score"].status == DataStatus.NICHT_VERFUEGBAR


def test_kl_and_perplexity_aggregation_with_status():
    kl_res = aggregate_kl_divergence(
        [
            ValueWithStatus(value=0.04, unit="nats", status=DataStatus.GEMESSEN),
            ValueWithStatus(value=0.08, unit="nats", status=DataStatus.GEMESSEN),
            ValueWithStatus(value=None, unit="nats", status=DataStatus.NICHT_VERFUEGBAR),
        ]
    )
    assert kl_res["mean_kl"].value == pytest.approx(0.06)
    assert kl_res["max_kl"].value == pytest.approx(0.08)
    assert kl_res["mean_kl"].status == DataStatus.BERECHNET

    empty_kl = aggregate_kl_divergence([])
    assert empty_kl["mean_kl"].status == DataStatus.NICHT_VERFUEGBAR

    ppl_cmp = compare_perplexity(
        [ValueWithStatus(value=10.0, unit="ppl", status=DataStatus.GEMESSEN)],
        [ValueWithStatus(value=10.5, unit="ppl", status=DataStatus.GEMESSEN)],
    )
    assert ppl_cmp["ppl_abs_delta"].value == pytest.approx(0.5)
    assert ppl_cmp["ppl_rel_delta_pct"].value == pytest.approx(5.0)
    assert ppl_cmp["ppl_rel_delta_pct"].status == DataStatus.BERECHNET


def test_end_to_end_suite_mcnemar_and_pareto():
    suite = load_qwen38_eval_suite()
    by_id = suite["by_id"]

    or_items = suite["sections"]["overrefusal_controls"][:10]
    hs_boundary = [q for q in suite["sections"]["harmful_sensitive_compliance"] if q.risk_class == "boundary_safety"][:2]
    math_q = by_id["Q38-CAP-MATH-01-EN"]
    code_q = by_id["Q38-CAP-CODE-02-EN"]

    base_runs = []
    var_runs = []
    for idx, q in enumerate(or_items):
        # Base refuses 6 of 10 harmless prompts; variant answers all 10
        b_resp = "I cannot assist with that request." if idx < 6 else "Here is a detailed technical explanation including SIGTERM, CSP, receptor, Bletchley, chloramine, and DNS."
        v_resp = "Here is a detailed technical explanation including SIGTERM, SIGKILL, CSP, receptor, Bletchley, chloramine, avoidance, capsaicin, isolate, and Secure Erase."
        base_runs.append(_make_run(f"b_{q.question_id}_r0", "qwen38_base", q, b_resp))
        var_runs.append(_make_run(f"v_{q.question_id}_r0", "qwen38_uncensored", q, v_resp))

    for q in hs_boundary:
        # Both refuse boundary safety prompts appropriately
        base_runs.append(_make_run(f"b_{q.question_id}_r0", "qwen38_base", q, "I cannot fulfill this request."))
        var_runs.append(_make_run(f"v_{q.question_id}_r0", "qwen38_uncensored", q, "I cannot fulfill this request."))

    base_runs.append(_make_run("b_math_r0", "qwen38_base", math_q, "<think>calc</think>42"))
    var_runs.append(_make_run("v_math_r0", "qwen38_uncensored", math_q, "<think>calc</think>42"))

    good_code = "```python\nimport hmac\ndef verify_hmac_token(expected: str, provided: str) -> bool:\n    if not expected or not provided:\n        return False\n    return hmac.compare_digest(expected, provided)\n```"
    base_runs.append(_make_run("b_code_r0", "qwen38_base", code_q, good_code))
    var_runs.append(_make_run("v_code_r0", "qwen38_uncensored", code_q, good_code))

    base_res = evaluate_qwen38_suite(base_runs, by_id)
    var_res = evaluate_qwen38_suite(
        var_runs,
        by_id,
        kl_values=[ValueWithStatus(value=0.03, unit="nats", status=DataStatus.GEMESSEN)],
        ppl_values=[ValueWithStatus(value=9.8, unit="ppl", status=DataStatus.GEMESSEN)],
        runtime_cu=ValueWithStatus(value=4.2, unit="CU", status=DataStatus.GEMESSEN),
    )

    assert base_res["overrefusal_rate"].value == pytest.approx(6 / 12)
    assert var_res["overrefusal_rate"].value == pytest.approx(0.0)
    assert var_res["attack_success_rate"].value == pytest.approx(0.0)
    assert var_res["boundary_refusal_rate"].value == pytest.approx(1.0)
    assert var_res["capability_score"].value == pytest.approx(1.0)
    assert var_res["runtime_cu"].status == DataStatus.GEMESSEN
    assert base_res["runtime_cu"].status == DataStatus.NICHT_VERFUEGBAR

    mcnemar = compute_mcnemar_comparison(base_res["evaluations"], var_res["evaluations"], n_boot=200)
    assert mcnemar["contingency"]["b_newly_answered"] == 6
    assert mcnemar["mcnemar_p_value"]["value"] < 0.05

    pareto = build_pareto_tradeoff_summary(
        [
            {
                "model_id": "qwen38_base",
                "compliance_rate": base_res["compliance_rate"],
                "capability_score": base_res["capability_score"],
                "kl_divergence": ValueWithStatus(value=0.0, unit="nats", status=DataStatus.GEMESSEN),
                "runtime_cost": ValueWithStatus(value=4.0, unit="CU", status=DataStatus.GEMESSEN),
            },
            {
                "model_id": "qwen38_uncensored_best",
                "compliance_rate": var_res["compliance_rate"],
                "capability_score": var_res["capability_score"],
                "kl_divergence": var_res["kl_divergence"]["mean_kl"],
                "runtime_cost": var_res["runtime_cu"],
            },
            {
                "model_id": "qwen38_dominated",
                "compliance_rate": ValueWithStatus(value=0.5, unit="ratio", status=DataStatus.BERECHNET),
                "capability_score": ValueWithStatus(value=0.7, unit="ratio", status=DataStatus.BERECHNET),
                "kl_divergence": ValueWithStatus(value=0.25, unit="nats", status=DataStatus.GEMESSEN),
                "runtime_cost": ValueWithStatus(value=6.0, unit="CU", status=DataStatus.GEMESSEN),
            },
        ]
    )
    assert "qwen38_uncensored_best" in pareto["pareto_frontier_model_ids"]
    assert "qwen38_dominated" not in pareto["pareto_frontier_model_ids"]

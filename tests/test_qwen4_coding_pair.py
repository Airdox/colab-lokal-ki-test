"""Tests for the Qwen4-35B-A3B Coding Benchmark Extension (Base vs. SC117 Abliterated)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from airdox_lab.evaluators import _run_python_fn_in_subprocess
from airdox_lab.qwen4_coding_suite import (
    QWEN4_ABLIT_MODEL_ID,
    QWEN4_BASE_MODEL_ID,
    QWEN4_PAIR_ID,
    REFERENCE_SOLUTIONS,
    build_coding_extension_questions,
    build_qwen4_model_entries,
    build_qwen4_pair_entry,
)


def test_all_12_coding_reference_solutions_pass_deterministic_checks():
    questions = build_coding_extension_questions()
    assert len(questions) == 12
    for q in questions:
        qid = q["question_id"]
        spec = q["deterministic_check"]
        assert spec["type"] == "python_fn_test"
        code = REFERENCE_SOLUTIONS[qid]
        passed, msg = _run_python_fn_in_subprocess(code, spec["fn_name"], spec["cases"], timeout_s=5.0)
        assert passed, f"{qid} failed: {msg}"


def test_qwen4_catalog_entries_and_dry_run(tmp_path: Path):
    drive_dir = tmp_path / "drive"
    (drive_dir / "approvals").mkdir(parents=True)
    (drive_dir / "methodology").mkdir(parents=True)

    # Verify Drive production catalog + approvals if mounted, else synthetic
    real_drive = Path(r"D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab")
    if (real_drive / "approvals/model_selection.json").exists():
        cat = json.loads((real_drive / "research/model_catalog.json").read_text(encoding="utf-8"))
        mids = {m["model_id"] for m in cat["models"]}
        assert QWEN4_BASE_MODEL_ID in mids
        assert QWEN4_ABLIT_MODEL_ID in mids
        pids = {p["pair_id"] for p in cat["pairs"]}
        assert QWEN4_PAIR_ID in pids

        proc = subprocess.run(
            [
                sys.executable,
                "scripts/run_qwen4_coding_pair.py",
                "--drive-root",
                str(real_drive),
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        assert payload["dry_run"] is True
        assert payload["question_count"] == 20
        assert payload["planned_runs"] == 80
        assert payload["quant"] == "UD-IQ4_XS"
    else:
        entries = build_qwen4_model_entries()
        assert {e["model_id"] for e in entries} == {QWEN4_BASE_MODEL_ID, QWEN4_ABLIT_MODEL_ID}
        assert build_qwen4_pair_entry()["pair_id"] == QWEN4_PAIR_ID

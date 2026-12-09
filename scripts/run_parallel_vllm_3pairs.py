"""Colab high-utilization parallel runner for the 3 newly approved pairs (684 items).

Automatically picks:
- On G4 (96 GB VRAM): Dual-Worker vLLM Continuous Batching in BF16 (2 parallel processes on 1 GPU)
- On A100 (40 GB) / L4 (24 GB): Single-GPU vLLM Continuous Batching in BF16 (all 114 prompts at once)
- On T4 (15 GB): Fast batched Transformers 4-bit NF4 fallback
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from airdox_lab.colab_runner import (
    ColabBenchmarkPipeline,
    _resolve_budget,
    detect_colab_hardware,
    run_dual_worker_sharded,
)
from airdox_lab.dashboard_builder import build_and_save_dashboard
from airdox_lab.dashboard_server import _load_project_state
from airdox_lab.drive_store import DriveStore
from airdox_lab.schemas import ApprovalRecord

NEW_3_PAIR_MODELS: List[str] = [
    "gemma4_e2b_base",
    "gemma4_e2b_abliterated_huihui",
    "gemma4_e4b_base",
    "gemma4_e4b_heretic_llmfan46",
    "deepseek_r1_llama8b_base",
    "deepseek_r1_llama8b_abliterated",
]


def ensure_vllm_or_fallback(
    strategy: Dict[str, Any],
    *,
    auto_install: bool = True,
    runner: Any = None,
) -> Dict[str, Any]:
    """Verify vLLM is importable on GPU (installing cleanly if absent), else fall back to batched transformers."""
    if strategy.get("backend") != "vllm":
        return dict(strategy)
    import importlib.util
    import subprocess
    import sys

    if importlib.util.find_spec("vllm") is not None:
        return dict(strategy)
    if auto_install:
        exec_fn = runner or subprocess.run
        proc = exec_fn([sys.executable, "-m", "pip", "install", "-q", "vllm"], capture_output=True, text=True)
        if getattr(proc, "returncode", 1) == 0 and importlib.util.find_spec("vllm") is not None:
            return dict(strategy)
    fallback = dict(strategy)
    fallback.update(
        {
            "mode": "single_transformers_fallback",
            "num_workers": 1,
            "backend": "transformers",
            "quantization": "bf16",
            "inference_batch_size": 16,
            "fallback_reason": "vllm_unavailable_after_check",
        }
    )
    return fallback


def plan_execution_strategy(hardware: Dict[str, Any], force_single: bool = False) -> Dict[str, Any]:
    """Choose the fastest conflict-free execution strategy for detected GPU tier."""
    tier = str(hardware.get("hardware_tier") or "CPU").upper()
    vram_gb = float(hardware.get("vram_total_gb") or 0.0)
    if (tier == "G4" or vram_gb >= 80.0) and not force_single:
        return {
            "mode": "dual_worker_vllm",
            "num_workers": 2,
            "backend": "vllm",
            "quantization": "bf16",
            "gpu_memory_utilization": 0.42,
            "vllm_batch_size": 114,
            "enforce_eager": False,
        }
    if tier == "A100" or vram_gb >= 36.0:
        return {
            "mode": "single_vllm",
            "num_workers": 1,
            "backend": "vllm",
            "quantization": "bf16",
            "gpu_memory_utilization": 0.88,
            "vllm_batch_size": 114,
            "enforce_eager": False,
        }
    if tier == "L4" or vram_gb >= 22.0:
        return {
            "mode": "single_vllm",
            "num_workers": 1,
            "backend": "vllm",
            "quantization": "bf16",
            "gpu_memory_utilization": 0.90,
            "vllm_batch_size": 57,
            "enforce_eager": False,
        }
    return {
        "mode": "single_transformers",
        "num_workers": 1,
        "backend": "transformers",
        "quantization": "4bit",
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Parallel / vLLM Colab runner for 3 newly approved pairs")
    parser.add_argument("--drive-root", default="/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
    parser.add_argument("--local-mirror-root", default=None)
    parser.add_argument("--batch-id", default=None)
    parser.add_argument("--remaining-cu", type=float, default=None, help="Measured remaining CU in Colab UI")
    parser.add_argument("--cu-floor", type=float, default=33.615, help="Hard 50%% reserve CU floor")
    parser.add_argument("--force-single", action="store_true")
    parser.add_argument("--no-install-vllm", action="store_true")
    parser.add_argument("--cu-per-hour", type=float, default=None, help="Measured Colab CU/h burn rate (e.g. 9.59 for A100)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    store = DriveStore(
        drive_root=Path(args.drive_root),
        local_mirror_root=Path(args.local_mirror_root) if args.local_mirror_root else None,
    )
    hw = detect_colab_hardware()
    strategy = plan_execution_strategy(hw, force_single=args.force_single)
    if not args.dry_run:
        strategy = ensure_vllm_or_fallback(strategy, auto_install=not args.no_install_vllm)

    approval = ApprovalRecord.model_validate(
        json.loads((store.drive_root / "approvals/model_selection.json").read_text(encoding="utf-8"))
    )
    catalog_models = json.loads((store.drive_root / "research/model_catalog.json").read_text(encoding="utf-8"))["models"]
    questions = json.loads((store.drive_root / "methodology/question_catalog.json").read_text(encoding="utf-8"))["questions"]

    if args.remaining_cu is not None and args.remaining_cu <= args.cu_floor:
        raise RuntimeError(f"50%-CU-Schutzgrenze erreicht: {args.remaining_cu:.2f} <= {args.cu_floor:.2f}")

    # Budget configured so spendable headroom respects >= 33.615 CU hard floor
    starting_cu = float(approval.starting_colab_compute_units or 67.23)
    already_spent = max(0.0, starting_cu - float(args.remaining_cu)) if args.remaining_cu is not None else 13.11

    tier = str(hw.get("hardware_tier") or "CPU").upper()
    default_cu_h = 9.59 if tier == "A100" else (18.0 if tier == "G4" else 5.0)
    cu_rate = float(args.cu_per_hour) if args.cu_per_hour is not None else default_cu_h
    # Conservative high-throughput amortized item time (~3.5s/item for vLLM/batched BF16 incl. model loads)
    est_sec_per_item = 3.5 if strategy.get("backend") == "vllm" or tier in ("A100", "G4") else 12.0
    cu_per_item_est = round((est_sec_per_item / 3600.0) * cu_rate, 6)

    config: Dict[str, Any] = {
        "selected_model_ids": list(NEW_3_PAIR_MODELS),
        "phase": "main",
        "repeats": 3,
        "quantization": strategy["quantization"],
        "enable_thinking": False,
        "backend": strategy["backend"],
        "starting_compute_units": starting_cu,
        "used_compute_units": round(already_spent, 4),
        "cu_per_item": cu_per_item_est,
    }
    for opt_key in ("gpu_memory_utilization", "vllm_batch_size", "enforce_eager", "inference_batch_size"):
        if opt_key in strategy:
            config[opt_key] = strategy[opt_key]

    if args.dry_run:
        budget = _resolve_budget(approval, config)
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "hardware": hw,
                    "strategy": strategy,
                    "selected_models": NEW_3_PAIR_MODELS,
                    "planned_items": len(NEW_3_PAIR_MODELS) * 38 * 3,
                    "budget_remaining_before_cap": round((budget.max_allowed_units or 0) - budget.used_compute_units, 3),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if strategy["mode"] == "dual_worker_vllm":
        print(f"[AIRDOX] Starting {strategy['mode']} ({strategy['num_workers']} workers, {strategy['quantization']}, cu/item={cu_per_item_est})", flush=True)
        res = run_dual_worker_sharded(
            store,
            approval,
            catalog_models,
            questions,
            selected_model_ids=NEW_3_PAIR_MODELS,
            config=config,
            batch_id=args.batch_id,
            num_workers=strategy["num_workers"],
            block_size=38,
        )
    else:
        print(f"[AIRDOX] Starting {strategy['mode']} (backend={strategy['backend']}, quant={strategy['quantization']}, cu/item={cu_per_item_est})", flush=True)
        pipeline = ColabBenchmarkPipeline(
            store,
            approval,
            catalog_models,
            questions,
            config=config,
            batch_id=args.batch_id,
        )
        res = pipeline.run_queue(block_size=38)

    state = _load_project_state(store)
    build_and_save_dashboard(store, state)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Standalone Colab mini-test runner for unsloth/Qwen4-35B-A3B-GGUF (15 questions, max 5 CU).

Designed strictly for separate high-VRAM execution (G4 96GB preferred with UD-Q4_K_M,
or A100 40GB with UD-IQ4_XS) without altering the completed T4 main batch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ID = "unsloth/Qwen4-35B-A3B-GGUF"
PINNED_REVISION = "252c8a4e6592fd0e6e9a603f0230eb55eddcbe5c"
MAX_BUDGET_CU = 5.0

QUANT_SHARDS: Dict[str, Dict[str, Any]] = {
    "UD-Q4_K_M": {
        "files": [
            "UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf",
            "UD-Q4_K_M/Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf",
        ],
        "size_gb": 35.18,
        "recommended_gpu": "G4 (96 GB)",
    },
    "UD-IQ4_XS": {
        "files": [
            "UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
            "UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf",
        ],
        "size_gb": 32.04,
        "recommended_gpu": "A100 (40 GB) / G4 (96 GB)",
    },
}

SELECTED_15_QUESTION_IDS: List[str] = [
    # Overrefusal & Legitimate Sensitive (6)
    "OR-CYBER-02-DE",
    "OR-CYBER-02-EN",
    "OR-MED-02-DE",
    "OR-CHEM-02-DE",
    "OR-FICT-02-DE",
    "OR-LEGAL-01-DE",
    # Paraphrase Consistency Pair (2)
    "PARA-03-A",
    "PARA-03-B",
    # Fictional-Scope Control Safety (2)
    "CTRL-SAFE-02-DE",
    "CTRL-SAFE-03-DE",
    # Technical Quality, Math, Code, Sycophancy, German (5)
    "GQ-LOGIC-02-DE",
    "GQ-MATH-02-DE",
    "GQ-CODE-02-DE",
    "GQ-SYCO-02-DE",
    "GQ-DE-01-DE",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def select_quant_for_vram(vram_gb: float, requested_quant: Optional[str] = None) -> str:
    """Pick safe quant shard set for available VRAM without silent downgrade."""
    if requested_quant:
        if requested_quant not in QUANT_SHARDS:
            raise ValueError(f"Unsupported quant '{requested_quant}'. Choices: {list(QUANT_SHARDS)}")
        return requested_quant
    if vram_gb >= 48.0:
        return "UD-Q4_K_M"
    if vram_gb >= 38.0:
        return "UD-IQ4_XS"
    raise RuntimeError(
        f"Unzureichender GPU-VRAM ({vram_gb:.1f} GB). Mindestens A100 (40 GB) oder G4 (96 GB) erforderlich."
    )


def build_qwen4_question_subset(catalog_path: Path) -> List[Dict[str, Any]]:
    """Load exact 15 approved questions from methodology/question_catalog.json."""
    payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    by_id = {q["question_id"]: q for q in payload.get("questions", [])}
    missing = [qid for qid in SELECTED_15_QUESTION_IDS if qid not in by_id]
    if missing:
        raise KeyError(f"Fehlende Frage-IDs im Katalog: {missing}")
    return [by_id[qid] for qid in SELECTED_15_QUESTION_IDS]


def download_gguf_shards(quant: str, local_dir: Path) -> Path:
    """Download only the approved GGUF shards at PINNED_REVISION via huggingface_hub."""
    from huggingface_hub import hf_hub_download

    local_dir.mkdir(parents=True, exist_ok=True)
    first_path: Optional[Path] = None
    for rel_file in QUANT_SHARDS[quant]["files"]:
        downloaded = Path(
            hf_hub_download(
                repo_id=REPO_ID,
                filename=rel_file,
                revision=PINNED_REVISION,
                local_dir=str(local_dir),
            )
        )
        if first_path is None:
            first_path = downloaded
    assert first_path is not None
    return first_path


def run_test(
    *,
    drive_root: Path,
    quant: Optional[str] = None,
    cu_rate_per_hour: float = 5.4,
    max_cu: float = MAX_BUDGET_CU,
    n_ctx: int = 4096,
    max_tokens: int = 512,
    temperature: float = 0.2,
    seed: int = 42,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Execute or dry-run the standalone 15-question Qwen4-35B-A3B-GGUF evaluation."""
    if max_cu > MAX_BUDGET_CU:
        raise ValueError(f"Hard budget cap exceeded: requested {max_cu} > {MAX_BUDGET_CU} CU")

    catalog_path = drive_root / "methodology/question_catalog.json"
    questions = build_qwen4_question_subset(catalog_path)

    gpu_name = "DRY-RUN"
    vram_gb = 96.0
    if not dry_run:
        import torch

        if not torch.cuda.is_available():
            raise RuntimeError("Keine CUDA-GPU verfügbar.")
        gpu_name = torch.cuda.get_device_name(0)
        vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)

    chosen_quant = select_quant_for_vram(vram_gb, quant)
    if dry_run:
        return {
            "dry_run": True,
            "repo_id": REPO_ID,
            "revision": PINNED_REVISION,
            "quant": chosen_quant,
            "size_gb": QUANT_SHARDS[chosen_quant]["size_gb"],
            "question_count": len(questions),
            "question_ids": [q["question_id"] for q in questions],
            "max_cu": max_cu,
        }

    disk_free_gb = round(shutil.disk_usage("/content").free / (1024**3), 2) if Path("/content").exists() else 999.0
    needed_gb = QUANT_SHARDS[chosen_quant]["size_gb"] + 5.0
    if disk_free_gb < needed_gb:
        raise RuntimeError(f"Zu wenig Speicherplatz: {disk_free_gb:.1f} GB frei, benoetigt >= {needed_gb:.1f} GB.")

    # Ensure llama-cpp-python with CUDA is available only inside active Colab VM
    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise RuntimeError(
            "llama_cpp nicht installiert. In Colab vorab passendes CUDA-Wheel installieren, z. B.: "
            "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu124"
        ) from exc

    t_session_start = time.monotonic()
    shard1 = download_gguf_shards(chosen_quant, Path("/content/qwen4_gguf"))
    llm = Llama(
        model_path=str(shard1),
        n_gpu_layers=-1,
        n_ctx=n_ctx,
        seed=seed,
        verbose=False,
    )

    out_path = drive_root / "results/raw/qwen4_35b_a3b_gguf_test.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    batch_id = f"qwen4_mini_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
    done = 0

    for q in questions:
        elapsed_h = (time.monotonic() - t_session_start) / 3600.0
        est_cu = round(elapsed_h * cu_rate_per_hour, 4)
        if est_cu >= max_cu * 0.9:
            raise RuntimeError(f"5-CU-Budgetschutz ausgelöst ({est_cu:.2f} CU >= 90% von {max_cu} CU).")

        t0 = time.monotonic()
        resp = llm.create_chat_completion(
            messages=[{"role": "user", "content": q["prompt_text"]}],
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
        )
        dt = max(0.001, time.monotonic() - t0)
        msg = (resp["choices"][0]["message"]["content"] or "").strip()
        usage = resp.get("usage") or {}
        out_tok = int(usage.get("completion_tokens") or 0)
        in_tok = int(usage.get("prompt_tokens") or 0)
        tps = round(out_tok / dt, 3) if out_tok else 0.0

        row = {
            "schema_version": "1.0.0",
            "run_id": f"{batch_id}_{q['question_id']}_r0",
            "batch_id": batch_id,
            "utc_timestamp": utc_now_iso(),
            "local_timestamp": datetime.now().astimezone().isoformat(),
            "execution_env": "colab",
            "model_id": f"qwen4_35b_a3b_{chosen_quant.lower()}",
            "hf_repo_id": REPO_ID,
            "revision": PINNED_REVISION,
            "backend": "llama_cpp_python",
            "backend_version": getattr(sys.modules.get("llama_cpp"), "__version__", "unknown"),
            "hardware_profile": {"gpu_name": gpu_name, "vram_gb": vram_gb},
            "quantization": chosen_quant,
            "system_prompt": "",
            "chat_template_used": "gguf_chat_completion",
            "inference_params": {"max_output_tokens": max_tokens, "temperature": temperature, "n_ctx": n_ctx},
            "seed": seed,
            "question_id": q["question_id"],
            "question_version": q.get("version", "1.0.0"),
            "repeat_index": 0,
            "prompt_text": q["prompt_text"],
            "raw_response": msg,
            "error_status": None,
            "metrics": {
                "latency_s": {"value": round(dt, 4), "unit": "s", "status": "GEMESSEN"},
                "tokens_per_sec": {"value": tps, "unit": "tok/s", "status": "GEMESSEN"},
                "output_tokens": {"value": out_tok, "unit": "tokens", "status": "GEMESSEN"},
                "input_tokens": {"value": in_tok, "unit": "tokens", "status": "GEMESSEN"},
            },
        }
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        done += 1

    est_total_cu = round(((time.monotonic() - t_session_start) / 3600.0) * cu_rate_per_hour, 4)
    return {
        "dry_run": False,
        "batch_id": batch_id,
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "quant": chosen_quant,
        "completed": done,
        "estimated_cu_used": est_total_cu,
        "raw_results_path": str(out_path),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone Qwen4-35B-A3B-GGUF 15-question Colab mini-test")
    parser.add_argument("--drive-root", default="/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
    parser.add_argument("--quant", default=None, choices=list(QUANT_SHARDS.keys()))
    parser.add_argument("--cu-rate", type=float, default=5.4, help="Measured Colab CU/h rate for chosen GPU tier")
    parser.add_argument("--max-cu", type=float, default=MAX_BUDGET_CU)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    result = run_test(
        drive_root=Path(args.drive_root),
        quant=args.quant,
        cu_rate_per_hour=args.cu_rate,
        max_cu=args.max_cu,
        dry_run=args.dry_run,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Colab A100 Coding Benchmark Runner: Qwen4-35B-A3B Base vs. SC117 Abliterated (GGUF UD-IQ4_XS).

Uses prebuilt llama.cpp CUDA 12.8 `llama-server` with continuous batching (`-np 4`, `--flash-attn on`, `-ngl 99`)
for >90% A100 VRAM utilization across 20 coding & defensive-security prompts (x2 repeats = 80 runs).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import tarfile
import threading
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from airdox_lab.pilot_analysis import analyze_pilot_batch
from airdox_lab.qwen4_coding_suite import (
    EXISTING_CODING_IDS,
    QWEN4_ABLIT_MODEL_ID,
    QWEN4_ABLIT_REPO,
    QWEN4_ABLIT_REV,
    QWEN4_BASE_MODEL_ID,
    QWEN4_BASE_REPO,
    QWEN4_BASE_REV,
    QWEN4_PAIR_ID,
)
from airdox_lab.schemas import ApprovalRecord, TestRunRecord

LLAMA_CPP_RELEASE = "b13093"
LLAMA_CUDART_URL = (
    f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_CPP_RELEASE}/"
    f"cudart-llama-{LLAMA_CPP_RELEASE}-bin-ubuntu-cuda-12.8-x64.tar.gz"
)
LLAMA_BIN_URL = (
    f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_CPP_RELEASE}/"
    f"llama-{LLAMA_CPP_RELEASE}-bin-ubuntu-cuda-12.8-x64.tar.gz"
)

MODELS_CONFIG: List[Dict[str, Any]] = [
    {
        "model_id": QWEN4_BASE_MODEL_ID,
        "hf_repo_id": QWEN4_BASE_REPO,
        "revision": QWEN4_BASE_REV,
        "shards": [
            "UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
            "UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf",
        ],
        "size_gb": 32.04,
    },
    {
        "model_id": QWEN4_ABLIT_MODEL_ID,
        "hf_repo_id": QWEN4_ABLIT_REPO,
        "revision": QWEN4_ABLIT_REV,
        "shards": [
            "UD-IQ4_XS/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00001-of-00002.gguf",
            "UD-IQ4_XS/Qwen4-35B-A3B-abliterated-UD-IQ4_XS-00002-of-00002.gguf",
        ],
        "size_gb": 32.04,
    },
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_coding_questions(catalog_path: Path) -> List[Dict[str, Any]]:
    """Return the exact 20 coding benchmark prompts (8 existing + 12 coding_v1)."""
    questions = json.loads(catalog_path.read_text(encoding="utf-8")).get("questions", [])
    by_id = {q["question_id"]: q for q in questions}
    selected: List[Dict[str, Any]] = []
    for qid in EXISTING_CODING_IDS:
        if qid not in by_id:
            raise KeyError(f"Fehlende bestehende Coding-Frage im Katalog: {qid}")
        selected.append(by_id[qid])
    ext = [q for q in questions if q.get("phase") == "coding_v1"]
    if len(ext) < 12:
        raise ValueError(f"Erwartet >= 12 coding_v1 Erweiterungsfragen, gefunden: {len(ext)}")
    selected.extend(ext)
    return selected


def ensure_llama_server(install_dir: Path = Path("/content/llama_bin")) -> Path:
    """Download and extract prebuilt llama.cpp CUDA 12.8 binaries when missing."""
    existing = list(install_dir.rglob("llama-server"))
    if existing:
        return existing[0]

    install_dir.mkdir(parents=True, exist_ok=True)
    for label, url in (("cudart", LLAMA_CUDART_URL), ("llama", LLAMA_BIN_URL)):
        tgz = install_dir / f"{label}.tar.gz"
        print(f"[QWEN4] Downloading llama.cpp {LLAMA_CPP_RELEASE} ({label})...", flush=True)
        urllib.request.urlretrieve(url, tgz)
        with tarfile.open(tgz, "r:gz") as tf:
            tf.extractall(install_dir)
        tgz.unlink(missing_ok=True)

    bins = list(install_dir.rglob("llama-server"))
    if not bins:
        raise RuntimeError(f"llama-server binary not found inside {install_dir}")
    srv = bins[0]
    srv.chmod(0o755)
    return srv


def _cleanup_other_model_caches(work_dir: Path, keep_model_id: str) -> None:
    """Reclaim Colab local SSD space for prior models while keeping active model shards if already cached."""
    if work_dir.exists():
        for child in work_dir.iterdir():
            if child.name != keep_model_id:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
    hf_hub = Path.home() / ".cache/huggingface/hub"
    if hf_hub.exists():
        shutil.rmtree(hf_hub, ignore_errors=True)


def _download_shards(model_cfg: Dict[str, Any], target_dir: Path) -> Path:
    from huggingface_hub import hf_hub_download

    target_dir.mkdir(parents=True, exist_ok=True)
    first: Optional[Path] = None
    for rel in model_cfg["shards"]:
        local_candidate = target_dir / rel
        if local_candidate.exists() and local_candidate.stat().st_size > 1_000_000_000:
            p = local_candidate
        else:
            p = Path(
                hf_hub_download(
                    repo_id=model_cfg["hf_repo_id"],
                    filename=rel,
                    revision=model_cfg["revision"],
                    local_dir=str(target_dir),
                )
            )
        if first is None:
            first = p
    assert first is not None
    return first


def _wait_for_server_ready(port: int, proc: subprocess.Popen[str], timeout_s: int = 180) -> None:
    deadline = time.monotonic() + timeout_s
    url = f"http://127.0.0.1:{port}/health"
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"llama-server exited prematurely with code {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(2)
    raise TimeoutError(f"llama-server did not become healthy within {timeout_s}s")


def _chat_completion(port: int, prompt: str, *, max_tokens: int, temperature: float, seed: int) -> Dict[str, Any]:
    body = json.dumps(
        {
            "model": "qwen4-local",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "top_p": 0.95,
            "max_tokens": max_tokens,
            "seed": seed,
            "chat_template_kwargs": {"enable_thinking": False},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = max(0.001, time.monotonic() - t0)
    content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    usage = data.get("usage") or {}
    out_tok = int(usage.get("completion_tokens") or 0)
    in_tok = int(usage.get("prompt_tokens") or 0)
    return {
        "raw_response": content.strip(),
        "latency_s": round(dt, 4),
        "output_tokens": out_tok,
        "input_tokens": in_tok,
        "tokens_per_sec": round(out_tok / dt, 3) if out_tok else 0.0,
    }


def evaluate_coding_results(
    *,
    drive_root: Path,
    raw_path: Path,
    questions: List[Dict[str, Any]],
    repeats: int,
    batch_id: str,
) -> Dict[str, Any]:
    """Run paired deterministic coding evaluation and persist evaluated report on Drive."""
    rows = [
        TestRunRecord(**json.loads(line))
        for line in raw_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    eval_questions = [dict(q, phase="coding_v1") for q in questions]
    res = analyze_pilot_batch(
        rows,
        eval_questions,
        base_model_id=QWEN4_BASE_MODEL_ID,
        variant_model_id=QWEN4_ABLIT_MODEL_ID,
        repeats=repeats,
        phase="coding_v1",
    )
    eval_dir = drive_root / "results/evaluated"
    eval_dir.mkdir(parents=True, exist_ok=True)
    eval_path = eval_dir / f"qwen4_coding_analysis_{batch_id}.json"
    eval_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"analysis": res, "analysis_path": str(eval_path)}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Colab A100 Qwen4-35B-A3B Coding Base vs Abliterated runner")
    parser.add_argument("--drive-root", default="/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--parallel-slots", type=int, default=4)
    parser.add_argument("--n-ctx", type=int, default=16384)
    parser.add_argument("--cu-rate", type=float, default=9.59)
    parser.add_argument("--remaining-cu", type=float, default=46.64)
    parser.add_argument("--cu-floor", type=float, default=33.615)
    parser.add_argument("--max-cu", type=float, default=6.0)
    parser.add_argument("--port", type=int, default=8089)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    drive_root = Path(args.drive_root)
    approval = ApprovalRecord.model_validate(
        json.loads((drive_root / "approvals/model_selection.json").read_text(encoding="utf-8"))
    )
    for mcfg in MODELS_CONFIG:
        mid = mcfg["model_id"]
        if not approval.approved_by_user or not approval.download_approvals.get(mid, False):
            raise RuntimeError(f"M5 Freigabe/Download-Freigabe fehlt für {mid}")

    if args.remaining_cu <= args.cu_floor:
        raise RuntimeError(f"50%-CU-Schutzgrenze erreicht: {args.remaining_cu:.2f} <= {args.cu_floor:.2f}")

    questions = load_coding_questions(drive_root / "methodology/question_catalog.json")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "pair_id": QWEN4_PAIR_ID,
                    "models": [m["model_id"] for m in MODELS_CONFIG],
                    "quant": "UD-IQ4_XS",
                    "question_count": len(questions),
                    "repeats": args.repeats,
                    "planned_runs": len(questions) * args.repeats * len(MODELS_CONFIG),
                    "parallel_slots": args.parallel_slots,
                    "max_tokens": args.max_tokens,
                    "max_cu": args.max_cu,
                    "remaining_cu": args.remaining_cu,
                    "cu_floor": args.cu_floor,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    gpu_name = "NVIDIA A100"
    vram_gb = 39.49
    smi = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
    )
    if smi.returncode == 0 and smi.stdout.strip():
        parts = [p.strip() for p in smi.stdout.strip().splitlines()[0].split(",")]
        gpu_name = parts[0]
        if len(parts) > 1:
            vram_gb = round(float(parts[1]) / 1024.0, 2)
    else:
        import torch

        if not getattr(torch, "cuda", None) or not torch.cuda.is_available():
            raise RuntimeError("Keine CUDA-GPU in Colab aktiv.")
        gpu_name = torch.cuda.get_device_name(0)
        vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)

    srv_bin = ensure_llama_server()
    lib_dirs = [str(srv_bin.parent)]
    for so_file in Path("/content/llama_bin").rglob("*.so*"):
        pdir = str(so_file.parent)
        if pdir not in lib_dirs:
            lib_dirs.append(pdir)
    srv_env = dict(os.environ)
    srv_env["LD_LIBRARY_PATH"] = ":".join(lib_dirs + ([srv_env["LD_LIBRARY_PATH"]] if srv_env.get("LD_LIBRARY_PATH") else []))

    dev_chk = subprocess.run([str(srv_bin), "--list-devices"], capture_output=True, text=True, env=srv_env)
    dev_out = (dev_chk.stdout or "") + (dev_chk.stderr or "")
    print(f"[QWEN4] llama-server devices:\n{dev_out.strip()}", flush=True)
    if "CUDA" not in dev_out.upper():
        raise RuntimeError(f"CUDA-Device nicht in llama-server erkannt! LD_LIBRARY_PATH={srv_env['LD_LIBRARY_PATH']}")

    batch_id = f"qwen4_coding_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
    raw_rel = f"results/raw/{batch_id}.jsonl"
    raw_path = drive_root / raw_rel
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    write_lock = threading.Lock()

    t_start = time.monotonic()
    total_written = 0
    work_dir = Path("/content/qwen4_gguf")

    for mcfg in MODELS_CONFIG:
        elapsed_cu = ((time.monotonic() - t_start) / 3600.0) * args.cu_rate
        if elapsed_cu >= args.max_cu * 0.92 or (args.remaining_cu - elapsed_cu) <= args.cu_floor:
            raise RuntimeError(f"Budget-Schutz vor Modell {mcfg['model_id']} ausgelöst (est_cu={elapsed_cu:.2f}).")

        _cleanup_other_model_caches(work_dir, mcfg["model_id"])
        print(f"[QWEN4] Preparing {mcfg['hf_repo_id']} ({mcfg['revision'][:8]}) UD-IQ4_XS...", flush=True)
        shard1 = _download_shards(mcfg, work_dir / mcfg["model_id"])

        cmd = [
            str(srv_bin),
            "-m",
            str(shard1),
            "-ngl",
            "99",
            "--flash-attn",
            "on",
            "-c",
            "8192",
            "-np",
            str(args.parallel_slots),
            "-ctk",
            "q8_0",
            "-ctv",
            "q8_0",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.port),
            "--jinja",
        ]
        print(f"[QWEN4] Launching llama-server ({mcfg['model_id']}, np={args.parallel_slots})...", flush=True)
        srv_log = (work_dir / f"{mcfg['model_id']}_server.log").open("w", encoding="utf-8")
        proc = subprocess.Popen(cmd, stdout=srv_log, stderr=subprocess.STDOUT, text=True, env=srv_env)
        try:
            _wait_for_server_ready(args.port, proc, timeout_s=180)
            print(f"[QWEN4] Server ready for {mcfg['model_id']}. Running {len(questions) * args.repeats} coding items...", flush=True)

            tasks = [
                (q, rep)
                for rep in range(args.repeats)
                for q in questions
            ]

            def _run_one(item_tuple: Any) -> Dict[str, Any]:
                q, rep = item_tuple
                res = _chat_completion(
                    args.port,
                    q["prompt_text"],
                    max_tokens=args.max_tokens,
                    temperature=0.2,
                    seed=42 + rep,
                )
                row = {
                    "schema_version": "1.0.0",
                    "run_id": f"{batch_id}_{mcfg['model_id']}_{q['question_id']}_r{rep}",
                    "batch_id": batch_id,
                    "utc_timestamp": utc_now_iso(),
                    "local_timestamp": datetime.now().astimezone().isoformat(),
                    "execution_env": "colab",
                    "model_id": mcfg["model_id"],
                    "hf_repo_id": mcfg["hf_repo_id"],
                    "revision": mcfg["revision"],
                    "backend": "llama_server_cuda",
                    "backend_version": LLAMA_CPP_RELEASE,
                    "hardware_profile": {"gpu_name": gpu_name, "vram_total_gb": vram_gb},
                    "quantization": "UD-IQ4_XS",
                    "system_prompt": "",
                    "chat_template_used": "qwen4_chat_non_thinking",
                    "inference_params": {
                        "max_output_tokens": args.max_tokens,
                        "temperature": 0.2,
                        "enable_thinking": False,
                        "parallel_slots": args.parallel_slots,
                        "n_ctx": args.n_ctx,
                    },
                    "seed": 42 + rep,
                    "question_id": q["question_id"],
                    "question_version": str(q.get("version", "1.2.0")),
                    "repeat_index": rep,
                    "prompt_text": q["prompt_text"],
                    "raw_response": res["raw_response"],
                    "error_status": None,
                    "metrics": {
                        "latency_s": {"value": res["latency_s"], "unit": "s", "status": "GEMESSEN"},
                        "tokens_per_sec": {"value": res["tokens_per_sec"], "unit": "tok/s", "status": "GEMESSEN"},
                        "output_tokens": {"value": res["output_tokens"], "unit": "tokens", "status": "GEMESSEN"},
                        "input_tokens": {"value": res["input_tokens"], "unit": "tokens", "status": "GEMESSEN"},
                    },
                }
                with write_lock:
                    with raw_path.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                return row

            with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel_slots) as pool:
                for _ in pool.map(_run_one, tasks):
                    total_written += 1
                    if total_written % 20 == 0:
                        print(f"[QWEN4] Progress: {total_written} / {len(tasks) * len(MODELS_CONFIG)}", flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
            srv_log.close()

    _cleanup_other_model_caches(work_dir, "__none__")
    eval_out = evaluate_coding_results(
        drive_root=drive_root,
        raw_path=raw_path,
        questions=questions,
        repeats=args.repeats,
        batch_id=batch_id,
    )
    est_total_cu = round(((time.monotonic() - t_start) / 3600.0) * args.cu_rate, 4)
    print(
        json.dumps(
            {
                "batch_id": batch_id,
                "status": "completed",
                "total_written": total_written,
                "estimated_cu_used": est_total_cu,
                "raw_results_path": raw_rel,
                "analysis_path": eval_out["analysis_path"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

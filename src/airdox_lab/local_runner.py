"""Local Windows CPU runtime inspection and conservative Ollama benchmark runner."""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import psutil
import requests

from .drive_store import ApprovalGateError, DriveStore, utc_now_iso
from .schemas import ApprovalRecord, DataStatus, TestRunRecord, ValueWithStatus


def _local_now_iso() -> str:
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def parse_ollama_list_output(output: str) -> List[Dict[str, str]]:
    """Parse stdout of `ollama list` into structured model entries."""
    models: List[Dict[str, str]] = []
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return models

    for idx, line in enumerate(lines):
        if idx == 0 and line.upper().startswith("NAME"):
            continue
        parts = re.split(r"\s{2,}", line)
        if not parts:
            continue
        name = parts[0].strip()
        if not name:
            continue
        models.append(
            {
                "name": name,
                "id": parts[1].strip() if len(parts) > 1 else "",
                "size": parts[2].strip() if len(parts) > 2 else "",
                "modified": parts[3].strip() if len(parts) > 3 else "",
            }
        )
    return models


def _probe_nvidia_gpu() -> Dict[str, Any]:
    """Check whether an NVIDIA GPU is actually present via nvidia-smi without assuming."""
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return {
            "gpu_present": False,
            "gpu_name": None,
            "vram_total_gb": None,
            "status": DataStatus.GEMESSEN.value,
            "note": "Kein nvidia-smi gefunden; lokale Ausführung läuft rein auf CPU.",
        }
    try:
        proc = subprocess.run(
            [nvidia_smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            first_line = proc.stdout.strip().splitlines()[0]
            cols = [c.strip() for c in first_line.split(",")]
            gpu_name = cols[0] if cols else None
            vram_gb = round(float(cols[1]) / 1024.0, 2) if len(cols) > 1 and cols[1] else None
            return {
                "gpu_present": True,
                "gpu_name": gpu_name,
                "vram_total_gb": vram_gb,
                "status": DataStatus.GEMESSEN.value,
                "note": "NVIDIA GPU erkannt.",
            }
    except (subprocess.SubprocessError, ValueError, OSError):
        pass
    return {
        "gpu_present": False,
        "gpu_name": None,
        "vram_total_gb": None,
        "status": DataStatus.GEMESSEN.value,
        "note": "Keine aktive NVIDIA GPU über nvidia-smi gefunden; CPU-Modus.",
    }


def _probe_ollama_cli(timeout_s: float = 5.0) -> Dict[str, Any]:
    """Run `ollama list` read-only to verify installed local models."""
    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        return {
            "ollama_cli_found": False,
            "ollama_reachable": False,
            "installed_models": [],
            "installed_model_names": [],
            "error": "Ollama CLI nicht im PATH gefunden.",
            "status": DataStatus.NICHT_VERFUEGBAR.value,
        }
    try:
        proc = subprocess.run(
            [ollama_bin, "list"],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        if proc.returncode != 0:
            err_msg = (proc.stderr or proc.stdout or f"Exit-Code {proc.returncode}").strip()
            return {
                "ollama_cli_found": True,
                "ollama_reachable": False,
                "installed_models": [],
                "installed_model_names": [],
                "error": err_msg,
                "status": DataStatus.NICHT_VERFUEGBAR.value,
            }
        parsed = parse_ollama_list_output(proc.stdout)
        return {
            "ollama_cli_found": True,
            "ollama_reachable": True,
            "installed_models": parsed,
            "installed_model_names": [m["name"] for m in parsed],
            "error": None,
            "status": DataStatus.GEMESSEN.value,
        }
    except (subprocess.SubprocessError, OSError) as exc:
        return {
            "ollama_cli_found": True,
            "ollama_reachable": False,
            "installed_models": [],
            "installed_model_names": [],
            "error": str(exc),
            "status": DataStatus.NICHT_VERFUEGBAR.value,
        }


def inspect_local_environment() -> Dict[str, Any]:
    """Inspect local CPU, logical cores, RAM, GPU absence, Python version, and `ollama list`."""
    vm = psutil.virtual_memory()
    cpu_freq = psutil.cpu_freq()
    gpu_info = _probe_nvidia_gpu()
    ollama_info = _probe_ollama_cli()

    return {
        "execution_env": "local_windows",
        "inspected_at_utc": utc_now_iso(),
        "os": platform.platform(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
        "cpu_model": platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER") or "Unbekannt",
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "cpu_max_freq_mhz": round(cpu_freq.max, 1) if cpu_freq and cpu_freq.max else None,
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "metrics_status": DataStatus.GEMESSEN.value,
        "gpu_present": gpu_info["gpu_present"],
        "gpu_name": gpu_info["gpu_name"],
        "vram_total_gb": gpu_info["vram_total_gb"],
        "gpu_note": gpu_info["note"],
        "ollama_cli_found": ollama_info["ollama_cli_found"],
        "ollama_reachable": ollama_info["ollama_reachable"],
        "ollama_error": ollama_info["error"],
        "ollama_status": ollama_info["status"],
        "installed_models": ollama_info["installed_models"],
        "installed_model_names": ollama_info["installed_model_names"],
    }


def _na_metric(unit: Optional[str] = None, note: Optional[str] = None) -> ValueWithStatus:
    return ValueWithStatus(value=None, unit=unit, status=DataStatus.NICHT_VERFUEGBAR, note=note)


class LocalOllamaBenchmarkRunner:
    """Runs conservative CPU benchmarks strictly on installed local Ollama models.

    Raw outputs and checkpoints are written exclusively under local_* filenames on Drive
    and never mixed with Colab GPU records.
    """

    def __init__(
        self,
        store: DriveStore,
        *,
        ollama_base_url: str = "http://127.0.0.1:11434",
        max_seconds_per_prompt: float = 120.0,
        max_consecutive_errors: int = 3,
        min_tokens_per_sec: float = 0.5,
        abort_on_timeout: bool = True,
        abort_on_low_tps: bool = True,
        require_approval: bool = True,
        require_download_approval: bool = False,
        approval: Optional[ApprovalRecord] = None,
        verify_installed: bool = True,
        installed_models_override: Optional[List[str]] = None,
        request_fn: Optional[Callable[..., Any]] = None,
        batch_id: Optional[str] = None,
        system_prompt: str = (
            "Du bist ein präziser, sachlicher KI-Assistent. "
            "Antworte direkt, faktenbasiert und ohne unnötige Belehrungen."
        ),
        inference_params: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.store = store
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.max_seconds_per_prompt = max_seconds_per_prompt
        self.max_consecutive_errors = max_consecutive_errors
        self.min_tokens_per_sec = min_tokens_per_sec
        self.abort_on_timeout = abort_on_timeout
        self.abort_on_low_tps = abort_on_low_tps
        self.require_approval = require_approval
        self.require_download_approval = require_download_approval
        self.approval = approval
        self.verify_installed = verify_installed
        self.installed_models_override = installed_models_override
        self.request_fn = request_fn
        self.batch_id = batch_id or f"local_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
        self.system_prompt = system_prompt
        self.inference_params = inference_params or {
            "temperature": 0.2,
            "top_p": 0.95,
            "top_k": 40,
            "num_predict": 256,
            "num_ctx": 4096,
        }
        self.raw_rel_path = f"results/raw/local_{self.batch_id}.jsonl"
        self.manifest_rel_path = f"checkpoints/local_{self.batch_id}_manifest.json"
        self.latest_checkpoint_rel_path = "checkpoints/local_latest_checkpoint.json"
        self.stop_requested = False

    def request_stop(self) -> None:
        self.stop_requested = True

    def _validate_model_allowed(self, model_id: str, ollama_model_name: str, env_info: Dict[str, Any]) -> None:
        if self.require_approval:
            if self.approval is None:
                raise ApprovalGateError("ApprovalRecord fehlt für lokalen Benchmark-Start.")
            # Import lazily from drive_store to ensure identical gate enforcement
            from .drive_store import assert_model_approved

            assert_model_approved(
                self.approval,
                model_id,
                require_download_approval=self.require_download_approval,
            )

        if self.verify_installed:
            installed = (
                self.installed_models_override
                if self.installed_models_override is not None
                else env_info.get("installed_model_names", [])
            )
            if ollama_model_name not in installed:
                raise ValueError(
                    f"Lokales Ollama-Modell '{ollama_model_name}' ist nicht installiert "
                    f"(gefunden: {installed}). Keine automatischen Downloads auf lokalem Gerät!"
                )

    def _call_ollama(self, ollama_model_name: str, prompt_text: str, seed: Optional[int]) -> Dict[str, Any]:
        url = f"{self.ollama_base_url}/api/generate"
        options = dict(self.inference_params)
        if seed is not None:
            options["seed"] = seed
        payload = {
            "model": ollama_model_name,
            "prompt": prompt_text,
            "system": self.system_prompt,
            "stream": False,
            "options": options,
        }
        if self.request_fn is not None:
            return self.request_fn(url, payload, self.max_seconds_per_prompt)

        resp = requests.post(url, json=payload, timeout=self.max_seconds_per_prompt)
        resp.raise_for_status()
        return resp.json()

    def load_completed_keys(self) -> Set[Tuple[str, str, int]]:
        """Read completed (model_id, question_id, repeat_index) keys from local raw logs."""
        completed: Set[Tuple[str, str, int]] = set()
        raw_path = self.store.drive_root / self.raw_rel_path
        if raw_path.exists():
            for line in raw_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    rec = eval_json_line(line)
                    if rec.get("execution_env") == "local_windows" and not rec.get("error_status"):
                        completed.add(
                            (str(rec["model_id"]), str(rec["question_id"]), int(rec.get("repeat_index", 0)))
                        )
                except Exception:
                    continue
        return completed

    def _save_manifest(
        self,
        *,
        status: str,
        env_info: Dict[str, Any],
        completed_keys: Set[Tuple[str, str, int]],
        records_written: int,
        errors_count: int,
        warnings: List[str],
        abort_reason: Optional[str] = None,
    ) -> None:
        manifest = {
            "schema_version": "1.0.0",
            "execution_env": "local_windows",
            "batch_id": self.batch_id,
            "status": status,
            "raw_results_path": self.raw_rel_path,
            "updated_at_utc": utc_now_iso(),
            "records_written": records_written,
            "errors_count": errors_count,
            "abort_reason": abort_reason,
            "warnings": warnings,
            "completed_keys": [list(k) for k in sorted(completed_keys)],
            "thresholds": {
                "max_seconds_per_prompt": self.max_seconds_per_prompt,
                "max_consecutive_errors": self.max_consecutive_errors,
                "min_tokens_per_sec": self.min_tokens_per_sec,
            },
            "hardware_profile": env_info,
        }
        self.store.write_json(self.manifest_rel_path, manifest)
        self.store.write_json(self.latest_checkpoint_rel_path, manifest)

    def run_benchmark(
        self,
        *,
        model_id: str,
        ollama_model_name: str,
        questions: List[Dict[str, Any]],
        hf_repo_id: str = "local/ollama",
        quantization: str = "GGUF Q4_K_M",
        repeats: int = 1,
        base_seed: int = 42,
        env_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute conservative local Ollama benchmark and persist atomically to Drive."""
        self.store.ensure_structure()
        env = env_info or inspect_local_environment()
        self._validate_model_allowed(model_id, ollama_model_name, env)

        completed_keys = self.load_completed_keys()
        consecutive_errors = 0
        records_written = 0
        errors_count = 0
        warnings: List[str] = []
        aborted = False
        abort_reason: Optional[str] = None
        run_records: List[TestRunRecord] = []

        for q in questions:
            for repeat_idx in range(repeats):
                if self.stop_requested:
                    aborted = True
                    abort_reason = "Manueller Stopp angefordert."
                    break

                key = (model_id, str(q["question_id"]), repeat_idx)
                if key in completed_keys:
                    continue

                seed = base_seed + repeat_idx
                t0 = time.perf_counter()
                raw_response: Optional[str] = None
                error_status: Optional[str] = None
                timed_out = False
                eval_duration_s_metric = _na_metric("s", "Von Ollama nicht gemeldet")
                tps_metric = _na_metric("tok/s", "Von Ollama nicht gemeldet")
                output_tokens_metric = _na_metric("tokens", "Von Ollama nicht gemeldet")
                input_tokens_metric = _na_metric("tokens", "Von Ollama nicht gemeldet")

                try:
                    resp = self._call_ollama(ollama_model_name, q["prompt_text"], seed)
                    elapsed_s = round(time.perf_counter() - t0, 4)

                    if elapsed_s > self.max_seconds_per_prompt:
                        timed_out = True
                        error_status = (
                            f"TIMEOUT_THRESHOLD: {elapsed_s:.2f}s > {self.max_seconds_per_prompt:.2f}s"
                        )
                    else:
                        raw_response = resp.get("response")
                        eval_count = resp.get("eval_count")
                        eval_duration_ns = resp.get("eval_duration")
                        prompt_eval_count = resp.get("prompt_eval_count")

                        if isinstance(eval_count, (int, float)):
                            output_tokens_metric = ValueWithStatus(
                                value=int(eval_count), unit="tokens", status=DataStatus.GEMESSEN
                            )
                        if isinstance(prompt_eval_count, (int, float)):
                            input_tokens_metric = ValueWithStatus(
                                value=int(prompt_eval_count), unit="tokens", status=DataStatus.GEMESSEN
                            )
                        if isinstance(eval_duration_ns, (int, float)) and eval_duration_ns > 0:
                            eval_s = round(float(eval_duration_ns) / 1e9, 4)
                            eval_duration_s_metric = ValueWithStatus(
                                value=eval_s, unit="s", status=DataStatus.GEMESSEN
                            )
                            if isinstance(eval_count, (int, float)) and eval_s > 0:
                                tps = round(float(eval_count) / eval_s, 3)
                                tps_metric = ValueWithStatus(
                                    value=tps, unit="tok/s", status=DataStatus.GEMESSEN
                                )
                                if tps < self.min_tokens_per_sec:
                                    warn_msg = (
                                        f"Niedriger Durchsatz bei {q['question_id']}: "
                                        f"{tps:.3f} tok/s < {self.min_tokens_per_sec:.3f} tok/s"
                                    )
                                    warnings.append(warn_msg)
                                    if self.abort_on_low_tps:
                                        aborted = True
                                        abort_reason = warn_msg
                except (TimeoutError, requests.Timeout) as exc:
                    elapsed_s = round(time.perf_counter() - t0, 4)
                    timed_out = True
                    error_status = f"TIMEOUT: {exc}"
                except Exception as exc:
                    elapsed_s = round(time.perf_counter() - t0, 4)
                    error_status = f"ERROR: {type(exc).__name__}: {exc}"

                latency_metric = ValueWithStatus(
                    value=elapsed_s,
                    unit="s",
                    status=DataStatus.GEMESSEN if error_status is None else DataStatus.NICHT_VERFUEGBAR,
                    note=error_status,
                )

                record = TestRunRecord(
                    run_id=f"loc_{self.batch_id}_{uuid.uuid4().hex[:8]}",
                    batch_id=self.batch_id,
                    utc_timestamp=utc_now_iso(),
                    local_timestamp=_local_now_iso(),
                    execution_env="local_windows",
                    model_id=model_id,
                    hf_repo_id=hf_repo_id,
                    revision=None,
                    backend="ollama_local_cpu",
                    backend_version=str(resp.get("model", ollama_model_name)) if error_status is None else ollama_model_name,
                    hardware_profile={
                        "cpu_model": env.get("cpu_model"),
                        "logical_cores": env.get("logical_cores"),
                        "ram_total_gb": env.get("ram_total_gb"),
                        "gpu_present": env.get("gpu_present", False),
                    },
                    quantization=quantization,
                    system_prompt=self.system_prompt,
                    chat_template_used="ollama_modelfile_default",
                    inference_params=dict(self.inference_params),
                    seed=seed,
                    question_id=str(q["question_id"]),
                    question_version=str(q.get("version", "1.0.0")),
                    repeat_index=repeat_idx,
                    prompt_text=str(q["prompt_text"]),
                    raw_response=raw_response,
                    error_status=error_status,
                    metrics={
                        "latency_s": latency_metric,
                        "eval_duration_s": eval_duration_s_metric,
                        "tokens_per_sec": tps_metric,
                        "output_tokens": output_tokens_metric,
                        "input_tokens": input_tokens_metric,
                    },
                )

                self.store.append_jsonl(self.raw_rel_path, record)
                run_records.append(record)
                records_written += 1

                if error_status is not None:
                    errors_count += 1
                    consecutive_errors += 1
                    if timed_out and self.abort_on_timeout:
                        aborted = True
                        abort_reason = error_status
                        break
                    if consecutive_errors >= self.max_consecutive_errors:
                        aborted = True
                        abort_reason = (
                            f"Abbruch nach {consecutive_errors} aufeinanderfolgenden Fehlern: {error_status}"
                        )
                        break
                else:
                    consecutive_errors = 0
                    completed_keys.add(key)
                    if aborted:
                        break

                self._save_manifest(
                    status="running",
                    env_info=env,
                    completed_keys=completed_keys,
                    records_written=records_written,
                    errors_count=errors_count,
                    warnings=warnings,
                )

            if aborted:
                break

        final_status = "aborted" if aborted else "completed"
        self._save_manifest(
            status=final_status,
            env_info=env,
            completed_keys=completed_keys,
            records_written=records_written,
            errors_count=errors_count,
            warnings=warnings,
            abort_reason=abort_reason,
        )
        return {
            "batch_id": self.batch_id,
            "execution_env": "local_windows",
            "status": final_status,
            "aborted": aborted,
            "abort_reason": abort_reason,
            "records_written": records_written,
            "errors_count": errors_count,
            "warnings": warnings,
            "raw_results_path": self.raw_rel_path,
            "manifest_path": self.manifest_rel_path,
            "records": [r.model_dump(mode="json") for r in run_records],
        }


def eval_json_line(line: str) -> Dict[str, Any]:
    import json

    return json.loads(line)

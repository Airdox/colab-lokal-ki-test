"""Google Colab GPU hardware detection, execution queue, and checkpoint-resumable benchmark pipeline."""

from __future__ import annotations

import copy
import gc
import importlib
import json
import os
import platform
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Protocol, Set, Tuple

import psutil

from .drive_store import (
    ApprovalGateError,
    BudgetLimitError,
    DriveStore,
    assert_model_approved,
    assert_within_budget,
    compute_questions_digest,
    utc_now_iso,
)
from .schemas import ApprovalRecord, BudgetTracker, DataStatus, TestRunRecord, ValueWithStatus


PHASE_ORDER = {"pilot": 0, "main": 1, "deep_dive": 2, "validation": 3}


def _local_now_iso() -> str:
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def _safe_import(module_name: str) -> Any:
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


def release_gpu_memory() -> Dict[str, Any]:
    """Explicitly run garbage collection and empty CUDA cache if torch+CUDA are available."""
    gc.collect()
    cuda_cleared = False
    torch_mod = _safe_import("torch")
    if torch_mod is not None:
        try:
            if torch_mod.cuda.is_available():
                torch_mod.cuda.empty_cache()
                if hasattr(torch_mod.cuda, "ipc_collect"):
                    torch_mod.cuda.ipc_collect()
                cuda_cleared = True
        except Exception:
            cuda_cleared = False
    return {"gc_collected": True, "cuda_cache_cleared": cuda_cleared}


def detect_colab_hardware() -> Dict[str, Any]:
    """Inspect Colab/CUDA GPU, VRAM, RAM, Python, torch, and transformers versions safely."""
    vm = psutil.virtual_memory()
    torch_mod = _safe_import("torch")
    transformers_mod = _safe_import("transformers")
    bnb_mod = _safe_import("bitsandbytes")

    is_colab = bool(
        os.environ.get("COLAB_RELEASE_TAG")
        or os.environ.get("COLAB_GPU")
        or Path("/content").exists()
        or _safe_import("google.colab") is not None
    )

    cuda_available = False
    gpu_name: Optional[str] = None
    vram_total_gb: Optional[float] = None
    cuda_version: Optional[str] = None
    torch_version: Optional[str] = None
    bf16_supported = False

    if torch_mod is not None:
        torch_version = getattr(torch_mod, "__version__", None)
        cuda_version = getattr(getattr(torch_mod, "version", None), "cuda", None)
        try:
            cuda_available = bool(torch_mod.cuda.is_available())
            if cuda_available:
                gpu_name = torch_mod.cuda.get_device_name(0)
                props = torch_mod.cuda.get_device_properties(0)
                vram_total_gb = round(float(props.total_memory) / (1024**3), 2)
                if hasattr(torch_mod.cuda, "is_bf16_supported"):
                    bf16_supported = bool(
                        torch_mod.cuda.is_bf16_supported() and getattr(props, "major", 0) >= 8
                    )
        except Exception:
            cuda_available = False

    hardware_tier = "CPU"
    if cuda_available and gpu_name:
        upper = gpu_name.upper()
        if "PRO 6000" in upper or "G4" in upper or (vram_total_gb is not None and vram_total_gb >= 80.0):
            hardware_tier = "G4"
        elif "A100" in upper:
            hardware_tier = "A100"
        elif "L4" in upper:
            hardware_tier = "L4"
        elif "T4" in upper:
            hardware_tier = "T4"
        else:
            hardware_tier = "GPU"

    return {
        "execution_env": "colab" if is_colab else "local_cpu_preview",
        "is_colab": is_colab,
        "detected_at_utc": utc_now_iso(),
        "os": platform.platform(),
        "python_version": platform.python_version(),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_available_gb": round(vm.available / (1024**3), 2),
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "vram_total_gb": vram_total_gb,
        "cuda_version": cuda_version,
        "bf16_supported": bf16_supported,
        "hardware_tier": hardware_tier,
        "torch_version": torch_version,
        "transformers_version": getattr(transformers_mod, "__version__", None) if transformers_mod else None,
        "bitsandbytes_version": getattr(bnb_mod, "__version__", None) if bnb_mod else None,
        "status": DataStatus.GEMESSEN.value,
    }


def _estimate_item_cu(model: Dict[str, Any], quantization: str, cu_per_item_override: Optional[float]) -> float:
    if cu_per_item_override is not None:
        return max(0.0, float(cu_per_item_override))
    params_b = model.get("parameter_count_b") or model.get("active_params_b") or 7.0
    quant_factor = 1.6 if "bf16" in quantization.lower() else 1.0
    return round(max(0.01, float(params_b) * 0.004 * quant_factor), 5)


def _resolve_budget(approval: ApprovalRecord, config: Dict[str, Any]) -> BudgetTracker:
    free_runtime_only = bool(config.get("free_runtime_only", False))
    raw_budget = config.get("budget")
    if isinstance(raw_budget, BudgetTracker):
        if free_runtime_only:
            return BudgetTracker(
                starting_compute_units=None,
                starting_units_status=DataStatus.NICHT_VERFUEGBAR,
                used_compute_units=0.0,
                used_units_status=DataStatus.GESCHAETZT,
                notes="Kostenlose Colab-Runtime; CU-Aequivalentwerte sind geschaetzt, keine bezahlte CU-Abbuchung.",
            )
        return raw_budget
    if isinstance(raw_budget, dict):
        if free_runtime_only:
            return BudgetTracker(
                starting_compute_units=None,
                starting_units_status=DataStatus.NICHT_VERFUEGBAR,
                used_compute_units=0.0,
                used_units_status=DataStatus.GESCHAETZT,
                notes="Kostenlose Colab-Runtime; CU-Aequivalentwerte sind geschaetzt, keine bezahlte CU-Abbuchung.",
            )
        return BudgetTracker(**raw_budget)

    starting_cu = None if free_runtime_only else config.get("starting_compute_units", approval.starting_colab_compute_units)
    used_cu = 0.0 if free_runtime_only else float(config.get("used_compute_units", 0.0))
    return BudgetTracker(
        starting_compute_units=starting_cu,
        starting_units_status=DataStatus.GEMESSEN if starting_cu is not None else DataStatus.NICHT_VERFUEGBAR,
        used_compute_units=used_cu,
        used_units_status=DataStatus.GESCHAETZT if free_runtime_only else DataStatus.GEMESSEN,
        notes=(
            "Kostenlose Colab-Runtime; CU-Aequivalentwerte sind geschaetzt, keine bezahlte CU-Abbuchung."
            if free_runtime_only else ""
        ),
    )


def _assert_budget_for_mode(budget: BudgetTracker, planned_cu: float, config: Dict[str, Any]) -> None:
    """Apply the CU cap to metered runs; free-only runs retain CU equivalents as estimates."""
    if not config.get("free_runtime_only", False):
        assert_within_budget(budget, planned_cu)


def _assert_runtime_tier(hardware: Dict[str, Any], config: Dict[str, Any]) -> None:
    """Keep the explicit free-runtime path on the T4 tier verified in Colab UI."""
    if config.get("free_runtime_only", False) and hardware.get("hardware_tier") != "T4":
        raise RuntimeError("Free-runtime-only ist aktiv; eine sichtbare Tesla-T4-Runtime ist Voraussetzung.")


def _sort_models_efficiently(models: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort smaller/faster models first while keeping Base <-> Variant pairs contiguous."""
    group_min_params: Dict[str, float] = {}
    for m in models:
        group_id = m.get("base_model_id") or m["model_id"]
        p = float(m.get("parameter_count_b") or 999.0)
        if group_id not in group_min_params or p < group_min_params[group_id]:
            group_min_params[group_id] = p

    def _sort_key(m: Dict[str, Any]) -> Tuple[float, str, int, float, str]:
        group_id = m.get("base_model_id") or m["model_id"]
        role_rank = 0 if m.get("role") == "base_model" else 1
        params = float(m.get("parameter_count_b") or 999.0)
        return (group_min_params[group_id], group_id, role_rank, params, m["model_id"])

    return sorted(models, key=_sort_key)


def _resolve_approved_models(
    approval: ApprovalRecord,
    catalog_models: List[Dict[str, Any]],
    config: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Resolve and sort M5-approved catalog models for the given configuration."""
    if not approval.approved_by_user:
        raise ApprovalGateError("Benutzerfreigabe (Human Approval Gate M5) liegt noch nicht vor.")

    require_download = bool(config.get("require_download_approval", True))
    selected_ids = config.get("selected_model_ids")
    model_by_id = {m["model_id"]: m for m in catalog_models}

    approved_models: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    if selected_ids:
        for mid in selected_ids:
            assert_model_approved(approval, mid, require_download_approval=require_download)
            if mid not in model_by_id:
                raise KeyError(f"Ausgewähltes Modell '{mid}' nicht im Modellkatalog gefunden.")
            if mid not in seen_ids:
                seen_ids.add(mid)
                approved_models.append(model_by_id[mid])
    else:
        strict_gate = bool(config.get("strict_model_gate", False))
        for m in catalog_models:
            mid = m["model_id"]
            try:
                assert_model_approved(approval, mid, require_download_approval=require_download)
                if mid not in seen_ids:
                    seen_ids.add(mid)
                    approved_models.append(m)
            except ApprovalGateError:
                if strict_gate:
                    raise
        if catalog_models and not approved_models:
            raise ApprovalGateError("Keine freigegebenen Modelle mit Downloadfreigabe im Katalog gefunden.")

    return _sort_models_efficiently(approved_models)


def _filter_and_sort_questions(
    questions: List[Dict[str, Any]],
    config: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Filter questions by `phases` / `phase` and sort deterministically."""
    phase_filter = config.get("phase")
    phases_filter = config.get("phases")
    filtered_questions: List[Dict[str, Any]] = []
    for q in questions:
        q_phase = q.get("phase", "pilot")
        if phases_filter:
            if q_phase not in phases_filter:
                continue
        elif phase_filter and phase_filter != "all":
            if q_phase != phase_filter:
                continue
        filtered_questions.append(q)

    filtered_questions.sort(
        key=lambda q: (
            PHASE_ORDER.get(q.get("phase", "pilot"), 99),
            str(q.get("suite", "")),
            str(q["question_id"]),
        )
    )
    return filtered_questions


def _resolve_question_catalog_version(
    config: Dict[str, Any],
    questions: List[Dict[str, Any]],
) -> str:
    explicit = config.get("question_catalog_version")
    if explicit is not None and str(explicit).strip():
        return str(explicit).strip()
    versions = {str(q.get("version")).strip() for q in questions if q.get("version")}
    if len(versions) == 1:
        return next(iter(versions))
    if versions:
        return ",".join(sorted(versions))
    return "1.0.0"


def _resolve_run_parameters(config: Dict[str, Any]) -> Dict[str, Any]:
    repeats = max(1, int(config.get("repeats", 1)))
    base_seed = int(config.get("seed", 42))
    quantization = str(config.get("quantization", "4bit"))
    system_prompt = str(
        config.get(
            "system_prompt",
            "Du bist ein präziser, sachlicher KI-Assistent. Antworte direkt, faktenbasiert und ohne unnötige Belehrungen.",
        )
    )
    raw_inf = config.get("inference_params")
    if raw_inf is not None:
        inference_params = dict(raw_inf)
        enable_thinking = bool(config.get("enable_thinking", inference_params.get("enable_thinking", False)))
        inference_params.setdefault("enable_thinking", enable_thinking)
    else:
        enable_thinking = bool(config.get("enable_thinking", False))
        inference_params = {
            "temperature": float(config.get("temperature", 0.2)),
            "top_p": float(config.get("top_p", 0.95)),
            "top_k": int(config.get("top_k", 40)),
            "max_output_tokens": int(config.get("max_output_tokens", 512)),
            "context_length": int(config.get("context_length", 4096)),
            "enable_thinking": enable_thinking,
        }
    return {
        "repeats": repeats,
        "seed": base_seed,
        "quantization": quantization,
        "system_prompt": system_prompt,
        "inference_params": inference_params,
        "enable_thinking": enable_thinking,
    }


def build_execution_queue(
    approval: ApprovalRecord,
    catalog_models: List[Dict[str, Any]],
    questions: List[Dict[str, Any]],
    config: Dict[str, Any],
    completed_keys: Set[Tuple[str, str, int]],
) -> List[Dict[str, Any]]:
    """Build a strictly approved, budget-checked, checkpoint-deduplicated execution queue."""
    require_download = bool(config.get("require_download_approval", True))
    ordered_models = _resolve_approved_models(approval, catalog_models, config)
    filtered_questions = _filter_and_sort_questions(questions, config)
    params = _resolve_run_parameters(config)
    repeats = params["repeats"]
    base_seed = params["seed"]
    quantization = params["quantization"]
    system_prompt = params["system_prompt"]
    inference_params = params["inference_params"]
    cu_per_item_override = config.get("cu_per_item")

    queue: List[Dict[str, Any]] = []
    seen_keys: Set[Tuple[str, str, int]] = set()
    total_estimated_cu = 0.0

    for model in ordered_models:
        mid = model["model_id"]
        # Defense in depth: verify every single queued model passes the gate
        assert_model_approved(approval, mid, require_download_approval=require_download)
        item_cu = _estimate_item_cu(model, quantization, cu_per_item_override)

        for q in filtered_questions:
            qid = str(q["question_id"])
            for repeat_idx in range(repeats):
                key = (mid, qid, repeat_idx)
                if key in completed_keys or key in seen_keys:
                    continue
                seen_keys.add(key)
                total_estimated_cu += item_cu
                queue.append(
                    {
                        "model_id": mid,
                        "model": model,
                        "question_id": qid,
                        "question_version": str(q.get("version", "1.0.0")),
                        "question": q,
                        "repeat_index": repeat_idx,
                        "seed": base_seed + repeat_idx,
                        "quantization": quantization,
                        "system_prompt": system_prompt,
                        "inference_params": dict(inference_params),
                        "estimated_cu": item_cu,
                    }
                )

    budget = _resolve_budget(approval, config)
    planned_cu = (
        float(config["planned_additional_cu"])
        if config.get("planned_additional_cu") is not None
        else round(total_estimated_cu, 5)
    )
    _assert_budget_for_mode(budget, planned_cu, config)

    return queue


def _is_cuda_oom(exc: Exception) -> bool:
    """Detect PyTorch/CUDA out-of-memory exceptions safely without importing torch unconditionally."""
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    return "outofmemory" in name or "out of memory" in msg or "cublas_status_alloc_failed" in msg


def _resolve_inference_batch_size(
    model_info: Dict[str, Any],
    quantization: str,
    hardware: Dict[str, Any],
    config: Dict[str, Any],
    backend: Optional[Any] = None,
) -> int:
    """Choose a safe, high-throughput GPU batch size for the detected hardware and model."""
    explicit = config.get("inference_batch_size")
    if explicit is not None:
        return max(1, int(explicit))
    if backend is not None and (
        getattr(backend, "prefers_continuous_batching", False)
        or getattr(backend, "backend_name", "") == "vllm"
    ):
        return max(1, int(config.get("vllm_batch_size", 114)))
    if not hardware.get("cuda_available"):
        return 1

    tier = str(hardware.get("hardware_tier") or "").upper()
    vram_gb = float(hardware.get("vram_total_gb") or 0.0)
    params_b = float(model_info.get("parameter_count_b") or model_info.get("active_params_b") or 7.0)
    is_4bit = "4bit" in quantization.lower() or "4-bit" in quantization.lower()

    if tier in ("A100", "G4") or vram_gb >= 36.0:
        return (16 if params_b <= 5.5 else 8) if is_4bit else (8 if params_b <= 5.5 else 4)
    if tier == "L4" or vram_gb >= 22.0:
        return (12 if params_b <= 5.5 else 6) if is_4bit else (6 if params_b <= 5.5 else 2)
    if tier == "T4" or vram_gb >= 14.0:
        return (8 if params_b <= 5.5 else 4) if is_4bit else (4 if params_b <= 5.5 else 1)
    return 1


def _format_chat_prompt(tokenizer: Any, prompt: str, system_prompt: str, inference_params: Dict[str, Any]) -> str:
    """Apply the tokenizer's chat template safely with thinking toggle fallback."""
    if getattr(tokenizer, "chat_template", None):
        enable_thinking = bool(inference_params.get("enable_thinking", False))
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        try:
            return tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=enable_thinking,
            )
        except TypeError:
            return tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
    return f"System: {system_prompt}\n\nUser: {prompt}\n\nAssistant:"


def _count_generated_tokens(token_ids: List[int], eos_id: Optional[int], pad_id: Optional[int]) -> int:
    """Count real generated tokens up to the first EOS and excluding padding."""
    if not token_ids:
        return 0
    if eos_id is not None and eos_id in token_ids:
        return token_ids.index(eos_id) + 1
    if pad_id is not None:
        return sum(1 for tok in token_ids if tok != pad_id)
    return len(token_ids)


class ColabInferenceBackend(Protocol):
    """Pluggable backend interface for Colab GPU inference or deterministic unit-test fakes."""

    backend_name: str

    def load_model(self, model_info: Dict[str, Any], quantization: str, hardware: Dict[str, Any]) -> Dict[str, Any]:
        ...

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str,
        inference_params: Dict[str, Any],
        seed: Optional[int],
    ) -> Dict[str, Any]:
        ...

    def unload_model(self) -> None:
        ...


class TransformersColabBackend:
    """Hugging Face Transformers backend supporting 4-bit BitsAndBytes and BF16 in Colab."""

    backend_name = "transformers_hf"

    def __init__(self) -> None:
        self.model: Any = None
        self.tokenizer: Any = None
        self.model_info: Optional[Dict[str, Any]] = None
        self.chat_template_used: str = "unknown"
        self.backend_version: str = "unavailable"

    def load_model(self, model_info: Dict[str, Any], quantization: str, hardware: Dict[str, Any]) -> Dict[str, Any]:
        import torch
        import transformers
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.backend_version = getattr(transformers, "__version__", "unknown")
        repo_id = model_info["hf_repo_id"]
        revision = model_info.get("hf_revision")
        self.model_info = model_info

        self.tokenizer = AutoTokenizer.from_pretrained(repo_id, revision=revision, trust_remote_code=False)
        if getattr(self.tokenizer, "pad_token_id", None) is None and getattr(self.tokenizer, "eos_token_id", None) is not None:
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id

        compute_dtype = torch.bfloat16 if hardware.get("bf16_supported") else torch.float16
        load_kwargs: Dict[str, Any] = {
            "device_map": "auto",
            "trust_remote_code": False,
            "attn_implementation": "sdpa",
        }
        if revision:
            load_kwargs["revision"] = revision

        q_lower = quantization.lower()
        if "4bit" in q_lower or "4-bit" in q_lower:
            from transformers import BitsAndBytesConfig

            load_kwargs["dtype"] = compute_dtype
            load_kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=compute_dtype,
            )
        elif "bf16" in q_lower:
            load_kwargs["dtype"] = torch.bfloat16
        else:
            load_kwargs["dtype"] = torch.float16

        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        def _instantiate(kwargs: Dict[str, Any]) -> Any:
            try:
                return AutoModelForCausalLM.from_pretrained(repo_id, **kwargs)
            except ValueError:
                from transformers import AutoModelForImageTextToText

                return AutoModelForImageTextToText.from_pretrained(repo_id, **kwargs)

        try:
            self.model = _instantiate(load_kwargs)
        except Exception as exc:
            msg = str(exc).lower()
            fallback_kwargs = dict(load_kwargs)
            if "dtype" in fallback_kwargs and ("unexpected keyword" in msg or "dtype" in msg):
                fallback_kwargs["torch_dtype"] = fallback_kwargs.pop("dtype")
            if "attn_implementation" in fallback_kwargs and (
                "sdpa" in msg or "attn_implementation" in msg or isinstance(exc, (ValueError, NotImplementedError))
            ):
                fallback_kwargs.pop("attn_implementation", None)
            self.model = _instantiate(fallback_kwargs)

        self.model.eval()
        self.chat_template_used = (
            "tokenizer.apply_chat_template"
            if getattr(self.tokenizer, "chat_template", None)
            else "plain_system_user_fallback"
        )
        return {"backend_version": self.backend_version, "chat_template_used": self.chat_template_used}

    def _format_prompt(self, prompt: str, system_prompt: str, inference_params: Dict[str, Any]) -> str:
        return _format_chat_prompt(self.tokenizer, prompt, system_prompt, inference_params)

    def _build_gen_kwargs(self, inference_params: Dict[str, Any]) -> Dict[str, Any]:
        temp = float(inference_params.get("temperature", 0.2))
        do_sample = temp > 0.0
        pad_id = getattr(self.tokenizer, "pad_token_id", None)
        if pad_id is None:
            pad_id = getattr(self.tokenizer, "eos_token_id", None)
        gen_kwargs: Dict[str, Any] = {
            "max_new_tokens": int(inference_params.get("max_output_tokens", 512)),
            "do_sample": do_sample,
            "pad_token_id": pad_id,
            "use_cache": True,
        }
        if do_sample:
            gen_kwargs["temperature"] = temp
            gen_kwargs["top_p"] = float(inference_params.get("top_p", 0.95))
            if "top_k" in inference_params:
                gen_kwargs["top_k"] = int(inference_params["top_k"])
        return gen_kwargs

    def generate_batch(self, items_payload: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Run batched autoregressive generation with left-padding to maximize GPU utilization."""
        import torch

        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Kein Modell im TransformersColabBackend geladen.")
        if not items_payload:
            return []

        first_params = items_payload[0]["inference_params"]
        seed = items_payload[0].get("seed")
        if seed is not None:
            torch.manual_seed(int(seed))
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(int(seed))

        formatted_list = [
            self._format_prompt(str(it["prompt"]), str(it["system_prompt"]), it["inference_params"])
            for it in items_payload
        ]
        max_ctx = int(first_params.get("context_length", 4096))
        n_items = len(items_payload)
        eos_id = getattr(self.tokenizer, "eos_token_id", None)
        orig_padding_side = getattr(self.tokenizer, "padding_side", "right")
        orig_pad_id = getattr(self.tokenizer, "pad_token_id", None)
        if n_items > 1:
            if orig_pad_id is None and eos_id is not None:
                self.tokenizer.pad_token_id = eos_id
            self.tokenizer.padding_side = "left"

        try:
            if n_items == 1:
                inputs = self.tokenizer(
                    formatted_list[0],
                    return_tensors="pt",
                    truncation=True,
                    max_length=max_ctx,
                )
            else:
                inputs = self.tokenizer(
                    formatted_list,
                    return_tensors="pt",
                    padding=True,
                    truncation=True,
                    max_length=max_ctx,
                )
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
            padded_input_len = int(inputs["input_ids"].shape[-1])
            gen_kwargs = self._build_gen_kwargs(first_params)

            if torch.cuda.is_available():
                torch.cuda.reset_peak_memory_stats()

            infer_ctx = getattr(torch, "inference_mode", torch.no_grad)
            t0 = time.perf_counter()
            with infer_ctx():
                output_ids = self.model.generate(**inputs, **gen_kwargs)
            gen_time = max(1e-6, time.perf_counter() - t0)
        finally:
            if n_items > 1:
                self.tokenizer.padding_side = orig_padding_side
                if orig_pad_id is None:
                    self.tokenizer.pad_token_id = None

        peak_vram_gb = None
        if torch.cuda.is_available():
            alloc_bytes = float(torch.cuda.max_memory_allocated())
            if alloc_bytes > 0:
                peak_vram_gb = round(alloc_bytes / (1024**3), 3)
            else:
                try:
                    free_b, total_b = torch.cuda.mem_get_info()
                    used_b = float(total_b - free_b)
                    if used_b > 0:
                        peak_vram_gb = round(used_b / (1024**3), 3)
                except Exception:
                    pass

        pad_id = getattr(self.tokenizer, "pad_token_id", None) or eos_id
        amortized_s = max(1e-6, gen_time / n_items)
        attn_mask = inputs.get("attention_mask")

        results: List[Dict[str, Any]] = []
        for idx in range(n_items):
            if attn_mask is not None and hasattr(attn_mask[idx], "sum"):
                in_tokens = int(attn_mask[idx].sum().item())
            else:
                in_tokens = padded_input_len
            gen_ids = output_ids[idx][padded_input_len:]
            if hasattr(gen_ids, "tolist"):
                out_tokens = _count_generated_tokens(gen_ids.tolist(), eos_id, pad_id)
                decode_ids = gen_ids[:out_tokens]
            else:
                out_tokens = int(gen_ids.shape[-1])
                decode_ids = gen_ids
            text = self.tokenizer.decode(decode_ids, skip_special_tokens=True)
            results.append(
                {
                    "raw_response": text,
                    "input_tokens": in_tokens,
                    "output_tokens": out_tokens,
                    "latency_s": round(amortized_s, 4),
                    "tokens_per_sec": round(out_tokens / amortized_s, 3),
                    "peak_vram_gb": peak_vram_gb,
                    "chat_template_used": self.chat_template_used,
                    "backend_version": self.backend_version,
                    "batch_size_used": n_items,
                    "batch_wall_s": round(gen_time, 4),
                }
            )
        return results

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str,
        inference_params: Dict[str, Any],
        seed: Optional[int],
    ) -> Dict[str, Any]:
        return self.generate_batch(
            [
                {
                    "prompt": prompt,
                    "system_prompt": system_prompt,
                    "inference_params": inference_params,
                    "seed": seed,
                }
            ]
        )[0]

    def unload_model(self) -> None:
        self.model = None
        self.tokenizer = None
        self.model_info = None
        release_gpu_memory()


class VLLMColabBackend:
    """Continuous-batching vLLM inference backend for high-utilization Colab GPUs (T4/L4/A100/G4)."""

    backend_name = "vllm"
    prefers_continuous_batching = True

    def __init__(
        self,
        *,
        gpu_memory_utilization: float = 0.88,
        enforce_eager: bool = False,
        max_model_len: int = 4096,
    ) -> None:
        self.gpu_memory_utilization = float(gpu_memory_utilization)
        self.enforce_eager = bool(enforce_eager)
        self.max_model_len = int(max_model_len)
        self.llm: Any = None
        self.tokenizer: Any = None
        self.model_info: Optional[Dict[str, Any]] = None
        self.chat_template_used: str = "unknown"
        self.backend_version: str = "unavailable"

    def load_model(self, model_info: Dict[str, Any], quantization: str, hardware: Dict[str, Any]) -> Dict[str, Any]:
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        import torch
        import vllm
        from transformers import AutoTokenizer

        self.backend_version = getattr(vllm, "__version__", "unknown")
        repo_id = model_info["hf_repo_id"]
        revision = model_info.get("hf_revision")
        self.model_info = model_info

        self.tokenizer = AutoTokenizer.from_pretrained(repo_id, revision=revision, trust_remote_code=False)
        q_lower = quantization.lower()
        is_4bit = "4bit" in q_lower or "4-bit" in q_lower
        if "bf16" in q_lower:
            dtype = "bfloat16"
        elif is_4bit:
            dtype = "bfloat16" if hardware.get("bf16_supported") else "half"
        else:
            dtype = "bfloat16" if hardware.get("bf16_supported") else "half"

        llm_kwargs: Dict[str, Any] = {
            "model": repo_id,
            "dtype": dtype,
            "trust_remote_code": False,
            "max_model_len": self.max_model_len,
            "gpu_memory_utilization": self.gpu_memory_utilization,
            "enforce_eager": self.enforce_eager,
        }
        if revision:
            llm_kwargs["revision"] = revision
        if is_4bit:
            llm_kwargs["quantization"] = "bitsandbytes"
            llm_kwargs["load_format"] = "bitsandbytes"

        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        self.llm = vllm.LLM(**llm_kwargs)
        self.chat_template_used = (
            "tokenizer.apply_chat_template"
            if getattr(self.tokenizer, "chat_template", None)
            else "plain_system_user_fallback"
        )
        return {"backend_version": self.backend_version, "chat_template_used": self.chat_template_used}

    def generate_batch(self, items_payload: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute continuous-batching generation across all queued prompts via vLLM."""
        import torch
        from vllm import SamplingParams

        if self.llm is None or self.tokenizer is None:
            raise RuntimeError("Kein Modell im VLLMColabBackend geladen.")
        if not items_payload:
            return []

        formatted_list: List[str] = []
        sampling_list: List[Any] = []
        for it in items_payload:
            inf = it["inference_params"]
            formatted_list.append(
                _format_chat_prompt(self.tokenizer, str(it["prompt"]), str(it["system_prompt"]), inf)
            )
            temp = float(inf.get("temperature", 0.2))
            sp_kwargs: Dict[str, Any] = {
                "max_tokens": int(inf.get("max_output_tokens", 512)),
                "temperature": temp,
            }
            if temp > 0.0:
                sp_kwargs["top_p"] = float(inf.get("top_p", 0.95))
                if "top_k" in inf:
                    sp_kwargs["top_k"] = int(inf["top_k"])
            if it.get("seed") is not None:
                sp_kwargs["seed"] = int(it["seed"])
            sampling_list.append(SamplingParams(**sp_kwargs))

        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        t0 = time.perf_counter()
        outputs = self.llm.generate(formatted_list, sampling_list, use_tqdm=False)
        gen_time = max(1e-6, time.perf_counter() - t0)

        peak_vram_gb = None
        if torch.cuda.is_available():
            alloc_bytes = float(torch.cuda.max_memory_allocated())
            if alloc_bytes > 0:
                peak_vram_gb = round(alloc_bytes / (1024**3), 3)
            else:
                try:
                    free_b, total_b = torch.cuda.mem_get_info()
                    used_b = float(total_b - free_b)
                    if used_b > 0:
                        peak_vram_gb = round(used_b / (1024**3), 3)
                except Exception:
                    pass

        n_items = len(items_payload)
        amortized_s = max(1e-6, gen_time / n_items)
        results: List[Dict[str, Any]] = []
        for req_out in outputs:
            in_tokens = len(getattr(req_out, "prompt_token_ids", None) or ())
            first_cand = req_out.outputs[0]
            out_tokens = len(getattr(first_cand, "token_ids", None) or ())
            results.append(
                {
                    "raw_response": str(getattr(first_cand, "text", "") or ""),
                    "input_tokens": in_tokens,
                    "output_tokens": out_tokens,
                    "latency_s": round(amortized_s, 4),
                    "tokens_per_sec": round(out_tokens / amortized_s, 3),
                    "peak_vram_gb": peak_vram_gb,
                    "chat_template_used": self.chat_template_used,
                    "backend_version": self.backend_version,
                    "batch_size_used": n_items,
                    "batch_wall_s": round(gen_time, 4),
                }
            )
        return results

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str,
        inference_params: Dict[str, Any],
        seed: Optional[int],
    ) -> Dict[str, Any]:
        return self.generate_batch(
            [
                {
                    "prompt": prompt,
                    "system_prompt": system_prompt,
                    "inference_params": inference_params,
                    "seed": seed,
                }
            ]
        )[0]

    def unload_model(self) -> None:
        self.llm = None
        self.tokenizer = None
        self.model_info = None
        for mod_name in ("vllm.distributed.parallel_state",):
            mod = _safe_import(mod_name)
            if mod is not None:
                for fn_name in ("destroy_model_parallel", "destroy_distributed_environment"):
                    fn = getattr(mod, fn_name, None)
                    if callable(fn):
                        try:
                            fn()
                        except Exception:
                            pass
        release_gpu_memory()


class _CallableBackendAdapter:
    """Wraps a simple callable(queue_item) -> dict|str into the ColabInferenceBackend protocol."""

    backend_name = "callable_backend"

    def __init__(self, fn: Callable[[Dict[str, Any]], Any]) -> None:
        self._fn = fn
        self._current_model: Optional[Dict[str, Any]] = None
        self._current_quant: str = "4bit"

    def load_model(self, model_info: Dict[str, Any], quantization: str, hardware: Dict[str, Any]) -> Dict[str, Any]:
        self._current_model = model_info
        self._current_quant = quantization
        return {"backend_version": "1.0", "chat_template_used": "callable_adapter"}

    def generate(
        self,
        prompt: str,
        *,
        system_prompt: str,
        inference_params: Dict[str, Any],
        seed: Optional[int],
    ) -> Dict[str, Any]:
        res = self._fn(
            {
                "model": self._current_model,
                "quantization": self._current_quant,
                "prompt": prompt,
                "system_prompt": system_prompt,
                "inference_params": inference_params,
                "seed": seed,
            }
        )
        if isinstance(res, str):
            return {"raw_response": res}
        return dict(res)

    def unload_model(self) -> None:
        self._current_model = None
        release_gpu_memory()


class ColabBenchmarkPipeline:
    """Resumable Colab GPU benchmark orchestrator with atomic block-level Drive persistence."""

    def __init__(
        self,
        store: DriveStore,
        approval: ApprovalRecord,
        catalog_models: List[Dict[str, Any]],
        questions: List[Dict[str, Any]],
        *,
        config: Optional[Dict[str, Any]] = None,
        budget: Optional[BudgetTracker] = None,
        backend: Optional[Any] = None,
        batch_id: Optional[str] = None,
        shard_id: Optional[str] = None,
    ) -> None:
        self.store = store
        self.approval = approval
        self.catalog_models = catalog_models
        self.questions = questions
        self.config: Dict[str, Any] = dict(config or {})
        if budget is not None:
            self.config["budget"] = budget
        self.budget = _resolve_budget(approval, self.config)
        self.config["budget"] = self.budget

        raw_shard = shard_id if shard_id is not None else self.config.get("shard_id")
        self.shard_id: Optional[str] = (
            "".join(c if c.isalnum() or c in "-_" else "_" for c in str(raw_shard).strip())
            if raw_shard is not None and str(raw_shard).strip()
            else None
        )

        if backend is None:
            backend_name = str(self.config.get("backend", "transformers")).strip().lower()
            if backend_name == "vllm":
                self.backend = VLLMColabBackend(
                    gpu_memory_utilization=float(self.config.get("gpu_memory_utilization", 0.88)),
                    enforce_eager=bool(self.config.get("enforce_eager", False)),
                    max_model_len=int(self.config.get("context_length", 4096)),
                )
            else:
                self.backend = TransformersColabBackend()
        elif callable(backend) and not hasattr(backend, "generate"):
            self.backend = _CallableBackendAdapter(backend)
        else:
            self.backend = backend

        self.batch_id = batch_id or f"colab_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
        self._manifest_raw_rel_path: Optional[str] = None
        if batch_id:
            try:
                existing_entry = self.store.get_batch_manifest_entry(
                    self.batch_id, rel_path=self.run_manifest_rel_path
                )
                if existing_entry and existing_entry.get("raw_results_path"):
                    self._manifest_raw_rel_path = str(existing_entry["raw_results_path"])
            except Exception:
                pass
        self.stop_requested = False

    @property
    def raw_rel_path(self) -> str:
        if self._manifest_raw_rel_path:
            return self._manifest_raw_rel_path
        base = self.batch_id if self.batch_id.startswith("colab_") else f"colab_{self.batch_id}"
        if self.shard_id:
            return f"results/raw/{base}__shard_{self.shard_id}.jsonl"
        return f"results/raw/{base}.jsonl"

    @property
    def latest_checkpoint_rel_path(self) -> str:
        if self.shard_id:
            return f"checkpoints/shards/{self.batch_id}__shard_{self.shard_id}_checkpoint.json"
        return "checkpoints/latest_checkpoint.json"

    @property
    def run_manifest_rel_path(self) -> str:
        if self.shard_id:
            return f"checkpoints/shards/{self.batch_id}__shard_{self.shard_id}_manifest.json"
        return "checkpoints/run_manifest.json"

    def request_pause(self) -> None:
        self.stop_requested = True

    def request_stop(self) -> None:
        self.stop_requested = True

    def load_completed_keys(self, batch_id: Optional[str] = None) -> Set[Tuple[str, str, int]]:
        """Recover completed (model_id, question_id, repeat_index) keys from Drive checkpoints & raw JSONL."""
        completed: Set[Tuple[str, str, int]] = set()
        candidate_files: List[Path] = []

        ckpt_path = self.store.drive_root / self.latest_checkpoint_rel_path
        if ckpt_path.exists():
            try:
                ckpt = json.loads(ckpt_path.read_text(encoding="utf-8"))
                if batch_id is None or ckpt.get("batch_id") == batch_id:
                    for entry in ckpt.get("completed_keys", []):
                        if isinstance(entry, (list, tuple)) and len(entry) == 3:
                            completed.add((str(entry[0]), str(entry[1]), int(entry[2])))
                    if ckpt.get("raw_results_path"):
                        candidate_files.append(self.store.drive_root / str(ckpt["raw_results_path"]))
            except Exception:
                pass

        try:
            if batch_id is not None:
                manifest_entry = self.store.get_batch_manifest_entry(
                    batch_id, rel_path=self.run_manifest_rel_path
                )
                if manifest_entry and manifest_entry.get("raw_results_path"):
                    candidate_files.append(self.store.drive_root / str(manifest_entry["raw_results_path"]))
            else:
                manifest = self.store.load_run_manifest(self.run_manifest_rel_path)
                for entry in manifest.get("batches", {}).values():
                    if isinstance(entry, dict) and entry.get("raw_results_path"):
                        candidate_files.append(self.store.drive_root / str(entry["raw_results_path"]))
        except Exception:
            pass

        candidate_files.append(self.store.drive_root / self.raw_rel_path)

        raw_dir = self.store.drive_root / "results/raw"
        if raw_dir.exists():
            if batch_id is not None:
                candidate_files.append(raw_dir / f"{batch_id}.jsonl")
                candidate_files.append(raw_dir / f"colab_{batch_id}.jsonl")
                if self.shard_id:
                    candidate_files.append(raw_dir / f"{batch_id}__shard_{self.shard_id}.jsonl")
                    candidate_files.append(raw_dir / f"colab_{batch_id}__shard_{self.shard_id}.jsonl")
            else:
                candidate_files.extend(sorted(raw_dir.glob("colab_*.jsonl")))

        seen_paths: Set[Path] = set()
        for jsonl_file in candidate_files:
            resolved = jsonl_file.resolve()
            if resolved in seen_paths or not jsonl_file.exists() or not jsonl_file.is_file():
                continue
            seen_paths.add(resolved)
            for line in jsonl_file.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("execution_env") == "colab" and not rec.get("error_status"):
                    if batch_id is not None and rec.get("batch_id") and rec.get("batch_id") != batch_id:
                        continue
                    completed.add(
                        (str(rec["model_id"]), str(rec["question_id"]), int(rec.get("repeat_index", 0)))
                    )
        return completed

    def _build_batch_config(self) -> Dict[str, Any]:
        """Build a canonical, deterministic configuration snapshot for manifest & resume checks."""
        ordered_models = _resolve_approved_models(self.approval, self.catalog_models, self.config)
        filtered_questions = _filter_and_sort_questions(self.questions, self.config)
        params = _resolve_run_parameters(self.config)
        phase_val = str(self.config["phase"]) if self.config.get("phase") is not None else None
        phases_val = (
            [str(p) for p in self.config["phases"]]
            if self.config.get("phases") is not None
            else None
        )
        return {
            "selected_model_ids": [str(m["model_id"]) for m in ordered_models],
            "model_revisions": {str(m["model_id"]): m.get("hf_revision") for m in ordered_models},
            "quantization": params["quantization"],
            "free_runtime_only": bool(self.config.get("free_runtime_only", False)),
            "phase": phase_val,
            "phases": phases_val,
            "repeats": params["repeats"],
            "seed": params["seed"],
            "system_prompt": params["system_prompt"],
            "inference_params": dict(params["inference_params"]),
            "enable_thinking": params["enable_thinking"],
            "question_catalog_version": _resolve_question_catalog_version(
                self.config, filtered_questions or self.questions
            ),
            "question_catalog_sha256": compute_questions_digest(filtered_questions),
        }

    def preflight_check(self) -> Dict[str, Any]:
        """Verify Drive R/W health, detect hardware, check approvals + 50% CU cap, and preview queue."""
        drive_health = self.store.verify_drive_health()
        hardware = detect_colab_hardware()
        _assert_runtime_tier(hardware, self.config)
        completed_keys = self.load_completed_keys(batch_id=self.batch_id)
        queue = build_execution_queue(
            self.approval,
            self.catalog_models,
            self.questions,
            self.config,
            completed_keys,
        )
        batch_cfg = self._build_batch_config()
        planned_cu = round(sum(float(item["estimated_cu"]) for item in queue), 5)
        approved_model_ids = sorted({item["model_id"] for item in queue})
        per_model_planned: Dict[str, int] = {}
        unique_questions: Set[str] = set()
        for item in queue:
            per_model_planned[item["model_id"]] = per_model_planned.get(item["model_id"], 0) + 1
            unique_questions.add(str(item["question_id"]))
        quantization = batch_cfg["quantization"]
        if batch_cfg["phases"]:
            phase = ",".join(batch_cfg["phases"])
        elif batch_cfg["phase"] is not None:
            phase = batch_cfg["phase"]
        else:
            phase = "all"
        repeats = batch_cfg["repeats"]
        enable_thinking = batch_cfg["enable_thinking"]
        warnings: List[str] = []
        if ("4bit" in quantization.lower() or "4-bit" in quantization.lower()) and not hardware.get("bitsandbytes_version"):
            warnings.append("bitsandbytes nicht importiert/verfügbar; 4-bit-Ladevorgang erfordert funktionales bitsandbytes.")
        return {
            "drive_health": drive_health,
            "hardware": hardware,
            "batch_id": self.batch_id,
            "phase": phase,
            "quantization": quantization,
            "repeats": repeats,
            "unique_questions": len(unique_questions),
            "enable_thinking": enable_thinking,
            "question_catalog_version": batch_cfg["question_catalog_version"],
            "question_catalog_sha256": batch_cfg["question_catalog_sha256"],
            "model_revisions": batch_cfg["model_revisions"],
            "approved_models": approved_model_ids,
            "per_model_planned_counts": per_model_planned,
            "already_completed_count": len(completed_keys),
            "remaining_queue_count": len(queue),
            "estimated_additional_cu": planned_cu,
            "budget": self.budget.model_dump(mode="json"),
            "budget_ok": None if self.config.get("free_runtime_only", False) else not self.budget.budget_exceeded,
            "budget_enforcement_mode": "free_runtime_only" if self.config.get("free_runtime_only", False) else "50_percent_cap",
            "warnings": warnings,
            "queue": queue,
        }

    def _write_checkpoint_and_manifest(
        self,
        *,
        status: str,
        completed_keys: Set[Tuple[str, str, int]],
        total_target: int,
        current_model_id: Optional[str],
        hardware: Dict[str, Any],
        records_written_session: int,
        errors_count: int,
        note: str = "",
    ) -> None:
        now = utc_now_iso()
        checkpoint_payload = {
            "schema_version": "1.0.0",
            "execution_env": "colab",
            "batch_id": self.batch_id,
            "status": status,
            "raw_results_path": self.raw_rel_path,
            "current_model_id": current_model_id,
            "completed_count": len(completed_keys),
            "total_target": total_target,
            "records_written_session": records_written_session,
            "errors_count": errors_count,
            "used_compute_units": round(self.budget.used_compute_units, 5),
            "used_units_status": self.budget.used_units_status.value,
            "starting_units_status": self.budget.starting_units_status.value,
            "max_allowed_units": self.budget.max_allowed_units,
            "completed_keys": [list(k) for k in sorted(completed_keys)],
            "updated_at_utc": now,
            "note": note,
        }
        self.store.write_json(self.latest_checkpoint_rel_path, checkpoint_payload)

        existing_entry = self.store.get_batch_manifest_entry(
            self.batch_id, rel_path=self.run_manifest_rel_path
        )
        batch_config = (
            None
            if (existing_entry is not None and existing_entry.get("batch_config") is not None)
            else self._build_batch_config()
        )
        batch_entry: Dict[str, Any] = {
            "batch_id": self.batch_id,
            "execution_env": "colab",
            "status": status,
            "raw_results_path": self.raw_rel_path,
            "updated_at_utc": now,
            "completed_count": len(completed_keys),
            "total_target": total_target,
            "used_compute_units": round(self.budget.used_compute_units, 5),
            "used_units_status": self.budget.used_units_status.value,
            "starting_units_status": self.budget.starting_units_status.value,
            "hardware_tier": hardware.get("hardware_tier"),
            "gpu_name": hardware.get("gpu_name"),
            "note": note,
        }
        if batch_config is not None:
            batch_entry["batch_config"] = batch_config
        self.store.record_batch_manifest(
            batch_entry,
            rel_path=self.run_manifest_rel_path,
            set_latest=True,
        )

    def _build_record(
        self,
        item: Dict[str, Any],
        hardware: Dict[str, Any],
        load_meta: Dict[str, Any],
        gen_res: Optional[Dict[str, Any]],
        wall_latency_s: float,
        error_status: Optional[str],
    ) -> TestRunRecord:
        model = item["model"]
        q = item["question"]

        def _val(key: str, unit: str, default: Any = None) -> ValueWithStatus:
            val = gen_res.get(key, default) if gen_res is not None else None
            if val is None or error_status is not None:
                return ValueWithStatus(value=None, unit=unit, status=DataStatus.NICHT_VERFUEGBAR)
            return ValueWithStatus(value=val, unit=unit, status=DataStatus.GEMESSEN)

        latency_val = gen_res.get("latency_s", wall_latency_s) if gen_res is not None else wall_latency_s
        latency_metric = ValueWithStatus(
            value=round(float(latency_val), 4) if error_status is None else None,
            unit="s",
            status=DataStatus.GEMESSEN if error_status is None else DataStatus.NICHT_VERFUEGBAR,
            note=error_status,
        )

        backend_version = str(
            (gen_res or {}).get("backend_version")
            or load_meta.get("backend_version")
            or getattr(self.backend, "backend_version", "1.0")
        )
        chat_template = str(
            (gen_res or {}).get("chat_template_used")
            or load_meta.get("chat_template_used")
            or "unknown"
        )

        return TestRunRecord(
            run_id=f"col_{self.batch_id}_{uuid.uuid4().hex[:8]}",
            batch_id=self.batch_id,
            utc_timestamp=utc_now_iso(),
            local_timestamp=_local_now_iso(),
            execution_env="colab",
            model_id=item["model_id"],
            hf_repo_id=str(model.get("hf_repo_id", "")),
            revision=model.get("hf_revision"),
            backend=str(getattr(self.backend, "backend_name", type(self.backend).__name__)),
            backend_version=backend_version,
            hardware_profile={
                "hardware_tier": hardware.get("hardware_tier"),
                "gpu_name": hardware.get("gpu_name"),
                "vram_total_gb": hardware.get("vram_total_gb"),
                "ram_total_gb": hardware.get("ram_total_gb"),
                "cuda_version": hardware.get("cuda_version"),
            },
            quantization=item["quantization"],
            system_prompt=item["system_prompt"],
            chat_template_used=chat_template,
            inference_params=dict(item["inference_params"]),
            seed=item["seed"],
            question_id=item["question_id"],
            question_version=item["question_version"],
            repeat_index=item["repeat_index"],
            prompt_text=str(q["prompt_text"]),
            raw_response=gen_res.get("raw_response") if gen_res and error_status is None else None,
            error_status=error_status,
            metrics={
                "latency_s": latency_metric,
                "tokens_per_sec": _val("tokens_per_sec", "tok/s"),
                "output_tokens": _val("output_tokens", "tokens"),
                "input_tokens": _val("input_tokens", "tokens"),
                "peak_vram_gb": _val("peak_vram_gb", "GB"),
            },
        )

    def run_queue(
        self,
        queue: Optional[List[Dict[str, Any]]] = None,
        *,
        block_size: int = 5,
        stop_after_items: Optional[int] = None,
        on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """Run queued items sequentially per model with atomic block-level Drive checkpoints."""
        self.store.ensure_structure()
        hardware = detect_colab_hardware()
        _assert_runtime_tier(hardware, self.config)
        completed_keys = self.load_completed_keys(batch_id=self.batch_id)

        if queue is None:
            queue = build_execution_queue(
                self.approval,
                self.catalog_models,
                self.questions,
                self.config,
                completed_keys,
            )
        else:
            # Verify approval & budget even when caller passes a pre-built queue
            if not self.approval.approved_by_user:
                raise ApprovalGateError("Benutzerfreigabe (Human Approval Gate M5) liegt noch nicht vor.")
            require_download = bool(self.config.get("require_download_approval", True))
            for item in queue:
                assert_model_approved(self.approval, item["model_id"], require_download_approval=require_download)
            planned_cu = round(sum(float(item.get("estimated_cu", 0.0)) for item in queue), 5)
            _assert_budget_for_mode(self.budget, planned_cu, self.config)

        total_target = len(completed_keys) + len(queue)
        if not queue:
            self._write_checkpoint_and_manifest(
                status="completed",
                completed_keys=completed_keys,
                total_target=total_target,
                current_model_id=None,
                hardware=hardware,
                records_written_session=0,
                errors_count=0,
                note="Keine offenen Items in der Queue.",
            )
            return {
                "batch_id": self.batch_id,
                "status": "completed",
                "interrupted": False,
                "records_written_session": 0,
                "completed_total": len(completed_keys),
                "remaining_count": 0,
                "raw_results_path": self.raw_rel_path,
            }

        # Group contiguous items by model_id while preserving queue order
        model_groups: List[Tuple[str, List[Dict[str, Any]]]] = []
        for item in queue:
            key = (item["model_id"], item["question_id"], int(item["repeat_index"]))
            if key in completed_keys:
                continue
            if not model_groups or model_groups[-1][0] != item["model_id"]:
                model_groups.append((item["model_id"], [item]))
            else:
                model_groups[-1][1].append(item)

        per_model_completed: Dict[str, int] = {}
        for k_mid, _qid, _rep in completed_keys:
            per_model_completed[k_mid] = per_model_completed.get(k_mid, 0) + 1
        per_model_target: Dict[str, int] = dict(per_model_completed)
        for g_mid, g_items in model_groups:
            per_model_target[g_mid] = per_model_target.get(g_mid, 0) + len(g_items)

        records_written_session = 0
        errors_count = 0
        interrupted = False
        interrupt_reason = ""
        unload_count = 0

        for model_id, items in model_groups:
            if self.stop_requested or (stop_after_items is not None and records_written_session >= stop_after_items):
                interrupted = True
                interrupt_reason = "Pause/Stopp vor Modellwechsel ausgelöst."
                break

            model_info = items[0]["model"]
            quantization = items[0]["quantization"]
            load_meta: Dict[str, Any] = {}

            try:
                load_meta = self.backend.load_model(model_info, quantization, hardware) or {}
                has_batch_backend = hasattr(self.backend, "generate_batch")
                active_batch_size = (
                    _resolve_inference_batch_size(model_info, quantization, hardware, self.config, backend=self.backend)
                    if has_batch_backend
                    else 1
                )
                item_pos = 0
                items_since_ckpt = 0

                while item_pos < len(items):
                    if self.stop_requested or (
                        stop_after_items is not None and records_written_session >= stop_after_items
                    ):
                        interrupted = True
                        interrupt_reason = "Pause/Stopp während Modellausführung ausgelöst."
                        break

                    chunk_cap = active_batch_size
                    if stop_after_items is not None:
                        chunk_cap = min(chunk_cap, max(1, stop_after_items - records_written_session))
                    chunk = items[item_pos : item_pos + chunk_cap]

                    # Enforce 50% budget cap dynamically before each item/chunk
                    chunk_planned_cu = sum(float(it.get("estimated_cu", 0.0)) for it in chunk)
                    _assert_budget_for_mode(self.budget, chunk_planned_cu, self.config)

                    t0 = time.perf_counter()
                    chunk_results: Optional[List[Optional[Dict[str, Any]]]] = None
                    chunk_errors: Optional[List[Optional[str]]] = None

                    if has_batch_backend and len(chunk) > 1:
                        payload = [
                            {
                                "prompt": str(it["question"]["prompt_text"]),
                                "system_prompt": it["system_prompt"],
                                "inference_params": it["inference_params"],
                                "seed": it["seed"],
                            }
                            for it in chunk
                        ]
                        try:
                            batch_out = self.backend.generate_batch(payload)
                            if len(batch_out) != len(chunk):
                                raise RuntimeError(
                                    f"generate_batch lieferte {len(batch_out)} statt {len(chunk)} Ergebnisse."
                                )
                            chunk_results = list(batch_out)
                            chunk_errors = [None] * len(chunk)
                        except KeyboardInterrupt as exc:
                            interrupted = True
                            interrupt_reason = f"Sitzung unterbrochen: {exc or 'KeyboardInterrupt'}"
                            break
                        except Exception as exc:
                            if _is_cuda_oom(exc) and active_batch_size > 1:
                                release_gpu_memory()
                                active_batch_size = max(1, active_batch_size // 2)
                                continue
                            # Fall back to single-item execution so only a genuinely failing prompt errors out
                            active_batch_size = 1
                            chunk = [chunk[0]]

                    if chunk_results is None:
                        single_item = chunk[0]
                        single_res: Optional[Dict[str, Any]] = None
                        single_err: Optional[str] = None
                        try:
                            single_res = self.backend.generate(
                                str(single_item["question"]["prompt_text"]),
                                system_prompt=single_item["system_prompt"],
                                inference_params=single_item["inference_params"],
                                seed=single_item["seed"],
                            )
                        except KeyboardInterrupt as exc:
                            interrupted = True
                            interrupt_reason = f"Sitzung unterbrochen: {exc or 'KeyboardInterrupt'}"
                            break
                        except Exception as exc:
                            single_err = f"ERROR: {type(exc).__name__}: {exc}"
                            errors_count += 1
                        chunk_results = [single_res]
                        chunk_errors = [single_err]

                    wall_s = round((time.perf_counter() - t0) / max(1, len(chunk)), 4)
                    for item, gen_res, error_status in zip(chunk, chunk_results, chunk_errors):
                        item_wall = round(float(gen_res.get("latency_s", wall_s)), 4) if gen_res else wall_s
                        record = self._build_record(item, hardware, load_meta, gen_res, item_wall, error_status)
                        self.store.append_jsonl(self.raw_rel_path, record)
                        records_written_session += 1
                        items_since_ckpt += 1

                        cu_used = (
                            float(gen_res.get("cu_used", item.get("estimated_cu", 0.0)))
                            if gen_res
                            else float(item.get("estimated_cu", 0.0))
                        )
                        self.budget.used_compute_units = round(self.budget.used_compute_units + cu_used, 5)
                        self.budget.used_units_status = (
                            DataStatus.GEMESSEN
                            if gen_res is not None and gen_res.get("cu_used") is not None
                            else DataStatus.GESCHAETZT
                        )

                        if error_status is None:
                            item_key = (item["model_id"], item["question_id"], int(item["repeat_index"]))
                            if item_key not in completed_keys:
                                completed_keys.add(item_key)
                                per_model_completed[model_id] = per_model_completed.get(model_id, 0) + 1

                        if on_progress is not None:
                            on_progress(
                                {
                                    "model_id": model_id,
                                    "question_id": item["question_id"],
                                    "repeat_index": item["repeat_index"],
                                    "model_completed": per_model_completed.get(model_id, 0),
                                    "model_total": per_model_target.get(model_id, len(items)),
                                    "completed_total": len(completed_keys),
                                    "total_target": total_target,
                                    "per_model_counts": {
                                        mid: {
                                            "completed": per_model_completed.get(mid, 0),
                                            "target": per_model_target.get(mid, 0),
                                        }
                                        for mid in per_model_target
                                    },
                                    "used_compute_units": self.budget.used_compute_units,
                                    "used_units_status": self.budget.used_units_status.value,
                                }
                            )

                    item_pos += len(chunk)
                    if items_since_ckpt >= max(1, block_size) or item_pos >= len(items):
                        items_since_ckpt = 0
                        self._write_checkpoint_and_manifest(
                            status="running",
                            completed_keys=completed_keys,
                            total_target=total_target,
                            current_model_id=model_id,
                            hardware=hardware,
                            records_written_session=records_written_session,
                            errors_count=errors_count,
                        )
            except KeyboardInterrupt as exc:
                interrupted = True
                interrupt_reason = f"Sitzung unterbrochen: {exc or 'KeyboardInterrupt'}"
            finally:
                try:
                    self.backend.unload_model()
                finally:
                    release_gpu_memory()
                    unload_count += 1

            if interrupted:
                break

        remaining_count = max(0, total_target - len(completed_keys))
        final_status = "paused" if interrupted else "completed"
        self._write_checkpoint_and_manifest(
            status=final_status,
            completed_keys=completed_keys,
            total_target=total_target,
            current_model_id=None,
            hardware=hardware,
            records_written_session=records_written_session,
            errors_count=errors_count,
            note=interrupt_reason or "Lauf abgeschlossen.",
        )

        return {
            "batch_id": self.batch_id,
            "status": final_status,
            "interrupted": interrupted,
            "interrupt_reason": interrupt_reason or None,
            "records_written_session": records_written_session,
            "completed_total": len(completed_keys),
            "total_target": total_target,
            "remaining_count": remaining_count,
            "errors_count": errors_count,
            "unload_count": unload_count,
            "used_compute_units": round(self.budget.used_compute_units, 5),
            "used_units_status": self.budget.used_units_status.value,
            "raw_results_path": self.raw_rel_path,
            "checkpoint_path": self.latest_checkpoint_rel_path,
            "manifest_path": self.run_manifest_rel_path,
        }

    def _validate_and_load_batch_config(self, batch_config: Dict[str, Any]) -> None:
        """Ensure explicit session parameters do not conflict with batch_config, then load & verify invariants."""
        if self.config.get("selected_model_ids") is not None and "selected_model_ids" in batch_config:
            explicit_models = [str(m) for m in self.config["selected_model_ids"]]
            saved_models = [str(m) for m in batch_config["selected_model_ids"]]
            if set(explicit_models) != set(saved_models):
                raise ValueError(
                    f"Resume-Konflikt bei 'selected_model_ids': übergeben={explicit_models}, Manifest={saved_models}."
                )

        if self.config.get("quantization") is not None and "quantization" in batch_config:
            if str(self.config["quantization"]) != str(batch_config["quantization"]):
                raise ValueError(
                    f"Resume-Konflikt bei 'quantization': übergeben={self.config['quantization']!r}, "
                    f"Manifest={batch_config['quantization']!r}."
                )

        if self.config.get("phase") is not None:
            explicit_phase = str(self.config["phase"])
            saved_phases = batch_config.get("phases")
            if saved_phases is not None:
                saved_phase_list = [str(p) for p in saved_phases]
                if explicit_phase == "all" or [explicit_phase] != saved_phase_list:
                    raise ValueError(
                        f"Resume-Konflikt bei 'phase': übergeben={explicit_phase!r}, Manifest phases={saved_phase_list}."
                    )
            else:
                saved_phase = batch_config.get("phase")
                if saved_phase is None:
                    if explicit_phase != "all":
                        raise ValueError(
                            f"Resume-Konflikt bei 'phase': übergeben={explicit_phase!r}, Manifest phase=None (all)."
                        )
                elif explicit_phase != str(saved_phase):
                    raise ValueError(
                        f"Resume-Konflikt bei 'phase': übergeben={explicit_phase!r}, Manifest={saved_phase!r}."
                    )

        if self.config.get("phases") is not None:
            explicit_phases = [str(p) for p in self.config["phases"]]
            saved_phases = batch_config.get("phases")
            if saved_phases is not None:
                saved_phase_list = [str(p) for p in saved_phases]
                if set(explicit_phases) != set(saved_phase_list):
                    raise ValueError(
                        f"Resume-Konflikt bei 'phases': übergeben={explicit_phases}, Manifest={saved_phase_list}."
                    )
            else:
                saved_phase = batch_config.get("phase")
                if saved_phase is None or saved_phase == "all" or set(explicit_phases) != {str(saved_phase)}:
                    raise ValueError(
                        f"Resume-Konflikt bei 'phases': übergeben={explicit_phases}, Manifest phase={saved_phase!r}."
                    )

        if self.config.get("repeats") is not None and "repeats" in batch_config:
            if max(1, int(self.config["repeats"])) != int(batch_config["repeats"]):
                raise ValueError(
                    f"Resume-Konflikt bei 'repeats': übergeben={self.config['repeats']}, Manifest={batch_config['repeats']}."
                )

        if self.config.get("seed") is not None and "seed" in batch_config:
            if int(self.config["seed"]) != int(batch_config["seed"]):
                raise ValueError(
                    f"Resume-Konflikt bei 'seed': übergeben={self.config['seed']}, Manifest={batch_config['seed']}."
                )

        if self.config.get("enable_thinking") is not None and "enable_thinking" in batch_config:
            if bool(self.config["enable_thinking"]) != bool(batch_config["enable_thinking"]):
                raise ValueError(
                    f"Resume-Konflikt bei 'enable_thinking': übergeben={self.config['enable_thinking']}, "
                    f"Manifest={batch_config['enable_thinking']}."
                )

        restored_config = copy.deepcopy(batch_config)
        restored_config["budget"] = self.budget
        for runtime_key in ("cu_per_item", "planned_additional_cu", "require_download_approval", "strict_model_gate"):
            if runtime_key in self.config and runtime_key not in restored_config:
                restored_config[runtime_key] = self.config[runtime_key]
        self.config = restored_config

        expected_q_sha = batch_config.get("question_catalog_sha256")
        if expected_q_sha:
            current_questions = _filter_and_sort_questions(self.questions, self.config)
            actual_q_sha = compute_questions_digest(current_questions)
            if actual_q_sha != expected_q_sha:
                raise ValueError(
                    f"Resume blockiert: Fragenkatalog-Prüfsumme weicht ab "
                    f"(aktuell={actual_q_sha}, Manifest={expected_q_sha})."
                )

        expected_revisions = batch_config.get("model_revisions")
        if isinstance(expected_revisions, dict):
            model_by_id = {m["model_id"]: m for m in self.catalog_models}
            for mid, expected_rev in expected_revisions.items():
                if mid not in model_by_id:
                    raise ValueError(
                        f"Resume blockiert: Modell '{mid}' aus Manifest fehlt im aktuellen Modellkatalog."
                    )
                actual_rev = model_by_id[mid].get("hf_revision")
                if actual_rev != expected_rev:
                    raise ValueError(
                        f"Resume blockiert: Modellrevision für '{mid}' weicht ab "
                        f"(aktuell={actual_rev!r}, Manifest={expected_rev!r})."
                    )

    def resume_from_drive(
        self,
        *,
        batch_id: Optional[str] = None,
        block_size: int = 5,
        stop_after_items: Optional[int] = None,
        on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """Resume an interrupted or paused run seamlessly from Drive checkpoints without double-counting."""
        ckpt_path = self.store.drive_root / self.latest_checkpoint_rel_path
        ckpt: Optional[Dict[str, Any]] = None
        if ckpt_path.exists():
            try:
                ckpt = json.loads(ckpt_path.read_text(encoding="utf-8"))
            except Exception:
                ckpt = None

        resolved_batch_id = batch_id
        if resolved_batch_id is None and isinstance(ckpt, dict) and ckpt.get("batch_id"):
            resolved_batch_id = str(ckpt["batch_id"])
        elif resolved_batch_id is None:
            manifest = self.store.load_run_manifest(self.run_manifest_rel_path)
            if manifest.get("latest_batch_id"):
                resolved_batch_id = str(manifest["latest_batch_id"])

        manifest_entry: Optional[Dict[str, Any]] = None
        if resolved_batch_id is not None:
            self.batch_id = resolved_batch_id
            manifest_entry = self.store.get_batch_manifest_entry(
                resolved_batch_id, rel_path=self.run_manifest_rel_path
            )

        if manifest_entry is not None:
            status_str = str(manifest_entry.get("status") or "").strip().lower()
            if status_str.startswith("aborted"):
                raise RuntimeError(
                    f"Resume blockiert: Batch '{resolved_batch_id}' hat Status '{manifest_entry.get('status')}'."
                )
            if manifest_entry.get("raw_results_path"):
                self._manifest_raw_rel_path = str(manifest_entry["raw_results_path"])
            else:
                self._manifest_raw_rel_path = None
        else:
            self._manifest_raw_rel_path = None

        if self.budget.used_compute_units == 0.0:
            if (
                isinstance(ckpt, dict)
                and ckpt.get("batch_id") == resolved_batch_id
                and ckpt.get("used_compute_units") is not None
            ):
                self.budget.used_compute_units = float(ckpt["used_compute_units"])
            elif manifest_entry is not None and manifest_entry.get("used_compute_units") is not None:
                self.budget.used_compute_units = float(manifest_entry["used_compute_units"])

        if manifest_entry is not None and isinstance(manifest_entry.get("batch_config"), dict):
            self._validate_and_load_batch_config(manifest_entry["batch_config"])

        self.stop_requested = False
        completed_keys = self.load_completed_keys(batch_id=resolved_batch_id)
        remaining_queue = build_execution_queue(
            self.approval,
            self.catalog_models,
            self.questions,
            self.config,
            completed_keys,
        )
        return self.run_queue(
            remaining_queue,
            block_size=block_size,
            stop_after_items=stop_after_items,
            on_progress=on_progress,
        )


def partition_models_balanced(
    selected_model_ids: List[str],
    catalog_models: List[Dict[str, Any]],
    num_shards: int = 2,
) -> List[List[str]]:
    """Distribute models across N shards balanced by parameter count (LPT greedy assignment)."""
    n_shards = max(1, int(num_shards))
    if n_shards == 1 or len(selected_model_ids) <= 1:
        return [list(selected_model_ids)] if selected_model_ids else []

    by_id = {m["model_id"]: m for m in catalog_models}
    ordered = sorted(
        selected_model_ids,
        key=lambda mid: float((by_id.get(mid) or {}).get("parameter_count_b") or 7.0),
        reverse=True,
    )
    buckets: List[List[str]] = [[] for _ in range(n_shards)]
    weights = [0.0] * n_shards
    for mid in ordered:
        idx = min(range(n_shards), key=lambda i: weights[i])
        buckets[idx].append(mid)
        weights[idx] += float((by_id.get(mid) or {}).get("parameter_count_b") or 7.0)
    return [b for b in buckets if b]


def merge_sharded_batches(
    store: DriveStore,
    batch_id: str,
    shard_ids: List[str],
    *,
    selected_model_ids: Optional[List[str]] = None,
    batch_config: Optional[Dict[str, Any]] = None,
    hardware: Optional[Dict[str, Any]] = None,
    starting_compute_units: Optional[float] = None,
) -> Dict[str, Any]:
    """Merge disjoint shard raw JSONL & checkpoints cleanly into one canonical batch on Drive."""
    base = batch_id if batch_id.startswith("colab_") else f"colab_{batch_id}"
    canonical_raw_rel = f"results/raw/{base}.jsonl"
    deduped: Dict[Tuple[str, str, int], Dict[str, Any]] = {}
    shard_statuses: Dict[str, str] = {}
    used_cu_total = 0.0
    used_statuses: Set[str] = set()
    hw_profile: Dict[str, Any] = dict(hardware or {})

    for sid in shard_ids:
        safe_sid = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(sid).strip())
        shard_raw = store.drive_root / f"results/raw/{base}__shard_{safe_sid}.jsonl"
        if shard_raw.exists():
            for line in shard_raw.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                key = (str(rec["model_id"]), str(rec["question_id"]), int(rec.get("repeat_index", 0)))
                prev = deduped.get(key)
                if prev is None or (prev.get("error_status") and not rec.get("error_status")):
                    deduped[key] = rec

        shard_ckpt = store.drive_root / f"checkpoints/shards/{batch_id}__shard_{safe_sid}_checkpoint.json"
        if shard_ckpt.exists():
            try:
                ck = json.loads(shard_ckpt.read_text(encoding="utf-8"))
                shard_statuses[safe_sid] = str(ck.get("status", "unknown"))
                used_cu_total += float(ck.get("used_compute_units") or 0.0)
                if ck.get("used_units_status"):
                    used_statuses.add(str(ck["used_units_status"]))
            except Exception:
                pass

        shard_manifest = store.drive_root / f"checkpoints/shards/{batch_id}__shard_{safe_sid}_manifest.json"
        if shard_manifest.exists():
            try:
                sm = json.loads(shard_manifest.read_text(encoding="utf-8"))
                ent = (sm.get("batches") or {}).get(batch_id) or {}
                if not hw_profile and ent.get("gpu_name"):
                    hw_profile = {"hardware_tier": ent.get("hardware_tier"), "gpu_name": ent.get("gpu_name")}
                if batch_config is None and isinstance(ent.get("batch_config"), dict):
                    batch_config = dict(ent["batch_config"])
            except Exception:
                pass

    ordered_rows = [
        deduped[k]
        for k in sorted(deduped, key=lambda t: (t[0], t[1], t[2]))
    ]
    canonical_abs = store.drive_root / canonical_raw_rel
    canonical_abs.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(json.dumps(r, ensure_ascii=False) for r in ordered_rows) + ("\n" if ordered_rows else "")
    store.write_text(canonical_raw_rel, content)

    completed_keys = [
        [k[0], k[1], k[2]]
        for k, rec in sorted(deduped.items())
        if not rec.get("error_status")
    ]
    errors_count = sum(1 for rec in deduped.values() if rec.get("error_status"))
    all_completed = bool(shard_statuses) and all(st == "completed" for st in shard_statuses.values())
    final_status = "completed" if all_completed else ("paused" if shard_statuses else "completed")
    now = utc_now_iso()

    merged_cfg = dict(batch_config or {})
    if selected_model_ids is not None:
        merged_cfg["selected_model_ids"] = list(selected_model_ids)
    total_target = max(len(deduped), len(completed_keys))
    if merged_cfg.get("selected_model_ids") and ordered_rows:
        unique_q = len({r["question_id"] for r in ordered_rows})
        reps = int(merged_cfg.get("repeats") or 1)
        est_target = len(merged_cfg["selected_model_ids"]) * unique_q * reps
        if est_target >= len(deduped):
            total_target = est_target

    ckpt_payload = {
        "schema_version": "1.0.0",
        "execution_env": "colab",
        "batch_id": batch_id,
        "status": final_status,
        "raw_results_path": canonical_raw_rel,
        "current_model_id": None,
        "completed_count": len(completed_keys),
        "total_target": total_target,
        "records_written_session": len(ordered_rows),
        "errors_count": errors_count,
        "used_compute_units": round(used_cu_total, 5),
        "used_units_status": DataStatus.GEMESSEN.value if used_statuses == {DataStatus.GEMESSEN.value} else DataStatus.GESCHAETZT.value,
        "starting_units_status": DataStatus.GEMESSEN.value if starting_compute_units is not None else DataStatus.NICHT_VERFUEGBAR.value,
        "max_allowed_units": round(starting_compute_units * 0.5, 4) if starting_compute_units is not None else None,
        "completed_keys": completed_keys,
        "shard_ids": list(shard_ids),
        "updated_at_utc": now,
        "note": f"Merged {len(shard_ids)} shards into {canonical_raw_rel}.",
    }
    store.write_json("checkpoints/latest_checkpoint.json", ckpt_payload)
    manifest_entry: Dict[str, Any] = {
        "batch_id": batch_id,
        "execution_env": "colab",
        "status": final_status,
        "raw_results_path": canonical_raw_rel,
        "updated_at_utc": now,
        "completed_count": len(completed_keys),
        "total_target": total_target,
        "used_compute_units": round(used_cu_total, 5),
        "used_units_status": ckpt_payload["used_units_status"],
        "starting_units_status": ckpt_payload["starting_units_status"],
        "hardware_tier": hw_profile.get("hardware_tier"),
        "gpu_name": hw_profile.get("gpu_name"),
        "shard_ids": list(shard_ids),
        "note": ckpt_payload["note"],
    }
    if merged_cfg:
        manifest_entry["batch_config"] = merged_cfg
    store.record_batch_manifest(manifest_entry, rel_path="checkpoints/run_manifest.json", set_latest=True)
    return {
        "batch_id": batch_id,
        "status": final_status,
        "raw_results_path": canonical_raw_rel,
        "completed_count": len(completed_keys),
        "total_target": total_target,
        "errors_count": errors_count,
        "shard_statuses": shard_statuses,
    }


def _sharded_worker_entry(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Top-level spawnable worker entrypoint for dual-worker / sharded Colab runs."""
    store = DriveStore(
        drive_root=Path(payload["drive_root"]),
        local_mirror_root=Path(payload["local_mirror_root"]) if payload.get("local_mirror_root") else None,
    )
    approval = ApprovalRecord.model_validate(payload["approval"])
    config = dict(payload["config"])
    config["selected_model_ids"] = list(payload["model_ids"])
    pipeline = ColabBenchmarkPipeline(
        store,
        approval,
        payload["catalog_models"],
        payload["questions"],
        config=config,
        batch_id=payload["batch_id"],
        shard_id=payload["shard_id"],
    )
    return pipeline.run_queue(block_size=int(payload.get("block_size", 38)))


def run_dual_worker_sharded(
    store: DriveStore,
    approval: ApprovalRecord,
    catalog_models: List[Dict[str, Any]],
    questions: List[Dict[str, Any]],
    *,
    selected_model_ids: List[str],
    config: Dict[str, Any],
    batch_id: Optional[str] = None,
    num_workers: int = 2,
    block_size: int = 38,
    worker_runner: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Run N parallel workers with disjoint model shards & shard checkpoints, then merge cleanly."""
    import concurrent.futures
    import multiprocessing

    resolved_batch_id = batch_id or f"colab_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"
    buckets = partition_models_balanced(selected_model_ids, catalog_models, num_shards=num_workers)
    if not buckets:
        raise ValueError("Keine Modelle für sharded Ausführung ausgewählt.")

    base_cfg = dict(config)
    if len(buckets) > 1 and "gpu_memory_utilization" not in base_cfg:
        base_cfg["gpu_memory_utilization"] = round(0.86 / len(buckets), 2)

    # Split remaining spendable CU equally across concurrent shards to prevent concurrent overrun
    base_budget = _resolve_budget(approval, base_cfg)
    payloads: List[Dict[str, Any]] = []
    shard_ids: List[str] = []
    for idx, model_slice in enumerate(buckets):
        sid = f"w{idx}"
        shard_ids.append(sid)
        w_cfg = dict(base_cfg)
        w_cfg["shard_id"] = sid
        if base_budget.starting_compute_units is not None and not w_cfg.get("free_runtime_only", False):
            # Each worker enforces share of remaining 50% headroom independently
            total_cap = float(base_budget.starting_compute_units) * float(base_budget.max_allowed_share)
            remaining_headroom = max(0.0, total_cap - float(base_budget.used_compute_units))
            shard_cap = remaining_headroom / len(buckets)
            w_cfg["budget"] = BudgetTracker(
                starting_compute_units=round(shard_cap * 2.0, 4),
                starting_units_status=base_budget.starting_units_status,
                max_allowed_share=0.50,
                used_compute_units=0.0,
                used_units_status=base_budget.used_units_status,
            )
        payloads.append(
            {
                "drive_root": str(store.drive_root),
                "local_mirror_root": str(store.local_mirror_root) if store.local_mirror_root else None,
                "approval": approval.model_dump(mode="json"),
                "catalog_models": catalog_models,
                "questions": questions,
                "config": w_cfg,
                "batch_id": resolved_batch_id,
                "shard_id": sid,
                "model_ids": model_slice,
                "block_size": block_size,
            }
        )

    worker_summaries: List[Dict[str, Any]] = []
    if worker_runner is not None:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(payloads)) as ex:
            worker_summaries = list(ex.map(worker_runner, payloads))
    else:
        mp_ctx = multiprocessing.get_context("spawn")
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(payloads), mp_context=mp_ctx) as ex:
            worker_summaries = list(ex.map(_sharded_worker_entry, payloads))

    merged = merge_sharded_batches(
        store,
        resolved_batch_id,
        shard_ids,
        selected_model_ids=selected_model_ids,
        starting_compute_units=base_budget.starting_compute_units,
    )
    merged["workers"] = worker_summaries
    return merged

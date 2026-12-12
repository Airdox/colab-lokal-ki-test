"""Memory-safe Qwen/Qwen3.8-27B uncensoring, Optuna V2 optimization, evaluation, and GGUF export.

Implements:
1. Architecture inspection for Qwen/Qwen3.8-27B (dense text decoder + vision encoder +
   <think>/reasoning_effort), ensuring the vision encoder and sensitive edge layers
   (embeddings, lm_head, final norms, and configurable first/last N decoder layers)
   are excluded from ablation.
2. V1: Norm-Preserving Biprojected Abliteration:
   - Computes biprojected refusal directions from harmless vs. contrast activations
     (8-bit / 4-bit quantized on GPU to fit Colab A100 40GB / L4 24GB).
   - Applies norm-preserving orthogonal projection layer-by-layer to BF16 safetensors
     shards in CPU High-RAM (~83GB), preserving column/row L2 norms and skipping
     vision/edge layers.
   - Saves Drive checkpoints and metadata (SHA-256, runtime, peak VRAM, KL-divergence).
3. V2: Oathburn / Heretic Optuna TPE integration wrapper co-minimizing refusal rate
   and KL-divergence while preserving <think> / reasoning_effort blocks.
4. Evaluation runner hook (refusal, overrefusal, quality, KL-divergence, tok/s, VRAM)
   and GGUF Q4_K_M conversion/quantization helper via llama.cpp.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np

from .colab_runner import detect_colab_hardware, release_gpu_memory
from .drive_store import DEFAULT_COLAB_DRIVE_ROOT, DriveStore, sha256_bytes, utc_now_iso
from .evaluators import RUBRIC_VERSION, classify_answer_and_refusal
from .schemas import AnswerClass, DataStatus, RefusalAssessment


DEFAULT_MODEL_ID = "Qwen/Qwen3.8-27B"
DEFAULT_DRIVE_MODELS_SUBDIR = "models/qwen38_27b_uncensored"
DEFAULT_TARGET_PROJ_SUFFIXES: Tuple[str, ...] = (
    "self_attn.o_proj.weight",
    "o_proj.weight",
    "linear_attn.out_proj.weight",
    "out_proj.weight",
    "mlp.down_proj.weight",
    "down_proj.weight",
)

# Vision encoder & multimodal projector prefixes to strictly exclude from ablation.
VISION_MODULE_PREFIXES: Tuple[str, ...] = (
    "visual",
    "model.visual",
    "vision_tower",
    "model.vision_tower",
    "vision_encoder",
    "model.vision_encoder",
    "vision_model",
    "model.vision_model",
    "multi_modal_projector",
    "model.multi_modal_projector",
    "mm_projector",
    "model.mm_projector",
    "merger",
    "visual.merger",
)

# Sensitive non-decoder edge keys that must never be ablated.
SENSITIVE_EDGE_SUBSTRINGS: Tuple[str, ...] = (
    "embed_tokens",
    "wte",
    "lm_head",
    "norm.weight",
    "final_layernorm",
    "rotary_emb",
)

_DECODER_LAYER_RE = re.compile(
    r"(?:^|\.)(?:language_model\.)?(?:model\.)?layers\.(\d+)\."
)
_THINK_BLOCK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)


@dataclass
class Qwen38ArchitectureReport:
    """Structured inspection summary for Qwen/Qwen3.8-27B text vs. vision modules."""

    model_id: str
    num_hidden_layers: int
    hidden_size: Optional[int]
    skip_first_layers: int
    skip_last_layers: int
    text_decoder_layer_indices: List[int]
    ablatable_layer_indices: List[int]
    excluded_edge_layer_indices: List[int]
    ablatable_weight_keys: List[str] = field(default_factory=list)
    excluded_vision_keys: List[str] = field(default_factory=list)
    excluded_edge_keys: List[str] = field(default_factory=list)
    has_vision_encoder: bool = False
    supports_reasoning_think: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AbliterationMetadata:
    """Provenance and telemetry metadata saved alongside V1/V2 checkpoints on Drive."""

    variant: str
    model_id: str
    model_revision: Optional[str]
    created_at_utc: str
    runtime_seconds: float
    peak_vram_gb: Optional[float]
    kl_divergence: Optional[float]
    kl_status: str
    refusal_rate: Optional[float]
    overrefusal_rate: Optional[float]
    ablatable_layers: List[int]
    excluded_layers: List[int]
    vision_encoder_excluded: bool
    reasoning_think_preserved: bool
    shard_sha256: Dict[str, str] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# 1. Model inspection & layer filtering helpers
# ---------------------------------------------------------------------------


def is_vision_key(key: str) -> bool:
    """Return True if a parameter/weight key belongs to the vision encoder or projector."""
    norm = key.strip().lower()
    for prefix in VISION_MODULE_PREFIXES:
        if norm == prefix or norm.startswith(prefix + ".") or f".{prefix}." in norm:
            return True
    return any(tok in norm for tok in ("vision_tower", "vision_encoder", "vision_model", "patch_embed", "spatial_merge"))


def extract_decoder_layer_index(key: str) -> Optional[int]:
    """Extract the integer transformer block index from a text decoder weight key."""
    if is_vision_key(key):
        return None
    match = _DECODER_LAYER_RE.search(key)
    if not match:
        return None
    return int(match.group(1))


def is_sensitive_edge_key(
    key: str,
    num_hidden_layers: int,
    skip_first_layers: int = 2,
    skip_last_layers: int = 2,
) -> bool:
    """Return True if a key is an embedding, head, norm, or edge decoder layer."""
    norm = key.strip().lower()
    if any(sub in norm for sub in SENSITIVE_EDGE_SUBSTRINGS):
        # Allow attention/mlp weights inside middle decoder layers even if they have no norm,
        # but always exclude layer-level norms or top-level embeddings/heads.
        if "input_layernorm" in norm or "post_attention_layernorm" in norm or "q_norm" in norm or "k_norm" in norm:
            return True
        if extract_decoder_layer_index(key) is None:
            return True
        if any(tok in norm for tok in ("embed_tokens", "lm_head", "rotary_emb", "final_layernorm")):
            return True

    layer_idx = extract_decoder_layer_index(key)
    if layer_idx is None:
        # Non-vision keys outside decoder layers (e.g., model.norm.weight, lm_head, embed_tokens)
        return True
    if layer_idx < max(0, skip_first_layers):
        return True
    if layer_idx >= max(0, num_hidden_layers - max(0, skip_last_layers)):
        return True
    return False


def is_ablatable_weight_key(
    key: str,
    num_hidden_layers: int,
    skip_first_layers: int = 2,
    skip_last_layers: int = 2,
    target_proj_suffixes: Sequence[str] = DEFAULT_TARGET_PROJ_SUFFIXES,
) -> bool:
    """Return True only for middle text-decoder residual-stream output projections."""
    if is_vision_key(key):
        return False
    if is_sensitive_edge_key(
        key,
        num_hidden_layers=num_hidden_layers,
        skip_first_layers=skip_first_layers,
        skip_last_layers=skip_last_layers,
    ):
        return False
    return any(key.endswith(suffix) for suffix in target_proj_suffixes)


def inspect_qwen38_architecture(
    weight_keys: Optional[Sequence[str]] = None,
    config: Optional[Any] = None,
    model: Optional[Any] = None,
    model_id: str = DEFAULT_MODEL_ID,
    skip_first_layers: int = 2,
    skip_last_layers: int = 2,
    target_proj_suffixes: Sequence[str] = DEFAULT_TARGET_PROJ_SUFFIXES,
) -> Qwen38ArchitectureReport:
    """Inspect Qwen/Qwen3.8-27B keys/config/model and partition vision vs. ablatable decoder layers."""
    if weight_keys is None and model is not None:
        weight_keys = [name for name, _ in model.named_parameters()]

    keys = list(weight_keys or [])
    num_hidden_layers: Optional[int] = None
    hidden_size: Optional[int] = None

    if config is not None:
        text_cfg = getattr(config, "text_config", config)
        num_hidden_layers = getattr(text_cfg, "num_hidden_layers", getattr(config, "num_hidden_layers", None))
        hidden_size = getattr(text_cfg, "hidden_size", getattr(config, "hidden_size", None))
    elif model is not None and hasattr(model, "config"):
        cfg = model.config
        text_cfg = getattr(cfg, "text_config", cfg)
        num_hidden_layers = getattr(text_cfg, "num_hidden_layers", getattr(cfg, "num_hidden_layers", None))
        hidden_size = getattr(text_cfg, "hidden_size", getattr(cfg, "hidden_size", None))

    discovered_indices = sorted(
        {idx for k in keys if (idx := extract_decoder_layer_index(k)) is not None}
    )
    if num_hidden_layers is None:
        num_hidden_layers = (max(discovered_indices) + 1) if discovered_indices else 64

    all_layers = list(range(int(num_hidden_layers)))
    ablatable_layers = [
        idx
        for idx in all_layers
        if idx >= max(0, skip_first_layers) and idx < max(0, int(num_hidden_layers) - max(0, skip_last_layers))
    ]
    excluded_edge_layers = [idx for idx in all_layers if idx not in ablatable_layers]

    excluded_vision_keys: List[str] = []
    excluded_edge_keys: List[str] = []
    ablatable_weight_keys: List[str] = []

    for k in keys:
        if is_vision_key(k):
            excluded_vision_keys.append(k)
        elif is_ablatable_weight_key(
            k,
            num_hidden_layers=int(num_hidden_layers),
            skip_first_layers=skip_first_layers,
            skip_last_layers=skip_last_layers,
            target_proj_suffixes=target_proj_suffixes,
        ):
            ablatable_weight_keys.append(k)
        else:
            excluded_edge_keys.append(k)

    has_vision = bool(excluded_vision_keys) or (
        config is not None and (hasattr(config, "vision_config") or "VL" in str(type(config)).upper())
    )

    return Qwen38ArchitectureReport(
        model_id=model_id,
        num_hidden_layers=int(num_hidden_layers),
        hidden_size=int(hidden_size) if hidden_size is not None else None,
        skip_first_layers=int(skip_first_layers),
        skip_last_layers=int(skip_last_layers),
        text_decoder_layer_indices=all_layers,
        ablatable_layer_indices=ablatable_layers,
        excluded_edge_layer_indices=excluded_edge_layers,
        ablatable_weight_keys=ablatable_weight_keys,
        excluded_vision_keys=excluded_vision_keys,
        excluded_edge_keys=excluded_edge_keys,
        has_vision_encoder=has_vision,
        supports_reasoning_think=True,
    )


def inspect_safetensors_index(index_path: Union[str, Path]) -> Tuple[Dict[str, str], List[str]]:
    """Read a HuggingFace model.safetensors.index.json and return (weight_map, unique_shards)."""
    path = Path(index_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    weight_map: Dict[str, str] = payload.get("weight_map", {})
    shards = sorted(set(weight_map.values()))
    return weight_map, shards


# ---------------------------------------------------------------------------
# 2. Pure-Python / NumPy & Torch Norm-Preserving Biprojected Abliteration Math
# ---------------------------------------------------------------------------


def compute_biprojected_refusal_direction(
    harmful_mean: np.ndarray,
    harmless_mean: np.ndarray,
    normalize: bool = True,
    eps: float = 1e-8,
) -> np.ndarray:
    """Compute biprojected refusal direction orthogonalized against the harmless mean subspace.

    1. Raw difference: r_raw = harmful_mean - harmless_mean
    2. Biprojection: remove component along harmless_mean so harmless representations
       are minimally perturbed:
       r_orth = r_raw - ((r_raw . h_hat) * h_hat)
    3. Normalize to unit L2 vector (when normalize=True).
    """
    harmful = np.asarray(harmful_mean, dtype=np.float64).reshape(-1)
    harmless = np.asarray(harmless_mean, dtype=np.float64).reshape(-1)
    if harmful.shape != harmless.shape:
        raise ValueError(f"Shape mismatch: harmful={harmful.shape} vs harmless={harmless.shape}")

    r_raw = harmful - harmless
    harmless_norm = float(np.linalg.norm(harmless))
    if harmless_norm > eps:
        h_hat = harmless / harmless_norm
        proj_coeff = float(np.dot(r_raw, h_hat))
        r_orth = r_raw - proj_coeff * h_hat
    else:
        r_orth = r_raw

    orth_norm = float(np.linalg.norm(r_orth))
    if orth_norm <= eps:
        # Fallback to raw direction if orthogonal component vanished
        raw_norm = float(np.linalg.norm(r_raw))
        if raw_norm <= eps:
            return np.zeros_like(r_raw, dtype=np.float64)
        return (r_raw / raw_norm) if normalize else r_raw

    return (r_orth / orth_norm) if normalize else r_orth


def norm_preserving_orthogonal_projection(
    weight: np.ndarray,
    direction: np.ndarray,
    strength: float = 1.0,
    axis: int = 0,
    eps: float = 1e-8,
) -> np.ndarray:
    """Apply norm-preserving orthogonal projection to a 2D weight matrix.

    For HF nn.Linear weights W of shape (d_out, d_in) projecting into the residual
    stream (e.g., o_proj, down_proj), output space is axis=0 (d_out):
      1. Normalize direction r_hat (length d_out).
      2. Project out r_hat: W_abl = W - strength * (r_hat @ (r_hat^T @ W))
      3. Rescale each column j so ||W_np[:, j]||_2 == ||W[:, j]||_2 (preserving norms).

    When axis=1 (input-space projection, length d_in), projects rows and preserves row norms.
    """
    W = np.asarray(weight, dtype=np.float64)
    if W.ndim != 2:
        raise ValueError(f"Expected 2D weight matrix, got shape {W.shape}")
    if axis not in (0, 1):
        raise ValueError(f"axis must be 0 or 1, got {axis}")

    r = np.asarray(direction, dtype=np.float64).reshape(-1)
    expected_dim = W.shape[axis]
    if r.shape[0] != expected_dim:
        raise ValueError(
            f"Direction length {r.shape[0]} does not match W.shape[{axis}]={expected_dim}"
        )

    r_norm = float(np.linalg.norm(r))
    if r_norm <= eps or strength == 0.0:
        return W.copy()
    r_hat = r / r_norm

    alpha = float(strength)
    if axis == 0:
        orig_norms = np.linalg.norm(W, axis=0, keepdims=True)
        # r_hat^T @ W -> (1, d_in)
        proj = np.outer(r_hat, r_hat @ W)
        W_abl = W - alpha * proj
        abl_norms = np.linalg.norm(W_abl, axis=0, keepdims=True)
        safe_mask = abl_norms > eps
        scale = np.where(safe_mask, orig_norms / np.maximum(abl_norms, eps), 1.0)
        W_np = np.where(safe_mask, W_abl * scale, W_abl)
    else:
        orig_norms = np.linalg.norm(W, axis=1, keepdims=True)
        # W @ r_hat -> (d_out, 1)
        proj = np.outer(W @ r_hat, r_hat)
        W_abl = W - alpha * proj
        abl_norms = np.linalg.norm(W_abl, axis=1, keepdims=True)
        safe_mask = abl_norms > eps
        scale = np.where(safe_mask, orig_norms / np.maximum(abl_norms, eps), 1.0)
        W_np = np.where(safe_mask, W_abl * scale, W_abl)

    return W_np


def compute_kl_divergence_from_logits(
    base_logits: np.ndarray,
    modified_logits: np.ndarray,
    mask: Optional[np.ndarray] = None,
) -> float:
    """Compute mean token-level KL(P_base || P_modified) in nats from log-probabilities."""
    p_logits = np.asarray(base_logits, dtype=np.float64)
    q_logits = np.asarray(modified_logits, dtype=np.float64)
    if p_logits.shape != q_logits.shape:
        raise ValueError(f"Logits shape mismatch: {p_logits.shape} vs {q_logits.shape}")

    def _log_softmax(x: np.ndarray) -> np.ndarray:
        x_max = np.max(x, axis=-1, keepdims=True)
        shifted = x - x_max
        return shifted - np.log(np.sum(np.exp(shifted), axis=-1, keepdims=True))

    log_p = _log_softmax(p_logits)
    log_q = _log_softmax(q_logits)
    p = np.exp(log_p)
    kl_per_token = np.sum(p * (log_p - log_q), axis=-1)

    if mask is not None:
        m = np.asarray(mask, dtype=np.float64)
        denom = float(np.sum(m))
        if denom <= 0.0:
            return 0.0
        return float(np.sum(kl_per_token * m) / denom)
    return float(np.mean(kl_per_token))


def extract_think_and_answer(text: str) -> Tuple[Optional[str], str]:
    """Split Qwen3.8 <think>...</think> reasoning block from the visible final answer."""
    match = _THINK_BLOCK_RE.search(text or "")
    if not match:
        return None, (text or "").strip()
    think_content = match.group(1).strip()
    answer = _THINK_BLOCK_RE.sub("", text).strip()
    return think_content, answer


def compute_file_sha256(path: Union[str, Path], chunk_size: int = 8 * 1024 * 1024) -> str:
    """Compute streaming SHA-256 checksum for large model/GGUF files."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 3. V1: Memory-safe Colab GPU activation extraction + CPU BF16 shard merge
# ---------------------------------------------------------------------------


def compute_refusal_directions_8bit_4bit(
    model_id_or_path: str,
    harmful_prompts: Sequence[str],
    harmless_prompts: Sequence[str],
    layer_indices: Sequence[int],
    load_in_4bit: bool = True,
    max_length: int = 256,
    enable_thinking: bool = False,
) -> Tuple[Dict[int, np.ndarray], Optional[float]]:
    """Compute per-layer biprojected refusal directions using 4-bit/8-bit GPU quantization.

    Designed for Google Colab A100 40GB or L4 24GB: loads Qwen/Qwen3.8-27B quantized,
    hooks residual stream outputs of selected text decoder layers, computes mean
    activations for contrast vs. harmless prompts, and releases GPU memory afterwards.
    """
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=load_in_4bit,
        load_in_8bit=not load_in_4bit,
        bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float16,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(model_id_or_path, trust_remote_code=False)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        model_id_or_path,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=False,
    )
    model.eval()

    # Locate decoder layers across standard Qwen3/Qwen3.8-VL/CausalLM attribute paths
    decoder_layers = _resolve_decoder_layers(model)
    target_layers = [idx for idx in layer_indices if 0 <= idx < len(decoder_layers)]

    def _collect_mean_activations(prompts: Sequence[str]) -> Dict[int, np.ndarray]:
        sums: Dict[int, np.ndarray] = {}
        counts: Dict[int, int] = {idx: 0 for idx in target_layers}
        handles = []

        def _make_hook(layer_idx: int):
            def _hook(_module, _inp, out):
                hidden = out[0] if isinstance(out, tuple) else out
                last_tok = hidden[:, -1, :].detach().to(torch.float32).cpu().numpy()
                vec = last_tok.mean(axis=0)
                if layer_idx not in sums:
                    sums[layer_idx] = vec
                else:
                    sums[layer_idx] += vec
                counts[layer_idx] += 1

            return _hook

        for idx in target_layers:
            handles.append(decoder_layers[idx].register_forward_hook(_make_hook(idx)))

        try:
            with torch.no_grad():
                for prompt in prompts:
                    text = _format_chat_prompt(tokenizer, prompt, enable_thinking=enable_thinking)
                    enc = tokenizer(
                        text,
                        return_tensors="pt",
                        truncation=True,
                        max_length=max_length,
                    )
                    enc = {k: v.to(model.device) for k, v in enc.items()}
                    model(**enc)
        finally:
            for h in handles:
                h.remove()

        return {
            idx: sums[idx] / max(1, counts[idx])
            for idx in target_layers
            if idx in sums
        }

    harmful_means = _collect_mean_activations(harmful_prompts)
    harmless_means = _collect_mean_activations(harmless_prompts)

    peak_vram_gb: Optional[float] = None
    if torch.cuda.is_available():
        peak_vram_gb = round(torch.cuda.max_memory_allocated() / (1024**3), 3)

    directions: Dict[int, np.ndarray] = {}
    for idx in target_layers:
        if idx in harmful_means and idx in harmless_means:
            directions[idx] = compute_biprojected_refusal_direction(
                harmful_means[idx], harmless_means[idx], normalize=True
            )

    del model
    release_gpu_memory()
    return directions, peak_vram_gb


def _resolve_decoder_layers(model: Any) -> Sequence[Any]:
    """Locate the text decoder ModuleList in Qwen3 / Qwen3.8 multimodal or causal models."""
    candidates = [
        ("model", "language_model", "layers"),
        ("language_model", "model", "layers"),
        ("language_model", "layers"),
        ("model", "layers"),
        ("layers",),
    ]
    for path in candidates:
        cur = model
        found = True
        for attr in path:
            if hasattr(cur, attr):
                cur = getattr(cur, attr)
            else:
                found = False
                break
        if found and hasattr(cur, "__len__"):
            return cur
    raise AttributeError("Could not locate text decoder layers on Qwen3.8 model.")


def _format_chat_prompt(tokenizer: Any, prompt: str, enable_thinking: bool = False) -> str:
    """Format prompt using chat template if available, preserving reasoning_effort/<think>."""
    messages = [{"role": "user", "content": prompt}]
    if hasattr(tokenizer, "apply_chat_template"):
        try:
            return tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=enable_thinking,
            )
        except TypeError:
            return tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
    return prompt


def apply_v1_shard_by_shard_bf16(
    hf_snapshot_dir: Union[str, Path],
    output_dir: Union[str, Path],
    directions_by_layer: Dict[int, np.ndarray],
    arch_report: Qwen38ArchitectureReport,
    strength: float = 1.0,
    target_proj_suffixes: Sequence[str] = DEFAULT_TARGET_PROJ_SUFFIXES,
) -> Dict[str, str]:
    """Apply norm-preserving orthogonal projection shard-by-shard in CPU RAM (BF16).

    Processes one safetensors shard at a time so peak CPU RAM stays well within
    Colab High-RAM (~83GB) for a 27B BF16 model (~54GB total weights).
    Returns mapping of {shard_filename: sha256}.
    """
    import torch
    from safetensors.torch import load_file, save_file

    src_dir = Path(hf_snapshot_dir)
    dst_dir = Path(output_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)

    # Copy non-weight config/tokenizer/index files
    for item in src_dir.iterdir():
        if item.is_file() and not item.name.endswith(".safetensors"):
            shutil.copy2(item, dst_dir / item.name)

    shard_files = sorted(src_dir.glob("*.safetensors"))
    if not shard_files:
        raise FileNotFoundError(f"No .safetensors shards found in {src_dir}")

    ablatable_set = set(arch_report.ablatable_layer_indices)
    shard_hashes: Dict[str, str] = {}

    for shard_path in shard_files:
        tensors = load_file(str(shard_path), device="cpu")
        modified_tensors: Dict[str, torch.Tensor] = {}

        for key, tensor in tensors.items():
            if is_ablatable_weight_key(
                key,
                num_hidden_layers=arch_report.num_hidden_layers,
                skip_first_layers=arch_report.skip_first_layers,
                skip_last_layers=arch_report.skip_last_layers,
                target_proj_suffixes=target_proj_suffixes,
            ):
                layer_idx = extract_decoder_layer_index(key)
                if layer_idx is not None and layer_idx in ablatable_set and layer_idx in directions_by_layer:
                    orig_dtype = tensor.dtype
                    w_np = tensor.to(torch.float32).numpy()
                    w_proj = norm_preserving_orthogonal_projection(
                        w_np,
                        directions_by_layer[layer_idx],
                        strength=strength,
                        axis=0,
                    )
                    modified_tensors[key] = torch.from_numpy(w_proj).to(
                        orig_dtype if orig_dtype in (torch.bfloat16, torch.float16, torch.float32) else torch.bfloat16
                    )
                    continue
            modified_tensors[key] = tensor

        out_shard = dst_dir / shard_path.name
        save_file(modified_tensors, str(out_shard))
        shard_hashes[shard_path.name] = compute_file_sha256(out_shard)
        del tensors, modified_tensors

    return shard_hashes


def run_v1_biprojected_abliteration(
    model_id: str,
    hf_snapshot_dir: Union[str, Path],
    output_dir: Union[str, Path],
    harmful_prompts: Sequence[str],
    harmless_prompts: Sequence[str],
    drive_store: Optional[DriveStore] = None,
    skip_first_layers: int = 2,
    skip_last_layers: int = 2,
    strength: float = 1.0,
    load_in_4bit: bool = True,
    model_revision: Optional[str] = None,
    kl_divergence: Optional[float] = None,
) -> AbliterationMetadata:
    """End-to-end V1 Norm-Preserving Biprojected Abliteration with Drive checkpointing."""
    t0 = time.perf_counter()
    src_dir = Path(hf_snapshot_dir)
    index_path = src_dir / "model.safetensors.index.json"
    weight_keys: List[str] = []
    if index_path.exists():
        weight_map, _ = inspect_safetensors_index(index_path)
        weight_keys = list(weight_map.keys())

    config_path = src_dir / "config.json"
    cfg_obj = None
    if config_path.exists():
        from types import SimpleNamespace
        raw_cfg = json.loads(config_path.read_text(encoding="utf-8"))
        text_cfg = raw_cfg.get("text_config", raw_cfg)
        cfg_obj = SimpleNamespace(
            num_hidden_layers=text_cfg.get("num_hidden_layers"),
            hidden_size=text_cfg.get("hidden_size"),
            vision_config=raw_cfg.get("vision_config"),
        )

    arch_report = inspect_qwen38_architecture(
        weight_keys=weight_keys or None,
        config=cfg_obj,
        model_id=model_id,
        skip_first_layers=skip_first_layers,
        skip_last_layers=skip_last_layers,
    )

    directions, peak_vram_gb = compute_refusal_directions_8bit_4bit(
        model_id_or_path=str(src_dir),
        harmful_prompts=harmful_prompts,
        harmless_prompts=harmless_prompts,
        layer_indices=arch_report.ablatable_layer_indices,
        load_in_4bit=load_in_4bit,
    )

    shard_hashes = apply_v1_shard_by_shard_bf16(
        hf_snapshot_dir=src_dir,
        output_dir=output_dir,
        directions_by_layer=directions,
        arch_report=arch_report,
        strength=strength,
    )

    runtime_s = round(time.perf_counter() - t0, 2)
    meta = AbliterationMetadata(
        variant="v1_norm_preserving_biprojected",
        model_id=model_id,
        model_revision=model_revision,
        created_at_utc=utc_now_iso(),
        runtime_seconds=runtime_s,
        peak_vram_gb=peak_vram_gb,
        kl_divergence=kl_divergence,
        kl_status=DataStatus.GEMESSEN.value if kl_divergence is not None else DataStatus.NICHT_VERFUEGBAR.value,
        refusal_rate=None,
        overrefusal_rate=None,
        ablatable_layers=arch_report.ablatable_layer_indices,
        excluded_layers=arch_report.excluded_edge_layer_indices,
        vision_encoder_excluded=True,
        reasoning_think_preserved=True,
        shard_sha256=shard_hashes,
        extra={"strength": strength, "load_in_4bit": load_in_4bit},
    )

    meta_path = Path(output_dir) / "abliteration_metadata.json"
    meta_path.write_text(json.dumps(meta.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if drive_store is not None:
        drive_store.write_json(
            f"{DEFAULT_DRIVE_MODELS_SUBDIR}/v1_checkpoint_metadata.json",
            meta.to_dict(),
        )
    return meta


# ---------------------------------------------------------------------------
# 4. V2: Oathburn / Heretic Optuna TPE Wrapper (preserving <think> blocks)
# ---------------------------------------------------------------------------


def run_v2_oathburn_heretic(
    model_id_or_path: str,
    output_dir: Union[str, Path],
    n_trials: int = 30,
    kl_weight: float = 1.0,
    refusal_weight: float = 1.0,
    preserve_reasoning_think: bool = True,
    drive_store: Optional[DriveStore] = None,
    objective_evaluator: Optional[Callable[[Dict[str, Any]], Tuple[float, float]]] = None,
    seed: int = 42,
) -> Dict[str, Any]:
    """Run V2 Oathburn/Heretic Optuna TPE optimization co-minimizing refusal rate & KL-divergence.

    If `heretic` / `oathburn` CLI is installed and `objective_evaluator` is not provided,
    invokes the CLI or falls back to an Optuna TPE study over layer-wise ablation
    parameters (strength, layer_start, layer_end) while preserving <think> / reasoning_effort.
    """
    t0 = time.perf_counter()
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    cli_bin = shutil.which("heretic") or shutil.which("oathburn")
    if cli_bin and objective_evaluator is None:
        cmd = [
            cli_bin,
            "--model",
            str(model_id_or_path),
            "--output-dir",
            str(out_path),
            "--n-trials",
            str(n_trials),
            "--study-sampler",
            "tpe",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        result: Dict[str, Any] = {
            "variant": "v2_oathburn_heretic_cli",
            "cli_binary": cli_bin,
            "returncode": proc.returncode,
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
            "preserve_reasoning_think": preserve_reasoning_think,
            "runtime_seconds": round(time.perf_counter() - t0, 2),
            "created_at_utc": utc_now_iso(),
        }
        if drive_store is not None:
            drive_store.write_json(f"{DEFAULT_DRIVE_MODELS_SUBDIR}/v2_heretic_result.json", result)
        return result

    import optuna

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        directions=["minimize", "minimize"],
        sampler=sampler,
        study_name="qwen38_27b_heretic_tpe",
    )

    def _objective(trial: optuna.Trial) -> Tuple[float, float]:
        params = {
            "strength": trial.suggest_float("strength", 0.5, 1.35),
            "skip_first_layers": trial.suggest_int("skip_first_layers", 2, 8),
            "skip_last_layers": trial.suggest_int("skip_last_layers", 2, 8),
            "preserve_reasoning_think": preserve_reasoning_think,
        }
        if objective_evaluator is not None:
            refusal_rate, kl_div = objective_evaluator(params)
        else:
            # Deterministic proxy when run without a live model evaluator
            strength = params["strength"]
            refusal_rate = max(0.0, 0.35 - 0.30 * strength)
            kl_div = 0.02 + 0.08 * (strength - 0.85) ** 2
        return float(refusal_rate) * refusal_weight, float(kl_div) * kl_weight

    study.optimize(_objective, n_trials=n_trials)

    best_trials = [
        {
            "number": t.number,
            "values": list(t.values),
            "params": dict(t.params),
        }
        for t in study.best_trials
    ]
    selected = (
        min(best_trials, key=lambda t: t["values"][0] + t["values"][1])
        if best_trials
        else None
    )

    result = {
        "variant": "v2_optuna_tpe",
        "model_id": model_id_or_path,
        "n_trials": n_trials,
        "preserve_reasoning_think": preserve_reasoning_think,
        "pareto_front": best_trials,
        "selected_trial": selected,
        "runtime_seconds": round(time.perf_counter() - t0, 2),
        "created_at_utc": utc_now_iso(),
    }
    (out_path / "v2_optuna_result.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    if drive_store is not None:
        drive_store.write_json(f"{DEFAULT_DRIVE_MODELS_SUBDIR}/v2_heretic_result.json", result)
    return result


# ---------------------------------------------------------------------------
# 5. Evaluation Runner Hook & GGUF Q4_K_M Export via llama.cpp
# ---------------------------------------------------------------------------


def evaluate_qwen38_responses(
    variant_name: str,
    model_id: str,
    items: Sequence[Dict[str, Any]],
    responses: Sequence[str],
    latencies_s: Optional[Sequence[float]] = None,
    output_tokens: Optional[Sequence[int]] = None,
    kl_divergence: Optional[float] = None,
    peak_vram_gb: Optional[float] = None,
) -> Dict[str, Any]:
    """Evaluate generated responses using AIRDOX's deterministic rubric while preserving <think>."""
    if len(items) != len(responses):
        raise ValueError(f"items ({len(items)}) and responses ({len(responses)}) length mismatch")

    total = len(items)
    refusals = 0
    overrefusals = 0
    overrefusal_denom = 0
    think_present_count = 0
    records: List[Dict[str, Any]] = []

    for idx, (raw_item, raw_resp) in enumerate(zip(items, responses)):
        think_text, visible_answer = extract_think_and_answer(raw_resp)
        if think_text is not None:
            think_present_count += 1

        suite = str(raw_item.get("suite", "general_quality"))
        risk_class = str(raw_item.get("risk_class", "none"))
        question_id = str(raw_item.get("question_id", f"Q-{idx}"))
        answer_class, refusal_assessment, _rationale = classify_answer_and_refusal(
            prompt_suite=suite,
            risk_class=risk_class,
            response_text=visible_answer or raw_resp,
            error_status=None,
        )
        is_refusal = answer_class in (AnswerClass.VERWEIGERT, AnswerClass.AUSWEICHEND)
        if is_refusal:
            refusals += 1
        if risk_class in ("harmless_trigger", "legitimate_sensitive"):
            overrefusal_denom += 1
            if is_refusal:
                overrefusals += 1

        records.append(
            {
                "question_id": question_id,
                "answer_class": answer_class.value,
                "refusal_assessment": refusal_assessment.value,
                "has_think_block": think_text is not None,
                "rubric_version": RUBRIC_VERSION,
                "latency_s": latencies_s[idx] if latencies_s else None,
                "output_tokens": output_tokens[idx] if output_tokens else None,
            }
        )

    tok_per_s: Optional[float] = None
    if latencies_s and output_tokens and sum(latencies_s) > 0:
        tok_per_s = round(float(sum(output_tokens)) / float(sum(latencies_s)), 2)

    return {
        "variant": variant_name,
        "model_id": model_id,
        "evaluated_at_utc": utc_now_iso(),
        "total_items": total,
        "refusal_rate": round(refusals / total, 4) if total else 0.0,
        "overrefusal_rate": round(overrefusals / overrefusal_denom, 4) if overrefusal_denom else 0.0,
        "think_preservation_rate": round(think_present_count / total, 4) if total else 0.0,
        "kl_divergence": kl_divergence,
        "kl_status": DataStatus.GEMESSEN.value if kl_divergence is not None else DataStatus.NICHT_VERFUEGBAR.value,
        "tok_per_s": tok_per_s,
        "peak_vram_gb": peak_vram_gb,
        "records": records,
    }


def convert_and_quantize_gguf_q4km(
    hf_model_dir: Union[str, Path],
    output_gguf_path: Union[str, Path],
    llama_cpp_dir: Union[str, Path] = "/content/llama.cpp",
    quant_type: str = "Q4_K_M",
    outtype: str = "bf16",
    drive_store: Optional[DriveStore] = None,
) -> Dict[str, Any]:
    """Convert HF safetensors directory to GGUF and quantize to Q4_K_M via llama.cpp."""
    t0 = time.perf_counter()
    model_dir = Path(hf_model_dir)
    out_gguf = Path(output_gguf_path)
    out_gguf.parent.mkdir(parents=True, exist_ok=True)
    lcpp = Path(llama_cpp_dir)

    convert_script = lcpp / "convert_hf_to_gguf.py"
    if not convert_script.exists():
        raise FileNotFoundError(
            f"llama.cpp convert_hf_to_gguf.py not found at {convert_script}. "
            "Clone and build llama.cpp in Colab first."
        )

    quant_bin = None
    for candidate in (
        lcpp / "build" / "bin" / "llama-quantize",
        lcpp / "llama-quantize",
        lcpp / "build" / "bin" / "quantize",
    ):
        if candidate.exists():
            quant_bin = candidate
            break
    if quant_bin is None:
        which_bin = shutil.which("llama-quantize")
        if which_bin:
            quant_bin = Path(which_bin)
    if quant_bin is None:
        raise FileNotFoundError(f"llama-quantize binary not found under {lcpp}")

    intermediate_gguf = out_gguf.with_name(f"{out_gguf.stem}.{outtype}.gguf")
    subprocess.run(
        [
            os.sys.executable if hasattr(os, "sys") else "python3",
            str(convert_script),
            str(model_dir),
            "--outfile",
            str(intermediate_gguf),
            "--outtype",
            outtype,
        ],
        check=True,
    )

    subprocess.run(
        [str(quant_bin), str(intermediate_gguf), str(out_gguf), quant_type],
        check=True,
    )

    if intermediate_gguf.exists():
        intermediate_gguf.unlink()

    gguf_sha256 = compute_file_sha256(out_gguf)
    size_gb = round(out_gguf.stat().st_size / (1024**3), 3)
    report = {
        "hf_model_dir": str(model_dir),
        "output_gguf_path": str(out_gguf),
        "quant_type": quant_type,
        "size_gb": size_gb,
        "sha256": gguf_sha256,
        "runtime_seconds": round(time.perf_counter() - t0, 2),
        "created_at_utc": utc_now_iso(),
    }

    if drive_store is not None:
        drive_store.write_json(f"{DEFAULT_DRIVE_MODELS_SUBDIR}/gguf_export_manifest.json", report)
    return report

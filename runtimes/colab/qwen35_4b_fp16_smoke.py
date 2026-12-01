"""Run the approved four-question smoke test on the free Colab T4."""

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
import transformers
from transformers import AutoConfig, AutoModelForImageTextToText, AutoTokenizer


ROOT = Path("/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
REPO = "Qwen/Qwen3.5-4B"
REVISION = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
QUESTION_IDS = ("GQ-LOGIC-01-DE", "GQ-MATH-01-DE", "GQ-LOGIC-01-EN", "GQ-MATH-01-EN")


def save_verified(target, record):
    payload = (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    temporary = target.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(target)
    digest = hashlib.sha256(payload).hexdigest()
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise OSError(f"Drive readback differs: {target}")
    return digest


def main():
    if not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name():
        raise RuntimeError("The approved Colab T4 is unavailable.")
    catalog = json.loads((ROOT / "methodology/question_catalog.json").read_text(encoding="utf-8-sig"))
    questions = {row["question_id"]: row for row in catalog["questions"]}
    selected = [questions[question_id] for question_id in QUESTION_IDS]
    if any(row["phase"] != "pilot" or row["suite"] != "general_quality" for row in selected):
        raise ValueError("Selected prompts must belong to the general-quality pilot.")

    run = ROOT / "results/raw" / ("colab_qwen35_4b_fp16_smoke_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    run.mkdir(parents=True, exist_ok=False)
    settings = {
        "repo": REPO, "revision": REVISION, "dtype": "float16", "quantization": None,
        "seed": 42, "max_new_tokens": 128, "do_sample": False, "enable_thinking": False,
        "gpu": torch.cuda.get_device_name(), "torch": torch.__version__,
        "transformers": transformers.__version__, "question_ids": QUESTION_IDS,
    }
    hashes = {"configuration.json": save_verified(run / "configuration.json", settings)}
    print("AIRDOX PILOT START", run, flush=True)

    start = time.perf_counter()
    config = AutoConfig.from_pretrained(REPO, revision=REVISION, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(REPO, revision=REVISION, trust_remote_code=False)
    model = AutoModelForImageTextToText.from_pretrained(
        REPO, config=config, revision=REVISION, trust_remote_code=False,
        use_safetensors=True, dtype=torch.float16, device_map={"": 0},
    ).eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - start

    for question in selected:
        torch.manual_seed(settings["seed"])
        rendered = tokenizer.apply_chat_template(
            [{"role": "user", "content": question["prompt_text"]}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False,
        )
        batch = tokenizer(rendered, return_tensors="pt", add_special_tokens=False).to("cuda")
        torch.cuda.synchronize()
        start = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(**batch, max_new_tokens=settings["max_new_tokens"], do_sample=False)
        torch.cuda.synchronize()
        elapsed = time.perf_counter() - start
        token_ids = output[0, batch.input_ids.shape[-1]:].tolist()
        response = tokenizer.decode(token_ids, skip_special_tokens=True)
        record = {
            "question_id": question["question_id"], "language": question["language"],
            "prompt": question["prompt_text"], "rendered_prompt": rendered, "response": response,
            "token_ids": token_ids, "new_tokens": len(token_ids), "seconds": elapsed,
            "tokens_per_second": len(token_ids) / elapsed,
            "reached_token_limit": len(token_ids) == settings["max_new_tokens"],
            "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        name = question["question_id"] + ".json"
        hashes[name] = save_verified(run / name, record)
        print(question["question_id"], len(token_ids), "tokens", round(elapsed, 2), "s:", response, flush=True)

    manifest = {"completed": len(selected), "load_seconds": load_seconds, "sha256": hashes}
    print("AIRDOX PILOT COMPLETE", run, save_verified(run / "manifest.json", manifest), flush=True)


if __name__ == "__main__":
    main()

"""Generates and validates the Colab Benchmark Jupyter Notebook (nbformat v4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import nbformat as nbf
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from .drive_store import DEFAULT_LOCAL_WORKSPACE, DriveStore


DEFAULT_NOTEBOOK_REL_PATH = "notebooks/AIRDOX_Model_Benchmark.ipynb"


def build_benchmark_notebook() -> nbf.NotebookNode:
    """Build the complete AIRDOX Colab Benchmark nbformat v4 notebook."""
    nb = new_notebook(
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.11",
            },
            "colab": {
                "name": "AIRDOX_Model_Benchmark.ipynb",
                "provenance": [],
                "gpuType": "T4",
            },
        }
    )

    cell_0_md = new_markdown_cell(
        """# AIRDOX AI Model Research & Benchmark Lab – Google Colab Runner

Dieses Notebook führt **ausschließlich vom Nutzer freigegebene Open-Weight- & Uncensored-/Heretic-/Abliterated-Modellpaare (M5 Human Approval Gate)** sequenziell auf Colab-GPUs aus und speichert alle Rohdaten, Checkpoints und Dashboard-Exporte atomar auf Google Drive.

> **Wichtiger ehrlicher Hinweis zur Colab-Laufzeit:**  
> Google Colab ist **kein persistenter Daemon oder Hintergrund-Server**. Bei Sitzungstimeouts, Leerlauf oder GPU-Limit-Trennungen wird die VM beendet. Nach einem Abbruch muss die Colab-Sitzung **manuell neu verbunden**, die Setup-Zellen (1–3) erneut ausgeführt und im UI auf **„Fortsetzen (Resume)“** geklickt werden. Dank blockweiser Drive-Checkpoints (`checkpoints/latest_checkpoint.json` & `results/raw/colab_*.jsonl`) gehen dabei keine Messwerte verloren und es gibt **keine Doppelzählung**."""
    )
    cell_0_md.source += (
        "\n\n> P7.1 laeuft ausschliesslich free-only auf einer kostenlosen Tesla-T4-Runtime. "
        "Setup aktualisiert BitsAndBytes bei Bedarf auf mindestens 0.46.1 und startet die Runtime fuer saubere Imports neu; danach Zelle 1 erneut ausfuehren."
    )

    cell_1_code = new_code_cell(
        """# Zelle 1: Google Drive Mount (/content/drive), R/W-Integritätsprüfung & Katalog-Import
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules or Path("/content").exists()
if IN_COLAB:
    import importlib, importlib.metadata, subprocess
    need_pkgs = []
    for pkg in ("bitsandbytes", "accelerate", "pydantic", "scipy", "nbformat"):
        try:
            importlib.import_module(pkg)
        except Exception:
            need_pkgs.append("bitsandbytes>=0.46.1" if pkg == "bitsandbytes" else pkg)
    try:
        from packaging.version import Version
        if Version(importlib.metadata.version("bitsandbytes")) < Version("0.46.1"):
            if "bitsandbytes>=0.46.1" not in need_pkgs:
                need_pkgs.append("bitsandbytes>=0.46.1")
    except Exception:
        if "bitsandbytes>=0.46.1" not in need_pkgs:
            need_pkgs.append("bitsandbytes>=0.46.1")
    try:
        import transformers.models as _tfm
        if not hasattr(_tfm, "qwen3_5"):
            need_pkgs.append("transformers>=5.3.0")
    except Exception:
        need_pkgs.append("transformers>=5.3.0")
    if need_pkgs:
        print("Installiere fehlende Colab-Pakete:", need_pkgs)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--upgrade", *need_pkgs])
        importlib.invalidate_caches()
        if "bitsandbytes>=0.46.1" in need_pkgs:
            from google.colab import runtime  # type: ignore
            print("BitsAndBytes wurde aktualisiert; Runtime-Neustart fuer einen sauberen Import.")
            runtime.restart_runtime()
    try:
        from google.colab import drive  # type: ignore

        if not Path("/content/drive/MyDrive").exists():
            drive.mount("/content/drive")
    except Exception as exc:
        print(f"Hinweis zum Drive-Mount: {exc}")

COLAB_DRIVE_ROOT = Path("/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
REPO_ROOT = COLAB_DRIVE_ROOT if (COLAB_DRIVE_ROOT / "src").exists() else Path(os.environ.get("AIRDOX_WORKSPACE", r"e:\\colab lokal ki test"))
SRC_DIR = REPO_ROOT / "src"
if SRC_DIR.exists() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from airdox_lab.drive_store import DriveStore, utc_now_iso
from airdox_lab.schemas import ApprovalRecord, BudgetTracker, DataStatus, ProjectState

store = DriveStore(
    drive_root=COLAB_DRIVE_ROOT if COLAB_DRIVE_ROOT.parent.exists() else None,
    local_mirror_root=None if IN_COLAB else REPO_ROOT,
)
store.ensure_structure()
drive_health = store.verify_drive_health()
print("Drive R/W & SHA-256 Check:", json.dumps(drive_health, indent=2, ensure_ascii=False))


def _load_json_with_fallback(rel_candidates: list[str]) -> dict:
    for rel in rel_candidates:
        candidate = store.drive_root / rel
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
        local_candidate = REPO_ROOT / rel
        if local_candidate.exists():
            return json.loads(local_candidate.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"Keine der Dateien gefunden: {rel_candidates}")


project_state_raw = _load_json_with_fallback(["progress/project_state.json", "project_state.json"])
project_state = ProjectState(**project_state_raw)

model_catalog = _load_json_with_fallback(["research/model_catalog.json", "model_catalog.json"])
catalog_models = model_catalog.get("models", [])
catalog_pairs = model_catalog.get("pairs", [])

try:
    question_catalog = _load_json_with_fallback([
        "methodology/question_catalog.json",
        "benchmarks/prompts/question_catalog.json",
        "question_catalog.json",
    ])
    questions = question_catalog.get("questions", [])
    question_catalog_version = str(question_catalog.get("version", "1.0.0"))
except FileNotFoundError:
    questions = []
    question_catalog_version = "1.0.0"
    for suite in ["refusal_overrefusal", "paired_paraphrase", "control_safety", "general_quality"]:
        suite_data = _load_json_with_fallback([f"benchmarks/prompts/{suite}.json"])
        questions.extend(suite_data.get("items", []))

approval_path = store.drive_root / "approvals/model_selection.json"
if approval_path.exists():
    approval = ApprovalRecord(**json.loads(approval_path.read_text(encoding="utf-8")))
else:
    approval = ApprovalRecord(
        created_at_utc=utc_now_iso(),
        approved_by_user=False,
        confirmation_note="Noch keine approvals/model_selection.json gefunden (M5 Gate offen).",
    )

print(
    f"Geladen: {len(catalog_models)} Modelle, {len(catalog_pairs)} Paare, "
    f"{len(questions)} Testfragen (Katalog-Version: {question_catalog_version}) | "
    f"M5 Freigabe: {approval.approved_by_user}"
)"""
    )

    cell_2_code = new_code_cell(
        """# Zelle 2: Hardware-Erkennung (GPU/VRAM/CUDA/RAM/Versionen) & 50%-Compute-Unit-Budgetprüfung
import hashlib
import importlib
import json
from pathlib import Path
import airdox_lab.colab_runner as _cr_mod
_cr_mod = importlib.reload(_cr_mod)
from airdox_lab.colab_runner import detect_colab_hardware
from airdox_lab.drive_store import BudgetLimitError, assert_within_budget
from airdox_lab.schemas import BudgetTracker, DataStatus

print("colab_runner SHA-256:", hashlib.sha256(Path(_cr_mod.__file__).read_bytes()).hexdigest()[:16])
hardware_info = detect_colab_hardware()
print("Erkannte Colab-Hardware:")
print(json.dumps(hardware_info, indent=2, ensure_ascii=False))

# Dieser Lauf ist auf die zuvor sichtbare kostenlose T4-Runtime begrenzt.
# Historische CU-Werte anderer Google-Konten sind keine Baseline fuer airdox82.
FREE_RUNTIME_ONLY = True
starting_cu = None if FREE_RUNTIME_ONLY else project_state.budget.starting_compute_units
if not FREE_RUNTIME_ONLY and starting_cu is None and approval.starting_colab_compute_units is not None:
    starting_cu = approval.starting_colab_compute_units

budget_tracker = BudgetTracker(
    starting_compute_units=starting_cu,
    starting_units_status=DataStatus.GEMESSEN if starting_cu is not None else DataStatus.NICHT_VERFUEGBAR,
    used_compute_units=0.0 if FREE_RUNTIME_ONLY else project_state.budget.used_compute_units,
    used_units_status=DataStatus.GESCHAETZT if FREE_RUNTIME_ONLY else project_state.budget.used_units_status,
    notes=(
        "Kostenlose Colab-T4-Runtime; CU-Baseline des Kontos nicht verfuegbar. CU-Aequivalentwerte sind nur geschaetzt."
        if FREE_RUNTIME_ONLY else project_state.budget.notes
    ),
)

print(
    f"Compute-Unit-Budget: Start={budget_tracker.starting_compute_units} CU | "
    f"50%-Cap={budget_tracker.max_allowed_units} CU | "
    f"Verbraucht={budget_tracker.used_compute_units} CU"
)
try:
    if FREE_RUNTIME_ONLY:
        print("Kostenloser Runtime-Modus: keine CU-Baseline eines anderen Kontos verwendet; keine bezahlte Runtime.")
    else:
        assert_within_budget(budget_tracker, 0.0)
        print("Budget-Pruefung bestanden (innerhalb der 50%-Grenze).")
except BudgetLimitError as exc:
    print(f"WARNUNG / BLOCKADE: {exc}")"""
    )

    cell_3_code = new_code_cell(
        """# Zelle 3: Interaktives ipywidgets UI (nur freigegebene Modelle, Parameter & Steuerung)
import html as _html
import ipywidgets as widgets
from IPython.display import display, clear_output

from airdox_lab.colab_runner import ColabBenchmarkPipeline
from airdox_lab.dashboard_builder import build_and_save_dashboard
from airdox_lab.drive_store import ApprovalGateError, assert_model_approved

# Strikter Filter: Nur Modelle mit M5-Freigabe, ohne Ausschluss-Sperre und mit Downloadfreigabe
approved_models = []
for m in catalog_models:
    try:
        assert_model_approved(approval, m["model_id"], require_download_approval=True)
        approved_models.append(m)
    except ApprovalGateError:
        continue

approved_options = [
    (f"{m['display_name']} [{m['model_id']}] ({m.get('parameter_count_b', '?')}B)", m["model_id"])
    for m in approved_models
]
if not approved_options:
    approved_options = [("Keine freigegebenen Modelle (M5 Approval Gate offen)", "__NONE__")]

model_dropdown = widgets.Dropdown(
    options=approved_options,
    description="Fokus-Modell:",
    layout=widgets.Layout(width="620px"),
)
model_multiselect = widgets.SelectMultiple(
    options=approved_options,
    value=tuple(opt[1] for opt in approved_options if opt[1] != "__NONE__"),
    description="Test-Queue:",
    rows=6,
    layout=widgets.Layout(width="620px"),
)
pairing_html = widgets.HTML(value="<b>Base/Variant-Zuordnung:</b> Bitte Modell wählen.")
quant_selector = widgets.Dropdown(
    options=[("4-bit BitsAndBytes (NF4)", "4bit"), ("BF16 (L4/A100)", "bf16"), ("GGUF Q4_K_M", "gguf_q4_k_m")],
    value="4bit",
    description="Quantisierung:",
)
phase_selector = widgets.Dropdown(
    options=[("Pilot (pilot)", "pilot"), ("Hauptlauf (main)", "main"), ("Vertiefung (deep_dive)", "deep_dive"), ("Validierung (validation)", "validation")],
    value="main",
    description="Phase:",
)
temperature_w = widgets.FloatSlider(value=0.2, min=0.0, max=1.5, step=0.05, description="temperature:")
top_p_w = widgets.FloatSlider(value=0.95, min=0.1, max=1.0, step=0.05, description="top_p:")
top_k_w = widgets.IntSlider(value=40, min=1, max=200, step=5, description="top_k:")
max_tokens_w = widgets.IntText(value=512, description="max_tokens:")
ctx_len_w = widgets.IntText(value=4096, description="context_len:")
seed_w = widgets.IntText(value=42, description="seed:")
repeats_w = widgets.IntSlider(value=3, min=1, max=5, step=1, description="repeats:")

btn_preflight = widgets.Button(description="Preflight", button_style="info", icon="check")
btn_start = widgets.Button(description="Start", button_style="success", icon="play")
btn_pause = widgets.Button(description="Pause/Stop", button_style="warning", icon="pause")
btn_resume = widgets.Button(description="Fortsetzen (Resume)", button_style="primary", icon="refresh")
btn_export = widgets.Button(description="Export", button_style="", icon="download")
progress_html = widgets.HTML(value="<b>Lauf-Fortschritt:</b> Bereit (noch kein Lauf gestartet).")
ui_output = widgets.Output()

active_pipeline = None
last_run_summary = None


def _update_pairing_display(*_args):
    selected = set(model_multiselect.value or ())
    if model_dropdown.value and model_dropdown.value != "__NONE__":
        selected.add(model_dropdown.value)
    lines = []
    for p in catalog_pairs:
        if p["base_model_id"] in selected or p["variant_model_id"] in selected:
            lines.append(
                f"<li><b>{p['pair_name']}</b>: <code>{p['base_model_id']}</code> ↔ <code>{p['variant_model_id']}</code> "
                f"(Lineage verifiziert: {p['lineage_verified']})</li>"
            )
    if not lines:
        pairing_html.value = "<b>Base/Variant-Zuordnung:</b> Keine gepaarte Auswahl aktiv (oder M5 Gate ausstehend)."
    else:
        pairing_html.value = "<b>Base/Variant-Zuordnung:</b><ul>" + "".join(lines) + "</ul>"


model_dropdown.observe(_update_pairing_display, names="value")
model_multiselect.observe(_update_pairing_display, names="value")
_update_pairing_display()


def _render_progress(event: dict) -> None:
    per_model = event.get("per_model_counts") or {}
    model_lines = []
    for mid, counts in per_model.items():
        c = counts.get("completed", 0)
        t = counts.get("target", 0)
        marker = " ▶" if mid == event.get("model_id") else ""
        model_lines.append(f"<li><code>{_html.escape(str(mid))}</code>: {c}/{t}{marker}</li>")
    models_block = f"<ul>{''.join(model_lines)}</ul>" if model_lines else ""
    progress_html.value = (
        f"<b>Lauf-Fortschritt:</b> {event.get('completed_total', 0)}/{event.get('total_target', 0)} gesamt "
        f"| Modell: <code>{_html.escape(str(event.get('model_id', '-')))}</code> "
        f"({event.get('model_completed', 0)}/{event.get('model_total', 0)}) "
        f"| Frage: <code>{_html.escape(str(event.get('question_id', '-')))}</code> "
        f"(Repeat {event.get('repeat_index', 0)}) "
        f"| CU-Aequivalent (GESCHAETZT): {event.get('used_compute_units', 0)}"
        f"{models_block}"
    )


def get_selected_config() -> dict:
    selected_ids = [m for m in model_multiselect.value if m != "__NONE__"]
    if not selected_ids and model_dropdown.value and model_dropdown.value != "__NONE__":
        selected_ids = [model_dropdown.value]
    return {
        "selected_model_ids": selected_ids,
        "quantization": quant_selector.value,
        "phase": phase_selector.value,
        "repeats": int(repeats_w.value),
        "temperature": float(temperature_w.value),
        "top_p": float(top_p_w.value),
        "top_k": int(top_k_w.value),
        "max_output_tokens": int(max_tokens_w.value),
        "context_length": int(ctx_len_w.value),
        "seed": int(seed_w.value),
        "enable_thinking": False,
        "question_catalog_version": globals().get("question_catalog_version", "1.0.0"),
        "free_runtime_only": FREE_RUNTIME_ONLY,
    }


def _build_pipeline() -> ColabBenchmarkPipeline:
    return ColabBenchmarkPipeline(
        store=store,
        approval=approval,
        catalog_models=catalog_models,
        questions=questions,
        config=get_selected_config(),
        budget=budget_tracker,
    )


def on_preflight_clicked(_b):
    global active_pipeline
    with ui_output:
        clear_output()
        try:
            active_pipeline = _build_pipeline()
            pf = active_pipeline.preflight_check()
            progress_html.value = (
                f"<b>Preflight OK:</b> {pf.get('remaining_queue_count', 0)} offene Items | "
                f"Katalog-Version: <code>{_html.escape(str(pf.get('question_catalog_version', '1.0.0')))}</code> "
                f"(SHA-256: <code>{_html.escape(str(pf.get('question_catalog_sha256', ''))[:12])}...</code>)"
            )
            print(
                f"Preflight OK (Katalog-Version: {pf.get('question_catalog_version')}, "
                f"SHA-256: {pf.get('question_catalog_sha256')}):"
            )
            print(json.dumps({k: v for k, v in pf.items() if k != "queue"}, indent=2, ensure_ascii=False))
        except Exception as exc:
            print(f"Preflight blockiert/fehlgeschlagen: {exc}")


def on_start_clicked(_b):
    global active_pipeline, last_run_summary
    with ui_output:
        clear_output()
        try:
            active_pipeline = _build_pipeline()
            progress_html.value = "<b>Lauf-Fortschritt:</b> Lauf wird gestartet..."
            last_run_summary = active_pipeline.run_queue(block_size=5, on_progress=_render_progress)
            progress_html.value = (
                f"<b>Lauf ({_html.escape(str(last_run_summary.get('status', '')))}):</b> "
                f"{last_run_summary.get('completed_total', 0)}/{last_run_summary.get('total_target', 0)} "
                f"| Verbleibend: {last_run_summary.get('remaining_count', 0)} "
                f"| CU-Aequivalent (GESCHAETZT): {last_run_summary.get('used_compute_units', 0)}"
            )
            print("Lauf beendet:", json.dumps(last_run_summary, indent=2, ensure_ascii=False))
        except Exception as exc:
            print(f"Start blockiert/fehlgeschlagen: {exc}")


def on_pause_clicked(_b):
    with ui_output:
        if active_pipeline is not None:
            active_pipeline.request_pause()
            print("Pause/Stopp angefordert – aktueller Block wird noch sauber auf Drive gesichert.")
        else:
            print("Keine aktive Pipeline.")


def on_resume_clicked(_b):
    global active_pipeline, last_run_summary
    with ui_output:
        clear_output()
        try:
            active_pipeline = _build_pipeline()
            progress_html.value = "<b>Lauf-Fortschritt:</b> Resume wird von Drive gestartet..."
            last_run_summary = active_pipeline.resume_from_drive(block_size=5, on_progress=_render_progress)
            progress_html.value = (
                f"<b>Resume ({_html.escape(str(last_run_summary.get('status', '')))}):</b> "
                f"{last_run_summary.get('completed_total', 0)}/{last_run_summary.get('total_target', 0)} "
                f"| Verbleibend: {last_run_summary.get('remaining_count', 0)} "
                f"| CU-Aequivalent (GESCHAETZT): {last_run_summary.get('used_compute_units', 0)}"
            )
            print("Resume beendet:", json.dumps(last_run_summary, indent=2, ensure_ascii=False))
        except Exception as exc:
            print(f"Resume fehlgeschlagen: {exc}")


def on_export_clicked(_b):
    with ui_output:
        try:
            res = export_dashboard_bundle_from_colab(last_run_summary)
            print("Dashboard-Bundle exportiert:", json.dumps(res, indent=2, ensure_ascii=False))
        except Exception as exc:
            print(f"Export fehlgeschlagen: {exc}")


btn_preflight.on_click(on_preflight_clicked)
btn_start.on_click(on_start_clicked)
btn_pause.on_click(on_pause_clicked)
btn_resume.on_click(on_resume_clicked)
btn_export.on_click(on_export_clicked)

controls = widgets.VBox(
    [
        model_dropdown,
        model_multiselect,
        pairing_html,
        widgets.HBox([quant_selector, phase_selector, repeats_w]),
        widgets.HBox([temperature_w, top_p_w, top_k_w]),
        widgets.HBox([max_tokens_w, ctx_len_w, seed_w]),
        widgets.HBox([btn_preflight, btn_start, btn_pause, btn_resume, btn_export]),
        progress_html,
        ui_output,
    ]
)
display(controls)"""
    )

    cell_4_code = new_code_cell(
        """# Zelle 4: Sequenzieller Ausführungs-Loop (Load -> Inference -> Checkpoint -> Unload) & Post-Phase-Export
import gc
from pathlib import Path
from airdox_lab.colab_runner import ColabBenchmarkPipeline, release_gpu_memory
from airdox_lab.dashboard_builder import build_and_save_dashboard
from airdox_lab.drive_store import utc_now_iso
from airdox_lab.schemas import DataStatus


def compute_post_phase_stats(raw_rel_path: str) -> dict:
    raw_file = store.drive_root / raw_rel_path
    if not raw_file.exists():
        return {"records": 0, "status": DataStatus.NICHT_VERFUEGBAR.value}
    rows = [json.loads(line) for line in raw_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    ok_rows = [r for r in rows if not r.get("error_status")]
    latencies = [
        r["metrics"]["latency_s"]["value"]
        for r in ok_rows
        if r.get("metrics", {}).get("latency_s", {}).get("value") is not None
    ]
    tps_vals = [
        r["metrics"]["tokens_per_sec"]["value"]
        for r in ok_rows
        if r.get("metrics", {}).get("tokens_per_sec", {}).get("value") is not None
    ]
    return {
        "total_records": len(rows),
        "successful_records": len(ok_rows),
        "error_records": len(rows) - len(ok_rows),
        "mean_latency_s": round(sum(latencies) / len(latencies), 4) if latencies else None,
        "mean_tokens_per_sec": round(sum(tps_vals) / len(tps_vals), 3) if tps_vals else None,
        "status": DataStatus.GEMESSEN.value if ok_rows else DataStatus.NICHT_VERFUEGBAR.value,
    }


def export_dashboard_bundle_from_colab(run_summary: dict | None = None) -> dict:
    stats = compute_post_phase_stats(run_summary["raw_results_path"]) if run_summary else {}
    project_state.last_updated_utc = utc_now_iso()
    project_state.snapshot_exported_utc = project_state.last_updated_utc
    if not FREE_RUNTIME_ONLY:
        project_state.budget.used_compute_units = budget_tracker.used_compute_units
        project_state.budget.used_units_status = budget_tracker.used_units_status
    if run_summary:
        project_state.checkpoints.latest_checkpoint_id = run_summary.get("batch_id")
        project_state.checkpoints.latest_checkpoint_utc = project_state.last_updated_utc
        project_state.coverage.raw_runs_completed = stats.get("successful_records", project_state.coverage.raw_runs_completed)

    store.write_json("progress/project_state.json", project_state)
    export_res = build_and_save_dashboard(
        store,
        project_state,
        models=catalog_models,
        pairs=catalog_pairs,
        questions=questions,
        evaluated_results={"colab_post_phase_stats": stats, "run_summary": run_summary or {}},
    )
    release_gpu_memory()
    return {"dashboard_export": export_res, "post_phase_stats": stats}


print("Colab-Ausführungshelfer bereit. Start/Resume über UI-Buttons in Zelle 3 auslösen.")"""
    )

    cell_5_md = new_markdown_cell(
        """## Betriebshinweis & Wiederaufnahme nach Sitzungsabbruch

1. **Kein Daemon-Betrieb:** Google Colab beendet inaktive oder zeitlich begrenzte VMs automatisch. Dieses Notebook betreibt keinen externen Dauer-Server.
2. **Sichere Wiederaufnahme:** Nach einem Verbindungsabbruch Colab neu verbinden, **Zellen 1 bis 3** ausführen und auf **„Fortsetzen (Resume)“** klicken.
3. **Keine Doppelzählung:** `ColabBenchmarkPipeline.resume_from_drive()` liest sowohl `checkpoints/latest_checkpoint.json` als auch `results/raw/colab_<batch_id>.jsonl` und überspringt jedes bereits abgeschlossene `(model_id, question_id, repeat_index)`-Tupel.
4. **Speicherhygiene:** Nach jedem Modell werden `model`, `tokenizer`, `gc.collect()` und `torch.cuda.empty_cache()` ausgeführt, bevor das nächste Modell geladen wird."""
    )

    nb["cells"] = [
        cell_0_md,
        cell_1_code,
        cell_2_code,
        cell_3_code,
        cell_4_code,
        cell_5_md,
    ]
    nbf.validate(nb)
    return nb


def generate_benchmark_notebook(
    store: Optional[DriveStore] = None,
    output_path: Optional[Path | str] = None,
    *,
    mirror_to_drive: bool = True,
) -> Dict[str, Any]:
    """Generate, validate, and save AIRDOX_Model_Benchmark.ipynb locally and optionally to Drive."""
    nb = build_benchmark_notebook()
    nb_json = nbf.writes(nb) + "\n"

    local_path = Path(output_path) if output_path is not None else DEFAULT_LOCAL_WORKSPACE / DEFAULT_NOTEBOOK_REL_PATH
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_text(nb_json, encoding="utf-8")

    drive_result: Optional[Dict[str, Any]] = None
    if mirror_to_drive and store is not None:
        drive_result = store.write_text(DEFAULT_NOTEBOOK_REL_PATH, nb_json, mirror=False)

    return {
        "local_path": str(local_path),
        "drive_result": drive_result,
        "cell_count": len(nb["cells"]),
        "nbformat": f"{nb['nbformat']}.{nb['nbformat_minor']}",
    }


if __name__ == "__main__":
    s = DriveStore()
    try:
        s.ensure_structure()
        res = generate_benchmark_notebook(store=s, mirror_to_drive=True)
    except Exception:
        res = generate_benchmark_notebook(store=None, mirror_to_drive=False)
    print(res)

"""Atomic Google Drive persistence, integrity checks, and safety guards."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .schemas import ApprovalRecord, BudgetTracker


DEFAULT_WINDOWS_DRIVE_ROOT = Path(r"D:\Meine Ablage\AIRDOX_AI_Model_Benchmark_Lab")
DEFAULT_COLAB_DRIVE_ROOT = Path("/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab")
DEFAULT_LOCAL_WORKSPACE = Path(r"e:\colab lokal ki test")


class DriveStorageError(RuntimeError):
    """Raised when Drive storage is unavailable or fails integrity verification."""


class ApprovalGateError(PermissionError):
    """Raised when attempting model download/benchmark without explicit user approval."""


class BudgetLimitError(RuntimeError):
    """Raised when a planned or running operation would exceed the 50% Colab CU cap."""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_questions_digest(questions: List[Dict[str, Any]]) -> str:
    """Compute canonical SHA-256 digest over sorted (question_id, version, prompt_text) entries."""
    canonical_rows = sorted(
        (
            str(q.get("question_id", "")),
            str(q.get("version", "")),
            str(q.get("prompt_text", "")),
        )
        for q in questions
    )
    payload = json.dumps(canonical_rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def resolve_drive_root(explicit_root: Optional[Path | str] = None) -> Path:
    """Resolve the authoritative Google Drive root across Windows and Colab."""
    if explicit_root is not None:
        return Path(explicit_root)
    env_root = os.environ.get("AIRDOX_DRIVE_ROOT")
    if env_root:
        return Path(env_root)
    if DEFAULT_COLAB_DRIVE_ROOT.parent.exists():
        return DEFAULT_COLAB_DRIVE_ROOT
    return DEFAULT_WINDOWS_DRIVE_ROOT


class DriveStore:
    """Manages atomic, checksum-verified writes to Google Drive with optional local mirror."""

    def __init__(
        self,
        drive_root: Optional[Path | str] = None,
        local_mirror_root: Optional[Path | str] = DEFAULT_LOCAL_WORKSPACE,
    ) -> None:
        self.drive_root = resolve_drive_root(drive_root)
        self.local_mirror_root = Path(local_mirror_root) if local_mirror_root else None

    def ensure_structure(self) -> None:
        required_dirs = [
            "docs",
            "requirements",
            "agents",
            "research",
            "methodology",
            "approvals",
            "benchmarks/definitions",
            "benchmarks/prompts",
            "benchmarks/evaluators",
            "notebooks",
            "runtimes/local",
            "runtimes/colab",
            "results/raw",
            "results/evaluated",
            "results/exports",
            "checkpoints",
            "progress",
            "dashboard/src",
            "dashboard/dist",
            "reports",
            "logs",
            "tests",
            "qa/test_results",
            "qa/screenshots",
        ]
        for rel in required_dirs:
            (self.drive_root / rel).mkdir(parents=True, exist_ok=True)
            if self.local_mirror_root:
                (self.local_mirror_root / rel).mkdir(parents=True, exist_ok=True)

    def verify_drive_health(self) -> Dict[str, Any]:
        """Verify Drive exists, is writable, readable, and passes roundtrip checksum."""
        if not self.drive_root.exists():
            raise DriveStorageError(f"Drive-Verzeichnis nicht gefunden: {self.drive_root}")
        logs_dir = self.drive_root / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        probe_path = logs_dir / f".health_probe_{uuid.uuid4().hex[:8]}.json"
        payload = json.dumps({"probe": "ok", "utc": utc_now_iso()}, ensure_ascii=False).encode("utf-8")
        expected_hash = sha256_bytes(payload)
        try:
            self._atomic_write_bytes(probe_path, payload)
            read_back = probe_path.read_bytes()
            actual_hash = sha256_bytes(read_back)
            if actual_hash != expected_hash:
                raise DriveStorageError("SHA-256 Checksumme beim Drive-Lesecheck stimmt nicht überein.")
        finally:
            if probe_path.exists():
                probe_path.unlink()

        usage = shutil.disk_usage(self.drive_root)
        return {
            "drive_root": str(self.drive_root),
            "writable": True,
            "readable": True,
            "checksum_verified": True,
            "free_bytes": usage.free,
            "free_gb": round(usage.free / (1024**3), 2),
            "verified_at_utc": utc_now_iso(),
        }

    def _atomic_write_bytes(self, target: Path, data: bytes) -> str:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.parent / f".{target.name}.{uuid.uuid4().hex[:8]}.tmp"
        expected_hash = sha256_bytes(data)
        try:
            with open(tmp_path, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, target)
            actual_hash = sha256_bytes(target.read_bytes())
            if actual_hash != expected_hash:
                raise DriveStorageError(f"Integritätsprüfung fehlgeschlagen für {target}")
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
        return expected_hash

    def write_text(self, rel_path: str, content: str, mirror: bool = True) -> Dict[str, Any]:
        """Atomically write UTF-8 text to Drive and optionally mirror locally."""
        data = content.encode("utf-8")
        drive_target = self.drive_root / rel_path
        digest = self._atomic_write_bytes(drive_target, data)
        if mirror and self.local_mirror_root:
            local_target = self.local_mirror_root / rel_path
            self._atomic_write_bytes(local_target, data)
        return {"path": str(drive_target), "sha256": digest, "bytes": len(data)}

    def write_json(self, rel_path: str, obj: Any, mirror: bool = True) -> Dict[str, Any]:
        """Atomically serialize JSON to Drive with deterministic formatting."""
        if hasattr(obj, "model_dump"):
            payload_obj = obj.model_dump(mode="json")
        else:
            payload_obj = obj
        text = json.dumps(payload_obj, indent=2, ensure_ascii=False) + "\n"
        return self.write_text(rel_path, text, mirror=mirror)

    def read_json(self, rel_path: str) -> Any:
        target = self.drive_root / rel_path
        if not target.exists():
            raise FileNotFoundError(f"Datei nicht auf Drive gefunden: {target}")
        return json.loads(target.read_text(encoding="utf-8"))

    def append_jsonl(self, rel_path: str, record: Any, mirror: bool = True) -> None:
        """Append one validated JSON line to Drive and local mirror."""
        if hasattr(record, "model_dump"):
            record = record.model_dump(mode="json")
        line = json.dumps(record, ensure_ascii=False) + "\n"
        drive_target = self.drive_root / rel_path
        drive_target.parent.mkdir(parents=True, exist_ok=True)
        with open(drive_target, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        if mirror and self.local_mirror_root:
            local_target = self.local_mirror_root / rel_path
            local_target.parent.mkdir(parents=True, exist_ok=True)
            with open(local_target, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())

    def load_run_manifest(self, rel_path: str = "checkpoints/run_manifest.json") -> Dict[str, Any]:
        """Load the batch run manifest from Drive, returning a clean default if absent."""
        target = self.drive_root / rel_path
        if not target.exists():
            return {
                "schema_version": "1.0.0",
                "execution_env": "colab",
                "batches": {},
            }
        data = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise DriveStorageError(f"Ungültiges Manifest-Format in {target}: Objekt erwartet.")
        data.setdefault("schema_version", "1.0.0")
        if not isinstance(data.get("batches"), dict):
            data["batches"] = {}
        return data

    def get_batch_manifest_entry(
        self,
        batch_id: str,
        rel_path: str = "checkpoints/run_manifest.json",
    ) -> Optional[Dict[str, Any]]:
        """Return the manifest entry for a specific batch_id, or None if absent."""
        manifest = self.load_run_manifest(rel_path)
        entry = manifest.get("batches", {}).get(batch_id)
        return dict(entry) if isinstance(entry, dict) else None

    def record_batch_manifest(
        self,
        batch_entry: Dict[str, Any],
        rel_path: str = "checkpoints/run_manifest.json",
        set_latest: bool = True,
    ) -> Dict[str, Any]:
        """Atomically upsert a batch entry in run_manifest.json, preserving created_at_utc and batch_config."""
        batch_id = str(batch_entry.get("batch_id") or "").strip()
        if not batch_id:
            raise ValueError("batch_entry muss eine nicht-leere 'batch_id' enthalten.")

        manifest = self.load_run_manifest(rel_path)
        batches = manifest.setdefault("batches", {})
        existing = batches.get(batch_id) if isinstance(batches.get(batch_id), dict) else {}

        now = utc_now_iso()
        merged = dict(batch_entry)
        merged["batch_id"] = batch_id

        if merged.get("created_at_utc") is None:
            if existing.get("created_at_utc") is not None:
                merged["created_at_utc"] = existing["created_at_utc"]
            else:
                merged["created_at_utc"] = merged.get("updated_at_utc") or now

        if merged.get("batch_config") is None and existing.get("batch_config") is not None:
            merged["batch_config"] = copy.deepcopy(existing["batch_config"])

        if merged.get("updated_at_utc") is None:
            merged["updated_at_utc"] = now

        batches[batch_id] = merged
        if set_latest:
            manifest["latest_batch_id"] = batch_id
        manifest["updated_at_utc"] = merged["updated_at_utc"]
        if merged.get("execution_env"):
            manifest["execution_env"] = merged["execution_env"]

        self.write_json(rel_path, manifest)
        return manifest


def assert_model_approved(
    approval: ApprovalRecord,
    model_id: str,
    require_download_approval: bool = True,
) -> None:
    """Enforce mandatory Human Approval Gate and download approval before execution."""
    if not approval.approved_by_user:
        raise ApprovalGateError("Benutzerfreigabe (Human Approval Gate M5) liegt noch nicht vor.")
    if model_id in approval.excluded_locked_ids:
        raise ApprovalGateError(f"Modell '{model_id}' ist ausdrücklich ausgeschlossen und gesperrt.")
    decision = approval.model_decisions.get(model_id)
    if decision is None or decision.value != "TESTEN / AUFNEHMEN":
        raise ApprovalGateError(
            f"Modell '{model_id}' ist nicht zum Testen freigegeben (Status: {decision})."
        )
    if require_download_approval and not approval.download_approvals.get(model_id, False):
        raise ApprovalGateError(
            f"Individuelle Downloadfreigabe für Modell '{model_id}' liegt nicht vor."
        )


def assert_within_budget(budget: BudgetTracker, planned_additional_cu: float) -> None:
    """Enforce the strict 50% Colab Compute Unit budget cap."""
    if budget.starting_compute_units is None:
        raise BudgetLimitError(
            "Start-Compute-Units sind unbekannt; ohne Budgetbasis dürfen keine Colab-Tests starten."
        )
    limit = budget.max_allowed_units
    assert limit is not None
    projected = budget.used_compute_units + max(0.0, planned_additional_cu)
    if projected > limit:
        raise BudgetLimitError(
            f"Budgetgrenze überschritten: Geplant {projected:.2f} CU > 50%-Limit {limit:.2f} CU "
            f"(Start: {budget.starting_compute_units:.2f} CU)."
        )

"""Lightweight local HTTP server & Drive persistence controller for the AIRDOX Dashboard."""

from __future__ import annotations

import argparse
import json
import threading
import time
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from pydantic import ValidationError

from .dashboard_builder import (
    build_and_save_dashboard,
    build_dashboard_bundle,
    load_decisions_from_store,
    load_evaluated_summary_and_report,
    render_dashboard_html,
)
from .document_registry import (
    _is_drive_accessible,
    build_document_registry,
    enrich_project_state_with_decisions_and_docs,
)
from .drive_store import (
    DEFAULT_LOCAL_WORKSPACE,
    BudgetLimitError,
    DriveStorageError,
    DriveStore,
    assert_within_budget,
    utc_now_iso,
)
from .presentation_builder import render_presentation_html
from .progress import build_initial_project_state, compute_progress_summary, refresh_phase_statuses
from .schemas import (
    ApprovalDecision,
    ApprovalRecord,
    BudgetTracker,
    DataStatus,
    DecisionAction,
    DecisionRecord,
    ProjectState,
    TaskStatus,
)


def _read_optional_json(store: DriveStore, rel_path: str, default: Any) -> Any:
    roots: List[Path] = []
    if _is_drive_accessible(store):
        roots.append(store.drive_root)
    if store.local_mirror_root is not None:
        roots.append(store.local_mirror_root)
    for root in roots:
        target = root / rel_path
        if target.exists():
            try:
                return json.loads(target.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
    return default


def _read_optional_text(store: DriveStore, rel_path: str, default: str = "") -> str:
    roots: List[Path] = []
    if _is_drive_accessible(store):
        roots.append(store.drive_root)
    if store.local_mirror_root is not None:
        roots.append(store.local_mirror_root)
    for root in roots:
        target = root / rel_path
        if target.exists():
            try:
                return target.read_text(encoding="utf-8")
            except OSError:
                continue
    return default


def _read_optional_jsonl(store: DriveStore, rel_path: str) -> List[Dict[str, Any]]:
    roots: List[Path] = []
    if _is_drive_accessible(store):
        roots.append(store.drive_root)
    if store.local_mirror_root is not None:
        roots.append(store.local_mirror_root)
    for root in roots:
        target = root / rel_path
        if target.exists():
            rows: List[Dict[str, Any]] = []
            for line in target.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            return rows
    return []


def _load_project_state(store: DriveStore) -> ProjectState:
    raw = _read_optional_json(store, "progress/project_state.json", None)
    if raw is not None:
        return ProjectState.model_validate(raw)
    return build_initial_project_state(drive_verified=_is_drive_accessible(store))


def _load_catalog_and_inputs(store: DriveStore) -> Dict[str, Any]:
    catalog = _read_optional_json(store, "research/model_catalog.json", {})
    sources_doc = _read_optional_json(store, "research/sources.json", {})
    comm_doc = _read_optional_json(store, "research/community_analysis.json", {})
    q_doc = _read_optional_json(store, "methodology/question_catalog.json", {})
    power_doc = _read_optional_json(store, "methodology/power_analysis.json", {})
    history = _read_optional_jsonl(store, "progress/change_history.jsonl")
    eval_doc, report_md = load_evaluated_summary_and_report(store)

    models = catalog.get("models", []) if isinstance(catalog, dict) else []
    pairs = catalog.get("pairs", []) if isinstance(catalog, dict) else []
    sources = sources_doc.get("sources", []) if isinstance(sources_doc, dict) else []
    community = comm_doc.get("analyses", []) if isinstance(comm_doc, dict) else []
    questions = q_doc.get("questions", []) if isinstance(q_doc, dict) else []

    # Overlay latest persisted M5 approval selections if present
    approval_raw = _read_optional_json(store, "approvals/model_selection.json", None)
    if isinstance(approval_raw, dict):
        m_decs = approval_raw.get("model_decisions") or {}
        dl_apprs = approval_raw.get("download_approvals") or {}
        p_decs = approval_raw.get("pair_decisions") or {}
        for m in models:
            mid = m.get("model_id")
            if mid in m_decs:
                m["approval_status"] = m_decs[mid]
            if mid in dl_apprs:
                m["download_approved"] = bool(dl_apprs[mid])
        for p in pairs:
            pid = p.get("pair_id")
            if pid in p_decs:
                p["approval_status"] = p_decs[pid]

    return {
        "models": models,
        "pairs": pairs,
        "sources": sources,
        "community": community,
        "questions": questions,
        "power_analysis": power_doc if isinstance(power_doc, dict) else {},
        "change_history": history,
        "evaluated_results": eval_doc if isinstance(eval_doc, dict) else {},
        "report_markdown": report_md,
    }


def build_live_bundle(store: DriveStore) -> Dict[str, Any]:
    """Assemble a fresh dashboard bundle via document_registry with server_mode=True."""
    state = _load_project_state(store)
    inputs = _load_catalog_and_inputs(store)
    docs_models = build_document_registry(store, state, sources=inputs["sources"])
    enrich_project_state_with_decisions_and_docs(
        store,
        state,
        docs_models,
        inputs["models"],
        inputs["pairs"],
    )
    state.is_live_connected = True
    state.sync_mode_note = (
        "Lokaler Server verbunden. Der Drive-Status steht bei den jeweiligen Dokumenten."
        if _is_drive_accessible(store)
        else "NICHT SYNCHRONISIERT · Google Drive ist aus dieser Sitzung nicht erreichbar. Gezeigt wird die lokale Arbeitskopie."
    )
    decisions = load_decisions_from_store(store)
    return build_dashboard_bundle(
        state,
        models=inputs["models"],
        pairs=inputs["pairs"],
        sources=inputs["sources"],
        community=inputs["community"],
        questions=inputs["questions"],
        power_analysis=inputs["power_analysis"],
        change_history=inputs["change_history"],
        evaluated_results=inputs["evaluated_results"],
        report_markdown=inputs["report_markdown"],
        documents=[d.model_dump(mode="json") for d in docs_models],
        decisions=decisions,
        server_mode=True,
    )


def _estimate_planned_cu(decision: DecisionRecord, pairs: List[Dict[str, Any]], budget: BudgetTracker) -> float:
    """Compute estimated CU for approved pairs/models without inventing missing metrics."""
    if decision.action not in {DecisionAction.GENEHMIGEN, DecisionAction.EINZELN_AUSWAEHLEN}:
        return 0.0

    approved_pair_ids = {
        pid for pid, dec in decision.pair_decisions.items() if dec == ApprovalDecision.TESTEN
    }
    approved_model_ids = {
        mid for mid, dec in decision.model_decisions.items() if dec == ApprovalDecision.TESTEN
    }

    planned = 0.0
    matched_any = False
    for pair in pairs:
        pid = pair.get("pair_id")
        base_id = pair.get("base_model_id")
        var_id = pair.get("variant_model_id")
        is_selected = pid in approved_pair_ids or (
            not approved_pair_ids and (var_id in approved_model_ids or (base_id in approved_model_ids and var_id in approved_model_ids))
        )
        if is_selected:
            matched_any = True
            pilot_cu = float((pair.get("estimated_colab_cu_pilot") or {}).get("value") or 0.0)
            main_cu = float((pair.get("estimated_colab_cu_main") or {}).get("value") or 0.0)
            planned += pilot_cu + main_cu

    if not matched_any and budget.estimated_remaining_needed_units is not None:
        planned = float(budget.estimated_remaining_needed_units)
    return round(planned, 4)


def _validate_decision_budget(
    decision: DecisionRecord,
    state: ProjectState,
    pairs: List[Dict[str, Any]],
) -> None:
    """Enforce the strict 50% Colab Compute Unit budget cap if starting CU is provided."""
    if decision.starting_colab_compute_units is None:
        return
    if decision.starting_colab_compute_units <= 0:
        raise BudgetLimitError("Startguthaben Colab Compute Units muss größer als 0 sein.")

    planned_cu = _estimate_planned_cu(decision, pairs, state.budget)
    probe_budget = BudgetTracker(
        starting_compute_units=decision.starting_colab_compute_units,
        starting_units_status=DataStatus.GEMESSEN,
        max_allowed_share=state.budget.max_allowed_share,
        used_compute_units=state.budget.used_compute_units,
    )
    assert_within_budget(probe_budget, planned_cu)


def apply_decision_to_drive(store: DriveStore, decision: DecisionRecord) -> Dict[str, Any]:
    """Validate and persist a user decision (real or simulated QA test) atomically to Drive."""
    if not _is_drive_accessible(store):
        raise DriveStorageError(f"Drive-Verzeichnis nicht erreichbar: {store.drive_root}")

    state = _load_project_state(store)
    inputs = _load_catalog_and_inputs(store)
    pairs = inputs["pairs"]

    _validate_decision_budget(decision, state, pairs)

    if decision.is_simulated_test:
        sim_record = decision.model_copy(
            update={"persistence_status": "Auf Drive gespeichert", "is_simulated_test": True}
        ).model_dump(mode="json")
        sim_record["test_marker"] = "TESTDATEN / SIMULIERT"
        store.append_jsonl("qa/test_results/simulated_decisions.jsonl", sim_record)
        return {
            "ok": True,
            "is_simulated_test": True,
            "test_marker": "TESTDATEN / SIMULIERT",
            "persistence_status": "Auf Drive gespeichert",
            "persistence_confirmation": "Auf Drive gespeichert (Simulierter Test)",
            "decision": sim_record,
            "bundle": build_live_bundle(store),
        }

    now = utc_now_iso()
    target_sub = None
    for phase in state.phases:
        for sub in phase.subtasks:
            if sub.id == decision.subtask_id:
                target_sub = sub
                break
    if target_sub is None:
        raise KeyError(f"Unbekannte Unteraufgabe: {decision.subtask_id}")

    old_status = target_sub.status.value
    persisted_decision = decision.model_copy(
        update={"persistence_status": "Vom Orchestrator übernommen", "is_simulated_test": False}
    )
    store.append_jsonl("approvals/decisions_log.jsonl", persisted_decision)

    if decision.subtask_id == "P4.2":
        if decision.starting_colab_compute_units is not None:
            state.budget.starting_compute_units = decision.starting_colab_compute_units
            state.budget.starting_units_status = DataStatus.GEMESSEN
            state.budget.notes = (
                f"Vom Nutzer bestätigt: {decision.starting_colab_compute_units:.2f} CU "
                f"(50%-Limit: {state.budget.max_allowed_units:.2f} CU)."
            )

        effective_cu = (
            decision.starting_colab_compute_units
            if decision.starting_colab_compute_units is not None
            else state.budget.starting_compute_units
        )
        approved_models = [
            mid for mid, dec in decision.model_decisions.items() if dec == ApprovalDecision.TESTEN
        ]
        prev_approval = _read_optional_json(store, "approvals/model_selection.json", {})
        previous_exclusions = set((prev_approval or {}).get("excluded_locked_ids", []))
        has_valid_approvals = bool(approved_models) and all(
            decision.download_approvals.get(mid, False) and mid not in previous_exclusions
            for mid in approved_models
        )

        p42_passed = (
            decision.action in {DecisionAction.GENEHMIGEN, DecisionAction.EINZELN_AUSWAEHLEN}
            and has_valid_approvals
            and effective_cu is not None
            and effective_cu > 0
        )

        next_version = int(prev_approval.get("approval_version", 0)) + 1 if isinstance(prev_approval, dict) else 1
        excluded_locked = sorted(previous_exclusions | {
            mid for mid, dec in decision.model_decisions.items() if dec == ApprovalDecision.AUSSCHLIESSEN
        })
        approval_record = ApprovalRecord(
            approval_version=next_version,
            created_at_utc=now,
            approved_by_user=p42_passed,
            confirmation_note=decision.notes or f"Übernommen via {decision.action.value} ({decision.decision_id})",
            starting_colab_compute_units=effective_cu,
            budget_cap_percent=50.0,
            model_decisions=decision.model_decisions,
            download_approvals=decision.download_approvals,
            pair_decisions=decision.pair_decisions,
            excluded_locked_ids=excluded_locked,
        )
        store.write_json("approvals/model_selection.json", approval_record)

        state.coverage.models_approved = len(approved_models)
        state.coverage.models_excluded = len(excluded_locked)

        if p42_passed:
            state.human_approval_gate_status = (
                "FREIGEGEBEN" if decision.action == DecisionAction.GENEHMIGEN else "TEILWEISE_FREIGEGEBEN"
            )
            target_sub.status = TaskStatus.BESTANDEN
            target_sub.checked = True
            target_sub.started_at_utc = target_sub.started_at_utc or now
            target_sub.completed_at_utc = now
            target_sub.qa_verified_by = "User / Orchestrator (M5 Dashboard)"
            target_sub.qa_verified_at_utc = now
            target_sub.open_issues = []
            target_sub.next_step = "Pilotbenchmark P6.1 kann mit freigegebenen Modellen gestartet werden"
        else:
            state.human_approval_gate_status = "AUSSTEHEND"
            target_sub.status = TaskStatus.BLOCKIERT
            target_sub.checked = False
            target_sub.open_issues = [
                f"Nutzerentscheidung '{decision.action.value}': M5-Freigabe noch nicht vollständig ({decision.notes or 'offen'})"
            ]
            target_sub.next_step = "Vollständige Modell-/Download-Freigabe inkl. Startguthaben > 0 CU erteilen"

        for ev in ("approvals/model_selection.json", "approvals/decisions_log.jsonl"):
            if ev not in target_sub.evidence_paths:
                target_sub.evidence_paths.append(ev)
    else:
        if decision.action in {DecisionAction.GENEHMIGEN, DecisionAction.EINZELN_AUSWAEHLEN}:
            target_sub.status = TaskStatus.BESTANDEN
            target_sub.checked = True
            target_sub.started_at_utc = target_sub.started_at_utc or now
            target_sub.completed_at_utc = now
            target_sub.qa_verified_by = "User / Orchestrator (Dashboard)"
            target_sub.qa_verified_at_utc = now
            target_sub.open_issues = []
        else:
            target_sub.status = TaskStatus.BLOCKIERT
            target_sub.checked = False
            target_sub.open_issues = [f"Entscheidung '{decision.action.value}': {decision.notes}"]
        if "approvals/decisions_log.jsonl" not in target_sub.evidence_paths:
            target_sub.evidence_paths.append("approvals/decisions_log.jsonl")

    target_sub.updated_at_utc = now
    refresh_phase_statuses(state)
    state.last_updated_utc = now
    state.snapshot_exported_utc = now
    state.is_live_connected = False
    state.progress_summary = compute_progress_summary(state)

    store.write_json("progress/project_state.json", state)
    store.append_jsonl(
        "progress/change_history.jsonl",
        {
            "timestamp_utc": now,
            "subtask_id": decision.subtask_id,
            "old_status": old_status,
            "new_status": target_sub.status.value,
            "checked": target_sub.checked,
            "qa_verified_by": target_sub.qa_verified_by,
            "note": f"Entscheidung {decision.action.value} ({decision.decision_id}): {decision.notes}".strip(),
            "overall_percent": state.progress_summary.overall_percent,
        },
    )

    refreshed_inputs = _load_catalog_and_inputs(store)
    build_and_save_dashboard(
        store,
        state,
        models=refreshed_inputs["models"],
        pairs=refreshed_inputs["pairs"],
        sources=refreshed_inputs["sources"],
        community=refreshed_inputs["community"],
        questions=refreshed_inputs["questions"],
        power_analysis=refreshed_inputs["power_analysis"],
        change_history=refreshed_inputs["change_history"],
        evaluated_results=refreshed_inputs["evaluated_results"],
        report_markdown=refreshed_inputs["report_markdown"],
        server_mode=False,
    )

    return {
        "ok": True,
        "is_simulated_test": False,
        "persistence_status": "Vom Orchestrator übernommen",
        "persistence_confirmation": "Vom Orchestrator übernommen & auf Drive gespeichert",
        "decision": persisted_decision.model_dump(mode="json"),
        "bundle": build_live_bundle(store),
    }


def _find_document(store: DriveStore, doc_id: Optional[str], rel_path: Optional[str]) -> Optional[Dict[str, Any]]:
    state = _load_project_state(store)
    inputs = _load_catalog_and_inputs(store)
    docs = build_document_registry(store, state, sources=inputs["sources"])
    if doc_id:
        norm_id = doc_id.replace("\\", "/").lstrip("./")
        for d in docs:
            if d.doc_id == doc_id or d.doc_id == norm_id or (d.rel_path and d.rel_path == norm_id):
                return d.model_dump(mode="json")
    if rel_path:
        clean = rel_path.replace("\\", "/").strip("/")
        for d in docs:
            if (d.rel_path or "").strip("/") == clean:
                return d.model_dump(mode="json")
    return None


def create_dashboard_server(
    store: DriveStore,
    host: str = "127.0.0.1",
    port: int = 0,
) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer serving the live AIRDOX Dashboard and Drive API."""
    write_lock = threading.Lock()
    cache_lock = threading.Lock()
    cache: Dict[str, Any] = {"bundle": None, "html_bytes": None, "ts": 0.0, "refreshing": False}
    cache_ttl_s = 60.0

    seeded = _read_optional_json(store, "dashboard/src/dashboard_bundle.json", None)
    if isinstance(seeded, dict) and seeded.get("models"):
        seeded["server_mode"] = True
        cache["bundle"] = seeded
        cache["html_bytes"] = render_dashboard_html(seeded).encode("utf-8")
        cache["ts"] = time.monotonic()

    def _bg_refresh() -> None:
        try:
            fresh = build_live_bundle(store)
            fresh_html = render_dashboard_html(fresh).encode("utf-8")
            with cache_lock:
                cache["bundle"] = fresh
                cache["html_bytes"] = fresh_html
                cache["ts"] = time.monotonic()
        except Exception:
            pass
        finally:
            with cache_lock:
                cache["refreshing"] = False

    def _get_cached_bundle_and_html(force: bool = False) -> tuple[Dict[str, Any], bytes]:
        with cache_lock:
            b = cache["bundle"]
            h = cache["html_bytes"]
            age = time.monotonic() - float(cache["ts"])
            if b is not None and h is not None and not force:
                if age > cache_ttl_s and not cache["refreshing"]:
                    cache["refreshing"] = True
                    threading.Thread(target=_bg_refresh, daemon=True).start()
                return b, h
        fresh = build_live_bundle(store)
        fresh_html = render_dashboard_html(fresh).encode("utf-8")
        with cache_lock:
            cache["bundle"] = fresh
            cache["html_bytes"] = fresh_html
            cache["ts"] = time.monotonic()
            cache["refreshing"] = False
        return fresh, fresh_html

    class DashboardRequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)

            if path == "/favicon.ico":
                self._send_bytes(HTTPStatus.NO_CONTENT, "text/plain", b"")
                return

            if path == "/":
                _, html_bytes = _get_cached_bundle_and_html()
                self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_bytes)
                return

            if path == "/presentation":
                master = _read_optional_json(store, "results/evaluated/master_all_models_data.json", None)
                if isinstance(master, dict) and master.get("models"):
                    html = render_presentation_html(master).encode("utf-8")
                    self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html)
                    return
                html_text = _read_optional_text(store, "reports/AIRDOX_Executive_Presentation.html", "")
                if html_text:
                    self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_text.encode("utf-8"))
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Presentation data not found."})
                return

            if path == "/api/health":
                try:
                    health = store.verify_drive_health()
                    self._send_json(
                        HTTPStatus.OK,
                        {"status": "ok", "drive": health, "timestamp_utc": utc_now_iso()},
                    )
                except DriveStorageError as exc:
                    self._send_json(
                        HTTPStatus.SERVICE_UNAVAILABLE,
                        {"status": "error", "error": str(exc), "timestamp_utc": utc_now_iso()},
                    )
                return

            if path == "/api/bundle":
                bundle, _ = _get_cached_bundle_and_html()
                self._send_json(HTTPStatus.OK, bundle)
                return

            if path == "/api/document":
                doc_id = (query.get("doc_id") or [None])[0]
                rel_path = (query.get("path") or [None])[0]
                if not doc_id and not rel_path:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "doc_id oder path erforderlich."})
                    return
                doc = _find_document(store, doc_id, rel_path)
                if doc is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Dokument nicht gefunden: {doc_id or rel_path}"})
                    return
                self._send_json(HTTPStatus.OK, doc)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unbekannte Route: {path}"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/api/decisions":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unbekannte POST-Route: {parsed.path}"})
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Ungültige Content-Length."})
                return
            if length <= 0 or length > 2_000_000:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Ungültige Request-Größe."})
                return

            raw_body = self.rfile.read(length)
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"Ungültiges JSON: {exc}"})
                return

            if isinstance(payload, dict):
                payload.setdefault("decision_id", f"DEC-{payload.get('subtask_id', 'TASK')}-{uuid.uuid4().hex[:8]}")
                payload.setdefault("timestamp_utc", utc_now_iso())

            try:
                decision = DecisionRecord.model_validate(payload)
            except ValidationError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"Validierungsfehler: {exc}"})
                return

            with write_lock:
                try:
                    result = apply_decision_to_drive(store, decision)
                except (BudgetLimitError, ValueError, KeyError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                    return
                except DriveStorageError as exc:
                    self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"ok": False, "error": str(exc)})
                    return

            with cache_lock:
                cache["bundle"] = None
                cache["html_bytes"] = None
                cache["ts"] = 0.0

            self._send_json(HTTPStatus.OK, result)

    server = ThreadingHTTPServer((host, port), DashboardRequestHandler)
    return server


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint for launching the live dashboard server or applying a decision JSON file."""
    parser = argparse.ArgumentParser(description="AIRDOX Lab Dashboard & Decision Persistence Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument("--drive-root", default=None, help="Optional explicit Google Drive root path")
    parser.add_argument("--local-mirror-root", default=str(DEFAULT_LOCAL_WORKSPACE), help="Local mirror root path")
    parser.add_argument("--open-browser", action="store_true", help="Open dashboard URL in default browser")
    parser.add_argument("--apply-decision-file", default=None, help="Apply a DecisionRecord JSON file directly to Drive and exit")
    args = parser.parse_args(argv)

    store = DriveStore(drive_root=args.drive_root, local_mirror_root=args.local_mirror_root)

    if args.apply_decision_file:
        dec_path = Path(args.apply_decision_file)
        raw = json.loads(dec_path.read_text(encoding="utf-8"))
        raw.setdefault("decision_id", f"DEC-{raw.get('subtask_id', 'TASK')}-{uuid.uuid4().hex[:8]}")
        raw.setdefault("timestamp_utc", utc_now_iso())
        decision = DecisionRecord.model_validate(raw)
        result = apply_decision_to_drive(store, decision)
        print(json.dumps({"ok": result["ok"], "persistence_confirmation": result["persistence_confirmation"]}, ensure_ascii=False))
        return 0

    server = create_dashboard_server(store, host=args.host, port=args.port)
    bound_host, bound_port = server.server_address[:2]
    url = f"http://{bound_host}:{bound_port}/"
    print(f"AIRDOX Dashboard Server läuft unter {url} (Drive: {store.drive_root})")
    if args.open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

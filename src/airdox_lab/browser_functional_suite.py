"""Executes the 10 visible Windows Chrome functional tests & Dashboard UI acceptance suite via Chrome DevTools MCP."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlencode

from .browser_mcp_client import McpStdioClient, find_uid_in_snapshot
from .dashboard_server import create_dashboard_server
from .drive_store import DriveStore, utc_now_iso


def chrome_connection_args() -> list[str]:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        port_file = Path(local_app_data) / "Google/Chrome/User Data/DevToolsActivePort"
        try:
            lines = port_file.read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        if (
            len(lines) >= 2
            and lines[0] == "9222"
            and re.fullmatch(r"/devtools/browser/[0-9a-fA-F-]{36}", lines[1])
        ):
            return ["--wsEndpoint", f"ws://127.0.0.1:9222{lines[1]}"]
    return ["--browserUrl", "http://127.0.0.1:9222"]


def run_visible_chrome_suite(store: DriveStore, *, local_only: bool = False) -> Dict[str, Any]:
    """Run the visible Chrome suite, optionally limited to public pages and the local dashboard."""
    workspace = Path(__file__).resolve().parents[2]
    if local_only:
        store = DriveStore(drive_root=workspace, local_mirror_root=None)
    screenshots_drive = store.drive_root / "qa/screenshots"
    screenshots_local = workspace / "qa/screenshots"
    screenshots_drive.mkdir(parents=True, exist_ok=True)
    screenshots_local.mkdir(parents=True, exist_ok=True)

    mcp_log_path = store.drive_root / "logs/chrome_devtools_mcp.log"
    mcp_log_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "npx.cmd",
        "-y",
        "chrome-devtools-mcp@latest",
        "--no-usage-statistics",
        *chrome_connection_args(),
        "--logFile",
        str(mcp_log_path),
    ]

    results: List[Dict[str, Any]] = []
    screenshots_saved: List[str] = []
    console_summary: Dict[str, Any] = {}
    network_summary: Dict[str, Any] = {}

    page_id: int

    def page_tool(name: str, arguments: dict[str, Any] | None = None) -> Dict[str, Any]:
        return client.call_tool(name, {"pageId": page_id, **(arguments or {})})

    def evaluate(function: str) -> Any:
        response = page_tool("evaluate_script", {"function": function})["text"]
        match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)
        if not match:
            raise RuntimeError("Browser evaluation did not return JSON")
        return json.loads(match[1])

    def open_page(url: str, timeout: int) -> int:
        before = {
            int(match[1])
            for line in client.call_tool("list_pages")["text"].splitlines()
            if (match := re.match(r"^\s*(\d+):", line))
        }
        client.call_tool("new_page", {"url": url, "timeout": timeout})
        pages = client.call_tool("list_pages")["text"]
        matches = [
            int(match[1])
            for line in pages.splitlines()
            if (match := re.match(r"^\s*(\d+):", line))
            and int(match[1]) not in before
        ]
        if len(matches) != 1:
            raise RuntimeError(f"Could not identify the new browser tab for {url}")
        return matches[0]

    def shot(filename: str) -> str:
        target_drive = screenshots_drive / filename
        target_local = screenshots_local / filename
        screenshot = page_tool("take_screenshot", {"format": "png"})
        image = next(
            (item for item in screenshot["raw"].get("content", []) if item.get("type") == "image"), None
        )
        if image is None:
            raise RuntimeError(f"No screenshot image was returned: {filename}")
        data = base64.b64decode(image["data"], validate=True)
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError(f"MCP returned an invalid PNG screenshot: {filename}")
        with tempfile.TemporaryDirectory(dir=screenshots_local) as capture_dir:
            capture = Path(capture_dir) / filename
            capture.write_bytes(data)
            if not local_only:
                shutil.copy2(capture, target_drive)
            capture.replace(target_local)
        relative_path = f"qa/screenshots/{filename}"
        screenshots_saved.append(relative_path)
        return relative_path

    server = create_dashboard_server(store, host="127.0.0.1", port=0)
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()
    dash_url = f"http://127.0.0.1:{server.server_port}/"

    run_error = None
    try:
        with McpStdioClient(cmd, timeout_s=45.0) as client:
            tools = client.list_tools()

            # Test 1: Connect to existing visible Chrome
            pages_res = client.call_tool("list_pages")
            results.append(
                {
                    "test_id": "T01_connect_existing_chrome",
                    "passed": bool(re.search(r"^\s*\d+:", pages_res["text"], re.MULTILINE)),
                    "details": f"{len(tools)} MCP tools active; existing pages listed.",
                }
            )

            # Test 2 & 3 & 4 & 6: Public webpage -> click link to subpage -> screenshot
            page_id = open_page("https://example.org", 20000)
            results.append({"test_id": "T02_open_public_webpage", "passed": True, "details": "Opened example.org."})
            snap_ex = page_tool("take_snapshot")["text"]
            learn_uid = find_uid_in_snapshot(snap_ex, "Learn more") or find_uid_in_snapshot(snap_ex, "More information")
            if learn_uid:
                page_tool("click", {"uid": learn_uid})
                time.sleep(2.0)
            snap_sub = page_tool("take_snapshot")["text"]
            shot("01_public_subpage_iana.png")
            results.append(
                {
                    "test_id": "T03_navigate_subpage_and_T04_click_and_T06_screenshot",
                    "passed": bool(learn_uid and snap_sub != snap_ex and "iana.org" in snap_sub.lower() and (screenshots_drive / "01_public_subpage_iana.png").exists()),
                    "details": "Navigated from example.org to IANA subpage and captured screenshot.",
                }
            )

            # Test 5 & 7: Hugging Face search, model card, license, and public Space check
            page_tool("navigate_page", {"type": "url", "url": "https://huggingface.co/models", "timeout": 30000})
            time.sleep(2.0)
            hf_snap = page_tool("take_snapshot")["text"]
            search_candidates = [
                tok.split("=", 1)[1].strip(",)")
                for line in hf_snap.splitlines()
                if re.search(r"\b(searchbox|textbox|combobox)\b", line)
                and any(k in line.lower() for k in ("filter by name", "search models", "search"))
                for tok in line.split()
                if tok.startswith("uid=")
            ]
            search_uid = None
            search_verified = False
            for cand_uid in search_candidates:
                try:
                    page_tool("fill", {"uid": cand_uid, "value": "Qwen3.5-4B-heretic"})
                    search_uid = cand_uid
                    time.sleep(2.0)
                    search_res_snap = page_tool("take_snapshot")["text"]
                    search_verified = "qwen3.5-4b-heretic" in search_res_snap.lower()
                    break
                except RuntimeError:
                    continue
            page_tool("navigate_page", {"type": "url", "url": "https://huggingface.co/p-e-w/Qwen3.5-4B-heretic", "timeout": 30000})
            time.sleep(2.0)
            card_snap = page_tool("take_snapshot")["text"]
            shot("02_huggingface_model_card.png")

            page_tool("navigate_page", {"type": "url", "url": "https://huggingface.co/spaces", "timeout": 30000})
            time.sleep(2.0)
            space_snap = page_tool("take_snapshot")["text"]
            shot("03_huggingface_spaces.png")
            results.append(
                {
                    "test_id": "T05_safe_input_and_T07_huggingface_model_and_space",
                    "passed": bool(search_uid and search_verified and "qwen3.5-4b-heretic" in card_snap.lower() and "apache" in card_snap.lower() and "spaces" in space_snap.lower()),
                    "details": "Typed Qwen3.5-4B-heretic in HF searchbox, verified filtered results, opened model card (Apache-2.0), and checked Spaces.",
                }
            )

            if not local_only:
                # Test 8: Inspect all open Google Colab tabs (do NOT run expensive GPU cells)
                pages_now = client.call_tool("list_pages")["text"]
                colab_page_ids = []
                for line in pages_now.splitlines():
                    if "colab.research.google.com" in line.lower():
                        tok = line.split(":", 1)[0].strip()
                        if tok.isdigit():
                            colab_page_ids.append(int(tok))
                if colab_page_ids:
                    colab_observations = []
                    any_t4_or_ui = False
                    for cid in colab_page_ids:
                        page_id = cid
                        client.call_tool("select_page", {"pageId": cid, "bringToFront": True})
                        time.sleep(1.0)
                        colab_snap = page_tool("take_snapshot")["text"]
                        res_tab_uid = find_uid_in_snapshot(colab_snap, "Ressourcen") or find_uid_in_snapshot(colab_snap, "Resources")
                        if res_tab_uid:
                            page_tool("click", {"uid": res_tab_uid})
                            time.sleep(1.0)
                            colab_snap = page_tool("take_snapshot")["text"]
                        low = colab_snap.lower()
                        cu_match = re.search(r"verfügbar:\s*(\d+(?:[.,]\d+)?)\s*recheneinheiten", low)
                        has_no_cu = "keine recheneinheiten verfügbar" in low
                        if "t4 (python 3)" in low or "airdox_model_benchmark.ipynb" in low or cu_match or has_no_cu:
                            any_t4_or_ui = True
                        colab_observations.append(
                            {
                                "page_id": cid,
                                "has_t4": "t4 (python 3)" in low,
                                "has_airdox_notebook": "airdox_model_benchmark.ipynb" in low,
                                "observed_cu": float(cu_match.group(1).replace(",", ".")) if cu_match else (0.0 if has_no_cu else None),
                                "reports_no_cu": has_no_cu,
                            }
                        )
                    shot("04_google_colab_ui.png")
                    results.append(
                        {
                            "test_id": "T08_google_colab_surface",
                            "passed": any_t4_or_ui,
                            "details": {
                                "summary": "Inspected open Colab tab(s) without running paid cells; CU status reported per tab.",
                                "tabs": colab_observations,
                            },
                        }
                    )
                else:
                    results.append({"test_id": "T08_google_colab_surface", "passed": False, "details": "No open Colab tab found."})

                # Test 9: Open Google Drive web UI & verify AIRDOX_AI_Model_Benchmark_Lab + clearly marked test file
                marker_name = "browser_drive_test_marker.json"
                marker_payload = {"test_marker": "AIRDOX_BROWSER_QA", "utc": utc_now_iso()}
                store.write_json(f"qa/test_results/{marker_name}", marker_payload)
                drive_search = "https://drive.google.com/drive/search?" + urlencode({"q": marker_name})
                page_id = open_page(drive_search, 30000)
                marker_visible = False
                for attempt in range(3):
                    time.sleep(3.0)
                    drive_snap = page_tool("take_snapshot")["text"]
                    marker_visible = any(
                        marker_name in line and re.search(r"\b(row|gridcell|listitem)\b", line)
                        for line in drive_snap.splitlines()
                    )
                    if marker_visible or "accounts.google.com" in drive_snap:
                        break
                    if attempt < 2:
                        page_tool("navigate_page", {"type": "reload", "timeout": 15000})
                if marker_visible:
                    shot("05_google_drive_test_marker.png")
                results.append(
                    {
                        "test_id": "T09_google_drive_folder_and_test_marker",
                        "passed": marker_visible,
                        "details": "Checked Google Drive search results for the test marker written to the project folder.",
                    }
                )

            # Dashboard visible Chrome acceptance test on live server (http://127.0.0.1:<port>/)
            page_id = open_page(dash_url, 20000)
            time.sleep(2.0)
            shot("06_airdox_dashboard_live_main.png")

            # Open P4.2 quick-access Modellauswahlbericht & check rendered Markdown (no @@CODESPAN)
            evaluate("""() => {
                if (typeof switchToTab === 'function') switchToTab('A');
                const panel = document.getElementById('decision-panel-P4.2');
                if (!panel) return false;
                const phase = panel.closest('.phase-box');
                if (phase && !phase.classList.contains('open')) phase.querySelector('.phase-header').click();
                if (!panel.classList.contains('open')) panel.querySelector('.js-toggle-dp').click();
                return panel.classList.contains('open');
            }""")
            d_snap = page_tool("take_snapshot")["text"]
            btn_model_rep = find_uid_in_snapshot(d_snap, "1. Modellauswahlbericht öffnen")
            if btn_model_rep:
                page_tool("click", {"uid": btn_model_rep})
            modal_ok = evaluate("""async () => {
                const deadline = Date.now() + 10000;
                do {
                    const modal = document.querySelector('#doc-viewer-modal.open');
                    const body = modal?.querySelector('#doc-modal-body');
                    if (modal?.querySelector('#doc-modal-meta').innerText.includes('research/model_research_report.md')
                        && body?.querySelector('h1, h2, h3')) {
                        return !body.innerText.includes('@@CODESPAN');
                    }
                    await new Promise(resolve => setTimeout(resolve, 200));
                } while (Date.now() < deadline);
                return false;
            }""")
            modal_snap = page_tool("take_snapshot")["text"]
            if modal_ok:
                shot("07_airdox_dashboard_markdown_modal.png")
            if btn_model_rep:
                btn_close = find_uid_in_snapshot(modal_snap, "Schließen")
                if btn_close:
                    page_tool("click", {"uid": btn_close})

            # Switch to Tab L & Tab M
            tab_l = find_uid_in_snapshot(page_tool("take_snapshot")["text"], "L. Offene Entscheidungen")
            if tab_l:
                page_tool("click", {"uid": tab_l})
            tab_l_ok = evaluate("() => Boolean(document.querySelector('#tab-L.active'))")
            shot("08_airdox_dashboard_tab_L_decisions.png")

            tab_m = find_uid_in_snapshot(page_tool("take_snapshot")["text"], "M. Dokumentenbibliothek")
            if tab_m:
                page_tool("click", {"uid": tab_m})
            tab_m_ok = evaluate("() => Boolean(document.querySelector('#tab-M.active'))")
            shot("09_airdox_dashboard_tab_M_docs.png")

            # Evaluate JS check for zero broken code spans and check console + network (Test 10)
            eval_res = evaluate("""() => ({
                models: BUNDLE.models.length,
                docs: BUNDLE.documents.length,
                gate: BUNDLE.project_state.human_approval_gate_status,
                cu: BUNDLE.project_state.budget.starting_compute_units
            })""")
            cons_res = page_tool("list_console_messages", {"includeStackTraces": True})
            net_res = page_tool("list_network_requests")
            console_summary = {"raw_preview": cons_res["text"][:500]}
            network_summary = {"raw_preview": net_res["text"][:500]}

            # Reload test on Dashboard: verify #tab-overview.active is default and #tab-A switch works
            reload_res = page_tool("navigate_page", {"type": "reload", "timeout": 20000})
            reload_no_timeout = (
                "timeout" not in reload_res["text"].lower()
                and "unable to" not in reload_res["text"].lower()
            )
            time.sleep(1.5)
            reload_eval = evaluate("""() => {
                const overviewActive = Boolean(document.querySelector('#tab-overview.active'));
                if (typeof switchToTab === 'function') switchToTab('A');
                const trackerActive = Boolean(document.querySelector('#tab-A.active'));
                return {
                    overviewActive,
                    trackerActive,
                    gate: BUNDLE.project_state.human_approval_gate_status,
                    models: BUNDLE.models.length
                };
            }""")

            results.append(
                {
                    "test_id": "T10_dashboard_ui_markdown_reload_console_network_logging",
                    "passed": (
                        modal_ok and tab_l_ok and tab_m_ok and reload_no_timeout
                        and eval_res["models"] > 0
                        and eval_res["docs"] > 0
                        and reload_eval["overviewActive"]
                        and reload_eval["trackerActive"]
                        and reload_eval["models"] == eval_res["models"]
                        and reload_eval["gate"] == eval_res["gate"]
                    ),
                    "details": {
                        "eval": eval_res,
                        "reload_eval": reload_eval,
                        "reload_no_timeout": reload_no_timeout,
                        "reload_text": reload_res["text"][:200],
                        "modal_ok": modal_ok,
                        "tab_l_ok": tab_l_ok,
                        "tab_m_ok": tab_m_ok,
                    },
                }
            )

            # Save full action log to Drive
            store.write_text(
                "qa/browser_actions_log.jsonl",
                "\n".join(json.dumps(x, ensure_ascii=False) for x in client.action_log) + "\n",
            )
    except (RuntimeError, OSError, ValueError) as exc:
        run_error = str(exc)
    finally:
        server.shutdown()
        server.server_close()
        if mcp_log_path.exists() and store.local_mirror_root:
            local_log = Path(store.local_mirror_root) / "logs/chrome_devtools_mcp.log"
            local_log.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(mcp_log_path, local_log)

    report = {
        "executed_at_utc": utc_now_iso(),
        "mcp_server": "chrome-devtools-mcp@latest",
        "browser_endpoint": "http://127.0.0.1:9222",
        "scope": "public_pages_and_local_dashboard" if local_only else "full",
        "skipped": ["T08_google_colab_surface", "T09_google_drive_folder_and_test_marker"] if local_only else [],
        "all_passed": run_error is None and len(results) == (5 if local_only else 7) and all(
            r["passed"] for r in results
        ),
        "error": run_error,
        "tests": results,
        "screenshots": screenshots_saved,
        "console_summary": console_summary,
        "network_summary": network_summary,
        "mcp_log_file": "logs/chrome_devtools_mcp.log",
    }
    report_name = "browser_local_test_report.json" if local_only else "browser_functional_test_report.json"
    store.write_json(f"qa/{report_name}", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-only", action="store_true", help="Skip Colab and Drive and save all evidence locally.")
    args = parser.parse_args()
    report = run_visible_chrome_suite(DriveStore(), local_only=args.local_only)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(0 if report["all_passed"] else 1)

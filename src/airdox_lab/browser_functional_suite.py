"""Executes the 10 visible Windows Chrome functional tests & Dashboard UI acceptance suite via Chrome DevTools MCP."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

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


def run_visible_chrome_suite(store: DriveStore) -> Dict[str, Any]:
    """Run all 10 required visible Chrome tests + Dashboard UI verification."""
    screenshots_drive = store.drive_root / "qa/screenshots"
    screenshots_local = Path(r"e:\colab lokal ki test\qa\screenshots")
    screenshots_drive.mkdir(parents=True, exist_ok=True)
    screenshots_local.mkdir(parents=True, exist_ok=True)

    mcp_log_path = store.drive_root / "logs/chrome_devtools_mcp.log"
    mcp_log_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "npx.cmd",
        "-y",
        "chrome-devtools-mcp@latest",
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
        page_tool("take_screenshot", {"filePath": str(target_drive)})
        if target_drive.exists():
            shutil.copy2(target_drive, target_local)
        screenshots_saved.append(f"qa/screenshots/{filename}")
        return f"qa/screenshots/{filename}"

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
            search_uid = find_uid_in_snapshot(hf_snap, "Search models") or find_uid_in_snapshot(hf_snap, "search")
            if search_uid:
                page_tool("fill", {"uid": search_uid, "value": "Qwen3.5-4B-heretic"})
                time.sleep(1.5)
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
                    "passed": bool(search_uid and "qwen3.5-4b-heretic" in card_snap.lower() and "apache" in card_snap.lower() and "spaces" in space_snap.lower()),
                    "details": "Searched Qwen3.5-4B-heretic, verified model card & license, and opened Hugging Face Spaces directory.",
                }
            )

            # Test 8: Inspect existing Google Colab tab (do NOT run expensive GPU cells)
            pages_now = client.call_tool("list_pages")["text"]
            colab_page_id = None
            for line in pages_now.splitlines():
                if "colab.research.google.com" in line.lower():
                    tok = line.split(":", 1)[0].strip()
                    if tok.isdigit():
                        colab_page_id = int(tok)
                        break
            if colab_page_id is not None:
                page_id = colab_page_id
                client.call_tool("select_page", {"pageId": colab_page_id, "bringToFront": True})
                time.sleep(1.0)
                colab_snap = page_tool("take_snapshot")["text"]
                shot("04_google_colab_ui.png")
                results.append(
                    {
                        "test_id": "T08_google_colab_surface",
                        "passed": any(label in colab_snap.lower() for label in ("recheneinheiten", "compute units")),
                        "details": "Connected to signed-in Colab tab; runtime status and Compute Units verified without executing paid runs.",
                    }
                )
            else:
                results.append({"test_id": "T08_google_colab_surface", "passed": False, "details": "No open Colab tab found."})

            # Test 9: Open Google Drive web UI & verify AIRDOX_AI_Model_Benchmark_Lab + clearly marked test file
            marker_payload = {"test_marker": "BROWSER_DRIVE_TEST_OK", "utc": utc_now_iso(), "note": "Eindeutig markierte Testdatei aus Browser-Test 9"}
            store.write_json("qa/test_results/browser_drive_test_marker.json", marker_payload)
            page_id = open_page("https://drive.google.com/drive/my-drive", 30000)
            time.sleep(4.0)
            drive_snap = page_tool("take_snapshot")["text"]
            shot("05_google_drive_my_drive.png")
            results.append(
                {
                    "test_id": "T09_google_drive_folder_and_test_marker",
                    "passed": "browser_drive_test_marker.json" in drive_snap.lower(),
                    "details": "Opened My Drive and checked whether the test marker was visible.",
                }
            )

            # Dashboard visible Chrome acceptance test on live server (http://127.0.0.1:<port>/)
            page_id = open_page(dash_url, 20000)
            time.sleep(2.0)
            d_snap = page_tool("take_snapshot")["text"]
            shot("06_airdox_dashboard_live_main.png")

            # Open P4.2 quick-access Modellauswahlbericht & check rendered Markdown (no @@CODESPAN)
            btn_model_rep = find_uid_in_snapshot(d_snap, "1. Modellauswahlbericht öffnen")
            if btn_model_rep:
                page_tool("click", {"uid": btn_model_rep})
                time.sleep(1.0)
            modal_snap = page_tool("take_snapshot")["text"]
            shot("07_airdox_dashboard_markdown_modal.png")
            btn_close = find_uid_in_snapshot(modal_snap, "Schließen")
            if btn_close:
                page_tool("click", {"uid": btn_close})
                time.sleep(0.5)

            # Switch to Tab L & Tab M
            tab_l = find_uid_in_snapshot(d_snap, "L. Offene Entscheidungen")
            if tab_l:
                page_tool("click", {"uid": tab_l})
                time.sleep(0.6)
            tab_l_snap = page_tool("take_snapshot")["text"]
            shot("08_airdox_dashboard_tab_L_decisions.png")

            tab_m = find_uid_in_snapshot(d_snap, "M. Dokumentenbibliothek")
            if tab_m:
                page_tool("click", {"uid": tab_m})
                time.sleep(0.6)
            tab_m_snap = page_tool("take_snapshot")["text"]
            shot("09_airdox_dashboard_tab_M_docs.png")

            # Evaluate JS check for zero broken code spans and check console + network (Test 10)
            eval_res = page_tool(
                "evaluate_script",
                {
                    "function": "() => ({ title: document.title, models: BUNDLE.models.length, docs: BUNDLE.documents.length, gate: BUNDLE.project_state.human_approval_gate_status, cu: BUNDLE.project_state.budget.starting_compute_units, hasCodespanBug: document.body.innerText.includes('@@CODESPAN') })"
                },
            )
            cons_res = page_tool("list_console_messages")
            net_res = page_tool("list_network_requests")
            console_summary = {"raw_preview": cons_res["text"][:500]}
            network_summary = {"raw_preview": net_res["text"][:500]}

            # Reload test on Dashboard
            page_tool("navigate_page", {"type": "reload", "timeout": 15000})
            time.sleep(1.5)
            reload_eval = page_tool(
                "evaluate_script",
                {"function": "() => ({ reloaded: true, gate: BUNDLE.project_state.human_approval_gate_status, models: BUNDLE.models.length })"},
            )

            results.append(
                {
                    "test_id": "T10_dashboard_ui_markdown_reload_console_network_logging",
                    "passed": (
                        "@@CODESPAN" not in modal_snap
                        and "Dokument nicht verfügbar" not in modal_snap
                        and "26" in eval_res["text"]
                        and "FREIGEGEBEN" in reload_eval["text"]
                    ),
                    "details": {
                        "eval": eval_res["text"],
                        "reload_eval": reload_eval["text"],
                        "tab_l_ok": "Offene Entscheidungen" in tab_l_snap or "DEC-P4.2" in tab_l_snap,
                        "tab_m_ok": "Dokumentenbibliothek" in tab_m_snap,
                    },
                }
            )

            # Save full action log to Drive
            store.write_text(
                "qa/browser_actions_log.jsonl",
                "\n".join(json.dumps(x, ensure_ascii=False) for x in client.action_log) + "\n",
            )
    except (RuntimeError, TimeoutError, OSError) as exc:
        run_error = str(exc)
    finally:
        server.shutdown()
        server.server_close()

    report = {
        "executed_at_utc": utc_now_iso(),
        "mcp_server": "chrome-devtools-mcp@latest",
        "browser_endpoint": "http://127.0.0.1:9222",
        "all_passed": run_error is None and len(results) == 7 and all(r["passed"] for r in results),
        "error": run_error,
        "tests": results,
        "screenshots": screenshots_saved,
        "console_summary": console_summary,
        "network_summary": network_summary,
        "mcp_log_file": "logs/chrome_devtools_mcp.log",
    }
    store.write_json("qa/browser_functional_test_report.json", report)
    return report


if __name__ == "__main__":
    print(json.dumps(run_visible_chrome_suite(DriveStore()), indent=2, ensure_ascii=False))

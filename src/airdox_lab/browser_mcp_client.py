"""Persistent stdio MCP client for Chrome DevTools MCP & visible Windows Chrome functional tests."""

from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .drive_store import DriveStore, utc_now_iso


class McpStdioClient:
    """Line-delimited JSON-RPC 2.0 client over stdio for chrome-devtools-mcp."""

    def __init__(self, command: List[str], timeout_s: float = 30.0) -> None:
        self.command = command
        self.timeout_s = timeout_s
        self._proc: Optional[subprocess.Popen[str]] = None
        self._next_id = 1
        self._responses: Dict[int, Dict[str, Any]] = {}
        self._cond = threading.Condition()
        self._reader_thread: Optional[threading.Thread] = None
        self.action_log: List[Dict[str, Any]] = []

    def __enter__(self) -> "McpStdioClient":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def start(self) -> None:
        self._proc = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self._reader_thread = threading.Thread(target=self._read_loop, daemon=True)
        self._reader_thread.start()

        init_res = self._request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "airdox-browser-suite", "version": "1.0.0"},
            },
        )
        self._notify("notifications/initialized", {})
        self.action_log.append({"utc": utc_now_iso(), "event": "mcp_initialized", "server": init_res.get("serverInfo")})

    def _read_loop(self) -> None:
        assert self._proc and self._proc.stdout
        for line in self._proc.stdout:
            s = line.strip()
            if not s or not s.startswith("{"):
                continue
            try:
                msg = json.loads(s)
            except json.JSONDecodeError:
                continue
            if "id" in msg:
                with self._cond:
                    self._responses[int(msg["id"])] = msg
                    self._cond.notify_all()

    def _notify(self, method: str, params: Dict[str, Any]) -> None:
        assert self._proc and self._proc.stdin
        payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params})
        self._proc.stdin.write(payload + "\n")
        self._proc.stdin.flush()

    def _request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        assert self._proc and self._proc.stdin
        req_id = self._next_id
        self._next_id += 1
        payload = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params})
        self._proc.stdin.write(payload + "\n")
        self._proc.stdin.flush()

        deadline = time.monotonic() + self.timeout_s
        with self._cond:
            while req_id not in self._responses:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"MCP timeout waiting for {method} (id={req_id})")
                self._cond.wait(timeout=remaining)
            msg = self._responses.pop(req_id)

        if "error" in msg:
            raise RuntimeError(f"MCP error in {method}: {msg['error']}")
        return msg.get("result", {})

    def list_tools(self) -> List[str]:
        res = self._request("tools/list", {})
        return [t["name"] for t in res.get("tools", [])]

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = arguments or {}
        t0 = time.monotonic()
        res = self._request("tools/call", {"name": name, "arguments": args})
        dt = round(time.monotonic() - t0, 3)
        text_parts = [c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"]
        is_err = bool(res.get("isError", False))
        self.action_log.append(
            {
                "utc": utc_now_iso(),
                "tool": name,
                "arguments": args,
                "duration_s": dt,
                "is_error": is_err,
                "output_preview": ("\n".join(text_parts))[:400],
            }
        )
        if is_err:
            raise RuntimeError(f"Tool {name} failed: {' '.join(text_parts)}")
        return {"raw": res, "text": "\n".join(text_parts)}

    def close(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
                self._proc.terminate()
                self._proc.wait(timeout=5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None


def find_uid_in_snapshot(snapshot_text: str, needle: str) -> Optional[str]:
    """Find first uid=... token on a line matching needle (case-insensitive)."""
    low = needle.lower()
    for line in snapshot_text.splitlines():
        if low in line.lower() and "uid=" in line:
            for tok in line.split():
                if tok.startswith("uid="):
                    return tok.split("=", 1)[1].strip(",)")
    return None

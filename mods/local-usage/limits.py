"""Read subscription windows via local CLI control messages only."""
import datetime
import json
import math
import os
import signal
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
REQUEST = "herdr-local-usage"


def window(used, reset):
    if type(used) not in (int, float) or not math.isfinite(used) or used < 0:
        return None
    try:
        if isinstance(reset, str) and not reset.isdigit():
            reset = datetime.datetime.fromisoformat(reset.replace("Z", "+00:00")).timestamp()
        reset = int(reset)
        if reset > 10**12:
            reset //= 1000
        if reset < 1 or reset > 10**10:
            reset = None
    except (ValueError, TypeError, OverflowError):
        reset = None
    return {"left": max(0, 100 - used), "reset": reset}


def parse(provider, data):
    out = {}
    if provider == "codex":
        limits = (data.get("rateLimitsByLimitId") or {}).get("codex") or data.get("rateLimits") or {}
        for key in ("primary", "secondary"):
            item = limits.get(key) or {}
            name = {300: "short", 10080: "week"}.get(item.get("windowDurationMins"))
            if name:
                out[name] = window(item.get("usedPercent"), item.get("resetsAt"))
    else:
        limits = data.get("rate_limits") or {}
        for key, name in (("five_hour", "short"), ("seven_day", "week")):
            item = limits.get(key) or {}
            out[name] = window(item.get("utilization"), item.get("resets_at"))
        for item in limits.get("model_scoped") or []:
            if "fable" in str(item.get("display_name")).lower():
                out["fable"] = window(item.get("utilization"), item.get("resets_at"))
        for item in limits.get("limits") or []:
            name = {"session": "short", "weekly_all": "week"}.get(item.get("kind"))
            if item.get("kind") == "weekly_scoped":
                model = (item.get("scope") or {}).get("model") or {}
                if "fable" in str(model.get("display_name")).lower():
                    name = "fable"
            if name and item.get("percent") is not None:
                out[name] = window(item["percent"], item.get("resets_at"))
    return {k: v for k, v in out.items() if v} or {"error": "empty"}


def query(provider):
    codex = provider == "codex"
    exe = HOME / ".local" / "bin" / provider
    args = ["app-server", "--stdio"] if codex else [
        "-p", "--safe-mode", "--no-session-persistence", "--verbose",
        "--input-format", "stream-json", "--output-format", "stream-json"]
    messages = [
        {"id": 1, "method": "initialize", "params": {"clientInfo": {
            "name": "herdr_local_usage", "version": "1.0.0", "title": "Local Usage"}}},
        {"method": "initialized"},
        {"id": 2, "method": "account/rateLimits/read"}
    ] if codex else [{"type": "control_request", "request_id": REQUEST,
                     "request": {"subtype": "get_usage", "skip_behaviors": True}}]
    proc = subprocess.Popen([str(exe), *args], cwd=HOME, start_new_session=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    try:
        proc.stdin.write(b"".join(json.dumps(m).encode() + b"\n" for m in messages))
        proc.stdin.flush()
        if not codex:
            proc.stdin.close()
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            if codex and event.get("id") == 2:
                if "error" in event:
                    return {"error": "cli"}
                return parse(provider, event["result"])
            if not codex and event.get("type") == "control_response":
                response = event["response"]
                if response.get("request_id") != REQUEST:
                    continue
                if response.get("subtype") != "success":
                    return {"error": "cli"}
                return parse(provider, response.get("response") or {})
        return {"error": "cli"}
    finally:
        signal.alarm(0)
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            except ProcessLookupError:
                pass


def timeout(*_):
    raise TimeoutError()


if __name__ == "__main__":
    if sys.argv[1:] not in (["claude"], ["codex"]):
        sys.exit(2)
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(18)
    try:
        result = query(sys.argv[1])
    except FileNotFoundError:
        result = {"error": "missing"}
    except TimeoutError:
        result = {"error": "timeout"}
    except Exception:
        result = {"error": "cli"}
    print(json.dumps(result))

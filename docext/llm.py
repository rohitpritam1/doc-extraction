"""All model calls go through complete(). Two backends, one interface.

  api         anthropic SDK, key from ANTHROPIC_API_KEY (never printed or stored)
  claude-cli  the signed-in Claude Code command line tool, no key needed. Cost is the API-list-price
              equivalent that the tool reports.

Every response is cached on disk, keyed by (backend, model, system, prompt), so reruns are free and
resumable. Every real (uncached) call is appended to results/ledger.jsonl so the spend cap can be enforced.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache"
LEDGER = ROOT / "results" / "ledger.jsonl"
SPEND_CAP_USD = float(os.environ.get("DOCEXT_CAP_USD", "4.0"))

_CAP_LOCK = threading.Lock()  # one paid call at a time, so two worker threads cannot overshoot the cap
_BACKEND = os.environ.get("LLM_BACKEND", "api")
# API model ids and list prices (USD per million tokens: input, output). Used by the `api` backend only.
API_MODELS = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
API_PRICES = {"sonnet": (3.0, 15.0), "haiku": (1.0, 5.0)}  # check current pricing before trusting api-backend cost


def set_backend(name: str) -> None:
    global _BACKEND
    if name not in ("api", "claude-cli"):
        raise ValueError("backend must be 'api' or 'claude-cli'")
    _BACKEND = name


def backend() -> str:
    return _BACKEND


def spent_usd() -> float:
    if not LEDGER.exists():
        return 0.0
    total = 0.0
    with open(LEDGER, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                total += json.loads(line).get("cost_usd", 0.0)
    return total


def _key(be: str, model: str, system: str, prompt: str) -> str:
    return hashlib.sha256(json.dumps([be, model, system, prompt]).encode("utf-8")).hexdigest()


def _call_cli(system: str, prompt: str, model: str) -> dict:
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("'claude' command not found (needed for --backend claude-cli)")
    with tempfile.TemporaryDirectory() as tmp:
        sys_file = os.path.join(tmp, "system.txt")  # a file, not an argument: multi-line prompts get mangled by Windows quoting
        with open(sys_file, "w", encoding="utf-8") as fh:
            fh.write(system)
        cmd = [exe, "-p", "--output-format", "json", "--model", model, "--tools", "", "--setting-sources", "",
               "--strict-mcp-config", "--no-session-persistence", "--system-prompt-file", sys_file]
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", cwd=tmp,
                              timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if proc.returncode != 0:
        raise RuntimeError(f"claude cli exit {proc.returncode}: {(proc.stderr or proc.stdout)[:300]}")
    out = json.loads(proc.stdout)  # raises on garbage; caller retries once
    if out.get("is_error"):
        raise RuntimeError(f"claude cli error: {str(out.get('result'))[:300]}")
    return {"text": str(out.get("result") or ""), "usage": out.get("usage", {}),
            "model": next(iter(out.get("modelUsage", {})), model), "cost_usd": float(out.get("total_cost_usd", 0.0))}


def _call_api(system: str, prompt: str, model: str) -> dict:
    import anthropic
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set (needed for --backend api)")
    client = anthropic.Anthropic(api_key=key)
    resp = client.messages.create(model=API_MODELS.get(model, model), max_tokens=2048, system=system,
                                  messages=[{"role": "user", "content": prompt}])
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    pin, pout = API_PRICES.get(model, (3.0, 15.0))
    cost = (resp.usage.input_tokens * pin + resp.usage.output_tokens * pout) / 1e6
    return {"text": text, "usage": {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens},
            "model": resp.model, "cost_usd": cost}


def complete(system: str, prompt: str, model: str) -> tuple[str, dict, float]:
    """Return (text, usage, cost_usd). usage includes latency_s of the original call. Cached on disk."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{_key(_BACKEND, model, system, prompt)}.json"
    if path.exists():
        rec = json.loads(path.read_text(encoding="utf-8"))
        return rec["text"], rec["usage"], rec["cost_usd"]
    with _CAP_LOCK:
        if path.exists():  # another thread may have made the same call while we waited
            rec = json.loads(path.read_text(encoding="utf-8"))
            return rec["text"], rec["usage"], rec["cost_usd"]
        if spent_usd() >= SPEND_CAP_USD:
            raise RuntimeError(f"spend cap of ${SPEND_CAP_USD} reached")
        call = _call_cli if _BACKEND == "claude-cli" else _call_api
        last: Exception | None = None
        for _ in range(2):  # retry once
            try:
                t0 = time.time()
                rec = call(system, prompt, model)
                rec["usage"] = {**rec["usage"], "latency_s": round(time.time() - t0, 2), "model_used": rec["model"]}
                break
            except Exception as e:  # noqa: BLE001
                last = e
        else:
            raise RuntimeError(f"model call failed twice: {last}")
        path.write_text(json.dumps(rec), encoding="utf-8")
        LEDGER.parent.mkdir(exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "backend": _BACKEND, "model": model,
                                "model_used": rec["model"], "cost_usd": rec["cost_usd"]}) + "\n")
    return rec["text"], rec["usage"], rec["cost_usd"]

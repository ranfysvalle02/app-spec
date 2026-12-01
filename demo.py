#!/usr/bin/env python3
"""
AppSpec Studio — thin entrypoint.

The studio has been refactored into the importable :mod:`appspec.studio`
package. This file is now a convenience launcher for source checkouts; the
application itself lives in ``appspec/src/appspec/studio/``.

    python demo.py
    python demo.py --port 9000
    python demo.py --model openai/gpt-4o

You can equivalently run:

    appspec studio                       # via the installed CLI
    uvicorn appspec.studio.app:app       # directly

Environment variables (also loadable via .env):
    APPSPEC_MODEL          LLM model (default: gemini/gemini-2.5-flash)
    GEMINI_API_KEY         API key for Gemini models
    OPENAI_API_KEY         API key for OpenAI models
    ANTHROPIC_API_KEY      API key for Anthropic models
    APPSPEC_MONGODB_URI    MongoDB connection string (optional; falls back to
                           an in-memory store when unset or unreachable)
    PORT                   Server port (default: 8000)
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()

if os.environ.get("APPSPEC_LOG_FORMAT", "").lower() == "json":
    from pythonjsonlogger import jsonlogger

    _json_handler = logging.StreamHandler()
    _json_handler.setFormatter(jsonlogger.JsonFormatter(
        "%(asctime)s %(name)s %(levelname)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "level"},
    ))
    logging.root.handlers.clear()
    logging.root.addHandler(_json_handler)
    logging.root.setLevel(logging.INFO)

try:
    import uvicorn
except ImportError:
    raise SystemExit(
        "Studio requires fastapi + uvicorn.\n"
        "Install with:  pip install fastapi uvicorn python-dotenv"
    ) from None


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="AppSpec Studio")
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    p.add_argument("--model", type=str, default=os.environ.get("APPSPEC_MODEL", ""))
    p.add_argument("--host", type=str, default="0.0.0.0")
    return p.parse_args()


_cli = _parse_args() if "uvicorn" not in sys.argv[0] else argparse.Namespace(
    port=int(os.environ.get("PORT", 8000)),
    model=os.environ.get("APPSPEC_MODEL", ""),
    host="0.0.0.0",
)

if _cli.model:
    os.environ["APPSPEC_MODEL"] = _cli.model

# Importable ASGI app (also usable as ``uvicorn demo:app``).
from appspec.studio.app import app  # noqa: E402


def _print_banner() -> None:
    model = os.environ.get("APPSPEC_MODEL", "gemini/gemini-2.5-flash")
    mongo_uri = (
        os.environ.get("APPSPEC_MONGODB_URI")
        or os.environ.get("MONGODB_URI")
        or "(in-memory)"
    )
    keys = []
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        keys.append("Gemini")
    if os.environ.get("OPENAI_API_KEY"):
        keys.append("OpenAI")
    if os.environ.get("ANTHROPIC_API_KEY"):
        keys.append("Anthropic")

    mongo_display = mongo_uri if len(mongo_uri) <= 34 else mongo_uri[:31] + "..."
    print(f"""
  ╔══════════════════════════════════════════════╗
  ║           AppSpec Studio                     ║
  ╠══════════════════════════════════════════════╣
  ║  URL     http://localhost:{str(_cli.port):<19s}  ║
  ║  Model   {model:<34s}  ║
  ║  Keys    {', '.join(keys) if keys else 'None found (set in .env)':<34s}  ║
  ║  Store   {mongo_display:<34s}  ║
  ╚══════════════════════════════════════════════╝
""")
    if not keys:
        print("  ⚠  No API keys detected. Set GEMINI_API_KEY, OPENAI_API_KEY,")
        print("     or ANTHROPIC_API_KEY in your .env file or environment.\n")


if __name__ == "__main__":
    _print_banner()
    uvicorn.run(app, host=_cli.host, port=_cli.port, log_level="warning")

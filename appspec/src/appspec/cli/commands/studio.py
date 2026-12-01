"""Studio launcher command: appspec studio."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import click

from appspec.cli.main import console, main


def _find_demo_entrypoint() -> Path | None:
    """Locate a repo-root ``demo.py`` as a fallback studio entrypoint."""
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        candidate = parent / "demo.py"
        if candidate.exists():
            return candidate
    return None


@main.command("studio")
@click.option("--host", default="127.0.0.1", help="Bind host")
@click.option("--port", default=8000, type=int, help="Bind port")
@click.option("--reload", is_flag=True, help="Enable auto-reload (development)")
@click.option("--uri", default=None,
              help="MongoDB URI (default: $APPSPEC_MONGODB_URI; in-memory if unset)")
def studio(host: str, port: int, reload: bool, uri: str | None):
    """Launch the AppSpec Studio web app.

    Uses the packaged ``appspec.studio`` app when available, falling back to a
    repo-root ``demo.py`` for source checkouts. When no MongoDB URI is
    configured the studio runs with an in-memory store.
    """
    if uri:
        os.environ["APPSPEC_MONGODB_URI"] = uri

    try:
        import uvicorn
    except ImportError:
        console.print(
            "[red]Studio requires fastapi + uvicorn.[/red]\n"
            "Install with: [bold]pip install appspec\\[studio][/bold]"
        )
        sys.exit(1)

    # Preferred path: the packaged studio application.
    has_studio_app = False
    try:
        from appspec.studio.app import app as _studio_app  # noqa: F401
        has_studio_app = True
    except ImportError:
        has_studio_app = False

    console.print(f"[green]Starting AppSpec Studio on http://{host}:{port}[/green]")

    if has_studio_app:
        uvicorn.run(
            "appspec.studio.app:app",
            host=host,
            port=port,
            reload=reload,
            log_level="warning",
        )
        return

    # Fallback: run a repo-root demo.py via its own interpreter.
    demo = _find_demo_entrypoint()
    if demo is None:
        console.print(
            "[red]Could not locate the studio app.[/red]\n"
            "Expected an installed [bold]appspec.studio[/bold] package or a "
            "[bold]demo.py[/bold] at the repository root."
        )
        sys.exit(1)

    import subprocess

    console.print(f"[dim]Launching {demo}[/dim]")
    cmd = [sys.executable, str(demo), "--host", host, "--port", str(port)]
    raise SystemExit(subprocess.call(cmd))

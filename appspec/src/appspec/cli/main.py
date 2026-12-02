"""CLI entry point and shared utilities."""

from __future__ import annotations

import contextlib
import os
import sys
import tempfile
from pathlib import Path

import click
from rich.console import Console

console = Console()

try:
    from dotenv import find_dotenv, load_dotenv

    # Never override variables already exported in the shell.
    load_dotenv(find_dotenv(usecwd=True), override=False)
except ImportError:
    pass

_appspec_path_override: Path | None = None


def require_llm_credentials(model: str) -> None:
    """Exit with a clear message when the model's provider API key is missing."""
    from appspec.llm.client import missing_provider_keys

    missing = missing_provider_keys(model)
    if missing:
        console.print(
            f"[red]Missing API key for model [bold]{model}[/bold]:[/red] "
            f"set {', '.join(missing)} in your environment or .env file."
        )
        sys.exit(1)

# Environment variables consulted (in order) for a MongoDB connection URI.
_MONGODB_URI_ENV_VARS = ("APPSPEC_MONGODB_URI", "MONGODB_URI")


def resolve_mongodb_uri(explicit: str | None) -> str:
    """Resolve a MongoDB URI from an explicit flag or environment defaults.

    Precedence: ``--uri`` flag → ``APPSPEC_MONGODB_URI`` → ``MONGODB_URI``.
    Exits with a clear message when none is available.
    """
    if explicit:
        return explicit
    for var in _MONGODB_URI_ENV_VARS:
        value = os.environ.get(var)
        if value:
            return value
    console.print(
        "[red]No MongoDB URI provided.[/red]\n"
        "Pass [bold]--uri[/bold] or set [bold]APPSPEC_MONGODB_URI[/bold] "
        "(or [bold]MONGODB_URI[/bold])."
    )
    sys.exit(1)


def atomic_write_text(path: Path, content: str) -> None:
    """Write ``content`` to ``path`` atomically.

    Writes to a temporary file in the same directory and ``os.replace``s it
    into place, so a crash or interrupt can never leave a half-written
    ``appspec.json`` (or any other spec file) behind.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        # Best-effort cleanup of the temp file on any failure.
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


def _find_appspec_dir() -> Path:
    if _appspec_path_override is not None:
        return _appspec_path_override

    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        candidate = parent / "appspec"
        if (candidate / "appspec.json").exists():
            return candidate
    return cwd / "appspec"


def _load_spec():
    from appspec.compiler import load_from_folder

    folder = _find_appspec_dir()
    if not (folder / "appspec.json").exists():
        console.print(
            f"[red]No appspec.json found in {folder}[/red]\n"
            "Run [bold]appspec init[/bold] to create one."
        )
        sys.exit(1)
    return load_from_folder(folder), folder


@click.group()
@click.version_option(package_name="appspec")
@click.option("--path", "appspec_path", default=None, type=click.Path(exists=False),
              help="Path to appspec/ directory (default: auto-detect)")
def main(appspec_path: str | None):
    """AppSpec — The Document Model for AI Code Generation."""
    global _appspec_path_override
    if appspec_path:
        _appspec_path_override = Path(appspec_path)


# Register command groups
from appspec.cli.commands import (  # noqa: E402, F401
    change,
    create,
    generate,
    mongodb,
    seed,
    spec,
    studio,
)

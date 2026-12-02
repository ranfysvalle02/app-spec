"""Static + m-stash target — a backend-free single-page app.

Produces the same Tailwind UI as the ``tailwind-ui`` target, but wired to
`m-stash <https://m-stash.com>`_ for sign-in and per-user storage instead of a
REST+JWT backend. The output is just ``index.html`` plus a ``README.md`` — no
server, database, Dockerfile, or OpenAPI document — so it can be dropped onto
any static host.

Only a publishable ``pk_`` key is ever embedded in the page; it ships with a
``pk_REPLACE_ME`` placeholder that triggers a one-time setup screen on first
load. Secret ``sk_`` keys are server-only and rejected everywhere in the UI.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, FileSystemLoader

from appspec.generation.contracts import BaseTarget

if TYPE_CHECKING:
    from appspec.models import AppSpec

_TEMPLATES = Path(__file__).parent / "templates"

PLACEHOLDER_APP_KEY = "pk_REPLACE_ME"
DEFAULT_API_URL = "https://m-stash.com"


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(_TEMPLATES)),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


class StaticMStashTarget(BaseTarget):
    name = "static-mstash"
    description = "Static single-page app (no backend) — sign-in and per-user data via m-stash"
    standalone = True

    def supports(self, spec: AppSpec) -> bool:
        # Backend-agnostic, like the Tailwind UI it reuses: any spec with entities.
        return bool(spec.entities)

    def render(self, spec: AppSpec) -> dict[str, str]:
        # Reuse the canonical Tailwind UI, swapping only its data/auth layer for
        # m-stash. Instantiated directly (not via the registry) to stay pure and
        # deterministic.
        from appspec.generation.targets.tailwind_ui.target import TailwindUITarget

        ui = TailwindUITarget().render(
            spec,
            backend="mstash",
            mstash_app_key=PLACEHOLDER_APP_KEY,
            mstash_api_url=DEFAULT_API_URL,
        )

        env = _env()
        readme = env.get_template("README.md.jinja").render(
            spec=spec,
            placeholder_key=PLACEHOLDER_APP_KEY,
            default_api_url=DEFAULT_API_URL,
        )

        return {"index.html": ui["index.html"], "README.md": readme}

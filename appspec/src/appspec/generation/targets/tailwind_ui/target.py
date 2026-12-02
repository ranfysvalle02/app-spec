"""Tailwind UI — backend-agnostic frontend target with composable page sections.

Produces a single ``index.html`` that uses Tailwind CSS (CDN) and vanilla JS
to provide a full page-driven interface against any backend that exposes the
standard AppSpec REST convention (``/api/{collection}``).

Pages, layouts, and section types are defined in ``spec.ui.pages``.  When pages
are absent, ``_ensure_pages`` from the LLM pipeline auto-generates a dashboard
plus one CRUD page per entity for backward compatibility.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from jinja2 import Environment, FileSystemLoader

from appspec.generation.contracts import BaseTarget
from appspec.models import SectionType

if TYPE_CHECKING:
    from appspec.models import AppSpec

_TEMPLATES = Path(__file__).parent / "templates"


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(_TEMPLATES)),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def _pages_to_json(pages: list[Any]) -> str:
    """Serialize page specs to a JS-embeddable JSON array."""
    out = []
    for p in pages:
        pd = p.model_dump(mode="json") if hasattr(p, "model_dump") else dict(p)
        out.append(pd)
    return json.dumps(out, indent=2)


class TailwindUITarget(BaseTarget):
    name = "tailwind-ui"
    description = "Zero-build Tailwind CSS + vanilla JS frontend with composable page sections (backend-agnostic)"

    def supports(self, spec: AppSpec) -> bool:
        return bool(spec.entities)

    def render(
        self,
        spec: AppSpec,
        backend: str = "rest",
        mstash_app_key: str = "pk_REPLACE_ME",
        mstash_api_url: str = "https://m-stash.com",
    ) -> dict[str, str]:
        """Render the single-page UI.

        ``backend`` selects the data/auth layer baked into the page:
          * ``"rest"``   – the default REST+JWT convention (``/api/{collection}``).
          * ``"mstash"`` – sign-in and per-user storage via the m-stash client.

        ``mstash_app_key`` / ``mstash_api_url`` are only consumed by the
        ``"mstash"`` backend; a ``pk_REPLACE_ME`` placeholder key makes the
        generated page show a one-time setup screen on first load.

        The ``"rest"`` output is the canonical frontend and must stay
        byte-identical regardless of these parameters' existence.
        """
        from appspec.llm.pipeline import _ensure_pages

        spec = _ensure_pages(spec)
        pages = spec.ui.pages

        has_charts = any(
            section.type == SectionType.CHART
            for page in pages
            for section in page.sections
        )
        has_maps = any(
            section.type == SectionType.MAP
            for page in pages
            for section in page.sections
        )

        env = _env()
        html = env.get_template("base.html.jinja").render(
            spec=spec,
            pages=pages,
            pages_json=_pages_to_json(pages),
            has_charts=has_charts,
            has_maps=has_maps,
            endpoint_roles_json=json.dumps(_endpoint_roles(spec)),
            backend=backend,
            mstash_app_key=mstash_app_key,
            mstash_api_url=mstash_api_url,
        )
        return {"index.html": html}


def _endpoint_roles(spec: AppSpec) -> dict[str, dict[str, Any]]:
    """Map each collection to the roles allowed for write operations.

    Value semantics per operation:
      * ``None``  – no such endpoint is declared for the entity.
      * ``[]``    – endpoint exists with no role restriction (any caller).
      * ``[...]`` – endpoint exists and is limited to the listed roles.

    The frontend uses this to hide create/edit/delete controls that the
    signed-in user's role is not permitted to use.
    """
    out: dict[str, dict[str, Any]] = {}
    for entity in spec.entities:
        perms: dict[str, Any] = {}
        for op in ("create", "update", "delete"):
            matching = [
                ep
                for ep in spec.endpoints
                if ep.entity == entity.name and ep.operation.value == op
            ]
            if not matching:
                perms[op] = None
            elif any(not ep.roles for ep in matching):
                perms[op] = []
            else:
                merged: set[str] = set()
                for ep in matching:
                    merged.update(ep.roles)
                perms[op] = sorted(merged)
        out[entity.collection] = perms
    return out

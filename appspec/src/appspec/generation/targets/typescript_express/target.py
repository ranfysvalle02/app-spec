"""TypeScript + Express code generation target (MongoDB or PostgreSQL)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, FileSystemLoader

from appspec.engines import get_adapter
from appspec.generation.contracts import BaseTarget
from appspec.generation.openapi import render_openapi_json
from appspec.generation.route_helpers import build_route_meta
from appspec.models import DatabaseEngine

if TYPE_CHECKING:
    from appspec.models import AppSpec

_TEMPLATES = Path(__file__).parent / "templates"


def _env(*search_paths: Path) -> Environment:
    return Environment(
        loader=FileSystemLoader([str(p) for p in search_paths]),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


class TypeScriptExpressTarget(BaseTarget):
    name = "typescript-express"
    description = "TypeScript backend with Express, database-agnostic (MongoDB or PostgreSQL)"

    def supports(self, spec: AppSpec) -> bool:
        return spec.database.engine in (DatabaseEngine.MONGODB, DatabaseEngine.POSTGRESQL)

    def render(self, spec: AppSpec) -> dict[str, str]:
        adapter = get_adapter(spec.database.engine)
        engine_dir = "mongodb" if not adapter.is_sql else "sql"
        engine_path = _TEMPLATES / engine_dir

        env = _env(engine_path, _TEMPLATES)

        ctx = {"spec": spec, "db": adapter, "route_meta": build_route_meta(spec)}
        files: dict[str, str] = {}

        tmpl_names = [
            "server.ts", "models.ts", "routes.ts", "package.json",
            "tsconfig.json", "Dockerfile", "docker-compose.yml", ".env.example",
        ]
        if adapter.is_sql:
            tmpl_names.append("database.ts")
        if spec.auth.enabled:
            tmpl_names.append("auth.ts")

        for tmpl_name in tmpl_names:
            jinja_name = f"{tmpl_name}.jinja"
            resolved = engine_path / jinja_name
            if not resolved.exists():
                resolved = _TEMPLATES / jinja_name
            if resolved.exists():
                files[tmpl_name] = env.get_template(jinja_name).render(**ctx)

        # Generated test suite + its runner config (shared across engines).
        for shared_name in ("api.test.ts", "vitest.config.ts"):
            resolved = _TEMPLATES / f"{shared_name}.jinja"
            if resolved.exists():
                files[shared_name] = env.get_template(f"{shared_name}.jinja").render(**ctx)

        files["openapi.json"] = render_openapi_json(spec)
        return files

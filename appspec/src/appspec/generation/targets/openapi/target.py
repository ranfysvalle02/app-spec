"""OpenAPI 3.1.0 code generation target."""

from __future__ import annotations

from typing import TYPE_CHECKING

from appspec.generation.contracts import BaseTarget
from appspec.generation.openapi import render_openapi_json

if TYPE_CHECKING:
    from appspec.models import AppSpec


class OpenAPITarget(BaseTarget):
    name = "openapi"
    description = "OpenAPI 3.1.0 specification (openapi.json)"

    def supports(self, spec: AppSpec) -> bool:
        return True

    def render(self, spec: AppSpec) -> dict[str, str]:
        return {"openapi.json": render_openapi_json(spec)}

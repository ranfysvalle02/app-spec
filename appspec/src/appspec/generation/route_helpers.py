"""Shared helpers for computing query capabilities per entity.

Backend code-generation targets (python-fastapi, typescript-express) all need
the same notion of which fields are filterable, sortable, and searchable for an
entity's ``list`` endpoint. Centralizing it here keeps the four route templates
consistent and makes the behavior testable independently of Jinja.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from appspec.models import AppSpec

# Fields usable as exact-match query parameters.
_SCALAR_FILTER_TYPES = {
    "string", "text", "email", "enum", "reference", "integer", "float", "boolean",
}
# Fields searchable with a case-insensitive text query (``?q=``).
_SEARCH_TYPES = {"string", "text", "email"}
# Field types that cannot be sorted in a stable, index-friendly way.
_NON_SORT_TYPES = {"array", "object", "geo_point", "vector"}
# Framework/ORM-managed fields that routes handle explicitly.
_MANAGED = {"id", "_id", "created_at", "updated_at"}


def build_route_meta(spec: AppSpec) -> dict[str, dict[str, Any]]:
    """Return ``{entity_name: {filter_fields, sort_fields, sort_names, search_fields}}``."""
    meta: dict[str, dict[str, Any]] = {}
    for entity in spec.entities:
        eps = [e for e in spec.endpoints if e.entity == entity.name]
        list_eps = [e for e in eps if e.operation.value == "list"]
        list_ep = list_eps[0] if list_eps else None
        ep_filters = set(list_ep.filters) if list_ep else set()
        ep_sorts = set(list_ep.sort_fields) if list_ep else set()

        filter_fields, sort_fields, search_fields = [], [], []
        for f in entity.fields:
            if f.name in _MANAGED:
                continue
            tv = f.type.value
            if (f.name in ep_filters or f.is_filterable) and tv in _SCALAR_FILTER_TYPES:
                filter_fields.append(f)
            if (f.name in ep_sorts or f.is_sortable) and tv not in _NON_SORT_TYPES:
                sort_fields.append(f)
            if tv in _SEARCH_TYPES:
                search_fields.append(f)

        meta[entity.name] = {
            "filter_fields": filter_fields,
            "sort_fields": sort_fields,
            "sort_names": [f.name for f in sort_fields],
            "search_fields": search_fields,
        }
    return meta

"""App plans: a small, reviewable outline produced before the full AppSpec.

Planning splits generation into two easier LLM tasks. The plan is small enough
to check deterministically (and for a person to edit), and the full spec is
then generated against an approved plan instead of a free-form prompt.
"""

from __future__ import annotations

import re
from typing import Literal, get_args

from pydantic import BaseModel, Field

from appspec.models import AppSpec

PlanFieldType = Literal[
    "string", "text", "integer", "float", "boolean", "datetime",
    "email", "enum", "reference", "array",
]
PLAN_FIELD_TYPES: tuple[str, ...] = get_args(PlanFieldType)

MAX_ENTITIES = 12
MAX_FIELDS = 30
MAX_ENUM_VALUES = 20
MAX_ROLES = 8
MAX_NOTES = 10
_MAX_NAME = 48
_MAX_DESCRIPTION = 200
_MAX_SUMMARY = 400

_SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
_PASCAL_RE = re.compile(r"^[A-Z][a-zA-Z0-9]*$")
_SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_RESERVED_FIELDS = {"id", "_id", "created_at", "updated_at"}


class PlanField(BaseModel):
    name: str
    type: PlanFieldType = "string"
    required: bool = False
    enum_values: list[str] = Field(default_factory=list)
    reference: str = Field(default="", description="Target entity's collection when type=reference")
    description: str = ""


class PlanEntity(BaseModel):
    name: str = Field(..., description="PascalCase")
    collection: str = Field(..., description="snake_case, plural")
    description: str = ""
    fields: list[PlanField] = Field(default_factory=list)


class AppPlan(BaseModel):
    app_name: str
    slug: str = Field(..., description="kebab-case")
    summary: str = ""
    auth_enabled: bool = True
    roles: list[str] = Field(default_factory=list)
    entities: list[PlanEntity] = Field(default_factory=list)
    notes: list[str] = Field(
        default_factory=list,
        description="Assumptions made, or requirements that don't fit the outline",
    )


def _snake(text: str) -> str:
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", text.strip())
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def normalize_plan(plan: AppPlan) -> AppPlan:
    """Apply safe cosmetic fixes (whitespace, missing collection, duplicate enum values)."""
    data = plan.model_dump()
    data["app_name"] = data["app_name"].strip()
    data["slug"] = data["slug"].strip().lower() or re.sub(r"_", "-", _snake(data["app_name"]))
    data["summary"] = data["summary"].strip()
    data["roles"] = [r.strip().lower() for r in data["roles"] if r.strip()] if data["auth_enabled"] else []
    if data["auth_enabled"] and not data["roles"]:
        data["roles"] = ["admin", "member"]
    data["notes"] = [n.strip() for n in data["notes"] if n.strip()]
    for ent in data["entities"]:
        ent["name"] = ent["name"].strip()
        ent["collection"] = ent["collection"].strip() or f"{_snake(ent['name'])}s"
        ent["description"] = ent["description"].strip()
        for fld in ent["fields"]:
            fld["name"] = fld["name"].strip()
            fld["description"] = fld["description"].strip()
            fld["reference"] = fld["reference"].strip() if fld["type"] == "reference" else ""
            if fld["type"] == "enum":
                fld["enum_values"] = list(dict.fromkeys(v.strip() for v in fld["enum_values"] if v.strip()))
            else:
                fld["enum_values"] = []
    return AppPlan.model_validate(data)


def check_plan(plan: AppPlan) -> list[str]:
    """Return human-readable problems that would make the plan unbuildable."""
    issues: list[str] = []

    def too_long(label: str, value: str, limit: int) -> None:
        if len(value) > limit:
            issues.append(f"{label} is too long ({len(value)} > {limit} characters)")

    if not plan.app_name:
        issues.append("App name is required")
    too_long("App name", plan.app_name, 80)
    if not _SLUG_RE.match(plan.slug) or len(plan.slug) > 60:
        issues.append(f"Slug '{plan.slug}' must be lowercase kebab-case (a-z, 0-9, hyphens), up to 60 characters")
    too_long("Summary", plan.summary, _MAX_SUMMARY)

    if plan.auth_enabled:
        if len(plan.roles) > MAX_ROLES:
            issues.append(f"At most {MAX_ROLES} roles")
        for role in plan.roles:
            if not _SNAKE_RE.match(role) or len(role) > 32:
                issues.append(f"Role '{role}' must be lowercase letters, digits, or underscores")

    if len(plan.notes) > MAX_NOTES:
        issues.append(f"At most {MAX_NOTES} notes")
    for i, note in enumerate(plan.notes):
        too_long(f"Note {i + 1}", note, _MAX_DESCRIPTION)

    if not plan.entities:
        issues.append("The plan needs at least one entity")
    if len(plan.entities) > MAX_ENTITIES:
        issues.append(f"At most {MAX_ENTITIES} entities (found {len(plan.entities)}) — consolidate")

    collections = {e.collection for e in plan.entities}
    seen_names: set[str] = set()
    seen_collections: set[str] = set()
    for ent in plan.entities:
        label = ent.name or "(unnamed entity)"
        if not _PASCAL_RE.match(ent.name) or len(ent.name) > _MAX_NAME:
            issues.append(f"Entity '{label}': name must be PascalCase (e.g. Patient)")
        if not _SNAKE_RE.match(ent.collection) or len(ent.collection) > _MAX_NAME:
            issues.append(f"{label}: collection '{ent.collection}' must be lowercase snake_case (e.g. patients)")
        if ent.name in seen_names:
            issues.append(f"Duplicate entity name '{ent.name}'")
        if ent.collection in seen_collections:
            issues.append(f"Duplicate collection '{ent.collection}'")
        seen_names.add(ent.name)
        seen_collections.add(ent.collection)
        too_long(f"{label} description", ent.description, _MAX_DESCRIPTION)

        if not ent.fields:
            issues.append(f"{label}: add at least one field")
        if len(ent.fields) > MAX_FIELDS:
            issues.append(f"{label}: at most {MAX_FIELDS} fields")
        if ent.fields and not any(f.required and f.type != "reference" for f in ent.fields):
            issues.append(f"{label}: mark at least one non-reference field as required (e.g. name or title)")

        seen_fields: set[str] = set()
        for fld in ent.fields:
            where = f"{label}.{fld.name or '(unnamed field)'}"
            if not _SNAKE_RE.match(fld.name) or len(fld.name) > _MAX_NAME:
                issues.append(f"{where}: field name must be lowercase snake_case")
            if fld.name in _RESERVED_FIELDS:
                issues.append(f"{where}: '{fld.name}' is reserved and added automatically — remove it")
            if fld.name in seen_fields:
                issues.append(f"{where}: duplicate field name")
            seen_fields.add(fld.name)
            too_long(f"{where} description", fld.description, _MAX_DESCRIPTION)
            if fld.type == "enum":
                if not fld.enum_values:
                    issues.append(f"{where}: enum fields need at least one value")
                if len(fld.enum_values) > MAX_ENUM_VALUES:
                    issues.append(f"{where}: at most {MAX_ENUM_VALUES} enum values")
                if any(len(v) > 40 for v in fld.enum_values):
                    issues.append(f"{where}: enum values must be 40 characters or fewer")
            if fld.type == "reference" and fld.reference not in collections:
                target = fld.reference or "(empty)"
                issues.append(
                    f"{where}: references unknown collection '{target}' "
                    f"(choose one of: {', '.join(sorted(collections))})"
                )
    return issues


def plan_from_spec(spec: AppSpec) -> AppPlan:
    """Summarise an existing spec as a plan, so a reopened app can be edited and rebuilt."""
    entities = []
    for ent in spec.entities:
        fields = [
            PlanField(
                name=f.name,
                type=f.type.value if f.type.value in PLAN_FIELD_TYPES else "string",  # type: ignore[arg-type]
                required=f.required,
                enum_values=list(f.enum_values),
                reference=f.reference,
                description=f.description,
            )
            for f in ent.fields
            if f.name not in _RESERVED_FIELDS
        ]
        entities.append(PlanEntity(name=ent.name, collection=ent.collection,
                                   description=ent.description, fields=fields))
    return AppPlan(
        app_name=spec.app_name, slug=spec.slug, summary=spec.description,
        auth_enabled=spec.auth.enabled, roles=list(spec.auth.roles), entities=entities,
    )


def render_plan(plan: AppPlan) -> str:
    """Compact text outline of a plan, used as authoritative context for spec generation."""
    lines = [f"App: {plan.app_name} (slug: {plan.slug})"]
    if plan.summary:
        lines.append(f"Summary: {plan.summary}")
    if plan.auth_enabled:
        lines.append(f"Auth: enabled; roles: {', '.join(plan.roles) or 'none'}")
    else:
        lines.append("Auth: disabled")
    lines.append("Entities:")
    for ent in plan.entities:
        lines.append(f"- {ent.name} (collection: {ent.collection}){': ' + ent.description if ent.description else ''}")
        for fld in ent.fields:
            kind: str = fld.type
            if fld.type == "enum":
                kind += f" [{', '.join(fld.enum_values)}]"
            elif fld.type == "reference":
                kind += f" -> {fld.reference}"
            req = ", required" if fld.required else ""
            desc = f" — {fld.description}" if fld.description else ""
            lines.append(f"    - {fld.name}: {kind}{req}{desc}")
    if plan.notes:
        lines.append("Notes:")
        lines.extend(f"- {n}" for n in plan.notes)
    return "\n".join(lines)


def plan_conformance(plan: AppPlan, spec: AppSpec) -> list[str]:
    """Differences between an approved plan and a generated spec that the LLM must fix."""
    issues: list[str] = []
    spec_entities = {e.name: e for e in spec.entities}
    planned = {e.name for e in plan.entities}
    for ent in plan.entities:
        got = spec_entities.get(ent.name)
        if got is None:
            issues.append(f"Entity '{ent.name}' from the approved plan is missing")
            continue
        if got.collection != ent.collection:
            issues.append(f"Entity '{ent.name}' must use collection '{ent.collection}' (got '{got.collection}')")
        got_fields = {f.name: f for f in got.fields}
        for fld in ent.fields:
            gf = got_fields.get(fld.name)
            if gf is None:
                issues.append(f"Field '{ent.name}.{fld.name}' from the approved plan is missing")
            elif gf.type.value != fld.type:
                issues.append(f"Field '{ent.name}.{fld.name}' must have type '{fld.type}' (got '{gf.type.value}')")
            elif fld.type == "reference" and gf.reference != fld.reference:
                issues.append(f"Field '{ent.name}.{fld.name}' must reference '{fld.reference}'")
    for name in spec_entities:
        if name not in planned:
            issues.append(f"Entity '{name}' is not in the approved plan — remove it")
    return issues


def plan_summary_tags(plan: AppPlan) -> list[str]:
    return [f"{e.name} ({len(e.fields)} fields)" for e in plan.entities]

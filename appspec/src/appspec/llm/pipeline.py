"""LLM pipeline: spec generation and seed data generation."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from collections.abc import Callable
from typing import Any

try:
    import litellm
except ImportError:
    litellm = None  # type: ignore[assignment]

from pydantic import ValidationError

from appspec.llm.client import check_litellm, log_usage, resolve_model
from appspec.llm.planning import (
    AppPlan,
    check_plan,
    normalize_plan,
    plan_conformance,
    render_plan,
)
from appspec.llm.prompts import PLAN_CONTEXT_TEMPLATE, PLAN_PROMPT, SCHEMA_PROMPT, get_seed_prompt
from appspec.models import (
    AppSpec,
    AuthSpec,
    CrudOperation,
    DatabaseConfig,
    DatabaseEngine,
    DataField,
    Endpoint,
    EntitySpec,
    FieldType,
    HttpMethod,
    PageLayout,
    PageSection,
    PageSpec,
    SectionType,
)
from appspec.validation import validate

logger = logging.getLogger("appspec.llm")

# Errors a retry cannot fix (bad key, unknown model, malformed request).
_NON_RETRYABLE_ERRORS: tuple[type[BaseException], ...] = tuple(
    getattr(litellm, name)
    for name in ("AuthenticationError", "PermissionDeniedError", "NotFoundError", "BadRequestError")
    if litellm is not None and isinstance(getattr(litellm, name, None), type)
)
_BAD_REQUEST_ERROR: type[BaseException] | None = next(
    (e for e in _NON_RETRYABLE_ERRORS if e.__name__ == "BadRequestError"), None
)

# Thinking models (e.g. Gemini *-latest / Pro) routinely need 50s+ for a full spec.
_LLM_TIMEOUT_SECONDS = float(os.getenv("APPSPEC_LLM_TIMEOUT", "180"))

# Transient-error retry policy for a single LLM call (network blips, 429s, 5xx).
_MAX_TRANSIENT_ATTEMPTS = 3
_BACKOFF_BASE_SECONDS = 0.5
_BACKOFF_CAP_SECONDS = 8.0

ProgressFn = Callable[[str], None]


def _no_progress(_message: str) -> None:
    return None


def _retry_note(next_attempt: int, total: int, problems: list[str]) -> str:
    first = problems[0][:90] if problems else "an unusable response"
    more = f" (+{len(problems) - 1} more)" if len(problems) > 1 else ""
    return f"Attempt {next_attempt}/{total}: fixing {first}{more}"


async def _acompletion(
    *,
    model: str,
    messages: list[dict[str, str]],
    temperature: float,
    response_schema: Any | None = None,
) -> Any:
    """Call ``litellm.acompletion`` with structured-output and resilience.

    Behaviour:
      1. If ``response_schema`` is provided (a Pydantic model class or a
         ``{"type": "json_schema", ...}`` dict), attempt a single structured
         ("JSON Schema mode") completion first. Any failure falls back to the
         portable ``{"type": "json_object"}`` mode rather than aborting.
      2. The ``json_object`` fallback is retried with exponential backoff so
         transient provider errors (timeouts, rate limits, 5xx) recover
         automatically instead of bubbling up on the first hiccup.
      3. Authentication / permission / unknown-model errors are raised
         immediately — retrying them only delays a clear error message.
    """
    last_exc: Exception | None = None

    if response_schema is not None:
        try:
            return await litellm.acompletion(
                model=model,
                messages=messages,
                temperature=temperature,
                response_format=response_schema,
                timeout=_LLM_TIMEOUT_SECONDS,
            )
        except Exception as exc:  # noqa: BLE001 - provider SDKs raise many types
            if isinstance(exc, _NON_RETRYABLE_ERRORS) and not _is_bad_request(exc):
                raise
            last_exc = exc
            logger.warning(
                "Structured JSON-schema completion failed; "
                "falling back to json_object mode: %s",
                exc,
            )

    for attempt in range(_MAX_TRANSIENT_ATTEMPTS):
        try:
            return await litellm.acompletion(
                model=model,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"},
                timeout=_LLM_TIMEOUT_SECONDS,
            )
        except Exception as exc:  # noqa: BLE001 - provider SDKs raise many types
            if isinstance(exc, _NON_RETRYABLE_ERRORS):
                raise
            last_exc = exc
            if attempt < _MAX_TRANSIENT_ATTEMPTS - 1:
                delay = min(_BACKOFF_BASE_SECONDS * (2**attempt), _BACKOFF_CAP_SECONDS)
                logger.warning(
                    "LLM completion failed (attempt %d/%d), retrying in %.1fs: %s",
                    attempt + 1,
                    _MAX_TRANSIENT_ATTEMPTS,
                    delay,
                    exc,
                )
                await asyncio.sleep(delay)

    raise last_exc or RuntimeError("litellm.acompletion returned no response")


def _is_bad_request(exc: BaseException) -> bool:
    """A 400 in JSON-schema mode usually means the schema was rejected — fall back."""
    return _BAD_REQUEST_ERROR is not None and isinstance(exc, _BAD_REQUEST_ERROR)


def _seed_response_schema(spec: AppSpec) -> dict[str, Any]:
    """Build a JSON-schema response format whose keys are collection names.

    Kept intentionally permissive (``items`` is a free-form object) so the
    model can produce rich documents while still being nudged toward the
    correct top-level shape. Falls back to ``json_object`` automatically if a
    provider rejects it (see :func:`_acompletion`).
    """
    properties = {
        entity.collection: {"type": "array", "items": {"type": "object"}}
        for entity in spec.entities
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "seed_data",
            "schema": {
                "type": "object",
                "properties": properties,
            },
        },
    }


def _ensure_endpoints(spec: AppSpec) -> AppSpec:
    if spec.endpoints:
        return spec
    endpoints = []
    for entity in spec.entities:
        c = entity.collection
        endpoints.extend([
            Endpoint(method=HttpMethod.GET, path=f"/{c}", entity=entity.name, operation=CrudOperation.LIST),
            Endpoint(method=HttpMethod.GET, path=f"/{c}/{{id}}", entity=entity.name, operation=CrudOperation.GET),
            Endpoint(method=HttpMethod.POST, path=f"/{c}", entity=entity.name, operation=CrudOperation.CREATE),
            Endpoint(method=HttpMethod.PUT, path=f"/{c}/{{id}}", entity=entity.name, operation=CrudOperation.UPDATE),
            Endpoint(method=HttpMethod.DELETE, path=f"/{c}/{{id}}", entity=entity.name, operation=CrudOperation.DELETE),
        ])
    data = spec.to_dict()
    data["endpoints"] = [e.model_dump(mode="json") for e in endpoints]
    return AppSpec.from_dict(data)


def _ensure_pages(spec: AppSpec) -> AppSpec:
    """Auto-generate sensible UI pages when ``spec.ui.pages`` is empty.

    Produces a dashboard overview page plus one CRUD page per entity,
    keeping backward compatibility with specs that predate the page system.
    """
    if spec.ui.pages:
        return spec

    pages: list[PageSpec] = []

    # ── Dashboard page ───────────────────────────────────────────────────
    dashboard_sections: list[PageSection] = []

    # KPI row: one count metric per entity
    kpi_metrics = [
        {"label": entity.name, "data_source": entity.collection, "aggregation": "count"}
        for entity in spec.entities
    ]
    dashboard_sections.append(
        PageSection(
            id="overview-kpis",
            type=SectionType.KPI_ROW,
            title="Overview",
            config={"metrics": kpi_metrics},
            col_span=3,
        )
    )

    # Charts for entities with enum fields (pie) or sortable datetime fields (line)
    for entity in spec.entities:
        enum_fields = [f for f in entity.fields if f.type == FieldType.ENUM]
        if enum_fields:
            ef = enum_fields[0]
            dashboard_sections.append(
                PageSection(
                    id=f"chart-{entity.collection}-{ef.name}",
                    type=SectionType.CHART,
                    title=f"{entity.name} by {ef.name.replace('_', ' ').title()}",
                    data_source=entity.collection,
                    config={
                        "chart_type": "pie",
                        "group_by": ef.name,
                        "aggregation": "count",
                    },
                )
            )

        dt_fields = [
            f for f in entity.fields
            if f.type == FieldType.DATETIME and f.is_sortable
        ]
        if dt_fields:
            df = dt_fields[0]
            dashboard_sections.append(
                PageSection(
                    id=f"chart-{entity.collection}-{df.name}",
                    type=SectionType.CHART,
                    title=f"{entity.name} over Time",
                    data_source=entity.collection,
                    config={
                        "chart_type": "line",
                        "x_field": df.name,
                        "aggregation": "count",
                    },
                )
            )

    pages.append(
        PageSpec(
            id="dashboard",
            label="Dashboard",
            layout=PageLayout.DASHBOARD,
            icon="chart-bar",
            is_default=True,
            sections=dashboard_sections,
        )
    )

    # ── One CRUD page per entity ─────────────────────────────────────────
    for entity in spec.entities:
        pages.append(
            PageSpec(
                id=entity.collection,
                label=entity.name,
                icon="table-cells",
                data_collections=[entity.collection],
                sections=[
                    PageSection(
                        id=f"table-{entity.collection}",
                        type=SectionType.TABLE,
                        title=entity.name,
                        data_source=entity.collection,
                        config={"page_size": 25},
                    )
                ],
            )
        )

    data = spec.to_dict()
    data["ui"]["pages"] = [p.model_dump(mode="json") for p in pages]
    return AppSpec.from_dict(data)


async def create_plan(
    prompt: str,
    model: str = "",
    temperature: float = 0.2,
    max_retries: int = 2,
    *,
    on_progress: ProgressFn | None = None,
) -> AppPlan:
    """Break a prompt into a small, checked :class:`AppPlan` (one short LLM call, plus repairs)."""
    check_litellm()
    model = resolve_model(model)
    notify = on_progress or _no_progress
    total = max_retries + 1

    messages = [
        {"role": "system", "content": PLAN_PROMPT},
        {"role": "user", "content": prompt},
    ]
    last_error: Exception | None = None
    notify(f"Asking {model} to outline the app")

    for attempt in range(1, total + 1):
        response = await _acompletion(
            model=model, messages=messages, temperature=temperature, response_schema=AppPlan,
        )
        log_usage(response, f"plan (attempt {attempt})")

        raw_content = response.choices[0].message.content
        if not raw_content:
            last_error = ValueError("LLM returned an empty plan")
            if attempt < total:
                notify(_retry_note(attempt + 1, total, ["an empty response"]))
            continue

        try:
            plan = normalize_plan(AppPlan.model_validate_json(raw_content))
            problems = check_plan(plan)
        except (ValidationError, ValueError) as e:
            problems = [f"invalid plan JSON: {e}"]

        if not problems:
            return plan

        last_error = ValueError("Plan has problems: " + "; ".join(problems[:8]))
        messages.append({"role": "assistant", "content": raw_content})
        messages.append({
            "role": "user",
            "content": "The plan has problems:\n- " + "\n- ".join(problems[:20])
                       + "\n\nReturn a corrected JSON plan.",
        })
        if attempt < total:
            notify(_retry_note(attempt + 1, total, problems))

    raise last_error or ValueError("Failed to generate a valid plan")


def spec_from_plan(plan: AppPlan, engine: str = "mongodb") -> AppSpec:
    """Build a valid AppSpec straight from a plan, without an LLM.

    Used as the fallback when spec generation keeps failing, so an approved
    plan always produces an app.
    """
    name_by_collection = {e.collection: e.name for e in plan.entities}
    entities = []
    for pe in plan.entities:
        fields = []
        for pf in pe.fields:
            ftype = FieldType(pf.type)
            fields.append(DataField(
                name=pf.name,
                type=ftype,
                required=pf.required,
                description=pf.description,
                enum_values=pf.enum_values if ftype == FieldType.ENUM else [],
                reference=pf.reference if ftype == FieldType.REFERENCE else "",
                is_filterable=ftype in (FieldType.ENUM, FieldType.REFERENCE, FieldType.BOOLEAN),
                is_sortable=ftype in (FieldType.DATETIME, FieldType.INTEGER, FieldType.FLOAT),
            ))
        relationships = sorted({
            name_by_collection[pf.reference]
            for pf in pe.fields
            if pf.type == "reference"
            and pf.reference in name_by_collection
            and name_by_collection[pf.reference] != pe.name
        })
        entities.append(EntitySpec(
            name=pe.name,
            collection=pe.collection,
            description=pe.description or f"A {pe.name} record.",
            fields=fields,
            relationships=relationships,
        ))

    roles = list(plan.roles) if plan.auth_enabled else []
    default_role = next((r for r in roles if r != "admin"), roles[0] if roles else "")
    spec = AppSpec(
        app_name=plan.app_name,
        slug=plan.slug,
        description=plan.summary,
        database=DatabaseConfig(engine=DatabaseEngine(engine)),
        auth=AuthSpec(enabled=plan.auth_enabled, roles=roles, default_role=default_role),
        entities=entities,
    )
    return _ensure_pages(_ensure_endpoints(spec))


async def create_spec(
    prompt: str,
    model: str = "",
    temperature: float = 0.2,
    max_retries: int = 3,
    *,
    plan: AppPlan | None = None,
    on_progress: ProgressFn | None = None,
) -> AppSpec:
    """Generate a validated AppSpec document from a prompt.

    With an approved ``plan``, the LLM must implement it exactly (checked on
    every attempt), and if the LLM still fails the spec is built directly from
    the plan; the result's ``metadata["spec_source"]`` is then ``"plan"``.
    """
    check_litellm()
    model = resolve_model(model)
    notify = on_progress or _no_progress
    total = max_retries + 1

    user_content = (
        PLAN_CONTEXT_TEMPLATE.format(prompt=prompt, plan=render_plan(plan)) if plan else prompt
    )
    messages = [
        {"role": "system", "content": SCHEMA_PROMPT},
        {"role": "user", "content": user_content},
    ]
    last_error: Exception | None = None
    notify(f"Expanding the plan into a full spec with {model}" if plan
           else f"Asking {model} for a full spec")

    for attempt in range(1, total + 1):
        try:
            response = await _acompletion(
                model=model,
                messages=messages,
                temperature=temperature,
                response_schema=AppSpec,
            )
        except Exception as exc:  # noqa: BLE001 - provider SDKs raise many types
            if plan is None or (isinstance(exc, _NON_RETRYABLE_ERRORS) and not _is_bad_request(exc)):
                raise
            last_error = exc
            break
        log_usage(response, f"schema (attempt {attempt})")

        raw_content = response.choices[0].message.content
        if not raw_content:
            last_error = ValueError("LLM returned empty response")
            if attempt < total:
                notify(_retry_note(attempt + 1, total, ["an empty response"]))
            continue

        try:
            spec = AppSpec.from_json(raw_content)
        except (ValidationError, ValueError) as e:
            last_error = ValueError(f"Failed to parse LLM output as AppSpec: {e}")
            messages.append({"role": "assistant", "content": raw_content})
            messages.append({
                "role": "user",
                "content": (
                    f"The JSON you produced failed validation: {e}\n\n"
                    "Please fix the issues and return a corrected JSON object."
                ),
            })
            if attempt < total:
                notify(_retry_note(attempt + 1, total, ["JSON that doesn't match the AppSpec schema"]))
            continue

        problems = [f"{i.path}: {i.message}" for i in validate(spec).errors]
        if plan is not None:
            problems += plan_conformance(plan, spec)
        if problems:
            error_msgs = "; ".join(problems)
            last_error = ValueError(f"Spec validation failed: {error_msgs}")
            messages.append({"role": "assistant", "content": raw_content})
            messages.append({
                "role": "user",
                "content": (
                    f"The spec has validation errors: {error_msgs}\n\n"
                    "Please fix all errors and return a corrected JSON object."
                ),
            })
            if attempt < total:
                notify(_retry_note(attempt + 1, total, problems))
            continue

        spec = _ensure_endpoints(spec)
        spec = _ensure_pages(spec)
        return spec

    if plan is not None:
        logger.warning("Spec generation failed (%s); building the spec from the plan", last_error)
        notify("The model kept failing, so the spec is being built directly from the plan")
        spec = spec_from_plan(plan)
        if validate(spec).valid:
            data = spec.to_dict()
            data["metadata"]["spec_source"] = "plan"
            return AppSpec.from_dict(data)

    raise last_error or ValueError("Failed to generate a valid AppSpec")


_RESERVED_SEED_KEYS = {"id", "_id", "created_at", "updated_at"}


def _fallback_value(field: Any, entity_name: str, index: int) -> Any:
    """Generate deterministic fallback values for a field."""
    field_type = field.type.value
    field_name = field.name.lower()
    n = index + 1

    if field_type == "email" or "email" in field_name:
        return f"{entity_name.lower()}_{n}@example.com"
    if field_type in {"string", "text"}:
        if "name" in field_name or "title" in field_name:
            return f"{entity_name} {n}"
        if "description" in field_name:
            return f"Sample {entity_name.lower()} description {n}"
        if "phone" in field_name:
            return f"+1-555-01{n:02d}"
        return f"sample_{field.name}_{n}"
    if field_type == "integer":
        return n
    if field_type == "float":
        return round(float(n) * 1.1, 2)
    if field_type == "boolean":
        return n % 2 == 1
    if field_type == "datetime":
        month = ((n - 1) % 12) + 1
        day = ((n - 1) % 28) + 1
        hour = (n * 3) % 24
        return f"2025-{month:02d}-{day:02d}T{hour:02d}:00:00Z"
    if field_type == "enum":
        if field.enum_values:
            return field.enum_values[(n - 1) % len(field.enum_values)]
        return "unknown"
    if field_type == "array":
        return []
    if field_type == "object":
        return {"label": f"{entity_name} {n}"}
    if field_type == "geo_point":
        return {"type": "Point", "coordinates": [0.0 + n * 0.001, 0.0 + n * 0.001]}
    if field_type == "vector":
        dims = max(int(field.vector_dimensions or 3), 1)
        return [round(0.01 * n, 4)] * dims
    return f"sample_{field.name}_{n}"


def _fallback_seed_data(spec: AppSpec, docs_per_collection: int = 10) -> dict[str, list[dict[str, Any]]]:
    """Build deterministic fallback seed data for all collections."""
    fallback: dict[str, list[dict[str, Any]]] = {}
    for entity in spec.entities:
        docs: list[dict[str, Any]] = []
        non_ref_fields = [
            f
            for f in entity.fields
            if f.type.value != "reference" and f.name not in _RESERVED_SEED_KEYS
        ]
        for i in range(docs_per_collection):
            doc: dict[str, Any] = {}
            for field in non_ref_fields:
                # Always populate required fields; usually populate optional too for richer demo UX.
                if field.required or i < 3:
                    doc[field.name] = _fallback_value(field, entity.name, i)
            docs.append(doc)
        fallback[entity.collection] = docs
    return fallback


def _normalize_seed_data(
    data: dict[str, list[dict[str, Any]]], spec: AppSpec, docs_per_collection: int = 10
) -> dict[str, list[dict[str, Any]]]:
    """Ensure every collection gets usable docs, filling gaps deterministically."""
    normalized: dict[str, list[dict[str, Any]]] = {}
    fallback = _fallback_seed_data(spec, docs_per_collection=docs_per_collection)

    for entity in spec.entities:
        collection = entity.collection
        source_docs = data.get(collection, [])
        if not isinstance(source_docs, list):
            source_docs = []

        non_ref_fields = [
            f
            for f in entity.fields
            if f.type.value != "reference" and f.name not in _RESERVED_SEED_KEYS
        ]
        allowed = {f.name for f in non_ref_fields}

        docs: list[dict[str, Any]] = []
        for idx in range(docs_per_collection):
            source = source_docs[idx] if idx < len(source_docs) and isinstance(source_docs[idx], dict) else {}
            fallback_doc = fallback[collection][idx]
            doc: dict[str, Any] = {}

            for field in non_ref_fields:
                if field.name in source and source[field.name] is not None:
                    doc[field.name] = source[field.name]
                elif field.required:
                    doc[field.name] = fallback_doc.get(field.name)

            # Keep any extra safe keys from source (still constrained to non-reference known fields).
            for key, value in source.items():
                if key in allowed and key not in doc:
                    doc[key] = value

            # If doc is empty but we have non-reference fields, use fallback doc for a useful record.
            if not doc and non_ref_fields:
                doc = dict(fallback_doc)

            # Clamp enum values to the allowed list so charts group correctly.
            for field in non_ref_fields:
                if (
                    field.type.value == "enum"
                    and field.enum_values
                    and field.name in doc
                    and doc[field.name] not in field.enum_values
                ):
                    doc[field.name] = field.enum_values[idx % len(field.enum_values)]

            docs.append(doc)

        normalized[collection] = docs

    return normalized


def _sanitize_seed_data(
    data: dict[str, list[dict[str, Any]]], spec: AppSpec
) -> dict[str, list[dict[str, Any]]]:
    """Strip reference fields and reserved keys from LLM-generated seed data."""
    ref_fields: dict[str, set[str]] = {}
    for entity in spec.entities:
        refs = {f.name for f in entity.fields if f.type.value == "reference"}
        ref_fields[entity.collection] = refs | _RESERVED_SEED_KEYS

    cleaned: dict[str, list[dict[str, Any]]] = {}
    for collection, docs in data.items():
        if not isinstance(docs, list):
            continue
        drop_keys = ref_fields.get(collection, _RESERVED_SEED_KEYS)
        cleaned[collection] = [
            {k: v for k, v in doc.items() if k not in drop_keys}
            for doc in docs if isinstance(doc, dict)
        ]
    return cleaned


def backfill_sample_refs(
    data: dict[str, list[dict[str, Any]]], spec: AppSpec
) -> dict[str, list[dict[str, Any]]]:
    """Assign stable ids and wire up reference fields in seed data.

    Reference fields are stripped during sanitisation/normalisation so that
    invalid LLM-provided ids never leak through. This re-introduces them
    *correctly*: every document gets a deterministic id, then each reference
    field is populated round-robin from the referenced collection's records.

    Without this, generated apps crash on insert — SQL rejects ``NULL`` values
    for ``NOT NULL`` foreign keys, and Mongo documents reference nothing.

    Mutates ``data`` in place and returns it.
    """
    if not data:
        return data

    is_sql = spec.database.engine.value == "postgresql"

    # Phase 1: ensure every seed doc has a stable _id / id so references resolve.
    for coll, docs in data.items():
        if not isinstance(docs, list):
            continue
        coll_hex = hashlib.md5(coll.encode(), usedforsecurity=False).hexdigest()
        for i, doc in enumerate(docs):
            if not isinstance(doc, dict):
                continue
            if not doc.get("_id") and not doc.get("id"):
                if is_sql:
                    doc["id"] = f"00000000-0000-4000-{coll_hex[:4]}-{coll_hex[4:12]}{i:04x}"
                else:
                    doc["_id"] = f"{coll_hex[:20]}{i:04x}"

    # Phase 2: backfill reference fields with real ids from the target collection.
    entities = {e.collection: e for e in spec.entities}
    for coll, docs in data.items():
        if not isinstance(docs, list):
            continue
        entity = entities.get(coll)
        if not entity:
            continue
        ref_fields = [
            f for f in entity.fields if f.type.value == "reference" and f.reference
        ]
        for rf in ref_fields:
            target_docs = data.get(rf.reference, [])
            if not target_docs:
                continue
            valid_ids = {
                d.get("_id") or d.get("id")
                for d in target_docs
                if isinstance(d, dict)
            } - {None}
            pick = 0
            for doc in docs:
                if not isinstance(doc, dict):
                    continue
                current = doc.get(rf.name)
                if current and current in valid_ids:
                    continue
                target = target_docs[pick % len(target_docs)]
                doc[rf.name] = target.get("_id") or target.get("id")
                pick += 1
    return data


async def create_sample_data(
    spec: AppSpec,
    model: str = "",
    temperature: float = 0.4,
    max_retries: int = 1,
) -> dict[str, list[dict[str, Any]]]:
    """Generate realistic seed data for a validated spec."""
    check_litellm()
    model = resolve_model(model)

    entity_summary = []
    for e in spec.entities:
        fields_desc = []
        for f in e.fields:
            parts = [f"  - {f.name}: {f.type.value}"]
            if f.enum_values:
                parts.append(f" (enum: {f.enum_values})")
            if f.type.value == "reference":
                parts.append(f" (references {f.reference})")
            fields_desc.append("".join(parts))
        entity_summary.append(
            f"Entity: {e.name} (collection: {e.collection})\n"
            f"Description: {e.description or 'N/A'}\n"
            f"Fields:\n" + "\n".join(fields_desc)
        )

    user_msg = (
        f"Application: {spec.app_name}\n"
        f"Description: {spec.description}\n\n"
        + "\n\n".join(entity_summary)
    )

    seed_prompt = get_seed_prompt(spec.database.engine.value)
    messages = [
        {"role": "system", "content": seed_prompt},
        {"role": "user", "content": user_msg},
    ]

    seed_schema = _seed_response_schema(spec)

    for attempt in range(1, max_retries + 2):
        response = await _acompletion(
            model=model,
            messages=messages,
            temperature=temperature,
            response_schema=seed_schema,
        )
        log_usage(response, f"seed (attempt {attempt})")

        raw = response.choices[0].message.content
        if not raw:
            continue

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue

        if not isinstance(data, dict):
            continue

        collections = {e.collection for e in spec.entities}
        if not any(k in collections for k in data):
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": f"Keys must be collection names: {sorted(collections)}. Fix and return.",
            })
            continue

        data = _sanitize_seed_data(data, spec)
        data = _normalize_seed_data(data, spec)
        return backfill_sample_refs(data, spec)

    # Final bulletproof fallback: never leave generated apps without seed payload.
    return backfill_sample_refs(_fallback_seed_data(spec), spec)


def create_spec_sync(
    prompt: str, model: str = "", temperature: float = 0.2, max_retries: int = 3,
) -> AppSpec:
    import asyncio
    return asyncio.run(create_spec(prompt, resolve_model(model), temperature, max_retries))


def create_sample_data_sync(
    spec: AppSpec, model: str = "", temperature: float = 0.4, max_retries: int = 1,
) -> dict[str, list[dict[str, Any]]]:
    import asyncio
    return asyncio.run(create_sample_data(spec, resolve_model(model), temperature, max_retries))

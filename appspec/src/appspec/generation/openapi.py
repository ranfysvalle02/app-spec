"""Deterministic OpenAPI 3.1.0 specification generator from an AppSpec document.

Translates ``AppSpec`` entities, fields, endpoints, query metadata, and
authentication settings into a complete, standards-compliant OpenAPI 3.1.0
document — giving every target (including ``typescript-express``, Studio, and
offline tooling) the exact HTTP wire contract without booting a server.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from appspec.generation.route_helpers import build_route_meta

if TYPE_CHECKING:
    from appspec.models import AppSpec, DataField, Endpoint, EntitySpec

_MANAGED_FIELDS = {"id", "_id", "created_at", "updated_at"}


def _field_schema(field: DataField, *, is_sql: bool) -> dict[str, Any]:
    """Convert an AppSpec ``DataField`` to a JSON Schema / OpenAPI 3.1 property."""
    ft = field.type.value
    schema: dict[str, Any] = {}

    if ft == "string" or ft == "text":
        schema["type"] = "string"
        if field.max_length is not None:
            schema["maxLength"] = field.max_length
        if field.pattern:
            schema["pattern"] = field.pattern
    elif ft == "email":
        schema["type"] = "string"
        schema["format"] = "email"
        if field.max_length is not None:
            schema["maxLength"] = field.max_length
        if field.pattern:
            schema["pattern"] = field.pattern
    elif ft == "integer":
        schema["type"] = "integer"
        if field.min_value is not None:
            schema["minimum"] = int(field.min_value)
        if field.max_value is not None:
            schema["maximum"] = int(field.max_value)
    elif ft == "float":
        schema["type"] = "number"
        if field.min_value is not None:
            schema["minimum"] = field.min_value
        if field.max_value is not None:
            schema["maximum"] = field.max_value
    elif ft == "boolean":
        schema["type"] = "boolean"
    elif ft == "datetime":
        schema["type"] = "string"
        schema["format"] = "date-time"
    elif ft == "enum":
        schema["type"] = "string"
        if field.enum_values:
            schema["enum"] = list(field.enum_values)
    elif ft == "reference":
        schema["type"] = "string"
        if is_sql:
            schema["format"] = "uuid"
        schema["x-references"] = field.reference
    elif ft == "array":
        schema["type"] = "array"
        schema["items"] = {}
    elif ft == "object":
        schema["type"] = "object"
        schema["additionalProperties"] = True
    elif ft == "geo_point":
        schema = {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["Point"]},
                "coordinates": {
                    "type": "array",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2,
                },
            },
            "required": ["type", "coordinates"],
        }
    elif ft == "vector":
        schema = {
            "type": "array",
            "items": {"type": "number"},
        }
        if field.vector_dimensions > 0:
            schema["minItems"] = field.vector_dimensions
            schema["maxItems"] = field.vector_dimensions
    else:
        schema["type"] = "string"

    if field.description:
        schema["description"] = field.description
    if field.default is not None:
        schema["default"] = field.default

    return schema


def _nullable(prop: dict[str, Any]) -> dict[str, Any]:
    """Return an OpenAPI 3.1 nullable copy of a property schema."""
    out = dict(prop)
    t = out.get("type")
    if isinstance(t, str):
        out["type"] = [t, "null"]
    return out


def _entity_schemas(entity: EntitySpec, *, is_sql: bool) -> dict[str, dict[str, Any]]:
    """Build ``{Name}Create``, ``{Name}Update``, and ``{Name}Response`` schemas."""
    user_fields = [f for f in entity.fields if f.name not in _MANAGED_FIELDS]

    create_props: dict[str, Any] = {}
    create_required: list[str] = []
    update_props: dict[str, Any] = {}
    response_props: dict[str, Any] = {}
    response_required: list[str] = []

    id_key = "id" if is_sql else "_id"
    id_schema: dict[str, Any] = {"type": "string"}
    if is_sql:
        id_schema["format"] = "uuid"
    response_props[id_key] = id_schema
    response_required.append(id_key)

    for field in user_fields:
        base = _field_schema(field, is_sql=is_sql)
        if field.required:
            create_props[field.name] = base
            create_required.append(field.name)
            if field.type.value == "reference":
                response_props[field.name] = _nullable(base)
            else:
                response_props[field.name] = base
                response_required.append(field.name)
        else:
            opt = _nullable(base)
            create_props[field.name] = opt
            response_props[field.name] = opt
        update_props[field.name] = _nullable(base)

    ts_prop = {"type": ["string", "null"], "format": "date-time"}
    response_props["created_at"] = dict(ts_prop)
    response_props["updated_at"] = dict(ts_prop)

    create_schema: dict[str, Any] = {
        "type": "object",
        "description": f"Create payload for {entity.name}.",
        "properties": create_props,
    }
    if create_required:
        create_schema["required"] = create_required

    update_schema: dict[str, Any] = {
        "type": "object",
        "description": f"Partial-update payload for {entity.name}.",
        "properties": update_props,
    }

    response_schema: dict[str, Any] = {
        "type": "object",
        "description": entity.description or f"{entity.name} record.",
        "properties": response_props,
        "required": response_required,
    }

    return {
        f"{entity.name}Create": create_schema,
        f"{entity.name}Update": update_schema,
        f"{entity.name}Response": response_schema,
    }


def _ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/schemas/{name}"}


def _json_content(schema: dict[str, Any]) -> dict[str, Any]:
    return {"application/json": {"schema": schema}}


def _apply_endpoint_security(op_obj: dict[str, Any], spec: AppSpec, ep: Endpoint) -> None:
    if spec.auth.enabled and ep.auth_required:
        op_obj["security"] = [{"BearerAuth": []}]
        op_obj["responses"]["401"] = {
            "description": "Missing or invalid authentication token",
            "content": _json_content(_ref("ErrorResponse")),
        }
        if ep.roles:
            op_obj["x-required-roles"] = list(ep.roles)
            op_obj["responses"]["403"] = {
                "description": f"Requires one of roles: {', '.join(ep.roles)}",
                "content": _json_content(_ref("ErrorResponse")),
            }


def _id_param(is_sql: bool, name: str = "id") -> dict[str, Any]:
    schema: dict[str, Any] = {"type": "string"}
    if is_sql:
        schema["format"] = "uuid"
    return {
        "name": name,
        "in": "path",
        "required": True,
        "schema": schema,
        "description": "Record UUID" if is_sql else "Record ObjectId",
    }


def build_openapi_spec(spec: AppSpec) -> dict[str, Any]:
    """Build a complete OpenAPI 3.1.0 dictionary from ``spec``."""
    is_sql = spec.database.engine.value == "postgresql"
    route_meta = build_route_meta(spec)

    tags: list[dict[str, str]] = [
        {"name": "system", "description": "Service health and metadata"},
    ]
    if spec.auth.enabled:
        tags.append({"name": "auth", "description": "Authentication and role management"})
    for entity in spec.entities:
        tag: dict[str, str] = {"name": entity.name}
        if entity.description:
            tag["description"] = entity.description
        tags.append(tag)

    schemas: dict[str, Any] = {
        "ErrorResponse": {
            "type": "object",
            "properties": {
                "error": {"type": "string"},
                "detail": {"type": "string"},
            },
        },
        "DeleteResponse": {
            "type": "object",
            "required": ["ok"],
            "properties": {"ok": {"type": "boolean"}},
        },
        "AggregateResponse": {
            "type": "object",
            "required": ["collection", "count"],
            "properties": {
                "collection": {"type": "string"},
                "count": {"type": "integer"},
            },
        },
    }

    if spec.auth.enabled:
        user_id_key = "id" if is_sql else "_id"
        user_props: dict[str, Any] = {
            user_id_key: {"type": "string"},
            "username": {"type": "string"},
        }
        user_req = [user_id_key, "username"]
        if spec.auth.roles:
            user_props["role"] = {"type": "string", "enum": list(spec.auth.roles)}
            user_req.append("role")
        user_props["created_at"] = {"type": ["string", "null"], "format": "date-time"}

        schemas["UserRegister"] = {
            "type": "object",
            "required": ["username", "password"],
            "properties": {
                "username": {"type": "string", "minLength": 3, "maxLength": 50},
                "password": {"type": "string", "minLength": 8, "maxLength": 128},
            },
        }
        schemas["UserResponse"] = {
            "type": "object",
            "required": user_req,
            "properties": user_props,
        }
        schemas["TokenResponse"] = {
            "type": "object",
            "required": ["access_token", "token_type"],
            "properties": {
                "access_token": {"type": "string"},
                "token_type": {"type": "string", "default": "bearer"},
            },
        }
        if spec.auth.roles and "admin" in spec.auth.roles:
            schemas["RoleUpdate"] = {
                "type": "object",
                "required": ["role"],
                "properties": {
                    "role": {"type": "string", "enum": list(spec.auth.roles)},
                },
            }

    for entity in spec.entities:
        schemas.update(_entity_schemas(entity, is_sql=is_sql))

    paths: dict[str, dict[str, Any]] = {
        "/health": {
            "get": {
                "tags": ["system"],
                "operationId": "health_check",
                "summary": "Health and database connectivity check",
                "responses": {
                    "200": {
                        "description": "Service health status",
                        "content": _json_content({
                            "type": "object",
                            "required": ["status", "app", "database"],
                            "properties": {
                                "status": {"type": "string"},
                                "app": {"type": "string"},
                                "database": {
                                    "type": "string",
                                    "enum": ["connected", "unavailable"],
                                },
                            },
                        }),
                    }
                },
            }
        }
    }

    if spec.auth.enabled:
        paths["/api/auth/register"] = {
            "post": {
                "tags": ["auth"],
                "operationId": "auth_register",
                "summary": "Register a new user account",
                "requestBody": {
                    "required": True,
                    "content": _json_content(_ref("UserRegister")),
                },
                "responses": {
                    "201": {
                        "description": "Registered user",
                        "content": _json_content(_ref("UserResponse")),
                    },
                    "400": {
                        "description": "Invalid registration payload",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                    "409": {
                        "description": "Username already taken",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
        }
        paths["/api/auth/login"] = {
            "post": {
                "tags": ["auth"],
                "operationId": "auth_login",
                "summary": "Authenticate and obtain a JWT access token",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {"schema": _ref("UserRegister")},
                        "application/x-www-form-urlencoded": {
                            "schema": _ref("UserRegister"),
                        },
                    },
                },
                "responses": {
                    "200": {
                        "description": "JWT access token",
                        "content": _json_content(_ref("TokenResponse")),
                    },
                    "401": {
                        "description": "Invalid credentials",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
        }
        paths["/api/auth/me"] = {
            "get": {
                "tags": ["auth"],
                "operationId": "auth_me",
                "summary": "Return the currently authenticated user",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {
                        "description": "Current user profile",
                        "content": _json_content(_ref("UserResponse")),
                    },
                    "401": {
                        "description": "Unauthorized",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
        }
        if spec.auth.roles and "admin" in spec.auth.roles:
            paths["/api/auth/users/{id}/role"] = {
                "patch": {
                    "tags": ["auth"],
                    "operationId": "auth_update_user_role",
                    "summary": "Update a user's role (admin only)",
                    "security": [{"BearerAuth": []}],
                    "x-required-roles": ["admin"],
                    "parameters": [_id_param(is_sql)],
                    "requestBody": {
                        "required": True,
                        "content": _json_content(_ref("RoleUpdate")),
                    },
                    "responses": {
                        "200": {
                            "description": "Updated user",
                            "content": _json_content(_ref("UserResponse")),
                        },
                        "400": {
                            "description": "Invalid role or user ID",
                            "content": _json_content(_ref("ErrorResponse")),
                        },
                        "401": {
                            "description": "Unauthorized",
                            "content": _json_content(_ref("ErrorResponse")),
                        },
                        "403": {
                            "description": "Admin role required",
                            "content": _json_content(_ref("ErrorResponse")),
                        },
                        "404": {
                            "description": "User not found",
                            "content": _json_content(_ref("ErrorResponse")),
                        },
                    },
                }
            }

    for entity in spec.entities:
        fmeta = route_meta[entity.name]
        slug_fn = entity.collection.replace("-", "_")
        coll_path = f"/api/{entity.collection}"
        item_path = f"/api/{entity.collection}/{{id}}"

        entity_eps = [e for e in spec.endpoints if e.entity == entity.name]
        by_op: dict[str, Endpoint] = {}
        for ep in entity_eps:
            by_op.setdefault(ep.operation.value, ep)

        if "list" in by_op:
            ep = by_op["list"]
            params: list[dict[str, Any]] = [
                {
                    "name": "skip",
                    "in": "query",
                    "schema": {"type": "integer", "minimum": 0, "default": 0},
                },
                {
                    "name": "limit",
                    "in": "query",
                    "schema": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
                },
                {
                    "name": "sort_by",
                    "in": "query",
                    "description": "Field to sort by",
                    "schema": (
                        {"type": "string", "enum": list(fmeta["sort_names"])}
                        if fmeta["sort_names"]
                        else {"type": "string"}
                    ),
                },
                {
                    "name": "sort_dir",
                    "in": "query",
                    "schema": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
                },
            ]
            if fmeta["search_fields"]:
                params.append({
                    "name": "q",
                    "in": "query",
                    "description": "Case-insensitive text search",
                    "schema": {"type": "string"},
                })
            for ff in fmeta["filter_fields"]:
                params.append({
                    "name": ff.name,
                    "in": "query",
                    "description": ff.description or f"Filter by {ff.name}",
                    "schema": _field_schema(ff, is_sql=is_sql),
                })

            list_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"list_{slug_fn}",
                "summary": ep.description or f"List {entity.collection}",
                "parameters": params,
                "responses": {
                    "200": {
                        "description": f"List of {entity.collection}",
                        "content": _json_content({
                            "type": "array",
                            "items": _ref(f"{entity.name}Response"),
                        }),
                    }
                },
            }
            _apply_endpoint_security(list_op, spec, ep)
            paths.setdefault(coll_path, {})["get"] = list_op

        if "search" in by_op:
            ep = by_op["search"]
            search_path = f"/api{ep.path}"
            search_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"search_{slug_fn}",
                "summary": ep.description or f"Search {entity.collection}",
                "parameters": [
                    {
                        "name": "q",
                        "in": "query",
                        "required": True,
                        "description": "Case-insensitive text search",
                        "schema": {"type": "string", "minLength": 1},
                    },
                    {
                        "name": "skip",
                        "in": "query",
                        "schema": {"type": "integer", "minimum": 0, "default": 0},
                    },
                    {
                        "name": "limit",
                        "in": "query",
                        "schema": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
                    },
                ],
                "responses": {
                    "200": {
                        "description": f"Matching {entity.collection}",
                        "content": _json_content({
                            "type": "array",
                            "items": _ref(f"{entity.name}Response"),
                        }),
                    }
                },
            }
            _apply_endpoint_security(search_op, spec, ep)
            paths.setdefault(search_path, {})["get"] = search_op

        if "aggregate" in by_op:
            ep = by_op["aggregate"]
            agg_path = f"/api{ep.path}"
            agg_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"aggregate_{slug_fn}",
                "summary": ep.description or f"Count {entity.collection}",
                "responses": {
                    "200": {
                        "description": f"Aggregation summary for {entity.collection}",
                        "content": _json_content(_ref("AggregateResponse")),
                    }
                },
            }
            _apply_endpoint_security(agg_op, spec, ep)
            paths.setdefault(agg_path, {})["get"] = agg_op

        if "create" in by_op:
            ep = by_op["create"]
            create_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"create_{slug_fn}",
                "summary": ep.description or f"Create {entity.name}",
                "requestBody": {
                    "required": True,
                    "content": _json_content(_ref(f"{entity.name}Create")),
                },
                "responses": {
                    "201": {
                        "description": f"Created {entity.name}",
                        "content": _json_content(_ref(f"{entity.name}Response")),
                    },
                    "400": {
                        "description": "Validation error",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
            _apply_endpoint_security(create_op, spec, ep)
            paths.setdefault(coll_path, {})["post"] = create_op

        if "get" in by_op:
            ep = by_op["get"]
            get_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"get_{slug_fn}_by_id",
                "summary": ep.description or f"Get {entity.name} by ID",
                "parameters": [_id_param(is_sql)],
                "responses": {
                    "200": {
                        "description": f"{entity.name} record",
                        "content": _json_content(_ref(f"{entity.name}Response")),
                    },
                    "400": {
                        "description": "Invalid ID format",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                    "404": {
                        "description": f"{entity.name} not found",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
            _apply_endpoint_security(get_op, spec, ep)
            paths.setdefault(item_path, {})["get"] = get_op

        if "update" in by_op:
            ep = by_op["update"]
            put_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"replace_{slug_fn}",
                "summary": ep.description or f"Replace {entity.name}",
                "parameters": [_id_param(is_sql)],
                "requestBody": {
                    "required": True,
                    "content": _json_content(_ref(f"{entity.name}Create")),
                },
                "responses": {
                    "200": {
                        "description": f"Updated {entity.name}",
                        "content": _json_content(_ref(f"{entity.name}Response")),
                    },
                    "400": {
                        "description": "Invalid ID or payload",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                    "404": {
                        "description": f"{entity.name} not found",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
            patch_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"update_{slug_fn}",
                "summary": f"Partially update {entity.name}",
                "parameters": [_id_param(is_sql)],
                "requestBody": {
                    "required": True,
                    "content": _json_content(_ref(f"{entity.name}Update")),
                },
                "responses": {
                    "200": {
                        "description": f"Updated {entity.name}",
                        "content": _json_content(_ref(f"{entity.name}Response")),
                    },
                    "400": {
                        "description": "Invalid ID or payload",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                    "404": {
                        "description": f"{entity.name} not found",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
            _apply_endpoint_security(put_op, spec, ep)
            _apply_endpoint_security(patch_op, spec, ep)
            paths.setdefault(item_path, {})["put"] = put_op
            paths.setdefault(item_path, {})["patch"] = patch_op

        if "delete" in by_op:
            ep = by_op["delete"]
            del_op: dict[str, Any] = {
                "tags": [entity.name],
                "operationId": f"delete_{slug_fn}",
                "summary": ep.description or f"Delete {entity.name}",
                "parameters": [_id_param(is_sql)],
                "responses": {
                    "200": {
                        "description": f"Deleted {entity.name}",
                        "content": _json_content(_ref("DeleteResponse")),
                    },
                    "400": {
                        "description": "Invalid ID format",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                    "404": {
                        "description": f"{entity.name} not found",
                        "content": _json_content(_ref("ErrorResponse")),
                    },
                },
            }
            _apply_endpoint_security(del_op, spec, ep)
            paths.setdefault(item_path, {})["delete"] = del_op

    components: dict[str, Any] = {"schemas": schemas}
    if spec.auth.enabled:
        components["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": spec.app_name,
            "description": spec.description,
            "version": "0.1.0",
            "x-appspec-schema-version": spec.schema_version,
            "x-database-engine": spec.database.engine.value,
        },
        "servers": [
            {"url": "http://localhost:8000", "description": "Local development server"}
        ],
        "tags": tags,
        "paths": paths,
        "components": components,
    }


def render_openapi_json(spec: AppSpec) -> str:
    """Render deterministic, formatted OpenAPI 3.1.0 JSON."""
    return json.dumps(build_openapi_spec(spec), indent=2) + "\n"

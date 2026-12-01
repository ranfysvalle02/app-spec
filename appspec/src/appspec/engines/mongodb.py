"""MongoDB engine adapter."""

from __future__ import annotations

from typing import TYPE_CHECKING

from appspec.engines.base import DatabaseAdapter
from appspec.models import DatabaseEngine, FieldType, IndexType

if TYPE_CHECKING:
    from appspec.models import AppSpec, DataField

_MONGO_BSON_MAP: dict[FieldType, str] = {
    FieldType.STRING: "string",
    FieldType.INTEGER: "int",
    FieldType.FLOAT: "double",
    FieldType.BOOLEAN: "bool",
    FieldType.DATETIME: "date",
    FieldType.ENUM: "string",
    FieldType.REFERENCE: "objectId",
    FieldType.TEXT: "string",
    FieldType.EMAIL: "string",
    FieldType.ARRAY: "array",
    FieldType.OBJECT: "object",
    FieldType.GEO_POINT: "object",
    FieldType.VECTOR: "array",
}

_MONGO_PYTHON_MAP: dict[FieldType, str] = {
    FieldType.STRING: "str",
    FieldType.INTEGER: "int",
    FieldType.FLOAT: "float",
    FieldType.BOOLEAN: "bool",
    FieldType.DATETIME: "datetime",
    FieldType.ENUM: "str",
    FieldType.REFERENCE: "str",
    FieldType.TEXT: "str",
    FieldType.EMAIL: "str",
    FieldType.ARRAY: "list",
    FieldType.OBJECT: "dict",
    FieldType.GEO_POINT: "dict",
    FieldType.VECTOR: "list[float]",
}


class MongoDBAdapter(DatabaseAdapter):
    engine = DatabaseEngine.MONGODB

    def field_to_column_type(self, field: DataField) -> str:
        return _MONGO_BSON_MAP.get(field.type, "string")

    def field_to_python_type(self, field: DataField) -> str:
        return _MONGO_PYTHON_MAP.get(field.type, "str")

    def id_column_type(self) -> str:
        return "objectId"

    def id_python_type(self) -> str:
        return "str"

    def id_import(self) -> str:
        return "from bson import ObjectId"

    def supports_embedded(self) -> bool:
        return True

    def supports_time_series(self) -> bool:
        return True

    def supported_index_types(self) -> set[IndexType]:
        return {
            IndexType.REGULAR, IndexType.TEXT, IndexType.GEO,
            IndexType.VECTOR, IndexType.UNIQUE,
        }

    def connection_env_vars(self, spec: AppSpec) -> dict[str, str]:
        db_name = spec.slug.replace("-", "_")
        return {
            "MONGODB_URI": "mongodb://localhost:27017",
            "MONGODB_DB": db_name,
        }

    def docker_service_name(self) -> str:
        return "mongodb"

    def docker_image(self) -> str:
        return "mongo:8"

    def docker_port(self) -> int:
        return 27017

    def docker_healthcheck(self) -> list[str]:
        return ["CMD", "mongosh", "--eval", "db.runCommand('ping').ok", "--quiet"]

    def docker_env(self, spec: AppSpec) -> dict[str, str]:
        return {"MONGO_INITDB_DATABASE": spec.slug.replace("-", "_")}

    def docker_volumes(self, spec: AppSpec) -> dict[str, str]:
        return {"mongodb_data": "/data/db"}

    def python_requirements(self) -> list[str]:
        return [
            "pymongo>=4.16",
        ]

    def health_check_python(self) -> str:
        return (
            "db = get_db()\n"
            "        await db.command(\"ping\")\n"
            "        db_status = \"connected\""
        )


def _field_type_value(field: DataField) -> str:
    """Return a field's type as a plain string, tolerant of enums or raw strings."""
    ft = field.type
    return ft.value if hasattr(ft, "value") else str(ft)


def _index_rationale(keys: dict, idx_type: str, unique: bool, sparse: bool, ttl) -> str:
    """Human-readable explanation for why an index exists (used by the studio panel)."""
    key_str = ", ".join(
        f"{k} {'↑' if v == 1 else '↓' if v == -1 else v}" for k, v in keys.items()
    )
    parts: list[str] = []
    if unique:
        parts.append("enforces uniqueness")
    if idx_type == "text":
        parts.append("enables full-text search")
    elif idx_type == "2dsphere":
        parts.append("enables geospatial queries")
    elif idx_type == "vectorSearch":
        parts.append("enables vector similarity search")
    else:
        parts.append(f"optimizes queries on ({key_str})")
    if sparse:
        parts.append("sparse")
    if ttl:
        parts.append(f"TTL {ttl}s")
    return "; ".join(parts).capitalize()


def extract_mongodb_insights(spec: AppSpec) -> dict:
    """Derive collections, indexes, schema validation, and design rationale from a spec.

    This is the single source of truth for MongoDB design insight (previously
    duplicated in the studio); the studio UI and any other consumer import it
    from here so the logic stays aligned with the ``mongodb-artifacts`` target.
    """
    entities = getattr(spec, "entities", []) or []
    collections: list[dict] = []

    for entity in entities:
        fields = getattr(entity, "fields", []) or []
        coll_name = getattr(entity, "collection", None) or entity.name.lower()

        type_counts: dict[str, int] = {}
        for f in fields:
            ft = _field_type_value(f)
            type_counts[ft] = type_counts.get(ft, 0) + 1

        refs = [
            {"field": f.name, "target": f.reference}
            for f in fields
            if _field_type_value(f) == "reference"
        ]

        embeds = [
            {"name": e.name, "field_count": len(getattr(e, "fields", []) or [])}
            for e in (getattr(entity, "embedded_entities", []) or [])
        ]

        explicit_indexes = []
        for idx in (getattr(entity, "indexes", []) or []):
            keys = getattr(idx, "keys", {}) or {}
            idx_type = idx.type.value if hasattr(idx.type, "value") else str(idx.type)
            name = idx.name if idx.name else f"{coll_name}_{'_'.join(keys)}"
            ttl = getattr(idx, "expire_after_seconds", None)
            explicit_indexes.append({
                "name": name, "keys": keys, "type": idx_type,
                "unique": idx.unique, "sparse": idx.sparse, "ttl": ttl,
                "rationale": _index_rationale(keys, idx_type, idx.unique, idx.sparse, ttl),
                "source": "explicit",
            })

        implicit_indexes = []
        filterable, sortable = [], []
        for f in fields:
            ft = _field_type_value(f)
            if f.is_unique:
                implicit_indexes.append({
                    "name": f"{coll_name}_{f.name}_unique",
                    "keys": {f.name: 1}, "type": "unique", "unique": True,
                    "sparse": not f.required, "ttl": None,
                    "rationale": f"Enforces uniqueness on {f.name}",
                    "source": "field:is_unique",
                })
            if ft == "reference":
                implicit_indexes.append({
                    "name": f"{coll_name}_{f.name}_ref",
                    "keys": {f.name: 1}, "type": "regular", "unique": False,
                    "sparse": False, "ttl": None,
                    "rationale": f"Accelerates $lookup joins on {f.name} → {f.reference}",
                    "source": "field:reference",
                })
            if ft == "geo_point":
                implicit_indexes.append({
                    "name": f"{coll_name}_{f.name}_geo",
                    "keys": {f.name: "2dsphere"}, "type": "2dsphere", "unique": False,
                    "sparse": False, "ttl": None,
                    "rationale": f"Enables geospatial queries on {f.name}",
                    "source": "field:geo_point",
                })
            if ft == "text":
                implicit_indexes.append({
                    "name": f"{coll_name}_{f.name}_text",
                    "keys": {f.name: "text"}, "type": "text", "unique": False,
                    "sparse": False, "ttl": None,
                    "rationale": f"Enables full-text search on {f.name}",
                    "source": "field:text",
                })
            if f.is_filterable:
                filterable.append(f.name)
            if f.is_sortable:
                sortable.append(f.name)

        esr_index = None
        if filterable or sortable:
            esr_keys: dict[str, int] = {}
            esr_parts = []
            for fn in filterable:
                esr_keys[fn] = 1
                esr_parts.append({"field": fn, "role": "E"})
            for fn in sortable:
                esr_keys[fn] = -1
                esr_parts.append({"field": fn, "role": "S"})
            eq_str = ", ".join(filterable) if filterable else "none"
            sort_str = ", ".join(sortable) if sortable else "none"
            esr_index = {
                "name": f"{coll_name}_esr_compound",
                "keys": esr_keys, "type": "compound (ESR)",
                "unique": False, "sparse": False, "ttl": None,
                "parts": esr_parts,
                "rationale": f"ESR pattern — equality({eq_str}) → sort({sort_str})",
                "source": "esr",
            }

        required_fields = [f.name for f in fields if f.required]
        validation_rules = []
        for f in fields:
            bson = _MONGO_BSON_MAP.get(f.type, "string")
            rule: dict = {"field": f.name, "bsonType": bson}
            if _field_type_value(f) == "enum" and f.enum_values:
                rule["enum"] = f.enum_values
            if f.max_length:
                rule["maxLength"] = f.max_length
            if f.pattern:
                rule["pattern"] = f.pattern
            if f.min_value is not None:
                rule["minimum"] = f.min_value
            if f.max_value is not None:
                rule["maximum"] = f.max_value
            validation_rules.append(rule)

        collections.append({
            "name": entity.name,
            "collection": coll_name,
            "description": getattr(entity, "description", "") or "",
            "field_count": len(fields),
            "type_counts": type_counts,
            "references": refs,
            "embeds": embeds,
            "is_time_series": getattr(entity, "is_time_series", False),
            "time_field": getattr(entity, "time_field", ""),
            "explicit_indexes": explicit_indexes,
            "implicit_indexes": implicit_indexes,
            "esr_index": esr_index,
            "required_fields": required_fields,
            "validation_rules": validation_rules,
        })

    rationale: list[dict] = []
    for c in collections:
        for emb in c["embeds"]:
            rationale.append({
                "icon": "embed",
                "text": f'Embedded <b>{emb["name"]}</b> inside <b>{c["name"]}</b> — '
                        f'co-located reads, no extra $lookup',
            })
        for ref in c["references"]:
            rationale.append({
                "icon": "ref",
                "text": f'<b>{c["name"]}</b> references <b>{ref["target"]}</b> via '
                        f'<code>{ref["field"]}</code> — independent lifecycle, indexed for $lookup',
            })
        if c["esr_index"]:
            rationale.append({
                "icon": "index",
                "text": f'ESR compound index on <b>{c["collection"]}</b> — '
                        f'{c["esr_index"]["rationale"]}',
            })
        if c["is_time_series"]:
            rationale.append({
                "icon": "ts",
                "text": f'<b>{c["collection"]}</b> uses a time-series collection '
                        f'(timeField: <code>{c["time_field"]}</code>) for optimized temporal queries',
            })

    auth = getattr(spec, "auth", None)
    if auth and getattr(auth, "enabled", False):
        roles = getattr(auth, "roles", [])
        strategy = getattr(auth, "strategy", "jwt")
        strategy_str = strategy.value if hasattr(strategy, "value") else str(strategy)
        rationale.append({
            "icon": "auth",
            "text": f'{strategy_str.upper()} auth with RBAC roles: '
                    f'<b>{", ".join(roles) if roles else "default"}</b>',
        })

    total_indexes = sum(
        len(c["explicit_indexes"]) + len(c["implicit_indexes"]) + (1 if c["esr_index"] else 0)
        for c in collections
    )
    rationale.append({
        "icon": "schema",
        "text": f'$jsonSchema validation enforces required fields and bsonType constraints '
                f'across {len(collections)} collection{"s" if len(collections) != 1 else ""}',
    })

    return {
        "collections": collections,
        "rationale": rationale,
        "total_indexes": total_indexes,
    }

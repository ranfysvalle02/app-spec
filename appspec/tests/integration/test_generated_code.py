"""Compile/lint/smoke verification for generated code.

Generates full projects across a matrix of engines, auth modes, and CRUD
operation combinations, then asserts the output is *correct*:

* Every generated ``.py`` file parses with :func:`ast.parse`.
* ``ruff check --select F,E9`` (the correctness subset: undefined names,
  unused imports, syntax errors) passes across the whole project.
* Generated FastAPI smoke tests (``tests/test_api.py``) import and pass.
* Generated JSON artifacts (``package.json``, ``validation.json``,
  ``tsconfig.json``, ``openapi.json``) are valid JSON.

TypeScript type-checking (``tsc --noEmit``) and ``vitest`` run in the CI
``node`` job and locally via ``APPSPEC_RUN_TSC=1``.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from appspec.generation.composer import compose_full_project
from appspec.generation.registry import generate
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
)

# ── Spec factory ──────────────────────────────────────────────────────────────

_OP_ROUTES = {
    CrudOperation.LIST: (HttpMethod.GET, "/{c}"),
    CrudOperation.GET: (HttpMethod.GET, "/{c}/{{id}}"),
    CrudOperation.CREATE: (HttpMethod.POST, "/{c}"),
    CrudOperation.UPDATE: (HttpMethod.PUT, "/{c}/{{id}}"),
    CrudOperation.DELETE: (HttpMethod.DELETE, "/{c}/{{id}}"),
    CrudOperation.SEARCH: (HttpMethod.GET, "/{c}/search"),
    CrudOperation.AGGREGATE: (HttpMethod.GET, "/{c}/aggregate"),
}


def _endpoints(entity: EntitySpec, ops, *, filters=None, sorts=None, roles=None):
    out = []
    for op in ops:
        method, path_tmpl = _OP_ROUTES[op]
        path = path_tmpl.format(c=entity.collection)
        kwargs = {}
        if op == CrudOperation.LIST:
            if filters:
                kwargs["filters"] = filters
            if sorts:
                kwargs["sort_fields"] = sorts
        if roles and op in (CrudOperation.CREATE, CrudOperation.UPDATE, CrudOperation.DELETE):
            kwargs["roles"] = roles
            kwargs["auth_required"] = True
        out.append(Endpoint(method=method, path=path, entity=entity.name,
                            operation=op, **kwargs))
    return out


def _rich_fields() -> list[DataField]:
    return [
        DataField(name="name", type=FieldType.STRING, required=True, max_length=80, is_filterable=True),
        DataField(name="email", type=FieldType.EMAIL, is_unique=True),
        DataField(name="status", type=FieldType.ENUM, enum_values=["active", "closed"], is_filterable=True),
        DataField(name="count", type=FieldType.INTEGER, min_value=0, is_sortable=True),
        DataField(name="rating", type=FieldType.FLOAT, min_value=0, max_value=5),
        DataField(name="active", type=FieldType.BOOLEAN),
        DataField(name="created", type=FieldType.DATETIME, is_sortable=True),
        # Explicitly named managed fields must not collide with the framework's
        # own created_at/updated_at handling (e.g. duplicate projection keys).
        DataField(name="created_at", type=FieldType.DATETIME, is_sortable=True),
        DataField(name="updated_at", type=FieldType.DATETIME),
        DataField(name="tags", type=FieldType.ARRAY),
        DataField(name="meta", type=FieldType.OBJECT),
        DataField(name="location", type=FieldType.GEO_POINT),
    ]


def _build_spec(engine: DatabaseEngine, *, auth: bool, ops, roles=None, rich=True) -> AppSpec:
    owner = EntitySpec(
        name="Owner", collection="owners", description="An owner",
        fields=[DataField(name="name", type=FieldType.STRING, required=True, is_filterable=True)],
    )
    item_fields = _rich_fields() if rich else [
        DataField(name="name", type=FieldType.STRING, required=True),
    ]
    item_fields.append(
        DataField(name="owner_id", type=FieldType.REFERENCE, reference="owners",
                  required=True, is_filterable=True)
    )
    item = EntitySpec(name="Item", collection="items", description="An item", fields=item_fields)

    endpoints = (
        _endpoints(owner, [CrudOperation.LIST, CrudOperation.GET, CrudOperation.CREATE],
                   filters=["name"], roles=roles)
        + _endpoints(item, ops, filters=["status", "owner_id"], sorts=["count", "created"], roles=roles)
    )

    if auth:
        auth_roles = roles or ["admin", "user"]
        auth_spec = AuthSpec(enabled=True, strategy="jwt", roles=auth_roles,
                             default_role=auth_roles[0])
    else:
        auth_spec = AuthSpec(enabled=False, strategy="jwt")

    return AppSpec(
        app_name="Matrix App", slug="matrix-app", description="Matrix test app",
        database=DatabaseConfig(engine=engine),
        auth=auth_spec,
        entities=[owner, item],
        endpoints=endpoints,
    )


_ALL_OPS = [
    CrudOperation.LIST, CrudOperation.GET, CrudOperation.CREATE,
    CrudOperation.UPDATE, CrudOperation.DELETE, CrudOperation.SEARCH,
    CrudOperation.AGGREGATE,
]
_MIN_OPS = [CrudOperation.LIST, CrudOperation.GET, CrudOperation.CREATE]


def _cases() -> dict[str, AppSpec]:
    return {
        "mongo_full_auth": _build_spec(DatabaseEngine.MONGODB, auth=True, ops=_ALL_OPS, roles=["admin", "user"]),
        "mongo_min_noauth": _build_spec(DatabaseEngine.MONGODB, auth=False, ops=_MIN_OPS, rich=False),
        "sql_full_auth": _build_spec(DatabaseEngine.POSTGRESQL, auth=True, ops=_ALL_OPS, roles=["admin", "user"]),
        "sql_min_noauth": _build_spec(DatabaseEngine.POSTGRESQL, auth=False, ops=_MIN_OPS, rich=False),
    }


CASES = _cases()

# ── Tooling detection ──────────────────────────────────────────────────────────


def _ruff_cmd() -> list[str] | None:
    if shutil.which("ruff"):
        return ["ruff"]
    try:
        subprocess.run([sys.executable, "-m", "ruff", "--version"],
                       capture_output=True, check=True)
        return [sys.executable, "-m", "ruff"]
    except (OSError, subprocess.SubprocessError):
        return None


def _has_mods(*names: str) -> bool:
    for mod in names:
        try:
            __import__(mod)
        except ImportError:
            return False
    return True


_RUFF = _ruff_cmd()
_HAS_FASTAPI_BASE = _has_mods("fastapi", "httpx", "dotenv")
_HAS_AUTH_DEPS = _has_mods("jwt", "bcrypt") and (
    _has_mods("python_multipart") or _has_mods("multipart")
)
_HAS_MONGO_DEPS = _has_mods("pymongo", "bson")
_HAS_SQL_DEPS = _has_mods("sqlalchemy", "asyncpg", "greenlet")


def _write_project(files: dict[str, str], root: Path) -> None:
    for path, content in files.items():
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


# ── Python generation ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", list(CASES))
def test_generated_python_parses(name):
    files = compose_full_project(CASES[name], "python-fastapi")
    py_files = {k: v for k, v in files.items() if k.endswith(".py")}
    assert py_files, f"{name}: no python files generated"
    for path, content in py_files.items():
        try:
            ast.parse(content)
        except SyntaxError as exc:  # pragma: no cover - failure path
            pytest.fail(f"{name}:{path} failed to parse: {exc}")


@pytest.mark.skipif(_RUFF is None, reason="ruff not available")
@pytest.mark.parametrize("name", list(CASES))
def test_generated_python_lints_clean(name, tmp_path):
    files = compose_full_project(CASES[name], "python-fastapi")
    _write_project(files, tmp_path)
    # F = pyflakes (undefined/unused), E9 = syntax errors. Style (E501 etc.)
    # is intentionally excluded — generated code targets correctness.
    assert _RUFF is not None
    result = subprocess.run(
        [*_RUFF, "check", "--select", "F,E9", "--no-cache", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, (
        f"{name}: ruff reported correctness issues:\n{result.stdout}\n{result.stderr}"
    )


@pytest.mark.parametrize("name", list(CASES))
def test_generated_python_smoke_suite(name, tmp_path):
    spec = CASES[name]
    if not _HAS_FASTAPI_BASE:
        pytest.skip("fastapi/httpx/dotenv not installed")
    if spec.auth.enabled and not _HAS_AUTH_DEPS:
        pytest.skip("PyJWT/bcrypt not installed")
    if spec.database.engine == DatabaseEngine.MONGODB and not _HAS_MONGO_DEPS:
        pytest.skip("pymongo not installed")
    if spec.database.engine == DatabaseEngine.POSTGRESQL and not _HAS_SQL_DEPS:
        pytest.skip("sqlalchemy/asyncpg not installed")

    files = compose_full_project(spec, "python-fastapi")
    _write_project(files, tmp_path)
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_api.py"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"{name}: generated FastAPI smoke tests failed:\n{result.stdout}\n{result.stderr}"
    )


# ── JSON artifact validity ──────────────────────────────────────────────────────


@pytest.mark.parametrize("name", list(CASES))
def test_generated_json_artifacts_valid(name):
    spec = CASES[name]
    files = compose_full_project(spec, "typescript-express")
    assert "openapi.json" in files
    for path, content in files.items():
        if path.endswith(".json"):
            try:
                json.loads(content)
            except json.JSONDecodeError as exc:  # pragma: no cover
                pytest.fail(f"{name}:{path} is invalid JSON: {exc}")

    if spec.database.engine == DatabaseEngine.MONGODB:
        mongo = generate(spec, "mongodb-artifacts")
        json.loads(mongo["validation.json"])


@pytest.mark.parametrize("engine", [DatabaseEngine.MONGODB, DatabaseEngine.POSTGRESQL])
def test_generated_special_chars_and_enum_literals(engine):
    spec = _build_spec(engine, auth=False, ops=_ALL_OPS, rich=True)
    spec.app_name = 'Quote "App" & Co'
    spec.description = 'Line 1 "quoted"\nLine 2'
    spec.entities[1].fields[0].description = 'Field with "quotes" and\nnewline'

    py_files = compose_full_project(spec, "python-fastapi")
    for path, content in py_files.items():
        if path.endswith(".py"):
            ast.parse(content)
        elif path.endswith(".json"):
            json.loads(content)

    assert 'Literal["active", "closed"]' in py_files["models.py"]

    ts_files = compose_full_project(spec, "typescript-express")
    pkg = json.loads(ts_files["package.json"])
    assert pkg["description"] == 'Line 1 "quoted"\nLine 2'


# ── TypeScript (opt-in / CI) ────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def _ts_deps_cache(tmp_path_factory) -> dict[str, Path]:
    """Cache installed ``node_modules`` per unique ``package.json``."""
    return {}


def _ensure_node_modules(pkg_json: str, cache: dict[str, Path], tmp_path_factory) -> Path:
    digest = hashlib.sha256(pkg_json.encode()).hexdigest()[:12]
    if digest in cache:
        return cache[digest]

    deps_dir = tmp_path_factory.mktemp(f"ts_deps_{digest}")
    (deps_dir / "package.json").write_text(pkg_json, encoding="utf-8")
    cmd = ["npm", "install", "--prefer-offline", "--no-audit", "--no-fund", "--silent"]
    last_res = None
    for _ in range(2):
        last_res = subprocess.run(cmd, cwd=deps_dir, capture_output=True, text=True)
        if last_res.returncode == 0:
            break
    assert last_res is not None and last_res.returncode == 0, (
        f"npm install failed:\n{last_res.stdout if last_res else ''}\n"
        f"{last_res.stderr if last_res else ''}"
    )
    nm = deps_dir / "node_modules"
    cache[digest] = nm
    return nm


@pytest.mark.skipif(
    os.environ.get("APPSPEC_RUN_TSC") != "1",
    reason="set APPSPEC_RUN_TSC=1 (needs node+typescript) to type-check generated TS",
)
@pytest.mark.parametrize("name", list(CASES))
def test_generated_typescript_typechecks(name, tmp_path, _ts_deps_cache, tmp_path_factory):
    files = compose_full_project(CASES[name], "typescript-express")
    _write_project(files, tmp_path)
    nm = _ensure_node_modules(files["package.json"], _ts_deps_cache, tmp_path_factory)
    (tmp_path / "node_modules").symlink_to(nm, target_is_directory=True)

    tsc = subprocess.run(
        ["npx", "tsc", "--noEmit"], cwd=tmp_path, capture_output=True, text=True,
    )
    assert tsc.returncode == 0, f"{name}: tsc failed:\n{tsc.stdout}\n{tsc.stderr}"

    vitest = subprocess.run(
        ["npx", "vitest", "run"], cwd=tmp_path, capture_output=True, text=True,
    )
    assert vitest.returncode == 0, (
        f"{name}: vitest failed:\n{vitest.stdout}\n{vitest.stderr}"
    )

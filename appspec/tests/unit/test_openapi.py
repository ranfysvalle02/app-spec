"""Unit tests for deterministic OpenAPI 3.1.0 specification generation."""

from __future__ import annotations

import json

from appspec.generation.openapi import build_openapi_spec, render_openapi_json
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


def _spec(*, engine: DatabaseEngine = DatabaseEngine.MONGODB, auth: bool = True) -> AppSpec:
    owner = EntitySpec(
        name="Owner",
        collection="owners",
        description="Pet owner",
        fields=[
            DataField(name="full_name", type=FieldType.STRING, max_length=100, is_filterable=True),
            DataField(name="email", type=FieldType.EMAIL, is_unique=True),
        ],
    )
    patient = EntitySpec(
        name="Patient",
        collection="patients",
        description="Animal patient",
        fields=[
            DataField(name="name", type=FieldType.STRING, pattern=r"^[A-Za-z ]+$"),
            DataField(
                name="species",
                type=FieldType.ENUM,
                enum_values=["dog", "cat", "bird"],
                is_filterable=True,
            ),
            DataField(name="age", type=FieldType.INTEGER, min_value=0, max_value=40, is_sortable=True),
            DataField(name="weight_kg", type=FieldType.FLOAT, min_value=0.1, required=False),
            DataField(name="vaccinated", type=FieldType.BOOLEAN, default=False),
            DataField(name="last_visit", type=FieldType.DATETIME, required=False, is_sortable=True),
            DataField(name="location", type=FieldType.GEO_POINT, required=False),
            DataField(name="embedding", type=FieldType.VECTOR, vector_dimensions=4, required=False),
            DataField(name="owner_id", type=FieldType.REFERENCE, reference="owners", is_filterable=True),
        ],
        relationships=["Owner"],
    )
    endpoints = [
        Endpoint(method=HttpMethod.GET, path="/patients", entity="Patient", operation=CrudOperation.LIST),
        Endpoint(method=HttpMethod.GET, path="/patients/search", entity="Patient", operation=CrudOperation.SEARCH),
        Endpoint(method=HttpMethod.GET, path="/patients/aggregate", entity="Patient", operation=CrudOperation.AGGREGATE),
        Endpoint(method=HttpMethod.GET, path="/patients/{id}", entity="Patient", operation=CrudOperation.GET),
        Endpoint(
            method=HttpMethod.POST,
            path="/patients",
            entity="Patient",
            operation=CrudOperation.CREATE,
            auth_required=auth,
            roles=["vet", "admin"] if auth else [],
        ),
        Endpoint(
            method=HttpMethod.PUT,
            path="/patients/{id}",
            entity="Patient",
            operation=CrudOperation.UPDATE,
            auth_required=auth,
        ),
        Endpoint(
            method=HttpMethod.DELETE,
            path="/patients/{id}",
            entity="Patient",
            operation=CrudOperation.DELETE,
            auth_required=auth,
            roles=["admin"] if auth else [],
        ),
    ]
    auth_spec = (
        AuthSpec(enabled=True, strategy="jwt", roles=["vet", "admin"], default_role="vet")
        if auth
        else AuthSpec(enabled=False)
    )
    return AppSpec(
        app_name="Pet Clinic",
        slug="pet-clinic",
        description="Veterinary management",
        database=DatabaseConfig(engine=engine),
        auth=auth_spec,
        entities=[owner, patient],
        endpoints=endpoints,
    )


def test_openapi_version_and_metadata():
    doc = build_openapi_spec(_spec())
    assert doc["openapi"] == "3.1.0"
    assert doc["info"]["title"] == "Pet Clinic"
    assert doc["info"]["x-database-engine"] == "mongodb"
    assert "/health" in doc["paths"]


def test_entity_schemas_and_constraints_mongodb():
    doc = build_openapi_spec(_spec(engine=DatabaseEngine.MONGODB))
    schemas = doc["components"]["schemas"]
    create = schemas["PatientCreate"]
    resp = schemas["PatientResponse"]

    assert "_id" in resp["properties"]
    assert "_id" in resp["required"]
    assert create["properties"]["species"]["enum"] == ["dog", "cat", "bird"]
    assert create["properties"]["age"]["minimum"] == 0
    assert create["properties"]["age"]["maximum"] == 40
    assert create["properties"]["name"]["pattern"] == r"^[A-Za-z ]+$"
    assert create["properties"]["weight_kg"]["type"] == ["number", "null"]
    assert create["properties"]["embedding"]["minItems"] == 4
    assert create["properties"]["owner_id"]["x-references"] == "owners"
    assert schemas["OwnerCreate"]["properties"]["email"]["format"] == "email"


def test_postgresql_uses_uuid_id_and_references():
    doc = build_openapi_spec(_spec(engine=DatabaseEngine.POSTGRESQL))
    schemas = doc["components"]["schemas"]
    resp = schemas["PatientResponse"]

    assert "id" in resp["properties"]
    assert resp["properties"]["id"]["format"] == "uuid"
    assert schemas["PatientCreate"]["properties"]["owner_id"]["format"] == "uuid"
    id_param = doc["paths"]["/api/patients/{id}"]["get"]["parameters"][0]
    assert id_param["schema"]["format"] == "uuid"


def test_crud_search_aggregate_and_query_params():
    doc = build_openapi_spec(_spec())
    paths = doc["paths"]

    assert set(paths["/api/patients"].keys()) == {"get", "post"}
    assert set(paths["/api/patients/{id}"].keys()) == {"get", "put", "patch", "delete"}
    assert "get" in paths["/api/patients/search"]
    assert "get" in paths["/api/patients/aggregate"]

    list_params = {p["name"]: p for p in paths["/api/patients"]["get"]["parameters"]}
    assert {"skip", "limit", "sort_by", "sort_dir", "q", "species", "owner_id"} <= set(list_params)
    assert list_params["sort_by"]["schema"]["enum"] == ["age", "last_visit"]


def test_auth_routes_and_rbac_security():
    doc = build_openapi_spec(_spec(auth=True))
    assert "BearerAuth" in doc["components"]["securitySchemes"]
    assert "/api/auth/register" in doc["paths"]
    assert "/api/auth/login" in doc["paths"]
    assert "/api/auth/me" in doc["paths"]
    assert "/api/auth/users/{id}/role" in doc["paths"]

    post_op = doc["paths"]["/api/patients"]["post"]
    assert post_op["security"] == [{"BearerAuth": []}]
    assert post_op["x-required-roles"] == ["vet", "admin"]
    assert "401" in post_op["responses"]
    assert "403" in post_op["responses"]


def test_no_auth_omits_security_schemes_and_auth_routes():
    doc = build_openapi_spec(_spec(auth=False))
    assert "securitySchemes" not in doc["components"]
    assert "/api/auth/login" not in doc["paths"]
    assert "security" not in doc["paths"]["/api/patients"]["post"]


def test_openapi_target_is_deterministic_valid_json():
    spec = _spec()
    files1 = generate(spec, "openapi")
    files2 = generate(spec, "openapi")
    assert files1 == files2
    assert files1["openapi.json"] == render_openapi_json(spec)
    parsed = json.loads(files1["openapi.json"])
    assert parsed["openapi"] == "3.1.0"


def test_preview_page_embeds_openapi_docs_tab_and_escapes_title():
    from appspec.studio.preview import build_preview_page

    spec = _spec(engine=DatabaseEngine.POSTGRESQL)
    spec.app_name = 'Clinic <"Beta">'
    html = build_preview_page(
        "<html><head></head><body><h1>App</h1></body></html>",
        "sess123",
        spec,
        stack="python-fastapi",
    )
    assert "tab-api" in html
    assert "API Docs" in html
    assert "window.__APPSPEC_OPENAPI__" in html
    assert "Clinic &lt;&quot;Beta&quot;&gt;" in html
    assert 'Clinic <"Beta">' not in html.split("appspec-preview-banner")[1].split("</div>")[0]

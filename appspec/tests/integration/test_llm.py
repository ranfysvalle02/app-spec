"""Tests for the LLM integration module.

Uses mocked LLM responses to test the full pipeline without API calls.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from appspec.models import AppSpec
from appspec.validation import validate

MOCK_SCHEMA_RESPONSE = json.dumps({
    "schema_version": "1.0",
    "app_name": "Vet Clinic",
    "slug": "vet-clinic",
    "description": "Veterinary clinic with patients and owners",
    "auth": {
        "enabled": True,
        "strategy": "jwt",
        "roles": ["vet", "admin"],
        "default_role": "vet",
    },
    "entities": [
        {
            "name": "Owner",
            "collection": "owners",
            "description": "A pet owner",
            "fields": [
                {"name": "name", "type": "string", "required": True},
                {"name": "email", "type": "email", "required": True, "is_unique": True},
                {"name": "phone", "type": "string", "required": False},
                {"name": "created_at", "type": "datetime", "required": True, "is_sortable": True},
            ],
        },
        {
            "name": "Patient",
            "collection": "patients",
            "description": "An animal patient",
            "fields": [
                {"name": "name", "type": "string", "required": True},
                {
                    "name": "species",
                    "type": "enum",
                    "enum_values": ["dog", "cat", "bird"],
                    "is_filterable": True,
                },
                {
                    "name": "owner_id",
                    "type": "reference",
                    "reference": "owners",
                    "required": True,
                    "is_filterable": True,
                },
                {"name": "weight_kg", "type": "float", "min_value": 0, "required": False},
                {"name": "created_at", "type": "datetime", "required": True, "is_sortable": True},
            ],
            "relationships": ["Owner"],
        },
    ],
    "endpoints": [
        {"method": "GET", "path": "/owners", "entity": "Owner", "operation": "list"},
        {"method": "GET", "path": "/owners/{id}", "entity": "Owner", "operation": "get"},
        {"method": "POST", "path": "/owners", "entity": "Owner", "operation": "create"},
        {"method": "GET", "path": "/patients", "entity": "Patient", "operation": "list",
         "filters": ["species", "owner_id"]},
        {"method": "POST", "path": "/patients", "entity": "Patient", "operation": "create"},
        {"method": "GET", "path": "/patients/{id}", "entity": "Patient", "operation": "get"},
        {"method": "PUT", "path": "/patients/{id}", "entity": "Patient", "operation": "update"},
        {"method": "DELETE", "path": "/patients/{id}", "entity": "Patient", "operation": "delete"},
    ],
    "sample_data": {},
})

MOCK_SEED_RESPONSE = json.dumps({
    "owners": [
        {"name": "Jane Smith", "email": "jane@example.com", "phone": "555-0100", "created_at": "2025-01-10T09:00:00Z"},
        {"name": "John Doe", "email": "john@example.com", "phone": "555-0101", "created_at": "2025-01-11T10:00:00Z"},
        {"name": "Maria Garcia", "email": "maria@example.com", "phone": "555-0102", "created_at": "2025-01-12T11:00:00Z"},
        {"name": "James Wilson", "email": "james@example.com", "phone": "555-0103", "created_at": "2025-01-13T12:00:00Z"},
        {"name": "Sarah Lee", "email": "sarah@example.com", "phone": "555-0104", "created_at": "2025-01-14T13:00:00Z"},
    ],
    "patients": [
        {"name": "Buddy", "species": "dog", "owner_id": "owner_1", "weight_kg": 25.0, "created_at": "2025-02-01T09:00:00Z"},
        {"name": "Whiskers", "species": "cat", "owner_id": "owner_2", "weight_kg": 4.5, "created_at": "2025-02-02T10:00:00Z"},
        {"name": "Tweety", "species": "bird", "owner_id": "owner_3", "weight_kg": 0.3, "created_at": "2025-02-03T11:00:00Z"},
        {"name": "Rex", "species": "dog", "owner_id": "owner_4", "weight_kg": 35.0, "created_at": "2025-02-04T12:00:00Z"},
        {"name": "Luna", "species": "cat", "owner_id": "owner_5", "weight_kg": 3.8, "created_at": "2025-02-05T13:00:00Z"},
    ],
})


def _mock_response(content: str):
    """Build a mock litellm response object."""
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


class TestCreateSpec:
    """Tests for create_spec (schema generation, no seed data)."""

    @pytest.mark.asyncio
    async def test_create_spec_success(self):
        from appspec.llm.pipeline import create_spec

        mock_acompletion = AsyncMock(return_value=_mock_response(MOCK_SCHEMA_RESPONSE))

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            spec = await create_spec("A vet clinic", model="test-model")

        assert isinstance(spec, AppSpec)
        assert spec.slug == "vet-clinic"
        assert len(spec.entities) == 2
        assert len(spec.endpoints) == 8
        assert spec.auth.enabled is True
        assert spec.sample_data == {}

        result = validate(spec)
        assert result.valid
        assert mock_acompletion.await_args.kwargs["timeout"] == 180

    @pytest.mark.asyncio
    async def test_create_spec_retries_on_bad_json(self):
        from appspec.llm.pipeline import create_spec

        bad_response = _mock_response('{"not": "valid appspec"}')
        good_response = _mock_response(MOCK_SCHEMA_RESPONSE)

        mock_acompletion = AsyncMock(side_effect=[bad_response, good_response])

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            spec = await create_spec("A vet clinic", model="test-model")

        assert spec.slug == "vet-clinic"
        assert mock_acompletion.call_count == 2

    @pytest.mark.asyncio
    async def test_create_spec_fails_after_retries(self):
        from appspec.llm.pipeline import create_spec

        bad_response = _mock_response('{"garbage": true}')
        mock_acompletion = AsyncMock(return_value=bad_response)

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            with pytest.raises(ValueError, match="Failed to parse"):
                await create_spec("bad prompt", model="test-model", max_retries=1)

    @pytest.mark.asyncio
    async def test_create_spec_empty_response(self):
        from appspec.llm.pipeline import create_spec

        empty_response = _mock_response("")
        good_response = _mock_response(MOCK_SCHEMA_RESPONSE)

        mock_acompletion = AsyncMock(side_effect=[empty_response, good_response])

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            spec = await create_spec("A vet clinic", model="test-model")

        assert spec.slug == "vet-clinic"

    @pytest.mark.asyncio
    async def test_ensure_endpoints_fills_empty(self):
        """If LLM returns empty endpoints, _ensure_endpoints generates CRUD for all entities."""
        from appspec.llm.pipeline import create_spec

        no_endpoints = json.loads(MOCK_SCHEMA_RESPONSE)
        no_endpoints["endpoints"] = []
        mock = AsyncMock(return_value=_mock_response(json.dumps(no_endpoints)))

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock
            spec = await create_spec("A vet clinic", model="test-model")

        assert len(spec.endpoints) == 10  # 5 CRUD ops x 2 entities


class TestProviderResilience:
    """Fail fast on unrecoverable provider errors; retry transient ones."""

    @pytest.mark.asyncio
    async def test_auth_error_is_not_retried(self):
        import litellm

        from appspec.llm.pipeline import create_spec

        auth_err = litellm.AuthenticationError(
            message="API key not valid", llm_provider="gemini", model="gemini/x"
        )
        mock_acompletion = AsyncMock(side_effect=auth_err)

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            with pytest.raises(litellm.AuthenticationError):
                await create_spec("A vet clinic", model="test-model")

        assert mock_acompletion.await_count == 1

    @pytest.mark.asyncio
    async def test_schema_mode_bad_request_falls_back_to_json_object(self):
        import litellm

        from appspec.llm.pipeline import create_spec

        bad_schema = litellm.BadRequestError(
            message="response_schema not supported", model="gemini/x", llm_provider="gemini"
        )
        mock_acompletion = AsyncMock(
            side_effect=[bad_schema, _mock_response(MOCK_SCHEMA_RESPONSE)]
        )

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            spec = await create_spec("A vet clinic", model="test-model")

        assert spec.slug == "vet-clinic"
        assert mock_acompletion.await_args.kwargs["response_format"] == {"type": "json_object"}

    @pytest.mark.asyncio
    async def test_transient_error_is_retried(self, monkeypatch):
        from appspec.llm import pipeline
        from appspec.llm.pipeline import create_spec

        monkeypatch.setattr(pipeline, "_BACKOFF_BASE_SECONDS", 0)
        mock_acompletion = AsyncMock(side_effect=[
            TimeoutError("schema mode timed out"),
            ConnectionError("blip"),
            _mock_response(MOCK_SCHEMA_RESPONSE),
        ])

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock_acompletion
            spec = await create_spec("A vet clinic", model="test-model")

        assert spec.slug == "vet-clinic"
        assert mock_acompletion.await_count == 3

    def test_resolve_model_reads_env_at_call_time(self, monkeypatch):
        from appspec.llm.client import resolve_model

        monkeypatch.setenv("APPSPEC_MODEL", "gemini/gemini-flash-latest")
        assert resolve_model() == "gemini/gemini-flash-latest"
        assert resolve_model("openai/gpt-4o") == "openai/gpt-4o"

    def test_cli_create_reports_missing_key(self, monkeypatch):
        from click.testing import CliRunner

        from appspec.cli.main import main

        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        result = CliRunner().invoke(
            main, ["create", "A vet clinic", "--model", "gemini/gemini-flash-latest", "--dry-run"]
        )
        assert result.exit_code == 1
        assert "GEMINI_API_KEY" in result.output


MOCK_PLAN = {
    "app_name": "Vet Clinic",
    "slug": "vet-clinic",
    "summary": "Veterinary clinic with patients and owners",
    "auth_enabled": True,
    "roles": ["vet", "admin"],
    "entities": [
        {"name": "Owner", "collection": "owners", "description": "A pet owner", "fields": [
            {"name": "name", "type": "string", "required": True},
            {"name": "email", "type": "email", "required": True},
            {"name": "phone", "type": "string"},
        ]},
        {"name": "Patient", "collection": "patients", "description": "An animal patient", "fields": [
            {"name": "name", "type": "string", "required": True},
            {"name": "species", "type": "enum", "enum_values": ["dog", "cat", "bird"]},
            {"name": "owner_id", "type": "reference", "reference": "owners", "required": True},
            {"name": "weight_kg", "type": "float"},
        ]},
    ],
    "notes": [],
}


def _plan():
    from appspec.llm.planning import AppPlan
    return AppPlan.model_validate(MOCK_PLAN)


class TestPlanning:
    """Plan step: small checked outline, plan-guided spec, and deterministic fallback."""

    def test_check_plan_reports_actionable_problems(self):
        from appspec.llm.planning import AppPlan, check_plan

        bad = json.loads(json.dumps(MOCK_PLAN))
        bad["slug"] = "Vet Clinic"
        bad["entities"][1]["fields"][2]["reference"] = "people"
        bad["entities"][0]["fields"].append({"name": "created_at", "type": "datetime"})
        bad["entities"][0]["fields"][0]["required"] = False
        bad["entities"][0]["fields"][1]["required"] = False
        problems = check_plan(AppPlan.model_validate(bad))
        text = "\n".join(problems)
        assert "kebab-case" in text
        assert "unknown collection 'people'" in text
        assert "'created_at' is reserved" in text
        assert "Owner: mark at least one non-reference field as required" in text
        assert check_plan(_plan()) == []

    def test_normalize_fills_safe_defaults(self):
        from appspec.llm.planning import AppPlan, normalize_plan

        raw = json.loads(json.dumps(MOCK_PLAN))
        raw["roles"] = []
        raw["entities"][0]["collection"] = ""
        raw["entities"][1]["fields"][1]["enum_values"] = ["dog", " dog ", "cat"]
        plan = normalize_plan(AppPlan.model_validate(raw))
        assert plan.roles == ["admin", "member"]
        assert plan.entities[0].collection == "owners"
        assert plan.entities[1].fields[1].enum_values == ["dog", "cat"]

    def test_spec_from_plan_is_valid_and_complete(self):
        from appspec.llm.pipeline import spec_from_plan

        spec = spec_from_plan(_plan(), "postgresql")
        assert validate(spec).valid
        assert spec.database.engine.value == "postgresql"
        assert [e.name for e in spec.entities] == ["Owner", "Patient"]
        assert spec.entities[1].relationships == ["Owner"]
        assert len(spec.endpoints) == 10
        assert spec.ui.pages
        assert spec.auth.default_role == "vet"

    def test_plan_from_spec_drops_reserved_fields(self):
        from appspec.llm.planning import check_plan, plan_from_spec

        plan = plan_from_spec(AppSpec.from_json(MOCK_SCHEMA_RESPONSE))
        assert all(f.name != "created_at" for e in plan.entities for f in e.fields)
        assert check_plan(plan) == []

    @pytest.mark.asyncio
    async def test_create_plan_repairs_problems(self):
        from appspec.llm.pipeline import create_plan

        broken = json.loads(json.dumps(MOCK_PLAN))
        broken["entities"][1]["fields"][2]["reference"] = "people"
        mock = AsyncMock(side_effect=[
            _mock_response(json.dumps(broken)), _mock_response(json.dumps(MOCK_PLAN)),
        ])
        progress: list[str] = []
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock
            plan = await create_plan("A vet clinic", model="test-model", on_progress=progress.append)

        assert [e.name for e in plan.entities] == ["Owner", "Patient"]
        assert mock.await_count == 2
        assert "unknown collection 'people'" in mock.await_args.kwargs["messages"][-1]["content"]
        assert any(p.startswith("Attempt 2/3") for p in progress)

    @pytest.mark.asyncio
    async def test_create_spec_with_plan_sends_plan_and_checks_conformance(self):
        from appspec.llm.pipeline import create_spec

        missing_field = json.loads(MOCK_SCHEMA_RESPONSE)
        missing_field["entities"][0]["fields"] = [
            f for f in missing_field["entities"][0]["fields"] if f["name"] != "phone"
        ]
        mock = AsyncMock(side_effect=[
            _mock_response(json.dumps(missing_field)), _mock_response(MOCK_SCHEMA_RESPONSE),
        ])
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock
            spec = await create_spec("A vet clinic", model="test-model", plan=_plan())

        first_user_msg = mock.await_args_list[0].kwargs["messages"][1]["content"]
        assert "Approved plan (authoritative)" in first_user_msg
        assert "owner_id: reference -> owners, required" in first_user_msg
        assert "Field 'Owner.phone' from the approved plan is missing" in (
            mock.await_args.kwargs["messages"][-1]["content"])
        assert "spec_source" not in spec.metadata

    @pytest.mark.asyncio
    async def test_create_spec_falls_back_to_plan_when_llm_keeps_failing(self):
        from appspec.llm.pipeline import create_spec

        mock = AsyncMock(return_value=_mock_response('{"garbage": true}'))
        progress: list[str] = []
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock
            spec = await create_spec("A vet clinic", model="test-model", max_retries=1,
                                     plan=_plan(), on_progress=progress.append)

        assert spec.metadata["spec_source"] == "plan"
        assert validate(spec).valid
        assert "built directly from the plan" in progress[-1]

    @pytest.mark.asyncio
    async def test_create_spec_falls_back_to_plan_on_provider_timeout(self, monkeypatch):
        from appspec.llm import pipeline
        from appspec.llm.pipeline import create_spec

        monkeypatch.setattr(pipeline, "_BACKOFF_BASE_SECONDS", 0)
        mock = AsyncMock(side_effect=TimeoutError("thinking model took too long"))
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = mock
            spec = await create_spec("A vet clinic", model="test-model", plan=_plan())

        assert spec.metadata["spec_source"] == "plan"

    @pytest.mark.asyncio
    async def test_create_spec_with_plan_still_fails_fast_on_auth_error(self):
        import litellm

        from appspec.llm.pipeline import create_spec

        auth_err = litellm.AuthenticationError(
            message="API key not valid", llm_provider="gemini", model="gemini/x"
        )
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = AsyncMock(side_effect=auth_err)
            with pytest.raises(litellm.AuthenticationError):
                await create_spec("A vet clinic", model="test-model", plan=_plan())

    def test_cli_plan_out_then_plan(self, tmp_path, monkeypatch):
        from click.testing import CliRunner

        from appspec.cli.main import main

        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        plan_file = tmp_path / "plan.json"
        runner = CliRunner()
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = AsyncMock(return_value=_mock_response(json.dumps(MOCK_PLAN)))
            result = runner.invoke(main, ["create", "A vet clinic", "--model", "gemini/x",
                                          "--plan-out", str(plan_file)])
        assert result.exit_code == 0, result.output
        assert json.loads(plan_file.read_text())["slug"] == "vet-clinic"

        edited = json.loads(plan_file.read_text())
        edited["entities"][0]["fields"].append({"name": "address", "type": "text"})
        plan_file.write_text(json.dumps(edited))
        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = AsyncMock(return_value=_mock_response('{"garbage": true}'))
            result = runner.invoke(main, ["create", "A vet clinic", "--model", "gemini/x",
                                          "--plan", str(plan_file), "--no-seed", "--dry-run"])
        assert result.exit_code == 0, result.output
        assert "built directly from the plan" in result.output

        bad = json.loads(plan_file.read_text())
        bad["entities"][1]["fields"][2]["reference"] = "nowhere"
        plan_file.write_text(json.dumps(bad))
        result = runner.invoke(main, ["create", "A vet clinic", "--model", "gemini/x",
                                      "--plan", str(plan_file), "--dry-run"])
        assert result.exit_code == 1
        assert "unknown collection 'nowhere'" in result.output


class TestCreateSampleData:
    """Tests for create_sample_data (seed data generation)."""

    @pytest.mark.asyncio
    async def test_create_sample_data_success(self):
        from appspec.llm.pipeline import create_sample_data, create_spec

        schema_mock = AsyncMock(return_value=_mock_response(MOCK_SCHEMA_RESPONSE))
        seed_mock = AsyncMock(return_value=_mock_response(MOCK_SEED_RESPONSE))

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = schema_mock
            spec = await create_spec("A vet clinic", model="test-model")

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = seed_mock
            data = await create_sample_data(spec, model="test-model")

        assert "owners" in data
        assert "patients" in data
        assert len(data["owners"]) == 10
        assert len(data["patients"]) == 10
        assert data["owners"][0]["name"] == "Jane Smith"
        assert data["patients"][0]["name"] == "Buddy"
        assert seed_mock.await_args.kwargs["timeout"] == 180

    @pytest.mark.asyncio
    async def test_create_sample_data_fallback_when_keys_invalid(self):
        from appspec.llm.pipeline import create_sample_data, create_spec

        schema_mock = AsyncMock(return_value=_mock_response(MOCK_SCHEMA_RESPONSE))
        bad_seed_mock = AsyncMock(return_value=_mock_response(json.dumps({"wrong_key": [{"x": 1}]})))

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = schema_mock
            spec = await create_spec("A vet clinic", model="test-model")

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = bad_seed_mock
            data = await create_sample_data(spec, model="test-model", max_retries=0)

        assert "owners" in data
        assert "patients" in data
        assert len(data["owners"]) == 10
        assert len(data["patients"]) == 10
        # Required references are backfilled round-robin so generated apps
        # don't violate NOT NULL foreign-key constraints on seed.
        assert "owner_id" in data["patients"][0]
        owner_ids = {o.get("id") or o.get("_id") for o in data["owners"]}
        assert data["patients"][0]["owner_id"] in owner_ids
        assert "name" in data["owners"][0]


class TestEndToEnd:
    """Full pipeline: schema -> validate -> seed -> generate code."""

    @pytest.mark.asyncio
    async def test_full_pipeline(self, tmp_path):
        from appspec.compiler import compile_to_folder
        from appspec.generation.registry import generate
        from appspec.llm.pipeline import create_sample_data, create_spec

        schema_mock = AsyncMock(return_value=_mock_response(MOCK_SCHEMA_RESPONSE))
        seed_mock = AsyncMock(return_value=_mock_response(MOCK_SEED_RESPONSE))

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = schema_mock
            spec = await create_spec("A vet clinic", model="test-model")

        with patch("appspec.llm.pipeline.litellm") as mock_litellm:
            mock_litellm.acompletion = seed_mock
            seed_data = await create_sample_data(spec, model="test-model")

        data = spec.to_dict()
        data["sample_data"] = seed_data
        spec = AppSpec.from_dict(data)

        compile_to_folder(spec, tmp_path / "appspec")
        assert (tmp_path / "appspec" / "appspec.json").exists()

        py_files = generate(spec, "python-fastapi")
        assert "main.py" in py_files
        assert "routes.py" in py_files
        assert "docker-compose.yml" in py_files

        from appspec.generation.composer import compose_full_project
        composed = compose_full_project(spec, "python-fastapi")
        assert any(k.startswith("mongo-init/") for k in composed)

        mongo_files = generate(spec, "mongodb-artifacts")
        assert "seed.js" in mongo_files
        assert "mongo-init/03-seed.js" in mongo_files

        assert "Buddy" in mongo_files["seed.js"]
        assert "Jane Smith" in mongo_files["mongo-init/03-seed.js"]

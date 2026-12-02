"""AppSpec Studio — FastAPI application factory.

A plain FastAPI app (no ``mdb-engine``) that generates full applications from
natural-language prompts and previews them. Persistence is provided by
:mod:`appspec.studio.storage`, which uses MongoDB when available and falls back
to an in-memory store otherwise.
"""

from __future__ import annotations

import asyncio
import collections
import contextlib
import io
import json
import logging
import os
import time
import uuid
import zipfile
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import (
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    StreamingResponse,
)
from pydantic import BaseModel, model_validator
from pydantic import Field as PydField
from starlette.concurrency import run_in_threadpool

from appspec.studio import security
from appspec.studio.preview import build_preview_page
from appspec.studio.storage import StudioStore, init_store
from appspec.studio.templates import render_index_html

log = logging.getLogger("appspec.studio")

_VALID_ENGINES = {"mongodb", "postgresql"}
_VALID_STACKS = {"python-fastapi", "typescript-express", "static-mstash"}

# Idle interval between SSE keep-alives while an LLM call is in flight.
_HEARTBEAT_SECONDS = 5.0


class _ClientGone(Exception):
    """The browser disconnected mid-generation."""


def _validate_plan(raw: dict[str, Any]) -> tuple[Any, JSONResponse | None]:
    """Parse and check a user-supplied plan; return ``(plan, error_response)``."""
    from appspec.llm.planning import AppPlan, check_plan, normalize_plan, render_plan

    if len(json.dumps(raw)) > security.PLAN_MAX_BYTES:
        return None, JSONResponse({"error": "Plan is too large."}, status_code=413)
    try:
        plan = normalize_plan(AppPlan.model_validate(raw))
    except ValueError as exc:
        return None, JSONResponse(
            {"error": "Invalid plan", "details": [str(exc)[:300]]}, status_code=422,
        )
    problems = check_plan(plan)
    if problems:
        return None, JSONResponse(
            {"error": "The plan needs a few fixes", "details": problems[:12]}, status_code=422,
        )
    if security.looks_like_injection(render_plan(plan)):
        return None, JSONResponse(
            {"error": "The plan text looks like an injection attempt. Describe the app instead."},
            status_code=422,
        )
    return plan, None


class _LRUCache(collections.OrderedDict):
    """Bounded LRU cache for in-flight generation sessions."""

    def __init__(self, maxsize: int):
        super().__init__()
        self._maxsize = maxsize

    def __getitem__(self, key):
        self.move_to_end(key)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if key in self:
            self.move_to_end(key)
        super().__setitem__(key, value)
        while len(self) > self._maxsize:
            del self[next(iter(self))]


class _GenerateRequest(BaseModel):
    prompt: str = PydField(..., max_length=security.PROMPT_MAX_CHARS)
    engine: str = PydField("mongodb")
    stack: str = PydField("python-fastapi")
    # A reviewed (possibly edited) plan to build from; skips the planning call.
    plan: dict[str, Any] | None = None
    # Stop after the plan step so the user can review it.
    plan_only: bool = False

    @model_validator(mode="after")
    def _check_whitelist(self):
        if self.engine not in _VALID_ENGINES:
            raise ValueError(f"engine must be one of {sorted(_VALID_ENGINES)}")
        if self.stack not in _VALID_STACKS:
            raise ValueError(f"stack must be one of {sorted(_VALID_STACKS)}")
        return self


class _FromSpecRequest(BaseModel):
    spec: dict
    stack: str = PydField("python-fastapi")

    @model_validator(mode="after")
    def _check_stack(self):
        if self.stack not in _VALID_STACKS:
            raise ValueError(f"stack must be one of {sorted(_VALID_STACKS)}")
        return self


def create_app(store: StudioStore | None = None) -> FastAPI:
    """Build and return the studio FastAPI application.

    When ``store`` is provided it is used directly (handy for tests); otherwise
    a store is selected at startup via :func:`init_store`.
    """
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if app.state.store is None:
            app.state.store = await init_store()
        try:
            yield
        finally:
            if app.state.store is not None:
                with contextlib.suppress(Exception):
                    await app.state.store.close()

    app = FastAPI(
        title="AppSpec Studio", docs_url=None, redoc_url=None, lifespan=lifespan,
    )

    cors_origins = os.environ.get("APPSPEC_CORS_ORIGINS", "").strip()
    if cors_origins:
        from fastapi.middleware.cors import CORSMiddleware

        app.add_middleware(
            CORSMiddleware,
            allow_origins=[o.strip() for o in cors_origins.split(",") if o.strip()],
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )

    app.add_middleware(security.SecurityHeadersMiddleware)

    app.state.store = store
    app.state.sessions = _LRUCache(security.SESSION_MAX)
    app.state.rate_limiter = security.RateLimiter()
    # Reopening a saved spec is cheap (no LLM), so it gets a roomier budget.
    app.state.reopen_limiter = security.RateLimiter(limit=security.RATE_LIMIT * 6)
    app.state.gen_semaphore = asyncio.Semaphore(security.MAX_CONCURRENT)

    # ── Health probes ────────────────────────────────────────────────────────

    @app.get("/healthz")
    async def healthz():
        return JSONResponse({"status": "ok"})

    @app.get("/readyz")
    async def readyz():
        checks = {"process": "ok"}
        store: StudioStore = app.state.store
        checks["store"] = "ok" if store and await store.ready() else "error"
        try:
            import appspec  # noqa: F401
            checks["appspec"] = "ok"
        except ImportError:
            checks["appspec"] = "missing"
        ready = all(v == "ok" for v in checks.values())
        return JSONResponse(checks, status_code=200 if ready else 503)

    @app.get("/api/stats")
    async def stats(request: Request):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        store: StudioStore = app.state.store
        return JSONResponse({
            "total_generations": await store.get_generation_count(),
            "active_sessions": len(app.state.sessions),
            "max_sessions": security.SESSION_MAX,
            "store": store.backend,
        })

    index_html = render_index_html(security.MSTASH_APP_KEY, security.MSTASH_API)

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return HTMLResponse(index_html)

    # ── Reopen a saved spec (deterministic, no LLM) ───────────────────────────

    @app.post("/api/generations/from-spec")
    async def generate_from_spec(request: Request):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err

        client_ip = request.client.host if request.client else "unknown"
        if not app.state.reopen_limiter.check(client_ip):
            return JSONResponse({"error": "Rate limit exceeded. Try again in a minute."},
                                status_code=429)

        raw = await request.body()
        if len(raw) > security.SPEC_MAX_BYTES:
            return JSONResponse({"error": "Spec is too large."}, status_code=413)
        try:
            body = _FromSpecRequest.model_validate_json(raw)
        except ValueError as exc:
            return JSONResponse({"error": f"Invalid request: {str(exc)[:200]}"}, status_code=422)

        from appspec.models import AppSpec as _AS
        from appspec.validation import validate

        try:
            spec = _AS.from_dict(body.spec)
        except ValueError as exc:
            return JSONResponse({"error": f"Invalid AppSpec: {str(exc)[:200]}"}, status_code=422)
        result = await run_in_threadpool(validate, spec)
        if not result.valid:
            return JSONResponse({
                "error": "AppSpec failed validation",
                "details": [f"{i.path}: {i.message}" for i in result.errors][:8],
            }, status_code=422)

        from appspec.generation.composer import compose_full_project
        try:
            files = await run_in_threadpool(compose_full_project, spec, body.stack)
        except Exception as exc:  # noqa: BLE001 - surface codegen errors to the client
            log.exception("Reopen codegen failed")
            return JSONResponse({"error": f"Code generation failed: {str(exc)[:200]}"},
                                status_code=500)

        session_id = str(uuid.uuid4())
        app.state.sessions[session_id] = {"files": files, "spec": spec, "stack": body.stack}
        try:
            await app.state.store.save_generation({
                "session_id": session_id,
                "prompt": "",
                "engine": spec.database.engine.value,
                "stack": body.stack,
                "spec": spec.to_dict(),
                "files": files,
                "app_name": spec.app_name,
                "slug": spec.slug,
                "entity_count": len(spec.entities),
                "endpoint_count": len(spec.endpoints),
                "file_count": len(files),
                "llm_cost": 0.0,
                "llm_tokens": 0,
                "reopened": True,
                "created_at": datetime.now(timezone.utc),
            })
        except Exception:
            log.exception("Failed to persist reopened generation %s", session_id)

        from appspec.llm.planning import normalize_plan, plan_from_spec

        return JSONResponse({
            "session_id": session_id,
            "files": files,
            "spec_json": spec.to_json(),
            "stack": body.stack,
            "plan": normalize_plan(plan_from_spec(spec)).model_dump(mode="json"),
        })

    # ── Generation (SSE) ──────────────────────────────────────────────────────

    @app.post("/generate/stream")
    async def generate_stream(request: Request, body: _GenerateRequest):
        prompt = body.prompt
        engine_name = body.engine
        stack = body.stack

        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err

        # Check an edited plan before spending rate-limit budget, so fixing it is free.
        reviewed_plan = None
        if body.plan is not None:
            reviewed_plan, plan_err = _validate_plan(body.plan)
            if plan_err:
                return plan_err

        client_ip = request.client.host if request.client else "unknown"
        if not app.state.rate_limiter.check(client_ip):
            log.warning("Rate limit exceeded for %s", client_ip)
            return JSONResponse(
                {"error": "Rate limit exceeded. Try again in a minute."},
                status_code=429,
            )

        log.info(
            "Generation started: prompt=%r engine=%s stack=%s ip=%s",
            prompt[:60], engine_name, stack, client_ip,
        )

        sem: asyncio.Semaphore = app.state.gen_semaphore
        if sem.locked() and sem._value == 0:
            return JSONResponse(
                {"error": f"Server busy — {security.MAX_CONCURRENT} generations "
                          "already running. Try again shortly."},
                status_code=503,
            )

        store: StudioStore = app.state.store
        sessions = app.state.sessions

        async def event_stream():
            session_id = str(uuid.uuid4())
            deadline = time.monotonic() + security.GEN_TIMEOUT

            def send(data: dict) -> str:
                return f"data: {json.dumps(data)}\n\n"

            def _check_timeout():
                if time.monotonic() > deadline:
                    raise TimeoutError("Generation timed out")

            async def relay(
                step: str,
                work: Callable[[Callable[[str], None]], Awaitable[Any]],
                holder: dict[str, Any],
            ) -> AsyncIterator[str]:
                """Run ``work`` while streaming its progress messages for ``step``.

                Sends keep-alives while the LLM is busy, enforces the overall
                deadline, and cancels the work if the browser goes away. The
                result (or exception) is left in ``holder["result"]``.
                """
                queue: asyncio.Queue[str] = asyncio.Queue()
                task = asyncio.ensure_future(work(queue.put_nowait))
                try:
                    while True:
                        getter = asyncio.ensure_future(queue.get())
                        done, _ = await asyncio.wait(
                            {task, getter}, timeout=_HEARTBEAT_SECONDS,
                            return_when=asyncio.FIRST_COMPLETED,
                        )
                        if getter in done:
                            yield send({"step": step, "status": "running", "detail": getter.result()})
                        else:
                            getter.cancel()
                        if task in done:
                            while not queue.empty():
                                yield send({"step": step, "status": "running",
                                            "detail": queue.get_nowait()})
                            holder["result"] = task.result()
                            return
                        _check_timeout()
                        if not done:
                            yield ": keep-alive\n\n"
                            if await request.is_disconnected():
                                raise _ClientGone
                finally:
                    if not task.done():
                        task.cancel()

            def step_error(step: str, detail: str) -> list[str]:
                return [send({"step": step, "status": "error", "detail": detail}),
                        send({"done": True})]

            async with sem:
              try:
                try:
                    from appspec.llm import (
                        create_plan,
                        create_sample_data,
                        create_spec,
                        get_accumulated_usage,
                        reset_usage,
                    )
                    from appspec.llm.planning import plan_summary_tags
                except ImportError:
                    for event in step_error("plan", "LLM support not installed. "
                                                    "Run: pip install appspec[llm]"):
                        yield event
                    return

                clean_prompt, sanitize_err = security.sanitize_prompt(prompt)
                if sanitize_err:
                    for event in step_error("plan", sanitize_err):
                        yield event
                    return
                model = os.environ.get("APPSPEC_MODEL", "")

                # ── 1. Plan ────────────────────────────────────────────────
                reset_usage()
                holder: dict[str, Any] = {}
                if reviewed_plan is None:
                    yield send({"step": "plan", "status": "running",
                                "detail": "Outlining entities, fields, and relationships"})
                    try:
                        async for event in relay(
                            "plan",
                            lambda notify: create_plan(clean_prompt, model=model, on_progress=notify),
                            holder,
                        ):
                            yield event
                    except (TimeoutError, _ClientGone):
                        raise
                    except Exception as exc:  # noqa: BLE001 - SSE stream error boundary
                        for event in step_error("plan", str(exc)[:300]):
                            yield event
                        return
                    plan = holder["result"]
                    plan_detail = f"{len(plan.entities)} entities: " + ", ".join(
                        e.name for e in plan.entities)
                else:
                    plan = reviewed_plan
                    plan_detail = (f"Using your reviewed plan — {len(plan.entities)} entities: "
                                   + ", ".join(e.name for e in plan.entities))
                plan_usage = get_accumulated_usage()
                plan_tags = plan_summary_tags(plan)
                if plan_usage["cost"]:
                    plan_tags.append(f"LLM cost: ${plan_usage['cost']:.4f}")
                yield send({"step": "plan", "status": "done", "detail": plan_detail,
                            "extras": plan_tags})
                yield send({"plan": plan.model_dump(mode="json")})

                if body.plan_only:
                    yield send({"plan_ready": True})
                    yield send({"done": True})
                    return

                # ── 2. Schema ──────────────────────────────────────────────
                _check_timeout()
                reset_usage()
                yield send({"step": "schema", "status": "running",
                            "detail": "Expanding the plan into a full spec"})
                holder = {}
                try:
                    async for event in relay(
                        "schema",
                        lambda notify: create_spec(clean_prompt, model=model, plan=plan,
                                                   on_progress=notify),
                        holder,
                    ):
                        yield event
                except (TimeoutError, _ClientGone):
                    raise
                except Exception as exc:  # noqa: BLE001 - SSE stream error boundary
                    for event in step_error("schema", str(exc)[:300]):
                        yield event
                    return
                spec = holder["result"]
                schema_usage = get_accumulated_usage()
                from_plan = spec.metadata.get("spec_source") == "plan"

                if spec.database.engine.value != engine_name:
                    from appspec.models import AppSpec as _AS
                    data = spec.to_dict()
                    data["database"] = {"engine": engine_name}
                    spec = _AS.from_dict(data)

                entity_tags = [f"{e.name} ({len(e.fields)} fields)" for e in spec.entities]
                if schema_usage["cost"]:
                    entity_tags.append(f"LLM cost: ${schema_usage['cost']:.4f}")
                summary = (f"{spec.app_name} — {len(spec.entities)} entities, "
                           f"{len(spec.endpoints)} endpoints, "
                           f"auth={'on' if spec.auth.enabled else 'off'}")
                yield send({
                    "step": "schema",
                    "status": "warning" if from_plan else "done",
                    "detail": (summary + " — built directly from the plan because the model's "
                                         "spec kept failing checks") if from_plan else summary,
                    "extras": entity_tags,
                })

                if await request.is_disconnected():
                    return

                # ── 2. Validate ────────────────────────────────────────────
                _check_timeout()
                yield send({"step": "validate", "status": "running"})

                from appspec.validation import validate
                result = await run_in_threadpool(validate, spec)

                if not result.valid:
                    error_details = [f"{i.path}: {i.message}" for i in result.errors]
                    yield send({"step": "validate", "status": "error",
                                "detail": f"{len(result.errors)} error(s)",
                                "extras": error_details[:8]})
                    yield send({"done": True})
                    return

                checks = [
                    "Naming conventions: passed",
                    "Cross-references: passed",
                    "Safety audit: passed",
                ]
                if result.warnings:
                    checks.append(f"{len(result.warnings)} warning(s)")
                yield send({
                    "step": "validate", "status": "done",
                    "detail": "All checks passed"
                              + (f" with {len(result.warnings)} warning(s)" if result.warnings else ""),
                    "extras": checks,
                })

                if await request.is_disconnected():
                    return

                # ── 3. Seed data ───────────────────────────────────────────
                _check_timeout()
                yield send({"step": "seed", "status": "running",
                            "detail": "Writing realistic sample records for each entity"})

                reset_usage()
                seed_usage = {"prompt_tokens": 0, "completion_tokens": 0,
                              "total_tokens": 0, "cost": 0.0}
                try:
                    holder = {}
                    seed_spec = spec
                    async for event in relay(
                        "seed", lambda _notify: create_sample_data(seed_spec, model=model), holder,
                    ):
                        yield event
                    seed_data = holder["result"]
                    seed_usage = get_accumulated_usage()
                    if seed_data:
                        from appspec.models import AppSpec as _AS2
                        d = spec.to_dict()
                        d["sample_data"] = seed_data
                        spec = _AS2.from_dict(d)
                        total = sum(len(v) for v in seed_data.values())
                        seed_tags = [f"{k}: {len(v)} records" for k, v in seed_data.items()]
                        seed_cost_tag = f"${seed_usage['cost']:.4f}" if seed_usage["cost"] else None
                        if seed_cost_tag:
                            seed_tags.append(f"LLM cost: {seed_cost_tag}")
                        yield send({
                            "step": "seed", "status": "done",
                            "detail": f"{total} records across {len(seed_data)} collections",
                            "extras": seed_tags,
                        })
                    else:
                        yield send({"step": "seed", "status": "warning",
                                    "detail": "LLM returned empty seed data"})
                except (TimeoutError, _ClientGone):
                    raise
                except Exception as exc:  # noqa: BLE001 - optional seed step fallback
                    yield send({"step": "seed", "status": "warning",
                                "detail": f"Skipped — {str(exc)[:80]}"})

                if await request.is_disconnected():
                    return

                # ── 4. Code generation ─────────────────────────────────────
                _check_timeout()
                yield send({"step": "codegen", "status": "running"})

                try:
                    from appspec.generation.composer import compose_full_project
                    files = await run_in_threadpool(compose_full_project, spec, stack)
                except Exception as exc:  # noqa: BLE001 - SSE stream error boundary
                    yield send({"step": "codegen", "status": "error", "detail": str(exc)[:200]})
                    yield send({"done": True})
                    return

                usages = (plan_usage, schema_usage, seed_usage)
                total_cost = sum(u["cost"] for u in usages)
                total_tokens = sum(u["total_tokens"] for u in usages)

                yield send({
                    "step": "codegen", "status": "done",
                    "detail": f"{len(files)} files generated deterministically "
                              "from templates — $0.00 (no LLM)",
                    "extras": sorted(files.keys()),
                })

                sessions[session_id] = {"files": files, "spec": spec, "stack": stack,
                                        "plan": plan.model_dump(mode="json")}

                # ── 5. Persist ─────────────────────────────────────────────
                try:
                    await store.save_generation({
                        "session_id": session_id,
                        "prompt": prompt,
                        "engine": engine_name,
                        "stack": stack,
                        "spec": spec.to_dict(),
                        "plan": plan.model_dump(mode="json"),
                        "files": files,
                        "app_name": spec.app_name,
                        "slug": spec.slug,
                        "entity_count": len(spec.entities),
                        "endpoint_count": len(spec.endpoints),
                        "file_count": len(files),
                        "llm_cost": round(total_cost, 6),
                        "llm_tokens": total_tokens,
                        "created_at": datetime.now(timezone.utc),
                    })
                except Exception:
                    log.exception("Failed to persist generation %s", session_id)

                count = await store.increment_generation_count()
                yield send({
                    "files": files, "session_id": session_id,
                    "spec_json": spec.to_json(), "generation_number": count,
                    "cost": {"total_cost": round(total_cost, 6), "total_tokens": total_tokens},
                })
                yield send({"done": True})

              except _ClientGone:
                log.info("Client disconnected; cancelled generation %s", session_id)
              except TimeoutError:
                log.warning("Generation timed out after %ds (session %s)",
                            security.GEN_TIMEOUT, session_id)
                yield send({"step": "error", "status": "error",
                            "detail": f"Generation timed out after {security.GEN_TIMEOUT}s"})
                yield send({"done": True})

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )

    # ── Download ──────────────────────────────────────────────────────────────

    async def _load_session(session_id: str):
        session = app.state.sessions.get(session_id)
        if session:
            return session
        try:
            doc = await app.state.store.get_generation(session_id)
        except Exception:
            log.exception("Store lookup failed for session %s", session_id)
            doc = None
        if not doc:
            return None
        from appspec.models import AppSpec as _AS
        spec = _AS.from_dict(doc["spec"])
        stack = doc.get("stack", "python-fastapi")
        files = doc.get("files")
        if files is None:
            from appspec.generation.composer import compose_full_project
            files = compose_full_project(spec, stack)
        return {"files": files, "spec": spec, "stack": stack}

    @app.get("/download/{session_id}")
    async def download(request: Request, session_id: str):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        session = await _load_session(session_id)
        if not session:
            return PlainTextResponse("Session not found", status_code=404)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fp, content in sorted(session["files"].items()):
                zf.writestr(fp, content)
            zf.writestr("appspec.json", session["spec"].to_json())
        buf.seek(0)
        slug = session["spec"].slug
        return StreamingResponse(
            buf,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{slug}.zip"'},
        )

    # ── Preview ─────────────────────────────────────────────────────────────

    @app.get("/preview/{session_id}")
    async def preview(request: Request, session_id: str):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        session = await _load_session(session_id)
        if not session:
            return PlainTextResponse("Preview not found", status_code=404)
        stack = session.get("stack", "")
        if stack == "static-mstash":
            # The downloaded app signs in with m-stash, which can't run inside
            # the opaque-origin preview sandbox. Render the REST-mode Tailwind UI
            # instead so the sandbox's fetch shim can simulate data.
            from appspec.generation.targets.tailwind_ui.target import TailwindUITarget
            raw_html = TailwindUITarget().render(session["spec"]).get("index.html", "")
        else:
            raw_html = session["files"].get("static/index.html", "")
        if not raw_html:
            return PlainTextResponse("No UI generated for this stack", status_code=404)
        return HTMLResponse(
            build_preview_page(raw_html, session_id, session["spec"], stack)
        )

    # ── History API ───────────────────────────────────────────────────────────

    @app.get("/api/generations")
    async def list_generations(request: Request):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        try:
            return await app.state.store.list_generations(50)
        except Exception:
            log.exception("Failed to list generations")
            return JSONResponse([], status_code=503)

    @app.get("/api/generations/{session_id}")
    async def get_generation(request: Request, session_id: str):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        session = app.state.sessions.get(session_id)
        if session:
            return {"spec": session["spec"].to_dict(), "session_id": session_id,
                    "stack": session.get("stack", "python-fastapi"), "plan": session.get("plan")}
        try:
            doc = await app.state.store.get_generation(session_id)
        except Exception:
            log.exception("Store lookup failed for generation %s", session_id)
            doc = None
        if not doc:
            return PlainTextResponse("Generation not found", status_code=404)
        return {
            "spec": doc["spec"],
            "session_id": doc["session_id"],
            "stack": doc.get("stack", "python-fastapi"),
            "plan": doc.get("plan"),
        }

    @app.get("/api/generations/{session_id}/openapi.json")
    async def get_generation_openapi(request: Request, session_id: str):
        auth_err = security.check_api_key(request)
        if auth_err:
            return auth_err
        session = await _load_session(session_id)
        if not session:
            return PlainTextResponse("Generation not found", status_code=404)
        from appspec.generation.openapi import build_openapi_spec
        return JSONResponse(build_openapi_spec(session["spec"]))

    return app


# Module-level ASGI app for ``uvicorn appspec.studio.app:app`` and the CLI.
app = create_app()

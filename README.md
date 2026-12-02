# AppSpec

**AI for creativity. Templates for control.**

Today's vibe-coding tools let AI write code directly — fast, creative, and dangerously inconsistent. Two prompts for the same app produce different dependency versions, different auth patterns, different bugs. AppSpec rejects the premise. Instead of asking the LLM to write code, it asks the LLM to fill in a **structured JSON document** — entities, relationships, auth, endpoints. Then deterministic Jinja2 templates render the code. Same spec in, same code out. Every time.

```
"A veterinary clinic app to manage pet owners, patients, and appointments"
    ↓
 Gemini 2.5 Flash (schema)  +  Gemini 2.5 Flash (seed data)
    ↓                              ↓
 AppSpec JSON (validated)     15 realistic records
    ↓
 Jinja2 templates (deterministic)
    ↓
 34 files: FastAPI + MongoDB/PostgreSQL + Tailwind UI
    ↓
 docker compose up --build → http://localhost:8000/ux
```

The AI handles the *what*. Your templates handle the *how*. The spec is version-controlled, diffable, and human-reviewable. The code is derived.

## Try It

```bash
# Install (the "all" extra includes the studio: fastapi, uvicorn, pymongo)
cd appspec && pip install -e ".[all]"

# Set your Gemini key (and optionally a model) — both the CLI and studio load .env
echo "GEMINI_API_KEY=your-key-here" > .env
echo "APPSPEC_MODEL=gemini/gemini-flash-latest" >> .env   # default: gemini/gemini-2.5-flash

# Launch the studio web app
appspec studio          # or: python demo.py
```

Any [LiteLLM model string](https://docs.litellm.ai/docs/providers) works (`gemini/gemini-pro-latest`, `openai/gpt-4o`, …) with the matching provider key. Thinking models can take 60–90s per generation; tune `APPSPEC_LLM_TIMEOUT` (per LLM call, default `180`s) and `APPSPEC_TIMEOUT` (whole studio generation, default `300`s) if needed.

The studio persists generated AppSpecs to MongoDB **when a URI is configured**, and otherwise runs with a zero-dependency in-memory store — so it starts with no database at all. To enable MongoDB persistence, point it at a server:

```bash
export APPSPEC_MONGODB_URI="mongodb://localhost:27017"
# Local instance via Docker:
docker run -d --name mongodb -p 27017:27017 mongo:8
# …or Atlas:
export APPSPEC_MONGODB_URI="mongodb+srv://user:pass@cluster.mongodb.net/"
```

Open **http://localhost:8000** — describe your app, pick a stack and database, click **Generate**, then download the `.zip`.

**Accounts & My Apps (via [m-stash](https://m-stash.com)).** Signed-in users can save a generated app to their account and reopen it later from **My Apps** — reopening regenerates the code from the saved AppSpec with templates, so it costs no LLM call. Records are private and scoped to the signed-in user by m-stash. Setup:

- In the m-stash console, add every origin that serves the studio (e.g. `http://localhost:8000`, `http://127.0.0.1:8000`, your deployed URL) under **Allowed browser origins** — otherwise sign-in fails with *"Origin … is not allowed"*.
- `APPSPEC_MSTASH_APP_KEY` sets the publishable app key (`pk_…`; set it empty to disable accounts). Only `pk_` keys are ever embedded — never put an `sk_` key here. `APPSPEC_MSTASH_API` overrides the API base (default `https://m-stash.com`), and `APPSPEC_SPEC_MAX_BYTES` caps reopened specs (default 1 MiB).
- Previews run in a sandboxed, opaque origin, so generated app code can't read the studio's session token.

Or use the CLI directly:

```bash
appspec create "A recipe sharing app with users, recipes, and reviews"
cd recipe-share/python-fastapi
docker compose up --build
```

Then open:
- **http://localhost:8000** — API info
- **http://localhost:8000/ux** — Tailwind CRUD UI with seeded data
- **http://localhost:8000/docs** — Swagger interactive docs
- **http://localhost:8000/health** — Health check + DB status

## MongoDB + PostgreSQL

AppSpec supports two production-grade database engines. Set the `database.engine` field in the spec and the entire generated stack adapts:

| Engine | Python Backend | DB Init Scripts | Docker Service |
|--------|---------------|-----------------|----------------|
| `mongodb` (default) | FastAPI + PyMongo (async) | `mongo-init/` (JS) | `mongo:8` |
| `postgresql` | FastAPI + SQLAlchemy + asyncpg | `sql-init/` (SQL) | `postgres:17` |

The spec itself is identical across engines — same entities, fields, endpoints, auth. Only the generated code changes. Switch engines with one line:

```json
{ "database": { "engine": "postgresql" } }
```

## What Gets Generated

**MongoDB mode** (default):
```
<app-slug>/
├── appspec/                    # The spec itself + OpenAPI 3.1 + Markdown docs
│   ├── appspec.json
│   ├── openapi.json
│   └── specs/{data-model,api,features}/spec.md
├── python-fastapi/             # Python backend (docker compose up)
│   ├── main.py, routes.py, models.py, database.py, openapi.json
│   ├── Dockerfile, docker-compose.yml
│   ├── mongo-init/             # Setup, validation, indexes, seed data
│   └── static/index.html       # Tailwind UI served at /ux
├── typescript-express/         # TypeScript backend (docker compose up)
│   ├── server.ts, routes.ts, models.ts, openapi.json
│   ├── Dockerfile, tsconfig.json, docker-compose.yml
│   ├── mongo-init/
│   └── static/index.html
├── mongodb-artifacts/          # Standalone MongoDB scripts
│   ├── indexes.js, validation.json, seed.js
│   └── mongo-init/
└── tailwind-ui/                # Standalone UI (open in browser)
    └── index.html
```

**PostgreSQL mode**:
```
<app-slug>/
├── appspec/
├── python-fastapi/             # SQLAlchemy + asyncpg backend
│   ├── main.py, routes.py, models.py, database.py
│   ├── Dockerfile, docker-compose.yml (PostgreSQL 17)
│   ├── sql-init/               # Schema, indexes, seed SQL
│   └── static/index.html
├── sql-artifacts/              # Standalone SQL scripts
│   ├── schema.sql, indexes.sql, seed.sql
│   └── sql-init/
└── tailwind-ui/
    └── index.html
```

## How It Works

AppSpec separates the two things every AI code generation tool conflates: deciding *what* to build and deciding *how* to build it.

| Layer | Who | What |
|-------|-----|------|
| **Prompt** | You | One sentence describing the app |
| **Plan** | Gemini, then you | A short outline (entities, fields, references, roles, notes), checked deterministically; review and edit it before building |
| **Schema** | Gemini | Structured JSON that implements the approved plan: entities, fields, endpoints, auth, pages |
| **Validation** | Pydantic | Type checking, cross-reference verification, engine compatibility, safety audit |
| **Seed Data** | Gemini | 5 realistic records per table/collection (parallel call) |
| **Adapter** | `db.py` | Translates field types, IDs, docker config per engine |
| **Code** | Jinja2 | Deterministic templates — same spec in, same code out |
| **DB Init** | Init scripts | MongoDB JS or PostgreSQL SQL — auto-seeded on `docker compose up` |

The LLM touches three things: the plan, the schema, and the seed data. Everything else is deterministic. Planning splits the hard part in two: a small plan is cheap to check and fix (bad references, reserved names, naming rules are fed back to the model), and the full spec is then checked against the approved plan on every attempt. If the model still can't produce a valid spec, or the provider times out, the spec is built directly from the plan, so an approved plan always yields an app. In the studio, each step streams what it's doing (current attempt, what's being fixed, elapsed time), and **Review plan first** (on by default) pauses after planning so you can edit entities and fields; **Edit plan & rebuild** on the results reopens it. The LLM cannot opt out of security middleware because it never touches the code. Templates enforce parameterized queries, JWT auth, RBAC, and input validation by construction.

## The AppSpec Document

An AppSpec is a JSON document that describes *what* an application is — not *how* to build it:

```json
{
  "schema_version": "1.0",
  "app_name": "Pet Clinic",
  "slug": "pet-clinic",
  "description": "Veterinary clinic management",
  "database": { "engine": "mongodb" },
  "auth": { "enabled": true, "strategy": "jwt", "roles": ["vet", "admin"] },
  "entities": [
    {
      "name": "Patient",
      "collection": "patients",
      "fields": [
        { "name": "name", "type": "string", "required": true },
        { "name": "species", "type": "enum", "enum_values": ["dog", "cat", "bird"] },
        { "name": "owner_id", "type": "reference", "reference": "owners" }
      ]
    }
  ],
  "endpoints": [
    { "method": "GET", "path": "/patients", "entity": "Patient", "operation": "list" }
  ],
  "sample_data": {
    "patients": [
      { "name": "Buddy", "species": "dog", "owner_id": "owner_1" }
    ]
  }
}
```

## Code Generation Targets

| Target | Stack | Engine |
|--------|-------|--------|
| `python-fastapi` | Python + FastAPI + PyMongo/SQLAlchemy | MongoDB or PostgreSQL |
| `typescript-express` | TypeScript + Express + Mongoose/pg | MongoDB or PostgreSQL |
| `openapi` | OpenAPI 3.1.0 specification (`openapi.json`) | Any |
| `mongodb-artifacts` | MongoDB-native JS scripts | MongoDB |
| `sql-artifacts` | PostgreSQL SQL scripts | PostgreSQL |
| `tailwind-ui` | Tailwind CSS + vanilla JS | Any (REST API) |
| `static-mstash` | Static single-page app (no backend) | Any — [m-stash](https://m-stash.com) for sign-in + per-user data |

Targets that don't support the spec's engine are automatically skipped during generation. Adding a new stack is pluggable — write a Jinja2 template set and register it as a target.

### Static + m-stash (no backend)

The `static-mstash` target produces the same Tailwind UI as the backend stacks, but swaps its single `api()`/auth layer for [m-stash](https://m-stash.com): sign-in and per-user storage with no server, database, or Docker. The output is just `index.html` plus a `README.md`, so it drops onto any static host.

- Only a **publishable `pk_` key** is ever embedded in the page; it ships with a `pk_REPLACE_ME` placeholder that triggers a one-time setup screen on first load. Secret `sk_` keys are server-only and rejected everywhere in the UI.
- The page's origin must be added to the app's **Allowed browser origins** in the m-stash console, or requests are blocked.
- There are **no server-side roles**: each signed-in user gets their own private records. For shared data or role-based access, use `python-fastapi` or `typescript-express`.

In the studio, previews of this stack render the REST-mode UI so the sandbox can simulate data; the downloaded app signs in with m-stash.

## CLI

```bash
appspec init                    # Scaffold a new spec
appspec validate                # Check your spec
appspec schema                  # Print the AppSpec JSON Schema
appspec render                  # Generate Markdown docs
appspec generate --target python-fastapi -o ./output
appspec targets                 # List all targets
appspec create "..."            # Full LLM pipeline (prompt → plan → app)
appspec create "..." --plan-out plan.json   # Stop after planning; edit plan.json…
appspec create "..." --plan plan.json       # …then build from the edited plan
appspec seed                    # Generate sample data into appspec.json
appspec studio                  # Launch the studio web app
```

MongoDB-backed commands (`push`, `search`, `stats`, `audit`) read their URI
from `--uri`, then `$APPSPEC_MONGODB_URI`, then `$MONGODB_URI`.

## MongoDB

Every MongoDB-engine app includes production-ready setup:

- **`00-setup.js`** — Creates collections (idempotent)
- **`01-validation.js`** — Applies `$jsonSchema` rules (try/catch, warn mode)
- **`02-indexes.js`** — Creates indexes: unique, filterable, sortable, reference, compound (try/catch, deduped)
- **`03-seed.js`** — Inserts LLM-generated realistic demo data (try/catch)

## PostgreSQL

Every PostgreSQL-engine app includes:

- **`00-schema.sql`** — CREATE TABLE with UUID primary keys, foreign keys, constraints, updated_at triggers
- **`01-indexes.sql`** — CREATE INDEX for filterable, sortable, unique, and reference fields
- **`02-seed.sql`** — INSERT statements from LLM-generated seed data

All SQL uses `IF NOT EXISTS` / `IF EXISTS` for idempotent re-runs.

## Project Structure

```
app-spec/
├── demo.py                      # Thin launcher for appspec.studio
├── docs/                        # Architecture, migration, plugin authoring
└── appspec/                     # The Python package
    ├── src/appspec/
    │   ├── models.py            # The AppSpec document model (Pydantic)
    │   ├── validation/          # Spec validation (schema, quality, safety, auth)
    │   ├── engines/             # Database adapters (MongoDB, PostgreSQL)
    │   ├── generation/          # Code generation (registry, composer, targets/)
    │   ├── llm/                 # LLM-powered spec + seed generation
    │   ├── store/               # MongoDB persistence
    │   ├── studio/              # The studio web app (app, storage, security, preview)
    │   ├── cli/                 # Click CLI (thin command handlers)
    │   ├── compiler.py          # Spec folder serialization
    │   └── scaffold.py          # Project scaffolding
    └── tests/                   # 278 tests (unit / integration / contract)
```

See [docs/architecture.md](docs/architecture.md) for detailed module boundaries and design rules.

## Why JSON Documents?

Read the full thesis: **[From Vibe Coding to Verified Code](BLOG.md)**

The short version: when LLMs graduated to structured outputs, the format the industry converged on was `response_format: json`. Not SQL. Not rows and foreign keys. Nested, flexible, self-describing documents — the shape MongoDB has spoken natively since 2007. JSON is the only format that sits at the intersection of LLM output, schema validation, document storage, clean diffs, and template rendering. The document model didn't need to bend to fit AI code generation. AI code generation simply arrived in a shape the document already understood.

## License

MIT

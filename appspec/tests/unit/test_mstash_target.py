"""Tests for the static + m-stash (no backend) code generation target.

Covers three layers:
  * the ``static-mstash`` target and composer short-circuit,
  * that the REST Tailwind UI stays byte-identical when the backend switch exists,
  * and an end-to-end browser run against a fake in-memory m-stash client
    (sign in, then round-trip a record through the adapter's ``api()``).
"""

from __future__ import annotations

import re
import shutil
import subprocess

import pytest

from appspec.generation.composer import compose_full_project
from appspec.generation.registry import generate, get_registry
from appspec.generation.targets.tailwind_ui.target import TailwindUITarget
from appspec.models import (
    AppSpec,
    AuthSpec,
    CrudOperation,
    DataField,
    Endpoint,
    EntitySpec,
    FieldType,
    HttpMethod,
)


def _make_spec() -> AppSpec:
    return AppSpec(
        app_name="Field Notes",
        slug="field-notes",
        description="Private notes",
        auth=AuthSpec(enabled=True, strategy="jwt"),
        entities=[
            EntitySpec(
                name="Note",
                collection="notes",
                description="A note",
                fields=[
                    DataField(name="title", type=FieldType.STRING, required=True, is_sortable=True),
                    DataField(name="body", type=FieldType.TEXT, required=False),
                ],
            ),
        ],
        endpoints=[
            Endpoint(method=HttpMethod.GET, path="/notes", entity="Note", operation=CrudOperation.LIST),
            Endpoint(method=HttpMethod.POST, path="/notes", entity="Note", operation=CrudOperation.CREATE),
            Endpoint(method=HttpMethod.GET, path="/notes/{id}", entity="Note", operation=CrudOperation.GET),
            Endpoint(method=HttpMethod.PUT, path="/notes/{id}", entity="Note", operation=CrudOperation.UPDATE),
            Endpoint(method=HttpMethod.DELETE, path="/notes/{id}", entity="Note", operation=CrudOperation.DELETE),
        ],
    )


def _biggest_inline_script(html: str) -> str:
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert scripts, "no inline <script> found"
    return max(scripts, key=len)


# ── Target + composer ────────────────────────────────────────────────────────


class TestStaticMStashTarget:
    def test_target_is_discovered(self):
        assert "static-mstash" in get_registry().list_targets()

    def test_target_is_standalone(self):
        assert get_registry().get("static-mstash").standalone is True

    def test_supports_any_spec_with_entities(self):
        assert get_registry().get("static-mstash").supports(_make_spec())

    def test_generates_index_and_readme_only(self):
        files = generate(_make_spec(), "static-mstash")
        assert sorted(files) == ["README.md", "index.html"]

    def test_deterministic(self):
        spec = _make_spec()
        assert generate(spec, "static-mstash") == generate(spec, "static-mstash")

    def test_composer_short_circuits_to_standalone_files(self):
        files = compose_full_project(_make_spec(), "static-mstash")
        # No backend scaffolding is layered on for a standalone target.
        assert sorted(files) == ["README.md", "index.html"]
        assert "openapi.json" not in files
        assert not any(f.startswith("static/") for f in files)
        assert not any(f.startswith("mongo-init/") for f in files)

    def test_index_uses_placeholder_key(self):
        html = generate(_make_spec(), "static-mstash")["index.html"]
        assert "pk_REPLACE_ME" in html
        # A real secret key (sk_ followed by key characters) must never appear in
        # browser code. Prose like "sk_ key" (with a space) is fine.
        assert not re.search(r"sk_[A-Za-z0-9]{6,}", html)

    def test_readme_documents_setup(self):
        readme = generate(_make_spec(), "static-mstash")["README.md"]
        assert "m-stash" in readme
        assert "pk_" in readme
        assert "field-notes-notes" in readme  # the m-stash resource type


# ── REST output stays byte-identical ─────────────────────────────────────────


class TestRestUnchanged:
    def test_default_equals_explicit_rest_backend(self):
        spec = _make_spec()
        default = TailwindUITarget().render(spec)["index.html"]
        rest = TailwindUITarget().render(spec, backend="rest")["index.html"]
        assert default == rest

    def test_registry_generate_matches_default(self):
        spec = _make_spec()
        assert generate(spec, "tailwind-ui")["index.html"] == TailwindUITarget().render(spec)["index.html"]

    def test_rest_has_no_mstash_adapter(self):
        html = generate(_make_spec(), "tailwind-ui")["index.html"]
        assert "mstashInit" not in html
        assert "m-stash adapter" not in html


# ── m-stash variant structure ────────────────────────────────────────────────


class TestMStashVariant:
    def _html(self) -> str:
        return TailwindUITarget().render(_make_spec(), backend="mstash")["index.html"]

    def test_has_setup_and_auth_screens(self):
        html = self._html()
        assert 'id="mstash-setup"' in html
        assert 'id="mstash-auth"' in html
        assert 'id="mstash-key-input"' in html

    def test_has_adapter_and_init(self):
        html = self._html()
        assert "async function api(" in html
        assert "mstashInit();" in html
        assert "function resourceType(" in html

    def test_does_not_ship_rest_auth_form(self):
        html = self._html()
        # The REST JWT auth form id must not be present in the m-stash build.
        assert 'id="auth-form"' not in html

    def test_rejects_secret_key_in_setup_copy(self):
        html = self._html()
        assert "Never use an sk_ key" in html or "never use sk_" in html.lower()

    def test_inline_script_is_valid_js(self):
        node = shutil.which("node")
        if not node:
            pytest.skip("node not available")
        script = _biggest_inline_script(self._html())
        proc = subprocess.run(
            [node, "--check", "-"],
            input=script,
            text=True,
            capture_output=True,
        )
        assert proc.returncode == 0, proc.stderr


# ── End-to-end browser run against a fake m-stash client ─────────────────────

_FAKE_EMBED = """
(function () {
  const store = {};
  let token = null;
  function MStashClient(opts) {
    if (!opts || typeof opts.appKey !== 'string' || !opts.appKey.startsWith('pk_')) {
      throw new Error('MStashClient needs a publishable app key (pk_...)');
    }
    const bucket = (type) => (store[type] = store[type] || {});
    const me = {
      list: async (type) => ({ data: Object.values(bucket(type)), page: { nextCursor: null } }),
      get: async (type, slug) => ({ data: bucket(type)[slug] || null }),
      create: async (type, rec) => { bucket(type)[rec.slug] = rec; return { data: rec }; },
      save: async (type, slug, rec) => {
        bucket(type)[slug] = Object.assign({}, rec, { slug: slug });
        return { data: bucket(type)[slug] };
      },
      update: async (type, slug, rec) => {
        bucket(type)[slug] = Object.assign({}, rec, { slug: slug });
        return { data: bucket(type)[slug] };
      },
      remove: async (type, slug) => { delete bucket(type)[slug]; return {}; },
    };
    return {
      get token() { return token; },
      setToken(t) { token = t; },
      subscribe() { return function () {}; },
      signup: async function (o) { token = 'tok_' + o.username; return { token: token }; },
      login: async function (o) { token = 'tok_' + o.email; return { token: token }; },
      logout: function () { token = null; },
      me: me,
    };
  }
  window.MStashClient = MStashClient;
  window.MStashError = class MStashError extends Error {};
})();
"""


def _wait_js(page, expr: str, timeout_ms: int = 5000) -> None:
    import time

    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        if page.evaluate(f"() => !!({expr})"):
            return
        time.sleep(0.05)
    raise AssertionError(f"timed out waiting for: {expr}")


@pytest.fixture
def browser_page():
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright

    try:
        pw = sync_playwright().start()
        browser = pw.chromium.launch()
    except Exception as exc:  # noqa: BLE001 - browsers may be uninstalled in CI
        pytest.skip(f"chromium unavailable: {exc}")
    page = browser.new_page()
    try:
        yield page
    finally:
        browser.close()
        pw.stop()


def _serve(page, html: str) -> None:
    def handler(route):
        url = route.request.url
        if url.rstrip("/") == "http://app.test":
            route.fulfill(status=200, content_type="text/html", body=html)
        elif url == "http://mstash.test/mstash-embed.js":
            route.fulfill(status=200, content_type="application/javascript", body=_FAKE_EMBED)
        else:
            # Tailwind CDN, icons, chart libs — not needed for the adapter test.
            route.fulfill(status=200, body="")

    page.route("**/*", handler)


def test_e2e_setup_screen_shown_with_placeholder(browser_page):
    html = TailwindUITarget().render(_make_spec(), backend="mstash")["index.html"]
    _serve(browser_page, html)
    browser_page.goto("http://app.test/")
    _wait_js(browser_page, "!document.getElementById('mstash-setup').classList.contains('hidden')")
    assert browser_page.evaluate(
        "() => document.getElementById('mstash-auth').classList.contains('hidden')"
    )


def test_e2e_signin_and_crud_round_trip(browser_page):
    html = TailwindUITarget().render(
        _make_spec(), backend="mstash",
        mstash_app_key="pk_testkey", mstash_api_url="http://mstash.test",
    )["index.html"]
    _serve(browser_page, html)
    browser_page.goto("http://app.test/")

    # A real baked key skips setup and lands on the sign-in screen.
    _wait_js(browser_page, "!document.getElementById('mstash-auth').classList.contains('hidden')")

    browser_page.fill("#mstash-email", "ada@example.com")
    browser_page.fill("#mstash-password", "correcthorsebattery")
    browser_page.click("#mstash-auth-submit")

    # Signing in reveals the app.
    _wait_js(browser_page, "!document.getElementById('app-container').classList.contains('hidden')")

    titles = browser_page.evaluate(
        """async () => {
            await api('POST', '/notes', { title: 'Hello', body: 'world' });
            const rows = await api('GET', '/notes?skip=0&limit=50');
            return rows.map(r => r.title);
        }"""
    )
    assert "Hello" in titles

    # The created record carries an id derived from the m-stash slug.
    one = browser_page.evaluate(
        """async () => {
            const rows = await api('GET', '/notes?skip=0&limit=50');
            const r = rows[0];
            const back = await api('GET', '/notes/' + r.id);
            return back && back.title;
        }"""
    )
    assert one == "Hello"

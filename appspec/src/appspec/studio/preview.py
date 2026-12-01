"""Builds the self-contained preview page for a generated app."""

from __future__ import annotations

import json

from appspec.studio.insights import build_mongodb_panel


def build_preview_page(html: str, session_id: str, spec, stack: str = "") -> str:
    """Inject a fetch shim + preview banner into the generated index.html."""
    if not html:
        return (
            "<html><body style='font-family:system-ui;padding:4rem;text-align:center'>"
            "<h1>No UI generated for this stack</h1></body></html>"
        )

    sample_data = spec.to_dict().get("sample_data", {})
    app_name = getattr(spec, "app_name", "App")

    shim_js = """<script>
(function(){
  // Auto-login: set a valid fake JWT so the app never shows the auth screen in preview
  const _previewJwt = 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.' +
    btoa(JSON.stringify({sub:'preview_user',role:'admin',exp:9999999999}))
      .replace(/=/g,'') + '.preview';
  localStorage.setItem('appspec_token', _previewJwt);

  const _S = __PREVIEW_SPEC__;
  const _D = __PREVIEW_DATA__;
  const db = {};
  let _autoId = 0;
  for (const [k, v] of Object.entries(_D)) {
    const rows = JSON.parse(JSON.stringify(v));
    db[k] = rows.map((row) => {
      if (!row._id && !row.id) row._id = `${k}_preview_${++_autoId}`;
      if (!row.id) row.id = row._id;
      return row;
    });
  }

  const entityByCollection = new Map();
  const entityByName = new Map();
  for (const ent of (_S.entities || [])) {
    if (ent.collection) entityByCollection.set(ent.collection, ent);
    if (ent.name) entityByName.set(String(ent.name).toLowerCase(), ent);
  }

  function resolveRefCollection(ref) {
    if (!ref) return null;
    if (db[ref]) return ref;
    const lower = String(ref).toLowerCase();
    if (db[lower]) return lower;
    for (const k of Object.keys(db)) {
      if (String(k).toLowerCase() === lower) return k;
    }
    const byName = entityByName.get(lower);
    if (byName && db[byName.collection]) return byName.collection;
    return null;
  }

  // Backfill and fix reference IDs so edit/delete and relation UX works in preview.
  // Seed data may contain stale placeholder refs (e.g. "ref_0") that don't match
  // the preview IDs we just assigned above. Fix them by round-robin assignment.
  for (const [coll, rows] of Object.entries(db)) {
    const ent = entityByCollection.get(coll) || entityByName.get(String(coll).toLowerCase());
    if (!ent || !Array.isArray(ent.fields)) continue;
    const refFields = ent.fields.filter(f => f.type === 'reference' && f.reference);
    if (!refFields.length) continue;

    for (const rf of refFields) {
      const targetColl = resolveRefCollection(rf.reference);
      const targetRows = targetColl ? (db[targetColl] || []) : [];
      if (!targetRows.length) continue;
      const validIds = new Set(targetRows.map(t => t._id || t.id));
      let pick = 0;
      for (const row of rows) {
        const cur = row[rf.name];
        if (cur && validIds.has(cur)) continue;
        const target = targetRows[pick % targetRows.length];
        row[rf.name] = target._id || target.id;
        pick += 1;
      }
    }
  }

  function jsonResp(body, status) {
    return new Response(JSON.stringify(body), {
      status: status || 200,
      headers: { 'Content-Type': 'application/json' },
    });
  }

  const _origFetch = window.fetch;
  window.fetch = async function(url, opts) {
    const u = new URL(url, location.origin);
    const p = u.pathname.replace(/^\\/api/, '');
    const method = (opts && opts.method || 'GET').toUpperCase();

    if (p.startsWith('/auth/login') || p.startsWith('/auth/register')) {
      const fakeJwt = 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.' +
        btoa(JSON.stringify({sub:'preview_user',role:'admin',exp:9999999999}))
          .replace(/=/g,'') + '.preview';
      return jsonResp({ access_token: fakeJwt });
    }

    const parts = p.replace(/^\\//, '').split('/');
    const coll = parts[0];
    const docId = parts[1];

    if (!coll || !db.hasOwnProperty(coll)) {
      return _origFetch.call(window, url, opts);
    }

    if (method === 'GET' && !docId) return jsonResp(db[coll]);
    if (method === 'GET' && docId) {
      const item = db[coll].find(d => (d._id || d.id) === docId);
      return item ? jsonResp(item) : jsonResp({detail:'Not found'}, 404);
    }
    if (method === 'POST') {
      let body = {};
      if (opts && opts.body) { try { if (typeof opts.body === 'string') body = JSON.parse(opts.body); } catch(_e) {} }
      body._id = 'preview_' + Math.random().toString(36).slice(2, 10);
      body.id = body._id;
      db[coll].push(body);
      return jsonResp(body, 201);
    }
    if (method === 'PUT' || method === 'PATCH') {
      let body = {};
      if (opts && opts.body) { try { if (typeof opts.body === 'string') body = JSON.parse(opts.body); } catch(_e) {} }
      const idx = db[coll].findIndex(d => (d._id || d.id) === docId);
      if (idx >= 0) { Object.assign(db[coll][idx], body); return jsonResp(db[coll][idx]); }
      return jsonResp({detail:'Not found'}, 404);
    }
    if (method === 'DELETE') {
      db[coll] = db[coll].filter(d => (d._id || d.id) !== docId);
      return new Response(null, { status: 204 });
    }
    return _origFetch.call(window, url, opts);
  };
})();
</script>
<script>
(function(){
  const DEMO = {
    email: 'demo@demo.com',
    password: 'demo1234',
    name: 'Demo User',
    username: 'demo',
    first_name: 'Demo',
    last_name: 'User',
    role: 'admin',
  };

  const FIELD_MAP = {
    email: ['email', 'e-mail', 'user_email', 'userEmail'],
    password: ['password', 'pass', 'passwd', 'user_password'],
    name: ['name', 'full_name', 'fullName', 'display_name', 'displayName'],
    username: ['username', 'user_name', 'login', 'user'],
    first_name: ['first_name', 'firstName', 'fname'],
    last_name: ['last_name', 'lastName', 'lname', 'surname'],
    role: ['role', 'user_role'],
  };

  function fillField(input, value) {
    if (input._demoFilled) return;
    const setter = Object.getOwnPropertyDescriptor(
      input.tagName === 'SELECT' ? HTMLSelectElement.prototype : HTMLInputElement.prototype, 'value'
    )?.set;
    if (setter) setter.call(input, value);
    else input.value = value;
    input.dispatchEvent(new Event('input', {bubbles:true}));
    input.dispatchEvent(new Event('change', {bubbles:true}));
    input._demoFilled = true;
  }

  function fillForm(root) {
    const inputs = root.querySelectorAll('input, select');
    for (const el of inputs) {
      const n = (el.name || el.id || el.getAttribute('autocomplete') || '').toLowerCase();
      const t = (el.type || '').toLowerCase();
      const p = (el.placeholder || '').toLowerCase();

      if (t === 'email' || n.includes('email') || p.includes('email'))
        { fillField(el, DEMO.email); continue; }
      if (t === 'password' || n.includes('password') || p.includes('password'))
        { fillField(el, DEMO.password); continue; }

      for (const [key, aliases] of Object.entries(FIELD_MAP)) {
        if (aliases.some(a => n.includes(a) || p.includes(a))) {
          fillField(el, DEMO[key]);
          break;
        }
      }
    }
  }

  function scan() { fillForm(document); }
  document.addEventListener('DOMContentLoaded', scan);
  setTimeout(scan, 300);
  setTimeout(scan, 800);

  const obs = new MutationObserver((mutations) => {
    for (const m of mutations) {
      for (const node of m.addedNodes) {
        if (node.nodeType === 1) fillForm(node);
      }
    }
  });
  if (document.body) obs.observe(document.body, {childList:true, subtree:true});
  else document.addEventListener('DOMContentLoaded', () => {
    obs.observe(document.body, {childList:true, subtree:true});
  });
})();
</script>""".replace("__PREVIEW_SPEC__", json.dumps(spec.to_dict(), default=str)).replace("__PREVIEW_DATA__", json.dumps(sample_data, default=str))

    is_mongo = False
    if hasattr(spec, "database") and hasattr(spec.database, "engine"):
        eng = spec.database.engine.value if hasattr(spec.database.engine, "value") else str(spec.database.engine)
        is_mongo = eng == "mongodb"

    tab_style = ("background:rgba(255,255,255,0.2);color:#fff;font-size:10px;font-weight:600;"
                 "padding:3px 12px;border-radius:5px;border:none;cursor:pointer;transition:all .2s;"
                 "font-family:system-ui,sans-serif;letter-spacing:0.02em;")
    tab_active_app = "background:rgba(255,255,255,0.95);color:#4f46e5;"

    tabs_html = ""
    if is_mongo:
        tabs_html = f"""
        <div style="display:flex;align-items:center;gap:4px;margin-left:12px;background:rgba(255,255,255,0.1);padding:2px;border-radius:7px;">
          <button id="tab-app" onclick="switchPreviewTab('app')" style="{tab_style}{tab_active_app}">App</button>
          <button id="tab-mdb" onclick="switchPreviewTab('mdb')" style="{tab_style}">
            <span style="display:inline-flex;align-items:center;gap:4px;">
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none"><path d="M13.74 4.17c-.58-1.37-1.19-1.88-1.42-2.17-.18.27-.7.73-1.25 1.93C9.5 8.07 6 10.27 6 14.52 6 18.07 8.69 21 12 21s6-2.93 6-6.48c0-4.29-2.95-7.57-4.26-10.35Z" fill="currentColor"/></svg>
              MongoDB
            </span>
          </button>
        </div>"""

    toggle_js = """
    <script>
    function switchPreviewTab(tab) {
      const mdbView = document.getElementById('mdb-view');
      const tabApp = document.getElementById('tab-app');
      const tabMdb = document.getElementById('tab-mdb');
      if (!mdbView || !tabApp || !tabMdb) return;
      if (tab === 'mdb') {
        mdbView.classList.add('active');
        tabMdb.style.background = '#00ED64';
        tabMdb.style.color = '#00422B';
        tabApp.style.background = 'rgba(255,255,255,0.2)';
        tabApp.style.color = '#fff';
      } else {
        mdbView.classList.remove('active');
        tabApp.style.background = 'rgba(255,255,255,0.95)';
        tabApp.style.color = '#4f46e5';
        tabMdb.style.background = 'rgba(255,255,255,0.2)';
        tabMdb.style.color = '#fff';
      }
    }
    </script>""" if is_mongo else ""

    # Stack badge — show chosen language + database clearly
    eng_value = ""
    if hasattr(spec, "database") and hasattr(spec.database, "engine"):
        eng_value = spec.database.engine.value if hasattr(spec.database.engine, "value") else str(spec.database.engine)

    _STACK_LABELS = {
        "python-fastapi":      ("Python + FastAPI", "#3B82F6", "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg"),
        "typescript-express":  ("TypeScript + Express", "#3178C6", "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/typescript/typescript-original.svg"),
    }
    _DB_LABELS = {
        "mongodb":    ("MongoDB", "#00ED64", "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mongodb/mongodb-original.svg"),
        "postgresql": ("PostgreSQL", "#336791", "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/postgresql/postgresql-original.svg"),
    }
    s_label, s_color, s_icon = _STACK_LABELS.get(stack, (stack or "Unknown", "#888", ""))
    d_label, d_color, d_icon = _DB_LABELS.get(eng_value, (eng_value or "Unknown", "#888", ""))

    stack_badge = f"""
        <div style="display:flex;align-items:center;gap:6px;margin-left:8px;padding:3px 4px;background:rgba(0,0,0,0.25);border-radius:8px;">
          <span style="display:inline-flex;align-items:center;gap:4px;background:{s_color};padding:2px 9px;border-radius:5px;font-size:10px;font-weight:700;color:#fff;">
            <img src="{s_icon}" width="12" height="12" style="border-radius:2px;" alt="">{s_label}
          </span>
          <span style="color:rgba(255,255,255,0.3);font-size:11px;">+</span>
          <span style="display:inline-flex;align-items:center;gap:4px;background:{d_color};padding:2px 9px;border-radius:5px;font-size:10px;font-weight:700;color:#fff;">
            <img src="{d_icon}" width="12" height="12" style="border-radius:2px;" alt="">{d_label}
          </span>
        </div>"""

    banner = f"""<div id="appspec-preview-banner" style="position:fixed;top:0;left:0;right:0;z-index:9999;
      background:linear-gradient(135deg,#6366f1,#4f46e5,#7c3aed);padding:9px 20px;
      display:flex;align-items:center;justify-content:space-between;font-family:system-ui,sans-serif;
      box-shadow:0 2px 16px rgba(99,102,241,0.35);">
      <div style="display:flex;align-items:center;gap:8px;">
        <span style="background:rgba(255,255,255,0.2);padding:2px 8px;border-radius:4px;
          font-size:10px;font-weight:700;color:#fff;letter-spacing:0.12em;">PREVIEW</span>
        <span style="color:rgba(255,255,255,0.95);font-size:13px;font-weight:600;">{app_name}</span>
        {stack_badge}
        {tabs_html}
        <span style="color:rgba(255,255,255,0.4);font-size:10px;margin-left:4px;">
          <code style="background:rgba(255,255,255,0.12);padding:1px 5px;border-radius:3px;font-size:9px;color:rgba(255,255,255,0.8);">demo@demo.com</code>
          /
          <code style="background:rgba(255,255,255,0.12);padding:1px 5px;border-radius:3px;font-size:9px;color:rgba(255,255,255,0.8);">demo1234</code>
        </span>
      </div>
      <a href="/download/{session_id}" style="background:#fff;color:#4f46e5;padding:5px 16px;
        border-radius:6px;font-size:12px;font-weight:600;text-decoration:none;
        transition:opacity 0.2s;" onmouseover="this.style.opacity='0.85'"
        onmouseout="this.style.opacity='1'">Download .zip</a>
    </div>
    {toggle_js}
    <style>body {{ padding-top: 44px !important; }}</style>"""

    mongodb_panel = build_mongodb_panel(spec)

    html = html.replace("</head>", shim_js + "\n</head>", 1)
    body_open = html.find("<body")
    insert_at = html.find(">", body_open) + 1
    html = html[:insert_at] + banner + mongodb_panel + html[insert_at:]
    return html

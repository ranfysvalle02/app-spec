"""MongoDB insights panel for the studio preview (uses the engine adapter)."""

from __future__ import annotations

import json

from appspec.engines.mongodb import extract_mongodb_insights


def build_mongodb_panel(spec) -> str:
    """Build the full-page MongoDB insights view, toggled via banner tabs."""
    db_engine = "mongodb"
    if hasattr(spec, "database") and hasattr(spec.database, "engine"):
        db_engine = spec.database.engine.value if hasattr(spec.database.engine, "value") else str(spec.database.engine)
    if db_engine != "mongodb":
        return ""

    insights = extract_mongodb_insights(spec)
    insights_json = json.dumps(insights, default=str)

    return """
<style>
#mdb-view{display:none;position:fixed;top:44px;left:0;right:0;bottom:0;
  background:#0c0c0f;overflow-y:auto;font-family:system-ui,-apple-system,sans-serif;}
#mdb-view.active{display:block;}
#mdb-view::-webkit-scrollbar{width:6px;}
#mdb-view::-webkit-scrollbar-thumb{background:#2a2a30;border-radius:3px;}
.mdb-wrap{max-width:960px;margin:0 auto;padding:24px 28px 48px;}
.mdb-header{display:flex;align-items:center;gap:12px;margin-bottom:20px;}
.mdb-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;}
@media(max-width:700px){.mdb-grid{grid-template-columns:1fr;}}
.mdb-col{min-width:0;}
.mdb-section{margin-bottom:20px;}
.mdb-section-title{font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:0.15em;
  color:#00ED64;margin-bottom:10px;display:flex;align-items:center;gap:6px;}
.mdb-card{background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.05);
  border-radius:10px;padding:12px;margin-bottom:8px;transition:border-color .2s;}
.mdb-card:hover{background:rgba(255,255,255,0.05);border-color:rgba(0,237,100,0.15);}
.mdb-coll-name{font-size:13px;font-weight:600;color:#e4e4e7;}
.mdb-coll-sub{font-size:10px;color:#71717a;font-family:'SF Mono',monospace;margin-top:2px;}
.mdb-badge{display:inline-flex;align-items:center;padding:2px 7px;border-radius:4px;font-size:9px;font-weight:600;margin:2px;}
.mdb-badge-type{background:rgba(99,102,241,0.12);color:#a5b4fc;}
.mdb-badge-ref{background:rgba(251,191,36,0.12);color:#fbbf24;}
.mdb-badge-embed{background:rgba(52,211,153,0.12);color:#34d399;}
.mdb-badge-ts{background:rgba(244,114,182,0.12);color:#f472b6;}
.mdb-idx{display:flex;align-items:flex-start;gap:8px;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.03);}
.mdb-idx:last-child{border-bottom:none;}
.mdb-idx-badge{font-size:8px;font-weight:700;padding:2px 6px;border-radius:3px;flex-shrink:0;margin-top:2px;
  text-transform:uppercase;letter-spacing:0.1em;}
.mdb-idx-explicit{background:rgba(0,237,100,0.12);color:#00ED64;}
.mdb-idx-implicit{background:rgba(99,102,241,0.12);color:#a5b4fc;}
.mdb-idx-esr{background:rgba(251,191,36,0.12);color:#fbbf24;}
.mdb-idx-keys{font-size:11px;font-family:'SF Mono',monospace;color:#a1a1aa;}
.mdb-idx-name{font-size:10px;color:#71717a;margin-top:1px;}
.mdb-idx-rationale{font-size:10px;color:#52525b;margin-top:2px;font-style:italic;}
.mdb-esr-e{color:#34d399;font-weight:700;}
.mdb-esr-s{color:#fbbf24;font-weight:700;}
.mdb-esr-r{color:#f87171;font-weight:700;}
.mdb-rationale-item{display:flex;align-items:flex-start;gap:10px;padding:8px 0;
  border-bottom:1px solid rgba(255,255,255,0.03);font-size:11px;color:#a1a1aa;line-height:1.5;}
.mdb-rationale-item:last-child{border-bottom:none;}
.mdb-rationale-item b{color:#e4e4e7;font-weight:600;}
.mdb-rationale-item code{background:rgba(255,255,255,0.06);padding:1px 5px;border-radius:3px;
  font-size:10px;font-family:'SF Mono',monospace;color:#a5b4fc;}
.mdb-rationale-icon{width:22px;height:22px;border-radius:6px;display:flex;align-items:center;
  justify-content:center;flex-shrink:0;margin-top:1px;font-size:11px;}
.mdb-ri-embed{background:rgba(52,211,153,0.12);}
.mdb-ri-ref{background:rgba(251,191,36,0.12);}
.mdb-ri-index{background:rgba(0,237,100,0.12);}
.mdb-ri-auth{background:rgba(99,102,241,0.12);}
.mdb-ri-schema{background:rgba(139,92,246,0.12);}
.mdb-ri-ts{background:rgba(244,114,182,0.12);}
.mdb-schema-row{display:flex;align-items:center;justify-content:space-between;padding:4px 0;
  font-size:10px;border-bottom:1px solid rgba(255,255,255,0.02);}
.mdb-schema-field{font-family:'SF Mono',monospace;color:#a1a1aa;}
.mdb-schema-bson{font-family:'SF Mono',monospace;color:#34d399;font-size:9px;}
.mdb-schema-constraint{color:#71717a;font-size:9px;margin-left:4px;}
.mdb-stat{text-align:center;padding:6px 0;}
.mdb-stat-val{font-size:22px;font-weight:700;color:#00ED64;}
.mdb-stat-label{font-size:9px;color:#52525b;text-transform:uppercase;letter-spacing:0.1em;}
</style>

<div id="mdb-view">
<div class="mdb-wrap">

  <div class="mdb-header">
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none"><path d="M13.74 4.17c-.58-1.37-1.19-1.88-1.42-2.17-.18.27-.7.73-1.25 1.93C9.5 8.07 6 10.27 6 14.52 6 18.07 8.69 21 12 21s6-2.93 6-6.48c0-4.29-2.95-7.57-4.26-10.35Z" fill="#00ED64"/></svg>
    <div>
      <div style="font-size:16px;font-weight:700;color:#e4e4e7;">MongoDB Insights</div>
      <div style="font-size:11px;color:#52525b;">Schema design, indexes, rationale &amp; setup scripts</div>
    </div>
  </div>

  <div id="mdb-stats" style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:24px;"></div>

  <div class="mdb-grid">
    <div class="mdb-col">
      <div id="mdb-collections-section" class="mdb-section"></div>
      <div id="mdb-rationale-section" class="mdb-section"></div>
    </div>
    <div class="mdb-col">
      <div id="mdb-indexes-section" class="mdb-section"></div>
      <div id="mdb-schema-section" class="mdb-section"></div>
    </div>
  </div>

  <div id="mdb-scripts-section" class="mdb-section"></div>

</div>
</div>

<script>
(function(){
  const I = __MDB_INSIGHTS__;
  const colls = I.collections || [];
  const totalFields = colls.reduce((a,c)=>a+c.field_count,0);
  const esc = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');

  // Stats
  const statsEl = document.getElementById('mdb-stats');
  if (statsEl) {
    const totalRefs = colls.reduce((a,c)=>a+c.references.length,0);
    statsEl.innerHTML = [
      ['Collections', colls.length, '#00ED64'],
      ['Fields', totalFields, '#a5b4fc'],
      ['Indexes', I.total_indexes, '#fbbf24'],
      ['References', totalRefs, '#34d399'],
    ].map(([l,v,c])=>`<div class="mdb-stat" style="background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.04);border-radius:10px;padding:10px;">
      <div class="mdb-stat-val" style="color:${c};">${v}</div><div class="mdb-stat-label">${l}</div></div>`).join('');
  }

  // Collections
  const collsEl = document.getElementById('mdb-collections-section');
  if (collsEl && colls.length) {
    let h = '<div class="mdb-section-title"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>Collections</div>';
    for (const c of colls) {
      const typeBadges = Object.entries(c.type_counts).map(([t,n])=>`<span class="mdb-badge mdb-badge-type">${t} &times;${n}</span>`).join('');
      const refBadges = c.references.map(r=>`<span class="mdb-badge mdb-badge-ref">&rarr; ${r.target}</span>`).join('');
      const embedBadges = c.embeds.map(e=>`<span class="mdb-badge mdb-badge-embed">&laquo; ${e.name} (${e.field_count}f)</span>`).join('');
      const tsBadge = c.is_time_series ? '<span class="mdb-badge mdb-badge-ts">time-series</span>' : '';
      h += `<div class="mdb-card">
        <div class="mdb-coll-name">${esc(c.name)}</div>
        <div class="mdb-coll-sub">${esc(c.collection)} &middot; ${c.field_count} fields</div>
        ${c.description ? '<div style="font-size:10px;color:#71717a;margin-top:4px;">'+esc(c.description)+'</div>' : ''}
        <div style="margin-top:6px;display:flex;flex-wrap:wrap;gap:2px;">${typeBadges}${refBadges}${embedBadges}${tsBadge}</div>
      </div>`;
    }
    collsEl.innerHTML = h;
  }

  // Indexes
  const idxEl = document.getElementById('mdb-indexes-section');
  if (idxEl) {
    let h = '<div class="mdb-section-title"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><path d="M4 6h16M4 12h10M4 18h6"/></svg>Indexes</div>';
    for (const c of colls) {
      const allIdx = [...c.explicit_indexes, ...c.implicit_indexes];
      if (c.esr_index) allIdx.push(c.esr_index);
      if (!allIdx.length) continue;
      h += '<div style="margin-bottom:12px;"><div style="font-size:11px;font-weight:600;color:#a1a1aa;margin-bottom:4px;">'+c.collection+'</div>';
      for (const idx of allIdx) {
        const badgeClass = idx.source === 'esr' ? 'mdb-idx-esr' : idx.source === 'explicit' ? 'mdb-idx-explicit' : 'mdb-idx-implicit';
        const label = idx.source === 'esr' ? 'ESR' : idx.source === 'explicit' ? 'DEF' : 'AUTO';
        let keysHtml;
        if (idx.parts) {
          keysHtml = idx.parts.map(p => {
            const cls = p.role === 'E' ? 'mdb-esr-e' : p.role === 'S' ? 'mdb-esr-s' : 'mdb-esr-r';
            return '<span class="'+cls+'">'+p.role+'</span>:'+p.field;
          }).join(' &rarr; ');
        } else {
          keysHtml = Object.entries(idx.keys).map(([k,v])=>k+':'+(v===1?'1':v===-1?'-1':v)).join(', ');
        }
        h += `<div class="mdb-idx">
          <span class="mdb-idx-badge ${badgeClass}">${label}</span>
          <div>
            <div class="mdb-idx-keys">${keysHtml}${idx.unique?' <span style="color:#f87171;font-size:9px;">UNIQUE</span>':''}${idx.ttl?' <span style="color:#fbbf24;font-size:9px;">TTL:'+idx.ttl+'s</span>':''}</div>
            <div class="mdb-idx-name">${idx.name}</div>
            <div class="mdb-idx-rationale">${idx.rationale}</div>
          </div>
        </div>`;
      }
      h += '</div>';
    }
    idxEl.innerHTML = h;
  }

  // Design rationale
  const ratEl = document.getElementById('mdb-rationale-section');
  if (ratEl && I.rationale.length) {
    const iconMap = {
      embed: '<div class="mdb-rationale-icon mdb-ri-embed" style="color:#34d399;">&#x2B9E;</div>',
      ref: '<div class="mdb-rationale-icon mdb-ri-ref" style="color:#fbbf24;">&#x2192;</div>',
      index: '<div class="mdb-rationale-icon mdb-ri-index" style="color:#00ED64;">&#x2261;</div>',
      auth: '<div class="mdb-rationale-icon mdb-ri-auth" style="color:#a5b4fc;">&#x26BF;</div>',
      schema: '<div class="mdb-rationale-icon mdb-ri-schema" style="color:#a78bfa;">&#x2714;</div>',
      ts: '<div class="mdb-rationale-icon mdb-ri-ts" style="color:#f472b6;">&#x23F1;</div>',
    };
    let h = '<div class="mdb-section-title"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><path d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3"/><circle cx="12" cy="12" r="10"/><path d="M12 17h.01"/></svg>Design Rationale</div>';
    for (const r of I.rationale) {
      h += `<div class="mdb-rationale-item">${iconMap[r.icon]||''}<div>${r.text}</div></div>`;
    }
    ratEl.innerHTML = h;
  }

  // Schema validation
  const schEl = document.getElementById('mdb-schema-section');
  if (schEl) {
    let h = '<div class="mdb-section-title"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>$jsonSchema Validation</div>';
    for (const c of colls) {
      if (!c.validation_rules.length) continue;
      h += '<div style="margin-bottom:10px;"><div style="font-size:11px;font-weight:600;color:#a1a1aa;margin-bottom:4px;">'+c.collection;
      if (c.required_fields.length) h += ' <span style="font-size:9px;color:#52525b;font-weight:400;">('+c.required_fields.length+' required)</span>';
      h += '</div>';
      for (const r of c.validation_rules) {
        let extra = '';
        if (r.enum) extra += ' enum:['+r.enum.map(esc).join(',')+']';
        if (r.maxLength) extra += ' max:'+r.maxLength;
        if (r.pattern) extra += ' /'+esc(r.pattern)+'/';
        if (r.minimum!=null) extra += ' &ge;'+r.minimum;
        if (r.maximum!=null) extra += ' &le;'+r.maximum;
        const req = c.required_fields.includes(r.field);
        h += `<div class="mdb-schema-row">
          <span class="mdb-schema-field">${req?'<b>'+r.field+'</b>':r.field}</span>
          <span><span class="mdb-schema-bson">${r.bsonType}</span>${extra?'<span class="mdb-schema-constraint">'+extra+'</span>':''}</span>
        </div>`;
      }
      h += '</div>';
    }
    schEl.innerHTML = h;
  }

  // Setup scripts
  const scrEl = document.getElementById('mdb-scripts-section');
  if (scrEl) {
    const scripts = [
      {file:'00-setup.js',      desc:'Creates collections (regular + time-series)', icon:'&#x25B6;', color:'#34d399'},
      {file:'01-validation.js',  desc:'Applies $jsonSchema validation rules',        icon:'&#x2714;', color:'#a78bfa'},
      {file:'02-indexes.js',     desc:'Creates all indexes (explicit, ESR, implicit)',icon:'&#x2261;', color:'#00ED64'},
      {file:'03-seed.js',        desc:'Inserts sample data into collections',         icon:'&#x2736;', color:'#fbbf24'},
    ];
    let h = '<div class="mdb-section-title"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><path d="M8 9l3 3-3 3"/><path d="M13 15h3"/><rect x="3" y="3" width="18" height="18" rx="2"/></svg>Setup Scripts</div>';
    h += '<div style="font-size:10px;color:#71717a;line-height:1.5;margin-bottom:12px;">Generated <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:9px;color:#00ED64;">mongosh</code>-compatible JavaScript in <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:9px;color:#a1a1aa;">mongo-init/</code> &mdash; auto-run via Docker or execute manually.</div>';

    h += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;">';
    for (const s of scripts) {
      h += `<div class="mdb-card" style="display:flex;align-items:flex-start;gap:8px;">
        <div style="width:20px;height:20px;border-radius:5px;background:rgba(0,237,100,0.08);border:1px solid rgba(0,237,100,0.2);display:flex;align-items:center;justify-content:center;font-size:9px;color:${s.color};flex-shrink:0;">${s.icon}</div>
        <div><div style="font-size:10px;font-family:monospace;color:#e4e4e7;">${s.file}</div>
        <div style="font-size:9px;color:#52525b;margin-top:1px;">${s.desc}</div></div>
      </div>`;
    }
    h += '</div>';

    h += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">';

    h += '<div class="mdb-card">';
    h += '<div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">';
    h += '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="2"/><path d="M7 10h10M7 14h6"/></svg>';
    h += '<span style="font-size:10px;font-weight:600;color:#38bdf8;">Docker Auto-Init</span></div>';
    h += '<div style="font-size:9px;color:#71717a;line-height:1.5;">Mounted to <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:8px;color:#a1a1aa;">/docker-entrypoint-initdb.d/</code><br>Runs in alphabetical order on first <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:8px;color:#a1a1aa;">docker compose up</code>. Fully idempotent.</div>';
    h += '</div>';

    h += '<div class="mdb-card">';
    h += '<div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">';
    h += '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>';
    h += '<span style="font-size:10px;font-weight:600;color:#fbbf24;">Why mongosh + JS?</span></div>';
    h += '<div style="font-size:9px;color:#71717a;line-height:1.6;">Built on <b style="color:#a1a1aa;">Node.js</b>: ES6+, <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:8px;color:#a5b4fc;">async/await</code>, <code style="background:rgba(255,255,255,0.06);padding:1px 4px;border-radius:3px;font-size:8px;color:#a5b4fc;">require()</code> for NPM modules. Scripts are idempotent with try/catch.</div>';
    h += '</div>';

    h += '</div>';

    h += '<div class="mdb-card" style="margin-top:10px;">';
    h += '<div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">';
    h += '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#00ED64" stroke-width="2"><path d="M8 9l3 3-3 3"/><path d="M13 15h3"/></svg>';
    h += '<span style="font-size:10px;font-weight:600;color:#00ED64;">Manual via mongosh</span></div>';
    h += '<div style="background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.04);border-radius:6px;padding:8px 10px;font-family:monospace;font-size:9px;color:#a1a1aa;line-height:1.7;overflow-x:auto;">';
    h += '<span style="color:#52525b;"># Run all init scripts</span><br>';
    h += '<span style="color:#00ED64;">mongosh</span> <span style="color:#fbbf24;">"mongodb://localhost:27017/mydb"</span> mongo-init/00-setup.js<br>';
    h += '<span style="color:#00ED64;">mongosh</span> <span style="color:#fbbf24;">"mongodb://localhost:27017/mydb"</span> mongo-init/01-validation.js<br>';
    h += '<span style="color:#00ED64;">mongosh</span> <span style="color:#fbbf24;">"mongodb://localhost:27017/mydb"</span> mongo-init/02-indexes.js<br>';
    h += '<span style="color:#00ED64;">mongosh</span> <span style="color:#fbbf24;">"mongodb://localhost:27017/mydb"</span> mongo-init/03-seed.js';
    h += '</div></div>';

    scrEl.innerHTML = h;
  }
})();
</script>
""".replace("__MDB_INSIGHTS__", insights_json)

"""Static HTML for the AppSpec Studio landing page."""

from __future__ import annotations

import html

HTML = r"""<!DOCTYPE html>
<html lang="en" class="h-full">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AppSpec</title>
<script src="https://cdn.tailwindcss.com"></script>
<script>
tailwind.config = {
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: { sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'] },
      colors: {
        surface:   { DEFAULT: '#0c0c0f', 50: '#111114', 100: '#16161a', 200: '#1c1c21', 300: '#24242b' },
        accent:    { DEFAULT: '#6366f1', dim: '#4f46e5', bright: '#818cf8', glow: 'rgba(99,102,241,0.15)' },
        mint:      { DEFAULT: '#34d399', dim: '#059669', glow: 'rgba(52,211,153,0.12)' },
      },
      animation: {
        'fade-in':     'fadeIn 0.5s ease-out',
        'fade-up':     'fadeUp 0.5s ease-out',
        'slide-right': 'slideRight 0.4s ease-out',
        'scale-in':    'scaleIn 0.3s ease-out',
        'glow-pulse':  'glowPulse 2s ease-in-out infinite',
        'dot-pulse':   'dotPulse 1.2s ease-in-out infinite',
        'shimmer':     'shimmer 2s linear infinite',
      },
      keyframes: {
        fadeIn:     { from: { opacity: '0' }, to: { opacity: '1' } },
        fadeUp:     { from: { opacity: '0', transform: 'translateY(12px)' }, to: { opacity: '1', transform: 'translateY(0)' } },
        slideRight: { from: { opacity: '0', transform: 'translateX(-8px)' }, to: { opacity: '1', transform: 'translateX(0)' } },
        scaleIn:    { from: { opacity: '0', transform: 'scale(0.95)' }, to: { opacity: '1', transform: 'scale(1)' } },
        glowPulse:  { '0%,100%': { opacity: '0.4' }, '50%': { opacity: '1' } },
        dotPulse:   { '0%,100%': { opacity: '0.3', transform: 'scale(0.85)' }, '50%': { opacity: '1', transform: 'scale(1)' } },
        shimmer:    { from: { backgroundPosition: '200% 0' }, to: { backgroundPosition: '-200% 0' } },
      }
    }
  }
}
</script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/themes/prism-tomorrow.min.css">
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/prism.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-python.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-javascript.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-typescript.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-json.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-sql.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-yaml.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-bash.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/prism/1.29.0/components/prism-docker.min.js"></script>
<!--MSTASH_EMBED-->
<style>
  html { scroll-behavior: smooth; }
  *, *::before, *::after { box-sizing: border-box; }

  ::selection { background: rgba(99,102,241,0.3); color: #e2e8f0; }

  pre[class*="language-"] { margin:0; border-radius:0; font-size:0.78rem; background: #0c0c0f !important; }
  code[class*="language-"] { font-family: 'JetBrains Mono', 'Fira Code', 'SF Mono', monospace; }

  .modal-open { overflow:hidden; }

  /* Stack cards — selected state must POP */
  .stack-card .peer:checked ~ div {
    background: rgba(99, 102, 241, 0.12) !important;
    border-color: rgba(129, 140, 248, 0.5) !important;
    box-shadow: 0 0 0 1px rgba(129, 140, 248, 0.3), 0 4px 20px rgba(99, 102, 241, 0.15) !important;
  }
  .stack-card.db-card .peer:checked ~ div {
    background: rgba(52, 211, 153, 0.10) !important;
    border-color: rgba(52, 211, 153, 0.5) !important;
    box-shadow: 0 0 0 1px rgba(52, 211, 153, 0.25), 0 4px 20px rgba(52, 211, 153, 0.12) !important;
  }
  .stack-card .peer:not(:checked) ~ div {
    opacity: 0.55;
  }
  .stack-card .peer:not(:checked) ~ div:hover {
    opacity: 0.8;
  }
  .stack-card .check-mark { display: none; }
  .stack-card .peer:checked ~ div .check-mark { display: flex; }

  /* Glass card effect */
  .glass { background: rgba(17,17,20,0.7); backdrop-filter: blur(16px); border: 1px solid rgba(255,255,255,0.05); }

  /* Floating help button */
  .help-fab {
    position: fixed; bottom: 24px; right: 24px; z-index: 40;
    width: 48px; height: 48px; border-radius: 50%;
    background: linear-gradient(135deg, #818cf8 0%, #34d399 100%);
    border: none; cursor: pointer; display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 20px rgba(99,102,241,0.35), 0 0 0 0 rgba(99,102,241,0);
    transition: transform 0.2s, box-shadow 0.3s;
  }
  .help-fab:hover { transform: scale(1.1); box-shadow: 0 6px 28px rgba(99,102,241,0.5), 0 0 0 6px rgba(99,102,241,0.08); }
  .help-fab:active { transform: scale(0.95); }
  .help-fab svg { width: 22px; height: 22px; color: #111114; }
  .help-fab.open { border-radius: 14px; }

  .help-panel {
    position: fixed; bottom: 84px; right: 24px; z-index: 39;
    width: 380px; max-height: 70vh; overflow-y: auto;
    background: rgba(17,17,20,0.92); backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.06); border-radius: 16px;
    box-shadow: 0 20px 60px rgba(0,0,0,0.5);
    transform: translateY(12px) scale(0.95); opacity: 0; pointer-events: none;
    transition: transform 0.25s cubic-bezier(0.4,0,0.2,1), opacity 0.2s;
  }
  .help-panel.visible { transform: translateY(0) scale(1); opacity: 1; pointer-events: auto; }

  /* Subtle noise texture */
  body::before {
    content: ''; position: fixed; inset: 0; z-index: -1; opacity: 0.03;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E");
  }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #2e2e36; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #3f3f46; }

  /* Textarea glow */
  textarea:focus { box-shadow: 0 0 0 2px rgba(99,102,241,0.2), 0 0 24px rgba(99,102,241,0.06); }

  /* Button press */
  .btn-press:active { transform: scale(0.97); }
  .plan-input { width:100%; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.08); border-radius:0.5rem; padding:0.375rem 0.625rem; font-size:12px; color:#e4e4e7; transition:border-color .15s ease; }
  .plan-input:focus { outline:none; border-color:rgba(99,102,241,0.55); }
  .plan-input:disabled { opacity:.35; }
  select.plan-input option { background:#18181b; }
  .plan-label { font-size:10px; font-weight:600; color:#71717a; text-transform:uppercase; letter-spacing:.08em; }

  /* Gradient text */
  .grad-text { background: linear-gradient(135deg, #818cf8, #34d399); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }

  /* Generation mood — subtle only */
  .btn-generating {
    box-shadow: 0 0 0 1px rgba(129, 140, 248, 0.25), 0 4px 16px rgba(99, 102, 241, 0.2);
  }

  .scroll-progress-wrap {
    position: fixed; top: 0; left: 0; right: 0; height: 2px; z-index: 60;
    background: rgba(255,255,255,0.04);
  }
  .scroll-progress-bar {
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #818cf8, #6366f1, #34d399);
    box-shadow: 0 0 12px rgba(99,102,241,0.45);
    transition: width 120ms linear;
  }

  .reveal {
    opacity: 0;
    transform: translateY(18px) scale(0.99);
    transition: opacity 700ms cubic-bezier(0.2, 0.65, 0.2, 1), transform 700ms cubic-bezier(0.2, 0.65, 0.2, 1);
  }
  .reveal.visible {
    opacity: 1;
    transform: translateY(0) scale(1);
  }

</style>
</head>
<body class="h-full bg-surface text-zinc-300 font-sans dark">
<div class="scroll-progress-wrap"><div id="scroll-progress" class="scroll-progress-bar"></div></div>

<div class="min-h-full flex flex-col">

  <!-- ═══ Header ═══ -->
  <header class="border-b border-white/[0.04] bg-surface/80 backdrop-blur-xl sticky top-0 z-40">
    <div class="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
      <div class="flex items-center gap-3">
        <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-accent to-mint flex items-center justify-center">
          <svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
        </div>
        <div>
          <h1 class="text-base font-semibold text-zinc-100 tracking-tight">AppSpec</h1>
          <p class="text-[11px] text-zinc-500 leading-tight">The Document Model for AI Code Generation</p>
        </div>
      </div>
      <div class="flex items-center gap-3">
        <div id="gen-counter" class="hidden items-center gap-1.5 px-2.5 py-1 rounded-lg bg-accent/10 border border-accent/20">
          <svg class="w-3 h-3 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
          <span id="gen-counter-value" class="text-[11px] font-bold text-accent-bright tabular-nums"></span>
          <span class="text-[10px] text-zinc-500">apps generated</span>
        </div>
        <div id="account-area" class="hidden items-center gap-2">
          <button id="signin-btn" onclick="openAuthModal('login')"
            class="btn-press text-[11px] font-semibold px-3 py-1.5 rounded-lg bg-accent/15 border border-accent/30 text-accent-bright hover:bg-accent/25 transition-colors">Sign in</button>
          <div id="account-menu" class="hidden items-center gap-2">
            <button onclick="openMyApps()"
              class="btn-press text-[11px] font-semibold px-3 py-1.5 rounded-lg bg-white/[0.04] border border-white/[0.08] text-zinc-200 hover:bg-white/[0.08] transition-colors">My Apps</button>
            <span id="account-label" class="hidden sm:inline text-[11px] text-zinc-500 max-w-[140px] truncate"></span>
            <button onclick="signOut()" class="text-[11px] text-zinc-500 hover:text-zinc-200 transition-colors">Sign out</button>
          </div>
        </div>
        <a href="https://github.com/ranfysvalle02/app-spec" target="_blank" class="text-zinc-500 hover:text-zinc-300 transition-colors">
          <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/></svg>
        </a>
      </div>
    </div>
  </header>

  <main class="flex-1 max-w-4xl mx-auto w-full px-6 py-8 space-y-6">

    <!-- ═══ Hero / Value Prop ═══ -->
    <section id="hero-section" class="animate-fade-in reveal visible">
      <!-- Collapsed bar (hidden initially, shown after generate) -->
      <div id="hero-collapsed" class="hidden cursor-pointer" onclick="toggleHero()">
        <div class="glass rounded-xl px-4 py-2.5 flex items-center justify-between hover:border-white/[0.08] transition-all duration-300 group">
          <div class="flex items-center gap-2.5">
            <div class="w-5 h-5 rounded bg-gradient-to-br from-accent/30 to-mint/30 flex items-center justify-center shrink-0">
              <svg class="w-3 h-3 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
            </div>
            <span class="text-xs text-zinc-400">Every application is a <span class="text-zinc-300 font-medium">document</span></span>
          </div>
          <div class="flex items-center gap-1.5 text-[10px] text-zinc-600 group-hover:text-zinc-400 transition-colors">
            <span>What is AppSpec?</span>
            <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>
          </div>
        </div>
      </div>

      <!-- Full hero (shown initially) -->
      <div id="hero-full" class="glass rounded-2xl p-8 relative overflow-hidden transition-all duration-500">
        <div class="absolute -top-24 -right-24 w-56 h-56 bg-accent/10 rounded-full blur-3xl pointer-events-none"></div>
        <div class="absolute -bottom-16 -left-16 w-40 h-40 bg-mint/10 rounded-full blur-3xl pointer-events-none"></div>
        <div class="relative">
          <h2 class="text-2xl font-bold text-zinc-100 tracking-tight">Every application is a <span class="grad-text">document</span></h2>
          <p class="text-sm text-zinc-400 mt-3 max-w-2xl leading-relaxed">
            Custom apps are naturally flexible and nested &mdash; entities, relationships, endpoints, auth
            rules &mdash; each shaped differently. That's a document. When AI generates this structured
            spec instead of raw code, there's nothing left to hallucinate. No phantom imports. No invented
            dependencies. Just a validated document that compiles into production-ready code for any stack.
          </p>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-8">
            <div class="p-4 rounded-xl bg-white/[0.03] border border-white/[0.05] hover:bg-white/[0.05] transition-colors group">
              <div class="w-8 h-8 rounded-lg bg-accent/10 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform duration-300">
                <svg class="w-4 h-4 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
              </div>
              <h3 class="text-sm font-medium text-zinc-200">Describe, Don't Code</h3>
              <p class="text-xs text-zinc-500 mt-1.5 leading-relaxed">The AI designs your application as a rich JSON document &mdash; data models, relationships, endpoints. Structure it can reason about, not syntax it can fumble.</p>
            </div>
            <div class="p-4 rounded-xl bg-white/[0.03] border border-white/[0.05] hover:bg-white/[0.05] transition-colors group">
              <div class="w-8 h-8 rounded-lg bg-mint/10 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform duration-300">
                <svg class="w-4 h-4 text-mint" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/></svg>
              </div>
              <h3 class="text-sm font-medium text-zinc-200">Compile, Don't Hope</h3>
              <p class="text-xs text-zinc-500 mt-1.5 leading-relaxed">Deterministic templates transform the spec into production code with pinned versions, auth patterns, and security practices. Same input, same output. Every time.</p>
            </div>
            <div class="p-4 rounded-xl bg-white/[0.03] border border-white/[0.05] hover:bg-white/[0.05] transition-colors group">
              <div class="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center mb-3 group-hover:scale-110 transition-transform duration-300">
                <svg class="w-4 h-4 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"/></svg>
              </div>
              <h3 class="text-sm font-medium text-zinc-200">One Spec, Any Stack</h3>
              <p class="text-xs text-zinc-500 mt-1.5 leading-relaxed">The same document targets Python or TypeScript, MongoDB or PostgreSQL. Your application definition outlives any framework decision.</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ═══ Prompt ═══ -->
    <section id="prompt-section" class="glass rounded-2xl p-6 animate-fade-up reveal visible transition-opacity duration-300" style="animation-delay: 0.1s">
      <label for="prompt" class="block text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-3">Describe your app</label>
      <textarea id="prompt" rows="2" placeholder="A veterinary clinic to manage pet owners, patients, and appointments..."
        class="w-full rounded-xl bg-surface-200/80 border border-white/[0.06] px-4 py-3.5 text-sm text-zinc-200 placeholder-zinc-600 focus:border-accent/40 outline-none resize-none transition-all duration-300"></textarea>
      <div class="mt-3 flex flex-wrap gap-2" id="idea-chips">
        <span class="text-[10px] text-zinc-600 self-center mr-1">Try:</span>
      </div>
    </section>

    <!-- ═══ Stack Builder ═══ -->
    <section class="animate-fade-up reveal visible relative overflow-hidden" style="animation-delay: 0.15s">
      <div class="grid grid-cols-2 gap-3">

        <!-- Language column -->
        <div class="space-y-2">
          <div class="text-[10px] font-bold text-zinc-600 uppercase tracking-[0.2em] px-1 mb-1">Language</div>

          <label class="stack-card group cursor-pointer block">
            <input type="radio" name="stack" value="python-fastapi" checked class="hidden peer">
            <div class="glass rounded-xl p-4 border border-white/[0.06] transition-all duration-300 relative">
              <div class="check-mark absolute top-3 right-3 w-5 h-5 rounded-full bg-accent items-center justify-center">
                <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-lg bg-white/[0.06] flex items-center justify-center shrink-0">
                  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" alt="Python" class="w-7 h-7">
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-bold text-zinc-100">Python</div>
                  <div class="text-[11px] text-zinc-500">FastAPI + Pydantic + async</div>
                </div>
              </div>
            </div>
          </label>

          <label class="stack-card group cursor-pointer block">
            <input type="radio" name="stack" value="typescript-express" class="hidden peer">
            <div class="glass rounded-xl p-4 border border-white/[0.06] transition-all duration-300 relative">
              <div class="check-mark absolute top-3 right-3 w-5 h-5 rounded-full bg-accent items-center justify-center">
                <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-lg bg-white/[0.06] flex items-center justify-center shrink-0">
                  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/typescript/typescript-original.svg" alt="TypeScript" class="w-7 h-7 rounded">
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-bold text-zinc-100">TypeScript</div>
                  <div class="text-[11px] text-zinc-500">Express + strict types</div>
                </div>
              </div>
            </div>
          </label>

          <label class="stack-card group cursor-pointer block">
            <input type="radio" name="stack" value="static-mstash" class="hidden peer">
            <div class="glass rounded-xl p-4 border border-white/[0.06] transition-all duration-300 relative">
              <div class="check-mark absolute top-3 right-3 w-5 h-5 rounded-full bg-accent items-center justify-center">
                <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-lg bg-white/[0.06] flex items-center justify-center shrink-0">
                  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/html5/html5-original.svg" alt="Static" class="w-7 h-7">
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-bold text-zinc-100">Static + m-stash</div>
                  <div class="text-[11px] text-zinc-500">No backend &middot; sign-in via m-stash</div>
                </div>
              </div>
            </div>
          </label>
        </div>

        <!-- Database column -->
        <div id="db-column" class="space-y-2 transition-opacity duration-300">
          <div class="text-[10px] font-bold text-zinc-600 uppercase tracking-[0.2em] px-1 mb-1">Database</div>

          <label class="stack-card db-card group cursor-pointer block">
            <input type="radio" name="engine" value="mongodb" checked class="hidden peer">
            <div class="glass rounded-xl p-4 border border-white/[0.06] transition-all duration-300 relative">
              <div class="check-mark absolute top-3 right-3 w-5 h-5 rounded-full bg-mint items-center justify-center">
                <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-lg bg-white/[0.06] flex items-center justify-center shrink-0">
                  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mongodb/mongodb-original.svg" alt="MongoDB" class="w-7 h-7">
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-bold text-zinc-100">MongoDB</div>
                  <div class="text-[11px] text-zinc-500">Document model &middot; flexible schema</div>
                </div>
              </div>
            </div>
          </label>

          <label class="stack-card db-card group cursor-pointer block">
            <input type="radio" name="engine" value="postgresql" class="hidden peer">
            <div class="glass rounded-xl p-4 border border-white/[0.06] transition-all duration-300 relative">
              <div class="check-mark absolute top-3 right-3 w-5 h-5 rounded-full bg-mint items-center justify-center">
                <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-lg bg-white/[0.06] flex items-center justify-center shrink-0">
                  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/postgresql/postgresql-original.svg" alt="PostgreSQL" class="w-7 h-7">
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-bold text-zinc-100">PostgreSQL</div>
                  <div class="text-[11px] text-zinc-500">Relational &middot; SQL &middot; ACID</div>
                </div>
              </div>
            </div>
          </label>
        </div>

      </div>

      <!-- ─ Generate bar ─ -->
      <div class="mt-4 flex items-center gap-3">
        <div id="recipe-bar" class="flex-1 glass rounded-xl px-4 py-3 flex items-center gap-3 overflow-hidden">
          <div class="flex items-center gap-2 text-xs">
            <span class="inline-block w-1.5 h-1.5 rounded-full bg-accent animate-glow-pulse shrink-0"></span>
            <span id="recipe-lang" class="text-zinc-300 font-medium">Python + FastAPI</span>
            <svg class="w-3 h-3 text-zinc-600 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/></svg>
            <span class="text-[10px] text-zinc-500 font-mono">AppSpec JSON</span>
            <svg class="w-3 h-3 text-zinc-600 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/></svg>
            <span id="recipe-db" class="text-zinc-300 font-medium">MongoDB</span>
          </div>
        </div>
        <label class="flex items-center gap-2 text-[11px] text-zinc-400 shrink-0 cursor-pointer select-none"
          title="Generate a short plan first so you can check and edit it before the full build">
          <input id="review-plan-toggle" type="checkbox" checked class="accent-indigo-500 w-3.5 h-3.5">
          Review plan first
        </label>
        <button id="generate-btn" onclick="startGeneration()"
          class="btn-press relative group bg-gradient-to-r from-accent to-indigo-500 hover:from-accent-dim hover:to-indigo-600 text-white text-sm font-semibold px-7 py-3 rounded-xl transition-all duration-300 shadow-lg shadow-accent/20 hover:shadow-accent/30 disabled:opacity-40 disabled:cursor-not-allowed disabled:shadow-none shrink-0">
          <span id="btn-text" class="relative z-10">Generate</span>
          <div class="absolute inset-0 rounded-xl bg-gradient-to-r from-accent-bright to-indigo-400 opacity-0 group-hover:opacity-20 transition-opacity duration-300"></div>
        </button>
      </div>
    </section>

    <!-- ═══ Generation Mood Bar ═══ -->
    <section id="generation-stage" class="hidden glass rounded-xl px-4 py-3 animate-fade-up reveal">
      <div class="flex items-center justify-between gap-3 mb-2">
        <div class="text-xs font-medium text-zinc-300" id="gen-stage-text">Warming up the AI engine...</div>
        <div class="text-[10px] text-zinc-500 font-mono tabular-nums" id="gen-stage-percent">0%</div>
      </div>
      <div class="h-1.5 rounded-full bg-white/[0.05] overflow-hidden">
        <div id="gen-progress" class="h-full rounded-full bg-gradient-to-r from-accent to-mint transition-all duration-500 ease-out" style="width: 0%"></div>
      </div>
    </section>

    <!-- ═══ Pipeline ═══ -->
    <section id="pipeline-section" class="hidden space-y-3 reveal">
      <h2 class="text-[11px] font-semibold text-zinc-500 uppercase tracking-widest">Pipeline</h2>
      <div id="pipeline-steps" class="space-y-2"></div>
    </section>

    <!-- ═══ Plan review ═══ -->
    <section id="plan-section" class="hidden animate-fade-up">
      <div class="glass rounded-2xl p-5 space-y-4">
        <div class="flex items-start justify-between gap-3">
          <div>
            <h2 class="text-sm font-bold text-zinc-100">Review the plan</h2>
            <p class="text-[11px] text-zinc-500 mt-0.5">Edit anything, then build. The spec, sample data, and code will follow this plan exactly.</p>
          </div>
          <span id="plan-stats" class="text-[10px] text-zinc-500 font-mono tabular-nums shrink-0 mt-1"></span>
        </div>

        <div class="grid sm:grid-cols-3 gap-3">
          <label class="block space-y-1"><span class="plan-label">App name</span>
            <input id="plan-app-name" class="plan-input" maxlength="80"></label>
          <label class="block space-y-1"><span class="plan-label">Slug</span>
            <input id="plan-slug" class="plan-input font-mono" maxlength="60" placeholder="kebab-case"></label>
          <div class="space-y-1">
            <label class="flex items-center gap-2 plan-label cursor-pointer">
              <input id="plan-auth" type="checkbox" class="accent-indigo-500 w-3 h-3"> Sign-in &amp; roles
            </label>
            <input id="plan-roles" class="plan-input font-mono" placeholder="admin, member">
          </div>
        </div>
        <label class="block space-y-1"><span class="plan-label">Summary</span>
          <textarea id="plan-summary" rows="2" maxlength="400" class="plan-input resize-y"></textarea></label>

        <div class="space-y-1">
          <div class="plan-label">Entities</div>
          <div id="plan-entities" class="space-y-3"></div>
          <button type="button" onclick="addPlanEntity()"
            class="text-[11px] font-semibold text-accent-bright hover:text-white transition-colors mt-1">+ Add entity</button>
        </div>

        <label class="block space-y-1"><span class="plan-label">Notes &amp; extra requirements <span class="normal-case font-normal text-zinc-600">(one per line)</span></span>
          <textarea id="plan-notes" rows="2" class="plan-input resize-y" placeholder="e.g. Appointments are 30 minutes long"></textarea></label>

        <div id="plan-errors" class="hidden text-[11px] text-red-300 bg-red-500/[0.06] border border-red-500/20 rounded-lg px-3 py-2"></div>

        <div class="flex flex-wrap items-center justify-end gap-2 pt-1">
          <button type="button" onclick="discardPlan()"
            class="text-[11px] text-zinc-500 hover:text-zinc-300 px-2 py-1.5 transition-colors">Start over</button>
          <button type="button" onclick="regeneratePlan()"
            class="btn-press text-[11px] font-semibold px-3 py-1.5 rounded-lg border border-white/[0.08] text-zinc-300 hover:bg-white/[0.05] transition-colors">Regenerate plan</button>
          <button type="button" id="plan-build-btn" onclick="buildFromPlan()"
            class="btn-press text-xs font-semibold px-4 py-2 rounded-lg bg-gradient-to-r from-accent to-indigo-500 text-white shadow-lg shadow-accent/20 disabled:opacity-40">Build app</button>
        </div>
        <datalist id="plan-collections"></datalist>
      </div>
    </section>

    <!-- ═══ Results ═══ -->
    <section id="actions-section" class="hidden animate-fade-up reveal">
      <div class="glass rounded-2xl p-5 space-y-4">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-lg bg-mint/15 flex items-center justify-center shrink-0">
            <svg class="w-4 h-4 text-mint" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
          </div>
          <div>
            <div class="text-sm font-bold text-zinc-100">Your app is ready</div>
            <div class="flex items-center gap-2">
              <span id="file-count-label" class="text-[11px] text-zinc-500">0 files generated</span>
              <span id="llm-cost-badge" class="hidden text-[10px] px-1.5 py-0.5 rounded-md bg-mint/10 border border-mint/20 text-zinc-400 tabular-nums"></span>
            </div>
          </div>
        </div>

        <div class="grid grid-cols-3 gap-2">
          <button onclick="openSpecModal()"
            class="btn-press group rounded-xl border border-white/[0.06] bg-white/[0.03] hover:bg-accent/10 hover:border-accent/30 p-3.5 text-left transition-all duration-200">
            <div class="flex items-center gap-2 mb-1.5">
              <span class="text-[10px] font-bold text-accent-bright bg-accent/15 w-5 h-5 rounded-full flex items-center justify-center shrink-0">1</span>
              <span class="text-xs font-semibold text-zinc-200 group-hover:text-accent-bright transition-colors">View AppSpec</span>
            </div>
            <div class="text-[10px] text-zinc-500 leading-relaxed">Inspect the JSON document that defines your entire app</div>
          </button>

          <button onclick="openPreview()"
            class="btn-press group rounded-xl border border-white/[0.06] bg-white/[0.03] hover:bg-accent/10 hover:border-accent/30 p-3.5 text-left transition-all duration-200">
            <div class="flex items-center gap-2 mb-1.5">
              <span class="text-[10px] font-bold text-accent-bright bg-accent/15 w-5 h-5 rounded-full flex items-center justify-center shrink-0">2</span>
              <span class="text-xs font-semibold text-zinc-200 group-hover:text-accent-bright transition-colors">Preview App</span>
            </div>
            <div class="text-[10px] text-zinc-500 leading-relaxed">Live interactive preview with sample data in your browser</div>
          </button>

          <a id="download-btn" href="#"
            class="btn-press group rounded-xl border border-white/[0.06] bg-white/[0.03] hover:bg-mint/10 hover:border-mint/30 p-3.5 text-left transition-all duration-200 block">
            <div class="flex items-center gap-2 mb-1.5">
              <span class="text-[10px] font-bold text-mint bg-mint/15 w-5 h-5 rounded-full flex items-center justify-center shrink-0">3</span>
              <span class="text-xs font-semibold text-zinc-200 group-hover:text-mint transition-colors">Download .zip</span>
            </div>
            <div id="download-sub" class="text-[10px] text-zinc-500 leading-relaxed">Get the complete project &mdash; <span class="font-mono">docker compose up</span> and go</div>
          </a>
        </div>

        <div id="edit-plan-row" class="hidden items-center justify-between gap-3 pt-3 border-t border-white/[0.04]">
          <div class="text-[11px] text-zinc-500">Want different entities or fields? Change the plan and rebuild.</div>
          <button onclick="editPlanAndRebuild()"
            class="btn-press shrink-0 text-[11px] font-semibold px-3 py-1.5 rounded-lg bg-accent/15 border border-accent/30 text-accent-bright hover:bg-accent/25 transition-colors">Edit plan &amp; rebuild</button>
        </div>

        <div id="save-row" class="hidden items-center justify-between gap-3 pt-3 border-t border-white/[0.04]">
          <div id="save-status" class="text-[11px] text-zinc-500">Save this app to your account to reopen it later &mdash; no LLM call needed.</div>
          <button id="save-btn" onclick="saveCurrentApp()"
            class="btn-press shrink-0 text-[11px] font-semibold px-3 py-1.5 rounded-lg bg-mint/15 border border-mint/30 text-mint hover:bg-mint/25 transition-colors disabled:opacity-50 disabled:cursor-not-allowed">Save to My Apps</button>
        </div>
      </div>
    </section>

  </main>

  <!-- ═══ Footer ═══ -->
  <footer class="border-t border-white/[0.04] mt-auto">
    <div class="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
      <span class="text-[11px] text-zinc-600">AppSpec &mdash; AI for creativity, templates for control</span>
      <div class="flex items-center gap-1 text-[11px] text-zinc-600">
        <span class="inline-block w-1.5 h-1.5 rounded-full bg-mint animate-glow-pulse"></span>
        Ready
      </div>
    </div>
  </footer>
</div>

<!-- ═══ Floating Help / Info Button + Panel ═══ -->
<button id="help-fab" class="help-fab" onclick="toggleHelpPanel()" aria-label="Help &amp; Info">
  <svg id="help-fab-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M9.879 7.519c1.171-1.025 3.071-1.025 4.242 0 1.172 1.025 1.172 2.687 0 3.712-.203.179-.43.326-.67.442-.745.361-1.45.999-1.45 1.827m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
</button>
<div id="help-panel" class="help-panel">
  <div class="px-5 pt-4 pb-2 flex items-center justify-between border-b border-white/[0.06]">
    <div class="flex items-center gap-2">
      <div class="w-5 h-5 rounded-md bg-gradient-to-br from-accent/30 to-mint/30 flex items-center justify-center">
        <svg class="w-3 h-3 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
      </div>
      <span class="text-sm font-semibold text-zinc-200">About AppSpec</span>
    </div>
    <button onclick="toggleHelpPanel()" class="text-zinc-500 hover:text-zinc-300 transition-colors p-1 -mr-1">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
    </button>
  </div>

  <div class="px-5 pt-4 pb-2">
    <p class="text-sm text-zinc-300 leading-relaxed">
      Vibe-coding tools let AI write code directly &mdash; fast, creative, and <em>dangerously inconsistent</em>.
      <strong class="grad-text">AppSpec rejects the premise.</strong>
    </p>
  </div>

  <div class="px-5 pb-3">
    <div class="grid grid-cols-2 gap-2.5 mt-2">
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-accent-bright uppercase tracking-widest mb-1">AI = The What</div>
        <p class="text-[11px] text-zinc-400 leading-relaxed">The LLM designs your app as a validated JSON document. It fills in a form, not writes a novel.</p>
      </div>
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-mint uppercase tracking-widest mb-1">Templates = The How</div>
        <p class="text-[11px] text-zinc-400 leading-relaxed">Jinja2 templates enforce your dependency versions, security patterns, and coding standards.</p>
      </div>
    </div>
  </div>

  <div class="px-5 pb-4 space-y-2">
    <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-[0.2em]">FAQ</div>

    <details class="group">
      <summary class="flex items-center gap-2 cursor-pointer text-[11px] font-medium text-zinc-300 hover:text-zinc-100 transition-colors py-0.5">
        <svg class="w-2.5 h-2.5 text-zinc-600 group-open:rotate-90 transition-transform shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/></svg>
        Why not just let AI write the code directly?
      </summary>
      <p class="text-[11px] text-zinc-500 leading-relaxed pl-4.5 pb-1">You can't audit what you can't reproduce. Templates guarantee the same bcrypt version, JWT flow, and Docker base image across every service.</p>
    </details>

    <details class="group">
      <summary class="flex items-center gap-2 cursor-pointer text-[11px] font-medium text-zinc-300 hover:text-zinc-100 transition-colors py-0.5">
        <svg class="w-2.5 h-2.5 text-zinc-600 group-open:rotate-90 transition-transform shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/></svg>
        Why JSON? Why documents?
      </summary>
      <p class="text-[11px] text-zinc-500 leading-relaxed pl-4.5 pb-1">JSON is the only format at the intersection of LLM output, schema validation, document storage, clean Git diffs, and template rendering.</p>
    </details>

    <details class="group">
      <summary class="flex items-center gap-2 cursor-pointer text-[11px] font-medium text-zinc-300 hover:text-zinc-100 transition-colors py-0.5">
        <svg class="w-2.5 h-2.5 text-zinc-600 group-open:rotate-90 transition-transform shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/></svg>
        What stacks are supported?
      </summary>
      <p class="text-[11px] text-zinc-500 leading-relaxed pl-4.5 pb-1"><strong>Python + FastAPI</strong> and <strong>TypeScript + Express</strong>, each with <strong>MongoDB</strong> or <strong>PostgreSQL</strong> &mdash; Docker, JWT auth, RBAC, seed data, and a Tailwind UI. Or <strong>Static + m-stash</strong>: one <span class="font-mono">index.html</span> with no backend, using <a href="https://m-stash.com" target="_blank" rel="noopener" class="underline hover:text-zinc-400">m-stash</a> for sign-in and per-user data.</p>
    </details>

    <details class="group">
      <summary class="flex items-center gap-2 cursor-pointer text-[11px] font-medium text-zinc-300 hover:text-zinc-100 transition-colors py-0.5">
        <svg class="w-2.5 h-2.5 text-zinc-600 group-open:rotate-90 transition-transform shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/></svg>
        Can I edit the spec and regenerate?
      </summary>
      <p class="text-[11px] text-zinc-500 leading-relaxed pl-4.5 pb-1">That's the whole point. The spec is the contract; the code is derived. Change it, regenerate, and get a consistent codebase every time.</p>
    </details>
  </div>

  <div class="px-5 pb-4 pt-2 border-t border-white/[0.06]">
    <a href="https://github.com/ranfysvalle02/app-spec" target="_blank" class="flex items-center gap-2 text-[11px] text-zinc-400 hover:text-zinc-200 transition-colors">
      <svg class="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/></svg>
      View on GitHub
    </a>
  </div>
</div>

<!-- ═══════════════════════════════════════════════════════════════════════ -->
<!-- ═══ File Browser Modal ═══                                            -->
<!-- ═══════════════════════════════════════════════════════════════════════ -->
<div id="file-modal" class="fixed inset-0 z-50 hidden">
  <div class="absolute inset-0 bg-black/70 backdrop-blur-md transition-opacity" onclick="closeFileModal()"></div>
  <div class="absolute inset-3 sm:inset-6 lg:inset-12 bg-surface-50 rounded-2xl shadow-2xl shadow-black/50 flex flex-col overflow-hidden z-10 border border-white/[0.04] animate-scale-in">
    <!-- Modal header -->
    <div class="flex items-center justify-between px-5 py-3.5 border-b border-white/[0.04] bg-surface/80 backdrop-blur-sm shrink-0">
      <div class="flex items-center gap-3">
        <div class="w-6 h-6 rounded-md bg-accent/15 flex items-center justify-center">
          <svg class="w-3.5 h-3.5 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/></svg>
        </div>
        <span class="text-sm font-semibold text-zinc-200">Generated Files</span>
        <span id="modal-file-count" class="text-xs text-zinc-500"></span>
      </div>
      <button onclick="closeFileModal()" class="text-zinc-500 hover:text-zinc-200 transition-colors p-1.5 rounded-lg hover:bg-white/[0.04]">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
      </button>
    </div>
    <!-- Modal body -->
    <div class="flex flex-1 overflow-hidden">
      <div id="file-tree" class="w-64 border-r border-white/[0.04] bg-surface/50 overflow-y-auto p-2 text-xs shrink-0"></div>
      <div id="file-viewer" class="flex-1 overflow-auto flex flex-col bg-surface">
        <div class="flex-1 flex items-center justify-center text-zinc-600 text-sm select-none">
          <div class="text-center space-y-2">
            <svg class="w-8 h-8 mx-auto text-zinc-700" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
            <span>Select a file to view</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- ═══════════════════════════════════════════════════════════════════════ -->
<!-- ═══ AppSpec Viewer Modal ═══                                          -->
<!-- ═══════════════════════════════════════════════════════════════════════ -->
<div id="spec-modal" class="fixed inset-0 z-50 hidden">
  <div class="absolute inset-0 bg-black/70 backdrop-blur-md" onclick="closeSpecModal()"></div>
  <div class="absolute inset-3 sm:inset-y-6 sm:left-1/2 sm:-translate-x-1/2 sm:w-[min(92vw,960px)] bg-surface-50 rounded-2xl shadow-2xl shadow-black/50 flex flex-col overflow-hidden z-10 border border-white/[0.04] animate-scale-in" style="max-height: calc(100vh - 48px)">

    <!-- Modal header -->
    <div class="flex items-center justify-between px-5 py-3 border-b border-white/[0.04] bg-surface/80 backdrop-blur-sm shrink-0">
      <div class="flex items-center gap-3">
        <div class="w-6 h-6 rounded-md bg-gradient-to-br from-accent/20 to-mint/20 flex items-center justify-center">
          <svg class="w-3.5 h-3.5 text-accent-bright" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
        </div>
        <div>
          <div class="text-sm font-semibold text-zinc-200">AppSpec Document</div>
          <div class="text-[10px] text-zinc-500" id="spec-modal-subtitle">One JSON document. Your entire application.</div>
        </div>
      </div>
      <button onclick="closeSpecModal()" class="text-zinc-500 hover:text-zinc-200 transition-colors p-1.5 rounded-lg hover:bg-white/[0.04]">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
      </button>
    </div>

    <!-- Modal body: JSON left, summary right -->
    <div class="flex flex-1 overflow-hidden">
      <!-- JSON document — the star -->
      <div class="flex-1 overflow-auto flex flex-col">
        <div class="sticky top-0 bg-surface-100/90 backdrop-blur-sm text-zinc-500 text-[10px] px-4 py-2 font-mono flex items-center justify-between z-10 shrink-0 border-b border-white/[0.04]">
          <div class="flex items-center gap-1.5">
            <button id="spec-tab-appspec" onclick="switchSpecDoc('appspec')" class="px-2 py-0.5 rounded bg-accent/20 text-accent-bright font-semibold transition-colors">appspec.json</button>
            <button id="spec-tab-openapi" onclick="switchSpecDoc('openapi')" class="px-2 py-0.5 rounded text-zinc-500 hover:text-zinc-300 transition-colors">openapi.json</button>
          </div>
          <div class="flex items-center gap-3">
            <span class="text-zinc-600 tabular-nums" id="spec-json-lines"></span>
            <button id="spec-copy-btn" onclick="copySpecDoc()" class="px-2 py-0.5 rounded bg-white/[0.04] hover:bg-white/[0.08] text-zinc-400 hover:text-zinc-200 transition-colors">Copy</button>
          </div>
        </div>
        <div id="spec-json" class="flex-1 overflow-auto"></div>
      </div>

      <!-- Summary sidebar -->
      <div id="spec-sidebar" class="w-72 border-l border-white/[0.04] bg-surface/50 overflow-y-auto p-4 shrink-0 text-xs space-y-4"></div>
    </div>
  </div>
</div>

<!-- ═══ Account (m-stash) Modal ═══ -->
<div id="auth-modal" class="fixed inset-0 z-50 hidden">
  <div class="absolute inset-0 bg-black/70 backdrop-blur-md" onclick="closeAuthModal()"></div>
  <div class="absolute left-1/2 top-[12vh] -translate-x-1/2 w-[min(92vw,400px)] bg-surface-50 rounded-2xl shadow-2xl shadow-black/50 z-10 border border-white/[0.06] animate-scale-in">
    <div class="flex items-center justify-between px-5 py-3 border-b border-white/[0.04]">
      <div class="flex items-center gap-1.5 text-[11px]">
        <button id="auth-tab-login" onclick="switchAuthMode('login')" class="px-2.5 py-1 rounded-md font-semibold">Sign in</button>
        <button id="auth-tab-signup" onclick="switchAuthMode('signup')" class="px-2.5 py-1 rounded-md font-semibold">Create account</button>
      </div>
      <button onclick="closeAuthModal()" class="text-zinc-500 hover:text-zinc-200 transition-colors p-1.5 rounded-lg hover:bg-white/[0.04]" aria-label="Close">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
      </button>
    </div>
    <form id="auth-form" class="p-5 space-y-3" onsubmit="submitAuth(event)" novalidate>
      <label class="block">
        <span class="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider">Email</span>
        <input id="auth-email" type="email" autocomplete="email" required
          class="mt-1 w-full rounded-lg bg-surface border border-white/[0.08] px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-accent/50">
      </label>
      <label id="auth-username-row" class="block hidden">
        <span class="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider">Username</span>
        <input id="auth-username" type="text" autocomplete="username" maxlength="32"
          class="mt-1 w-full rounded-lg bg-surface border border-white/[0.08] px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-accent/50">
        <span class="text-[10px] text-zinc-600">3&ndash;32 lowercase letters or digits, single - or _ separators</span>
      </label>
      <label class="block">
        <span class="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider">Password</span>
        <input id="auth-password" type="password" autocomplete="current-password" required minlength="12"
          class="mt-1 w-full rounded-lg bg-surface border border-white/[0.08] px-3 py-2 text-sm text-zinc-200 focus:outline-none focus:border-accent/50">
        <span id="auth-password-hint" class="text-[10px] text-zinc-600 hidden">At least 12 characters</span>
      </label>
      <div id="auth-error" class="hidden text-[11px] text-red-300 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2"></div>
      <button id="auth-submit" type="submit"
        class="btn-press w-full rounded-lg bg-accent hover:bg-accent-bright text-white text-sm font-semibold py-2 transition-colors disabled:opacity-60">Sign in</button>
      <p class="text-[10px] text-zinc-600 text-center">Accounts and saved apps are stored with <a href="https://m-stash.com" target="_blank" rel="noopener" class="underline hover:text-zinc-400">m-stash</a>.</p>
    </form>
  </div>
</div>

<!-- ═══ My Apps (m-stash) Drawer ═══ -->
<div id="myapps-modal" class="fixed inset-0 z-50 hidden">
  <div class="absolute inset-0 bg-black/70 backdrop-blur-md" onclick="closeMyApps()"></div>
  <div class="absolute right-0 top-0 bottom-0 w-[min(96vw,440px)] bg-surface-50 shadow-2xl shadow-black/50 z-10 border-l border-white/[0.06] flex flex-col">
    <div class="flex items-center justify-between px-5 py-3 border-b border-white/[0.04] shrink-0">
      <div>
        <div class="text-sm font-semibold text-zinc-200">My Apps</div>
        <div id="myapps-subtitle" class="text-[10px] text-zinc-500">Saved to your account</div>
      </div>
      <button onclick="closeMyApps()" class="text-zinc-500 hover:text-zinc-200 transition-colors p-1.5 rounded-lg hover:bg-white/[0.04]" aria-label="Close">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>
      </button>
    </div>
    <div id="myapps-list" class="flex-1 overflow-y-auto p-4 space-y-2"></div>
  </div>
</div>

<script>
let currentSessionId = null;
let currentFiles = {};
let currentStack = 'python-fastapi';
let stepTimers = {};
let generationFailed = false;
let currentPlan = null;

function showGenerationResult(d) {
  if (d.plan) currentPlan = d.plan;
  if (d.files) {
    _show(document.getElementById('edit-plan-row'), 'flex', !!currentPlan);
    currentFiles = d.files;
    currentSessionId = d.session_id;
    const count = Object.keys(d.files).length;
    document.getElementById('file-count-label').textContent = `${count} files ready to browse`;
    document.getElementById('modal-file-count').textContent = `${count} files`;
    document.getElementById('download-btn').href = '/download/' + d.session_id;
    document.getElementById('actions-section').classList.remove('hidden');
    document.getElementById('actions-section').classList.add('visible');
  }
  if (d.spec_json) {
    _specData = JSON.parse(d.spec_json);
    _activeSpecDoc = 'appspec';
    _renderSpecDocContent('appspec');
    document.getElementById('spec-modal-subtitle').textContent =
      `${_specData.app_name || 'App'} — ${(_specData.entities || []).length} entities, ${(_specData.endpoints || []).length} endpoints`;
    renderSpecSidebar(_specData);
  }
}

function _esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = String(s);
  return d.innerHTML;
}

/* ── Icons ─────────────────────────────────────────────────────────── */

const ICONS = {
  running: `<span class="inline-flex w-5 h-5 items-center justify-center"><span class="w-2.5 h-2.5 rounded-full bg-accent-bright animate-dot-pulse"></span></span>`,
  done: `<svg class="w-5 h-5 text-mint" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>`,
  error: `<svg class="w-5 h-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/></svg>`,
  warning: `<svg class="w-5 h-5 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M12 3l9.66 16.5H2.34L12 3z"/></svg>`,
  pending: `<span class="inline-flex w-5 h-5 items-center justify-center"><span class="w-2.5 h-2.5 rounded-full border border-zinc-700"></span></span>`,
};

const STEP_META = {
  plan:     { label: 'Plan',                desc: 'LLM breaks your prompt into entities, fields, and relationships, checked before anything is built' },
  schema:   { label: 'Schema Generation',   desc: 'LLM expands the plan into a full JSON spec, checked against the plan' },
  validate: { label: 'Validation',           desc: 'Pydantic checks types, cross-references, naming, and safety' },
  seed:     { label: 'Seed Data',            desc: 'LLM generates realistic sample records for each entity' },
  codegen:  { label: 'Code Generation',      desc: 'Jinja2 templates produce deterministic source files' },
};

let generationTick = null;
const STEP_PROGRESS = { plan: 12, schema: 40, validate: 58, seed: 76, codegen: 92 };
const STEP_COPY = {
  plan: "Breaking your idea into a plan",
  schema: "Expanding the plan into a full spec",
  validate: "Verifying schema integrity and references",
  seed: "Synthesizing realistic sample records",
  codegen: "Rendering deterministic production files",
};

function setupScrollFx() {
  const bar = document.getElementById('scroll-progress');
  const onScroll = () => {
    const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    const pct = Math.min(100, Math.max(0, (window.scrollY / max) * 100));
    if (bar) bar.style.width = `${pct}%`;
  };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) entry.target.classList.add('visible');
    }
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
}

const STACK_LABELS = {
  'python-fastapi': 'Python + FastAPI',
  'typescript-express': 'TypeScript + Express',
  'static-mstash': 'Static + m-stash',
};

function updateRecipeBar() {
  const stack = document.querySelector('input[name="stack"]:checked')?.value || 'python-fastapi';
  const engine = document.querySelector('input[name="engine"]:checked')?.value || 'mongodb';
  const isStatic = stack === 'static-mstash';
  const stackLabel = STACK_LABELS[stack] || STACK_LABELS['python-fastapi'];
  const dbLabel = isStatic ? 'm-stash' : (engine === 'postgresql' ? 'PostgreSQL' : 'MongoDB');
  const langEl = document.getElementById('recipe-lang');
  const dbEl = document.getElementById('recipe-db');
  if (langEl) langEl.textContent = stackLabel;
  if (dbEl) dbEl.textContent = dbLabel;

  // The static stack has no backend database — dim and disable that column so
  // the engine choice is clearly inert (the value is kept but ignored).
  const dbCol = document.getElementById('db-column');
  if (dbCol) {
    dbCol.classList.toggle('opacity-40', isStatic);
    dbCol.classList.toggle('pointer-events-none', isStatic);
    dbCol.querySelectorAll('input[name="engine"]').forEach((r) => { r.disabled = isStatic; });
  }
  const dlSub = document.getElementById('download-sub');
  if (dlSub) {
    dlSub.innerHTML = isStatic
      ? 'One <span class="font-mono">index.html</span> &mdash; host it anywhere, sign in with m-stash'
      : 'Get the complete project &mdash; <span class="font-mono">docker compose up</span> and go';
  }
  const bar = document.getElementById('recipe-bar');
  if (bar) {
    bar.style.borderColor = 'rgba(99,102,241,0.25)';
    bar.style.transition = 'border-color 0.6s ease';
    setTimeout(() => { bar.style.borderColor = ''; }, 600);
  }
}

function setGenerationMood(active, verb = 'Generating') {
  const btn = document.getElementById('generate-btn');
  const btnText = document.getElementById('btn-text');
  const stage = document.getElementById('generation-stage');
  const prompt = document.getElementById('prompt');
  const promptSection = document.getElementById('prompt-section');
  const radios = document.querySelectorAll('.stack-card input[type="radio"]');
  const cards = document.querySelectorAll('.stack-card');
  const recipeBar = document.getElementById('recipe-bar');

  if (active) {
    btn.classList.add('btn-generating');
    stage.classList.remove('hidden');
    if (prompt) { prompt.disabled = true; prompt.classList.add('opacity-50', 'cursor-not-allowed'); }
    if (promptSection) promptSection.classList.add('opacity-60');
    radios.forEach(r => r.disabled = true);
    cards.forEach(c => { c.classList.add('pointer-events-none', 'opacity-60'); });
    if (recipeBar) recipeBar.classList.add('opacity-60');
    let frame = 0;
    generationTick = setInterval(() => {
      frame = (frame + 1) % 4;
      btnText.textContent = `${verb}${'.'.repeat(frame)}`;
    }, 400);
    return;
  }

  btn.classList.remove('btn-generating');
  if (generationTick) { clearInterval(generationTick); generationTick = null; }
  btnText.textContent = 'Generate';
  if (prompt) { prompt.disabled = false; prompt.classList.remove('opacity-50', 'cursor-not-allowed'); }
  if (promptSection) promptSection.classList.remove('opacity-60');
  radios.forEach(r => r.disabled = false);
  cards.forEach(c => { c.classList.remove('pointer-events-none', 'opacity-60'); });
  if (recipeBar) recipeBar.classList.remove('opacity-60');
}

function setStage(step, status) {
  const progress = document.getElementById('gen-progress');
  const percent = document.getElementById('gen-stage-percent');
  const text = document.getElementById('gen-stage-text');
  if (!progress || !percent || !text) return;

  if (status === 'error') {
    progress.style.width = '100%';
    progress.classList.remove('from-accent', 'to-mint');
    progress.classList.add('bg-red-400');
    percent.textContent = '100%';
    text.textContent = 'Generation interrupted';
    return;
  }

  if (status === 'review') {
    progress.style.width = '20%';
    percent.textContent = '20%';
    text.textContent = 'Plan ready \u2014 review and edit it below, then build';
    return;
  }

  if (step && STEP_PROGRESS[step]) {
    progress.classList.remove('bg-red-400');
    progress.classList.add('from-accent', 'to-mint');
    const p = STEP_PROGRESS[step];
    progress.style.width = `${p}%`;
    percent.textContent = `${p}%`;
    text.textContent = STEP_COPY[step] || 'Generating app';
  }

  if (status === 'done') {
    progress.style.width = '100%';
    percent.textContent = '100%';
    text.textContent = 'Your app is ready';
  }
}

/* ── Pipeline rendering ────────────────────────────────────────────── */

function addStep(id, status, detail, extras) {
  const container = document.getElementById('pipeline-steps');
  let el = document.getElementById('step-' + id);
  const meta = STEP_META[id] || { label: id, desc: '' };

  if (!el) {
    el = document.createElement('div');
    el.id = 'step-' + id;
    el.style.opacity = '0'; el.style.transform = 'translateY(8px)';
    container.appendChild(el);
    stepTimers[id] = Date.now();
    requestAnimationFrame(() => {
      el.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
      el.style.opacity = '1'; el.style.transform = 'translateY(0)';
    });
  }

  const elapsed = ((Date.now() - stepTimers[id]) / 1000).toFixed(1);
  const isTerminal = ['done','error','warning'].includes(status);
  const timerHtml = isTerminal
    ? `<span class="text-[10px] text-zinc-600 font-mono tabular-nums">${elapsed}s</span>`
    : `<span class="step-live text-[10px] text-accent-bright/70 font-mono tabular-nums" data-start="${stepTimers[id]}">${Math.floor((Date.now() - stepTimers[id]) / 1000)}s</span>`;

  const colors = {
    running: { border: 'border-accent/20', bg: 'bg-accent/[0.04]' },
    done:    { border: 'border-mint/15', bg: 'bg-mint/[0.03]' },
    error:   { border: 'border-red-500/20', bg: 'bg-red-500/[0.04]' },
    warning: { border: 'border-amber-500/15', bg: 'bg-amber-500/[0.03]' },
    pending: { border: 'border-white/[0.04]', bg: 'bg-transparent' },
  };
  const c = colors[status] || colors.pending;

  let detailHtml = '';
  if (detail) {
    detailHtml = `<div class="text-xs text-zinc-400 mt-1.5">${_esc(detail)}</div>`;
  }

  let extrasHtml = '';
  if (extras && extras.length > 0) {
    extrasHtml = `<div class="mt-2.5 flex flex-wrap gap-1.5">${extras.map(e =>
      `<span class="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-medium bg-white/[0.03] border border-white/[0.06] text-zinc-500">${_esc(e)}</span>`
    ).join('')}</div>`;
  }

  el.className = `rounded-xl border ${c.border} ${c.bg} p-4 transition-colors duration-500`;
  el.innerHTML = `
    <div class="flex items-start gap-3">
      <div class="mt-0.5 shrink-0">${ICONS[status] || ICONS.pending}</div>
      <div class="flex-1 min-w-0">
        <div class="flex items-center justify-between gap-2">
          <div class="text-sm font-medium text-zinc-200">${_esc(meta.label)}</div>
          ${timerHtml}
        </div>
        <div class="text-[11px] text-zinc-600 mt-0.5">${_esc(meta.desc)}</div>
        ${detailHtml}
        ${extrasHtml}
      </div>
    </div>
  `;
}

setInterval(() => {
  document.querySelectorAll('.step-live').forEach((el) => {
    el.textContent = `${Math.floor((Date.now() - Number(el.dataset.start)) / 1000)}s`;
  });
}, 1000);

/* ── File modal ────────────────────────────────────────────────────── */

function openFileModal() {
  const modal = document.getElementById('file-modal');
  modal.classList.remove('hidden');
  document.body.classList.add('modal-open');
  renderFileTree(currentFiles);
  const first = Object.keys(currentFiles).sort()[0];
  if (first) showFile(first, document.querySelector('.file-btn'));
}

function closeFileModal() {
  document.getElementById('file-modal').classList.add('hidden');
  document.body.classList.remove('modal-open');
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { closeFileModal(); closeSpecModal(); }
});

function renderFileTree(files) {
  const tree = document.getElementById('file-tree');
  const sorted = Object.keys(files).sort();
  const ext_colors = {
    py:'text-indigo-400', ts:'text-blue-400', js:'text-amber-400',
    sql:'text-purple-400', html:'text-orange-400', yml:'text-pink-400',
    yaml:'text-pink-400', json:'text-zinc-400', txt:'text-zinc-500',
    jinja:'text-teal-400', Dockerfile:'text-cyan-400'
  };

  tree.innerHTML = sorted.map(f => {
    const ext = f.split('.').pop();
    const c = ext_colors[ext] || 'text-zinc-500';
    const lines = (files[f].match(/\n/g)||[]).length + 1;
    return `<button class="file-btn w-full text-left px-3 py-2 rounded-lg flex items-center gap-2.5 hover:bg-white/[0.04] transition-all duration-200 group" onclick="showFile('${f}', this)">
      <span class="shrink-0 ${c} opacity-60 group-hover:opacity-100 transition-opacity"><svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg></span>
      <span class="truncate flex-1 text-zinc-400 group-hover:text-zinc-200 transition-colors">${f}</span>
      <span class="text-[10px] text-zinc-700 group-hover:text-zinc-500 shrink-0 tabular-nums transition-colors">${lines}L</span>
    </button>`;
  }).join('');
}

function langForFile(name) {
  const ext = name.split('.').pop();
  return {py:'python',ts:'typescript',js:'javascript',sql:'sql',json:'json',yml:'yaml',yaml:'yaml',html:'markup',sh:'bash',bash:'bash',Dockerfile:'docker'}[ext] || (name==='Dockerfile'?'docker':'plaintext');
}

function showFile(name, btnEl) {
  document.querySelectorAll('.file-btn').forEach(b => {
    b.classList.remove('bg-accent/10');
    b.querySelector('.truncate')?.classList.remove('text-accent-bright','font-semibold');
  });
  if (btnEl) {
    btnEl.classList.add('bg-accent/10');
    btnEl.querySelector('.truncate')?.classList.add('text-accent-bright','font-semibold');
  }

  const content = currentFiles[name] || '';
  const lang = langForFile(name);
  const escaped = content.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  const lines = content.split('\n').length;
  const viewer = document.getElementById('file-viewer');
  viewer.innerHTML = `
    <div class="sticky top-0 bg-surface-100/90 backdrop-blur-sm text-zinc-400 text-xs px-4 py-2.5 font-mono flex items-center justify-between z-10 shrink-0 border-b border-white/[0.04]">
      <span class="text-zinc-300">${name}</span>
      <span class="text-zinc-600 tabular-nums">${lines} lines</span>
    </div>
    <div class="flex-1 overflow-auto"><pre class="!bg-surface"><code class="language-${lang}">${escaped}</code></pre></div>
  `;
  Prism.highlightAllUnder(viewer);
}

/* ── AppSpec Viewer Modal ──────────────────────────────────────────── */

let _specData = null;
let _activeSpecDoc = 'appspec';

function _renderSpecDocContent(mode) {
  _activeSpecDoc = mode;
  const tabApp = document.getElementById('spec-tab-appspec');
  const tabOas = document.getElementById('spec-tab-openapi');
  const activeCls = 'px-2 py-0.5 rounded bg-accent/20 text-accent-bright font-semibold transition-colors';
  const idleCls = 'px-2 py-0.5 rounded text-zinc-500 hover:text-zinc-300 transition-colors';
  if (tabApp) tabApp.className = mode === 'appspec' ? activeCls : idleCls;
  if (tabOas) tabOas.className = mode === 'openapi' ? activeCls : idleCls;

  let raw = '';
  if (mode === 'openapi' && currentFiles && currentFiles['openapi.json']) {
    raw = currentFiles['openapi.json'].trimEnd();
  } else if (_specData) {
    raw = JSON.stringify(_specData, null, 2);
  }
  if (!raw) return;
  const escaped = raw.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  const lineCount = raw.split('\n').length;
  const container = document.getElementById('spec-json');
  if (container) {
    container.innerHTML = `<pre class="!bg-surface"><code class="language-json">${escaped}</code></pre>`;
    Prism.highlightAllUnder(container);
  }
  const linesEl = document.getElementById('spec-json-lines');
  if (linesEl) linesEl.textContent = `${lineCount} lines`;
}

function switchSpecDoc(mode) {
  _renderSpecDocContent(mode);
}

function copySpecDoc() {
  let raw = '';
  if (_activeSpecDoc === 'openapi' && currentFiles && currentFiles['openapi.json']) {
    raw = currentFiles['openapi.json'];
  } else if (_specData) {
    raw = JSON.stringify(_specData, null, 2);
  }
  if (!raw || !navigator.clipboard) return;
  navigator.clipboard.writeText(raw).then(() => {
    const btn = document.getElementById('spec-copy-btn');
    if (!btn) return;
    const prev = btn.textContent;
    btn.textContent = 'Copied!';
    setTimeout(() => { btn.textContent = prev; }, 1400);
  });
}

function openSpecModal() {
  document.getElementById('spec-modal').classList.remove('hidden');
  document.body.classList.add('modal-open');
  if (_specData) {
    _renderSpecDocContent(_activeSpecDoc);
    renderSpecSidebar(_specData);
  }
}

function closeSpecModal() {
  document.getElementById('spec-modal').classList.add('hidden');
  document.body.classList.remove('modal-open');
}

function renderSpecSidebar(spec) {
  const sb = document.getElementById('spec-sidebar');
  if (!sb) return;
  const db = spec.database?.engine || 'mongodb';
  const entities = spec.entities || [];
  const endpoints = spec.endpoints || [];
  const totalFields = entities.reduce((a, e) => a + (e.fields || []).length, 0);

  const methodColors = { GET: 'text-emerald-400', POST: 'text-blue-400', PUT: 'text-amber-400', DELETE: 'text-red-400', PATCH: 'text-purple-400' };

  let entitiesHtml = entities.map(e => {
    const refs = (e.fields || []).filter(f => f.type === 'reference');
    const refHtml = refs.length ? `<div class="mt-1 flex flex-wrap gap-1">${refs.map(r => `<span class="text-[9px] text-amber-400/70">→ ${_esc(r.reference)}</span>`).join(' ')}</div>` : '';
    return `<div class="py-2 border-b border-white/[0.04] last:border-0">
      <div class="flex items-center justify-between">
        <span class="font-semibold text-zinc-200">${_esc(e.name)}</span>
        <span class="text-zinc-600 tabular-nums">${(e.fields || []).length}f</span>
      </div>
      <div class="text-[10px] text-zinc-500 font-mono mt-0.5">${_esc(e.collection)}</div>
      ${refHtml}
    </div>`;
  }).join('');

  let endpointsHtml = endpoints.map(ep => {
    const mc = methodColors[ep.method] || 'text-zinc-500';
    return `<div class="flex items-center gap-2 py-1">
      <span class="text-[9px] font-bold ${mc} w-8 shrink-0">${_esc(ep.method)}</span>
      <span class="text-[10px] text-zinc-400 font-mono truncate">${_esc(ep.path)}</span>
    </div>`;
  }).join('');

  sb.innerHTML = `
    <div>
      <div class="text-lg font-bold text-zinc-100">${_esc(spec.app_name) || '—'}</div>
      <div class="text-[10px] text-zinc-500 font-mono mt-0.5">${_esc(spec.slug) || '—'}</div>
      ${spec.description ? `<div class="text-[11px] text-zinc-400 mt-2 leading-relaxed">${_esc(spec.description)}</div>` : ''}
    </div>

    <div class="grid grid-cols-2 gap-2">
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider">Database</div>
        <div class="text-sm font-semibold text-zinc-200 mt-1">${db === 'postgresql' ? 'PostgreSQL' : 'MongoDB'}</div>
      </div>
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider">Auth</div>
        <div class="text-sm font-semibold mt-1">${spec.auth?.enabled ? '<span class="text-mint">On</span>' : '<span class="text-zinc-500">Off</span>'}</div>
        ${spec.auth?.roles ? `<div class="flex flex-wrap gap-1 mt-1">${spec.auth.roles.map(r => `<span class="text-[9px] px-1.5 py-0.5 rounded bg-mint/10 text-mint/80">${_esc(r)}</span>`).join('')}</div>` : ''}
      </div>
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider">Entities</div>
        <div class="text-sm font-semibold text-zinc-200 mt-1">${entities.length}</div>
      </div>
      <div class="rounded-lg bg-white/[0.03] border border-white/[0.05] p-2.5">
        <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider">Fields</div>
        <div class="text-sm font-semibold text-zinc-200 mt-1">${totalFields}</div>
      </div>
    </div>

    <div>
      <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider mb-2">Entities</div>
      ${entitiesHtml}
    </div>

    <div>
      <div class="text-[9px] font-bold text-zinc-600 uppercase tracking-wider mb-2">Endpoints <span class="text-zinc-700">(${endpoints.length})</span></div>
      ${endpointsHtml}
    </div>
  `;
}

document.querySelectorAll('input[name="stack"], input[name="engine"]').forEach((el) => {
  el.addEventListener('change', updateRecipeBar);
});
updateRecipeBar();
setupScrollFx();

// ── Idea chips ────────────────────────────────────────────────
const IDEAS = [
  "Pet clinic for owners, patients & appointments",
  "Task manager with projects, teams & deadlines",
  "Restaurant reservation system with menus",
  "Fitness tracker with workouts & progress",
  "Library catalog with loans & members",
  "Invoice system for freelancers & clients",
  "Event planner with venues, tickets & RSVPs",
  "Recipe book with ingredients & ratings",
  "Job board with companies & applications",
  "Student grade book with courses & exams",
];
(function initIdeas() {
  const container = document.getElementById('idea-chips');
  if (!container) return;
  const shuffled = IDEAS.sort(() => Math.random() - 0.5).slice(0, 6);
  for (const idea of shuffled) {
    const btn = document.createElement('button');
    btn.textContent = idea;
    btn.className = 'px-2.5 py-1 rounded-lg text-[10px] text-zinc-400 bg-white/[0.04] border border-white/[0.06] hover:bg-accent/10 hover:border-accent/30 hover:text-zinc-200 transition-all duration-200 cursor-pointer';
    btn.onclick = () => {
      document.getElementById('prompt').value = idea;
      document.getElementById('prompt').focus();
      document.getElementById('prompt').dispatchEvent(new Event('input', {bubbles:true}));
    };
    container.appendChild(btn);
  }
})();

// ── Auto-load generation counter on page init ───────

async function loadGenCounter() {
  try {
    const res = await fetch('/api/stats');
    if (!res.ok) return;
    const data = await res.json();
    const count = data.total_generations || 0;
    if (count > 0) {
      const el = document.getElementById('gen-counter');
      const val = document.getElementById('gen-counter-value');
      if (el && val) {
        val.textContent = count.toLocaleString();
        el.classList.remove('hidden');
        el.classList.add('flex');
      }
    }
  } catch {}
}
loadGenCounter();

function collapseHero() {
  const full = document.getElementById('hero-full');
  const collapsed = document.getElementById('hero-collapsed');
  if (!full || !collapsed) return;
  full.style.maxHeight = full.scrollHeight + 'px';
  full.style.overflow = 'hidden';
  requestAnimationFrame(() => {
    full.style.transition = 'max-height 0.5s cubic-bezier(0.4,0,0.2,1), opacity 0.35s ease, padding 0.5s ease';
    full.style.maxHeight = '0';
    full.style.opacity = '0';
    full.style.paddingTop = '0';
    full.style.paddingBottom = '0';
  });
  setTimeout(() => {
    full.classList.add('hidden');
    collapsed.classList.remove('hidden');
    collapsed.style.opacity = '0';
    collapsed.style.transform = 'translateY(-4px)';
    requestAnimationFrame(() => {
      collapsed.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
      collapsed.style.opacity = '1';
      collapsed.style.transform = 'translateY(0)';
    });
  }, 500);
}

function expandHero() {
  const full = document.getElementById('hero-full');
  const collapsed = document.getElementById('hero-collapsed');
  if (!full || !collapsed) return;
  collapsed.classList.add('hidden');
  full.classList.remove('hidden');
  full.style.maxHeight = '0';
  full.style.opacity = '0';
  full.style.paddingTop = '';
  full.style.paddingBottom = '';
  requestAnimationFrame(() => {
    full.style.transition = 'max-height 0.5s cubic-bezier(0.4,0,0.2,1), opacity 0.4s ease';
    full.style.maxHeight = full.scrollHeight + 'px';
    full.style.opacity = '1';
  });
  setTimeout(() => { full.style.maxHeight = ''; full.style.overflow = ''; }, 550);
}

function toggleHero() {
  const full = document.getElementById('hero-full');
  if (full && full.classList.contains('hidden')) expandHero();
  else collapseHero();
}

/* ── Generation ────────────────────────────────────────────────────── */

const REVIEW_PLAN_KEY = 'appspec.reviewPlan';
(function initReviewToggle() {
  const toggle = document.getElementById('review-plan-toggle');
  try { if (localStorage.getItem(REVIEW_PLAN_KEY) === '0') toggle.checked = false; } catch (_e) {}
  toggle.addEventListener('change', () => {
    try { localStorage.setItem(REVIEW_PLAN_KEY, toggle.checked ? '1' : '0'); } catch (_e) {}
  });
})();

function _generationChoices() {
  return {
    engine: document.querySelector('input[name="engine"]:checked').value,
    stack: document.querySelector('input[name="stack"]:checked').value,
  };
}

function startGeneration() {
  const prompt = document.getElementById('prompt').value.trim();
  if (!prompt) { document.getElementById('prompt').focus(); return; }
  const planOnly = document.getElementById('review-plan-toggle').checked;
  runGeneration({ prompt, ..._generationChoices(), plan_only: planOnly });
}

function runGeneration(body) {
  const btn = document.getElementById('generate-btn');
  const buildBtn = document.getElementById('plan-build-btn');
  const building = !!body.plan;
  let planReady = false;
  btn.disabled = true;
  buildBtn.disabled = true;
  setGenerationMood(true, body.plan_only ? 'Planning' : (building ? 'Building' : 'Generating'));

  collapseHero();

  document.getElementById('pipeline-section').classList.remove('hidden');
  document.getElementById('pipeline-section').classList.add('visible');
  document.getElementById('actions-section').classList.add('hidden');
  document.getElementById('generation-stage').classList.remove('hidden');
  document.getElementById('generation-stage').classList.add('visible');
  document.getElementById('pipeline-steps').innerHTML = '';
  if (!building) document.getElementById('plan-section').classList.add('hidden');
  currentFiles = {};
  currentSessionId = null;
  currentStack = body.stack;
  stepTimers = {};
  generationFailed = false;
  resetSaveButton();
  setStage(building ? 'schema' : 'plan', 'running');

  function finish() {
    btn.disabled = false;
    buildBtn.disabled = false;
    setGenerationMood(false);
  }

  function handleEvent(d) {
    if (d.plan_ready) planReady = true;
    if (d.step) {
      addStep(d.step, d.status || 'running', d.detail || '', d.extras || null);
      setStage(d.step, d.status || 'running');
      if ((d.status || 'running') === 'error' || d.step === 'error') generationFailed = true;
    }
    showGenerationResult(d);
    if (d.files) {
      if (d.generation_number) {
        const el = document.getElementById('gen-counter');
        const val = document.getElementById('gen-counter-value');
        if (el && val) {
          val.textContent = Number(d.generation_number).toLocaleString();
          el.classList.remove('hidden');
          el.classList.add('flex');
        }
      }
    }
    if (d.cost) {
      const costEl = document.getElementById('llm-cost-badge');
      if (costEl) {
        const c = d.cost.total_cost;
        const t = d.cost.total_tokens;
        const costStr = c > 0 ? `$${c.toFixed(4)}` : 'free tier';
        const tokStr = t > 0 ? `${t.toLocaleString()} tokens` : '';
        costEl.innerHTML = `<span class="text-mint font-semibold">${costStr}</span>${tokStr ? ` <span class="text-zinc-600">&middot;</span> ${tokStr}` : ''}`;
        costEl.classList.remove('hidden');
      }
    }
    if (d.done) {
      finish();
      if (generationFailed) return;
      if (planReady && currentPlan) {
        setStage('plan', 'review');
        showPlanEditor(currentPlan);
        return;
      }
      setStage('codegen', 'done');
      setTimeout(() => {
        const actions = document.getElementById('actions-section');
        if (actions) actions.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, 400);
    }
  }

  fetch('/generate/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then(async (res) => {
    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }));
      generationFailed = true;
      finish();
      if (building && Array.isArray(err.details)) {
        document.getElementById('pipeline-section').classList.add('hidden');
        document.getElementById('generation-stage').classList.add('hidden');
        showPlanErrors(err.error, err.details);
        return;
      }
      setStage(null, 'error');
      addStep('error', 'error', err.error || 'Server error');
      return;
    }
    if (building) document.getElementById('plan-section').classList.add('hidden');
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        try { handleEvent(JSON.parse(line.slice(6))); } catch(_e) {}
      }
    }
    if (buffer.startsWith('data: ')) {
      try { handleEvent(JSON.parse(buffer.slice(6))); } catch(_e) {}
    }
  }).catch(() => {
    generationFailed = true;
    finish();
    setStage(null, 'error');
    addStep('error', 'error', 'Connection to server lost');
  });
}

/* ── Plan review & editing ─────────────────────────────────────────── */

const PLAN_TYPES = ['string', 'text', 'integer', 'float', 'boolean', 'datetime', 'email', 'enum', 'reference', 'array'];

function _planFieldRow(f) {
  const extra = f.type === 'enum' ? (f.enum_values || []).join(', ') : (f.type === 'reference' ? (f.reference || '') : '');
  return `<div class="plan-field grid grid-cols-12 gap-1.5 items-center">
    <input class="plan-input col-span-3 font-mono" data-k="name" value="${_escAttr(f.name || '')}" placeholder="field_name" aria-label="Field name">
    <select class="plan-input col-span-2" data-k="type" aria-label="Field type">${PLAN_TYPES.map((t) =>
      `<option value="${t}"${t === f.type ? ' selected' : ''}>${t}</option>`).join('')}</select>
    <input class="plan-input col-span-3 font-mono" data-k="extra" value="${_escAttr(extra)}" aria-label="Enum values or referenced collection">
    <input class="plan-input col-span-2" data-k="description" value="${_escAttr(f.description || '')}" placeholder="description" aria-label="Field description">
    <label class="col-span-1 flex items-center justify-center gap-1 text-[10px] text-zinc-500 cursor-pointer" title="Required">
      <input type="checkbox" data-k="required" class="accent-indigo-500 w-3 h-3"${f.required ? ' checked' : ''}>req</label>
    <button type="button" data-action="remove-field" class="col-span-1 text-zinc-600 hover:text-red-300 text-sm leading-none transition-colors" title="Remove field" aria-label="Remove field">&times;</button>
  </div>`;
}

function _planEntityCard(e) {
  return `<div class="plan-entity rounded-xl border border-white/[0.06] bg-white/[0.02] p-3 space-y-2">
    <div class="plan-entity-head grid grid-cols-12 gap-1.5 items-center">
      <input class="plan-input col-span-3 font-semibold" data-k="name" value="${_escAttr(e.name || '')}" placeholder="EntityName" aria-label="Entity name">
      <input class="plan-input col-span-3 font-mono" data-k="collection" value="${_escAttr(e.collection || '')}" placeholder="collection_name" aria-label="Collection">
      <input class="plan-input col-span-5" data-k="description" value="${_escAttr(e.description || '')}" placeholder="What this entity represents" aria-label="Entity description">
      <button type="button" data-action="remove-entity" class="col-span-1 text-[10px] text-zinc-600 hover:text-red-300 transition-colors">Remove</button>
    </div>
    <div class="grid grid-cols-12 gap-1.5 px-1 text-[9px] font-semibold uppercase tracking-wider text-zinc-600">
      <span class="col-span-3">Field</span><span class="col-span-2">Type</span><span class="col-span-3">Values / reference</span><span class="col-span-2">Description</span>
    </div>
    <div class="plan-fields space-y-1.5">${(e.fields || []).map(_planFieldRow).join('')}</div>
    <button type="button" data-action="add-field" class="text-[10px] font-semibold text-zinc-500 hover:text-accent-bright transition-colors">+ Add field</button>
  </div>`;
}

function _syncFieldExtra(row) {
  const type = row.querySelector('[data-k="type"]').value;
  const extra = row.querySelector('[data-k="extra"]');
  extra.disabled = type !== 'enum' && type !== 'reference';
  extra.placeholder = type === 'enum' ? 'value_a, value_b' : (type === 'reference' ? 'target collection' : '\u2014');
  if (type === 'reference') extra.setAttribute('list', 'plan-collections');
  else extra.removeAttribute('list');
  if (extra.disabled) extra.value = '';
}

function _refreshPlanMeta() {
  const cols = [...document.querySelectorAll('#plan-entities .plan-entity-head [data-k="collection"]')]
    .map((i) => i.value.trim()).filter(Boolean);
  document.getElementById('plan-collections').innerHTML =
    cols.map((c) => `<option value="${_escAttr(c)}"></option>`).join('');
  const entities = document.querySelectorAll('#plan-entities .plan-entity').length;
  const fields = document.querySelectorAll('#plan-entities .plan-field').length;
  document.getElementById('plan-stats').textContent =
    `${entities} entit${entities === 1 ? 'y' : 'ies'} \u00b7 ${fields} field${fields === 1 ? '' : 's'}`;
  const auth = document.getElementById('plan-auth').checked;
  document.getElementById('plan-roles').disabled = !auth;
}

function showPlanEditor(plan) {
  currentPlan = plan;
  document.getElementById('plan-app-name').value = plan.app_name || '';
  document.getElementById('plan-slug').value = plan.slug || '';
  document.getElementById('plan-summary').value = plan.summary || '';
  document.getElementById('plan-auth').checked = !!plan.auth_enabled;
  document.getElementById('plan-roles').value = (plan.roles || []).join(', ');
  document.getElementById('plan-notes').value = (plan.notes || []).join('\n');
  const list = document.getElementById('plan-entities');
  list.innerHTML = (plan.entities || []).map(_planEntityCard).join('');
  list.querySelectorAll('.plan-field').forEach(_syncFieldExtra);
  _refreshPlanMeta();
  document.getElementById('plan-errors').classList.add('hidden');
  const section = document.getElementById('plan-section');
  section.classList.remove('hidden');
  setTimeout(() => section.scrollIntoView({ behavior: 'smooth', block: 'start' }), 150);
}

function showPlanErrors(title, details) {
  const box = document.getElementById('plan-errors');
  box.innerHTML = `<div class="font-semibold mb-1">${_esc(title || 'The plan needs a few fixes')}</div>` +
    `<ul class="list-disc pl-4 space-y-0.5">${(details || []).map((d) => `<li>${_esc(d)}</li>`).join('')}</ul>`;
  box.classList.remove('hidden');
  document.getElementById('plan-section').classList.remove('hidden');
  box.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function collectPlan() {
  const val = (id) => document.getElementById(id).value.trim();
  const auth = document.getElementById('plan-auth').checked;
  const split = (s, sep) => s.split(sep).map((x) => x.trim()).filter(Boolean);
  return {
    app_name: val('plan-app-name'),
    slug: val('plan-slug'),
    summary: val('plan-summary'),
    auth_enabled: auth,
    roles: auth ? split(val('plan-roles'), ',') : [],
    notes: split(document.getElementById('plan-notes').value, '\n'),
    entities: [...document.querySelectorAll('#plan-entities .plan-entity')].map((card) => {
      const head = (k) => card.querySelector(`.plan-entity-head [data-k="${k}"]`).value.trim();
      return {
        name: head('name'),
        collection: head('collection'),
        description: head('description'),
        fields: [...card.querySelectorAll('.plan-field')].map((row) => {
          const get = (k) => row.querySelector(`[data-k="${k}"]`);
          const type = get('type').value;
          const extra = get('extra').value.trim();
          return {
            name: get('name').value.trim(),
            type,
            required: get('required').checked,
            description: get('description').value.trim(),
            enum_values: type === 'enum' ? split(extra, ',') : [],
            reference: type === 'reference' ? extra : '',
          };
        }),
      };
    }),
  };
}

function addPlanEntity() {
  const list = document.getElementById('plan-entities');
  list.insertAdjacentHTML('beforeend', _planEntityCard({
    name: '', collection: '', description: '',
    fields: [{ name: 'name', type: 'string', required: true, description: '' }],
  }));
  list.querySelectorAll('.plan-entity:last-child .plan-field').forEach(_syncFieldExtra);
  _refreshPlanMeta();
  list.querySelector('.plan-entity:last-child .plan-entity-head input').focus();
}

document.getElementById('plan-entities').addEventListener('click', (e) => {
  const btn = e.target.closest('button[data-action]');
  if (!btn) return;
  const card = btn.closest('.plan-entity');
  if (btn.dataset.action === 'remove-entity') card.remove();
  else if (btn.dataset.action === 'remove-field') btn.closest('.plan-field').remove();
  else if (btn.dataset.action === 'add-field') {
    const fields = card.querySelector('.plan-fields');
    fields.insertAdjacentHTML('beforeend', _planFieldRow({ name: '', type: 'string', required: false }));
    const row = fields.lastElementChild;
    _syncFieldExtra(row);
    row.querySelector('input').focus();
  }
  _refreshPlanMeta();
});
document.getElementById('plan-entities').addEventListener('change', (e) => {
  if (e.target.matches('[data-k="type"]')) _syncFieldExtra(e.target.closest('.plan-field'));
});
document.getElementById('plan-entities').addEventListener('input', (e) => {
  if (e.target.matches('.plan-entity-head [data-k="collection"]')) _refreshPlanMeta();
});
document.getElementById('plan-auth').addEventListener('change', _refreshPlanMeta);

function buildFromPlan() {
  const plan = collectPlan();
  if (!plan.entities.length) {
    showPlanErrors('The plan needs at least one entity', ['Add an entity before building.']);
    return;
  }
  document.getElementById('plan-errors').classList.add('hidden');
  currentPlan = plan;
  const prompt = document.getElementById('prompt').value.trim() || plan.summary || plan.app_name;
  runGeneration({ prompt, ..._generationChoices(), plan });
}

function regeneratePlan() {
  const prompt = document.getElementById('prompt').value.trim();
  if (!prompt) { expandHero(); document.getElementById('prompt').focus(); return; }
  runGeneration({ prompt, ..._generationChoices(), plan_only: true });
}

function discardPlan() {
  currentPlan = null;
  ['plan-section', 'pipeline-section', 'generation-stage'].forEach((id) =>
    document.getElementById(id).classList.add('hidden'));
  expandHero();
  setTimeout(() => document.getElementById('prompt').focus(), 300);
}

function editPlanAndRebuild() {
  if (!currentPlan) return;
  showPlanEditor(currentPlan);
}

/* ── Help Panel ────────────────────────────────────────────────────── */

function toggleHelpPanel() {
  const panel = document.getElementById('help-panel');
  const fab = document.getElementById('help-fab');
  const icon = document.getElementById('help-fab-icon');
  const isOpen = panel.classList.contains('visible');
  panel.classList.toggle('visible');
  if (!isOpen) {
    icon.innerHTML = '<path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/>';
    fab.classList.add('open');
  } else {
    icon.innerHTML = '<path stroke-linecap="round" stroke-linejoin="round" d="M9.879 7.519c1.171-1.025 3.071-1.025 4.242 0 1.172 1.025 1.172 2.687 0 3.712-.203.179-.43.326-.67.442-.745.361-1.45.999-1.45 1.827m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>';
    fab.classList.remove('open');
  }
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    const authModal = document.getElementById('auth-modal');
    if (authModal && !authModal.classList.contains('hidden')) { closeAuthModal(); return; }
    const myApps = document.getElementById('myapps-modal');
    if (myApps && !myApps.classList.contains('hidden')) { closeMyApps(); return; }
    const specModal = document.getElementById('spec-modal');
    if (specModal && !specModal.classList.contains('hidden')) { closeSpecModal(); return; }
    const fileModal = document.getElementById('file-modal');
    if (fileModal && !fileModal.classList.contains('hidden')) { closeFileModal(); return; }
    const panel = document.getElementById('help-panel');
    if (panel && panel.classList.contains('visible')) toggleHelpPanel();
  }
});

/* ── Account & My Apps (m-stash) ───────────────────────────── */

const APPS_TYPE = 'apps';
const ACCOUNT_LABEL_KEY = 'appspec:account-label';
const USERNAME_RE = /^[a-z0-9]+(?:[-_][a-z0-9]+)*$/;
const SAVE_HINT = 'Save this app to your account to reopen it later \u2014 no LLM call needed.';
let authMode = 'login';
let pendingSave = false;
let currentSavedSlug = null;

function stash() { return window.mStash || null; }

function _escAttr(s) { return _esc(String(s ?? '')).replace(/"/g, '&quot;'); }

function mstashErrorMessage(err) {
  if (!err) return 'Something went wrong.';
  return (err.body && err.body.error) || err.message || String(err);
}

function handleAuthFailure(err) {
  if (!err || err.status !== 401) return false;
  const s = stash();
  if (s) s.logout();
  openAuthModal('login', 'Your session expired. Please sign in again.');
  return true;
}

function _show(el, display, visible) {
  el.classList.toggle('hidden', !visible);
  el.classList.toggle(display, visible);
}

function renderAccount() {
  const s = stash();
  const area = document.getElementById('account-area');
  const saveRow = document.getElementById('save-row');
  _show(area, 'flex', !!s);
  _show(saveRow, 'flex', !!s);
  if (!s) return;
  const signedIn = !!s.token;
  document.getElementById('signin-btn').classList.toggle('hidden', signedIn);
  _show(document.getElementById('account-menu'), 'flex', signedIn);
  let label = '';
  try { label = sessionStorage.getItem(ACCOUNT_LABEL_KEY) || ''; } catch (_e) {}
  document.getElementById('account-label').textContent = label;
}

function openAuthModal(mode, notice) {
  switchAuthMode(mode || 'login');
  const errEl = document.getElementById('auth-error');
  errEl.textContent = notice || '';
  errEl.classList.toggle('hidden', !notice);
  document.getElementById('auth-modal').classList.remove('hidden');
  document.body.classList.add('modal-open');
  setTimeout(() => document.getElementById('auth-email').focus(), 50);
}

function closeAuthModal() {
  document.getElementById('auth-modal').classList.add('hidden');
  document.body.classList.remove('modal-open');
  pendingSave = false;
}

function switchAuthMode(mode) {
  authMode = mode;
  const signup = mode === 'signup';
  document.getElementById('auth-username-row').classList.toggle('hidden', !signup);
  document.getElementById('auth-password-hint').classList.toggle('hidden', !signup);
  document.getElementById('auth-password').autocomplete = signup ? 'new-password' : 'current-password';
  document.getElementById('auth-submit').textContent = signup ? 'Create account' : 'Sign in';
  const active = 'px-2.5 py-1 rounded-md font-semibold bg-accent/20 text-accent-bright';
  const idle = 'px-2.5 py-1 rounded-md font-semibold text-zinc-500 hover:text-zinc-300';
  document.getElementById('auth-tab-login').className = signup ? idle : active;
  document.getElementById('auth-tab-signup').className = signup ? active : idle;
  document.getElementById('auth-error').classList.add('hidden');
}

async function submitAuth(e) {
  e.preventDefault();
  const s = stash();
  if (!s) return;
  const email = document.getElementById('auth-email').value.trim();
  const password = document.getElementById('auth-password').value;
  const username = document.getElementById('auth-username').value.trim().toLowerCase();
  const errEl = document.getElementById('auth-error');
  const fail = (msg) => { errEl.textContent = msg; errEl.classList.remove('hidden'); };

  if (!email || !email.includes('@')) return fail('Enter a valid email address.');
  if (authMode === 'signup') {
    if (password.length < 12) return fail('Password must be at least 12 characters.');
    if (username.length < 3 || username.length > 32 || !USERNAME_RE.test(username)) {
      return fail('Username must be 3\u201332 lowercase letters or digits, with single - or _ separators.');
    }
  } else if (!password) {
    return fail('Enter your password.');
  }

  const btn = document.getElementById('auth-submit');
  btn.disabled = true;
  try {
    let label;
    if (authMode === 'signup') {
      await s.signup({ email, password, username });
      label = username;
    } else {
      await s.login({ email, password });
      label = email;
    }
    try { sessionStorage.setItem(ACCOUNT_LABEL_KEY, label); } catch (_e) {}
    document.getElementById('auth-password').value = '';
    const resumeSave = pendingSave;
    closeAuthModal();
    renderAccount();
    if (resumeSave) saveCurrentApp();
  } catch (err) {
    fail(mstashErrorMessage(err));
  } finally {
    btn.disabled = false;
  }
}

function signOut() {
  const s = stash();
  if (s) s.logout();
  try { sessionStorage.removeItem(ACCOUNT_LABEL_KEY); } catch (_e) {}
  closeMyApps();
  renderAccount();
}

function resetSaveButton() {
  currentSavedSlug = null;
  const btn = document.getElementById('save-btn');
  if (!btn) return;
  btn.disabled = false;
  btn.textContent = 'Save to My Apps';
  document.getElementById('save-status').textContent = SAVE_HINT;
}

function appRecordSlug(spec, sessionId) {
  const base = String(spec.slug || 'app').toLowerCase()
    .replace(/[^a-z0-9-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 48) || 'app';
  const suffix = String(sessionId || Date.now()).replace(/[^a-z0-9]/gi, '').slice(0, 8).toLowerCase();
  return `${base}-${suffix}`;
}

function appRecord(spec) {
  return {
    title: String(spec.app_name || 'Untitled app').slice(0, 200),
    summary: String(spec.description || '').slice(0, 280),
    visibility: 'private',
    data: {
      spec,
      stack: currentStack,
      engine: (spec.database && spec.database.engine) || '',
      entity_count: (spec.entities || []).length,
      endpoint_count: (spec.endpoints || []).length,
      plan: currentPlan || undefined,
      source: 'appspec-studio',
    },
  };
}

async function saveCurrentApp() {
  const s = stash();
  if (!s || !_specData || !currentSessionId) return;
  if (!s.token) {
    openAuthModal('login', 'Sign in (or create an account) to save this app.');
    pendingSave = true;
    return;
  }
  const btn = document.getElementById('save-btn');
  const status = document.getElementById('save-status');
  const slug = currentSavedSlug || appRecordSlug(_specData, currentSessionId);
  btn.disabled = true;
  btn.textContent = 'Saving\u2026';
  try {
    let note = '';
    try {
      await s.me.save(APPS_TYPE, slug, appRecord(_specData));
    } catch (err) {
      if (err && err.status === 413 && _specData.sample_data) {
        await s.me.save(APPS_TYPE, slug, appRecord({ ..._specData, sample_data: {} }));
        note = ' (without sample data \u2014 it was too large)';
      } else {
        throw err;
      }
    }
    currentSavedSlug = slug;
    btn.textContent = 'Saved';
    status.textContent = `Saved to My Apps${note}.`;
    setTimeout(() => { btn.disabled = false; btn.textContent = 'Save changes'; }, 1500);
  } catch (err) {
    btn.disabled = false;
    btn.textContent = 'Save to My Apps';
    if (handleAuthFailure(err)) { pendingSave = true; return; }
    status.textContent = `Could not save: ${mstashErrorMessage(err)}`;
  }
}

function openMyApps() {
  document.getElementById('myapps-modal').classList.remove('hidden');
  document.body.classList.add('modal-open');
  loadMyApps();
}

function closeMyApps() {
  document.getElementById('myapps-modal').classList.add('hidden');
  document.body.classList.remove('modal-open');
}

function _myAppsMessage(text, tone) {
  const color = tone === 'error' ? 'text-red-300' : 'text-zinc-500';
  return `<div class="text-[11px] ${color} px-1 py-6 text-center">${_esc(text)}</div>`;
}

async function loadMyApps() {
  const s = stash();
  const list = document.getElementById('myapps-list');
  const subtitle = document.getElementById('myapps-subtitle');
  if (!s || !s.token) { list.innerHTML = _myAppsMessage('Sign in to see your saved apps.'); return; }
  list.innerHTML = _myAppsMessage('Loading\u2026');
  const select = ['stack', 'engine', 'entity_count', 'endpoint_count'];
  let page;
  try {
    try {
      page = await s.me.list(APPS_TYPE, { limit: 50, sort: '-updatedAt', select });
    } catch (err) {
      if (err && err.status === 400) page = await s.me.list(APPS_TYPE, { limit: 50 });
      else throw err;
    }
  } catch (err) {
    if (handleAuthFailure(err)) { closeMyApps(); return; }
    list.innerHTML = _myAppsMessage(mstashErrorMessage(err), 'error');
    return;
  }
  const items = (page && page.data) || [];
  subtitle.textContent = `${items.length} saved app${items.length === 1 ? '' : 's'}`;
  if (!items.length) {
    list.innerHTML = _myAppsMessage('No saved apps yet. Generate one, then click \u201cSave to My Apps\u201d.');
    return;
  }
  list.innerHTML = items.map((it) => {
    const d = it.data || {};
    const meta = [d.stack, d.engine, d.entity_count != null ? `${d.entity_count} entities` : '']
      .filter(Boolean).map(_esc).join(' &middot; ');
    const when = it.updatedAt ? new Date(it.updatedAt).toLocaleString() : '';
    return `<div class="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0">
          <div class="text-sm font-semibold text-zinc-200 truncate">${_esc(it.title || it.slug)}</div>
          ${it.summary ? `<div class="text-[11px] text-zinc-500 mt-0.5 line-clamp-2">${_esc(it.summary)}</div>` : ''}
          <div class="text-[10px] text-zinc-600 mt-1">${meta}${meta && when ? ' &middot; ' : ''}${_esc(when)}</div>
        </div>
        <div class="flex flex-col gap-1 shrink-0">
          <button data-action="open" data-slug="${_escAttr(it.slug)}" class="btn-press text-[11px] font-semibold px-2.5 py-1 rounded-md bg-accent/15 border border-accent/30 text-accent-bright hover:bg-accent/25 transition-colors">Open</button>
          <button data-action="delete" data-slug="${_escAttr(it.slug)}" class="text-[10px] text-zinc-600 hover:text-red-300 transition-colors">Delete</button>
        </div>
      </div>
      <div class="myapps-error hidden text-[10px] text-red-300 mt-2"></div>
    </div>`;
  }).join('');
}

document.getElementById('myapps-list').addEventListener('click', (e) => {
  const btn = e.target.closest('button[data-action]');
  if (!btn) return;
  const slug = btn.dataset.slug;
  if (btn.dataset.action === 'open') openSavedApp(slug, btn);
  else if (btn.dataset.action === 'delete') deleteSavedApp(slug, btn);
});

function _cardError(btn, msg) {
  const el = btn.closest('.rounded-xl').querySelector('.myapps-error');
  el.textContent = msg;
  el.classList.remove('hidden');
}

async function openSavedApp(slug, btn) {
  const s = stash();
  if (!s) return;
  btn.disabled = true;
  btn.textContent = 'Opening\u2026';
  try {
    const { data: rec } = await s.me.get(APPS_TYPE, slug);
    const d = (rec && rec.data) || {};
    if (!d.spec) throw new Error('This saved app has no AppSpec document.');
    const res = await fetch('/api/generations/from-spec', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ spec: d.spec, stack: d.stack || 'python-fastapi' }),
    });
    const out = await res.json().catch(() => ({}));
    if (!res.ok) {
      const details = Array.isArray(out.details) ? `: ${out.details.join('; ')}` : '';
      throw new Error((out.error || `HTTP ${res.status}`) + details);
    }
    currentStack = out.stack || d.stack || 'python-fastapi';
    if (d.plan && typeof d.plan === 'object') out.plan = d.plan;
    resetSaveButton();
    document.getElementById('plan-section').classList.add('hidden');
    showGenerationResult(out);
    currentSavedSlug = slug;
    document.getElementById('save-status').textContent =
      `Reopened \u201c${rec.title || slug}\u201d from My Apps \u2014 regenerated from templates, no LLM call.`;
    document.getElementById('pipeline-section').classList.add('hidden');
    document.getElementById('generation-stage').classList.add('hidden');
    document.getElementById('llm-cost-badge').classList.add('hidden');
    collapseHero();
    closeMyApps();
    setTimeout(() => {
      document.getElementById('actions-section').scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 150);
  } catch (err) {
    if (handleAuthFailure(err)) { closeMyApps(); return; }
    btn.disabled = false;
    btn.textContent = 'Open';
    _cardError(btn, mstashErrorMessage(err));
  }
}

async function deleteSavedApp(slug, btn) {
  const s = stash();
  if (!s || !confirm('Delete this saved app? This cannot be undone.')) return;
  btn.disabled = true;
  try {
    await s.me.remove(APPS_TYPE, slug);
    if (currentSavedSlug === slug) resetSaveButton();
    loadMyApps();
  } catch (err) {
    if (handleAuthFailure(err)) { closeMyApps(); return; }
    btn.disabled = false;
    _cardError(btn, mstashErrorMessage(err));
  }
}

(function initAccount() {
  renderAccount();
  const s = stash();
  if (s) s.subscribe(() => renderAccount());
})();

/* ── Preview (opens in new tab) ────────────────────────────── */

function openPreview() {
  if (!currentSessionId) return;
  window.open('/preview/' + currentSessionId, '_blank', 'noopener');
}

</script>
</body>
</html>"""


def render_index_html(mstash_app_key: str = "", mstash_api: str = "") -> str:
    """Return the Studio page, embedding the m-stash client when a publishable key is set."""
    embed = ""
    # Only publishable keys belong in a browser; anything else (e.g. sk_...) is dropped.
    if mstash_app_key.startswith("pk_") and mstash_api.startswith("https://"):
        embed = (
            f'<script src="{html.escape(mstash_api)}/mstash-embed.js" '
            f'data-app-key="{html.escape(mstash_app_key)}" data-persist="session"></script>'
        )
    return HTML.replace("<!--MSTASH_EMBED-->", embed, 1)

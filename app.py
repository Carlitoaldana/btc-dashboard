import streamlit as st
import streamlit.components.v1 as components
st.set_page_config(
    page_title="JC 5M EDGE — Automated 5m Polymarket BTC",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)
# Eliminar márgenes y barras extra de Streamlit para mostrar la maqueta exacta a pantalla completa
st.markdown(
    """
    <style>
        #MainMenu, header, footer {visibility: hidden; height: 0;}
        .block-container {
            padding: 0rem !important;
            max-width: 100% !important;
            background-color: #07090b;
        }
        [data-testid="stAppViewContainer"] {
            background-color: #07090b;
        }
        iframe {
            border: none !important;
            display: block;
            width: 100%;
        }
    </style>
    """,
    unsafe_allow_html=True,
)
HTML_APP = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>JC 5M EDGE — Automated 5m Polymarket BTC</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700&family=JetBrains+Mono:wght@400;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg-obsidian: #07090b;
      --bg-panel: #0d1217;
      --border-hud: #1d2730;
      --emerald: #00e5a0;
      --coral: #ff4d5a;
      --amber: #f5a623;
      --gold: #ffb830;
      /* Dynamic active signal tokens */
      --sig-primary: #00e5a0;
      --sig-secondary: #00c48c;
      --sig-glow: rgba(0, 229, 160, 0.34);
      --sig-sweep: rgba(0, 229, 160, 0.22);
    }
    * {
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }
    html, body {
      margin: 0;
      padding: 0;
      background-color: var(--bg-obsidian);
      background-image:
        radial-gradient(circle at 50% 18%, rgba(0, 229, 160, 0.06) 0%, transparent 45%),
        radial-gradient(circle at 12% 6%, rgba(245, 166, 35, 0.07) 0%, transparent 34%),
        radial-gradient(circle at 88% 82%, rgba(0, 229, 160, 0.04) 0%, transparent 40%),
        repeating-linear-gradient(0deg, rgba(255,255,255,0.012) 0px, rgba(255,255,255,0.012) 1px, transparent 1px, transparent 3px),
        linear-gradient(rgba(255, 255, 255, 0.018) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.018) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 100% 100%, 100% 3px, 28px 28px, 28px 28px;
      color: #f1f5f9;
      font-family: 'Chakra Petch', sans-serif;
      overflow-x: hidden;
      min-height: 100vh;
    }
    .font-mono-tech {
      font-family: 'JetBrains Mono', monospace;
    }
    .hud-panel {
      position: relative;
      background: linear-gradient(180deg, rgba(16, 22, 27, 0.96) 0%, rgba(10, 14, 18, 0.98) 100%);
      border: 1px solid var(--border-hud);
      clip-path: polygon(
        12px 0%,
        calc(100% - 12px) 0%,
        100% 12px,
        100% calc(100% - 12px),
        calc(100% - 12px) 100%,
        12px 100%,
        0% calc(100% - 12px),
        0% 12px
      );
      box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.05),
        0 8px 24px rgba(0, 0, 0, 0.65);
    }
    .hud-panel-gold {
      border-color: rgba(245, 166, 35, 0.45);
      box-shadow:
        inset 0 1px 0 rgba(255, 184, 48, 0.14),
        0 8px 26px rgba(0, 0, 0, 0.7),
        0 0 18px rgba(245, 166, 35, 0.08);
    }
    .hud-title {
      font-size: 0.72rem;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #cbd5e1;
      font-weight: 700;
    }
    .brand-title {
      background: linear-gradient(90deg, #00e5a0 0%, #f5a623 55%, #ffb830 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      filter: drop-shadow(0 0 10px rgba(0, 229, 160, 0.25));
    }
    .glow-emerald {
      color: #00e5a0;
      text-shadow: 0 0 14px rgba(0, 229, 160, 0.42);
    }
    .glow-coral {
      color: #ff4d5a;
      text-shadow: 0 0 14px rgba(255, 77, 90, 0.42);
    }
    .nav-tab {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.1em;
      padding: 0.6rem 1.05rem;
      border-radius: 10px;
      border: 1px solid #1d2730;
      background: #0d1217;
      color: #94a3b8;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.22s ease;
    }
    .nav-tab:hover { border-color: #334155; color: #e2e8f0; }
    .nav-tab.active {
      border-color: #f5a623;
      background: linear-gradient(135deg, rgba(245, 166, 35, 0.18) 0%, rgba(255, 184, 48, 0.08) 100%);
      color: #ffb830;
      box-shadow: 0 0 16px rgba(245, 166, 35, 0.22);
    }
    .tac-btn {
      font-family: 'Chakra Petch', sans-serif;
      font-weight: 700;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      clip-path: polygon(8px 0%, 100% 0%, 100% calc(100% - 8px), calc(100% - 8px) 100%, 0% 100%, 0% 8px);
      transition: transform 0.15s ease, filter 0.2s ease;
      cursor: pointer;
    }
    .tac-btn:active { transform: scale(0.97); }
    .btn-iniciar { background: linear-gradient(135deg, #ffb830 0%, #f5a623 100%); color: #07090b; box-shadow: 0 0 22px rgba(245, 166, 35, 0.35); }
    .btn-pausar  { background: linear-gradient(135deg, #93c5fd 0%, #475569 100%); color: #07090b; box-shadow: 0 0 16px rgba(147, 197, 253, 0.22); }
    .btn-cerrar  { background: linear-gradient(135deg, #ff4d5a 0%, #c92a37 100%); color: #07090b; box-shadow: 0 0 22px rgba(255, 77, 90, 0.35); }
    .mode-pill {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.68rem;
      font-weight: 800;
      letter-spacing: 0.1em;
      padding: 4px 12px;
      border-radius: 999px;
      border: 1px solid #f5a623;
      background: rgba(245, 166, 35, 0.14);
      color: #ffb830;
      cursor: pointer;
      transition: all 0.25s ease;
    }
    .mode-pill.is-real {
      border-color: #00e5a0;
      background: rgba(0, 229, 160, 0.15);
      color: #00e5a0;
      box-shadow: 0 0 12px rgba(0, 229, 160, 0.28);
    }
    .hud-input, .hud-select, .hud-textarea {
      background: #090d12;
      border: 1px solid #24303a;
      border-radius: 8px;
      color: #f1f5f9;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.85rem;
      padding: 0.55rem 0.75rem;
      outline: none;
      transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .hud-input:focus, .hud-select:focus, .hud-textarea:focus {
      border-color: #f5a623;
      box-shadow: 0 0 0 2px rgba(245, 166, 35, 0.18);
    }
    @keyframes spinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    @keyframes spinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
    @keyframes corePulse { 0%, 100% { transform: scale(0.96); opacity: 0.45; } 50% { transform: scale(1.04); opacity: 0.9; } }
    @keyframes pulseDot { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(1.25); } }
    @keyframes pulseRing { 0% { r: 4; opacity: 1; } 100% { r: 10; opacity: 0; } }
    @keyframes caliperBreathe { 0%, 100% { opacity: 0.5; filter: drop-shadow(0 0 3px var(--sig-primary)); } 50% { opacity: 1; filter: drop-shadow(0 0 9px var(--sig-primary)); } }
    @keyframes coreRipple { 0% { transform: scale(0.3); opacity: 0.7; } 100% { transform: scale(1.25); opacity: 0; } }
    @keyframes tipPulse { 0%, 100% { opacity: 0.78; filter: drop-shadow(0 0 4px #ffb830); } 50% { opacity: 1; filter: drop-shadow(0 0 12px #ffffff); } }
    .pulse-dot { animation: pulseDot 1.5s ease-in-out infinite; }
    .pulse-ring { animation: pulseRing 1.8s ease-out infinite; }
    .led-tip-pulse { animation: tipPulse 1.1s ease-in-out infinite; }
    .emblem-sweep-rot { transform-origin: 24px 24px; animation: spinCW 4.2s linear infinite; }
    .dial-stage { position: relative; width: 300px; height: 300px; display: flex; align-items: center; justify-content: center; }
    @media (min-width: 640px) { .dial-stage { width: 356px; height: 356px; } }
    .dial-bezel {
      position: absolute; inset: 0; border-radius: 50%;
      background:
        conic-gradient(from 45deg, rgba(255,255,255,0.06), rgba(0,0,0,0.6), rgba(255,255,255,0.05), rgba(0,0,0,0.7), rgba(255,255,255,0.06)),
        radial-gradient(circle at 50% 35%, #192229 0%, #090d11 70%, #050709 100%);
      border: 1.5px solid rgba(148, 163, 184, 0.24);
      box-shadow: 0 20px 55px rgba(0, 0, 0, 0.85), 0 0 38px var(--sig-glow), inset 0 2px 3px rgba(255, 255, 255, 0.16), inset 0 -4px 12px rgba(0, 0, 0, 0.9);
      pointer-events: none; transition: box-shadow 0.45s ease;
    }
    .caliper-ring { position: absolute; inset: -4px; pointer-events: none; animation: caliperBreathe 2.8s ease-in-out infinite; }
    .radar-sweep {
      position: absolute; inset: 11.5%; border-radius: 50%;
      background: conic-gradient(from 0deg, transparent 0deg, transparent 255deg, rgba(0, 229, 160, 0.04) 295deg, var(--sig-sweep) 354deg, var(--sig-primary) 359.2deg, rgba(255, 255, 255, 0.85) 360deg);
      opacity: 0.7; animation: spinCW 3.8s linear infinite; pointer-events: none;
      -webkit-mask-image: radial-gradient(circle, transparent 52%, black 54%, black 98%, transparent 100%);
      mask-image: radial-gradient(circle, transparent 52%, black 54%, black 98%, transparent 100%);
    }
    .dial-ambient { position: absolute; inset: 21%; border-radius: 50%; background: radial-gradient(circle, var(--sig-glow) 0%, transparent 72%); animation: corePulse 3s ease-in-out infinite; pointer-events: none; }
    .dial-core-glass {
      position: absolute; inset: 21.5%; border-radius: 50%;
      background: radial-gradient(circle at 50% 22%, rgba(255, 255, 255, 0.08) 0%, transparent 45%), radial-gradient(circle at 50% 50%, #0d1419 0%, #06090c 78%, #030406 100%);
      border: 1.5px solid rgba(148, 163, 184, 0.22);
      box-shadow: inset 0 2px 10px rgba(255, 255, 255, 0.1), inset 0 -10px 24px rgba(0, 0, 0, 0.92), 0 0 24px rgba(0, 0, 0, 0.8);
      overflow: hidden; pointer-events: none;
    }
    .core-ripple { position: absolute; inset: 10%; border-radius: 50%; border: 1px solid var(--sig-primary); animation: coreRipple 2.8s cubic-bezier(0.22, 1, 0.36, 1) infinite; pointer-events: none; }
    .core-grid { position: absolute; inset: 0; background-image: linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px); background-size: 16px 16px; opacity: 0.55; pointer-events: none; }
    .svg-layer-cw { transform-origin: 180px 180px; animation: spinCW 42s linear infinite; }
    .svg-layer-ccw { transform-origin: 180px 180px; animation: spinCCW 24s linear infinite; }
    .svg-core-ring { transform-origin: 180px 180px; animation: corePulse 2.8s ease-in-out infinite; transition: stroke 0.45s ease; }
    .core-dir-pill {
      display: inline-flex; align-items: center; gap: 4px; padding: 2px 12px; border-radius: 999px;
      font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; font-weight: 800; letter-spacing: 0.12em;
      border: 1px solid #00e5a0; background: rgba(0, 229, 160, 0.14); color: #00e5a0;
      box-shadow: 0 0 14px rgba(0, 229, 160, 0.38); transition: all 0.35s ease;
    }
    .sig-pill {
      font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; font-weight: 700; padding: 5px 14px;
      border-radius: 999px; border: 1px solid #26343c; background: #0d1318; color: #94a3b8;
      transition: all 0.25s ease; cursor: pointer;
    }
    .sig-pill.active-up { background: rgba(0, 229, 160, 0.16); border-color: #00e5a0; color: #00e5a0; box-shadow: 0 0 14px rgba(0, 229, 160, 0.3); }
    .sig-pill.active-down { background: rgba(255, 77, 90, 0.16); border-color: #ff4d5a; color: #ff4d5a; box-shadow: 0 0 14px rgba(255, 77, 90, 0.3); }
    .sig-pill.active-auto { background: rgba(245, 166, 35, 0.16); border-color: #f5a623; color: #ffb830; box-shadow: 0 0 14px rgba(245, 166, 35, 0.3); }
    .pressure-track { height: 10px; border-radius: 999px; background: #0d1216; border: 1px solid #1d2730; overflow: hidden; display: flex; }
    .pressure-up { height: 100%; background: linear-gradient(90deg, #00c48c 0%, #00e5a0 100%); box-shadow: 0 0 12px rgba(0, 229, 160, 0.45); transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1); }
    .pressure-down { height: 100%; background: linear-gradient(90deg, #ff4d5a 0%, #e11d48 100%); box-shadow: 0 0 12px rgba(255, 77, 90, 0.4); transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1); }
    .pos-marker { box-shadow: 0 0 12px #ffb830, 0 0 20px #ffffff; transition: left 0.55s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.45s ease, border-color 0.45s ease, background-color 0.45s ease; }
    .pos-marker.is-winning { background: #d1fae5; border-color: #00e5a0; box-shadow: 0 0 14px #00e5a0, 0 0 26px rgba(0, 229, 160, 0.7); }
    .pos-marker.is-losing { background: #ffe4e6; border-color: #ff4d5a; box-shadow: 0 0 14px #ff4d5a, 0 0 26px rgba(255, 77, 90, 0.7); }
    .log-scroll::-webkit-scrollbar { width: 5px; height: 5px; }
    .log-scroll::-webkit-scrollbar-track { background: #080b0e; }
    .log-scroll::-webkit-scrollbar-thumb { background: #243038; border-radius: 4px; }
      #cfgBrainEnabled {background:radial-gradient(circle at 15px 50%,#edf3fa 10px,transparent 11px),#475569}
    #cfgBrainEnabled:checked {background:radial-gradient(circle at 37px 50%,#081812 10px,transparent 11px),#00e5a0}
  </style>
</head>
<body class="p-2.5 sm:p-4 lg:p-5">
  <!-- Toast Notification -->
  <div id="toast" class="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 px-4 py-2 rounded-lg border border-[#f5a623]/70 bg-[#0d1217]/95 text-[#f1f5f9] font-mono-tech text-xs shadow-[0_0_24px_rgba(245,166,35,0.3)] opacity-0 pointer-events-none transition-all duration-300 text-center max-w-[92vw]"></div>
  <div class="max-w-6xl mx-auto flex flex-col gap-3 sm:gap-4">
    <!-- =========================================================
         HEADER
         ========================================================= -->
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3 px-1">
      <div class="flex flex-col items-start gap-2">
        <div class="flex items-center gap-3">
          <svg class="w-12 h-12 shrink-0 drop-shadow-[0_0_12px_rgba(212,162,76,0.32)]" viewBox="0 0 48 48" fill="none" aria-label="JC 5M EDGE Luxury Emblem">
            <defs>
              <linearGradient id="goldOuterGrad" x1="4" y1="4" x2="44" y2="44" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#ffd97d" />
                <stop offset="32%" stop-color="#d4a24c" />
                <stop offset="68%" stop-color="#9a6d1f" />
                <stop offset="100%" stop-color="#ffd97d" />
              </linearGradient>
              <radialGradient id="obsidianTealBg" cx="50%" cy="38%" r="65%">
                <stop offset="0%" stop-color="#0d353e" />
                <stop offset="55%" stop-color="#08242b" />
                <stop offset="100%" stop-color="#03080a" />
              </radialGradient>
              <linearGradient id="sweepTurqGrad" x1="24" y1="6" x2="42" y2="24" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#1ee3cf" stop-opacity="0.85" />
                <stop offset="100%" stop-color="#1ee3cf" stop-opacity="0" />
              </linearGradient>
              <linearGradient id="jcTextGrad" x1="14" y1="15" x2="34" y2="33" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#fff4d1" />
                <stop offset="48%" stop-color="#ffd97d" />
                <stop offset="100%" stop-color="#c99335" />
              </linearGradient>
              <filter id="emblemGlow" x="-30%" y="-30%" width="160%" height="160%">
                <feGaussianBlur stdDeviation="1" result="blur" />
                <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
              </filter>
            </defs>
            <circle cx="24" cy="24" r="22.2" stroke="url(#goldOuterGrad)" stroke-width="2.4" />
            <circle cx="24" cy="24" r="19.6" fill="url(#obsidianTealBg)" stroke="#ffd97d" stroke-opacity="0.45" stroke-width="0.7" />
            <g stroke="#ffd97d" stroke-opacity="0.72" stroke-width="1" stroke-linecap="round">
              <line x1="24" y1="2.2" x2="24" y2="4.4" /><line x1="24" y1="43.6" x2="24" y2="45.8" />
              <line x1="2.2" y1="24" x2="4.4" y2="24" /><line x1="43.6" y1="24" x2="45.8" y2="24" />
            </g>
            <circle cx="24" cy="24" r="16.2" stroke="#1ee3cf" stroke-opacity="0.35" stroke-width="0.8" />
            <circle cx="24" cy="24" r="12.2" stroke="#1ee3cf" stroke-opacity="0.22" stroke-width="0.7" stroke-dasharray="2.5 2.5" />
            <g class="emblem-sweep-rot">
              <path d="M 24 24 L 24 7.8 A 16.2 16.2 0 0 1 39.2 18.4 Z" fill="url(#sweepTurqGrad)" opacity="0.45" />
              <line x1="24" y1="24" x2="24" y2="7.8" stroke="#1ee3cf" stroke-width="1.2" stroke-linecap="round" filter="url(#emblemGlow)" />
              <circle cx="24" cy="7.8" r="1.2" fill="#a7f3d0" />
            </g>
            <text x="24" y="29.4" text-anchor="middle" font-family="'Chakra Petch', sans-serif" font-weight="800" font-size="16" letter-spacing="0.6" fill="url(#jcTextGrad)" filter="url(#emblemGlow)">JC</text>
            <circle cx="24" cy="34.8" r="1.4" fill="#1ee3cf" class="pulse-dot" />
          </svg>
          <div class="flex flex-col">
            <h1 class="brand-title text-2xl sm:text-4xl font-bold tracking-[0.14em] leading-none">
              JC 5M EDGE
            </h1>
            <p class="font-mono-tech text-[10px] sm:text-xs tracking-[0.18em] text-[#cbd5e1] mt-1">
              POLYMARKET BTC · 5 MIN
            </p>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <div id="statusBadge" class="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#00e5a0]/70 bg-[#00e5a0]/10 text-[#00e5a0] font-mono-tech text-[11px] font-bold tracking-[0.12em]">
            <span id="statusDot" class="w-2 h-2 rounded-full bg-[#00e5a0] pulse-dot"></span>
            <span id="statusText">PAUSADO</span>
          </div>
          <button id="headerModePill" type="button" onclick="toggleAccountMode()" class="mode-pill" title="Simulación PAPER">
            PAPER
          </button>
          <div id="roundIdBadge" class="px-2.5 py-1 rounded-full bg-[#0d1217] border border-[#1d2730] font-mono-tech text-[10px] text-[#ffb830] font-bold">
            BTC-5M #409
          </div>
        </div>
      </div>
      <div class="flex flex-col items-start md:items-end gap-1.5 font-mono-tech text-[11px] text-[#cbd5e1]">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#0d1217] border border-[#1d2730]">
          <span id="feedDot" class="w-2 h-2 rounded-full bg-[#00e5a0] pulse-dot"></span>
          <span id="feedStatusText">POLYMARKET · <span id="feedLatency" class="text-[#00e5a0] font-bold">--</span></span>
        </div>
        <div class="text-[10px] text-[#94a3b8] tracking-wider px-1">
          SESIÓN: <span id="headerSessionClock" class="text-[#e2e8f0]">MIAMI · --:--:--</span>
        </div>
      </div>
    </header>
    <!-- =========================================================
         NAVIGATION TABS
         ========================================================= -->
    <nav class="flex items-center gap-2 overflow-x-auto log-scroll pb-1 px-1" aria-label="Navegación principal">
      <button id="tabBtn-radar" type="button" onclick="switchTab('radar')" class="nav-tab active flex items-center gap-1.5">
        <span>◎</span> RADAR / CEREBRO
      </button>
      <button id="tabBtn-config" type="button" onclick="switchTab('config')" class="nav-tab flex items-center gap-1.5">
        <span>⚙</span> CONFIGURACIÓN
      </button>
      <button id="tabBtn-conexion" type="button" onclick="switchTab('conexion')" class="nav-tab flex items-center gap-1.5">
        <span>⚡</span> CONEXIÓN
      </button>
    </nav>
    <!-- =========================================================
         TAB 1: RADAR / CEREBRO
         ========================================================= -->
    <main id="tabPanel-radar" class="flex flex-col gap-3 sm:gap-4">
      <!-- 3-Column Hero Grid -->
      <section class="grid grid-cols-1 lg:grid-cols-12 gap-3 sm:gap-4 items-center">
        <!-- LEFT METRICS -->
        <div class="lg:col-span-3 flex flex-col gap-3 order-2 lg:order-1">
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-1">GANANCIA ABIERTA NETA</div>
            <div id="openPnlCardVal" class="font-mono-tech text-2xl sm:text-3xl font-extrabold glow-emerald leading-none transition-colors duration-300">
              $0.00
            </div>
            <div id="openPnlCardSub" class="font-mono-tech text-[10px] text-[#94a3b8] mt-1">
              Esperando señal del cerebro
            </div>
          </div>
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-1">BTC · POLYMARKET 5 MIN</div>
            <div id="btcLivePrice" class="font-mono-tech text-2xl sm:text-3xl font-extrabold text-[#f1f5f9] leading-none tracking-wider">--</div>
            <div id="btcTargetSub" class="font-mono-tech text-lg sm:text-xl font-bold text-[#cbd5e1] mt-2">Target: —</div>
            <div id="btcTargetDiff" class="font-mono-tech text-lg sm:text-xl font-bold mt-1 text-[#94a3b8]">Diferencia: —</div>
          </div>
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-1">HORA MIAMI</div>
            <div id="nyClock" class="font-mono-tech text-xl sm:text-2xl font-extrabold text-[#f1f5f9] leading-none tracking-wider">
              --:--:--
            </div>
            <div class="font-mono-tech text-[10px] text-[#00e5a0] mt-1">
              EST / EDT · EN VIVO
            </div>
          </div>
        </div>
        <!-- CENTER HOLOGRAPHIC RADAR -->
        <div class="lg:col-span-6 flex flex-col items-center justify-center order-1 lg:order-2 py-2">
          <div class="dial-stage">
            <div class="dial-bezel"></div>
            <svg class="caliper-ring" viewBox="0 0 380 380" aria-hidden="true">
              <path d="M 30 92 L 30 48 Q 30 30 48 30 L 92 30" fill="none" stroke="var(--sig-primary)" stroke-width="2.5" stroke-linecap="round" />
              <path d="M 288 30 L 332 30 Q 350 30 350 48 L 350 92" fill="none" stroke="var(--sig-primary)" stroke-width="2.5" stroke-linecap="round" />
              <path d="M 350 288 L 350 332 Q 350 350 332 350 L 288 350" fill="none" stroke="var(--sig-primary)" stroke-width="2.5" stroke-linecap="round" />
              <path d="M 92 350 L 48 350 Q 30 350 30 332 L 30 288" fill="none" stroke="var(--sig-primary)" stroke-width="2.5" stroke-linecap="round" />
            </svg>
            <div id="dialAmbient" class="dial-ambient"></div>
            <div id="radarSweep" class="radar-sweep"></div>
            <div class="dial-core-glass">
              <div class="core-grid"></div>
              <div class="core-ripple"></div>
            </div>
            <svg id="radialGauge" class="relative z-10 w-full h-full" viewBox="0 0 360 360" aria-label="Radar radial de señal UP/DOWN">
              <defs>
                <filter id="glowActive" x="-45%" y="-45%" width="190%" height="190%">
                  <feGaussianBlur stdDeviation="2.8" result="blur" />
                  <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                </filter>
              </defs>
              <g id="outerCalibRing" class="svg-layer-cw"></g>
              <circle id="telemetryRing" cx="180" cy="180" r="144" fill="none" stroke="rgba(0, 229, 160, 0.42)" stroke-width="2" stroke-dasharray="14 8 3 8" class="svg-layer-ccw" filter="url(#glowActive)" />
              <g id="progressSegments"></g>
              <circle id="coreRing" cx="180" cy="180" r="102" fill="none" stroke="#00e5a0" stroke-width="1.6" stroke-dasharray="24 10 5 10" class="svg-core-ring" filter="url(#glowActive)" />
            </svg>
            <div class="absolute inset-0 z-20 flex flex-col items-center justify-center text-center px-6 pointer-events-none">
              <div class="font-mono-tech text-[9.5px] sm:text-[10.5px] font-bold tracking-[0.22em] text-[#94a3b8]">
                TENDENCIA BTC
              </div>
              <div id="signalPill" class="core-dir-pill mt-1.5">
                <span id="signalDir">--</span>
              </div>
              <div id="signalPercent" class="font-mono-tech text-3xl sm:text-[2.5rem] font-extrabold leading-none tracking-tight mt-1.5" style="color:#f8fafc; text-shadow: 0 0 22px rgba(0,229,160,0.65);">--</div>
              <div id="signalStatus" style="font-size:10px;color:#ffbf56;display:none"></div>
              <div id="roundTimer" class="font-mono-tech text-lg sm:text-xl font-extrabold tracking-[0.16em] mt-1.5 px-2.5 py-0.5 rounded bg-black/45 border border-white/10" style="color:#00e5a0;">
                05:00
              </div>
            </div>
          </div>
          <div class="mt-3 flex items-center justify-center gap-2">
            <button id="btnAuto" type="button" onclick="switchTab('config')" class="sig-pill active-auto">◎ CEREBRO AUTOMÁTICO</button>
          </div>
          <div id="entryDecision" aria-live="polite" class="mt-3 max-w-[340px] text-center text-xs text-[#ffb830]">Analizando entrada</div>
          <div class="w-full max-w-[340px] mt-3.5 px-1">
            <div class="flex items-center justify-between font-mono-tech text-[11px] font-bold tracking-wider mb-1.5">
              <span id="pressureUpLabel" class="text-[#00e5a0]">--</span>
              <span class="text-[9px] text-[#64748b] tracking-[0.16em]">PRESIÓN LIBRO BTC</span>
              <span id="pressureDownLabel" class="text-[#ff4d5a]">--</span>
            </div>
            <div class="pressure-track">
              <div id="pressureUpBar" class="pressure-up" style="width: 74%;"></div>
              <div id="pressureDownBar" class="pressure-down" style="width: 26%;"></div>
            </div>
          </div>
        </div>
        <!-- RIGHT METRICS -->
        <div class="lg:col-span-3 flex flex-col gap-3 order-3">
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-1">SALDO TRAS CIERRES</div>
            <div id="accountCashVal" class="font-mono-tech text-2xl sm:text-3xl font-extrabold glow-emerald leading-none">
              $200.00
            </div>
          </div>
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-2">PROGRESO DE META</div>
            <div class="font-mono-tech flex items-center justify-between gap-2 mb-2">
              <span id="goalProgressPct" class="text-2xl font-extrabold text-[#00e5a0]">0%</span>
              <span id="goalProgressTarget" class="text-sm font-bold text-[#ffb830]">Meta $300.00</span>
            </div>
            <div role="progressbar" id="goalProgressTrack" aria-label="Progreso de meta" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" style="height:10px;background:#253039;border-radius:8px;overflow:hidden">
              <div id="goalProgressBar" style="height:100%;width:0%;background:#00e5a0;border-radius:8px;transition:width .3s"></div>
            </div>
            <div id="goalProgressRemaining" class="font-mono-tech text-xs text-[#cbd5e1] mt-2">Faltan $300.00</div>
          </div>
          <div class="hud-panel p-4 flex flex-col justify-center">
            <div class="hud-title mb-1">CONTABILIDAD REALIZADA</div>
            <div id="accountingSummary" class="font-mono-tech text-xs font-bold text-[#f1f5f9]">
              0 rondas · <span class="text-[#00e5a0]">0G</span> / <span class="text-[#ff4d5a]">0P</span>
            </div>
            <div class="font-mono-tech text-[11px] text-[#cbd5e1] mt-1">
              Compra <span id="activeStakeSummary" class="text-[#ffb830] font-bold">--</span>
            </div>
          </div>
        </div>
      </section>
      <!-- MOTOR DE INDICADORES RÁPIDOS (CEREBRO 5M) -->
      <section class="hud-panel p-4 sm:p-5">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div class="hud-title text-[#ffb830]">🧠 MOTOR DE SEÑALES RÁPIDAS (ORDER FLOW 5M)</div>
          <div id="brainDecisionBadge" class="font-mono-tech text-[11px] font-bold px-2.5 py-0.5 rounded bg-[#00e5a0]/15 border border-[#00e5a0]/50 text-[#00e5a0]">
            ESCANEO ACTIVO
          </div>
        </div>
        <div class="grid grid-cols-2 lg:grid-cols-5 gap-2.5 font-mono-tech text-xs">
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>OBI</span><span id="indObiVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indObiBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 0%;"></div>
            </div>
          </div>
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>CVD</span><span id="indCvdVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indCvdBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 0%;"></div>
            </div>
          </div>
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>MOMENTUM</span><span id="indMomVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indMomBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 0%;"></div>
            </div>
          </div>
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>EDGE TARGET</span><span id="indEdgeVal" class="text-[#ffb830] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indEdgeBar" class="h-full bg-[#ffb830] transition-all duration-300" style="width: 0%;"></div>
            </div>
          </div>
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>FUERZA</span><span id="indStrVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indStrBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 0%;"></div>
            </div>
          </div>
        </div>
      </section>
      <!-- OPERACIÓN ABIERTA -->
      <section class="hud-panel p-4 sm:p-5">
        <div class="flex items-center justify-between mb-3">
          <div class="hud-title text-[#f1f5f9]">OPERACIÓN ABIERTA (AUTOMÁTICA)</div>
          <div id="posTag" class="font-mono-tech text-[11px] font-bold text-[#94a3b8] tracking-wider">
            SIN POSICIÓN · ESCANEANDO
          </div>
        </div>
        <div class="grid grid-cols-3 items-end mb-2 font-mono-tech">
          <div class="text-left">
            <div class="text-[10px] text-[#ff4d5a] font-bold tracking-wider">PICO NETO</div>
            <div id="stopCentsDisplay" class="text-base sm:text-xl font-extrabold text-[#ff4d5a]">--¢</div>
          </div>
          <div class="text-center">
            <div class="text-[10px] text-[#94a3b8] font-bold tracking-wider">
              ENTRADA <span id="entryCentsDisplay" class="text-[#cbd5e1]">--¢</span>
            </div>
            <div id="livePriceDisplay" class="text-base sm:text-xl font-extrabold text-[#cbd5e1] transition-colors duration-300">
              --¢ <span class="text-xs font-bold">($0.00)</span>
            </div>
          </div>
          <div class="text-right">
            <div class="text-[10px] text-[#ffb830] font-bold tracking-wider">DECISIÓN</div>
            <div id="targetCentsDisplay" class="text-xs sm:text-base font-extrabold text-[#ffb830]">AUTO</div>
          </div>
        </div>
        <div class="relative w-full h-3 sm:h-3.5 rounded-full bg-[#13191e] border border-[#243038]">
          <div class="absolute inset-0 rounded-full bg-gradient-to-r from-[#ff4d5a] via-[#ffb830] to-[#00e5a0]"></div>
          <div id="posMarker" class="pos-marker absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-5 h-5 rounded-full border-2 border-white bg-[#1e293b]" style="left: 50%;"></div>
        </div>
        <div id="posDistanceText" class="mt-2.5 text-center font-mono-tech text-xs text-[#94a3b8]">
          El cerebro evalúa el precio y el coste de operar antes de comprar.
        </div>
      </section>
      <!-- 3 ACTION BUTTONS -->
      <section class="grid grid-cols-3 gap-2.5 sm:gap-4">
        <button type="button" onclick="setBotState('EN LÍNEA')" class="tac-btn btn-iniciar py-3.5 sm:py-4 text-xs sm:text-base flex items-center justify-center gap-1.5 sm:gap-2">
          <span>▶</span> INICIAR
        </button>
        <button type="button" onclick="setBotState('PAUSADO')" class="tac-btn btn-pausar py-3.5 sm:py-4 text-xs sm:text-base flex items-center justify-center gap-1.5 sm:gap-2">
          <span>⏸</span> PAUSAR
        </button>
        <button type="button" onclick="closeActivePosition('MANUAL')" class="tac-btn btn-cerrar py-3.5 sm:py-4 text-xs sm:text-base flex items-center justify-center gap-1.5 sm:gap-2">
          <span>■</span> CERRAR TODO
        </button>
      </section>
      <!-- HISTORIAL DE RONDAS -->
      <section class="hud-panel p-4 sm:p-5">
        <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
          <div class="flex items-center gap-2.5">
            <div class="hud-title text-[#f1f5f9]">HISTORIAL DE RONDAS</div>
            <span class="px-2 py-0.5 rounded bg-[#00e5a0]/12 border border-[#00e5a0]/40 text-[#00e5a0] font-mono-tech text-[10px] font-bold">
              BTC 5M
            </span>
          </div>
          <div class="flex flex-wrap items-center gap-2 font-mono-tech text-[11px] font-bold">
            <span class="px-3 py-1 rounded-full bg-[#090d12] border border-[#1d2730] text-[#cbd5e1]">
              CIERRES: <strong id="histTotalCount" class="text-[#f1f5f9]">0</strong>
            </span>
            <span class="px-3 py-1 rounded-full bg-[#00e5a0]/12 border border-[#00e5a0]/45 text-[#00e5a0]">
              GANADAS: <strong id="histWinCount">0</strong>
            </span>
            <span class="px-3 py-1 rounded-full bg-[#ff4d5a]/12 border border-[#ff4d5a]/45 text-[#ff4d5a]">
              PERDIDAS: <strong id="histLossCount">0</strong>
            </span>
            <span class="px-3 py-1 rounded-full bg-[#ffb830]/12 border border-[#ffb830]/45 text-[#ffb830]">
              ACIERTOS: <strong id="histWinRate">0%</strong>
            </span>
          </div>
        </div>
        <div id="trialStatus" class="font-mono-tech text-xs text-[#ffb830] mb-3"></div>
        <div id="paperStats" class="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3"></div>
        <button type="button" class="tac-btn btn-iniciar w-full py-3 mb-3" onclick="downloadHistory()">DESCARGAR CSV</button>
        <div id="historyStorageStatus" class="font-mono-tech text-xs text-[#94a3b8]"></div>
        <div id="historyNet" class="font-mono-tech text-sm font-bold"></div>
        <div id="roundHistoryBody" class="flex flex-col gap-2"></div>
        <button id="historyMore" onclick="historyLimit+=20;renderRoundHistory()" class="hud-input w-full py-3 text-[#ffb830] hidden">Ver más operaciones</button>
      </section>
    </main>
    <!-- =========================================================
         TAB 2: CONFIGURACIÓN
         ========================================================= -->
    <section id="tabPanel-config" class="hidden flex-col gap-4">
      <div class="hud-panel hud-panel-gold p-4 sm:p-6">
        <h2 class="font-mono-tech text-sm font-bold tracking-[0.16em] text-[#ffb830] pb-4">CONFIGURACIÓN</h2>
        <div class="grid grid-cols-2 gap-3 mb-4 font-mono-tech" aria-live="polite">
          <div class="rounded-lg bg-[#080d12] p-3">
            <div class="text-xs text-[#94a3b8]">Saldo simulado</div>
            <div id="cfgBalance" class="text-xl font-bold mt-1 text-[#f1f5f9]">--</div>
          </div>
          <div class="rounded-lg bg-[#080d12] p-3">
            <div class="text-xs text-[#94a3b8]">Disponible</div>
            <div id="cfgAvailable" class="text-xl font-bold mt-1 text-[#00e5a0]">--</div>
          </div>
        </div>
        <div class="divide-y divide-[#253039] border-t border-[#253039]">
          <label class="flex items-center justify-between gap-3 py-5" for="cfgBrainEnabled">
            <span class="font-semibold">Cerebro automático<small id="modeText" class="block mt-1 text-[#ffb830]">Máximo 95¢ · Tras un stop, espera la próxima ronda</small></span>
            <input id="cfgBrainEnabled" type="checkbox" role="switch" checked onchange="showMode()"
              style="appearance:none;width:52px;height:30px;flex-shrink:0;border-radius:20px;cursor:pointer">
          </label>
          <label class="flex items-center justify-between gap-3 py-5" for="cfgCapital">
            <span class="font-semibold">Capital a usar ($)<small id="cfgRemaining" class="block mt-1 text-[#94a3b8] font-mono-tech"></small></span>
            <input id="cfgCapital" type="number" inputmode="decimal" min="0.01" step="0.01" class="hud-input" style="width:112px;font-size:16px" oninput="previewPurchase()" />
          </label>
          <label class="flex items-center justify-between gap-3 py-5" for="cfgStakePct">
            <span class="font-semibold">Inversión por compra (%)<small id="purchasePreview" class="block mt-1 text-[#00e5a0] font-mono-tech"></small></span>
            <select id="cfgStakePct" onchange="previewPurchase()" class="hud-select" style="width:112px;font-size:16px;color-scheme:dark;appearance:auto">
              <option value="1">1%</option><option value="2">2%</option><option value="3">3%</option><option value="5" selected>5%</option><option value="10">10%</option><option value="15">15%</option><option value="20">20%</option><option value="25">25%</option>
            </select>
          </label>
          <label class="flex items-center justify-between gap-3 py-5" for="cfgStopLoss">
            <span class="font-semibold">Stop Loss (%)<small id="stopPreview" class="block mt-1 text-[#ff4d5a] font-mono-tech"></small></span>
            <input id="cfgStopLoss" type="number" inputmode="numeric" min="1" max="99" step="1" value="50" class="hud-input" style="width:112px;font-size:16px" oninput="previewPurchase()" />
          </label>
        </div>
        <div id="customOrders" hidden>
          <label for="cfgMaxPrice" class="flex items-center justify-between gap-3 py-4 border-t border-[#253039]">
            <span class="font-semibold">Precio máximo de compra</span>
            <select id="cfgMaxPrice" class="hud-select" style="width:124px;font-size:16px;color-scheme:dark;appearance:auto"><option value="1">1¢</option><option value="2">2¢</option><option value="3">3¢</option><option value="4">4¢</option><option value="5">5¢</option><option value="6">6¢</option><option value="7">7¢</option><option value="8">8¢</option><option value="9">9¢</option><option value="10">10¢</option><option value="11">11¢</option><option value="12">12¢</option><option value="13">13¢</option><option value="14">14¢</option><option value="15">15¢</option><option value="16">16¢</option><option value="17">17¢</option><option value="18">18¢</option><option value="19">19¢</option><option value="20">20¢</option><option value="21">21¢</option><option value="22">22¢</option><option value="23">23¢</option><option value="24">24¢</option><option value="25">25¢</option><option value="26">26¢</option><option value="27">27¢</option><option value="28">28¢</option><option value="29">29¢</option><option value="30">30¢</option><option value="31">31¢</option><option value="32">32¢</option><option value="33">33¢</option><option value="34">34¢</option><option value="35">35¢</option><option value="36">36¢</option><option value="37">37¢</option><option value="38">38¢</option><option value="39">39¢</option><option value="40">40¢</option><option value="41">41¢</option><option value="42">42¢</option><option value="43">43¢</option><option value="44">44¢</option><option value="45">45¢</option><option value="46">46¢</option><option value="47">47¢</option><option value="48">48¢</option><option value="49">49¢</option><option value="50">50¢</option><option value="51">51¢</option><option value="52">52¢</option><option value="53">53¢</option><option value="54">54¢</option><option value="55" selected>55¢</option><option value="56">56¢</option><option value="57">57¢</option><option value="58">58¢</option><option value="59">59¢</option><option value="60">60¢</option><option value="61">61¢</option><option value="62">62¢</option><option value="63">63¢</option><option value="64">64¢</option><option value="65">65¢</option><option value="66">66¢</option><option value="67">67¢</option><option value="68">68¢</option><option value="69">69¢</option><option value="70">70¢</option><option value="71">71¢</option><option value="72">72¢</option><option value="73">73¢</option><option value="74">74¢</option><option value="75">75¢</option><option value="76">76¢</option><option value="77">77¢</option><option value="78">78¢</option><option value="79">79¢</option><option value="80">80¢</option><option value="81">81¢</option><option value="82">82¢</option><option value="83">83¢</option><option value="84">84¢</option><option value="85">85¢</option><option value="86">86¢</option><option value="87">87¢</option><option value="88">88¢</option><option value="89">89¢</option><option value="90">90¢</option><option value="91">91¢</option><option value="92">92¢</option><option value="93">93¢</option><option value="94">94¢</option><option value="95">95¢</option></select>
          </label>
          <label for="cfgTakeProfit" class="flex items-center justify-between gap-3 py-4 border-t border-[#253039]">
            <span class="font-semibold">Take profit</span>
            <select id="cfgTakeProfit" class="hud-select" style="width:124px;font-size:16px;color-scheme:dark;appearance:auto"><option value="2">2¢</option><option value="3">3¢</option><option value="4">4¢</option><option value="5">5¢</option><option value="6">6¢</option><option value="7">7¢</option><option value="8">8¢</option><option value="9">9¢</option><option value="10">10¢</option><option value="11">11¢</option><option value="12">12¢</option><option value="13">13¢</option><option value="14">14¢</option><option value="15">15¢</option><option value="16">16¢</option><option value="17">17¢</option><option value="18">18¢</option><option value="19">19¢</option><option value="20">20¢</option><option value="21">21¢</option><option value="22">22¢</option><option value="23">23¢</option><option value="24">24¢</option><option value="25">25¢</option><option value="26">26¢</option><option value="27">27¢</option><option value="28">28¢</option><option value="29">29¢</option><option value="30">30¢</option><option value="31">31¢</option><option value="32">32¢</option><option value="33">33¢</option><option value="34">34¢</option><option value="35">35¢</option><option value="36">36¢</option><option value="37">37¢</option><option value="38">38¢</option><option value="39">39¢</option><option value="40">40¢</option><option value="41">41¢</option><option value="42">42¢</option><option value="43">43¢</option><option value="44">44¢</option><option value="45">45¢</option><option value="46">46¢</option><option value="47">47¢</option><option value="48">48¢</option><option value="49">49¢</option><option value="50">50¢</option><option value="51">51¢</option><option value="52">52¢</option><option value="53">53¢</option><option value="54">54¢</option><option value="55">55¢</option><option value="56">56¢</option><option value="57">57¢</option><option value="58">58¢</option><option value="59">59¢</option><option value="60">60¢</option><option value="61">61¢</option><option value="62">62¢</option><option value="63">63¢</option><option value="64">64¢</option><option value="65">65¢</option><option value="66">66¢</option><option value="67">67¢</option><option value="68">68¢</option><option value="69">69¢</option><option value="70">70¢</option><option value="71">71¢</option><option value="72">72¢</option><option value="73">73¢</option><option value="74">74¢</option><option value="75">75¢</option><option value="76">76¢</option><option value="77">77¢</option><option value="78">78¢</option><option value="79">79¢</option><option value="80" selected>80¢</option><option value="81">81¢</option><option value="82">82¢</option><option value="83">83¢</option><option value="84">84¢</option><option value="85">85¢</option><option value="86">86¢</option><option value="87">87¢</option><option value="88">88¢</option><option value="89">89¢</option><option value="90">90¢</option><option value="91">91¢</option><option value="92">92¢</option><option value="93">93¢</option><option value="94">94¢</option><option value="95">95¢</option><option value="96">96¢</option><option value="97">97¢</option><option value="98">98¢</option><option value="99">99¢</option></select>
          </label>
          <label for="cfgMaxEntries" class="flex items-center justify-between gap-3 py-4 border-t border-[#253039]">
            <span class="font-semibold">Compras por ronda</span>
            <select id="cfgMaxEntries" class="hud-select" style="width:124px;font-size:16px;color-scheme:dark;appearance:auto"><option value="0">Sin límite</option><option value="1" selected>1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option><option value="6">6</option><option value="7">7</option><option value="8">8</option><option value="9">9</option><option value="10">10</option><option value="11">11</option><option value="12">12</option><option value="13">13</option><option value="14">14</option><option value="15">15</option><option value="16">16</option><option value="17">17</option><option value="18">18</option><option value="19">19</option><option value="20">20</option><option value="21">21</option><option value="22">22</option><option value="23">23</option><option value="24">24</option><option value="25">25</option><option value="26">26</option><option value="27">27</option><option value="28">28</option><option value="29">29</option><option value="30">30</option><option value="31">31</option><option value="32">32</option><option value="33">33</option><option value="34">34</option><option value="35">35</option><option value="36">36</option><option value="37">37</option><option value="38">38</option><option value="39">39</option><option value="40">40</option><option value="41">41</option><option value="42">42</option><option value="43">43</option><option value="44">44</option><option value="45">45</option><option value="46">46</option><option value="47">47</option><option value="48">48</option><option value="49">49</option><option value="50">50</option><option value="51">51</option><option value="52">52</option><option value="53">53</option><option value="54">54</option><option value="55">55</option><option value="56">56</option><option value="57">57</option><option value="58">58</option><option value="59">59</option><option value="60">60</option><option value="61">61</option><option value="62">62</option><option value="63">63</option><option value="64">64</option><option value="65">65</option><option value="66">66</option><option value="67">67</option><option value="68">68</option><option value="69">69</option><option value="70">70</option><option value="71">71</option><option value="72">72</option><option value="73">73</option><option value="74">74</option><option value="75">75</option><option value="76">76</option><option value="77">77</option><option value="78">78</option><option value="79">79</option><option value="80">80</option><option value="81">81</option><option value="82">82</option><option value="83">83</option><option value="84">84</option><option value="85">85</option><option value="86">86</option><option value="87">87</option><option value="88">88</option><option value="89">89</option><option value="90">90</option><option value="91">91</option><option value="92">92</option><option value="93">93</option><option value="94">94</option><option value="95">95</option><option value="96">96</option><option value="97">97</option><option value="98">98</option><option value="99">99</option><option value="100">100</option></select>
          </label>
          <div class="text-xs text-[#94a3b8] py-2">Compra con señal confirmada hasta tu límite. Vende al alcanzar tu objetivo si queda ganancia neta.</div>
        </div>
        <div id="modeNote" class="text-xs text-[#94a3b8] mt-3">Los cambios se aplican a las próximas compras.</div>
        <button type="button" onclick="saveConfig()" class="tac-btn btn-iniciar w-full mt-5 py-3.5 text-sm">
          GUARDAR
        </button>
      </div>
    </section>
    <!-- =========================================================
         TAB 3: CONEXIÓN
         ========================================================= -->
    <section id="tabPanel-conexion" class="hidden flex-col gap-4">
      <div class="hud-panel hud-panel-gold p-4 sm:p-6">
        <h2 class="font-mono-tech text-sm font-bold tracking-[0.16em] text-[#ffb830] uppercase pb-3 mb-4 border-b border-[#1d2730]">
          CONEXIÓN POLYMARKET · PAPER
        </h2>
        <div id="connStatusBanner" class="p-3.5 rounded-lg border border-[#00e5a0]/35 bg-[#00e5a0]/10 text-[#f1f5f9] text-sm mb-5">
          Comprobando datos públicos…
        </div>
        <div class="flex flex-col gap-4">
          <div class="rounded-lg border border-[#1d2730] bg-[#0b1118] p-3 font-mono-tech text-xs text-[#cbd5e1]">
            <div class="text-[#ffb830] font-bold mb-1">CUENTA REAL · NO CONECTADA</div>
            En automático, desde un 10% de ganancia neta se intenta vender al perder el 25% del pico si aún hay beneficio. Solo simulación. El saldo y las órdenes son de prueba. Esta versión no admite claves ni envía órdenes reales.
          </div>
          <p id="connHelperText" class="font-mono-tech text-xs text-[#94a3b8]">
            PAPER con feed oficial público. Sin target/BTC vigentes no se permiten compras.
          </p>
          <div>
            <button type="button" onclick="connectPolymarket()" class="tac-btn btn-iniciar px-8 py-3 text-sm">
              VERIFICAR DATOS PÚBLICOS
            </button>
          </div>
        </div>
      </div>
    </section>
  </div>
  <script>
    // =========================================================
    // ESTADO GLOBAL DEL SIMULADOR + CEREBRO 5M
    // =========================================================
    let isRealMode = false;
    let botRunning = false;
    let roundNumber = 409;
    let roundSecondsLeft = 300;
    let entriesThisRound = 0;
    // Capital y configuración
    let accountCash = 200.00; let assignedCapital=200;
    let metaBalance = 300.00;
    let stakePct = 5;

    // Datos de mercado en vivo (Binance Spot con fallback suave)
    let btcSpot = 0;
    let roundTargetBtc = 0;
    let lastBtcSpot = 0;
    let emaFast = 0;
    let emaSlow = 0;
    let cvdWindow = 0;
    let polyUpCents = 50;
    let polyDownCents = 50;
    // Posición abierta actual
    let activePos = null; // { direction, entryCents, stopCents, targetCents, stakeUsd, contracts, currentCents }
    const roundHistoryData = [];
    let historyLimit=20,historyRevision=null;
    const cents=v=>Number(Number(v).toFixed(2))+'¢';
    function roundLabel(start){
      const n=Number(start);
      if(!Number.isFinite(n)||n<1000000000)return 'Ronda actual';
      const fmt=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit',hour12:true});
      return fmt.format(new Date(n*1000))+' – '+fmt.format(new Date((n+300)*1000));
    }
    const cx = 180;
    const cy = 180;
    // =========================================================
    // Datos del servidor
    // =========================================================
    const $ = id => document.getElementById(id);
    const clamp = x => Math.max(-1,Math.min(1,x));
    let trades=[], samples=[], bids=new Map(), asks=new Map(), bookAt=0, tradeAt=0, oracleAt=0, oraclePrice=null, target=null, market=null, quotes={}, polyAt=0, locked=null, busy=false, emaAt=0, candle=[];
    const parse = x => typeof x==='string'?JSON.parse(x):x;
    function socket(url,onopen,onmessage){
      const ws=new WebSocket(url); let heartbeat;
      ws.onopen=()=>{onopen(ws); heartbeat=setInterval(()=>{if(url.includes('polymarket'))ws.send('PING')},5000)};
      ws.onmessage=e=>{try{onmessage(JSON.parse(e.data))}catch(err){}};
      ws.onclose=()=>{clearInterval(heartbeat);setTimeout(()=>socket(url,onopen,onmessage),2000)};
      ws.onerror=()=>ws.close();
    }
    let serverState=null, pendingCommand=null, initialized=false;
    window.addEventListener('message',e=>{if(e.source!==window.parent||e.data?.type!=='streamlit:render')return;const f=e.data.args?.feed;if(!f?.state)return;serverState=f;renderServer(f);});
    function componentMessage(type,extra={}){window.parent.postMessage({isStreamlitMessage:true,type,...extra},'*')}
    componentMessage('streamlit:componentReady',{apiVersion:1});
    let lastFrameHeight=0;
    function resizeFrame(){const content=document.querySelector('body > .max-w-6xl');const h=Math.ceil((content?content.getBoundingClientRect().bottom+window.scrollY:document.body.scrollHeight)+32);if(h!==lastFrameHeight){lastFrameHeight=h;componentMessage('streamlit:setFrameHeight',{height:h});}}
    new ResizeObserver(resizeFrame).observe(document.querySelector('body > .max-w-6xl')||document.body);
    window.addEventListener('resize',resizeFrame);setInterval(resizeFrame,1000);resizeFrame();
    let requestSequence=0; let bootToken=null;
    const commandQueue=[]; let lastSend=0;
    function transmit(value){value.revision=historyRevision;lastSend=Date.now();componentMessage('streamlit:setComponentValue',{value,dataType:'json'});}
    function sendCommand(action,config={}){
      if(action!=='poll'){if(!bootToken){showToast('Esperando conexión al servidor');return;}commandQueue.push({id:Date.now()+'-'+Math.random(),action,config,bootToken});showToast('Enviando '+action+'…');}
      if(!pendingCommand && commandQueue.length){pendingCommand=commandQueue.shift();transmit(pendingCommand);}
      else if(pendingCommand){if(Date.now()-lastSend>=1500)transmit(pendingCommand);}
      else transmit({id:Date.now()+'-'+Math.random(),action:'poll'});
    }
    setInterval(()=>sendCommand('poll'),1000);
    function pollLiveBtcPrice(){sendCommand('poll')}
    function renderServer(f){
      if(bootToken!==f.bootToken){bootToken=f.bootToken;pendingCommand=null;commandQueue.length=0;initialized=false;}
      if(pendingCommand && f.ack===pendingCommand.id){pendingCommand=null;if(f.ack!==checkRequested)showToast(f.notice||'Orden recibida');if(commandQueue.length)sendCommand('poll');}
      const v=f.state;
      if(Array.isArray(v.history) && historyRevision!==f.revision){
        roundHistoryData.splice(0,roundHistoryData.length,...v.history);
        historyRevision=f.revision;
        renderRoundHistory();
      }
      ({accountCash,assignedCapital,metaBalance,stakePct,activePos,roundNumber,botRunning}=v);
      if(!initialized || (pendingCommand==null && f.ack && f.ack!==window.settingsAck)){
        window.settingsAck=f.ack;
        initialized=true;
        $('cfgBrainEnabled').checked=v.brainEnabled;
        $('cfgMaxPrice').value=String(v.maxEntryPriceCents);
        $('cfgTakeProfit').value=String(v.takeProfitCents);
        $('cfgStopLoss').value=String(v.stopLossPct);
        $('cfgMaxEntries').value=String(v.maxEntriesPerRound);
        showMode();
        const menu=$('cfgStakePct');
        if(!Array.from(menu.options).some(opt=>Number(opt.value)===stakePct)){
          menu.add(new Option(stakePct+'%',String(stakePct)));
        }
        menu.value=String(stakePct);
        $('cfgCapital').value=v.tradingCapital.toFixed(2);

        previewPurchase();
        renderRoundHistory();
      }
      $('btnAuto').textContent=v.brainEnabled?'◎ CEREBRO AUTOMÁTICO':'◎ COMPRAS CONFIGURADAS';
      $('btnAuto').classList.toggle('active-auto',v.brainEnabled);
      $('historyStorageStatus').textContent=f.storageError||'Guardado en servidor';$('statusText').textContent=botRunning?'EN LÍNEA':'PAUSADO';$('accountCashVal').textContent='$'+accountCash.toFixed(2);const goalPct=f.goal.percent;$('goalProgressPct').textContent=goalPct.toFixed(2)+'%';$('goalProgressTarget').textContent='Meta $'+metaBalance.toFixed(2);$('goalProgressBar').style.width=goalPct+'%';$('goalProgressTrack').setAttribute('aria-valuenow',goalPct.toFixed(2));$('goalProgressRemaining').textContent=f.goal.reached?'Meta alcanzada':'Faltan $'+f.goal.remaining.toFixed(2);
      $('activeStakeSummary').textContent='$'+f.purchaseUsd.toFixed(2)+' de $'+v.tradingCapital.toFixed(2);
      $('cfgBalance').textContent='$'+accountCash.toFixed(2);
      $('cfgAvailable').textContent='$'+f.available.toFixed(2);
      $('cfgRemaining').textContent='Para el bot $'+f.botAvailable.toFixed(2);

      $('trialStatus').textContent=(v.test500?roundHistoryData.length+' / 500 cierres':'Fin por meta')+' · Disponible $'+f.available.toFixed(2)+' · '+v.pendingPositions.length+' pendientes';
      $('roundIdBadge').textContent='BTC-5M '+roundLabel(roundNumber);
      // Conexión (feedAlive) ≠ vigencia del precio (btcFresh)
      const feedOk = f.feedAlive === true;
      if (feedOk) {
        $('feedLatency').textContent = f.btcFresh ? 'Servidor activo' : 'Servidor activo · BTC sin tick nuevo';
        $('feedDot').style.background = f.btcFresh ? '#00e5a0' : '#ffb830';
      } else {
        $('feedLatency').textContent = f.error || 'Reconectando…';
        $('feedDot').style.background = '#ff4d5a';
      }
      // El spot de referencia jamás se compara con la apertura oficial.
      const useSpot=Number.isFinite(f.spot);
      $('btcLivePrice').textContent=f.btcFresh?'$'+Number(f.btc).toFixed(2):'ESPERANDO PRECIO';
      const validTarget=Number.isFinite(f.target) && f.target>0;
      const diff=f.btcFresh && Number.isFinite(f.btc) && validTarget ? Math.round((f.btc-f.target)*100)/100 : null;
      $('btcTargetSub').textContent=validTarget?'Target: $'+f.target.toFixed(2):'Target: —';
      $('btcTargetDiff').style.color=diff==null||diff===0?'#94a3b8':diff<0?'#ff4d5a':'#00e5a0';
      $('btcTargetDiff').textContent=diff==null?'Diferencia: —':diff===0?'$0.00 · En el target':(diff>0?'+':'-')+'$'+Math.abs(diff).toFixed(2)+(diff>0?' por encima':' por debajo');
      const checks = [
        ['Apertura (target oficial)', f.target != null, f.target],
        ['Feed Polymarket (conexión)', feedOk, null],
        ['BTC oficial TWAP vigente', f.btcFresh, f.btc],
        ['Spot de referencia Coinbase', useSpot, f.spot],
        ['Libros UP y DOWN', f.booksOk],
        ['Libro y operaciones Coinbase', f.coinbaseOk]
      ];
      const ready = checks.every(row=>row[1]);
      $('connStatusBanner').innerHTML = checks.map(([name,ok,value]) =>
        '<div>'+name+' · <strong style="color:'+(ok?'#00e5a0':'#ffb830')+'">'+
        (ok ? (value == null ? 'OK' : '$'+Number(value).toFixed(2)) : 'PENDIENTE')+'</strong></div>').join('');
      $('connHelperText').textContent=ready?'Datos públicos disponibles.':(feedOk && !f.btcFresh ? 'Conexión OK · esperando tick BTC para actualizar la señal.' : 'Esperando datos vigentes.');
      $('connHelperText').textContent+=' '+(f.cbDetail||'');
      if(checkRequested && f.ack===checkRequested){
        checkRequested=null;
        showToast($('connHelperText').textContent);
      }
      quotes=f.quotes||{};

      applyPressureUI(f.pressureUp);
      const signal=f.signal;
      const note=$('signalStatus');
      note.textContent=signal?.status||'Sin datos vigentes';
      note.style.display='block';
      if(signal?.direction){
        applySignalUI(signal.direction,signal.score);
        if(Number.isFinite(signal.delta)){
          $('signalPercent').textContent=(signal.delta>0?'+':'')+signal.delta.toFixed(2)+' USD';
        }
      }else{
        drawProgressArc(0,'UP');
        $('signalDir').textContent=signal?'NEUTRO':'SIN DATOS';
        $('signalPercent').textContent=signal?.score===50?'50/100':'--';
        const tint='#94a3b8';
        document.documentElement.style.setProperty('--sig-primary',tint);
        document.documentElement.style.setProperty('--sig-glow','rgba(148,163,184,0.25)');
        document.documentElement.style.setProperty('--sig-sweep','rgba(148,163,184,0.2)');
        $('signalPill').style.color=$('signalPill').style.borderColor=$('roundTimer').style.color=tint;
        $('coreRing').setAttribute('stroke',tint);
      }
      $('brainDecisionBadge').textContent=signal?.label||f.error||'Esperando datos';
      for(const id of ['Obi','Cvd','Mom','Edge','Str']){
        $('ind'+id+'Val').textContent='--';
        $('ind'+id+'Bar').style.width='0%';
      }
      for(const [id,val,num] of signal?.ind||[]){
        $('ind'+id+'Val').textContent=val;
        $('ind'+id+'Bar').style.width=Math.min(100,Math.abs(num)*100)+'%';
        $('ind'+id+'Bar').style.background=$('ind'+id+'Val').style.color=num>=0?'#00e5a0':'#ff4d5a';
      }
      if(activePos){if(f.positionFresh && f.mark)updateActivePosition(f.mark);else{resetPositionUI();$('posDistanceText').textContent='Esperando precio de venta';$('openPnlCardVal').textContent='--';$('openPnlCardSub').textContent='Sin cotización vigente';$('posTag').textContent='POSICIÓN ABIERTA · SIN COTIZACIÓN VIGENTE';$('livePriceDisplay').textContent='--¢';}}else{resetPositionUI();$('posTag').textContent='SIN POSICIÓN · ESCANEANDO';$('openPnlCardVal').textContent='$0.00';$('openPnlCardSub').textContent='Sin posición abierta';$('livePriceDisplay').textContent='--¢';}
      $('entryDecision').textContent=activePos?'Posición '+activePos.direction+' · '+(activePos.decision||'Abierta'):
        !botRunning?'Compras pausadas':f.entryStatus||'Analizando entrada';
      if(f.notice&&f.notice!==window.lastNotice){window.lastNotice=f.notice;showToast(f.notice);}
    }
    // =========================================================
    // EJECUCIÓN Y GESTIÓN DE TRADES EN SIMULACIÓN
    // =========================================================

    function resetPositionUI(){
      $('entryCentsDisplay').textContent='--¢'; $('stopCentsDisplay').textContent='--¢';
      $('targetCentsDisplay').textContent='--¢'; $('posMarker').style.left='50%';
      $('posMarker').className='pos-marker absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-5 h-5 rounded-full border-2 border-white bg-[#1e293b]';
      $('posDistanceText').textContent='Sin operación abierta';
      $('livePriceDisplay').className='text-base sm:text-xl font-extrabold text-[#cbd5e1]';
    }
    function updateActivePosition(mark) {
      if (!activePos) return;
      const cur = mark.bid; if(!Number.isFinite(cur)||cur<0||cur>100){$("livePriceDisplay").textContent="SIN BID";return;}
      activePos.currentCents = cur;
      const pnlUsd = mark.net;
      const isWin = pnlUsd >= 0;
      // Actualizar UI
      document.getElementById('posTag').textContent = `POLYMARKET · ${activePos.direction} @ ${cents(activePos.entryCents)} ($${activePos.stakeUsd.toFixed(2)})`;
      document.getElementById('posTag').className = `font-mono-tech text-[11px] font-bold tracking-wider ${activePos.direction === 'UP' ? 'text-[#00e5a0]' : 'text-[#ff4d5a]'}`;
      $('stopCentsDisplay').textContent='$'+(activePos.peakNet??pnlUsd).toFixed(2);
      document.getElementById('entryCentsDisplay').textContent = `${cents(activePos.entryCents)}`;
      $('targetCentsDisplay').textContent=activePos.sell?'VENDER':'MANTENER';
      const pnlStr = `${isWin ? '+' : '-'}$${Math.abs(pnlUsd).toFixed(2)}`;
      document.getElementById('livePriceDisplay').innerHTML = `${cents(cur)} <span class="text-xs font-bold">(${pnlStr} · ${(100*pnlUsd/activePos.stakeUsd).toFixed(2)}%)</span>`;
      document.getElementById('livePriceDisplay').className = `text-base sm:text-xl font-extrabold ${isWin ? 'text-[#00e5a0]' : 'text-[#ff4d5a]'}`;
      document.getElementById('openPnlCardVal').textContent = pnlStr;
      document.getElementById('openPnlCardVal').className = `font-mono-tech text-2xl sm:text-3xl font-extrabold leading-none ${isWin ? 'glow-emerald' : 'glow-coral'}`;
      $('openPnlCardSub').textContent=activePos.direction+' · '+cents(cur)+' · '+((activePos.mode==='configured'?'TP '+activePos.targetCents+'¢ · ':'')+(activePos.decision||'Evaluando posición'));
      const ratio=cur/100;
      const leftPct = Math.max(0, Math.min(100, ratio * 100)).toFixed(1);
      const marker = document.getElementById('posMarker');
      marker.style.left = `${leftPct}%`;
      marker.className = `pos-marker absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-5 h-5 rounded-full border-2 ${isWin ? 'is-winning' : 'is-losing'}`;
      $('posDistanceText').textContent='SL '+activePos.stopPct+'% (−$'+(activePos.stakeUsd*activePos.stopPct/100).toFixed(2)+') · '+(activePos.mode==='configured'?'TP '+activePos.targetCents+'¢ · ':'')+(activePos.decision||'Evaluando posición');
    }
    function closeActivePosition(reason){if(!activePos || window.confirm('¿Cerrar manualmente a precio disponible? Puedes perder dinero.'))sendCommand('close');}
    // =========================================================
    // RENDER HISTORIAL
    // =========================================================
    function renderStats(){
      const rows=roundHistoryData.slice().reverse(),n=rows.length;
      const initial=n?rows[0].saldo-rows[0].net:assignedCapital;
      let net=0,fees=0,loss=0,wins=0,run=0,worst=0,peak=initial,dd=0,ddPct=0;
      for(const r of rows){
        net+=r.net;fees+=r.comisiones;
        if(r.net<0){loss++;run++;worst=Math.max(run,worst);}
        else{run=0;if(r.net>0)wins++;}
        peak=Math.max(peak,r.saldo);
        dd=Math.max(dd,peak-r.saldo);
        ddPct=Math.max(ddPct,100*(peak-r.saldo)/peak);
      }
      const usd=x=>(x<-.000001?'-':'')+'$'+Math.abs(x).toFixed(2);
      const metrics=[['Ganancia neta',usd(net)],['Rentabilidad',(100*net/initial).toFixed(2)+'%'],
        ['Comisiones estimadas',usd(fees)],['Media por cierre',usd(n?net/n:0)],
        ['Peor racha',worst+' pérdidas'],['Caída máx. al cierre',usd(dd)+' · '+ddPct.toFixed(2)+'%']];
      $('paperStats').innerHTML=metrics.map(([k,v])=>'<div class="rounded-lg bg-[#090d12] p-3"><div class="text-xs text-[#94a3b8]">'+k+'</div><div class="font-mono-tech font-bold text-sm mt-1" style="color:'+(v.startsWith('-')?'#ff6477':'#f1f5f9')+'">'+v+'</div></div>').join('');
      $('accountingSummary').textContent=n+' operaciones · '+wins+'G / '+loss+'P · '+(n-wins-loss)+' empates';
      $('historyNet').textContent='Antes de comisiones '+usd(net+fees)+' · Comisiones estimadas '+usd(fees)+' · Neto '+usd(net);
      $('historyNet').style.color=net>=0?'#00e5a0':'#ff4d5a';
    }
    function historyCSV(){
      const rows=roundHistoryData.slice().reverse();
      if(!rows.length)return '';
      const cols=Array.from(new Set(rows.flatMap(r=>Object.keys(r)))).filter(k=>k!=='pnl');
      const cell=v=>'"'+String(typeof v==='object' && v!==null?JSON.stringify(v):(v??'')).replaceAll('"','""')+'"';
      return [cols.join(','),...rows.map(r=>cols.map(k=>cell(r[k])).join(','))].join('\r\n');
    }
    function downloadHistory(){
      const csv=historyCSV();
      if(!csv){showToast('Aún no hay operaciones cerradas');return;}
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
      a.download='JC_BTC_5M_'+roundHistoryData.length+'_cierres.csv';
      document.body.appendChild(a);a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    }
    const historyTimeFmt=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
    const historyDateFmt=new Intl.DateTimeFormat('es-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'});
    function historyTime(utc,local){
      if(typeof utc==='string' && /(?:Z|[+-]\d{2}:?\d{2})$/i.test(utc)){
        const d=new Date(utc);
        if(Number.isFinite(d.getTime()))return historyTimeFmt.format(d);
      }
      const m=String(local||'').match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
      if(m && Number(m[1])<24){return m[1].padStart(2,'0')+':'+m[2]+':'+(m[3]||'00');}
      return '—';
    }
    function historyDate(utc,fallback){
      if(typeof utc==='string' && /(?:Z|[+-]\d{2}:?\d{2})$/i.test(utc)){
        const d=new Date(utc);if(Number.isFinite(d.getTime()))return historyDateFmt.format(d);
      }
      return typeof fallback==='string' && /^\d{4}-\d{2}-\d{2}$/.test(fallback)?fallback:'';
    }
    const historyMoney=(v,decimals=2)=>v!=null&&v!==''&&Number.isFinite(Number(v))?'$'+Number(v).toFixed(decimals):'—';
    function renderRoundHistory(){
      const total=roundHistoryData.length,wins=roundHistoryData.filter(r=>r.resultado==='GANADA').length,losses=roundHistoryData.filter(r=>r.resultado==='PERDIDA').length;
      const reasons={'TIME':'Fin de ronda próximo','ROOM':'Poco recorrido restante','NET':'Mínimo neto','TP':'Take Profit','SL':'Stop Loss','SL (deslizamiento)':'Stop Loss','MANUAL':'Cierre manual','EXPIRE_WIN':'Liquidación oficial','EXPIRE_LOSS':'Liquidación oficial','TRAIL':'Protección de ganancias','REV':'Reversión','EXHAUST':'Agotamiento','MISTAKE':'Cambio de tendencia'};
      $('roundHistoryBody').innerHTML=roundHistoryData.slice(0,historyLimit).map(r=>`<article class="rounded-xl border border-[#26343d] bg-[#0b1014] px-3 py-2 flex items-center justify-between gap-2">
        <div class="min-w-0 flex-1"><div class="text-xs font-bold text-[#f1f5f9]">BTC · <span style="color:${r.senal==='UP'?'#00e5a0':'#ff4d5a'}">${r.senal}</span> · ${reasons[r.motivo]||r.motivo}</div>
        <div class="text-[11px] text-[#94a3b8] mt-1">${cents(r.entry)} → ${cents(r.exit)} · ${historyDate(r.cierreUTC,r.fecha)} ${historyTime(r.cierreUTC,r.cierre||r.hora)} · Comisión ${historyMoney(r.comisiones)}</div></div>
        <span class="text-sm font-bold whitespace-nowrap" style="color:${r.net>=0?'#00e5a0':'#ff4d5a'}">${r.pnl}</span></article>`).join('')||'<p class="text-[#94a3b8] text-xs">Sin operaciones cerradas.</p>';
      $('historyMore').classList.toggle('hidden',total<=historyLimit);$('historyMore').textContent=`Ver más (${Math.min(historyLimit,total)} de ${total})`;
      $('histTotalCount').textContent=total;$('histWinCount').textContent=wins;$('histLossCount').textContent=losses;$('histWinRate').textContent=(total?Math.round(wins/total*100):0)+'%';
      renderStats();
    }
    // =========================================================
    // RADAR Y NAVEGACIÓN
    // =========================================================
    function switchTab(tab) {
      ['radar', 'config', 'conexion'].forEach(id => {
        const panel = document.getElementById(`tabPanel-${id}`);
        const btn = document.getElementById(`tabBtn-${id}`);
        if (id === tab) { panel.classList.remove('hidden'); panel.classList.add('flex'); btn.classList.add('active'); }
        else { panel.classList.add('hidden'); panel.classList.remove('flex'); btn.classList.remove('active'); }
      });
    }
    function buildOuterCalibrationRing() {
      const container = document.getElementById('outerCalibRing');
      container.innerHTML = '';
      for (let i = 0; i < 72; i++) {
        const angle = ((i / 72) * 360 - 90) * (Math.PI / 180);
        const r1 = i % 9 === 0 ? 156 : (i % 3 === 0 ? 160 : 163);
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', cx + Math.cos(angle) * r1); line.setAttribute('y1', cy + Math.sin(angle) * r1);
        line.setAttribute('x2', cx + Math.cos(angle) * 171); line.setAttribute('y2', cy + Math.sin(angle) * 171);
        line.setAttribute('stroke', i % 9 === 0 ? 'rgba(226, 232, 240, 0.72)' : 'rgba(148, 163, 184, 0.28)');
        line.setAttribute('stroke-width', i % 9 === 0 ? '2' : '1');
        container.appendChild(line);
      }
    }
    function drawProgressArc(percent, direction) {
      const container = document.getElementById('progressSegments');
      container.innerHTML = '';
      const activeCount = Math.round((percent / 100) * 60);
      const isUp = direction === 'UP';
      for (let i = 0; i < 60; i++) {
        const angle = ((i / 60) * 360 - 90) * (Math.PI / 180);
        const r2 = i % 5 === 0 ? 133 : 129;
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', cx + Math.cos(angle) * 113); line.setAttribute('y1', cy + Math.sin(angle) * 113);
        line.setAttribute('x2', cx + Math.cos(angle) * r2); line.setAttribute('y2', cy + Math.sin(angle) * r2);
        line.setAttribute('stroke-width', i % 5 === 0 ? '4.8' : '3.8'); line.setAttribute('stroke-linecap', 'round');
        if (i < activeCount) {
          line.setAttribute('stroke', i === activeCount - 1 ? '#ffb830' : (isUp ? '#00e5a0' : '#ff4d5a'));
        } else {
          line.setAttribute('stroke', 'rgba(30, 41, 49, 0.72)');
        }
        container.appendChild(line);
      }
    }
    function applySignalUI(direction, percent) {
      const root = document.documentElement;
      const isUp = direction === 'UP';
      root.style.setProperty('--sig-primary', isUp ? '#00e5a0' : '#ff4d5a');
      root.style.setProperty('--sig-glow', isUp ? 'rgba(0, 229, 160, 0.34)' : 'rgba(255, 77, 90, 0.34)');
      root.style.setProperty('--sig-sweep', isUp ? 'rgba(0, 229, 160, 0.22)' : 'rgba(255, 77, 90, 0.22)');
      document.getElementById('signalDir').textContent = isUp ? '▲ UP' : '▼ DOWN';
      const pill = document.getElementById('signalPill');
      pill.style.borderColor = isUp ? '#00e5a0' : '#ff4d5a';
      pill.style.color = isUp ? '#00e5a0' : '#ff4d5a';
      document.getElementById('signalPercent').textContent = percent==null ? "--" : `${percent}/100`;
      document.getElementById('coreRing').setAttribute('stroke', isUp ? '#00e5a0' : '#ff4d5a');
      document.getElementById('roundTimer').style.color = isUp ? '#00e5a0' : '#ff4d5a';
      drawProgressArc(percent ?? 0, direction);
    }
    function applyPressureUI(upPct) {
      if (upPct == null) {
        $('pressureUpLabel').textContent='-- UP'; $('pressureDownLabel').textContent='-- DOWN';
        $('pressureUpBar').style.width='0%'; $('pressureDownBar').style.width='0%'; return;
      }
      document.getElementById('pressureUpBar').style.width = `${upPct}%`;
      document.getElementById('pressureDownBar').style.width = `${100 - upPct}%`;
      document.getElementById('pressureUpLabel').textContent = `${upPct}% UP`;
      document.getElementById('pressureDownLabel').textContent = `${100 - upPct}% DOWN`;
    }
    function setBotState(state){sendCommand(state==='EN LÍNEA'?'start':'pause');}
    function toggleAccountMode(){showToast('Solo PAPER');}
    function showMode(){
      const auto=$('cfgBrainEnabled').checked;
      $('customOrders').hidden=auto;
      $('modeText').textContent=auto?'Máximo 95¢ · Tras un stop, espera la próxima ronda':'Compras configuradas · tú eliges los límites';
    }
    function previewPurchase(){
      const pct=Number($('cfgStakePct').value);
      const cap=Number($('cfgCapital').value);
      const cents=Math.round(Math.round(cap*100)*Math.round(pct*100)/10000);
      $('purchasePreview').textContent=cap>0 && cents>0?'$'+(cents/100).toFixed(2)+' por compra':'Revisa el importe';
      const sl=Number($('cfgStopLoss').value);
      $('stopPreview').textContent=Number.isInteger(sl)&&sl>=1&&sl<=99&&cents>0?'Activación del stop: -$'+(cents*sl/10000).toFixed(2)+' netos':'Revisa el porcentaje';
    }
    function saveConfig(){
      const stakePct=Number($('cfgStakePct').value);

      if(!(stakePct>=.01 && stakePct<=100)){
        showToast('Selecciona el porcentaje por compra');
        return;
      }
      const tradingCapital=Number($('cfgCapital').value);
      if(!(tradingCapital>0 && Number.isFinite(tradingCapital))){
        showToast('Indica el capital que quieres usar');
        return;
      }
      const stopLossPct=Number($('cfgStopLoss').value);
      if(!Number.isInteger(stopLossPct)||stopLossPct<1||stopLossPct>99){
        showToast('Stop Loss: indica un porcentaje entre 1 y 99');
        return;
      }
      const config={tradingCapital,stakePct,stopLossPct,brainEnabled:$('cfgBrainEnabled').checked};
      if(!config.brainEnabled){
        config.maxEntryPriceCents=Number($('cfgMaxPrice').value);
        config.takeProfitCents=Number($('cfgTakeProfit').value);
        config.maxEntriesPerRound=Number($('cfgMaxEntries').value);
        if(config.maxEntryPriceCents>=config.takeProfitCents){
          showToast('El take profit debe superar el precio máximo de compra');
          return;
        }
      }
      sendCommand('config',config);
    }
    let checkRequested=null;
    function connectPolymarket() {
      if(!bootToken || pendingCommand || commandQueue.length){showToast('Esperando al servidor');return;}
      sendCommand('verify');
      checkRequested=pendingCommand.id;
      $('connHelperText').textContent='Consultando el estado del servidor…';
    }
    // =========================================================
    // RELOJ Y CICLO DE RONDA DE 5 MINUTOS
    // =========================================================
    function tickClocks() {
      const now = new Date();
      document.getElementById('nyClock').textContent = now.toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour12: true, hour: 'numeric', minute: '2-digit', second: '2-digit' });
      document.getElementById('headerSessionClock').textContent = `MIAMI · ${now.toLocaleTimeString('es-US', { timeZone: 'America/New_York', hour12: true, hour: 'numeric', minute: '2-digit', second: '2-digit' })}`;
      roundSecondsLeft=Math.max(0,300-Math.floor(Date.now()/1000)%300);
      const mm = String(Math.floor(roundSecondsLeft / 60)).padStart(2, '0');
      const ss = String(roundSecondsLeft % 60).padStart(2, '0');
      document.getElementById('roundTimer').textContent = `${mm}:${ss}`;
    }
    let toastTimer = null;
    function showToast(msg) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.classList.remove('opacity-0', 'pointer-events-none');
      t.classList.add('opacity-100');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => { t.classList.remove('opacity-100'); t.classList.add('opacity-0', 'pointer-events-none'); }, 2600);
    }
    // INIT
    buildOuterCalibrationRing();
    resetPositionUI();
    renderRoundHistory();tickClocks();setInterval(tickClocks,1000);sendCommand('poll');
  </script>
</body>
</html>"""
# El componente conserva su estado JS mientras Streamlit entrega datos del servidor.
import asyncio, datetime, json, pathlib, tempfile, threading, time
import requests
class OfficialFeed:
    """
    Apertura de la ronda: Gamma y consulta cruzada con crypto-price.
    Si falta Gamma, exigir además un punto TWAP en el instante exacto de apertura.
    BTC en vivo (precio oficial de ronda):
      GET /api/crypto/price-history variant=fiveminute twapEnabled=true
      → serie alineada con Chainlink BTC/USD TWAP 60s
        (resolutionSource: data.chain.link/streams/btc-usd-twap-60s-streams)
      La serie SIN TWAP NO se usa: no corresponde al oráculo de liquidación.
    Mercado: slug btc-updown-5m-{start} con start = floor(unix/300)*300
    Conexión ≠ vigencia del precio:
      - feed_alive: polls HTTP exitosos recientes
      - oracle.timestamp: antigüedad del tick TWAP (lag natural ~5–15s entre publicaciones)
    """
    def __init__(self):
        self.lock = threading.Lock()
        self.oracle = None
        self.start = 0
        self.target = None
        self.open_tick=None
        self.conflict=False
        self.checked_at=0
        self.target_error = 'Buscando apertura oficial'
        self.ws_error = 'Conectando precio oficial'
        self.market_id = None
        self.slug = None
        self._last_log = 0
        self.last_ok_at = 0.0  # último poll HTTP exitoso (salud de conexión)
        self.last_tick_advance_at = 0.0  # última vez que series_ts avanzó
        threading.Thread(target=self.target_loop, daemon=True, name='pm-target').start()
        threading.Thread(target=self.oracle_loop, daemon=True, name='pm-oracle').start()
    def _log(self, msg):
        try:
            print(f'[OfficialFeed {time.strftime("%H:%M:%S")}] {msg}', flush=True)
        except Exception:
            pass
    def _session(self):
        s = requests.Session()
        s.headers.update({
            'Accept': 'application/json',
            'User-Agent': (
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
            ),
            'Origin': 'https://polymarket.com',
            'Referer': 'https://polymarket.com/',
            'Cache-Control': 'no-cache',
        })
        return s
    @staticmethod
    def _round_start(now=None):
        t = int(now if now is not None else time.time())
        return t - (t % 300)
    @staticmethod
    def _iso_z(ts):
        return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    @staticmethod
    def _iso_ms(ts):
        return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    def _fetch_gamma_target(self, session, start):
        slug = f'btc-updown-5m-{start}'
        r = session.get(
            'https://gamma-api.polymarket.com/events',
            params={'slug': slug},
            timeout=8,
        )
        if r.status_code != 200:
            raise ValueError(f'Gamma HTTP {r.status_code}: {r.text[:120]}')
        data = r.json()
        if not isinstance(data, list) or not data:
            raise ValueError(f'Gamma vacío para {slug}')
        ev = data[0]
        if ev.get('slug') != slug:
            raise ValueError('Gamma devolvió otra ronda')
        meta = ev.get('eventMetadata') or {}
        ptb = meta.get('priceToBeat')
        if ptb is None:
            raise ValueError(f'sin eventMetadata.priceToBeat aún: {meta}')
        value = float(ptb)
        if not (1000.0 < value < 10_000_000.0):
            raise ValueError(f'priceToBeat fuera de rango: {value}')
        markets = ev.get('markets') or []
        mid = None
        if markets:
            mid = markets[0].get('id') or markets[0].get('conditionId')
        return value, slug, mid
    def _fetch_crypto_price_open(self, session, start):
        params = {
            'symbol': 'BTC',
            'eventStartTime': self._iso_z(start),
            'variant': 'fiveminute',
            'endDate': self._iso_z(start + 300),
            'twapEnabled': 'true',
            'twapLookbackSeconds': '60',
        }
        r = session.get(
            'https://polymarket.com/api/crypto/crypto-price',
            params=params,
            timeout=8,
        )
        if r.status_code != 200:
            raise ValueError(f'crypto-price HTTP {r.status_code}: {r.text[:120]}')
        payload = r.json()
        if not isinstance(payload, dict) or payload.get('openPrice') is None:
            raise ValueError(f'sin openPrice: {payload}')
        if payload.get('completed') is True:
            raise ValueError('crypto-price completed=true')
        value = float(payload['openPrice'])
        if not (1000.0 < value < 10_000_000.0):
            raise ValueError(f'openPrice fuera de rango: {value}')
        return value
    def check_target(self,session,start):
        slug=f'btc-updown-5m-{start}'
        gamma=opening=mid=None
        try:
            gamma,slug,mid=self._fetch_gamma_target(session,start)
        except Exception as exc:
            self._log(f'Gamma pendiente: {exc}')
        try:
            opening=self._fetch_crypto_price_open(session,start)
        except Exception as exc:
            self._log(f'Apertura auxiliar pendiente: {exc}')
        with self.lock:
            exact=self.open_tick[1] if self.open_tick and self.open_tick[0]==start else None
            previous=self.target if self.start==start else None
            conflict=self.conflict if self.start==start else False
        if gamma is not None and opening is not None and abs(gamma-opening)>.010001:
            return None,slug,mid,'Aperturas distintas · compras bloqueadas',True
        if gamma is None:
            if opening is None or exact is None or abs(opening-exact)>.010001 or conflict:
                return None,slug,mid,'Esperando confirmar la apertura',conflict
            gamma=opening
        if (conflict or (previous is not None and abs(previous-gamma)>.010001)) and opening is None:
            return None,slug,mid,'Revalidando cambio de apertura',True
        return gamma,slug,mid,'',False

    def target_loop(self):
        session=self._session()
        while True:
            start=self._round_start()
            with self.lock:
                if self.start!=start:
                    self.start=start
                    self.target=self.market_id=self.slug=None
                    self.target_error='Buscando apertura de la ronda'
                    self.conflict=False
            value,slug,mid,error,conflict=self.check_target(session,start)
            with self.lock:
                if self._round_start()==start:
                    self.target,self.slug,self.market_id=value,slug,mid
                    self.target_error,self.conflict=error,conflict
                    self.checked_at=time.time()
            time.sleep(max(.2,min(12 if value else 4,start+300-time.time())))
    def oracle_loop(self):
        """
        Precio oficial en vivo = serie TWAP 60s (Chainlink), la misma familia que liquida la ronda.
        Medición real (no solo HTTP):
          - twapEnabled=true  → lag de serie típico 5–12s (publicación del TWAP)
          - twapEnabled=false → ticks más recientes pero NO alineados al oráculo de resolución
        Por eso solo usamos TWAP. Poll más frecuente para captar cada avance de series_ts.
        """
        session = self._session()
        while True:
            try:
                now = time.time()
                start = self._round_start(now)
                params = {
                    'symbol': 'BTC',
                    'eventStartTime': self._iso_ms(start),
                    'variant': 'fiveminute',
                    'endDate': self._iso_z(start + 300),
                    'twapEnabled': 'true',
                    'historySeed': 'true',
                    'twapLookbackSeconds': '60',
                }
                r = session.get(
                    'https://polymarket.com/api/crypto/price-history',
                    params=params,
                    timeout=(3, 3),
                )
                if r.status_code == 429:
                    time.sleep(min(30, max(2, float(r.headers.get('Retry-After', 5)))))
                    continue
                if r.status_code != 200:
                    raise ValueError(f'HTTP {r.status_code}: {r.text[:140]}')
                series = r.json()
                if not isinstance(series, list) or not series:
                    raise ValueError('price-history vacío')
                now_ms = time.time() * 1000
                def point_time(point):
                    try:
                        t = float(point['timestamp'])
                        t = t * 1000 if t < 1e12 else t
                        if start * 1000 <= t < (start + 300) * 1000 and t <= now_ms + 2000 and 1000 < float(point['value']) < 10_000_000:
                            return t
                    except (ValueError, KeyError, TypeError, OverflowError):
                        pass
                    return -1
                opening=next((v for v in series if point_time(v)==start*1000),None)
                if opening:
                    with self.lock:
                        self.open_tick=(start,float(opening['value']))
                last = max(series, key=point_time)
                if point_time(last) < 0:
                    raise ValueError('Sin muestra válida de la ronda')
                if not isinstance(last, dict) or last.get('value') is None or last.get('timestamp') is None:
                    raise ValueError(f'punto inválido: {last!r}')
                value = float(last['value'])
                series_ts = float(last['timestamp'])
                if series_ts < 1e12:
                    series_ts *= 1000.0
                if not (1000.0 < value < 10_000_000.0):
                    raise ValueError(f'value fuera de rango: {value}')
                if not start * 1000 <= series_ts < (start + 300) * 1000:
                    raise ValueError(f'timestamp de otra ronda: {series_ts}')
                recv_ms = time.time() * 1000.0
                lag_s = (recv_ms - series_ts) / 1000.0
                if lag_s < -2 or self._round_start(recv_ms / 1000) != start:
                    time.sleep(0.25)
                    continue
                with self.lock:
                    self.last_ok_at = time.time()
                    self.ws_error = ''
                    prev = self.oracle
                    advanced = prev is None or series_ts > prev.get('timestamp', 0)
                    if advanced:
                        self.last_tick_advance_at = time.time()
                    if advanced or prev is None:
                        self.oracle = {
                            'symbol': 'btc/usd',
                            'timestamp': series_ts,
                            'received_at': recv_ms,
                            'value': value,
                            'lag_s': lag_s,
                            'source': 'chainlink-twap-60s',
                        }
                    else:
                        # Mismo tick: refrescar received_at/lag para saber que el poll sigue vivo
                        prev['received_at'] = recv_ms
                        prev['lag_s'] = lag_s
                    if time.time() - self._last_log > 15:
                        self._log(f'BTC TWAP60 value={value} lag={lag_s:.2f}s advanced={advanced}')
                        self._last_log = time.time()
            except Exception as exc:
                msg = f'PriceHistory: {exc}'
                with self.lock:
                    if time.time() - self.last_ok_at > 8:
                        self.ws_error = msg[:160]
                    if self.oracle is None and not self.ws_error:
                        self.ws_error = msg[:160]
                if time.time() - self._last_log > 12:
                    self._log(msg)
                    self._last_log = time.time()
            # Cadencia más corta para no perder el siguiente punto TWAP
            time.sleep(0.35)
    def snapshot(self):
        with self.lock:
            current = self._round_start()
            same_round = self.start == current
            tick = dict(self.oracle) if self.oracle else None
            if tick and self._round_start(tick['timestamp'] / 1000) != current:
                tick = None
            now = time.time()
            # feed_alive = polls HTTP recientes (no depende del lag natural del TWAP)
            feed_alive = bool(self.last_ok_at and (now - self.last_ok_at) < 8)
            # tick_stuck = la serie TWAP dejó de avanzar demasiado tiempo
            tick_stuck = bool(
                tick and self.last_tick_advance_at and (now - self.last_tick_advance_at) > 20
            )
            conn_err = ''
            if not same_round:
                conn_err = 'Esperando apertura oficial'
            elif self.target_error:
                conn_err = self.target_error
            elif not feed_alive and self.ws_error:
                conn_err = self.ws_error
            elif not feed_alive and tick is None:
                conn_err = 'Conectando precio oficial'
            return {
                'start': current,
                'target': self.target if same_round and now-self.checked_at<32 else None,
                'oracle': tick,
                'feed_alive': feed_alive and same_round,
                'tick_stuck': tick_stuck,
                'error': conn_err,
                'slug': self.slug if same_round else None,
                'market_id': self.market_id if same_round else None,
            }
@st.cache_resource
def get_feed():
    return OfficialFeed()
@st.cache_resource
def get_net_component(version='94_control'):
    folder=pathlib.Path(tempfile.mkdtemp(prefix='jc_edge_'))
    (folder/'index.html').write_text(HTML_APP,encoding='utf-8')
    return components.declare_component('jc_edge_net',path=str(folder))
import os, copy, math, sqlite3, secrets
from zoneinfo import ZoneInfo
from collections import deque
class PaperEngine:
    def __init__(self, feed):
        self.feed=feed; self.lock=threading.RLock(); self.trades=deque(); self.samples=deque(); self.bids={}; self.asks={}; self.candle={}; self.bookAt=self.tradeAt=self.polyAt=0; self.btc=0; self.quotes={}; self.market=None; self.signal=None; self.entryStatus='Conectando'; self.error='Conectando'; self.notice=''; self.storageError=''; self.seen=deque(maxlen=1000); self.ack=None
        self.reset_signal()
        self.state=dict(history=[],accountCash=200.,assignedCapital=200.,metaBalance=300.,
            stakePct=5,test500=True,activePos=None,roundNumber=0,
            botRunning=False,entriesThisRound=0,pendingPositions=[],brainEnabled=True,
            maxEntryPriceCents=55,takeProfitCents=80,maxEntriesPerRound=1,stopLossPct=50,reentry={})
        self.tape={'UP':deque(maxlen=60),'DOWN':deque(maxlen=60)}
        path=pathlib.Path(os.getenv('JC_DATA_DIR','data')) ; path.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path/'jc_paper_net_500_v1.sqlite3',check_same_thread=False); self.db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)'); row=self.db.execute('SELECT payload FROM state WHERE id=1').fetchone()
        if row:self.state.update(json.loads(row[0]))
        self.state.setdefault('tradingCapital',self.state['assignedCapital'])
        self.state.setdefault('unallocated',0.)
        self.state['maxEntryPriceCents']=min(95,self.state['maxEntryPriceCents'])
        current=self.state['roundNumber']
        if any(h.get('ronda')==f'btc-updown-5m-{current}' and h.get('motivo')=='SL'
               for h in self.state['history']):
            self.state['stoppedRound']=current
        self.state.pop('radarConfirmed',None)
        for key in ('multiEntry','minProfitUsd','brainMode','sensitivity','minScore','minEdgeCents','trailProfile',
                    'locked'):
            self.state.pop(key,None)
        sl=self.state.get('stopLossPct')
        if type(sl) not in (int,float) or not 1<=sl<=99 or not float(sl).is_integer():
            self.state['stopLossPct']=50
        p=self.state['activePos']
        if p:
            if p.get('mode')!='configured':
                p.update(mode='auto',targetCents='AUTO')
            if not 1<=float(p.get('stopPct') or 0)<=99:
                p['stopPct']=self.state['stopLossPct']
            p['stopCents']=self.stop_price(p)
            p.pop('minProfitUsd',None)
            if (p.get('sell') or {}).get('reason') not in ('MANUAL','SL'):
                p.pop('sell',None)
        self.intent=None
        self.bootToken=secrets.token_hex(16)
        # Restaurar solo la orden de iniciar que el usuario ya guardó.
        # Una instalación nueva o pausada sigue pausada.
        self.state["botRunning"]=self.state.get("botRunning") is True
        self.save()
        self.cb_ws='Conectando'
        self.cb_rest='En espera'
        self.cb_book_source=self.cb_trade_source='Pendiente'
        self.cb_events={}
        self.cb_ws_at=0
        threading.Thread(target=self.coinbase_http,daemon=True).start()
        threading.Thread(target=self.coinbase,daemon=True).start();threading.Thread(target=self.loop,daemon=True).start();threading.Thread(target=self.settlement_loop,daemon=True).start()
    def save(self):
        try:
            with self.db:self.db.execute('INSERT OR REPLACE INTO state VALUES(1,?)',(json.dumps(self.state,allow_nan=False),))
            self.storageError=''
        except Exception as e:self.storageError='Error guardando: '+str(e);self.state['botRunning']=False
    @staticmethod
    def cb_time(value):
        return datetime.datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()

    def cb_trades(self,rows,now,source):
        start=int(now)//300*300
        cutoff=max(start,now-60)
        events={i:e for i,e in self.cb_events.items() if e[0]>=cutoff}
        for m in rows:
            t=self.cb_time(m['time'])
            if not cutoff<=t<=min(now+1,start+299.999999):continue
            i=int(m['trade_id'])
            price=float(m['price'])
            qty=float(m['size'])
            if i in events or m['side'] not in ('buy','sell') or not (0<price<1e7 and 0<qty<1e8):continue
            events[i]=(t,price,price*qty*(1 if m['side']=='sell' else -1),source)
        self.cb_events=events
        if not events:return
        ordered=[events[i] for i in sorted(events,key=lambda i:(events[i][0],i))]
        self.tradeAt,self.btc,_,self.cb_trade_source=ordered[-1]
        self.samples=deque((t,v) for t,v,_,_ in ordered)
        self.trades=deque((t,x) for t,_,x,_ in ordered if t>=now-30)
        for t,v,_,_ in ordered:self.candle[int(t)//10]=v

    def coinbase_http(self):
        # Mismos datos BTC-USD de Coinbase Exchange. Nunca sustituir por contratos.
        def poll(kind):
            url='https://api.exchange.coinbase.com/products/BTC-USD/'
            session=requests.Session()
            backoff=1
            while True:
                now=time.time()
                if (kind=='book' and now-self.cb_ws_at<2) or (kind=='trades' and
                    now-self.tradeAt<2 and len({int(t) for t,_ in self.samples if t>=now-25})>=3):
                    time.sleep(.5)
                    continue
                try:
                    r=session.get(url+('book?level=2' if kind=='book' else 'trades?limit=100'),timeout=(4,5))
                    r.raise_for_status()
                    data=r.json()
                    if kind=='book':
                        stamp=self.cb_time(data['time'])
                        bids,asks=({float(p):float(q) for p,q,*_ in data[k][:32]} for k in ('bids','asks'))
                        if not bids or not asks or max(bids)>=min(asks):raise ValueError('Libro inválido')
                        with self.lock:
                            now=time.time()
                            if -1<=now-stamp<5 and stamp>self.bookAt:
                                self.bids,self.asks,self.bookAt=bids,asks,min(now,stamp)
                                self.cb_book_source='REST'
                    else:
                        with self.lock:self.cb_trades(data,time.time(),'REST')
                    self.cb_rest='Disponible'
                    backoff=1
                except Exception as exc:
                    self.cb_rest=kind+' · '+type(exc).__name__+' '+str(getattr(getattr(exc,'response',None),'status_code',''))
                    backoff=min(16,backoff*2)
                time.sleep(backoff)
        threading.Thread(target=poll,args=('trades',),daemon=True).start()
        poll('book')

    def coinbase(self):
        delay=1
        while True:
            ws=None
            try:
                import websocket
                ws=websocket.create_connection('wss://ws-feed.exchange.coinbase.com',timeout=10)
                ws.send(json.dumps(dict(type='subscribe',product_ids=['BTC-USD'],
                                        channels=['level2_batch','matches','heartbeat'])))
                bids=asks=None
                last_book=time.time()
                last_trade=last_book
                while True:
                    m=json.loads(ws.recv())
                    now=time.time()
                    kind=m.get('type')
                    if kind=='error':raise ConnectionError('Suscripción rechazada')
                    if now-last_book>12 or now-last_trade>45:raise TimeoutError('Canal inactivo')
                    if m.get('product_id')!='BTC-USD':continue
                    if kind=='snapshot':
                        bids,asks=({float(p):float(q) for p,q in m[k]} for k in ('bids','asks'))
                        continue
                    with self.lock:
                        if kind=='l2update' and bids is not None:
                            for side,p,q in m['changes']:
                                book=bids if side=='buy' else asks
                                p=float(p);q=float(q)
                                if q:book[p]=q
                                else:book.pop(p,None)
                            stamp=self.cb_time(m['time'])
                            if -1<=now-stamp<5 and stamp>=self.bookAt:
                                self.bids,self.asks=bids,asks
                                self.cb_ws_at=self.bookAt=min(now,stamp)
                                self.cb_book_source='WS'
                                self.cb_ws='Conectado'
                                last_book=now
                                delay=1
                        elif kind in ('match','last_match'):
                            self.cb_trades([m],now,'WS')
                            last_trade=now
            except Exception as exc:
                self.cb_ws=('Falta websocket-client' if isinstance(exc,(ImportError,AttributeError))
                            else 'Reconectando · '+type(exc).__name__+' '+str(getattr(exc,'status_code','')))
                self.cb_ws_at=0
            finally:
                if ws:
                    try:ws.close()
                    except Exception:pass
            time.sleep(delay)
            delay=min(20,delay*2)
    @staticmethod
    def get(url,**params):
        r=requests.get(url,params=params,timeout=5);r.raise_for_status();return r.json()
    @staticmethod
    def parse(v):return json.loads(v) if isinstance(v,str) else v
    def loop(self):
        from concurrent.futures import ThreadPoolExecutor
        pool=ThreadPoolExecutor(max_workers=2)
        while True:
            start=int(time.time())//300*300;slug='btc-updown-5m-'+str(start)
            quotes=None
            try:
                if not self.market or self.market['slug']!=slug:
                    markets=self.get('https://gamma-api.polymarket.com/markets',slug=slug)
                    if not markets:raise ValueError('Mercado 5m aún no disponible')
                    m=markets[0]
                    if not m.get('acceptingOrders'):raise ValueError('Mercado cerrado')
                    ids=dict(zip([x.upper() for x in self.parse(m['outcomes'])],self.parse(m['clobTokenIds'])))
                    if m.get('slug')!=slug or set(ids)!={'UP','DOWN'}:raise ValueError('Mercado inválido')
                    rate=self.terms(m)
                    with self.lock:self.market=dict(slug=slug,ids=ids,rate=rate);self.polyAt=0
                tasks={d:pool.submit(self.get,'https://clob.polymarket.com/book',token_id=t) for d,t in self.market['ids'].items()}
                fetched={}
                for d,task in tasks.items():
                    b=task.result()
                    if str(b['asset_id'])!=str(self.market['ids'][d]):raise ValueError('Token incorrecto')
                    fetched[d]=self.book(b)
                if any(not -1<=time.time()-q['at']<5 or q['at']<start for q in fetched.values()):
                    raise ValueError('Esperando libros vigentes')
                quotes=fetched
            except Exception:
                # Una caída del libro impide ejecutar, pero no borra la señal.
                pass
            with self.lock:
                current=int(time.time())//300*300
                self.rollover(current)
                if quotes is not None and current==start:
                    self.quotes=quotes
                    self.polyAt=min(time.time(),*(q['at'] for q in quotes.values()))
                else:
                    self.polyAt=0
                    self.intent=None
                try:
                    self.cycle(current)
                except Exception as e:
                    self.error=str(e)[:100]
                    self.entryStatus=self.error
                    self.reset_signal()
            time.sleep(.5)
    def rollover(self,start):
        s=self.state;p=s['activePos'];changed=False
        if p and p['round']<start:
            s['pendingPositions'].append(p);s['activePos']=None;changed=True
        if s['roundNumber']!=start:
            self.intent=None
            self.signal=None
            self.polyAt=0
            self.error='Esperando datos de la nueva ronda'
            s.update(roundNumber=start,entriesThisRound=0,reentry={})
            for tape in self.tape.values():tape.clear()
            self.reset_signal()
            self.quotes={}
            s.pop('radarConfirmed',None)
            self.trades=deque(x for x in self.trades if start<=x[0]<start+300)
            self.samples=deque(x for x in self.samples if start<=x[0]<start+300)
            self.candle={k:v for k,v in self.candle.items() if start<=10*k<start+300}
            if self.tradeAt<start:self.tradeAt=self.btc=0
            changed=True
        if changed:self.save()
    def official_result(self, p):
        slug=p['slug']
        rows=self.get('https://gamma-api.polymarket.com/markets',slug=slug,closed='true')
        if not rows:
            rows=self.get('https://gamma-api.polymarket.com/markets',slug=slug)
        for m in rows:
            if m.get('slug')!=slug or not m.get('closed'):continue
            status=str(m.get('umaResolutionStatus') or '').lower()
            if status and status!='resolved':continue
            outcomes=[str(x).upper() for x in self.parse(m['outcomes'])]
            prices=list(map(float,self.parse(m['outcomePrices'])))
            if len(outcomes)==len(prices)==2 and set(outcomes)=={'UP','DOWN'} and sorted(prices)==[0.,1.]:
                return dict(zip(outcomes,prices))[p['direction']]
        return None
    def settle_pending(self,p,price):
        with self.lock:
            if p not in self.state['pendingPositions']:return
            before=copy.deepcopy(self.state)
            try:
                self.record_close(p,price*100,'EXPIRE_WIN' if price else 'EXPIRE_LOSS')
                self.state['pendingPositions'].remove(p)
                self.save()
                if self.storageError:
                    self.state=before;self.state['botRunning']=False
            except Exception:
                self.state=before;self.state['botRunning']=False
                raise
    def settlement_loop(self):
        import logging
        log=logging.getLogger('jc.settlement')
        while True:
            with self.lock:
                self.rollover(int(time.time())//300*300)
                pending=copy.deepcopy(self.state['pendingPositions'])
            for p in pending:
                try:
                    price=self.official_result(p)
                    if price is not None:self.settle_pending(p,price)
                except Exception as exc:
                    log.warning('Liquidacion pendiente %s: %s',p.get('slug'),exc)
            time.sleep(10)
    def radar_reading(self,now,strength,ready):
        # Dirección informativa. Nunca participa en el envío de órdenes.
        proposed='UP' if strength>0 else 'DOWN' if strength<0 else None
        if ready or not self.radar_side:
            self.radar_side=proposed
            self.turn_at=None
        elif proposed==self.radar_side or not proposed:
            self.turn_at=None
        elif self.turn_at is None:
            self.turn_at=now
        elif now-self.turn_at>=(1 if abs(strength)>=.12 else 2):
            self.radar_side=proposed
            self.turn_at=None
        if not proposed:
            return dict(direction=None,score=50,status='Equilibrio')
        if self.turn_at is not None:
            return dict(direction=self.radar_side,score=50,status='Validando giro')
        score=min(99,round(50+50*abs(strength)))
        return dict(direction=self.radar_side,score=score,
                    status='Débil' if score<60 else 'Moderada' if score<75 else 'Fuerte')

    def reset_signal(self):
        self.radar_side=self.turn_at=None
        self.side = self.candidate = None
        self.since = self.last_sample = self.supported_at = 0
        self.last_oracle = None
        self.smoothed = 0.
        self.signal = self.intent = None
        self.pressure_ema = None
    def cycle(self,start):
        self.rollover(start)
        now=time.time()
        self.error=''
        p=self.state['activePos']
        f={}
        try:
            f=self.feed.snapshot()
            self.update_signal(start,now,f)
        except (KeyError,TypeError,ValueError,ArithmeticError):
            self.reset_signal()
            self.entryStatus='Datos incompletos · sin nuevas compras'
        if (self.market and self.market['slug']==f'btc-updown-5m-{start}'
                and 0<=now-self.polyAt<5):
            self.observe_books(now)
            if p:
                self.handle_exit(p,now,f)
        if not p:
            self.try_entry(start,now)
    def update_signal(self,start,now,f):
        s=self.state
        o=f.get('oracle') or {}
        target=f.get('target')
        ts=o.get('timestamp',0)/1000
        left=start+300-now
        if not (f.get('start')==start and target and o.get('value') and
                start<=ts<start+300 and -1<=now-ts<18 and
                -1<=now-o.get('received_at',0)/1000<5 and not f.get('tick_stuck')
                and start<=self.tradeAt<=now+1 and now-self.tradeAt<4
                and start<=self.bookAt<=now and now-self.bookAt<5
                and self.bids and self.asks and len(self.samples)>=3):
            self.reset_signal()
            self.entryStatus=(f.get('error') or
                ('Esperando libro Coinbase' if not start<=self.bookAt<=now or now-self.bookAt>=5 or not self.bids or not self.asks
                 else 'Esperando operaciones Coinbase' if self.tradeAt<start or now-self.tradeAt>=4
                 else 'Midiendo variación de BTC' if len(self.samples)<3 else 'Esperando BTC oficial vigente'))
            return
        if getattr(self,'reference',None)!=float(target):
            self.reset_signal()
            self.reference=float(target)
        if self.last_sample and self.tradeAt-self.last_sample>4:
            self.reset_signal()
        oracle_tick=(ts,float(o['value']))
        if self.tradeAt==self.last_sample and self.last_oracle==oracle_tick and self.signal:
            # Una lectura vigente sigue siendo válida hasta recibir otra.
            self.signal['oracleAge']=now-ts
            return
        self.last_sample=self.tradeAt
        self.last_oracle=oracle_tick
        dist=float(o['value'])-float(target)
        # Comparar cambios del spot, nunca su nivel absoluto con el target.
        prices={int(t):v for t,v in self.samples if t>=max(start,now-25)}
        series=list(prices.values())
        if len(series)<3:
            self.reset_signal()
            self.entryStatus='Midiendo variación de BTC'
            return
        steps=[abs(b-a) for a,b in zip(series,series[1:])]
        scale=max(1.,sorted(steps)[len(steps)//2])
        delta=series[-1]-series[max(0,len(series)-9)]
        momentum=math.tanh(delta/(3*scale))
        distance=math.tanh(dist/(scale*math.sqrt(max(1,left/5))))
        buys=sum(self.bids[k] for k in sorted(self.bids,reverse=True)[:8])
        sells=sum(self.asks[k] for k in sorted(self.asks)[:8])
        obi=(buys-sells)/max(1e-9,buys+sells)
        flow=[v for t,v in self.trades if t>=max(start,now-8)]
        cvd=sum(flow)/max(1,sum(map(abs,flow)))
        weight=.46+.32*(1-left/300)
        raw=weight*distance+(1-weight)*(.55*momentum+.30*cvd+.15*obi)
        self.smoothed=.65*self.smoothed+.35*raw
        strength=self.smoothed
        side='UP' if strength>0 else 'DOWN'
        score=min(99,round(50+50*abs(strength)))
        # Los indicadores aportan al resultado ponderado; ninguno tiene veto.
        # No se exige unanimidad, continuidad adicional ni segundos de espera.
        strong=score>=58
        self.side=side if strong else None
        self.candidate=None
        ready=strong
        if ready:self.supported_at=now
        radar=self.radar_reading(now,strength,ready)
        status='' if ready else f'Fuerza {score}/100 · entrada desde 58/100'
        self.signal=dict(direction=self.side,score=score if ready else None,ready=ready,
            status=status if ready else 'Sin compra · '+status,radar=radar,
            reference=float(target),oraclePrice=float(o['value']),oracleAge=now-ts,confirmed=bool(strong and self.side==side),
            label=radar['status'],
            ind=[('Obi',f'{obi:+.2f}',obi),('Cvd',f'{cvd:+.2f}',cvd),
                 ('Mom',f'${delta:+.1f}',momentum),('Edge',f'${dist:+.2f}',distance),
                 ('Str',f'{strength:+.2f}',strength)])
    @staticmethod
    def terms(m):
        if m.get('feesEnabled') is False:
            return 0.
        schedule=m.get('feeSchedule') or {}
        rate=float(schedule.get('rate',-1))
        if not 0<=rate<=1 or float(schedule.get('exponent',-1))!=1:
            raise ValueError('Tarifa sin verificar · esperando mercado')
        return rate
    @staticmethod
    def book(b):
        ts=float(b['timestamp'])/1000
        asks=sorted(b['asks'],key=lambda x:float(x['price']))
        bids=sorted(b['bids'],key=lambda x:-float(x['price']))
        return dict(at=ts,asks=asks,bids=bids,
                    ask=round(float(asks[0]['price'])*100,6) if asks else 100,
                    bid=round(float(bids[0]['price'])*100,6) if bids else -1)
    @staticmethod
    def fill(levels,rate,*,budget=None,quantity=None,limit=0):
        # Compra por importe máximo con gastos incluidos. Venta completa o sin ejecución.
        from decimal import Decimal as D, ROUND_HALF_UP, ROUND_DOWN
        buy=budget is not None
        remaining=D(str(budget if buy else quantity))
        gross=fees=size=D(0)
        for level in levels:
            p=D(str(level['price'])); n=D(str(level['size']))
            if not 0<p<1 or n<=0:continue
            if (buy and p*100>D(str(limit))) or (not buy and p*100<D(str(limit))):break
            unit_fee=D(str(rate))*p*(1-p)
            take=min(n,remaining/(p+unit_fee) if buy else remaining)
            take=take.quantize(D('0.01'),rounding=ROUND_DOWN)
            def fee(q):return (q*unit_fee).quantize(D('.00001'),rounding=ROUND_HALF_UP)
            if buy and take*p+fee(take)>remaining:take-=D('.01')
            if take<=0:continue
            gross+=take*p;fees+=fee(take);size+=take
            remaining-=take*p+fee(take) if buy else take
            if remaining==0 or (buy and remaining<(p+unit_fee)*D('.01')):break
        if not size or (remaining>=D('.01') if buy else remaining>0):return None
        return dict(qty=float(size),gross=float(gross),fee=float(fees),avg=round(float(gross*100/size),6))
    def available(self):
        s=self.state
        positions=s['pendingPositions']+([s['activePos']] if s['activePos'] else [])
        return round(s['accountCash']-sum(p['stakeUsd'] for p in positions),6)
    @staticmethod
    def purchase_amount(capital,pct):
        from decimal import Decimal, ROUND_HALF_UP
        amount=Decimal(str(capital))*Decimal(str(pct))/100
        return float(amount.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))

    def bot_available(self):
        s=self.state
        return max(0.,round(self.available()-s['unallocated'],6))

    def goal_progress(self):
        s=self.state
        left=max(0,round(s['metaBalance']-(s['accountCash']-s['assignedCapital']),6))
        pct=100 if not left else min(99.99,max(0,round(100*(1-left/s['metaBalance']),2)))
        return dict(remaining=left,percent=pct,reached=not left)
    def observe_books(self,now):
        for side,q in self.quotes.items():
            tape=self.tape[side]
            while tape and tape[0][0]<now-20:
                tape.popleft()
            if q['bid']<=0 or q['ask']<q['bid'] or (tape and tape[-1][0]>=q['at']):
                continue
            tape.append((q['at'],q['bid']))
            gate=self.state['reentry'].get(side)
            if gate and q['at']>gate['at']:
                gate['low']=min(gate['low'],q['bid'])

    def movement(self,side):
        points=list(self.tape[side])
        if len(points)<2:
            return 0.,0.,0.
        changes=[b[1]-a[1] for a,b in zip(points,points[1:])]
        recent=points[-6:]
        noise=sum(abs(v) for v in changes)/len(changes)
        return noise,recent[-1][1]-recent[0][1],changes[-1]

    def try_entry(self,start,now):
        s=self.state
        sig=self.signal or {}
        d=sig.get('direction')
        def wait(msg):
            self.intent=None
            self.entryStatus=msg
            if sig.get('ready'):
                sig['status']='NO COMPRAR · '+msg
        if s['activePos'] or self.storageError or not s['botRunning']:
            return wait(self.storageError or 'Entradas pausadas')
        if s['test500'] and len(s['history'])+len(s['pendingPositions'])>=500:
            return wait('Prueba de 500 · esperando liquidaciones')
        if not s['test500'] and self.goal_progress()['reached']:
            return wait('Meta alcanzada')
        auto=s['brainEnabled']
        if s.get('stoppedRound')==start:
            return wait('Stop Loss · esperando la próxima ronda')
        if not auto and s['maxEntriesPerRound'] and s['entriesThisRound']>=s['maxEntriesPerRound']:
            return wait('Límite de compras de esta ronda alcanzado')
        if not sig.get('ready'):
            return wait(sig.get('status') or self.entryStatus)
        if start+300-now<=2:
            return wait('Ronda por finalizar')
        if sig['oracleAge']>=start+300-now:
            return wait('Precio oficial atrasado para abrir posición')
        if not self.market or self.market['slug']!=f'btc-updown-5m-{start}' or not 0<=now-self.polyAt<5:
            return wait('Esperando libro de la ronda')
        q=self.quotes.get(d)
        if not q or not 0<=now-q['at']<5:
            return wait('Esperando cotización vigente')
        if not 0<q['ask']<100 or not 0<q['bid']<=q['ask']:
            return wait('Libro incompleto · sin compra')
        limit=95 if auto else min(95,s['maxEntryPriceCents'])
        if q['ask']>limit:
            return wait(f'{d} a {q["ask"]:.2f}¢ · límite {limit}¢')
        budget=self.purchase_amount(s['tradingCapital'],s['stakePct'])
        if not 0<budget<=self.bot_available():
            return wait('Capital disponible del bot insuficiente')

        rate=self.market['rate']
        buy=self.fill(q['asks'],rate,budget=budget,limit=limit)
        if not buy:
            return wait('Liquidez insuficiente para la compra')
        # PAPER: respetar el presupuesto configurado sin exigir una cantidad
        # mínima de contratos ni elevar el importe de la compra.
        qty=buy['qty']
        cost=round(buy['gross']+buy['fee'],6)
        resale=self.fill(q['bids'],rate,quantity=qty)
        if not resale or q['bid']>q['ask']:
            return wait('Esperando profundidad para vender la posición completa')
        friction=max(0,100*(cost-resale['gross']+resale['fee'])/qty)
        room=100*(qty-cost)/qty
        # Usar el mismo cálculo de comisiones y profundidad que al cerrar.
        immediate=self.proceeds(dict(principal=buy['gross'],buyFee=buy['fee']),resale)
        stop_usd=round(cost*s['stopLossPct']/100,6)
        if immediate<=-stop_usd:
            return wait(f'Salida inmediata: -${-immediate:.2f} · stop ${stop_usd:.2f} · esperando mejor precio')
        indicators={key:round(value,6) for key,_,value in sig.get('ind',[])}
        if auto and room<=friction:
            return wait('Margen insuficiente después de comisiones')
        margin=room-friction
        # PAPER: ejecutar contra el libro actual si la señal sigue vigente.
        # No cancelar por variación del precio ni esperar una segunda lectura.
        order=dict(direction=d,at=now,ref=q['ask'])
        s['activePos']=dict(direction=d,slug=self.market['slug'],round=start,stopPct=s['stopLossPct'],
            mode='auto' if auto else 'configured',stopCents=0,entryCents=buy['avg'],
            targetCents='AUTO' if auto else s['takeProfitCents'],
            stakeUsd=cost,contracts=qty,currentCents=q['bid'],openTime=datetime.datetime.fromtimestamp(now,ZoneInfo('America/New_York')).strftime('%H:%M:%S'),
            rate=rate,buyFee=buy['fee'],principal=buy['gross'],signalScore=sig['score'],
            ref=order['ref'],delayMs=round(1000*(now-order['at'])),opened=now,limit=limit,
            netAtEntry=immediate,stopUsd=stop_usd,entryBid=resale['avg'],
            entryIndicators=indicators,entryBookAgeMs=round(1000*(now-q['at'])),
            budget=budget,entryReason='SEÑAL CONFIRMADA',edgeMeta=round(margin,3),
            peakNet=None,decision='Evaluando impulso',targetBTC=sig.get('reference'),
            btcAtEntry=sig.get('oraclePrice'),lagAtEntry=sig['oracleAge'],entryCostCents=round(friction,4))
        s['activePos']['stopCents']=self.stop_price(s['activePos'])
        s['reentry'].pop(d,None)
        s['entriesThisRound']+=1
        self.intent=None
        self.entryStatus=f'Compra {d}'
        sig['status']='Posición abierta'
        self.save()
    @staticmethod
    def clock(fmt):return datetime.datetime.now(ZoneInfo('America/New_York')).strftime(fmt)
    @staticmethod
    def proceeds(p,sale):
        gross=round(sale['gross']-p['principal'],6)
        return round(gross-round(p['buyFee']+sale['fee'],5),6)
    @staticmethod
    def stop_price(p):
        # Precio orientativo si toda la posición se vende al mismo precio; el
        # disparo real se calcula por P&L neto y profundidad, no por este precio.
        lo,hi=0.,1.
        recovery=p['stakeUsd']*(1-p['stopPct']/100)
        for _ in range(40):
            mid=(lo+hi)/2
            if p['contracts']*(mid-p['rate']*mid*(1-mid))<recovery:lo=mid
            else:hi=mid
        return round(100*hi,3)

    def exit_btc_context(self,p,now,f):
        # Usar el precio oficial de esta ronda, independientemente de la señal.
        o=(f or {}).get('oracle') or {}
        target=(f or {}).get('target')
        ts=(o.get('timestamp') or 0)/1000
        received=(o.get('received_at') or 0)/1000
        left=p['round']+300-now
        if (not f or f.get('start')!=p['round'] or f.get('tick_stuck')
                or not target or not o.get('value') or not p['round']<=ts<p['round']+300
                or not -1<=now-ts<18 or not -1<=now-received<5 or left<=0):
            return None
        sign=1 if p['direction']=='UP' else -1
        margin=sign*(float(o['value'])-float(target))
        if ts>p.get('exitBtcAt',0):
            prev=p.get('exitBtcMargin')
            p['exitBtcFalling']=prev is not None and margin<prev
            p['exitBtcAt']=ts
            p['exitBtcMargin']=margin
        # Las variaciones recientes de BTC estiman cuánto puede cambiar antes
        # del cierre. No se mezcla el nivel de Coinbase con el target oficial.
        series=list({int(t):v for t,v in getattr(self,'samples',[]) if t>=max(p['round'],now-20)}.values())
        steps=sorted(abs(b-a) for a,b in zip(series,series[1:]))
        scale=max(1.,steps[len(steps)//2]) if steps else 1.
        uncertainty=scale*math.sqrt(max(1.,left/5.))
        return dict(margin=margin,weakening=(margin<=0 or
                    (margin<=uncertainty and p.get('exitBtcFalling',False))))

    def handle_exit(self,p,now,f=None):
        q=self.quotes[p['direction']]
        if not 0<=now-q['at']<5 or q['at']<p['opened']:
            return
        order=p.get('sell')
        protect=False
        manual=bool(order and order['reason']=='MANUAL')
        configured=p.get('mode')=='configured'
        # El Stop Loss tiene prioridad sobre TP, señal y exigencia de beneficio.
        # En PAPER, se usa un libro vigente y una venta completa sin precio mínimo.
        market_sale=self.fill(q['bids'],p['rate'],quantity=p['contracts'])
        stop_limit=round(p['stakeUsd']*p['stopPct']/100,6)
        if not manual:
            net_now=self.proceeds(p,market_sale) if market_sale else None
            if net_now is None and 0<q['bid']<100:
                # Si ni el mejor bid alcanzaría la recuperación requerida,
                # activar el stop y esperar profundidad, sin fingir ejecución.
                bid=q['bid']/100
                net_now=round(p['contracts']*(bid-p['rate']*bid*(1-bid))-p['stakeUsd'],6)
            triggered=bool(order and order['reason']=='SL')
            if triggered or (net_now is not None and net_now<=-stop_limit):
                if not triggered:
                    p['sell']=dict(reason='SL',at=now,ref=market_sale['avg'] if market_sale else q['bid'],
                                   peakNet=p.get('peakNet'),estNet=net_now)
                p['decision']='Stop Loss activado · esperando liquidez'
                if not market_sale:
                    if not triggered:self.save()
                    return
                cur=market_sale['avg']
                p['currentCents']=cur
                p['decision']='Stop Loss · cierre'
                self.state['reentry'][p['direction']]=dict(at=now,price=cur,low=cur,
                    pullback=max(.1,self.movement(p['direction'])[0],q['ask']-q['bid']))
                self.record_close(p,cur,'SL',market_sale)
                self.state['activePos']=None
                self.reset_signal()
                self.save()
                return
        floor=p['targetCents'] if configured and not manual else 0
        sale=self.fill(q['bids'],p['rate'],quantity=p['contracts'],limit=floor) if floor else market_sale
        if not sale:
            if configured and not manual:
                mark=self.fill(q['bids'],p['rate'],quantity=p['contracts'])
                if mark:
                    p['currentCents']=mark['avg']
                    net=self.proceeds(p,mark)
                    peak=p.get('peakNet')
                    p['peakNet']=net if peak is None else max(peak,net)
                p['decision']=f'Esperando venta completa a {floor}¢ o más'
            if order and not manual:
                p.pop('sell')
                self.save()
            return
        cur=sale['avg']
        net=self.proceeds(p,sale)
        p['currentCents']=cur
        peak=p.get('peakNet')
        p['peakNet']=max(net,peak if peak is not None else net)
        if not manual:
            sig=self.signal or {}
            direction=p['direction']
            noise,trend,last=self.movement(direction)
            left=p['round']+300-now
            spread=max(0,q['ask']-q['bid'])
            # La ganancia neta ya descuenta la entrada y la salida.
            draw=100*(p['peakNet']-net)/p['contracts']
            peak_c=max(0.,100*p['peakNet']/p['contracts'])
            tolerance=max(.1,spread,2*noise,.25*peak_c)
            ctx=self.exit_btc_context(p,now,f)
            # Si no hay BTC vigente, proteger una ganancia importante frente a
            # una caída significativa del contrato, no frente a un tick aislado.
            fees=p['buyFee']+sale['fee']
            contract_risk=(p['peakNet']>fees and last<=0 and
                           draw>=max(2*tolerance,.35*peak_c))
            # Con profundidad suficiente, ejecutar en el libro que activa la protección.
            protect=(not configured and p['peakNet']>=round(.10*p['stakeUsd'],6)
                     and 0<net<=.75*p['peakNet'])
            reason=None
            if net<=0:
                p['decision']='Mantener · la venta no cubre inversión y comisiones'
            elif configured:
                reason='TP'
            elif protect:
                reason='TRAIL'
            elif left<=max(3,2*(now-q['at'])+1):
                reason='TIME'
            elif 100-cur<=max(.1,min(2,2*spread),min(3,noise*.6)):
                reason='ROOM'
            elif ctx is not None and ctx['weakening'] and draw>=tolerance:
                reason='TRAIL'
            elif ctx is None and contract_risk:
                reason='TRAIL'
            elif ctx is not None and ctx['margin']>0 and not ctx['weakening']:
                p['decision']='Mantener · BTC sigue a favor'
            else:
                p['decision']='Mantener · evaluando precio y tiempo'
            # Exigir que la causa siga vigente al simular el siguiente libro.
            if not reason:
                if order:
                    p.pop('sell')
                    self.save()
                return
            p['decision']={'TP':'Objetivo configurado alcanzado','TIME':'Fin de ronda próximo','REV':'Giro confirmado','ROOM':'Escaso margen restante',
                           'TRAIL':'Protección de ganancias','EXHAUST':'Impulso agotado'}[reason]
            if not order or protect:
                order=p['sell']=dict(reason=reason,at=now,ref=cur,peakNet=p['peakNet'],estNet=net,
                               sigDir=sig.get('direction'),sigScore=sig.get('score'),
                               volC=noise,velC=trend,noise=tolerance,givebackC=draw)
                if not protect:
                    self.save()
                    return
            order['reason']=reason
        else:
            p['decision']='Cierre manual solicitado'
        if (manual or not protect) and q['at']<=order['at']:
            return
        self.state['reentry'][p['direction']]=dict(at=now,price=cur,low=cur,
            pullback=max(.1,self.movement(p['direction'])[0],q['ask']-q['bid']))
        self.record_close(p,cur,order['reason'],sale)
        self.state['activePos']=None
        self.reset_signal()
        self.save()
    def record_close(self,p,price,reason,fill=None):
        s=self.state
        if reason not in ('EXPIRE_WIN','EXPIRE_LOSS'):
            if not fill or fill['qty']!=p['contracts']:
                raise ValueError('La venta no cubre la posición completa')
            if reason not in ('MANUAL','SL') and self.proceeds(p,fill)<=0:
                raise ValueError('La venta no deja beneficio neto')
        gross=round((fill['gross'] if fill else p['contracts']*price/100)-p['principal'],6)
        sellfee=fill['fee'] if fill else 0.
        fees=round(p['buyFee']+sellfee,5)
        net=round(gross-fees,6)
        s['accountCash']=round(s['accountCash']+net,6)
        order=p.get('sell') if fill else None
        closed_utc=datetime.datetime.now(datetime.timezone.utc)
        opened_utc=datetime.datetime.fromtimestamp(p['opened'],datetime.timezone.utc)
        closed_local=closed_utc.astimezone(ZoneInfo('America/New_York'))
        opened_local=opened_utc.astimezone(ZoneInfo('America/New_York'))
        demora_ms = round((closed_utc.timestamp()-order['at'])*1000) if order and order.get('at') else None
        if reason=='SL':
            s['stoppedRound']=p['round']
            self.entryStatus='Stop Loss · esperando la próxima ronda'
        s['history'].insert(0,dict(hora=opened_local.strftime('%H:%M:%S'),fecha=closed_local.strftime('%Y-%m-%d'),cierre=closed_local.strftime('%H:%M:%S'),
            ronda=p['slug'],motivo=reason,stop=round(p['stopCents'],3) if p['stopPct'] else 'OFF',
            objetivo=p['targetCents'],senal=p['direction'],entry=p['entryCents'],exit=price,net=net,
            resultado='GANADA' if net>0 else ('PERDIDA' if net<0 else 'EMPATE'),inversion=p['stakeUsd'],pnl=f"{net:+.2f} USD",
            bruto=gross,tarifa=p['rate'],comisionCompra=p['buyFee'],comisionVenta=sellfee,comisiones=fees,
            saldo=s['accountCash'],contratos=p['contracts'],score=p['signalScore'],precioInicial=p['ref'],
            demoraCompraMs=p['delayMs'],demoraVentaMs=demora_ms,
            referenciaVenta=order['ref'] if order else None,
            picoNeto=order.get('peakNet') if order else p.get('peakNet'),
            netoAlDisparo=order.get('estNet') if order else None,
            senalAlCierre=order.get('sigDir') if order else None,
            fuerzaAlCierre=order.get('sigScore') if order else None,
            modo=p.get('mode'),motivoEntrada=p.get('entryReason'),targetBTC=p.get('targetBTC'),
            btcEntrada=p.get('btcAtEntry'),retrasoBTC=p.get('lagAtEntry'),costeEntradaSalidaCentavos=p.get('entryCostCents'),
            edgeEntrada=p.get('edgeMeta'),netoSalidaInmediata=p.get('netAtEntry'),
            stopUSD=p.get('stopUsd'),ventaMediaAlEntrar=p.get('entryBid'),
            edadLibroEntradaMs=p.get('entryBookAgeMs'),
            indicadoresEntrada=p.get('entryIndicators'),
            volatilidadMark=order.get('volC') if order else None,
            velocidadMark=order.get('velC') if order else None,
            ruidoTolerado=order.get('noise') if order else None,
            givebackCents=order.get('givebackC') if order else None,
            abiertaUTC=opened_utc.isoformat(),cierreUTC=closed_utc.isoformat(),limite=p['limit'],presupuesto=p['budget'],
            fechaEntrada=opened_local.strftime('%Y-%m-%d'),zonaHoraria='America/New_York'))
        if (len(s['history'])>=500 if s['test500'] else self.goal_progress()['reached']):
            s['botRunning']=False
            self.intent=None
            self.notice='Prueba de 500 completada' if s['test500'] else 'Meta de ganancias alcanzada'
    def command(self,c):
        if not isinstance(c,dict) or c.get('action')=='poll' or c.get('bootToken')!=self.bootToken:return
        with self.lock:
            if c.get('id') in self.seen:self.ack=c.get('id');return
            self.seen.append(c.get('id'));a=c.get('action');s=self.state
            if a=='verify':
                self.notice=''
            elif a in ('start','pause'):
                self.intent=None
                s['botRunning']=a=='start' and not (len(s['history'])>=500 if s['test500'] else self.goal_progress()['reached'])
                self.save()
                self.notice=self.storageError or ('Bot iniciado' if s['botRunning'] else
                    'Bot pausado' if a=='pause' else 'Objetivo alcanzado')
            elif a=='close':
                p=s['activePos'];s['botRunning']=False;self.intent=None
                if p and p['round']==int(time.time())//300*300:
                    p['sell']=dict(reason='MANUAL',at=time.time(),ref=p['currentCents'])
                    self.notice='Cierre solicitado · esperando liquidez'
                else:self.notice='Bot pausado · sin posición vigente'
                self.save()
            elif a=='config':
                v=c.get('config',{})
                pct=v.get('stakePct')
                cap=v.get('tradingCapital',s['tradingCapital'])
                enabled=v.get('brainEnabled')
                sl=v.get('stopLossPct',s['stopLossPct'])
                settings={}
                if enabled is False:
                    price=v.get('maxEntryPriceCents',s['maxEntryPriceCents'])
                    tp=v.get('takeProfitCents',s['takeProfitCents'])
                    count=v.get('maxEntriesPerRound',s['maxEntriesPerRound'])
                    if not (all(type(x) in (int,float) and float(x).is_integer() for x in (price,tp,count))
                            and 1<=price<=95 and price<tp<=99 and 0<=count<=100):
                        self.notice='Revisa precio máximo, objetivo y compras por ronda'
                        self.ack=c.get('id')
                        return
                    settings=dict(maxEntryPriceCents=int(price),takeProfitCents=int(tp),maxEntriesPerRound=int(count))
                if (type(pct) in (int,float) and .01<=pct<=100 and round(pct,2)==pct
                        and type(cap) in (int,float) and 0<cap<=1e9 and round(cap,2)==cap
                        and self.purchase_amount(cap,pct)>0 and type(enabled) is bool
                        and type(sl) in (int,float) and 1<=sl<=99 and float(sl).is_integer()):
                    if cap!=s['tradingCapital']:
                        committed=round(s['accountCash']-self.available(),6)
                        if cap>s['accountCash'] or cap<committed:
                            self.notice='El capital debe cubrir las operaciones abiertas y no superar el saldo'
                            self.ack=c.get('id')
                            return
                        s['unallocated']=round(s['accountCash']-cap,6)
                        s['tradingCapital']=cap
                    self.intent=None
                    s.update(stakePct=pct,brainEnabled=enabled,stopLossPct=int(sl),**settings)
                    self.save()
                    mode='Automático' if enabled else 'Compras configuradas'
                    self.notice=self.storageError or (mode+(' · para próximas compras' if s['botRunning'] else ' · pausado'))
                else:
                    self.notice='Revisa el capital, el porcentaje por compra y el Stop Loss'
            else:self.notice='Orden no disponible'
            self.ack=c.get('id')
    def display_signal(self,now,f):
        start=int(now)//300*300
        if self.state['roundNumber']!=start or f.get('start')!=start:
            return None,'Actualizando ronda'
        o=f.get('oracle') or {}
        ts=o.get('timestamp',0)/1000
        target=f.get('target')
        if not target or not o.get('value') or not start<=ts<start+300 or not -1<=now-ts<18 or f.get('tick_stuck') or not -1<=now-o.get('received_at',0)/1000<5:
            return None,f.get('error') or 'Esperando datos vigentes de la ronda'
        sig=self.signal
        if (not sig or now-self.last_sample>=4 or now-self.bookAt>=5
                or sig.get('reference')!=float(target) or sig.get('oraclePrice')!=float(o['value'])):
            # Si falta la lectura combinada, informar solo la diferencia oficial.
            dist=float(o['value'])-float(target)
            return dict(direction='UP' if dist>0 else 'DOWN' if dist<0 else None,
                        score=None,status='Solo frente al objetivo',delta=dist,
                        label=f'BTC {dist:+.2f} USD frente al objetivo',
                        ind=[('Edge',f'${dist:+.2f}',math.tanh(dist/10))]),self.entryStatus if not sig else 'Actualizando indicadores · sin compra'
        radar=sig['radar']
        return dict(**radar,label=sig['label'],ind=sig['ind']),None

    def pressure_up(self):
        if time.time()-self.bookAt>=5 or not self.bids or not self.asks: return None
        buy=sum(p*self.bids[p] for p in sorted(self.bids,reverse=True)[:8])
        sell=sum(p*self.asks[p] for p in sorted(self.asks)[:8])
        raw=100*buy/(buy+sell) if buy+sell>0 else 50.0
        # Presión visual suavizada del libro.
        if self.pressure_ema is None:
            self.pressure_ema=raw
        else:
            self.pressure_ema=self.pressure_ema+0.22*(raw-self.pressure_ema)
        return round(self.pressure_ema)
    def snapshot(self):
        with self.lock:
            self.rollover(int(time.time())//300*300)
            f=self.feed.snapshot();o=f['oracle'];now_ts=time.time();p=self.state['activePos'];lag=None;btc_val=None;fresh=False
            if o and o.get('timestamp') is not None and o.get('value') is not None:
                lag=now_ts-o['timestamp']/1000
                btc_val=float(o['value'])
                recv_age=now_ts-(o.get('received_at',0)/1000.0) if o.get('received_at') else 999
                # TWAP 60s Chainlink: lag de serie 5–15s es normal. Bloquear solo fuera de banda / stuck / poll muerto.
                fresh=bool(
                    -2<=lag<18
                    and recv_age<5
                    and not f.get('tick_stuck')
                    and o['timestamp']/1000>=int(now_ts)//300*300
                )
            # Referencia visual independiente del oráculo, con hora original del trade.
            spot = None
            if (int(now_ts)//300*300 <= self.tradeAt <= now_ts + 1
                    and now_ts-self.tradeAt < 4 and 1000 < self.btc < 10_000_000):
                spot = self.btc
            feed_alive = bool(f.get('feed_alive'))
            if btc_val is not None:
                source='Polymarket' if fresh else 'Polymarket · dato atrasado'
            else:
                source='Sin datos oficiales'
            # error de motor solo por problemas reales; el lag no es desconexión
            motor_error = self.error or ''
            if not motor_error and f.get('error') and not feed_alive:
                motor_error = f['error']
            books_ok = bool(self.market and self.market['slug'] == 'btc-updown-5m-'+str(int(now_ts)//300*300)
                            and 0 <= now_ts-self.polyAt < 5 and all(k in self.quotes for k in ('UP','DOWN')))
            mark=None
            if p and books_ok and p['slug']==self.market['slug']:
                sale=self.fill(self.quotes[p['direction']]['bids'],p['rate'],quantity=p['contracts'])
                if sale:mark=dict(bid=sale['avg'],net=self.proceeds(p,sale))
            visible,explanation=self.display_signal(now_ts,f)
            return dict(
                purchaseUsd=self.purchase_amount(self.state['tradingCapital'],self.state['stakePct']),
                botAvailable=self.bot_available(),
                mark=mark, available=self.available(), spot=spot, goal=self.goal_progress(),
                booksOk=books_ok, coinbaseOk=bool(0<=now_ts-self.bookAt<5 and -1<=now_ts-self.tradeAt<4 and self.bids and self.asks),
                cbDetail=f'Coinbase BTC-USD · Libro {self.cb_book_source} · Operaciones {self.cb_trade_source} · WebSocket {self.cb_ws} · REST {self.cb_rest}',
                bootToken=self.bootToken, pressureUp=self.pressure_up(), ack=self.ack,
                state=copy.deepcopy(self.state), signal=visible,
                entryStatus=('Stop Loss · esperando la próxima ronda' if self.state.get('stoppedRound')==int(now_ts)//300*300 else explanation or self.entryStatus),
                error=motor_error, storageError=self.storageError, notice=self.notice,
                btc=btc_val, btcFresh=fresh, feedAlive=feed_alive, source=source, btcLag=lag,
                target=f['target'] if f['start']==int(now_ts)//300*300 else None,
                quotes={d:dict(ask=q['ask'],bid=q['bid']) for d,q in self.quotes.items()},
                positionFresh=bool(p and books_ok and p['slug']==self.market['slug'])
            )
@st.cache_resource
def get_net_engine(version='94_control'):
    return PaperEngine(get_feed())
engine=get_net_engine()
payload=engine.snapshot()
hist=payload['state']['history']
payload['revision']=engine.bootToken+'-'+str(len(hist))
if st.session_state.get('jc_loaded_history')==payload['revision']:
    payload['state']['history']=None
command=get_net_component()(feed=payload,key='jc_edge_live_paper_net',default=0)
if isinstance(command,dict):
    st.session_state['jc_loaded_history']=command.get('revision')
engine.command(command)
if isinstance(command,dict) and command.get("action")!="poll" and st.session_state.get("jc_last_command")!=command.get("id"):
    st.session_state["jc_last_command"]=command.get("id")
    st.rerun()

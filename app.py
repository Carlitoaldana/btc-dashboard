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
              AUTOMATED 5M POLYMARKET BTC · WS 100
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
            <div class="hud-title mb-1">BTC · POLYMARKET</div>
            <div id="btcLivePrice" class="font-mono-tech text-2xl sm:text-3xl font-extrabold text-[#f1f5f9] leading-none tracking-wider">--</div>
            <div id="btcTargetSub" class="font-mono-tech text-[10px] text-[#00e5a0] mt-1">--</div>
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
                SEÑAL CEREBRO
              </div>

              <div id="signalPill" class="core-dir-pill mt-1.5">
                <span id="signalDir">--</span>
              </div>

              <div id="signalPercent" class="font-mono-tech text-5xl sm:text-[3.4rem] font-extrabold leading-none tracking-tight mt-1.5" style="color:#f8fafc; text-shadow: 0 0 22px rgba(0,229,160,0.65);">--</div>

              <div id="roundTimer" class="font-mono-tech text-lg sm:text-xl font-extrabold tracking-[0.16em] mt-1.5 px-2.5 py-0.5 rounded bg-black/45 border border-white/10" style="color:#00e5a0;">
                05:00
              </div>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-center gap-2">
            <button id="btnAuto" type="button" onclick="setSignalMode('AUTO')" class="sig-pill active-auto">◎ CEREBRO AUTO</button>
            <button id="btnForceUp" type="button" onclick="forceManualEntry('UP')" class="sig-pill">▲ PROBAR UP</button>
            <button id="btnForceDown" type="button" onclick="forceManualEntry('DOWN')" class="sig-pill">▼ PROBAR DOWN</button>
          </div>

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
              Stake: <span id="activeStakeSummary" class="text-[#ffb830] font-bold">5%</span> · Máx <span id="activeMaxEntries" class="text-[#f1f5f9] font-bold">1</span>/ronda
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
          <!-- 1. OBI -->
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>OBI</span><span id="indObiVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indObiBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 62%;"></div>
            </div>
          </div>
          <!-- 2. CVD -->
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>CVD 30s</span><span id="indCvdVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indCvdBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 68%;"></div>
            </div>
          </div>
          <!-- 3. Momentum -->
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>VELOCIDAD</span><span id="indMomVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indMomBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 64%;"></div>
            </div>
          </div>
          <!-- 4. Lag Polymarket -->
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730]">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>TARGET / TIEMPO</span><span id="indLagVal" class="text-[#ffb830] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indLagBar" class="h-full bg-[#ffb830] transition-all duration-300" style="width: 70%;"></div>
            </div>
          </div>
          <!-- 5. EMA 5/9 -->
          <div class="p-3 rounded-lg bg-[#090d12] border border-[#1d2730] col-span-2 lg:col-span-1">
            <div class="flex justify-between text-[10px] text-[#94a3b8]"><span>EMA 5/9</span><span id="indEmaVal" class="text-[#00e5a0] font-bold">--</span></div>
            <div class="w-full h-1.5 rounded-full bg-[#13191e] mt-2 overflow-hidden">
              <div id="indEmaBar" class="h-full bg-[#00e5a0] transition-all duration-300" style="width: 75%;"></div>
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
            <div class="text-[10px] text-[#ff4d5a] font-bold tracking-wider">STOP</div>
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
            <div class="text-[10px] text-[#ffb830] font-bold tracking-wider">OBJETIVO</div>
            <div id="targetCentsDisplay" class="text-base sm:text-xl font-extrabold text-[#ffb830]">80¢</div>
          </div>
        </div>

        <div class="relative w-full h-3 sm:h-3.5 rounded-full bg-[#13191e] border border-[#243038]">
          <div class="absolute inset-0 rounded-full bg-gradient-to-r from-[#ff4d5a] via-[#ffb830] to-[#00e5a0]"></div>
          <div id="posMarker" class="pos-marker absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-5 h-5 rounded-full border-2 border-white bg-[#1e293b]" style="left: 50%;"></div>
        </div>

        <div id="posDistanceText" class="mt-2.5 text-center font-mono-tech text-xs text-[#94a3b8]">
          Cuando exista señal y el precio esté ≤ máx configurado, el bot entra automáticamente.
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
            <span class="px-3 py-1 rounded-full bg-[#ffb830]/12 border border-[#ffb830]/45 text-[#ffb830]">
              WIN RATE: <strong id="histWinRate">0%</strong>
            </span>
          </div>
        </div>

        <div id="trialStatus" class="font-mono-tech text-xs text-[#ffb830] mb-3"></div>
        <div id="paperStats" class="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3"></div>
        <button type="button" class="tac-btn btn-iniciar w-full py-3 mb-3" onclick="downloadHistory()">DESCARGAR CSV</button>
        <div id="auditStats" class="font-mono-tech text-xs text-[#ffb830] mb-3"></div>
        <button class="hud-input w-full py-3 text-[#ffb830] mb-3" onclick="sendCommand('audit')">PREPARAR COMPARACIÓN Y SEÑALES</button>
        <a id="auditZip" class="block text-center text-[#00e5a0] mb-3" style="display:none" download="JC_500_comparacion.zip">Descargar ZIP con los CSV</a>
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
        <h2 class="font-mono-tech text-sm font-bold tracking-[0.16em] text-[#ffb830] uppercase pb-3 mb-4 border-b border-[#1d2730]">
          CONTROL PRINCIPAL
        </h2>

        <label class="block text-sm mb-3">Fin de la prueba
          <select id="cfgTest" class="hud-select w-full mt-2">
            <option value="500">500 operaciones cerradas</option>
            <option value="goal">Meta de ganancias</option>
          </select>
        </label>
        <div class="flex flex-col divide-y divide-[#1d2730]/80">
          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <div class="text-sm font-semibold text-[#f1f5f9]">Capital asignado al bot ($)</div>
              <div class="font-mono-tech text-xs text-[#94a3b8] mt-0.5">Disponible: <span id="cfgCashDisplay" class="text-[#00e5a0]">$200.00</span></div>
            </div>
            <input id="cfgCapital" type="number" value="200" min="1" step="0.01" class="hud-input w-full sm:w-44 text-right" />
          </div>

          <div class="py-3.5 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
            <div class="sm:max-w-xs">
              <div class="text-sm font-semibold text-[#f1f5f9]">Meta de ganancias netas ($)</div>
              <div class="font-mono-tech text-[11px] text-[#94a3b8] mt-1">En modo 500 la meta es informativa. En modo Meta detiene las entradas.</div>
            </div>
            <input id="cfgMeta" type="number" value="300" min="1" step="0.01" class="hud-input w-full sm:w-44 text-right" />
          </div>

          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="text-sm font-semibold text-[#f1f5f9]">Porcentaje del capital asignado por apuesta (%)</div>
            <select id="cfgStakePct" class="hud-select w-full sm:w-44">
              <option value="1" selected>1%</option><option value="2">2%</option><option value="3">3%</option>
              <option value="5">5%</option><option value="10">10%</option><option value="15">15%</option>
              <option value="20">20%</option><option value="25">25%</option>
            </select>
          </div>


          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="text-sm font-semibold text-[#f1f5f9]">Máximo de entradas por ronda</div>
            <input id="cfgMaxEntries" type="number" value="1" min="1" max="5" class="hud-input w-full sm:w-44 text-right" />
          </div>
        </div>
      </div>

      <div class="hud-panel p-4 sm:p-6">
        <h2 class="font-mono-tech text-sm font-bold tracking-[0.16em] text-[#ffb830] uppercase pb-3 mb-4 border-b border-[#1d2730]">
          PRECIOS Y PROTECCIÓN
        </h2>

        <div class="flex flex-col divide-y divide-[#1d2730]/80">
          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="text-sm font-semibold text-[#f1f5f9]">Precio máximo de compra (¢)</div>
            <select id="cfgMaxPrice" class="hud-select w-full sm:w-44">
              <option value="5">5¢</option><option value="10">10¢</option><option value="15">15¢</option><option value="20">20¢</option><option value="25">25¢</option><option value="30">30¢</option><option value="35">35¢</option><option value="40">40¢</option><option value="45">45¢</option><option value="50">50¢</option><option value="55" selected>55¢</option><option value="60">60¢</option><option value="65">65¢</option>
            </select>
          </div>

          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="text-sm font-semibold text-[#f1f5f9]">Tomar profit (¢)</div>
            <select id="cfgTakeProfit" class="hud-select w-full sm:w-44">
              <option value="65">65¢</option><option value="70">70¢</option>
              <option value="75">75¢</option><option value="80">80¢</option><option value="85" selected>85¢</option><option value="90">90¢</option>
            </select>
          </div>

          <div class="py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div class="text-sm font-semibold text-[#f1f5f9]">Stop loss (%)</div>
            <select id="cfgStopLoss" class="hud-select w-full sm:w-44">
              <option value="0" selected>Desactivado</option><option value="5">5%</option><option value="10">10%</option><option value="15">15%</option><option value="20">20%</option><option value="25">25%</option><option value="30">30%</option><option value="35">35%</option><option value="40">40%</option><option value="45">45%</option><option value="50">50%</option><option value="55">55%</option><option value="60">60%</option><option value="65">65%</option><option value="70">70%</option><option value="75">75%</option><option value="80">80%</option><option value="85">85%</option><option value="90">90%</option><option value="95">95%</option>
            </select>
          </div>
        </div>

        <button type="button" onclick="saveConfig()" class="tac-btn btn-iniciar w-full mt-5 py-3.5 text-sm">
          GUARDAR Y APLICAR AJUSTES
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
            Solo simulación. El saldo y las órdenes son de prueba. Esta versión no admite claves ni envía órdenes reales.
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
    let stakePct = 1;
    let maxEntriesPerRound = 1;
    let maxEntryPriceCents = 55;
    let takeProfitCents = 85;
    let stopLossPct = 0;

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
    const storageKey='jc-edge-audit-500-v1';
    function persistPaper(){
      try { localStorage.setItem(storageKey,JSON.stringify({history:roundHistoryData,accountCash,assignedCapital,metaBalance,stakePct,maxEntriesPerRound,maxEntryPriceCents,takeProfitCents,stopLossPct,activePos,entriesThisRound,roundNumber,botRunning}));
        $('historyStorageStatus').textContent='Guardado en este navegador';
      } catch(e){$('historyStorageStatus').textContent='ERROR: no se pudo guardar el historial';}
    }
    function restorePaper(){
      try {const raw=localStorage.getItem(storageKey);if(!raw)return;const v=JSON.parse(raw);
        if(!Array.isArray(v.history)||!Number.isFinite(v.accountCash))throw Error('Registro inválido');
        roundHistoryData.push(...v.history);accountCash=v.accountCash;assignedCapital=v.assignedCapital;metaBalance=v.metaBalance;stakePct=v.stakePct;maxEntriesPerRound=v.maxEntriesPerRound;maxEntryPriceCents=v.maxEntryPriceCents;takeProfitCents=v.takeProfitCents;stopLossPct=v.stopLossPct;activePos=v.activePos||null;entriesThisRound=v.entriesThisRound||0;roundNumber=v.roundNumber;botRunning=false;
      }catch(e){$('historyStorageStatus').textContent='No se pudo recuperar el historial';return false;}return true;
    }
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
    // FEED PÚBLICO REAL: BINANCE BTC/USDT (SIN API KEYS)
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
      $('auditStats').textContent=f.auditStats||'';
      if(f.auditZip){
        const link=$('auditZip');
        if(link.href)URL.revokeObjectURL(link.href);
        link.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(f.auditZip), c=>c.charCodeAt(0))],{type:'application/zip'}));
        link.style.display='block';
        link.textContent='Descargar ZIP · '+new Date().toLocaleTimeString();
      }
      const v=f.state;
      if(Array.isArray(v.history) && historyRevision!==f.revision){
        roundHistoryData.splice(0,roundHistoryData.length,...v.history);
        historyRevision=f.revision;
        renderRoundHistory();
      }
      ({accountCash,assignedCapital,metaBalance,stakePct,maxEntriesPerRound,maxEntryPriceCents,takeProfitCents,stopLossPct,activePos,roundNumber,botRunning}=v);
      if(!initialized || (pendingCommand==null && f.ack && f.ack!==window.settingsAck)){window.settingsAck=f.ack;initialized=true;$('cfgTest').value=v.test500?'500':'goal';for(const [id,value] of Object.entries({cfgCapital:assignedCapital,cfgMeta:metaBalance,cfgStakePct:stakePct,cfgMaxEntries:maxEntriesPerRound,cfgMaxPrice:maxEntryPriceCents,cfgTakeProfit:takeProfitCents,cfgStopLoss:stopLossPct}))$(id).value=value;renderRoundHistory();}
      $('historyStorageStatus').textContent=f.storageError||'Guardado en servidor';$('statusText').textContent=botRunning?'EN LÍNEA':'PAUSADO';$('accountCashVal').textContent='$'+accountCash.toFixed(2);const goalPct=f.goal.percent;$('goalProgressPct').textContent=goalPct.toFixed(2)+'%';$('goalProgressTarget').textContent='Meta $'+metaBalance.toFixed(2);$('goalProgressBar').style.width=goalPct+'%';$('goalProgressTrack').setAttribute('aria-valuenow',goalPct.toFixed(2));$('goalProgressRemaining').textContent=f.goal.reached?'Meta alcanzada':'Faltan $'+f.goal.remaining.toFixed(2);$('cfgCashDisplay').textContent='$'+f.available.toFixed(2);$('activeStakeSummary').textContent=stakePct+'%';$('activeMaxEntries').textContent=maxEntriesPerRound;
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
      const live=f.btcFresh && Number.isFinite(f.btc)?f.btc:null;
      $('btcLivePrice').textContent=live==null?(f.btc==null?'ESPERANDO BTC':'BTC ATRASADO'):'$'+live.toFixed(2);
      const diff=live!=null && f.target ? (Math.round(Number(live.toFixed(2))*100)-Math.round(Number(f.target.toFixed(2))*100))/100 : null;
      $('btcTargetSub').style.color=diff==null?'#ffb830':diff<0?'#ff4d5a':'#00e5a0';
      $('btcTargetSub').textContent=(f.target?'TARGET $'+f.target.toFixed(2):'Esperando apertura')+
        (diff==null?'':(' · '+(diff>=0?'+':'')+diff.toFixed(2)+'$'));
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
      $('connHelperText').textContent=[f.cbStatus,f.error!==f.cbStatus?f.error:'',!f.btcFresh?'Esperando precio oficial vigente':'',!f.booksOk?'Esperando libros UP/DOWN':''].filter(Boolean).join(' · ');
      if(checkRequested && f.ack===checkRequested){
        checkRequested=null;
        showToast($('connHelperText').textContent);
      }

      quotes=f.quotes||{};
      if(!activePos)$('openPnlCardSub').textContent=(f.entryStatus||f.error||'Esperando señal del cerebro');
      applyPressureUI(f.pressureUp);
      if(f.signal){
        if(f.signal.direction){applySignalUI(f.signal.direction,f.signal.score ?? 0);if(f.signal.score==null)$('signalPercent').textContent='—';}
        else{drawProgressArc(0,'UP');$('signalDir').textContent=f.signal.direction||'ESPERA';$('signalPercent').textContent='--';
        document.documentElement.style.setProperty('--sig-primary','#94a3b8');$('signalPill').style.color='#94a3b8';}
        $('brainDecisionBadge').textContent=f.signal.label;for(const [id,val,num] of f.signal.ind){$('ind'+id+'Val').textContent=val;$('ind'+id+'Bar').style.width=Math.min(100,Math.abs(num)*100)+'%';$('ind'+id+'Bar').style.background=num>=0?'#00e5a0':'#ff4d5a';$('ind'+id+'Val').style.color=num>=0?'#00e5a0':'#ff4d5a';}}else{drawProgressArc(0,'UP');$('signalDir').textContent='ESPERA';$('signalPercent').textContent='--';$('brainDecisionBadge').textContent=f.error||'Esperando datos';for(const id of ['Obi','Cvd','Mom','Ema','Lag']){$('ind'+id+'Val').textContent='--';$('ind'+id+'Bar').style.width='0%';}}
      if(activePos){if(f.positionFresh && f.mark)updateActivePosition(f.mark);else{resetPositionUI();$('posDistanceText').textContent='Esperando precio de venta';$('openPnlCardVal').textContent='--';$('openPnlCardSub').textContent='Sin cotización vigente';$('posTag').textContent='POSICIÓN ABIERTA · SIN COTIZACIÓN VIGENTE';$('livePriceDisplay').textContent='--¢';}}else{resetPositionUI();$('posTag').textContent='SIN POSICIÓN · ESCANEANDO';$('openPnlCardVal').textContent='$0.00';$('openPnlCardSub').textContent=(f.entryStatus||f.error||'Esperando señal del cerebro');$('livePriceDisplay').textContent='--¢';}
      if(f.notice&&f.notice!==window.lastNotice){window.lastNotice=f.notice;showToast(f.notice);}
    }
    // =========================================================
    // EJECUCIÓN Y GESTIÓN DE TRADES EN SIMULACIÓN
    // =========================================================
    function setSignalMode(mode){showToast("Cerebro automático activo");}
    function forceManualEntry(direction) {
      if (activePos) {
        showToast('⚠ Ya hay una operación abierta en esta ronda');
        return;
      }
      showToast('Prueba manual deshabilitada: solo cerebro automático');
    }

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
      document.getElementById('stopCentsDisplay').textContent = activePos.stopPct > 0 ? `${activePos.stopCents.toFixed(2)}¢ (${activePos.stopPct}%)` : "OFF";
      document.getElementById('entryCentsDisplay').textContent = `${cents(activePos.entryCents)}`;
      document.getElementById('targetCentsDisplay').textContent = `${cents(activePos.targetCents)}`;

      const pnlStr = `${isWin ? '+' : '-'}$${Math.abs(pnlUsd).toFixed(2)}`;
      document.getElementById('livePriceDisplay').innerHTML = `${cents(cur)} <span class="text-xs font-bold">(${pnlStr} · ${(100*pnlUsd/activePos.stakeUsd).toFixed(2)}%)</span>`;
      document.getElementById('livePriceDisplay').className = `text-base sm:text-xl font-extrabold ${isWin ? 'text-[#00e5a0]' : 'text-[#ff4d5a]'}`;

      document.getElementById('openPnlCardVal').textContent = pnlStr;
      document.getElementById('openPnlCardVal').className = `font-mono-tech text-2xl sm:text-3xl font-extrabold leading-none ${isWin ? 'glow-emerald' : 'glow-coral'}`;
      $('openPnlCardSub').textContent=activePos.sell?'Venta '+activePos.sell.reason+' pendiente':'Neto estimado · '+activePos.direction+' · '+cents(cur);

      const ratio = (cur - activePos.stopCents) / Math.max(1, activePos.targetCents - activePos.stopCents);
      const leftPct = Math.max(0, Math.min(100, ratio * 100)).toFixed(1);
      const marker = document.getElementById('posMarker');
      marker.style.left = `${leftPct}%`;
      marker.className = `pos-marker absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-5 h-5 rounded-full border-2 ${isWin ? 'is-winning' : 'is-losing'}`;

      document.getElementById('posDistanceText').innerHTML = `BTC-5M ${roundLabel(activePos.round ?? roundNumber)} · A <span class="text-[#ff4d5a] font-bold">${activePos.stopPct>0?Math.max(0, cur - activePos.stopCents).toFixed(2)+"¢":"OFF"}</span> del stop · A <span class="text-[#00e5a0] font-bold">${Math.max(0, activePos.targetCents - cur).toFixed(2)}¢</span> del objetivo`;

    }
    function closeActivePosition(reason){sendCommand('close');}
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
        ['Comisiones',usd(fees)],['Media por cierre',usd(n?net/n:0)],
        ['Peor racha',worst+' pérdidas'],['Caída máx. al cierre',usd(dd)+' · '+ddPct.toFixed(2)+'%']];
      $('paperStats').innerHTML=metrics.map(([k,v])=>'<div class="rounded-lg bg-[#090d12] p-3"><div class="text-xs text-[#94a3b8]">'+k+'</div><div class="font-mono-tech font-bold text-sm mt-1" style="color:'+(v.startsWith('-')?'#ff6477':'#f1f5f9')+'">'+v+'</div></div>').join('');
      $('accountingSummary').textContent=n+' operaciones · '+wins+'G / '+loss+'P · '+(n-wins-loss)+' empates';
      $('historyNet').textContent='Antes de comisiones '+usd(net+fees)+' · Neto '+usd(net);
      $('historyNet').style.color=net>=0?'#00e5a0':'#ff4d5a';
    }
    function historyCSV(){
      const rows=roundHistoryData.slice().reverse();
      if(!rows.length)return '';
      const cols=[...new Set(rows.flatMap(r=>Object.keys(r)))].filter(k=>k!=='pnl');
      const cell=v=>'"'+String(v??'').replaceAll('"','""')+'"';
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
    function renderRoundHistory(){
      const total=roundHistoryData.length,wins=roundHistoryData.filter(r=>r.resultado==='GANADA').length;
      const reasons={'TP':'Take Profit','SL':'Stop Loss','SL (deslizamiento)':'Stop Loss','MANUAL':'Cierre manual','EXPIRE_WIN':'Liquidación oficial','EXPIRE_LOSS':'Liquidación oficial'};
      $('roundHistoryBody').innerHTML=roundHistoryData.slice(0,historyLimit).map(r=>`<article class="rounded-xl border border-[#26343d] bg-[#0b1014] px-3 py-2 flex items-center justify-between gap-2">
        <div class="min-w-0 flex-1"><div class="text-xs font-bold text-[#f1f5f9]">BTC · <span style="color:${r.senal==='UP'?'#00e5a0':'#ff4d5a'}">${r.senal}</span> · ${reasons[r.motivo]||r.motivo}</div>
        <div class="text-[11px] text-[#94a3b8] mt-1">${cents(r.entry)} → ${cents(r.exit)} · ${r.fecha||''} ${r.cierre||r.hora} · Comisión $${r.comisiones.toFixed(3)}</div></div>
        <span class="text-sm font-bold whitespace-nowrap" style="color:${r.net>=0?'#00e5a0':'#ff4d5a'}">${r.pnl}</span></article>`).join('')||'<p class="text-[#94a3b8] text-xs">Sin operaciones cerradas.</p>';
      $('historyMore').classList.toggle('hidden',total<=historyLimit);$('historyMore').textContent=`Ver más (${Math.min(historyLimit,total)} de ${total})`;
      $('histTotalCount').textContent=total;$('histWinCount').textContent=wins;$('histWinRate').textContent=(total?Math.round(wins/total*100):0)+'%';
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
      document.getElementById('signalPercent').textContent = `${percent}%`;
      document.getElementById('coreRing').setAttribute('stroke', isUp ? '#00e5a0' : '#ff4d5a');
      document.getElementById('roundTimer').style.color = isUp ? '#00e5a0' : '#ff4d5a';

      drawProgressArc(percent, direction);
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
    function saveConfig(){sendCommand('config',{test500:$('cfgTest').value==='500',assignedCapital:Number($('cfgCapital').value),metaBalance:Number($('cfgMeta').value),stakePct:Number($('cfgStakePct').value),maxEntriesPerRound:Number($('cfgMaxEntries').value),maxEntryPriceCents:Number($('cfgMaxPrice').value),takeProfitCents:Number($('cfgTakeProfit').value),stopLossPct:Number($('cfgStopLoss').value)});}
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
    Fuentes oficiales de liquidación (coinciden con WEB polymarket.com, NO con la app móvil):

    Target (Price to Beat), fijo toda la ronda:
      1) Gamma eventMetadata.priceToBeat  → canónico
      2) Fallback: GET /api/crypto/crypto-price variant=fiveminute twapLookbackSeconds=60 → openPrice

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

    def target_loop(self):
        session = self._session()
        while True:
            now = time.time()
            start = self._round_start(now)
            with self.lock:
                if self.start != start:
                    self.start = start
                    self.target = None
                    self.target_error = 'Buscando apertura oficial'
                    self.market_id = None
                    self.slug = None
                    self._log(f'Ronda {start} ({self._iso_z(start)}) — target reiniciado')
                have = self.target is not None
            if have:
                time.sleep(1.0)
                continue
            if now < start + 1.5:
                time.sleep(0.2)
                continue
            try:
                # 1) Fuente canónica de liquidación: Gamma priceToBeat (igual que web)
                value, slug, mid = self._fetch_gamma_target(session, start)
                with self.lock:
                    if self.start == start and self._round_start() == start:
                        self.target = value
                        self.target_error = ''
                        self.slug = slug
                        self.market_id = mid
                        self._log(f'TARGET fijo Gamma priceToBeat={value} slug={slug} market={mid}')
            except Exception as exc:
                # Fallback solo crypto-price si Gamma aún no publicó priceToBeat
                try:
                    value = self._fetch_crypto_price_open(session, start)
                    with self.lock:
                        if self.start == start and self._round_start() == start and self.target is None:
                            self.target = value
                            self.target_error = ''
                            self.slug = f'btc-updown-5m-{start}'
                            self._log(f'TARGET fijo crypto-price openPrice={value} (fallback)')
                except Exception as exc2:
                    msg = f'Apertura: {exc} | fallback: {exc2}'
                    with self.lock:
                        if self.start == start and self.target is None:
                            self.target_error = 'Esperando apertura oficial'
                    if time.time() - self._last_log > 10:
                        self._log(msg)
                        self._last_log = time.time()
                    time.sleep(1.5)
                    continue
            time.sleep(1.0)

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
            tick = self.oracle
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
                'target': self.target if same_round else None,
                'oracle': tick,
                'feed_alive': feed_alive and same_round,
                'tick_stuck': tick_stuck,
                'error': conn_err,
                'slug': self.slug if same_round else None,
                'market_id': self.market_id if same_round else None,
            }

@st.cache_resource
def get_feed(): return OfficialFeed()

@st.cache_resource
def get_direct_component_v100():
    folder=pathlib.Path(tempfile.mkdtemp(prefix='jc_edge_'))
    (folder/'index.html').write_text(HTML_APP,encoding='utf-8')
    return components.declare_component('jc_edge_direct100',path=str(folder))




import os, copy, math, sqlite3, secrets
from zoneinfo import ZoneInfo
from collections import deque

class CoinbaseSocket:
    """Canal WSS público de Coinbase Exchange. Solo BTC-USD, sin claves."""
    HOST='ws-feed.exchange.coinbase.com'
    MAX=16*1024*1024

    def __init__(self):
        import socket, ssl, base64, hashlib
        ctx=ssl.create_default_context()
        raw=socket.create_connection((self.HOST,443),timeout=10)
        try:
            self.sock=ctx.wrap_socket(raw,server_hostname=self.HOST)
            self.stream=self.sock.makefile('rb')
            key=base64.b64encode(os.urandom(16)).decode('ascii')
            req=(f'GET / HTTP/1.1\r\nHost: {self.HOST}\r\nUpgrade: websocket\r\n'
                 f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n')
            self.sock.sendall(req.encode('ascii'))
            status=self.stream.readline(2048).split()
            if status[1:2]!=[b'101']:
                raise ConnectionError('WebSocket HTTP '+(status[1].decode('ascii','ignore') if len(status)>1 else 'sin respuesta'))
            headers={}
            for _ in range(80):
                line=self.stream.readline(8192)
                if line==b'\r\n':break
                name,value=line.split(b':',1)
                headers[name.lower()]=value.strip()
            else:raise ConnectionError('Cabecera WSS incompleta')
            accept=base64.b64encode(hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode('ascii')).digest())
            if (headers.get(b'sec-websocket-accept')!=accept or headers.get(b'upgrade',b'').lower()!=b'websocket'
                or b'upgrade' not in headers.get(b'connection',b'').lower()):
                raise ConnectionError('Handshake WSS inválido')
        except Exception:
            self.close();raw.close();raise

    def close(self):
        try:
            if hasattr(self,'stream'):self.stream.close()
        finally:
            if hasattr(self,'sock'):self.sock.close()

    def send(self,data,opcode=1):
        if isinstance(data,str):data=data.encode()
        n=len(data)
        if n>65535:raise ValueError('Mensaje saliente demasiado grande')
        header=bytes([128|opcode,128|n]) if n<126 else bytes([128|opcode,254])+n.to_bytes(2,'big')
        mask=os.urandom(4)
        self.sock.sendall(header+mask+bytes(x^mask[i%4] for i,x in enumerate(data)))

    def read(self,n):
        data=self.stream.read(n)
        if len(data)!=n:raise ConnectionError('Conexión cerrada por Coinbase')
        return data

    def recv(self):
        msg=bytearray();started=False
        while True:
            a,b=self.read(2);op=a&15;n=b&127
            if a&112 or b&128:raise ValueError('Trama no admitida')
            if n==126:n=int.from_bytes(self.read(2),'big')
            elif n==127:n=int.from_bytes(self.read(8),'big')
            if n+len(msg)>self.MAX:raise ValueError('Mensaje WSS demasiado grande')
            if op>=8 and (n>125 or not a&128):raise ValueError('Control WSS inválido')
            data=self.read(n)
            if op==8:raise ConnectionError('Coinbase cerró el canal')
            if op==9:self.send(data,10);continue
            if op==10:continue
            if op!=(0 if started else 1):raise ValueError('Secuencia de tramas inválida')
            started=True;msg.extend(data)
            if a&128:return msg.decode('utf-8')

class PaperEngine:
    def __init__(self, feed, parallel=False):
        self.cb_ids={};self.cb_cleaned=0
        self.cb_ws_error=self.cb_candles_error=''
        self.parallel=parallel;self.shadow=None;self.auditError='';self.context={};self.auditKey=None;self.anchor=None;self.regime=None;self.auditRound=None
        self.feed=feed; self.lock=threading.RLock(); self.trades=deque(); self.samples=deque(); self.bids={}; self.asks={}; self.candle={}; self.bookAt=self.tradeAt=self.polyAt=0; self.btc=0; self.quotes={}; self.market=None; self.signal=None; self.entryStatus='Conectando'; self.error='Conectando'; self.notice=''; self.storageError=''; self.seen=deque(maxlen=1000); self.obi_filtered=None; self.obi_at=0; self.ack=None
        # Cerebro calmado: suavizado + confirmación de dirección + presión filtrada
        self.radar_dir=None;self.strength_ema=None; self.dir_confirm=0; self.last_candidate=None; self.pressure_ema=None
        self.state=dict(history=[],accountCash=200.,assignedCapital=200.,metaBalance=300.,stakePct=1,maxEntriesPerRound=1,maxEntryPriceCents=55,takeProfitCents=85,stopLossPct=0,test500=True,activePos=None,roundNumber=0,botRunning=False,entriesThisRound=0,locked=None,pendingPositions=[])
        path=pathlib.Path(os.getenv('JC_DATA_DIR','data')) ; path.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path/('jc_audit500_34.sqlite3' if parallel else 'jc_audit500_base.sqlite3'),check_same_thread=False); self.db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)'); row=self.db.execute('SELECT payload FROM state WHERE id=1').fetchone()
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=NORMAL')
        self.db.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
        self.db.execute('CREATE TABLE IF NOT EXISTS closed(seq INTEGER PRIMARY KEY, data TEXT NOT NULL)')
        if row:self.state.update(json.loads(row[0]))
        self.state['history']=[json.loads(r[0]) for r in self.db.execute('SELECT data FROM closed ORDER BY seq DESC')]
        self.savedCount=len(self.state['history'])
        self.intent=None
        self.bootToken=secrets.token_hex(16)
        self.state["botRunning"]=False
        self.save()
        if parallel:
            return
        self.shadow=PaperEngine(feed,True)
        self.shadow.lock=self.lock
        threading.Thread(target=self.shadow.settlement_loop,daemon=True).start()
        threading.Thread(target=self.coinbase,daemon=True).start();threading.Thread(target=self.loop,daemon=True).start();threading.Thread(target=self.settlement_loop,daemon=True).start()
    def save(self):
        try:
            # Cada cierre se escribe una vez, en la misma transacción que el saldo.
            history=self.state['history']
            live={k:v for k,v in self.state.items() if k!='history'}
            with self.db:
                for idx in range(self.savedCount,len(history)):
                    self.db.execute('INSERT INTO closed VALUES(?,?)',(idx+1,json.dumps(history[-1-idx],allow_nan=False)))
                self.db.execute('INSERT OR REPLACE INTO state VALUES(1,?)',(json.dumps(live,allow_nan=False),))
            self.savedCount=len(history)
            self.storageError=''
        except Exception as e:self.storageError='Error guardando: '+str(e);self.state['botRunning']=False
    def reset_audit(self):
        self.anchor=None;self.regime=None;self.first={};self.auditKey=None
        if self.parallel:self.intent=None

    def variant(self):
        return 'regla34' if self.parallel else 'principal'

    def ceiling(self):
        top=self.state['maxEntryPriceCents']
        if self.parallel and self.anchor is not None:
            return min(top,max(34,self.anchor))
        return top

    @staticmethod
    def prefixed(tag,data):
        return {tag+'_'+k:v for k,v in data.items()}

    def closing_projection(self,now,start,dist,obi,flow,trend):
        # Muestreo uniforme para no sobreponderar ráfagas de transacciones.
        buckets={}
        for t,v in sorted(self.samples):
            if max(start,now-60)<=t<=now:
                buckets[int(t//5)]=(t,v)
        points=list(buckets.values())
        remaining=max(1,start+300-now)
        drift=0.; sigma=0.; horizon=0.; agreement=0.
        if len(points)>=2:
            dt=max(1.,points[-1][0]-points[0][0])
            changes=[(b[1]-a[1],b[0]-a[0]) for a,b in zip(points,points[1:]) if b[0]>a[0]]
            drift=(points[-1][1]-points[0][1])/dt
            if changes:
                sigma=math.sqrt(sum(dx*dx for dx,_ in changes)/sum(d for _,d in changes))
                path=sum(abs(dx) for dx,_ in changes)
                persistence=abs(points[-1][1]-points[0][1])/path if path else 0.
                sign=1 if drift>0 else -1 if drift<0 else 0
                agreement=sum(max(0.,sign*x) for x in (obi,flow,math.tanh(trend/max(1.,sigma*math.sqrt(60)))))/3
                # Extrapolación limitada a la ventana observada; no prolonga un impulso breve toda la ronda.
                horizon=min(remaining,dt)*persistence*agreement
        move=drift*horizon
        scale=max(1.,sigma*math.sqrt(remaining))
        z=(dist+move)/scale
        strength=math.erf(z/math.sqrt(2))
        factor=strength/(dist+move) if abs(dist+move)>1e-9 else math.sqrt(2/math.pi)/scale
        return dict(strength=strength,move=move,scale=scale,drift=drift,horizon=horizon,agreement=agreement,
                    targetContribution=dist*factor,motionContribution=move*factor)

    def features(self,now,start,f,o,raw,obi,cvd,flow,mom,e5,e9,dist,directional,strength,confidence,clamp):
        # Ventanas retrospectivas. Volatilidad = desviación de precios en USD.
        def pstdev(values):
            mid=math.fsum(values)/len(values)
            return math.sqrt(math.fsum((x-mid)**2 for x in values)/len(values))
        remaining=max(1,start+300-now)
        projection=self.closing_projection(now,start,dist,obi,flow,e5-e9)
        data=dict(fuenteCoinbase=self.cb_status(now),ts=now,segundosRonda=now-start,restantes=remaining,score=confidence,
            obi_raw=raw,obi_filtrado=obi,cvd30USD=cvd,flujo30=flow,
            volumen30USD=sum(abs(v) for t,v in self.trades if t>now-30),
            momentum18USD=mom,ema5=e5,ema9=e9,tendencia=e5-e9,
            objetivoBTC=f['target'],oraculo=o['value'],coinbase=self.btc,distOraculo=dist,
            distSpot=self.btc-f['target'],brecha=self.btc-o['value'],
            edadOraculoMs=1000*now-o['timestamp'],edadSpotMs=(now-self.tradeAt)*1000,
            edadLibroCoinbaseMs=(now-self.bookAt)*1000,
            aporteOBI=0.,aporteCVD=0.,aporteMom=projection['motionContribution'],
            aporteEMA=0.,aporteDist=projection['targetContribution'],
            desplazamientoProyectadoUSD=projection['move'],incertidumbreUSD=projection['scale'],
            horizonteImpulso=projection['horizon'],acuerdoFlujo=projection['agreement'],
            fuerzaBruta=directional,fuerzaSuavizada=strength,confirmaciones=self.dir_confirm)
        for n in (30,60):
            values=[v for t,v in self.samples if now-n<=t<=now]
            data[f'muestras{n}']=len(values)
            data[f'volPrecio{n}USD']=pstdev(values) if len(values)>1 else None
        for n in (5,10):
            vals=[self.candle.get(int(now//60)-i) for i in range(1,n+1)]
            data[f'rangoCierres{n}mUSD']=max(vals)-min(vals) if None not in vals else None
        return {k:round(v,8) if isinstance(v,float) else v for k,v in data.items()}

    def capture(self,d):
        q=self.quotes[d]
        return dict(self.context,ask=q['ask'],bid=q['bid'] if q['bid']>=0 else None,
                    spread=q['ask']-q['bid'] if q['bid']>=0 and q['ask']<100 else None,
                    askOpuesto=self.quotes['DOWN' if d=='UP' else 'UP']['ask'],
                    libroTs=q['at'],cantidadAsk=float(q['asks'][0]['size']) if q['asks'] else 0)

    def observe(self,p,now):
        try:
            a=p['audit'];q=self.quotes[p['direction']];bid=q['bid']
            if bid<0:return
            a.update(ultimoBid=bid,ultimoBidTs=now)
            for key,fun in [('maxBid',max),('minBid',min)]:
                if key not in a or fun(a[key],bid)!=a[key]:
                    a[key]=bid;a[key+'Ts']=now
            sale=self.fill(q['bids'],p['rate'],quantity=p['contracts'])
            if sale:
                net=round(sale['gross']-sale['fee']-p['stakeUsd'],6)
                a['maxNetoVenta']=max(net,a.get('maxNetoVenta',net))
                a['minNetoVenta']=min(net,a.get('minNetoVenta',net))
            if now-p.get('auditSaved',p['opened'])>=10:
                p['auditSaved']=now;self.save()
        except Exception as exc:self.auditError='Seguimiento: '+str(exc)[:120]

    def event(self,kind,d,reason,now,p=None):
        key=(kind,d,reason)
        if key==self.auditKey:return
        try:
            row=dict(variante=self.variant(),ronda=self.market['slug'],instante=now,tipo=kind,
                     direccion=d,motivo=reason,referencia=self.anchor,limite=self.ceiling(),
                     idOperacion=(p or {}).get('audit',{}).get('idOperacion'),
                     **(self.capture(d) if d else self.context))
            with self.db:self.db.execute('INSERT INTO events(data) VALUES(?)',(json.dumps(row,allow_nan=False),))
            self.auditKey=key
        except Exception as exc:self.auditError='Registro: '+str(exc)[:120]

    def audit_stats(self):
        b=self.shadow
        if not b:return ''
        h=b.state['history']
        net=sum(x['net'] for x in h)
        err=self.auditError or b.auditError or b.storageError
        return f"Prueba 34¢ · {len(h)} cierres · Neto ${net:+.2f} · {len(b.state['pendingPositions'])} pendientes"+(' · '+err if err else '')

    def export(self):
        import io,csv,zipfile,base64
        with self.lock:
            datasets=[]
            for bot in (self,self.shadow):
                datasets.append((bot.variant(),list(reversed(bot.state['history'])),
                                 bot.db.execute('SELECT data FROM events ORDER BY id').fetchall()))
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as archive:
            for name,history,events in datasets:
                for tag,rows in [('cierres',history),('eventos',[json.loads(x[0]) for x in events])]:
                    buf=io.StringIO(newline='')
                    cols=list(dict.fromkeys(k for r in rows for k in r if k!='pnl')) or ['ronda']
                    writer=csv.DictWriter(buf,cols,extrasaction='ignore')
                    writer.writeheader();writer.writerows(rows)
                    archive.writestr(name+'_'+tag+'.csv',buf.getvalue().encode('utf-8-sig'))
            archive.writestr('LEEME.txt',"""Simulación BTC 5 min. Los dos motores comparten señales, no dinero ni posiciones.
Principal conserva las entradas de la versión 97. Regla34 limita cada nivel a
min(máximo configurado, max(34, primer ask válido de la señal continua)).
La referencia caduca al perder o cambiar la señal, pausar o cambiar de ronda.
Comparar por ronda y periodo, incluyendo rondas sin compra. La prueba termina
con 500 cierres principales en modo 500. La variante puede tener otro número.
Los eventos registran transiciones, no cada consulta repetida ni el libro completo.
senal_ corresponde a la señal confirmada, decision_ a la intención de compra
y ejecucion_ al ciclo de compra. ts e instante son segundos Unix UTC.
Precios de contratos en centavos. BTC y resultados en dólares. VolPrecio es
desviación poblacional de precios por transacción en la ventana disponible.
Los aportes suman fuerzaBruta. OBI/CVD/EMA modulan el impulso proyectado, no son aportes aditivos. Score heurístico, no probabilidad calibrada.
maxBid y minBid son cotizaciones observadas. Los netos de venta requieren
liquidez para toda la posición y descuentan comisiones. No son ventas reales.
El último indicador disponible antes del cierre puede preceder al vencimiento.
No usar datos posteriores a la decisión para predecir la entrada.""")
        return base64.b64encode(out.getvalue()).decode()

    def cb_trade(self,m,now):
        t=datetime.datetime.fromisoformat(m['time'].replace('Z','+00:00')).timestamp()
        key=int(m['trade_id'])
        if t<now-60 or t>now+1 or key in self.cb_ids:return
        price=float(m['price']);size=float(m['size'])
        if not (0<price<1e8 and 0<size<1e8 and m['side'] in ('buy','sell')):return
        self.cb_ids[key]=t
        self.samples.append((t,price))
        self.trades.append((t,price*size*(1 if m['side']=='sell' else -1)))
        if t>=self.tradeAt:
            self.btc=price;self.tradeAt=t
            self.candle[int(t)//60]=price

    def cb_trim(self,now):
        self.trades=deque(sorted((x for x in self.trades if x[0]>=now-30),key=lambda x:x[0]))
        self.samples=deque(sorted((x for x in self.samples if x[0]>=now-60),key=lambda x:x[0]))
        self.cb_ids={k:t for k,t in self.cb_ids.items() if t>=now-60}
        self.candle=dict(sorted(self.candle.items())[-40:])

    def seed_candles(self):
        # Solo histórico inicial de la versión 97. Nunca se usa como cotización.
        while len(self.candle)<9:
            try:
                r=requests.get('https://api.exchange.coinbase.com/products/BTC-USD/candles',params={'granularity':60},timeout=8)
                r.raise_for_status()
                rows=r.json()
                with self.lock:
                    for row in rows[:40]:self.candle.setdefault(int(row[0])//60,float(row[4]))
                    self.candle=dict(sorted(self.candle.items())[-40:])
                self.cb_candles_error=''
            except Exception as exc:self.cb_candles_error=type(exc).__name__
            if len(self.candle)<9:time.sleep(15)

    def cb_session(self,ws):
        ws.send(json.dumps(dict(type='subscribe',product_ids=['BTC-USD'],channels=['level2_batch','matches'])))
        started=time.time()
        while True:
            m=json.loads(ws.recv());now=time.time();kind=m.get('type')
            if kind=='error':raise ConnectionError(str(m.get('message','Suscripción rechazada'))[:90])
            with self.lock:
                if now-max(self.bookAt,started)>12:raise TimeoutError('Sin libro actualizado')
                if now-max(self.tradeAt,started)>15:raise TimeoutError('Sin operaciones recientes')
                if kind=='snapshot':
                    bids={float(row[0]):float(row[1]) for row in m['bids']}
                    asks={float(row[0]):float(row[1]) for row in m['asks']}
                    if not bids or not asks:raise ValueError('Libro vacío')
                    self.bids=bids;self.asks=asks;self.bookAt=now
                elif kind=='l2update' and self.bookAt:
                    ts=datetime.datetime.fromisoformat(m['time'].replace('Z','+00:00')).timestamp() if m.get('time') else now
                    if not -1<=now-ts<5:raise TimeoutError('Libro atrasado')
                    for side,p,q in m['changes']:
                        book=self.bids if side=='buy' else self.asks;p=float(p);q=float(q)
                        if q:book[p]=q
                        else:book.pop(p,None)
                    self.bookAt=min(now,ts)
                elif kind=='match':
                    self.cb_trade(m,now)
                if now-self.cb_cleaned>0.5 or (len(self.samples)>1 and self.samples[-1][0]<self.samples[-2][0]):
                    self.cb_trim(now);self.cb_cleaned=now
                if self.bookAt and self.tradeAt:self.cb_ws_error=''

    def coinbase(self):
        threading.Thread(target=self.seed_candles,daemon=True).start()
        delay=1
        while True:
            ws=None;begin=time.time()
            try:
                ws=CoinbaseSocket()
                self.cb_session(ws)
            except Exception as exc:
                with self.lock:
                    self.cb_ws_error=(type(exc).__name__+' '+str(exc))[:100]
                    self.bookAt=self.tradeAt=0
                    self.bids={};self.asks={};self.samples.clear();self.trades.clear();self.cb_ids.clear()
                    self.pressure_ema=self.obi_filtered=None
                    self.intent=None;self.reset_audit()
                    if self.shadow:self.shadow.reset_audit()
            finally:
                if ws:
                    try:ws.close()
                    except Exception:pass
            if time.time()-begin>30:delay=1
            time.sleep(delay);delay=min(delay*2,12)

    def cb_status(self,now):
        if self.cb_ws_error:return 'Coinbase · reconectando · '+self.cb_ws_error
        if now-self.bookAt>=5:return 'Coinbase · esperando libro en directo'
        if now-self.tradeAt>=5:return 'Coinbase · esperando operaciones en directo'
        if len(self.candle)<9:return f'Coinbase · velas {len(self.candle)}/9 '+self.cb_candles_error
        if len(self.samples)<2 or self.samples[0][0]>=now-10:return 'Coinbase · reuniendo 10 s de muestras'
        return 'Coinbase · WebSocket directo'
    @staticmethod
    def get(url,**params):
        r=requests.get(url,params=params,timeout=5);r.raise_for_status();return r.json()
    @staticmethod
    def parse(v):return json.loads(v) if isinstance(v,str) else v
    def loop(self):
        from concurrent.futures import ThreadPoolExecutor
        pool=ThreadPoolExecutor(max_workers=2)
        while True:
            try:
                start=int(time.time())//300*300;slug='btc-updown-5m-'+str(start)
                if not self.market or self.market['slug']!=slug:
                    markets=self.get('https://gamma-api.polymarket.com/markets',slug=slug)
                    if not markets:
                        with self.lock:
                            self.error='Mercado 5m aún no disponible'
                            self.signal=None
                            self.polyAt=0
                        time.sleep(2)
                        continue
                    m=markets[0]
                    if not m.get('acceptingOrders'):raise ValueError('Mercado cerrado')
                    ids=dict(zip([x.upper() for x in self.parse(m['outcomes'])],self.parse(m['clobTokenIds'])))
                    if m.get('slug')!=slug or set(ids)!={'UP','DOWN'}:raise ValueError('Mercado inválido')
                    rate=self.terms(m)
                    with self.lock:self.market=dict(slug=slug,ids=ids,rate=rate,minimum=float(m['orderMinSize']));self.polyAt=0
                tasks={d:pool.submit(self.get,'https://clob.polymarket.com/book',token_id=t) for d,t in self.market['ids'].items()}
                quotes={}
                for d,task in tasks.items():
                    b=task.result()
                    if str(b['asset_id'])!=str(self.market['ids'][d]):raise ValueError('Token incorrecto')
                    quotes[d]=self.book(b)
                if any(not -1<=time.time()-q['at']<5 or q['at']<start for q in quotes.values()):
                    raise ValueError('Esperando libros vigentes')
                with self.lock:
                    if int(time.time())//300*300!=start:continue
                    self.rollover(start);self.quotes=quotes;self.polyAt=min(time.time(),*(q['at'] for q in quotes.values()));self.cycle(start)
            except Exception as e:
                with self.lock:
                    self.error=str(e)[:100];self.signal=None;self.polyAt=0;self.intent=None
                    self.reset_audit()
                    self.shadow.reset_audit()
            time.sleep(.5)
    def rollover(self,start):
        if self.auditRound!=start:
            self.auditRound=start
            self.reset_audit()
        if self.shadow:self.shadow.rollover(start)
        s=self.state;p=s['activePos'];changed=False
        if p and p['round']<start:
            s['pendingPositions'].append(p);s['activePos']=None;changed=True
        if s['roundNumber']!=start:
            self.intent=None
            self.signal=None
            self.polyAt=0
            self.error='Esperando datos de la nueva ronda'
            s.update(roundNumber=start,entriesThisRound=0,locked=None)
            self.obi_filtered=None;self.obi_at=0
            self.radar_dir=None;self.strength_ema=None;self.dir_confirm=0;self.last_candidate=None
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
            before=dict(copy.deepcopy({k:v for k,v in self.state.items() if k!='history'}),history=list(self.state['history']))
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
    def cycle(self,start):
        self.context={}
        self.candidate=None
        self.tick=time.time()
        running=self.state['botRunning']
        self._primary_cycle(start)
        b=self.shadow
        if not b:return
        try:
            if not running and b.state['botRunning']:
                b.state['botRunning']=False;b.intent=None;b.save()
            b.market=self.market;b.quotes=self.quotes;b.polyAt=self.polyAt
            b.context=self.context
            p=b.state['activePos']
            if p and p['slug']==b.market['slug']:b.handle_exit(p,self.tick)
            d=self.candidate
            b.signal=dict(direction=d,score=self.context.get('score')) if self.context else None
            b.state['locked']=b.state['activePos']['direction'] if b.state['activePos'] else d
            if self.context:b.try_entry(start,self.tick,d)
            else:
                if b.regime:b.event('INTERRUMPIDA',b.regime,'Datos no vigentes',self.tick)
                b.intent=None;b.reset_audit()
            if not self.state['botRunning'] and b.state['botRunning']:
                b.state['botRunning']=False;b.intent=None;b.save()
        except Exception as exc:
            b.auditError='Error paralelo: '+str(exc)[:120]
            b.state['botRunning']=False;b.intent=None

    def _primary_cycle(self,start):
        self.rollover(start);s=self.state;s['locked']=None;now=time.time();f=self.feed.snapshot();pos=s['activePos'];self.error='';self.signal=None;self.entryStatus='Esperando señal del cerebro'
        self.tick=now
        if pos and pos['slug']==self.market['slug']:
            self.handle_exit(pos,now)
        o=f['oracle']
        # Libro de órdenes / muestras: independientes del lag del BTC para no apagar el radar
        book_ok = now-self.bookAt<5 and now-self.tradeAt<5 and f['start']==start and f['target'] and len(self.samples)>1 and self.samples[0][0]<now-10 and len(self.candle)>=9
        if not book_ok or not o:
            if self.regime:self.event('INTERRUMPIDA',self.regime,'Datos incompletos',now)
            self.reset_audit()
            self.radar_dir=None;self.strength_ema=None
            self.dir_confirm=0
            self.last_candidate=None
        if not book_ok:
            self.intent=None
            self.error=f['error'] or (self.cb_status(now) if f['start']==start and f['target'] else 'Esperando apertura oficial')
            self.entryStatus=self.error
            return
        if not o:
            self.intent=None
            self.error=f['error'] or 'Esperando precio oficial BTC'
            self.entryStatus=self.error
            return
        # Vigencia para entradas: Chainlink TWAP 60s tiene lag natural ~5–15s entre publicaciones.
        # No es desconexión. Solo se considera no vigente si el lag supera la banda del TWAP
        # o el tick está atascado / el poll no refresca received_at.
        btc_age = now - o['timestamp'] / 1000
        recv_age = now - (o.get('received_at', 0) / 1000.0) if o.get('received_at') else 999
        tick_stuck = bool(f.get('tick_stuck'))
        btc_fresh = (
            -2 <= btc_age < 18
            and recv_age < 5
            and not tick_stuck
            and o['timestamp'] / 1000 >= start
        )
        clamp=lambda x:max(-1,min(1,x))
        buy=sum(p*self.bids[p] for p in sorted(self.bids,reverse=True)[:10])
        sell=sum(p*self.asks[p] for p in sorted(self.asks)[:10])
        obi_raw=(buy-sell)/max(1,buy+sell)
        alpha_obi=1-math.exp(-max(0,now-self.obi_at)/4.5)
        self.obi_filtered=obi_raw if self.obi_filtered is None or now-self.obi_at>12 else self.obi_filtered+alpha_obi*(obi_raw-self.obi_filtered)
        self.obi_at=now
        obi=self.obi_filtered
        cvd=sum(v for t,v in self.trades if t>now-30)
        flow=cvd/max(1,sum(abs(v) for t,v in self.trades if t>now-30))
        past=next((p for t,p in self.samples if t>=now-18),self.samples[0][1])
        mom=self.btc-past
        def ema(n):
            vals=[v for k,v in sorted(self.candle.items())];v=vals[0]
            for x in vals:v+=(x-v)*2/(n+1)
            return v
        trend=ema(5)-ema(9)
        dist=o['value']-f['target']
        remaining=max(1,start+300-now)
        # Modelo de cierre: distancia oficial + desplazamiento proyectado, en USD.
        # El flujo valida la persistencia del movimiento; no se suma como dólares.
        projection=self.closing_projection(now,start,dist,obi,flow,trend)
        directional=projection['strength']
        # Suavizado lento y estable (alpha fijo bajo)
        if self.strength_ema is None:
            self.strength_ema=directional
        else:
            alpha_s=0.22 if abs(directional)>0.35 else 0.14
            self.strength_ema=self.strength_ema+alpha_s*(directional-self.strength_ema)
        strength=self.strength_ema
        # Zona muerta: evita oscilaciones alrededor de cero
        DEAD=0.11
        if abs(strength)<DEAD:
            raw_dir=None
        else:
            raw_dir='UP' if strength>0 else 'DOWN'
        # Confirmación: exige 2 lecturas seguidas del mismo lado para cambiar
        if raw_dir is None:
            self.dir_confirm=0
            self.last_candidate=None
            direction=None
        elif raw_dir==self.last_candidate:
            self.dir_confirm=min(self.dir_confirm+1,5)
            direction=raw_dir if self.dir_confirm>=2 else None
        else:
            self.last_candidate=raw_dir
            self.dir_confirm=1
            direction=None
        confidence=math.floor(50+50*abs(strength)+.5) if direction else None
        candidate=direction if btc_fresh else None
        if not candidate or (self.intent and self.intent['direction']!=candidate):
            self.intent=None
        # La memoria del radar no autoriza entradas durante lecturas neutras.
        if candidate:
            self.radar_dir=candidate
        d=candidate if btc_fresh else None
        s['locked']=candidate
        score=confidence if candidate else None
        if candidate:
            label=f"{d} · SCORE {score} · ASK {self.quotes[d]['ask']:.1f}¢"
        elif d:
            label=f"Última señal {d} · sin nueva entrada"
        else:
            label="BTC atrasado" if not btc_fresh else "Esperando primera señal"
        self.signal=dict(direction=d,score=score,label=label,ind=[
            ['Obi',f'{50+50*obi:.1f}% BIDS',obi],
            ['Cvd',f'${cvd:.0f}',flow],
            ['Mom',f'{mom:.2f}$ / 18s',clamp(mom/28)],
            ['Ema','ALCISTA' if trend>=0 else 'BAJISTA',clamp(trend/28)],
            ['Lag',f"{float(format(o['value'],'.2f'))-float(format(f['target'],'.2f')):+.2f}$" if btc_fresh else '--',clamp(dist/projection['scale']) if btc_fresh else 0]
        ])
        # Compras solo con TWAP vigente (banda natural Chainlink). Feed vivo ≠ tick usable.
        if btc_fresh:
            self.error=''
            self.candidate=candidate
            try:
                self.context=self.features(now,start,f,o,obi_raw,obi,cvd,flow,mom,ema(5),ema(9),dist,directional,strength,confidence,clamp)
            except Exception as exc:
                self.auditError='Indicadores: '+str(exc)[:120]
                self.context=dict(ts=now,score=confidence)
            self.try_entry(start, now, candidate)
        else:
            self.intent=None
            if not self.error:
                self.error=''
            if self.regime:self.event('INTERRUMPIDA',self.regime,'Oráculo no vigente',now)
            self.reset_audit()
            self.entryStatus='BTC TWAP no vigente · sin nuevas compras'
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

    def goal_progress(self):
        s=self.state
        left=max(0,round(s['metaBalance']-(s['accountCash']-s['assignedCapital']),6))
        pct=100 if not left else min(99.99,max(0,round(100*(1-left/s['metaBalance']),2)))
        return dict(remaining=left,percent=pct,reached=not left)

    def try_entry(self,start,now,candidate):
        s=self.state;d=candidate;p=s['activePos']
        if self.parallel and (not d or (self.intent and self.intent['direction']!=d)):
            self.intent=None
        if p:
            a=p['audit']
            if d and d!=a['ultimaDireccion']:
                a['cambiosSenal']+=1;a['ultimaDireccion']=d
                self.event('CAMBIO',d,'Nueva dirección confirmada',now,p)
            a.update(self.prefixed('ultima',self.context))
            a['ultimaSenal']=d or 'ESPERA'
        if not s['botRunning'] and not p:
            self.reset_audit()
            return self._entry(start,now,d)
        if d!=self.regime:
            if self.regime and not p and self.intent is None:
                self.event('FIN_SEÑAL',self.regime,'Cambio o pérdida de señal',now)
            self.reset_audit()
            self.regime=d
            if d:
                self.first=self.capture(d)
                self.event('SEÑAL',d,'Dirección confirmada',now,p)
        if d and self.anchor is None and 0<self.quotes[d]['ask']<100 and 0<=now-self.polyAt<5 and self.market['slug']==f'btc-updown-5m-{start}':
            self.anchor=self.quotes[d]['ask']
        self._entry(start,now,d)
        if not d:return
        if not p and s['activePos']:
            self.event('COMPRA',d,'Ejecutada',now,s['activePos'])
        elif self.intent and self.entryStatus=='Confirmando precio':
            self.event('INTENCIÓN',d,self.entryStatus,now)
        else:
            self.event('SIN_COMPRA',d,self.entryStatus,now,p)

    def _entry(self,start,now,candidate):
        s=self.state; d=candidate; q=self.quotes.get(d,{})
        stake=round(s['assignedCapital']*s['stakePct']/100,2)
        price=q.get('ask',100)
        if s['activePos']:status='Posición abierta'
        elif self.storageError:status=self.storageError
        elif not s['botRunning']:status='Bot pausado · pulsa INICIAR'
        elif s['test500'] and len(s['history'])+len(s['pendingPositions'])>=500:status='Prueba de 500 · esperando cierres' if s['pendingPositions'] else 'Prueba completada'
        elif not s['test500'] and self.goal_progress()['reached']:status='Meta de ganancias alcanzada'
        elif s['entriesThisRound']>=s['maxEntriesPerRound']:status='Máximo de entradas de esta ronda alcanzado'
        elif self.signal is None or d not in ('UP','DOWN'):status='Esperando señal del cerebro'
        elif not self.market or self.market['slug']!=f'btc-updown-5m-{start}' or not 0<=now-self.polyAt<5:status='Esperando cotización vigente'
        elif start+300-now<=2:status='Ronda por finalizar'
        elif not 0<price<100 or price>s['maxEntryPriceCents'] or price>=s['takeProfitCents']:status='Esperando precio de entrada'
        elif not 0<stake<=self.available():status='Saldo insuficiente para la apuesta'
        else:
            if self.intent is None:
                self.intent=dict(at=now,ref=price,score=self.signal['score'],direction=d,decision=self.capture(d))
            order=self.intent
            if order['direction']!=d or now-order['at']>5:
                self.intent=None
                self.entryStatus='Renovando cotización'
                return
            if self.signal['direction']!=d or s['locked']!=d:
                self.entryStatus='Confirmando señal'
                return
            if min(now,q['at'])<order['at']+.5:
                self.entryStatus='Confirmando precio'
                return
            if self.parallel and price>self.ceiling():
                self.entryStatus='Regla 34: precio superior a referencia y umbral'
                return
            self.intent=None
            rate=self.market['rate']
            fill=self.fill(q['asks'],rate,budget=stake,limit=min(self.ceiling(),s['takeProfitCents']-.000001))
            if not fill or fill['qty']<self.market['minimum']:
                self.entryStatus='Sin liquidez suficiente o por debajo del mínimo'
                return
            avg=fill['avg']
            s['activePos']=dict(direction=d,slug=self.market['slug'],round=start,stopPct=s['stopLossPct'],
                entryCents=avg,stopCents=avg*(1-s['stopLossPct']/100) if s['stopLossPct'] else 0,
                targetCents=s['takeProfitCents'],stakeUsd=round(fill['gross']+fill['fee'],6),
                contracts=fill['qty'],currentCents=q['bid'],openTime=self.clock('%H:%M:%S'),
                rate=rate,buyFee=fill['fee'],principal=fill['gross'],signalScore=self.signal['score'],
                ref=order['ref'],delayMs=round(1000*(now-order['at'])),opened=now,limit=s['maxEntryPriceCents'],budget=stake)
            p=s['activePos']
            p['audit']=dict(idOperacion=secrets.token_hex(8),variante=self.variant(),referenciaSenal=self.anchor,
                limiteEfectivo=self.ceiling(),cambiosSenal=0,ultimaDireccion=d,**self.prefixed('senal',self.first),
                **self.prefixed('decision',order['decision']),**self.prefixed('ejecucion',self.capture(d)))
            p['audit'].update(self.prefixed('ultima',self.context))
            p['audit']['ultimaSenal']=d
            self.observe(p,now)
            s['entriesThisRound']+=1;self.save()
            self.entryStatus=self.storageError or f'Compra {d} · {avg:.2f}¢'
            return
        self.intent=None
        self.entryStatus=status

    @staticmethod
    def clock(fmt):return datetime.datetime.now(ZoneInfo('America/New_York')).strftime(fmt)

    def handle_exit(self,p,now):
        q=self.quotes[p['direction']];cur=q['bid']
        self.observe(p,now)
        p['currentCents']=cur
        if not p.get('sell'):
            reason='TP' if cur>=p['targetCents'] else ('SL' if p['stopPct'] and 0<=cur<=p['stopCents'] else None)
            if reason:
                p['sell']=dict(reason=reason,at=now,ref=cur)
                self.save()
            return
        order=p['sell']
        if min(now,q['at'])<order['at']+.5:return
        reason=order['reason']
        fill=self.fill(q['bids'],p['rate'],quantity=p['contracts'],limit=p['targetCents'] if reason=='TP' else 0)
        if not fill:
            if reason=='TP':
                p.pop('sell')
                if p['stopPct'] and 0<=cur<=p['stopCents']:p['sell']=dict(reason='SL',at=now,ref=cur)
                self.save()
            return
        self.record_close(p,fill['avg'],reason,fill)
        self.state['activePos']=None
        self.save()

    def record_close(self,p,price,reason,fill=None):
        s=self.state
        gross=round((fill['gross'] if fill else p['contracts']*price/100)-p['principal'],6)
        sellfee=fill['fee'] if fill else 0.
        fees=round(p['buyFee']+sellfee,5)
        net=round(gross-fees,6)
        s['accountCash']=round(s['accountCash']+net,6)
        order=p.get('sell') if fill else None
        s['history'].insert(0,dict(hora=p['openTime'],fecha=self.clock('%Y-%m-%d'),cierre=self.clock('%H:%M:%S'),
            ronda=p['slug'],motivo=reason,stop=round(p['stopCents'],3) if p['stopPct'] else 'OFF',
            objetivo=p['targetCents'],senal=p['direction'],entry=p['entryCents'],exit=price,net=net,
            resultado='GANADA' if net>0 else ('PERDIDA' if net<0 else 'EMPATE'),inversion=p['stakeUsd'],pnl=f"{net:+.2f} USD",
            bruto=gross,tarifa=p['rate'],comisionCompra=p['buyFee'],comisionVenta=sellfee,comisiones=fees,
            saldo=s['accountCash'],contratos=p['contracts'],score=p['signalScore'],precioInicial=p['ref'],
            demoraCompraMs=p['delayMs'],demoraVentaMs=round((time.time()-order['at'])*1000) if order else None,
            referenciaVenta=order['ref'] if order else None,abiertaUTC=datetime.datetime.fromtimestamp(p['opened'],datetime.timezone.utc).isoformat(),
            cierreUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),limite=p['limit'],presupuesto=p['budget']))
        s['history'][0].update(p.get('audit',{}))
        if (len(s['history'])>=500 if s['test500'] else self.goal_progress()['reached']):
            s['botRunning']=False
            self.intent=None
            if self.shadow:
                self.shadow.state['botRunning']=False
                self.shadow.intent=None
                self.shadow.save()
            self.notice='Prueba de 500 completada' if s['test500'] else 'Meta de ganancias alcanzada'

    def command(self,c):
        if not isinstance(c,dict) or c.get('action')=='poll' or c.get('bootToken')!=self.bootToken:return
        with self.lock:
            if c.get('id') in self.seen:self.ack=c.get('id');return
            self.seen.append(c.get('id'));a=c.get('action');s=self.state
            if a=='audit':
                self.notice='Comparación preparada'
            elif a=='verify':
                self.notice=''
            elif a in ('start','pause'):
                self.intent=None
                s['botRunning']=a=='start' and not (len(s['history'])>=500 if s['test500'] else self.goal_progress()['reached'])
                self.save()
                self.notice=self.storageError or ('Bot iniciado' if s['botRunning'] else ('Objetivo alcanzado' if a=='start' else 'Bot pausado'))
            elif a=='close':
                p=s['activePos'];s['botRunning']=False;self.intent=None
                if p and p['round']==int(time.time())//300*300:
                    p['sell']=dict(reason='MANUAL',at=time.time(),ref=p['currentCents'])
                    self.notice='Cierre solicitado · esperando liquidez'
                else:self.notice='Bot pausado · sin posición vigente'
                self.save()
            elif a=='config' and not s['activePos'] and not s['botRunning']:
                v=c.get('config',{});bounds=dict(assignedCapital=(1,1e9),metaBalance=(1,1e9),stakePct=(.01,100),maxEntriesPerRound=(1,100),maxEntryPriceCents=(1,99),takeProfitCents=(1,100),stopLossPct=(0,100))
                if all(isinstance(v.get(k),(int,float)) and lo<=v[k]<=hi for k,(lo,hi) in bounds.items()):
                    if v['assignedCapital']!=s['assignedCapital'] and (s['history'] or s['pendingPositions']):
                        self.notice='Capital inicial fijo durante la prueba';self.ack=c.get('id');return
                    if v['maxEntryPriceCents']>=v['takeProfitCents'] or not float(v['maxEntriesPerRound']).is_integer():
                        self.notice='Revisa el límite, el TP y las entradas por ronda';self.ack=c.get('id');return
                    s['test500']=bool(v.get('test500',s['test500']))
                    if v['assignedCapital']!=s['assignedCapital']:s['accountCash']=v['assignedCapital']
                    v['metaBalance']=round(v['metaBalance'],2)
                    s.update({k:v[k] for k in bounds});self.save();self.notice='Ajustes guardados '+self.clock('%H:%M:%S')
                else:self.notice='Ajustes inválidos. Revisa los valores.'
            else:self.notice='Pausa el bot y cierra la posición antes de cambiar ajustes' if a=='config' else 'Orden no disponible'
            if a in ('pause','start','close','config'):
                self.reset_audit()
                if self.shadow:
                    b=self.shadow
                    if a=='config':
                        if not self.notice.startswith('Ajustes guardados'):
                            self.ack=c.get('id');return
                        for k in bounds:
                            b.state[k]=s[k]
                        b.state['test500']=s['test500']
                        if not b.state['history'] and not b.state['activePos'] and not b.state['pendingPositions']:
                            b.state['accountCash']=s['assignedCapital']
                        b.reset_audit();b.save()
                    else:
                        b.command(dict(c,bootToken=b.bootToken))
            self.ack=c.get('id')
    def pressure_up(self):
        if time.time()-min(self.bookAt,self.tradeAt)>=5 or not self.bids or not self.asks: return None
        buy=sum(p*self.bids[p] for p in sorted(self.bids,reverse=True)[:10])
        sell=sum(p*self.asks[p] for p in sorted(self.asks)[:10])
        raw=100*buy/(buy+sell) if buy+sell>0 else 50.0
        # Suavizado de la barra de presión para que no salte tanto
        if self.pressure_ema is None:
            self.pressure_ema=raw
        else:
            self.pressure_ema=self.pressure_ema+0.28*(raw-self.pressure_ema)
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
                    and now_ts-self.tradeAt < 5 and 1000 < self.btc < 10_000_000):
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
                if sale:mark=dict(bid=sale['avg'],net=round(sale['gross']-sale['fee']-p['stakeUsd'],6))
            return dict(
                cbStatus=self.cb_status(now_ts),auditStats=self.audit_stats(),mark=mark, available=self.available(), spot=spot, goal=self.goal_progress(),
                booksOk=books_ok, coinbaseOk=bool(0<=now_ts-self.bookAt<5 and 0<=now_ts-self.tradeAt<5),
                bootToken=self.bootToken, pressureUp=self.pressure_up(), ack=self.ack,
                state=dict(copy.deepcopy({k:v for k,v in self.state.items() if k!='history'}),
                           history=list(self.state['history'])), signal=self.signal,
                entryStatus=(self.entryStatus if self.polyAt else (self.error or self.entryStatus)),
                error=motor_error, storageError=self.storageError, notice=self.notice,
                btc=btc_val, btcFresh=fresh, feedAlive=feed_alive, source=source, btcLag=lag,
                target=f['target'] if f['start']==int(now_ts)//300*300 else None,
                quotes={d:dict(ask=q['ask'],bid=q['bid']) for d,q in self.quotes.items()},
                positionFresh=bool(p and books_ok and p['slug']==self.market['slug'])
            )

@st.cache_resource
def get_direct_engine_v100():return PaperEngine(get_feed())
engine=get_direct_engine_v100()
payload=engine.snapshot()
hist=payload['state']['history']
payload['revision']=engine.bootToken+'-'+str(len(hist))
if st.session_state.get('jc_loaded_history')==payload['revision']:
    payload['state']['history']=None
if st.session_state.pop('jc_export_pending',False):
    payload['auditZip']=engine.export()
command=get_direct_component_v100()(feed=payload,key='jc_edge_direct_500',default=0)
if isinstance(command,dict):
    st.session_state['jc_loaded_history']=command.get('revision')
engine.command(command)
if isinstance(command,dict) and command.get("action")!="poll" and st.session_state.get("jc_last_command")!=command.get("id"):
    st.session_state["jc_last_command"]=command.get("id")
    if command.get('action')=='audit':st.session_state['jc_export_pending']=True
    st.rerun()

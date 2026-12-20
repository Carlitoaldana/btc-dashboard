import json
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="JC ALPHA EDGE // BTC 15M",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      .stApp {
        background: #040711;
        color: #e6f1ff;
      }
      .block-container {
        padding-top: 0.45rem;
        padding-bottom: 0.45rem;
        max-width: 100%;
      }
      header[data-testid="stHeader"], #MainMenu, footer {
        visibility: hidden;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# Payload de senales (modo solo senal, sin ejecucion automatica)
signal_payload = {
    "ticker": "KXBTC15M",
    "signal": "SUBE",          # "SUBE" | "BAJA" | "ESPERA"
    "prob": 81,
    "pre_signal": "SUBE",
    "pre_prob": 64,
    "strike": 94250.0,
    "price": 94318.0,
    "reversion_pct": 24,
    "cvd_imbalance": 62,
    "whale_usd": 1450000,
    "tv_symbol": "BINANCE:BTCUSDT.P",
    "tv_interval": "15",
}

HUD_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  :root {
    --bg: #040711;
    --panel: rgba(8, 16, 36, 0.9);
    --border: rgba(56, 189, 248, 0.3);
    --cyan: #38bdf8;
    --blue: #2563eb;
    --up: #10b981;
    --down: #f43f5e;
    --warn: #f59e0b;
    --rev: #a855f7;
    --text: #e6f1ff;
    --muted: #7da0c4;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: Inter, system-ui, -apple-system, sans-serif; }
  body { background: var(--bg); color: var(--text); padding: 10px; }
  .hud {
    background:
      radial-gradient(circle at 50% 0%, rgba(37, 99, 235, 0.2), transparent 55%),
      linear-gradient(rgba(56,189,248,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56,189,248,0.03) 1px, transparent 1px),
      var(--panel);
    background-size: 100% 100%, 28px 28px, 28px 28px, 100% 100%;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 14px;
    box-shadow: 0 0 36px rgba(37, 99, 235, 0.16);
  }
  .top {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
    border-bottom: 1px solid rgba(56, 189, 248, 0.16); padding-bottom: 10px; margin-bottom: 12px;
  }
  .brand { font-weight: 800; letter-spacing: 0.08em; color: var(--cyan); font-size: 15px; }
  .pill {
    font-size: 11px; padding: 4px 10px; border-radius: 999px;
    border: 1px solid rgba(16, 185, 129, 0.45); color: #6ee7b7; background: rgba(16, 185, 129, 0.12);
  }
  .grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }
  .card {
    background: rgba(6, 12, 28, 0.92); border: 1px solid rgba(56, 189, 248, 0.22);
    border-radius: 14px; padding: 12px;
  }
  .c3 { grid-column: span 3; }
  .c4 { grid-column: span 4; }
  .c5 { grid-column: span 5; }
  .c6 { grid-column: span 6; }
  .c7 { grid-column: span 7; }
  .c8 { grid-column: span 8; }
  .c12 { grid-column: span 12; }
  @media (max-width: 960px) { .c3, .c4, .c5, .c6, .c7, .c8 { grid-column: span 12; } }
  .label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 6px; }
  .sig-box { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
  .sig-dir { font-size: 28px; font-weight: 900; }
  .up { color: var(--up); }
  .down { color: var(--down); }
  .wait { color: var(--warn); }
  .rev-glow { border-color: rgba(168, 85, 247, 0.8) !important; box-shadow: 0 0 26px rgba(168, 85, 247, 0.28); }
  .meter { height: 8px; background: rgba(148, 163, 184, 0.18); border-radius: 999px; overflow: hidden; margin-top: 8px; }
  .meter > div { height: 100%; background: linear-gradient(90deg, var(--blue), var(--cyan)); transition: width 0.25s ease; }
  .row { display: flex; justify-content: space-between; font-size: 13px; margin: 5px 0; }
  .btn-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
  button {
    background: rgba(37, 99, 235, 0.22); color: var(--text); border: 1px solid rgba(56, 189, 248, 0.4);
    border-radius: 10px; padding: 7px 11px; font-size: 12px; cursor: pointer; font-weight: 600;
  }
  button:hover { background: rgba(56, 189, 248, 0.25); }
  .tv-wrap { position: relative; width: 100%; height: 340px; border-radius: 12px; overflow: hidden; background: #050914; }
  .fallback-note {
    position: absolute; top: 8px; left: 8px; z-index: 5; font-size: 11px;
    background: rgba(4, 7, 17, 0.88); border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 4px 8px; border-radius: 8px; color: var(--cyan);
  }
  .hm-bar { margin: 6px 0; }
  .hm-meta { display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); margin-bottom: 2px; }
  .hm-track { height: 7px; border-radius: 999px; background: rgba(148,163,184,0.14); overflow: hidden; }
  .hm-fill { height: 100%; }
  .whale-item {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12px; padding: 6px 8px; border-radius: 8px;
    background: rgba(15, 23, 42, 0.75); border: 1px solid rgba(56,189,248,0.14); margin-top: 6px;
  }
  .hist-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .hist-box { padding: 8px; border-radius: 10px; border: 1px solid rgba(56,189,248,0.18); background: rgba(4,7,17,0.75); text-align: center; font-size: 12px; }
  .log { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; color: #bae6fd; max-height: 125px; overflow-y: auto; }
</style>
</head>
<body>
<div class="hud">
  <div class="top">
    <div class="brand">⚡ JC ALPHA EDGE // BTC 15M · SOLO SEÑAL</div>
    <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
      <span class="pill" id="liveBadge">EN VIVO · 15M</span>
      <span class="pill" id="timerBadge" style="border-color:rgba(56,189,248,0.4); color:#7dd3fc; background:rgba(56,189,248,0.12);">CIERRE: 12:15</span>
    </div>
  </div>

  <div class="grid">
    <div class="card c3">
      <div class="label">Pre-señal independiente</div>
      <div class="sig-box">
        <div class="sig-dir up" id="preDir">▲ SUBE</div>
        <div style="font-size:20px;font-weight:800;" id="preProb">64%</div>
      </div>
      <div class="meter"><div id="preBar" style="width:64%;"></div></div>
      <div class="row"><span>Estado radar</span><strong style="color:#7dd3fc;">ACTIVO</strong></div>
    </div>

    <div class="card c3">
      <div class="label">Señal oficial · 15m</div>
      <div class="sig-box">
        <div class="sig-dir up" id="mainDir">▲ SUBE</div>
        <div style="font-size:22px;font-weight:900;" id="mainProb">81%</div>
      </div>
      <div class="row"><span>Precio actual</span><strong id="priceVal">$94,318</strong></div>
      <div class="row"><span>CVD / Libro</span><strong id="cvdVal">+62% Compras</strong></div>
    </div>

    <div class="card c3" id="revCard">
      <div class="label">Alerta de reversión IA</div>
      <div class="sig-box">
        <div class="sig-dir" id="revPct" style="color:#c084fc;">24%</div>
        <span class="pill" id="revStatus">ESTABLE</span>
      </div>
      <div class="meter"><div id="revBar" style="width:24%; background:linear-gradient(90deg,#38bdf8,#a855f7);"></div></div>
      <div class="row"><span>Ballenas 15m</span><strong id="whaleVal">$1.45M</strong></div>
    </div>

    <div class="card c3">
      <div class="label">Objetivo Kalshi (<span id="tickerVal">KXBTC15M</span>)</div>
      <div class="row"><span>Strike</span><strong id="strikeVal">$94,250</strong></div>
      <div class="row"><span>Distancia</span><strong id="distVal" class="up">+$68</strong></div>
      <div class="row"><span>Estado</span><strong id="kalshiStatus" class="up">GANANDO (SÍ)</strong></div>
    </div>

    <div class="card c4">
      <div class="label">Núcleo Neural IA 3D</div>
      <canvas id="coreCanvas" width="380" height="235" style="width:100%;height:235px;border-radius:10px;background:#040814;"></canvas>
      <div class="row"><span>Régimen</span><strong id="regimeVal">TENDENCIA</strong></div>
      <div class="row"><span>Confluencia</span><strong id="confVal">4/4 CAPAS</strong></div>
    </div>

    <div class="card c8">
      <div class="label">Gráfica · TradingView (con respaldo de velas)</div>
      <div class="tv-wrap" id="tvContainer">
        <div class="fallback-note" id="tvStatus">Cargando widget TradingView...</div>
        <canvas id="fallbackCanvas" width="900" height="340" style="width:100%;height:100%;display:none;"></canvas>
      </div>
      <div class="btn-row">
        <button onclick="setTf('1','1m')">1m</button>
        <button onclick="setTf('5','5m')">5m</button>
        <button onclick="setTf('15','15m')">15m</button>
        <button onclick="flipSignal()">Alternar SUBE/BAJA</button>
        <button onclick="simReversion()">Simular Reversión 78%</button>
        <button onclick="simWhale()">Barrido Ballena</button>
        <button onclick="retryTv()">Reintentar TradingView</button>
      </div>
    </div>

    <div class="card c6">
      <div class="label">Mapa de liquidaciones (Heatmap)</div>
      <div id="heatmapList"></div>
    </div>

    <div class="card c6">
      <div class="label">Detector de ballenas & últimas 4 rondas</div>
      <div id="whaleList"></div>
      <div class="hist-grid" id="historyGrid" style="margin-top:10px;"></div>
    </div>

    <div class="card c12">
      <div class="label">Terminal de señales</div>
      <div class="log" id="terminalLog"></div>
    </div>
  </div>
</div>

<script>
const DEFAULT_STATE = __PAYLOAD_JSON__;
let STATE = Object.assign({}, DEFAULT_STATE);
let secs = 735;
let tvLoaded = false;
let angle = 0;

const WHALES = [
  { side: "COMPRA", size: "$1.45M", zone: "94,280" },
  { side: "VENTA",  size: "$820K",  zone: "94,460" },
];
const HISTORY = [
  { round: "R-4", dir: "SUBE", ok: true },
  { round: "R-3", dir: "BAJA", ok: true },
  { round: "R-2", dir: "SUBE", ok: false },
  { round: "R-1", dir: "SUBE", ok: true },
];

function fmtUsd(n) { return "$" + Number(n).toLocaleString("en-US", { maximumFractionDigits: 0 }); }
function logMsg(msg) {
  const el = document.getElementById("terminalLog");
  const t = new Date().toLocaleTimeString("es-ES", { hour12: false });
  el.innerHTML = `<div>[${t}] ${msg}</div>` + el.innerHTML;
}

function renderHeatmap() {
  const base = Number(STATE.price) || 94318;
  const levels = [
    { label: `Shorts +${fmtUsd(base + 320)}`, pct: 84, color: "#f43f5e" },
    { label: `Shorts +${fmtUsd(base + 160)}`, pct: 62, color: "#fb7185" },
    { label: `Liquidez ${fmtUsd(base)}`,     pct: 45, color: "#38bdf8" },
    { label: `Longs  -${fmtUsd(base - 160)}`, pct: 74, color: "#10b981" },
    { label: `Longs  -${fmtUsd(base - 320)}`, pct: 91, color: "#34d399" },
  ];
  document.getElementById("heatmapList").innerHTML = levels.map(l => `
    <div class="hm-bar">
      <div class="hm-meta"><span>${l.label}</span><span>${l.pct}%</span></div>
      <div class="hm-track"><div class="hm-fill" style="width:${l.pct}%;background:${l.color};"></div></div>
    </div>
  `).join("");
}

function renderWhalesAndHistory() {
  document.getElementById("whaleList").innerHTML = WHALES.slice(0, 3).map(w => `
    <div class="whale-item">
      <strong class="${w.side === "COMPRA" ? "up" : "down"}">${w.side}</strong>
      <span>${w.size}</span>
      <span style="color:#7dd3fc;">@${w.zone}</span>
    </div>
  `).join("");

  document.getElementById("historyGrid").innerHTML = HISTORY.map(h => `
    <div class="hist-box">
      <div style="color:#7da0c4;">${h.round}</div>
      <div class="${h.dir === "SUBE" ? "up" : "down"}" style="font-weight:800;">${h.dir}</div>
      <div style="color:${h.ok ? "#6ee7b7" : "#fda4af"};">${h.ok ? "ACIERTO" : "FALLO"}</div>
    </div>
  `).join("");
}

function render() {
  const isUp = STATE.signal === "SUBE";
  const mainEl = document.getElementById("mainDir");
  mainEl.textContent = isUp ? "▲ SUBE" : "▼ BAJA";
  mainEl.className = "sig-dir " + (isUp ? "up" : "down");
  document.getElementById("mainProb").textContent = STATE.prob + "%";
  document.getElementById("preDir").textContent = STATE.pre_signal === "SUBE" ? "▲ SUBE" : "▼ BAJA";
  document.getElementById("preProb").textContent = STATE.pre_prob + "%";
  document.getElementById("preBar").style.width = STATE.pre_prob + "%";

  document.getElementById("tickerVal").textContent = STATE.ticker;
  document.getElementById("strikeVal").textContent = fmtUsd(STATE.strike);
  document.getElementById("priceVal").textContent = fmtUsd(STATE.price);
  const diff = STATE.price - STATE.strike;
  const inMoney = diff >= 0;
  const distEl = document.getElementById("distVal");
  distEl.textContent = `${diff >= 0 ? "+" : ""}${fmtUsd(diff)}`;
  distEl.className = inMoney ? "up" : "down";
  const ks = document.getElementById("kalshiStatus");
  ks.textContent = inMoney ? "GANANDO (SÍ)" : "PERDIENDO (NO)";
  ks.className = inMoney ? "up" : "down";

  document.getElementById("revPct").textContent = STATE.reversion_pct + "%";
  document.getElementById("revBar").style.width = STATE.reversion_pct + "%";
  const revCard = document.getElementById("revCard");
  const revStatus = document.getElementById("revStatus");
  if (STATE.reversion_pct >= 70) {
    revCard.classList.add("rev-glow");
    revStatus.textContent = "REVERSIÓN ALTA";
    document.getElementById("regimeVal").textContent = "AGOTAMIENTO";
  } else {
    revCard.classList.remove("rev-glow");
    revStatus.textContent = "ESTABLE";
    document.getElementById("regimeVal").textContent = "TENDENCIA";
  }
  document.getElementById("cvdVal").textContent = (STATE.cvd_imbalance >= 0 ? "+" : "") + STATE.cvd_imbalance + "% Compras";
  document.getElementById("whaleVal").textContent = "$" + (STATE.whale_usd / 1e6).toFixed(2) + "M";
  renderHeatmap();
  renderWhalesAndHistory();
}

function drawNeuralCore() {
  const c = document.getElementById("coreCanvas");
  const ctx = c.getContext("2d");
  ctx.clearRect(0, 0, c.width, c.height);
  const cx = c.width / 2, cy = c.height / 2, r = 74;
  const color = STATE.reversion_pct >= 70 ? "#c084fc" : (STATE.signal === "SUBE" ? "#38bdf8" : "#f43f5e");
  angle += 0.02;

  ctx.strokeStyle = "rgba(56,189,248,0.22)";
  ctx.beginPath(); ctx.arc(cx, cy, r + 14, 0, Math.PI * 2); ctx.stroke();

  const pts = [];
  for (let i = 0; i < 42; i++) {
    const phi = Math.acos(1 - 2 * (i + 0.5) / 42);
    const theta = Math.PI * (1 + Math.sqrt(5)) * i + angle;
    const x = cx + r * Math.sin(phi) * Math.cos(theta);
    const y = cy + r * Math.cos(phi) * 0.85;
    pts.push({ x, y });
  }
  ctx.strokeStyle = color;
  ctx.globalAlpha = 0.25;
  for (let i = 0; i < pts.length; i += 3) {
    const j = (i + 7) % pts.length;
    ctx.beginPath(); ctx.moveTo(pts[i].x, pts[i].y); ctx.lineTo(pts[j].x, pts[j].y); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  ctx.fillStyle = color;
  pts.forEach(p => { ctx.beginPath(); ctx.arc(p.x, p.y, 2.3, 0, Math.PI * 2); ctx.fill(); });
  requestAnimationFrame(drawNeuralCore);
}

function drawFallbackCandles() {
  const c = document.getElementById("fallbackCanvas");
  c.style.display = "block";
  const ctx = c.getContext("2d");
  ctx.clearRect(0, 0, c.width, c.height);
  let p = STATE.strike - 40;
  const w = c.width / 36;
  for (let i = 0; i < 36; i++) {
    const o = p;
    const delta = (Math.sin(i * 0.7) * 35) + (i > 28 && STATE.signal === "SUBE" ? 18 : -8);
    const cl = o + delta;
    const hi = Math.max(o, cl) + 14;
    const lo = Math.min(o, cl) - 14;
    const mapY = v => 295 - ((v - (STATE.strike - 160)) / 320) * 245;
    const bull = cl >= o;
    ctx.strokeStyle = bull ? "#10b981" : "#f43f5e";
    ctx.fillStyle = bull ? "#10b981" : "#f43f5e";
    ctx.beginPath(); ctx.moveTo(i * w + w/2, mapY(hi)); ctx.lineTo(i * w + w/2, mapY(lo)); ctx.stroke();
    ctx.fillRect(i * w + 4, Math.min(mapY(o), mapY(cl)), w - 8, Math.max(3, Math.abs(mapY(cl) - mapY(o))));
    p = cl;
  }
  const strikeY = 295 - ((STATE.strike - (STATE.strike - 160)) / 320) * 245;
  ctx.setLineDash([6, 6]);
  ctx.strokeStyle = "#38bdf8";
  ctx.beginPath(); ctx.moveTo(0, strikeY); ctx.lineTo(c.width, strikeY); ctx.stroke();
  ctx.setLineDash([]);
}

function mountTradingView() {
  tvLoaded = false;
  const container = document.getElementById("tvContainer");
  const status = document.getElementById("tvStatus");
  status.textContent = `Cargando TradingView (${STATE.tv_interval}m)...`;
  drawFallbackCandles();

  const oldIframe = container.querySelector("iframe");
  if (oldIframe) oldIframe.remove();

  const iframe = document.createElement("iframe");
  iframe.style.cssText = "position:relative;z-index:2;width:100%;height:100%;border:0;background:transparent;";
  const widgetCfg = encodeURIComponent(JSON.stringify({
    autosize: true, symbol: STATE.tv_symbol, interval: STATE.tv_interval,
    timezone: "America/New_York", theme: "dark", style: "1", locale: "es",
    hide_side_toolbar: true, allow_symbol_change: false, support_host: "https://www.tradingview.com"
  }));
  iframe.src = `https://s.tradingview.com/widgetembed/?frameElementId=tv_15m&symbol=${encodeURIComponent(STATE.tv_symbol)}&interval=${STATE.tv_interval}&hidesidetoolbar=1&symboledit=0&saveimage=0&toolbarbg=f1f3f6&theme=dark&style=1&timezone=America%2FNew_York&locale=es#${widgetCfg}`;
  iframe.onload = () => {
    tvLoaded = true;
    status.textContent = `TradingView activo (${STATE.tv_interval}m)`;
    document.getElementById("fallbackCanvas").style.display = "none";
  };
  iframe.onerror = () => { status.textContent = "Respaldo activo (iframe bloqueado)"; };
  container.appendChild(iframe);

  setTimeout(() => { if (!tvLoaded) status.textContent = "Respaldo de velas activo"; }, 3500);
}

function setTf(interval, label) { STATE.tv_interval = interval; logMsg(`Temporalidad: ${label}`); mountTradingView(); }
function flipSignal() {
  STATE.signal = STATE.signal === "SUBE" ? "BAJA" : "SUBE";
  STATE.price += STATE.signal === "SUBE" ? 95 : -130;
  logMsg(`Señal actualizada a ${STATE.signal} (${STATE.prob}%)`);
  render(); drawFallbackCandles();
}
function simReversion() {
  STATE.reversion_pct = STATE.reversion_pct >= 70 ? 24 : 78;
  logMsg(`Alerta de reversión: ${STATE.reversion_pct}%`);
  render();
}
function simWhale() {
  const side = STATE.signal === "SUBE" ? "COMPRA" : "VENTA";
  const amt = (1.2 + Math.random() * 1.8).toFixed(2) + "M";
  WHALES.unshift({ side, size: "$" + amt, zone: Number(STATE.price).toFixed(0) });
  STATE.whale_usd += 850000;
  logMsg(`Barrido de ballena ${side} por $${amt}`);
  render();
}
function retryTv() { logMsg("Reintentando TradingView..."); mountTradingView(); }

window.addEventListener("jc-signal-update", (ev) => {
  if (ev && ev.detail) {
    STATE = Object.assign({}, STATE, ev.detail);
    render(); drawFallbackCandles();
  }
});

setInterval(() => {
  secs = secs > 0 ? secs - 1 : 900;
  const m = String(Math.floor(secs / 60)).padStart(2, "0");
  const s = String(secs % 60).padStart(2, "0");
  document.getElementById("timerBadge").textContent = `CIERRE: ${m}:${s}`;
}, 1000);

render();
drawNeuralCore();
mountTradingView();
logMsg("HUD autocontenido inicializado en modo solo señal.");
</script>
</body>
</html>
"""

html_code = HUD_HTML.replace("__PAYLOAD_JSON__", json.dumps(signal_payload, ensure_ascii=False))
components.html(html_code, height=1120, scrolling=True)

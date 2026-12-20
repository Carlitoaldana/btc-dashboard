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
      .stApp { background: #040711; color: #e6f1ff; }
      .block-container { padding-top: 0.4rem; padding-bottom: 0.4rem; max-width: 100%; }
      header[data-testid="stHeader"], #MainMenu, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Modo solo señal (sin ejecución automática)
SIGNAL_PAYLOAD = {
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
    --bg:#040711; --panel:rgba(7,15,34,.92); --border:rgba(56,189,248,.32);
    --cyan:#38bdf8; --blue:#2563eb; --up:#10b981; --down:#f43f5e; --rev:#a855f7;
    --text:#e6f1ff; --muted:#7da0c4;
  }
  *{box-sizing:border-box;margin:0;padding:0;font-family:Inter,system-ui,sans-serif;}
  body{background:var(--bg);color:var(--text);padding:10px;}
  .hud{
    background:
      radial-gradient(circle at 50% 0%,rgba(37,99,235,.22),transparent 55%),
      linear-gradient(rgba(56,189,248,.03) 1px,transparent 1px),
      linear-gradient(90deg,rgba(56,189,248,.03) 1px,transparent 1px),
      var(--panel);
    background-size:100% 100%,28px 28px,28px 28px,100% 100%;
    border:1px solid var(--border);border-radius:16px;padding:14px;
    box-shadow:0 0 36px rgba(37,99,235,.16);
  }
  .top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;border-bottom:1px solid rgba(56,189,248,.18);padding-bottom:10px;margin-bottom:12px;}
  .brand{font-weight:800;letter-spacing:.08em;color:var(--cyan);font-size:15px;}
  .badge{font-size:11px;padding:4px 10px;border-radius:999px;border:1px solid rgba(56,189,248,.4);background:rgba(37,99,235,.18);color:#bae6fd;}
  .grid{display:grid;grid-template-columns:repeat(12,1fr);gap:12px;}
  .card{background:rgba(5,11,26,.92);border:1px solid rgba(56,189,248,.22);border-radius:14px;padding:12px;}
  .c3{grid-column:span 3;} .c4{grid-column:span 4;} .c6{grid-column:span 6;} .c8{grid-column:span 8;} .c12{grid-column:span 12;}
  @media(max-width:960px){.c3,.c4,.c6,.c8{grid-column:span 12;}}
  .lbl{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;}
  .dir{font-size:28px;font-weight:900;}
  .up{color:var(--up);} .down{color:var(--down);}
  .rev-glow{border-color:rgba(168,85,247,.8)!important;box-shadow:0 0 26px rgba(168,85,247,.28);}
  .row{display:flex;justify-content:space-between;font-size:13px;margin-top:6px;}
  .meter{height:8px;border-radius:999px;background:rgba(148,163,184,.16);overflow:hidden;margin-top:8px;}
  .meter>div{height:100%;background:linear-gradient(90deg,var(--blue),var(--cyan));transition:width .25s ease;}
  .tv{position:relative;height:340px;border-radius:12px;overflow:hidden;background:#050914;}
  .note{position:absolute;top:8px;left:8px;z-index:5;font-size:11px;padding:4px 8px;border-radius:8px;background:rgba(4,7,17,.88);border:1px solid rgba(56,189,248,.35);color:var(--cyan);}
  .btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;}
  button{background:rgba(37,99,235,.22);color:var(--text);border:1px solid rgba(56,189,248,.4);border-radius:10px;padding:7px 11px;font-size:12px;font-weight:600;cursor:pointer;}
  button:hover{background:rgba(56,189,248,.25);}
  .hm-bar{margin:6px 0;}
  .hm-meta{display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin-bottom:2px;}
  .hm-track{height:7px;border-radius:999px;background:rgba(148,163,184,.14);overflow:hidden;}
  .hm-fill{height:100%;}
  .whale-item{display:flex;justify-content:space-between;align-items:center;font-size:12px;padding:6px 8px;border-radius:8px;background:rgba(15,23,42,.75);border:1px solid rgba(56,189,248,.14);margin-top:6px;}
  .hist-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:10px;}
  .hist-box{padding:8px;border-radius:10px;border:1px solid rgba(56,189,248,.18);background:rgba(4,7,17,.75);text-align:center;font-size:12px;}
  .log{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#bae6fd;max-height:125px;overflow-y:auto;}
</style>
</head>
<body>
<div class="hud">
  <div class="top">
    <div class="brand">⚡ JC ALPHA EDGE // BTC 15M · SOLO SEÑAL</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <span class="badge">EN VIVO · 15M</span>
      <span class="badge" id="timer">CIERRE: 12:15</span>
    </div>
  </div>
  <div class="grid">
    <div class="card c3">
      <div class="lbl">Pre-señal independiente</div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span class="dir up" id="preDir">▲ SUBE</span><strong id="preProb">64%</strong>
      </div>
      <div class="meter"><div id="preBar" style="width:64%;"></div></div>
      <div class="row"><span>Radar</span><strong style="color:#7dd3fc;">ACTIVO</strong></div>
    </div>
    <div class="card c3">
      <div class="lbl">Señal oficial · 15m</div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span class="dir up" id="mainDir">▲ SUBE</span><strong id="mainProb">81%</strong>
      </div>
      <div class="row"><span>Precio</span><strong id="price">$94,318</strong></div>
      <div class="row"><span>CVD</span><strong id="cvd">+62% Compras</strong></div>
    </div>
    <div class="card c3" id="revCard">
      <div class="lbl">Alerta de reversión IA</div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span class="dir" style="color:#c084fc;" id="rev">24%</span><span class="badge" id="revTag">ESTABLE</span>
      </div>
      <div class="meter"><div id="revBar" style="width:24%;background:linear-gradient(90deg,#38bdf8,#a855f7);"></div></div>
      <div class="row"><span>Ballenas 15m</span><strong id="whale">$1.45M</strong></div>
    </div>
    <div class="card c3">
      <div class="lbl">Objetivo Kalshi (<span id="ticker">KXBTC15M</span>)</div>
      <div class="row"><span>Strike</span><strong id="strike">$94,250</strong></div>
      <div class="row"><span>Distancia</span><strong class="up" id="dist">+$68</strong></div>
      <div class="row"><span>Estado</span><strong class="up" id="kStatus">GANANDO (SÍ)</strong></div>
    </div>
    <div class="card c4">
      <div class="lbl">Núcleo Neural IA 3D</div>
      <canvas id="core" width="360" height="240" style="width:100%;height:240px;border-radius:10px;background:#040814;"></canvas>
      <div class="row"><span>Régimen</span><strong id="regime">TENDENCIA</strong></div>
      <div class="row"><span>Confluencia</span><strong>4/4 CAPAS</strong></div>
    </div>
    <div class="card c8">
      <div class="lbl">TradingView + Respaldo de velas</div>
      <div class="tv" id="tvBox">
        <div class="note" id="tvNote">Cargando TradingView...</div>
        <canvas id="candles" width="900" height="340" style="width:100%;height:100%;display:none;"></canvas>
      </div>
      <div class="btns">
        <button onclick="setTf('1')">1m</button>
        <button onclick="setTf('5')">5m</button>
        <button onclick="setTf('15')">15m</button>
        <button onclick="flip()">Alternar SUBE/BAJA</button>
        <button onclick="rev()">Reversión 78%</button>
        <button onclick="simWhale()">Barrido Ballena</button>
        <button onclick="mountTv()">Reintentar TradingView</button>
      </div>
    </div>
    <div class="card c6">
      <div class="lbl">Mapa de liquidaciones (Heatmap)</div>
      <div id="heatmap"></div>
    </div>
    <div class="card c6">
      <div class="lbl">Detector de ballenas & últimas 4 rondas</div>
      <div id="whales"></div>
      <div class="hist-grid" id="history"></div>
    </div>
    <div class="card c12">
      <div class="lbl">Terminal de señales</div>
      <div class="log" id="log"></div>
    </div>
  </div>
</div>
<script>
let S = __PAYLOAD_JSON__;
let secs = 735, ang = 0, tvOk = false;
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
const fmt = n => "$" + Number(n).toLocaleString("en-US",{maximumFractionDigits:0});
const addLog = m => { const el=document.getElementById("log"); el.innerHTML=`<div>[${new Date().toLocaleTimeString("es-ES",{hour12:false})}] ${m}</div>`+el.innerHTML; };

function renderHeatmap(){
  const base = Number(S.price) || 94318;
  const levels = [
    { label: `Shorts ${fmt(base+320)}`, pct: 84, color: "#f43f5e" },
    { label: `Shorts ${fmt(base+160)}`, pct: 62, color: "#fb7185" },
    { label: `Liquidez ${fmt(base)}`,   pct: 45, color: "#38bdf8" },
    { label: `Longs ${fmt(base-160)}`,  pct: 74, color: "#10b981" },
    { label: `Longs ${fmt(base-320)}`,  pct: 91, color: "#34d399" },
  ];
  document.getElementById("heatmap").innerHTML = levels.map(l => `
    <div class="hm-bar">
      <div class="hm-meta"><span>${l.label}</span><span>${l.pct}%</span></div>
      <div class="hm-track"><div class="hm-fill" style="width:${l.pct}%;background:${l.color};"></div></div>
    </div>
  `).join("");
}

function renderWhalesAndHistory(){
  document.getElementById("whales").innerHTML = WHALES.slice(0,3).map(w => `
    <div class="whale-item">
      <strong class="${w.side==="COMPRA"?"up":"down"}">${w.side}</strong>
      <span>${w.size}</span>
      <span style="color:#7dd3fc;">@${w.zone}</span>
    </div>
  `).join("");
  document.getElementById("history").innerHTML = HISTORY.map(h => `
    <div class="hist-box">
      <div style="color:#7da0c4;">${h.round}</div>
      <div class="${h.dir==="SUBE"?"up":"down"}" style="font-weight:800;">${h.dir}</div>
      <div style="color:${h.ok?"#6ee7b7":"#fda4af"};">${h.ok?"ACIERTO":"FALLO"}</div>
    </div>
  `).join("");
}

function render(){
  const up = S.signal === "SUBE";
  const md = document.getElementById("mainDir");
  md.textContent = up ? "▲ SUBE" : "▼ BAJA";
  md.className = "dir " + (up ? "up" : "down");
  document.getElementById("mainProb").textContent = S.prob + "%";
  document.getElementById("preDir").textContent = S.pre_signal === "SUBE" ? "▲ SUBE" : "▼ BAJA";
  document.getElementById("preProb").textContent = S.pre_prob + "%";
  document.getElementById("preBar").style.width = S.pre_prob + "%";
  document.getElementById("ticker").textContent = S.ticker;
  document.getElementById("strike").textContent = fmt(S.strike);
  document.getElementById("price").textContent = fmt(S.price);
  const diff = S.price - S.strike;
  const win = diff >= 0;
  const dist = document.getElementById("dist");
  dist.textContent = `${diff>=0?"+":""}${fmt(diff)}`;
  dist.className = win ? "up" : "down";
  const ks = document.getElementById("kStatus");
  ks.textContent = win ? "GANANDO (SÍ)" : "PERDIENDO (NO)";
  ks.className = win ? "up" : "down";
  document.getElementById("rev").textContent = S.reversion_pct + "%";
  document.getElementById("revBar").style.width = S.reversion_pct + "%";
  const rc = document.getElementById("revCard");
  if (S.reversion_pct >= 70) {
    rc.classList.add("rev-glow");
    document.getElementById("revTag").textContent = "REVERSIÓN ALTA";
    document.getElementById("regime").textContent = "AGOTAMIENTO";
  } else {
    rc.classList.remove("rev-glow");
    document.getElementById("revTag").textContent = "ESTABLE";
    document.getElementById("regime").textContent = "TENDENCIA";
  }
  document.getElementById("cvd").textContent = `${S.cvd_imbalance>=0?"+":""}${S.cvd_imbalance}% Compras`;
  document.getElementById("whale").textContent = `$${(S.whale_usd/1e6).toFixed(2)}M`;
  renderHeatmap();
  renderWhalesAndHistory();
}

function drawCandles(){
  const c=document.getElementById("candles"); c.style.display="block";
  const ctx=c.getContext("2d"); ctx.clearRect(0,0,c.width,c.height);
  let p=S.strike-35; const w=c.width/36;
  for(let i=0;i<36;i++){
    const o=p, cl=o+(Math.sin(i*.65)*32)+(S.signal==="SUBE"?6:-6);
    const y=v=>295-((v-(S.strike-160))/320)*240;
    const bull=cl>=o; ctx.fillStyle=ctx.strokeStyle=bull?"#10b981":"#f43f5e";
    ctx.beginPath(); ctx.moveTo(i*w+w/2,y(Math.max(o,cl)+12)); ctx.lineTo(i*w+w/2,y(Math.min(o,cl)-12)); ctx.stroke();
    ctx.fillRect(i*w+4,Math.min(y(o),y(cl)),w-8,Math.max(3,Math.abs(y(cl)-y(o))));
    p=cl;
  }
}

function drawCore(){
  const c=document.getElementById("core"), ctx=c.getContext("2d");
  ctx.clearRect(0,0,c.width,c.height);
  const cx=c.width/2, cy=c.height/2, r=70; ang+=.02;
  const col=S.reversion_pct>=70?"#c084fc":"#38bdf8";
  ctx.strokeStyle=col; ctx.fillStyle=col;
  ctx.beginPath(); ctx.arc(cx,cy,r+12,0,Math.PI*2); ctx.stroke();
  for(let i=0;i<36;i++){
    const phi=Math.acos(1-2*(i+.5)/36), th=Math.PI*(1+Math.sqrt(5))*i+ang;
    ctx.beginPath(); ctx.arc(cx+r*Math.sin(phi)*Math.cos(th),cy+r*Math.cos(phi)*.85,2.2,0,Math.PI*2); ctx.fill();
  }
  requestAnimationFrame(drawCore);
}

function mountTv(){
  tvOk=false; drawCandles();
  const box=document.getElementById("tvBox"), note=document.getElementById("tvNote");
  note.textContent=`Cargando TradingView (${S.tv_interval}m)...`;
  const old=box.querySelector("iframe"); if(old) old.remove();
  const f=document.createElement("iframe");
  f.style.cssText="position:relative;z-index:2;width:100%;height:100%;border:0;";
  f.src=`https://s.tradingview.com/widgetembed/?frameElementId=tv_hud&symbol=${encodeURIComponent(S.tv_symbol)}&interval=${S.tv_interval}&hidesidetoolbar=1&theme=dark&style=1&locale=es`;
  f.onload=()=>{ tvOk=true; note.textContent=`TradingView activo (${S.tv_interval}m)`; document.getElementById("candles").style.display="none"; };
  box.appendChild(f);
  setTimeout(()=>{ if(!tvOk) note.textContent="Respaldo de velas activo"; },3500);
}

function setTf(tf){ S.tv_interval=tf; addLog(`Temporalidad: ${tf}m`); mountTv(); }
function flip(){ S.signal=S.signal==="SUBE"?"BAJA":"SUBE"; S.price+=S.signal==="SUBE"?110:-140; addLog(`Señal: ${S.signal}`); render(); drawCandles(); }
function rev(){ S.reversion_pct=S.reversion_pct>=70?24:78; addLog(`Reversión: ${S.reversion_pct}%`); render(); }
function simWhale(){
  const side=S.signal==="SUBE"?"COMPRA":"VENTA";
  const amt=(1.2+Math.random()*1.6).toFixed(2)+"M";
  WHALES.unshift({side,size:"$"+amt,zone:Number(S.price).toFixed(0)});
  S.whale_usd+=850000;
  addLog(`Ballena ${side} $${amt}`);
  render();
}

window.addEventListener("jc-signal-update",e=>{ if(e.detail){ S={...S,...e.detail}; render(); drawCandles(); }});
setInterval(()=>{ secs=secs>0?secs-1:900; document.getElementById("timer").textContent=`CIERRE: ${String(secs/60|0).padStart(2,"0")}:${String(secs%60).padStart(2,"0")}`; },1000);
render(); drawCore(); mountTv(); addLog("HUD completo listo en modo solo señal.");
</script>
</body>
</html>
"""

html_code = HUD_HTML.replace("__PAYLOAD_JSON__", json.dumps(SIGNAL_PAYLOAD, ensure_ascii=False))
components.html(html_code, height=1120, scrolling=True)

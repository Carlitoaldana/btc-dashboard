# Panel informativo de niveles fijos. No altera candidaturas, confirma ni opera por este panel.
import streamlit as st
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import sqlite3
import json
import threading
import time
import copy
import random
from email.utils import parsedate_to_datetime

# =========================================================
# MACALY + ALPHA BOT v4.6.1 • MOBILE PRO UI
# BTC 15 MIN • SAME v4.6.1 SIGNAL ENGINE
# =========================================================

st.set_page_config(
    page_title="BTC Signal v4.6.1",
    page_icon="⚡",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# =========================================================
# CONFIGURACIÓN ORIGINAL
# =========================================================

NEW_ROUND_WAIT = 8
NEW_ENTRY_LOCK = 75

# Dos lecturas coherentes, separadas por al menos 2 s (mínimo 2 s).
SIGNAL_CONFIRM_READINGS = 2
SIGNAL_CONFIRM_INTERVAL = 2.0
# Caducidad operativa: una pausa >10s reinicia las lecturas pendientes.
SIGNAL_CONFIRM_MAX_GAP = 10.0
LIVE_PRICE_MAX_AGE = 30.0
_PRICE_OBSERVATIONS = threading.local()

def _valid_live_observation(price, observed_at, source):
    value = float(price)
    stamp = pd.to_datetime(observed_at, utc=True, errors="coerce")
    if not np.isfinite(value) or value <= 0 or pd.isna(stamp):
        raise ValueError("Precio o fecha de origen inválidos.")
    age = (pd.Timestamp.now(tz="UTC") - stamp).total_seconds()
    if age < -5 or age > LIVE_PRICE_MAX_AGE:
        raise ValueError("Precio de origen atrasado o fechado en el futuro.")
    observations = getattr(_PRICE_OBSERVATIONS, "values", {})
    observations[source] = stamp.timestamp()
    _PRICE_OBSERVATIONS.values = observations
    return value


UP_THRESHOLD = 4.0
DOWN_THRESHOLD = -4.0

FLIP_UP_THRESHOLD = 4.75
FLIP_DOWN_THRESHOLD = -4.75
FLIP_CONFIRMATIONS = 2

# =========================================================
# DISEÑO MOBILE — BASADO EN LA REFERENCIA APROBADA
# =========================================================

st.markdown(
    """
<style>
#MainMenu, footer, header {visibility:hidden;}
[data-testid="stToolbar"] {display:none;}
[data-testid="stDecoration"] {display:none;}
[data-testid="stStatusWidget"] {display:none;}

html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

.stApp {
    background:
      radial-gradient(circle at 50% -12%, rgba(31,65,104,.24), transparent 30%),
      #070b11;
    color:#f4f7fb;
}

.block-container {
    max-width:410px !important;
    padding:8px 10px 24px !important;
}

div[data-testid="stVerticalBlock"] {gap:.55rem;}

.topbar {
    position:relative;
    min-height:45px;
    padding:3px 2px 4px;
    text-align:center;
}
.brand {
    color:#f8fafc;
    font-size:13px;
    line-height:1.05;
    font-weight:950;
    letter-spacing:.15px;
}
.version {
    color:#647184;
    font-size:7px;
    font-weight:800;
    margin-top:2px;
}
.live {
    position:absolute;
    right:3px;
    top:27px;
    display:flex;
    align-items:center;
    gap:5px;
    color:#91a0b3;
    font-size:7.5px;
    font-weight:800;
}
.live-dot {
    width:7px;
    height:7px;
    border-radius:50%;
    background:#00dfb5;
    box-shadow:0 0 10px rgba(46,230,123,.8);
}

.hero {
    text-align:center;
    padding:0 4px 8px;
}
.hero-signal {
    font-size:58px;
    line-height:.96;
    font-weight:1000;
    letter-spacing:-3px;
    text-shadow:0 0 28px var(--glow);
}
.hero-wait {
    font-size:31px;
    line-height:1.03;
    font-weight:1000;
    letter-spacing:-1.2px;
    color:#51bff3;
    text-shadow:0 0 22px rgba(56,189,248,.20);
}
.confidence {
    display:inline-block;
    margin-top:10px;
    padding:5px 12px;
    border-radius:7px;
    font-size:10px;
    font-weight:1000;
    letter-spacing:.4px;
    border:1px solid var(--accent);
    color:var(--accent);
    background:var(--soft);
}

.two {
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:8px;
    margin-top:7px;
}
.mini {
    min-height:61px;
    background:linear-gradient(180deg,#101722,#0c121b);
    border:1px solid #1b2735;
    border-radius:10px;
    padding:8px 9px;
}
.mini-label {
    color:#69778a;
    font-size:8px;
    font-weight:900;
    letter-spacing:.8px;
    text-transform:uppercase;
    margin-bottom:5px;
}
.mini-value {
    color:#f4f7fb;
    font-size:18px;
    font-weight:950;
    letter-spacing:-.4px;
}
.mini-sub {
    color:#7e8b9e;
    font-size:9px;
    font-weight:800;
    margin-top:3px;
}
.green {color:#00dfb5;}
.red {color:#ff5363;}
.blue {color:#54c6f5;}
.amber {color:#f7bd4d;}

.section {
    background:linear-gradient(180deg,#0f1620,#0b1119);
    border:1px solid #1b2735;
    border-radius:11px;
    padding:11px;
    margin-top:8px;
}
.section-title {
    color:#8b98aa;
    font-size:9px;
    font-weight:1000;
    letter-spacing:.8px;
    text-transform:uppercase;
    margin-bottom:8px;
}
.prob-row {
    display:flex;
    align-items:center;
    gap:7px;
}
.prob-up, .prob-down {
    height:12px;
    border-radius:4px;
    min-width:2px;
}
.prob-up {
    background:linear-gradient(90deg,#1bcf6a,#53ef8d);
    box-shadow:0 0 10px rgba(46,230,123,.18);
}
.prob-down {
    background:linear-gradient(90deg,#ff3d50,#ff6876);
    box-shadow:0 0 10px rgba(255,76,91,.18);
}
.prob-labels {
    display:flex;
    justify-content:space-between;
    margin-top:7px;
    font-size:10px;
    font-weight:900;
}

.close-reader {
    border-radius:11px;
    padding:12px;
    margin-top:8px;
    border:1px solid var(--reader-border);
    background:var(--reader-bg);
    box-shadow:inset 0 0 25px rgba(0,0,0,.10);
}
.reader-top {
    display:flex;
    justify-content:space-between;
    align-items:center;
    color:#e9eef5;
    font-size:9px;
    font-weight:1000;
    letter-spacing:.7px;
}
.reader-active {
    padding:3px 7px;
    border-radius:8px;
    color:#57ee91;
    border:1px solid rgba(69,231,129,.55);
    background:rgba(28,153,78,.15);
    font-size:8px;
}
.reader-main {
    display:grid;
    grid-template-columns:1fr 70px;
    align-items:center;
    gap:8px;
    margin-top:12px;
}
.reader-text {
    color:#f6f8fb;
    font-size:15px;
    line-height:1.15;
    font-weight:1000;
}
.reader-note {
    color:#8390a2;
    font-size:8px;
    line-height:1.35;
    margin-top:6px;
}
.ring {
    --p:50;
    --ring:#00dfb5;
    width:66px;
    height:66px;
    border-radius:50%;
    display:grid;
    place-items:center;
    background:conic-gradient(var(--ring) calc(var(--p)*1%), #27313e 0);
    position:relative;
}
.ring:after {
    content:"";
    position:absolute;
    width:51px;
    height:51px;
    border-radius:50%;
    background:#0b1119;
}
.ring span {
    position:relative;
    z-index:1;
    color:#f7fafc;
    font-size:15px;
    font-weight:1000;
}

.tech-grid {
    display:grid;
    grid-template-columns:repeat(5,1fr);
    gap:3px;
    text-align:center;
}
.tech-label {
    color:#637084;
    font-size:6.5px;
    font-weight:900;
    letter-spacing:.25px;
    text-transform:uppercase;
}
.tech-value {
    color:#eef3f9;
    font-size:10px;
    font-weight:1000;
    margin-top:5px;
    overflow:hidden;
    white-space:nowrap;
}

.ticker {
    text-align:center;
    color:#4f5c6f;
    font-size:7.5px;
    font-weight:800;
    margin-top:8px;
    overflow:hidden;
    text-overflow:ellipsis;
    white-space:nowrap;
}

.footer-nav {
    display:grid;
    grid-template-columns:repeat(4,1fr);
    text-align:center;
    padding:10px 2px 1px;
    margin-top:7px;
    border-top:1px solid #182331;
}
.nav-item {
    color:#5f6c7e;
    font-size:8px;
    font-weight:800;
}
.nav-active {color:var(--accent);}

.alert {
    border-radius:10px;
    padding:10px;
    margin-top:8px;
    text-align:center;
    color:#ffd260;
    background:rgba(116,78,7,.18);
    border:1px solid rgba(247,189,77,.42);
    font-size:10px;
    font-weight:900;
}

/* ===== REFERENCE UI OVERRIDES ===== */
.block-container{
    max-width:390px !important;
    padding:5px 9px 20px !important;
}
.topbar{
    min-height:39px !important;
    padding:2px 1px 3px !important;
}
.brand{font-size:12px !important;}
.version{font-size:6.5px !important;color:#536174 !important;}
.live{top:23px !important;font-size:6.8px !important;}

.hero{padding:0 2px 5px !important;}
.hero-signal{
    font-size:55px !important;
    line-height:.90 !important;
    letter-spacing:-4px !important;
}
.confidence{
    margin-top:8px !important;
    padding:4px 9px !important;
    border-radius:6px !important;
    font-size:8px !important;
}

.two{
    gap:6px !important;
    margin-top:6px !important;
}
.mini{
    min-height:57px !important;
    padding:7px 8px !important;
    border-radius:8px !important;
    background:#0d141d !important;
    border-color:#172230 !important;
}
.mini-label{font-size:6.8px !important;margin-bottom:3px !important;}
.mini-value{font-size:15px !important;line-height:1.05 !important;}
.mini-sub{font-size:6.8px !important;margin-top:2px !important;}

.section{
    padding:8px !important;
    margin-top:6px !important;
    border-radius:8px !important;
    background:#0c131c !important;
    border-color:#172230 !important;
}
.section-title{
    font-size:7px !important;
    margin-bottom:6px !important;
}
.prob-row{gap:5px !important;}
.prob-up,.prob-down{height:15px !important;border-radius:3px !important;}
.prob-labels{margin-top:5px !important;font-size:7.5px !important;}

.close-reader{
    padding:9px !important;
    margin-top:6px !important;
    border-radius:8px !important;
}
.reader-top{font-size:7px !important;}
.reader-active{font-size:6px !important;padding:2px 5px !important;}
.reader-main{
    grid-template-columns:1fr 58px !important;
    margin-top:7px !important;
}
.reader-text{font-size:11px !important;line-height:1.08 !important;}
.reader-note{font-size:6.5px !important;margin-top:4px !important;}
.ring{width:54px !important;height:54px !important;}
.ring:after{width:42px !important;height:42px !important;}
.ring span{font-size:12px !important;}

.tech-grid{gap:0 !important;}
.tech-grid > div{
    padding:0 4px !important;
    border-right:1px solid #1c2734;
}
.tech-grid > div:last-child{border-right:none;}
.tech-label{font-size:5.8px !important;}
.tech-value{font-size:8.5px !important;margin-top:3px !important;}

.ref-features{
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:4px;
    padding:8px 2px 6px;
    margin-top:6px;
    border-top:1px solid #182331;
}
.ref-feature{
    display:grid;
    grid-template-columns:22px 1fr;
    gap:5px;
    align-items:center;
    color:#66758a;
    font-size:5.6px;
    line-height:1.22;
}
.ref-feature-icon{
    width:20px;height:20px;border-radius:50%;
    display:grid;place-items:center;
    border:1px solid #28dd79;
    color:#00dfb5;
    font-size:10px;font-weight:1000;
}
.ref-feature strong{
    display:block;color:#cfd7e1;
    font-size:5.8px;margin-bottom:1px;
}
.ref-footer{
    display:flex;
    justify-content:space-between;
    gap:8px;
    padding:5px 1px 1px;
    border-top:1px solid #131d29;
    color:#435064;
    font-size:5.2px;
    font-weight:800;
}
.footer-nav{
    padding:7px 2px 1px !important;
    margin-top:4px !important;
}
.nav-item{font-size:6.8px !important;}


/* FINAL REFERENCE MATCH */
.block-container{max-width:430px!important;padding:7px 10px 22px!important}
.topbar{min-height:48px!important;padding:4px 2px 5px!important;text-align:center!important}
.brand{font-size:15px!important}.version{font-size:8px!important}
.live{top:29px!important;right:4px!important;font-size:8px!important}
.hero{padding:2px 2px 7px!important}
.hero-signal{font-size:72px!important;line-height:.86!important;letter-spacing:-5px!important;text-shadow:0 0 12px currentColor,0 0 28px currentColor!important}
.confidence{font-size:10px!important;padding:5px 16px!important;border-radius:18px!important;margin-top:9px!important}
.two{gap:7px!important;margin-top:7px!important}
.mini{min-height:72px!important;padding:9px 10px!important;border-radius:9px!important}
.mini-label{font-size:8px!important}.mini-value{font-size:19px!important}.mini-sub{font-size:8px!important}
.section{padding:9px!important;margin-top:7px!important;border-radius:9px!important}
.section-title{font-size:8px!important;margin-bottom:6px!important}
.prob-up,.prob-down{height:20px!important}.prob-labels{font-size:9px!important}
.close-reader{padding:10px 11px!important;margin-top:7px!important;border-radius:10px!important}
.reader-top{font-size:9px!important}.reader-active{font-size:7px!important}
.reader-main{grid-template-columns:1fr 68px!important;margin-top:8px!important}
.reader-text{font-size:15px!important;line-height:1.08!important}.reader-note{font-size:7.5px!important}
.ring{width:64px!important;height:64px!important}.ring:after{width:50px!important;height:50px!important}.ring span{font-size:15px!important}
.tech-label{font-size:6.5px!important}.tech-value{font-size:10px!important}
.footer-nav{padding:9px 2px 7px!important}.nav-item{font-size:8px!important}
.ref-features{padding:9px 3px 7px!important}.ref-feature{font-size:6px!important}
.ref-feature strong{font-size:6.2px!important}.ref-footer{font-size:5.6px!important}
.ref-icon{font-size:23px;line-height:1;margin-right:8px;display:inline-block;vertical-align:middle}
.ref-btc{color:#ff9f0a}.ref-target{color:#a9c9f3}
.ref-bars{display:inline-flex;gap:2px;align-items:flex-end;height:19px;margin-right:8px;vertical-align:middle}
.ref-bars i{display:block;width:5px;background:var(--accent);border-radius:1px}
.ref-bars i:nth-child(1){height:7px}.ref-bars i:nth-child(2){height:12px}.ref-bars i:nth-child(3){height:18px}
.ref-clock{font-size:23px;color:#b9d5f5;margin-right:8px;vertical-align:middle}
.ref-timebar{height:5px;background:#16324a;border-radius:5px;margin-top:5px;overflow:hidden}
.ref-timebar b{display:block;height:100%;width:58%;background:var(--accent);border-radius:5px}
.tech-head{display:flex;justify-content:space-between;align-items:center}
.tech-chevron{font-size:13px;color:#b6c6da}


/* ===== REBUILT REFERENCE FRONTEND ===== */
.block-container{max-width:430px!important;padding:4px 9px 18px!important}
.refapp{font-family:Arial,sans-serif;color:#eaf2fb}
.rhead{height:54px;position:relative;text-align:center;padding-top:7px}
.rtitle{font-size:15px;font-weight:900}.rver{font-size:9px;color:#9badc3;margin-top:2px}
.gear{position:absolute;right:9px;top:7px;font-size:19px;color:#a9c9ec;text-decoration:none!important;cursor:pointer;z-index:50}
.rlive{position:absolute;right:8px;bottom:1px;font-size:9px;color:#b9c9db}
.rlive i{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--accent);margin-right:5px;box-shadow:0 0 12px var(--accent)}
.rhero{text-align:center;padding:4px 0 8px}
.rsignal{display:flex;align-items:center;justify-content:center;color:var(--accent);font-size:72px;font-weight:1000;line-height:.82;letter-spacing:-5px;text-shadow:0 0 12px var(--glow),0 0 25px var(--glow)}
.rarrow{font-size:79px;margin-right:5px;line-height:.7}.rhero.waiting .rsignal{font-size:39px;letter-spacing:-2px}.rhero.waiting .rarrow{display:none}
.rconf{display:inline-block;margin-top:11px;border:1.5px solid var(--accent);border-radius:18px;padding:5px 17px;color:#fff;font-size:10px;font-weight:900;box-shadow:0 0 10px var(--soft)}
.rgrid{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:2px}
.rcard{background:linear-gradient(180deg,#0d1823,#09131c);border:1px solid #203348;border-radius:8px}

/* Acabado visual ALPHA EDGE: franjas dentro de todos los cuadros */
.rcard, .rgrid > div, .finalcard, .analysisbox, .probbox,
.finalclose, .finalanalysis, .weakness-inline, .prebox,
.rnav, .techrow > div, .motionrow > div {
 background-image:
 repeating-linear-gradient(128deg,transparent 0px,transparent 18px,rgba(255,232,173,.12) 19px,rgba(255,232,173,.045) 31px,transparent 40px,transparent 78px),
 linear-gradient(145deg,#0c1c27,#07151e) !important;
 background-blend-mode:screen,normal;
}
.rcard {border-color:rgba(228,190,120,.78)!important;box-shadow:inset 0 1px 0 rgba(255,227,170,.18),0 0 8px rgba(215,166,79,.14);}
.keycard .targeticon,.keycard .clock{width:37px;height:40px;flex:none;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 1px 3px rgba(249,190,68,.58));}
.keycard .targeticon svg,.keycard .clock svg{width:37px;height:37px;display:block;}

.keycard{height:68px;padding:8px 9px;display:flex;align-items:center;gap:8px}
.bigicon{font-size:31px;font-weight:900;line-height:1}.btcicon{color:#ff9d00}.targeticon{color:#8acfc3}
.rlabel{font-size:8px;color:#b9c9dc;letter-spacing:.4px}.rvalue{font-size:19px;font-weight:900;line-height:1.05;margin-top:2px}.rdelta{font-size:9px;font-weight:900;margin-top:2px}
.green{color:#00dfb5!important}.red{color:#e64b4b!important}
.bars{display:flex;align-items:flex-end;gap:3px;width:31px;height:30px}.bars b{width:7px;background:var(--accent);border-radius:2px}.bars b:nth-child(1){height:11px}.bars b:nth-child(2){height:20px}.bars b:nth-child(3){height:28px}
.clock{font-size:30px;color:#8acfc3}.timecontent{flex:1}.timebar{height:6px;background:#16324a;border-radius:5px;margin-top:5px;overflow:hidden}.timebar b{display:block;height:100%;background:var(--accent);border-radius:5px}
.probs{margin-top:6px;padding:8px}.pbar{display:flex;gap:4px;margin-top:5px}.pup,.pdown{height:21px;display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:900;border-radius:4px}.pup{background:linear-gradient(90deg,#10d76d,#54ed91);color:#06331d}.pdown{background:linear-gradient(90deg,#ff3548,#ff6472);color:#3d0710}.pleg{display:flex;justify-content:space-between;font-size:10px;font-weight:900;margin-top:6px}
.reader{margin-top:6px;border:1.5px solid var(--rb);background:var(--rbg);border-radius:9px;padding:9px 10px}
.readerhead{display:flex;align-items:center;gap:7px;font-size:9px;color:var(--rr)}.readerhead .pulse{font-size:18px}.readerhead em{margin-left:auto;border:1px solid #24d873;border-radius:12px;padding:3px 8px;font-style:normal;font-size:8px;color:#00dfb5}
.readerbody{display:grid;grid-template-columns:1fr 65px;align-items:center;margin-top:7px}.readerbody strong{display:block;font-size:15px;line-height:1.12}.readerbody small{display:block;color:#aab8c9;font-size:7px;margin-top:5px}
.rring{width:62px;height:62px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(var(--rr) calc(var(--p)*1%),#263342 0);position:relative}.rring:after{content:"";position:absolute;width:48px;height:48px;background:#08121b;border-radius:50%}.rring span{z-index:1;font-size:15px;font-weight:900}
.tech{margin-top:6px;padding:7px 8px}.techhead{display:flex;justify-content:space-between;font-size:9px;color:#c2d0df;padding-bottom:6px}.techrow{display:grid;grid-template-columns:repeat(5,1fr);border-top:1px solid #172737}.techrow>div{text-align:center;padding:7px 2px 2px;border-right:1px solid #172737}.techrow>div:last-child{border:0}.techrow small,.techrow i{display:block;font-size:6px;color:#8d9db0;font-style:normal}.techrow b{display:block;font-size:10px;margin:4px 0}
.rnav{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid #203448;border-bottom:1px solid #203448;margin-top:7px;padding:7px 0}.rnav div{text-align:center;color:#9db0c5;font-size:8px}.rnav b{display:block;font-size:17px;margin-bottom:2px}.rnav .active{color:var(--accent)}
.features{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;padding:8px 1px}.features>div{display:flex;gap:5px;align-items:center}.features>div>b{width:25px;height:25px;border:1px solid #00dfb5;border-radius:50%;display:grid;place-items:center;color:#00dfb5;font-size:13px}.features p{margin:0}.features strong{display:block;font-size:5.7px;color:#e1e8f0}.features span{display:block;font-size:5.4px;color:#8c9db0;margin-top:2px}
.refapp footer{border-top:1px solid #182a3a;padding:5px 1px;display:flex;justify-content:space-between;color:#708197;font-size:5.2px}
.ticker{text-align:center;color:#53667d;font-size:6px;margin-top:5px}


/* ===== FINAL PHONE REFERENCE PROPORTIONS ===== */
.block-container{max-width:365px!important;padding:3px 7px 14px!important}
.rhead{height:49px!important;padding-top:4px!important}
.rtitle{font-size:14px!important}.rver{font-size:8px!important}
.gear{right:7px!important;top:4px!important;font-size:18px!important}
.rlive{right:7px!important;bottom:0!important;font-size:8px!important}
.rhero{padding:1px 0 7px!important}
.rsignal{font-size:61px!important;line-height:.80!important;letter-spacing:-4px!important}
.rarrow{font-size:66px!important;margin-right:4px!important}
.rhero.waiting .rsignal{font-size:29px!important;letter-spacing:-1px!important}
.rconf{margin-top:9px!important;padding:4px 14px!important;font-size:9px!important}
.rgrid{gap:5px!important}
.keycard{height:57px!important;padding:6px 8px!important;gap:7px!important}
.bigicon{font-size:27px!important}.bars{width:27px!important;height:26px!important}.clock{font-size:27px!important}
.rlabel{font-size:7px!important}.rvalue{font-size:16px!important}.rdelta{font-size:8px!important}
.timebar{height:5px!important;margin-top:4px!important}
.probs{margin-top:5px!important;padding:7px!important}.pup,.pdown{height:18px!important;font-size:9px!important}
.pleg{font-size:9px!important;margin-top:5px!important}
.reader{margin-top:5px!important;padding:7px 8px!important}
.readerhead{font-size:8px!important}.readerhead .pulse{font-size:15px!important}
.readerbody{grid-template-columns:1fr 58px!important;margin-top:5px!important}
.readerbody strong{font-size:13px!important}.readerbody small{font-size:6.3px!important;margin-top:3px!important}
.rring{width:55px!important;height:55px!important}.rring:after{width:43px!important;height:43px!important}.rring span{font-size:13px!important}
.tech{margin-top:5px!important;padding:6px 7px!important}.techhead{font-size:8px!important;padding-bottom:5px!important}
.techrow>div{padding:5px 1px 1px!important}.techrow small,.techrow i{font-size:5.3px!important}.techrow b{font-size:9px!important;margin:3px 0!important}
.rnav{margin-top:6px!important;padding:6px 0!important}.rnav div{font-size:7px!important}.rnav b{font-size:15px!important}
.features{padding:7px 1px 5px!important;gap:3px!important}.features>div{gap:4px!important}
.features>div>b{width:22px!important;height:22px!important;font-size:11px!important}
.features strong{font-size:5px!important}.features span{font-size:4.8px!important}
.refapp footer{padding:4px 1px!important;font-size:4.7px!important}
.ticker{font-size:5.3px!important;margin-top:4px!important}

/* Make arrows chunky like the reference rather than thin text arrows */
.rarrow{font-family:Arial Black,Arial,sans-serif!important;font-weight:1000!important}


/* ===== TRUE FINAL: CSS ARROW + VISIBLE HEADER ===== */
.rhead{
    display:block!important;
    visibility:visible!important;
    height:58px!important;
    min-height:58px!important;
    padding-top:7px!important;
    overflow:visible!important;
    position:relative!important;
    z-index:20!important;
}
.rtitle,.rver,.gear,.rlive{display:block!important;visibility:visible!important}
.rtitle{font-size:14px!important;line-height:17px!important}
.rver{font-size:8px!important;line-height:11px!important}
.gear{top:7px!important;right:8px!important}
.rlive{bottom:3px!important;right:8px!important}

.rhero{padding-top:4px!important}
.rsignal{gap:9px!important}
.rarrow{display:none!important}

/* Solid arrow matching signal color; no iOS emoji rendering */
.cssarrow{
    position:relative;
    display:inline-block;
    width:42px;
    height:46px;
    background:var(--accent);
    border-radius:3px;
    box-shadow:0 0 12px var(--glow),0 0 24px var(--glow);
    flex:0 0 auto;
}
.cssarrow:before{
    content:"";
    position:absolute;
    left:-17px;
    top:-27px;
    width:0;height:0;
    border-left:38px solid transparent;
    border-right:38px solid transparent;
    border-bottom:34px solid var(--accent);
    filter:drop-shadow(0 0 7px var(--glow));
}
/* DOWN: arrow head below shaft */
.refapp.dir-down .cssarrow{transform:rotate(180deg);}
/* Waiting state: no arrow */
.rhero.waiting .cssarrow{display:none!important}

/* Keep final phone proportions compact */
.block-container{max-width:365px!important;padding-top:3px!important}
.rgrid{margin-top:1px!important}
.reader{min-height:0!important}


/* ===== PRESEÑAL — CAPA VISUAL, NO TOCA EL MOTOR ===== */
.presignal{margin:0 0 6px;padding:9px 10px;border:1px solid var(--precolor);border-radius:10px;background:linear-gradient(135deg,var(--prebg),rgba(8,18,27,.88));box-shadow:0 0 18px var(--preglow)}
.prehead{display:flex;justify-content:space-between;align-items:center;gap:8px}
.pretitle{font-size:8px;font-weight:950;letter-spacing:.55px;color:#b9c9db}
.prebadge{font-size:6.5px;font-weight:900;color:var(--precolor);border:1px solid var(--precolor);border-radius:10px;padding:3px 7px}
.premain{display:flex;justify-content:space-between;align-items:flex-end;margin-top:7px;gap:8px}
.predirection{font-size:17px;font-weight:1000;color:var(--precolor);letter-spacing:-.3px}
.prepercent{font-size:18px;font-weight:1000;color:var(--precolor)}
.prebar{height:5px;background:#1b2938;border-radius:6px;overflow:hidden;margin-top:7px}
.prebar b{display:block;height:100%;background:var(--precolor);border-radius:6px;box-shadow:0 0 9px var(--preglow)}
.prenote{font-size:6.7px;color:#91a2b5;margin-top:5px;line-height:1.25}

/* ===== PANEL FINAL DE CIERRE — EXACTO A LA REFERENCIA ===== */
.finalclose{margin-top:7px;border:1px solid var(--rr);border-radius:9px;padding:7px;background:rgba(5,15,22,.45)}
.finalgrid{display:grid;grid-template-columns:1.65fr .85fr .85fr;gap:4px}
.finalcard{min-height:67px;border:1px solid #29445a;border-radius:8px;background:linear-gradient(180deg,#0b1822,#08121a);padding:6px;text-align:center}
.finalcard.motion{border-color:#25bff2}.finalcard.distance{border-color:#8c4cff}.finalcard.speed{border-color:#ff3f86}
.finaltitle{font-size:6.5px;font-weight:950;color:#e6edf6}.motionrow{display:grid;grid-template-columns:repeat(3,1fr);margin-top:5px}.motionrow>div{border-right:1px solid #203344}.motionrow>div:last-child{border:0}.motionrow small{display:block;font-size:6px;color:#b7c6d7}.motionrow b{display:block;font-size:11px;margin-top:2px}.finalbig{font-size:14px;font-weight:1000;margin-top:8px}.finalsub{font-size:8px;font-weight:900;margin-top:2px}.finalnote{font-size:5.8px;color:#91a3b6;margin-top:4px}
.finalanalysis{display:grid;grid-template-columns:1fr 80px;gap:5px;margin-top:4px}.analysisbox,.probbox{border:1px solid #1fae7a;border-radius:8px;background:#07151a;padding:7px}.analysisbox{display:flex;align-items:center;gap:7px}.analysisicon{font-size:23px;color:#00dfb5}.analysistext small{display:block;font-size:6.3px;color:#d4deea}.analysistext b{display:block;font-size:10px;color:var(--rr);margin-top:2px}.analysistext span{display:block;font-size:6.3px;color:#a3b2c3;margin-top:3px}.probbox{border-color:#ff3f86;text-align:center}.probbox small{display:block;font-size:6.5px;color:#e4ebf3}.probbox b{display:block;font-size:15px;color:var(--rr);margin-top:8px}
.chartbox{margin-top:10px;background:linear-gradient(180deg,#08121d,#060c14);border:1px solid #203a51;border-radius:12px;padding:10px 8px 8px;box-shadow:inset 0 0 28px rgba(20,80,110,.08)}
.charttop{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:#eef6ff}.charttop b{font-size:13px}.chartlive{font-size:7px;color:#00dfb5;margin-left:8px}.charttf{border:1px solid #26384b;border-radius:7px;padding:5px 8px;color:#dce8f5;font-size:9px}.ohlc{font-size:7px;color:#8ea0b5;margin-top:5px;white-space:nowrap}.indicators{font-size:7px;color:#aab8ca;margin:7px 0 1px;white-space:nowrap}.ema9dot{color:#df42e7}.ema21dot{color:#32d7ef}.targetdot{color:#23e7c1}.candlesvg{display:block;width:100%;height:265px}.chartfoot{display:flex;align-items:center;gap:10px;border-top:1px solid #18283a;padding:7px 2px 1px;color:#71839a;font-size:6px}.chartfoot .selected{border:1px solid #2a7189;border-radius:7px;padding:4px 8px;color:#e7f5ff;background:#0d2632}.chartempty{height:160px;display:grid;place-items:center;color:#708197;font-size:10px}

/* UNIFIED NEON THEME — visual layer only */
:root{--neon-up:#00dfb5;--neon-down:#e64b4b;--neon-purple:#00dfb5;--neon-cyan:#00eaff}
.stApp,[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 50% 0,rgba(0,100,85,.12),transparent 42%),#06121a!important}
.block-container{max-width:720px!important;padding:8px 12px 26px!important}
.refapp{color:#e9eafa;font-family:Inter,Arial,sans-serif}
.rcard,.mini,.section,.close-reader{background:linear-gradient(135deg,#111221,#080d17)!important;border-color:#23685e!important;border-radius:14px!important;box-shadow:inset 0 0 20px #8e48f208,0 0 11px #00dfb50c}
.refapp>section[style]{border-color:#23685e!important;border-radius:15px!important;box-shadow:0 0 13px #00dfb510}
.rtitle{color:#ecedff;text-shadow:0 0 18px #00dfb555}
.gear{color:#00dfb5!important;text-shadow:0 0 12px #00dfb566}
.rlive{color:#00dfb5!important}.rlive i{background:#00dfb5!important;box-shadow:0 0 11px #00dfb555!important}
.green{color:#00dfb5!important;text-shadow:0 0 7px #00dfb5aa,0 0 18px #00dfb555}
.red{color:#e64b4b!important;text-shadow:0 0 7px #e64b4baa,0 0 18px #e64b4b55}
.rconf{box-shadow:0 0 14px var(--soft),inset 0 0 12px var(--soft)!important}
.pup,.prob-up{background:linear-gradient(90deg,#00dfb5,#00dfb5)!important;color:#03281f!important;box-shadow:0 0 18px #00dfb580}
.pdown,.prob-down{background:linear-gradient(90deg,#e64b4b,#e64b4b)!important;color:#320515!important;box-shadow:0 0 18px #e64b4b80}
.timebar b,.ref-timebar b{box-shadow:0 0 11px var(--accent)}
.reader{box-shadow:0 0 14px var(--soft),inset 0 0 20px #9c63ed07!important;border-radius:15px!important}
.readerhead em{border-color:#00dfb5!important;color:#00dfb5!important;box-shadow:0 0 9px #00dfb51a}
.rring{filter:drop-shadow(0 0 6px var(--soft))}.rring:after{background:#080d17!important}
.techrow{border-color:#244047!important}.techrow>div{border-color:#244047!important}
.rnav{border-color:#244047!important}.rnav .active{color:var(--accent);text-shadow:0 0 12px var(--glow)}
.features>div>b{border-color:#00dfb5!important;color:#00dfb5!important;box-shadow:0 0 9px #00dfb521}
.targeticon,.clock{color:#8acfc3!important}.btcicon{filter:drop-shadow(0 0 7px #ff9d0044)}
.stRadio [role="radiogroup"]{gap:8px!important;flex-wrap:wrap;padding:8px 0}
.stRadio label{border:1px solid #23685e;border-radius:18px;padding:6px 10px!important;background:#110e20;color:#ded9f4!important}
[data-testid="stButton"] button{border-color:#23685e;color:#ece3ff;background:#141022;border-radius:12px}
[data-testid="stButton"] button:hover{border-color:#00dfb5;box-shadow:0 0 13px #00dfb533}
[data-testid="stMetricValue"]{color:#00eaff;text-shadow:0 0 10px #00eaff28}
@media(max-width:460px){.block-container{max-width:100%!important;padding:5px 8px 20px!important}}


/* Strong neon and readable labels across both visual surfaces. */
.green{color:#00dfb5!important;text-shadow:0 0 5px #00dfb588,0 0 14px #00dfb555!important}
.red{color:#e64b4b!important;text-shadow:0 0 5px #e64b4b88,0 0 14px #e64b4b55!important}
.pup,.prob-up{background:#00dfb5!important;box-shadow:0 0 8px #00dfb588,0 0 22px #00dfb544!important}
.pdown,.prob-down{background:#e64b4b!important;box-shadow:0 0 8px #e64b4b88,0 0 22px #e64b4b44!important}
.prenote,.readerbody small,.finalnote,.analysistext span,.features span,.chartfoot{font-size:11px!important;color:#cbd5e1!important;line-height:1.5!important}
.pretitle,.prebadge,.readerhead,.finaltitle,.motionrow small,.analysistext small,.probbox small,.features strong{font-size:10px!important}
.rhero{filter:drop-shadow(0 0 9px var(--accent))}
.note,.footer,.sub,.card small,.metric small,.tooltip,.chartnav span,summary small{color:#cbd5e1!important;font-size:11px!important}
.floatcounts div{border-color:#00dfb5;box-shadow:0 0 9px #00dfb544}.floatcounts div:last-child{border-color:#e64b4b;box-shadow:0 0 9px #e64b4b44}
.canvas svg rect,.canvas svg line{shape-rendering:geometricPrecision}
@media(max-width:460px){.finalgrid{grid-template-columns:1fr 1fr}.finalcard.motion{grid-column:1 / -1}.features{grid-template-columns:1fr}.prehead{flex-wrap:wrap;gap:6px}.prebadge{max-width:100%}.finalanalysis{grid-template-columns:1fr 90px}}


/* Purple neon outlines, consistent across dashboard and chart cards. */
.rcard,.mini,.section,.close-reader,.reader,.presignal,.refapp>section[style],
.finalclose,.finalcard,.analysisbox,.probbox,.chartbox,
.panel,.card,.metric,details,.floatcounts div{
 border-color:#23685e!important;
 box-shadow:0 0 4px #00dfb51a,inset 0 0 4px #00dfb508!important;
}
.panel{border:1.5px solid #23685e!important;margin:8px 6px!important}
.rcard,.mini,.reader,.presignal,.card,.metric,details{border-width:1.5px!important}
.techrow,.rnav,.chartnav{border-color:#23685e!important}


/* Uniform turquoise presentation. Signal values and timing are unchanged. */
.stApp,[data-testid="stAppViewContainer"]{background:#06121a!important}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp>section[style],
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div{
 background:linear-gradient(125deg,#0c2026,#0a151e)!important;
 border-color:#23685e!important;box-shadow:none!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,.panel .chartnav{border-color:#244047!important}
.refapp .gear,.panel summary:after{color:#00dfb5!important;text-shadow:none!important}
.refapp .finalcard,.refapp .finalclose,.refapp .analysisbox,.refapp .probbox{border-color:#244047!important}
.stRadio label,[data-testid="stButton"] button,.panel .toggle,.panel .chartnav button{
 background:#0a151e!important;border-color:#23685e!important;color:#e3f0ee!important;
}
.panel{background:#06121a!important}

/* Visible only when the already-existing reversal flag is active. */
.weakness-inline{
    margin:2px auto 6px;
    padding:6px 9px;
    width:fit-content;
    max-width:98%;
    border:1px solid #d99a31;
    border-radius:8px;
    background:#3b2b12;
    color:#ffdb8b!important;
    text-align:center;
    font-size:10px;
    font-weight:900;
    line-height:1.35;
    letter-spacing:.1px;
}


/* Solo el emblema original, sin alterar señales, tarjetas ni motor */
.refapp .rhead .jc-real-logo{
  position:absolute!important;left:3px!important;top:0!important;
  width:82px!important;height:89px!important;object-fit:contain!important;
  z-index:4!important;pointer-events:none!important;
  border:0!important;background:transparent!important;
}


/* Fondo sustituido por la imagen aportada, conservando el diseño de app 31. */


/* JC ALPHA EDGE — champagne claro de referencia; solo CSS */
:root{--jc-gold:#e1c99c;--jc-gold-soft:rgba(225,201,156,.92)}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp .chartbox,
.refapp>section[style],.refapp .tech,.refapp .rconf,
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div,
.panel .chartnav button,.panel .toggle,
#alpha-recent-alerts .ra93-panel,#alpha-recent-alerts .ra93-card{
 border-color:var(--jc-gold-soft)!important;
 box-shadow:0 0 2px rgba(225,201,156,.13)!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,
.refapp .motionrow>div,.panel .chartnav{
 border-color:rgba(225,201,156,.30)!important;
}
.refapp .prebadge,.refapp .readerhead em{
 border-color:var(--jc-gold-soft)!important;
}
.refapp .rtitle{color:#f1d6a5!important;text-shadow:none!important}
.refapp .gear{color:#f1d6a5!important;text-shadow:none!important}
.refapp .rconf{border-color:var(--jc-gold-soft)!important}
.refapp .rlive{color:#e7d5b8!important;border:1px solid var(--jc-gold-soft)!important;border-radius:18px!important;padding:3px 7px!important;bottom:-2px!important}
.refapp .rlive i{background:var(--accent)!important;box-shadow:0 0 9px var(--glow)!important}
/* Colores de señales, alertas, barras y números intactos. */

/* JC ALPHA EDGE: fondo unido al desplazamiento del bot.
   Sin posicion fija ni capas repetidas: no modifica el motor ni el HTML. */
html, body, .stApp, [data-testid="stAppViewContainer"] {
  background-image: none !important;
  background-color: #020919 !important;
}
[data-testid="stMain"], section.main {
  background-image: none !important;
  background-color: #020919 !important;
  background-position: center top !important;
  background-size: 100% auto !important;
  background-repeat: no-repeat !important;
  background-attachment: local !important;
}
[data-testid="stHeader"]{background:transparent!important;}

/* CORRECCION FONDO V3: fondo + bot pertenecen al mismo flujo de scroll.
   Evita el corte de la imagen: el encabezado original se desvanece sobre una
   continuacion azul/dorada que se extiende durante todo el panel. */
[data-testid="stMain"], section.main {
  background: #031024 !important;
}
[data-testid="stMain"] .block-container,
section.main .block-container {
  position: relative !important;
  isolation: isolate !important;
  background-color: #031024 !important;
  background-image:
    radial-gradient(ellipse 20px 42% at 0% 55%, rgba(0,120,255,.32), transparent 100%),
    radial-gradient(ellipse 16px 48% at 100% 55%, rgba(251,160,28,.34), transparent 100%),
    linear-gradient(90deg, #034c98 0%, #03112b 1.7%, #020b1e 10%, #020b1e 88%, #0c1630 97%, #c37b18 100%) !important;
  background-repeat: no-repeat !important;
  background-size: 100% 100% !important;
}
[data-testid="stMain"] .block-container::before,
section.main .block-container::before {
  content: "" !important;
  position: absolute !important;
  display: block !important;
  left: 0 !important;
  top: 0 !important;
  width: 100% !important;
  height: auto !important;
  aspect-ratio: 709 / 1536 !important;
  z-index: 0 !important;
  pointer-events: none !important;
  background: url("data:image/jpeg;base64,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") center top / 100% 100% no-repeat !important;
  -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 72%, transparent 98%) !important;
  mask-image: linear-gradient(to bottom, #000 0%, #000 72%, transparent 98%) !important;
}
/* Tablet únicamente: conservar escala de la ilustración superior.
   El móvil (<=600px) no recibe ningún cambio. */
@media (min-width: 601px) and (max-width: 1199px) {
  [data-testid="stMain"] .block-container::before,
  section.main .block-container::before {
    width: min(94%, 680px) !important;
    /* Compactar verticalmente el fondo en tablet sin cambiar su ancho. */
    aspect-ratio: 709 / 1280 !important;
    background-size: 100% 100% !important;
    left: 50% !important;
    transform: translateX(-50%) !important;
  }
}
[data-testid="stMain"] .block-container > *,
section.main .block-container > * {
  position: relative !important;
  z-index: 1 !important;
}


/* ALPHA EDGE: franjas interiores en TODOS los cuadros del panel.
   La capa es puramente decorativa y no intercepta clics. */
.rcard,
.presignal,
.probs,
.finalclose,
.finalcard,
.finalanalysis,
.probbox,
.ra93-panel,
.chartbox,
.history-stat,
.sq-box,
.panel,
.card,
.metric,
.motionrow > div,
.finalgrid > div,
.metrics > div,
.cards > div,
.rgrid > div,
.history-stats > div,
.sq-item {
  position:relative;
  isolation:isolate;
  overflow:hidden;
}
.rcard::before, .presignal::before, .probs::before, .finalclose::before, .finalcard::before, .finalanalysis::before, .probbox::before, .ra93-panel::before, .chartbox::before, .history-stat::before, .sq-box::before, .panel::before, .card::before, .metric::before, .motionrow > div::before, .finalgrid > div::before, .metrics > div::before, .cards > div::before, .rgrid > div::before, .history-stats > div::before, .sq-item::before {
  content:"";
  position:absolute;
  inset:0;
  z-index:0;
  pointer-events:none;
  border-radius:inherit;
  background:repeating-linear-gradient(128deg,
    transparent 0px,
    transparent 20px,
    rgba(255,232,169,.15) 21px,
    rgba(255,232,169,.085) 30px,
    transparent 39px,
    transparent 79px);
  opacity:.85;
}
.rcard > *, .presignal > *, .probs > *, .finalclose > *, .finalcard > *, .finalanalysis > *, .probbox > *, .ra93-panel > *, .chartbox > *, .history-stat > *, .sq-box > *, .panel > *, .card > *, .metric > *, .motionrow > div > *, .finalgrid > div > *, .metrics > div > *, .cards > div > *, .rgrid > div > *, .history-stats > div > *, .sq-item > * {
  position:relative;
  z-index:1;
}

/* SOLO TABLETS (601–1199px): usar el ancho de pantalla disponible.
   No cambia estilos del teléfono ni lógica del motor. */
@media screen and (min-width: 601px) and (max-width: 1199px) {
  [data-testid="stMain"] .block-container,
  section.main .block-container,
  .stApp .block-container {
    width: 100% !important;
    max-width: 100% !important;
    padding-left: 12px !important;
    padding-right: 12px !important;
    box-sizing: border-box !important;
  }
  [data-testid="stMain"] .block-container::before,
  section.main .block-container::before {
    width: 100% !important;
    left: 0 !important;
    transform: none !important;
  }
}
</style>
""",
    unsafe_allow_html=True,
)

# =========================================================
# SESSION STATE ORIGINAL
# =========================================================

if "rounds" not in st.session_state:
    st.session_state.rounds = {}

if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = None

if "micro_prices" not in st.session_state:
    st.session_state.micro_prices = []

if "micro_ticker" not in st.session_state:
    st.session_state.micro_ticker = None


# Informational price plan; never predicts settlement or sends an order.
import math
import html
from datetime import datetime,timezone

def _plan_number(value):
    if isinstance(value,bool):return None
    try:
        result=float(value)
        return result if math.isfinite(result) else None
    except (TypeError,ValueError,OverflowError):return None

def make_exit_plan(state, signal, seconds_left, now):
    if not signal or signal.get('data_valid') is False:return None
    side=state.get('first_direction');price=_plan_number(signal.get('price'));atr=_plan_number(signal.get('atr'));secs=_plan_number(seconds_left)
    if side not in ('UP','DOWN') or price is None or atr is None or secs is None or min(price,atr,secs)<=0 or atr>=price:return None
    first=state.get('first_signal_time')
    if not isinstance(first,datetime) or first.tzinfo is None or now.tzinfo is None or first>now:return None
    source=signal.get('price_source')
    if source not in ('KALSHI LIVE','COINBASE','COINBASE CANDLE'):return None
    sign=1 if side=='UP' else -1
    return {'rule':'fixed_1atr_reference_v1','direction':side,'reference_btc':price,
        'reference_kind':'confirmation' if first==now else 'resumed',
        'atr_at_confirmation':atr,'target_btc':price+sign*atr,'invalidation_btc':price-sign*atr,
        'source':source,'first_time':first.isoformat(),'created_at':now.isoformat(),
        'terminal_status':None,'terminal_at':None,'terminal_price':None,'last_at':now.isoformat()}

def exit_plan_status(plan, signal, seconds_left, now):
    secs=_plan_number(seconds_left)
    if secs is not None and secs<=0:return 'ROUND_CLOSED'
    if not isinstance(plan,dict):return 'NO_PLAN'
    if plan.get('terminal_status'):return plan['terminal_status']
    if secs is None or not signal or signal.get('data_valid') is False:return 'NO_CURRENT_DATA'
    if signal.get('price_source')!=plan.get('source'):return 'REFERENCE_CHANGED'
    price=_plan_number(signal.get('price'))
    if price is None or price<=0:return 'NO_CURRENT_DATA'
    try:
        last=datetime.fromisoformat(plan['last_at'])
        if now.tzinfo is None or now<last:return 'NO_CURRENT_DATA'
    except (KeyError,TypeError,ValueError):return 'NO_CURRENT_DATA'
    sign=1 if plan['direction']=='UP' else -1
    if sign*(price-plan['invalidation_btc'])<=0:return 'INVALIDATED'
    if sign*(price-plan['target_btc'])>=0:return 'TARGET_REACHED'
    return 'IN_RANGE'

def update_exit_plan(state, signal, seconds_left, now):
    plan=state.get('exit_plan');status=exit_plan_status(plan,signal,seconds_left,now)
    if not plan or plan.get('terminal_status') or status not in ('IN_RANGE','INVALIDATED','TARGET_REACHED'):return status
    updated=dict(plan,last_at=now.isoformat())
    if status!='IN_RANGE':updated.update(terminal_status=status,terminal_at=now.isoformat(),terminal_price=float(signal['price']))
    state['exit_plan']=updated
    return status

def preserve_exit_plan(state, saved):
    old=saved.get('exit_plan')
    if not isinstance(old,dict) or old.get('first_time')!=saved.get('first_signal_time'):return
    current=state.get('exit_plan')
    if not isinstance(current,dict) or current.get('first_time')!=old['first_time'] or old.get('terminal_status'):
        state['exit_plan']=old
        return
    fixed=('reference_kind','rule','direction','reference_btc','atr_at_confirmation','target_btc','invalidation_btc','source','first_time','created_at')
    state['exit_plan']={**current,**{k:old[k] for k in fixed if k in old}}

def plan_bid(market, side):
    market=market or {};prefix='yes' if side=='UP' else 'no'
    value=_plan_number(market.get(prefix+'_bid_dollars'))
    if value is None:
        value=_plan_number(market.get(prefix+'_bid'))
        if value is not None:value/=100
    return value if value is not None and 0<value<=1 else None

def render_exit_plan(state, signal, market, seconds_left, now):
    plan=(state or {}).get('exit_plan');status=exit_plan_status(plan,signal,seconds_left,now)
    titles={'NO_PLAN':'ESPERANDO UNA NUEVA SEÑAL','ROUND_CLOSED':'ESTA RONDA YA TERMINÓ',
        'NO_CURRENT_DATA':'ESPERANDO UN PRECIO ACTUAL','REFERENCE_CHANGED':'NO PUEDO COMPARAR EL PRECIO AHORA',
        'IN_RANGE':'SIGUIENDO LA SEÑAL','TARGET_REACHED':'LLEGÓ AL OBJETIVO · REVISA SALIR',
        'INVALIDATED':'VA EN CONTRA · REVISA SALIR'}
    title=titles[status]
    if status=='NO_PLAN' and (state or {}).get('first_direction') in ('UP','DOWN'):
        title='SEÑAL ACTIVA · ESPERANDO DATOS PARA LA REFERENCIA'
    color='#e64b4b' if status=='INVALIDATED' else '#00dfb5' if status=='TARGET_REACHED' else '#38bdf8'
    if not plan:
        details=('La señal ya está activa. Falta un precio y ATR válidos para iniciar el seguimiento.' if (state or {}).get('first_direction') in ('UP','DOWN') else 'Los precios aparecerán cuando el bot confirme una nueva señal.')
        rows=''
    else:
        if status=='IN_RANGE':title+=' '+plan['direction']
        active_side=(state or {}).get('active_direction')
        if active_side in ('UP','DOWN') and active_side!=plan['direction']:
            title='LA SEÑAL ACTIVA CAMBIÓ A '+active_side+' · REVISA LA REFERENCIA INICIAL'
        bid=plan_bid(market,plan['direction']);bid_text=f'{bid*100:.1f}¢ por contrato' if bid is not None else 'No disponible'
        goal_verb='sube' if plan['direction']=='UP' else 'baja'
        against_verb='baja' if plan['direction']=='UP' else 'sube'
        fields=[('Señal inicial',plan['direction']),('Referencia BTC al reanudar' if plan.get('reference_kind')=='resumed' else 'Precio al dar la señal',f"${plan['reference_btc']:,.2f}"),
            ('Si '+goal_verb+' a esto, revisa salir',f"${plan['target_btc']:,.2f}"),
            ('Si '+against_verb+' a esto, revisa salir',f"${plan['invalidation_btc']:,.2f}"),
            ('Precio orientativo para vender',bid_text)]
        rows=''.join('<div style="display:flex;justify-content:space-between;gap:12px;margin-top:8px"><span>'+html.escape(k)+'</span><strong>'+html.escape(v)+'</strong></div>' for k,v in fields)
        details='Estos precios son una guía; el mercado puede seguir moviéndose.'
        if plan.get('reference_kind')=='resumed':details+=' Referencia fijada al reanudar el seguimiento; no es el precio de la señal original.'
        current_price=_plan_number((signal or {}).get('price'))
        if status=='IN_RANGE' and current_price is not None and (1 if plan['direction']=='UP' else -1)*(current_price-plan['reference_btc'])<0:
            title='RETROCESO CONTRA '+plan['direction']+' · REVISA LA SALIDA'
            details+=' BTC está en contra de la referencia inicial, sin alcanzar aún el límite marcado.'
        if plan.get('terminal_at'):details+=' El aviso ya se activó y seguirá visible aunque el precio regrese.'
    return '<section style="border:1px solid '+color+';border-radius:18px;padding:18px;margin:12px 0;background:#0b1720;color:#cbd5e1"><div style="font-size:13px;color:'+color+'">CUÁNDO REVISAR LA SALIDA</div><h3 style="color:'+color+';margin:10px 0">'+title+'</h3>'+rows+'<p style="font-size:12px;color:#94a3b8;margin:12px 0 0">'+details+' No vende automáticamente. El precio de venta puede cambiar y no asegura ganancias.</p></section>'


def new_round_state(ticker, seconds_left):
    now = datetime.now(timezone.utc)
    return {
        "ticker": ticker,
        "detected_at": now,
        "detected_seconds_left": seconds_left,
        "first_direction": None,
        "first_signal_time": None,
        "first_signal_seconds": None,
        "first_signal_price": None,
        "active_direction": None,
        "active_since": None,
        "last_score": 0.0,
        "previous_score": 0.0,
        "opposite_count": 0,
        "last_live_price": None,
        "previous_live_price": None,
        "reversal_warning": False,
        "reversal_text": "",
        "fresh_samples": [],
        "candidate_history": [],
        "pending_direction": None,
        "pending_count": 0,
        "pending_since": None,
        "pending_last_at": None,
        "pending_price_source": None,
    }

# =========================================================
# PERSISTENCIA DE RONDA — SOBREVIVE SALIR/ENTRAR A LA APP
# Solo guarda el estado de la ronda; NO cambia el cerebro.
# =========================================================

LEGACY_ROUND_STATE_DB = 'btc_signal_round_state.db'
ROUND_STATE_DB = 'btc_signal_round_state_v2.db'
_ROUND_TRANSACTION = threading.local()


def _round_db():
    conn = sqlite3.connect(ROUND_STATE_DB, timeout=5)
    conn.execute('CREATE TABLE IF NOT EXISTS round_state (ticker TEXT PRIMARY KEY,payload TEXT NOT NULL,updated_at TEXT NOT NULL)')
    return conn


def _decode_round_payload(payload):
    state = json.loads(payload)
    for key in ('detected_at','first_signal_time','active_since'):
        value = state.get(key)
        if isinstance(value, str) and value:
            try:
                state[key] = datetime.fromisoformat(value)
            except ValueError:
                state[key] = None
    state['_restored_from_disk'] = True
    return state


def _load_state_from_connection(conn, ticker):
    row = conn.execute('SELECT payload FROM round_state WHERE ticker=?', (ticker,)).fetchone()
    if row:
        return _decode_round_payload(row[0])
    # La primera lectura conserva la ronda anterior, sin permitir que un trabajador
    # antiguo escriba en la nueva base coordinada.
    try:
        with sqlite3.connect('file:' + LEGACY_ROUND_STATE_DB + '?mode=ro', uri=True, timeout=1) as legacy:
            row = legacy.execute('SELECT payload FROM round_state WHERE ticker=?', (ticker,)).fetchone()
        return _decode_round_payload(row[0]) if row else None
    except Exception:
        return None


def load_round_state(ticker):
    if not ticker or ticker == '--':
        return None
    conn = getattr(_ROUND_TRANSACTION, 'conn', None)
    if conn is not None:
        return _load_state_from_connection(conn, ticker)
    try:
        with _round_db() as conn:
            return _load_state_from_connection(conn, ticker)
    except Exception:
        return None


def _write_state_to_connection(conn, state):
    row = conn.execute('SELECT payload FROM round_state WHERE ticker=?', (state['ticker'],)).fetchone()
    saved = json.loads(row[0]) if row else {}
    # El ticker identifica la ronda y su primera señal ya guardada.
    if saved.get('first_direction') in ('UP','DOWN'):
        for key in ('first_direction','first_signal_time','first_signal_seconds',
                    'first_signal_price'):
            value = saved.get(key)
            if key == 'first_signal_time' and isinstance(value, str) and value:
                value = datetime.fromisoformat(value)
            state[key] = value
    preserve_exit_plan(state, saved)
    keep = {key:value for key,value in state.items() if key != '_restored_from_disk'}
    for key in ('detected_at','first_signal_time','active_since'):
        if isinstance(keep.get(key), datetime):
            keep[key] = keep[key].isoformat()
    conn.execute('INSERT INTO round_state(ticker,payload,updated_at) VALUES(?,?,?) '
                 'ON CONFLICT(ticker) DO UPDATE SET payload=excluded.payload,updated_at=excluded.updated_at',
                 (state['ticker'],json.dumps(keep,allow_nan=False),datetime.now(timezone.utc).isoformat()))


def save_round_state(state):
    if not state or not state.get('ticker'):
        return
    conn = getattr(_ROUND_TRANSACTION,'conn',None)
    if conn is not None:
        _write_state_to_connection(conn,state)
        return
    with _round_db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        _write_state_to_connection(conn,state)


def _run_round_transaction(action):
    if getattr(_ROUND_TRANSACTION,'conn',None) is not None:
        return action()
    conn = _round_db()
    try:
        conn.execute('BEGIN IMMEDIATE')
        _ROUND_TRANSACTION.conn = conn
        try:
            result = action()
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise
        finally:
            _ROUND_TRANSACTION.conn = None
    finally:
        conn.close()


def process_round_signal(ticker, sig, market, seconds_left):
    if not ticker or ticker == '--':
        return _process_round_signal_without_coordinator(ticker,sig,market,seconds_left)
    def apply():
        latest = load_round_state(ticker)
        if latest is not None:
            st.session_state.rounds[ticker] = latest
        return _process_round_signal_without_coordinator(ticker,sig,market,seconds_left)
    return _run_round_transaction(apply)


def _background_update_state(state, sig, market, seconds_left):
    def apply():
        latest = load_round_state(state['ticker'])
        current = latest if latest is not None else state
        current.pop('_restored_from_disk',None)
        return _background_update_state_without_coordinator(current,sig,market,seconds_left)
    return _run_round_transaction(apply)




# =========================================================
# HISTORIAL Y RENDIMIENTO — CAPA INDEPENDIENTE
# No modifica build_signal(), preseñal, lector, ballenas ni gráfico.
# =========================================================

LEGACY_HISTORY_DB = "btc_signal_history.db"
HISTORY_DB = "btc_signal_history_v2.db"

def _history_db():
    conn = sqlite3.connect(HISTORY_DB, timeout=5)
    conn.execute('''CREATE TABLE IF NOT EXISTS round_history (
        ticker TEXT PRIMARY KEY, target REAL, final_btc REAL, final_outcome TEXT,
        bot_signal TEXT, result TEXT, first_signal TEXT, first_signal_time TEXT,
        closed_at TEXT NOT NULL)''')
    try:
        conn.execute("BEGIN IMMEDIATE")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(round_history)")}
        additions = {
            "verification_status": "TEXT NOT NULL DEFAULT 'pending'",
            "observed_outcome": "TEXT", "observed_result": "TEXT",
            "official_result": "TEXT", "settlement_at": "TEXT", "verified_at": "TEXT",
            "last_verification_attempt": "TEXT", "verified_expiration_value": "REAL",
        }
        migrated = False
        for name, spec in additions.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE round_history ADD COLUMN {name} {spec}")
                migrated = True
        if migrated:
            conn.execute('''UPDATE round_history SET observed_outcome=final_outcome,
                observed_result=result,
                result=CASE WHEN first_signal IN ('UP','DOWN') THEN 'PENDIENTE' ELSE 'NO TRADE' END
                WHERE verification_status != 'official' ''')
        conn.execute("CREATE TABLE IF NOT EXISTS history_migrations (name TEXT PRIMARY KEY)")
        migrated_legacy = conn.execute("SELECT 1 FROM history_migrations WHERE name='legacy_import_v1'").fetchone()
        if not migrated_legacy:
            from pathlib import Path
            if Path(LEGACY_HISTORY_DB).exists():
                legacy = sqlite3.connect('file:' + LEGACY_HISTORY_DB + '?mode=ro', uri=True, timeout=1)
                try:
                    legacy.row_factory = sqlite3.Row
                    source_rows = legacy.execute('SELECT * FROM round_history').fetchall()
                    allowed = {'ticker','target','final_btc','final_outcome','bot_signal','result',
                               'first_signal','first_signal_time','closed_at'} | set(additions)
                    for source_row in source_rows:
                        values = dict(source_row)
                        values['observed_outcome'] = values.get('observed_outcome') or values.get('final_outcome')
                        values['observed_result'] = values.get('observed_result') or values.get('result')
                        names = sorted(allowed.intersection(values))
                        conn.execute('INSERT OR IGNORE INTO round_history (' + ','.join(names) +
                                     ') VALUES (' + ','.join('?' for _ in names) + ')',
                                     tuple(values[name] for name in names))
                finally:
                    legacy.close()
            conn.execute("INSERT INTO history_migrations(name) VALUES('legacy_import_v1')")
        conn.commit()
        return conn
    except Exception:
        conn.close()
        raise


def save_round_history(state):
    """Guarda la observación; solamente Kalshi determina la evaluación final."""
    if not state or not state.get("ticker"):
        return
    try:
        latest = load_round_state(state["ticker"])
        canonical_first = bool(latest and latest.get("ticker") == state["ticker"]
                               and latest.get("first_direction") in ("UP", "DOWN"))
        if canonical_first:
            state = dict(state)
            for key in ("first_direction", "first_signal_time"):
                state[key] = latest.get(key)
        target = float(state["last_target"])
        price = float(state["last_live_price"])
        if not np.isfinite(target) or not np.isfinite(price):
            return
        observed = "UP" if price > target else "DOWN" if price < target else "EMPATE"
        first = state.get("first_direction")
        first = first if first in ("UP", "DOWN") else None
        pending = "PENDIENTE" if first else "NO TRADE"
        observed_result = ("EMPATE" if observed == "EMPATE" else "GANADA" if first == observed else "PERDIDA") if first else "NO TRADE"
        fst = state.get("first_signal_time")
        if isinstance(fst, datetime):
            fst = fst.isoformat()
        with _history_db() as conn:
            if canonical_first:
                conn.execute('''UPDATE round_history SET first_signal=?,
                    first_signal_time=COALESCE(?,first_signal_time),bot_signal=?,
                    result=CASE WHEN verification_status='official' AND official_result IN ('yes','no')
                        THEN CASE WHEN official_result=? THEN 'GANADA' ELSE 'PERDIDA' END
                        ELSE result END WHERE ticker=?''',
                    (first,fst,first,'yes' if first == 'UP' else 'no',state['ticker']))
            conn.execute('''INSERT INTO round_history
                (ticker,target,final_btc,final_outcome,bot_signal,result,first_signal,
                 first_signal_time,closed_at,verification_status,observed_outcome,observed_result)
                VALUES(?,?,?,?,?,?,?,?,?,'pending',?,?)
                ON CONFLICT(ticker) DO UPDATE SET
                    target=excluded.target,
                    final_btc=CASE WHEN round_history.verification_status='official' THEN round_history.final_btc ELSE excluded.final_btc END,
                    final_outcome=CASE WHEN round_history.verification_status='official' THEN round_history.final_outcome ELSE excluded.final_outcome END,
                    bot_signal=COALESCE(round_history.first_signal,excluded.first_signal),
                    result=CASE WHEN round_history.verification_status='official' THEN round_history.result ELSE excluded.result END,
                    first_signal=COALESCE(round_history.first_signal,excluded.first_signal),
                    first_signal_time=COALESCE(round_history.first_signal_time,excluded.first_signal_time),
                    observed_outcome=excluded.observed_outcome,
                    observed_result=excluded.observed_result''',
                (state['ticker'], target, price, observed, first, pending, first, fst,
                 datetime.now(timezone.utc).isoformat(), observed, observed_result))
    except Exception:
        pass


def verified_binary_outcome(market, ticker, now=None):
    """Acepta solamente una liquidación binaria fechada y no provisional."""
    now = now or datetime.now(timezone.utc)
    if not isinstance(market, dict) or market.get('ticker') != ticker:
        return None
    if not ticker.startswith('KXBTC15M-') or market.get('market_type') != 'binary':
        return None
    if market.get('is_provisional') not in (None, False):
        return None
    result = str(market.get('result') or '').lower()
    if result not in ('yes', 'no'):
        return None
    try:
        settled = datetime.fromisoformat(str(market['settlement_ts']).replace('Z', '+00:00'))
        if settled.tzinfo is None or settled > now:
            return None
    except (KeyError, TypeError, ValueError):
        return None
    return 'UP' if result == 'yes' else 'DOWN'


class _KalshiPublicReads:
    """Una consulta por recurso para todas las sesiones e hilos del proceso."""
    def __init__(self):
        self.lock = threading.RLock()
        self.cache = {}
        self.failures = {}
        self.retry_at = 0.0
        self.rate_failures = 0
        self.current_round = None

    @staticmethod
    def _is_current(market, now=None):
        if not isinstance(market, dict) or not str(market.get("ticker", "")).startswith("KXBTC15M-"):
            return False
        if market.get("status") not in (None, "open", "active"):
            return False
        now = now or datetime.now(timezone.utc)
        try:
            close = datetime.fromisoformat(str(market["close_time"]).replace("Z", "+00:00"))
            # Nunca seleccionar la ronda futura ni conservar la anterior.
            if close.tzinfo is None or not 0 < (close - now).total_seconds() <= 900:
                return False
            if market.get("open_time"):
                opened = datetime.fromisoformat(str(market["open_time"]).replace("Z", "+00:00"))
                if opened.tzinfo is None or opened > now:
                    return False
            return True
        except (KeyError, TypeError, ValueError):
            return False

    @staticmethod
    def _has_target(market):
        return any(_KalshiPublicReads._valid_strike(market.get(key))
                   for key in ("floor_strike", "cap_strike"))

    @staticmethod
    def _valid_strike(value):
        try:
            return np.isfinite(float(value)) and float(value) > 1000
        except (TypeError, ValueError):
            return False

    def _round_metadata(self):
        # El target y el cierre verificados siguen siendo válidos para ESTE ticker.
        # Las cotizaciones no: no reutilizar bids/asks ni precios de contrato antiguos.
        keys = ("ticker", "event_ticker", "open_time", "close_time", "status",
                "floor_strike", "cap_strike")
        return {key: copy.deepcopy(self.current_round[key]) for key in keys
                if key in self.current_round}

    def current_market(self):
        with self.lock:
            if not self._is_current(self.current_round):
                self.current_round = None
            try:
                if self.current_round:
                    ticker = self.current_round["ticker"]
                    market = self.get("/markets/" + ticker, ttl=2.0, timeout=6).get("market")
                    if not isinstance(market, dict) or market.get("ticker") != ticker:
                        raise ValueError("Kalshi devolvió una respuesta incompleta para la ronda actual.")
                    market = copy.deepcopy(market)
                    for key in ("open_time", "close_time", "event_ticker"):
                        if not market.get(key) and key in self.current_round:
                            market[key] = self.current_round[key]
                    if not self._is_current(market):
                        self.current_round = None
                        return None
                    market = copy.deepcopy(market)
                    # Un detalle parcial no borra un strike ya verificado del mismo ticker.
                    if not self._has_target(market):
                        for key in ("floor_strike", "cap_strike"):
                            if key in self.current_round:
                                market[key] = self.current_round[key]
                else:
                    # El filtro status=open puede omitir una ronda que figura como active.
                    # Acotar por cierre y validar estado/horario localmente.
                    minute = int(datetime.now(timezone.utc).timestamp()) // 60 * 60
                    data = self.get("/markets", params={"limit": 100,
                                    "series_ticker": "KXBTC15M",
                                    "min_close_ts": minute,
                                    "max_close_ts": minute + 960}, ttl=2.0, timeout=10)
                    markets = [m for m in data.get("markets", []) if self._is_current(m)]
                    if not markets:
                        return None
                    markets.sort(key=lambda m: str(m["close_time"]))
                    market = copy.deepcopy(markets[0])
                    if not self._has_target(market):
                        ticker = market["ticker"]
                        detail = self.get("/markets/" + ticker, ttl=2.0, timeout=6).get("market")
                        if not isinstance(detail, dict) or detail.get("ticker") != ticker:
                            raise ValueError("Kalshi no entregó el detalle de la ronda actual.")
                        market = detail
                if not self._is_current(market):
                    self.current_round = None
                    return None
                if not self._has_target(market):
                    raise ValueError("La ronda actual todavía no entregó un target verificable.")
                self.current_round = copy.deepcopy(market)
                return copy.deepcopy(market)
            except (requests.RequestException, ValueError, TypeError) as exc:
                status = getattr(getattr(exc, "response", None), "status_code", None)
                if status in (404, 410) or not self._is_current(self.current_round):
                    self.current_round = None
                    raise
                # El reloj se calcula desde close_time, nunca desde un contador guardado.
                result = self._round_metadata()
                result["_round_refresh_error"] = str(exc)
                return result

    def get(self, path, params=None, ttl=2.0, timeout=6):
        params = dict(params or {})
        key = (path, json.dumps(params, sort_keys=True))
        with self.lock:
            now = time.monotonic()
            cached = self.cache.get(key)
            if cached and now < cached[0]:
                return copy.deepcopy(cached[1])
            if now < self.retry_at:
                raise requests.HTTPError(
                    "Kalshi 429: límite temporal; reintento en "
                    + str(max(1, int(self.retry_at - now + 0.999))) + " s.")
            failed = self.failures.get(key)
            if failed and now < failed[0]:
                raise requests.RequestException(failed[1])
            try:
                response = requests.get(
                    "https://external-api.kalshi.com/trade-api/v2" + path,
                    params=params,
                    headers={"User-Agent": "MacalyAlphaBot/4.6.1", "Cache-Control": "no-cache"},
                    timeout=timeout,
                )
                if response.status_code == 429:
                    self.rate_failures = min(self.rate_failures + 1, 5)
                    delay = min(30.0, 2.0 ** self.rate_failures) + random.uniform(0, 0.5)
                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        try:
                            requested_delay = float(retry_after)
                        except (TypeError, ValueError):
                            try:
                                stamp = parsedate_to_datetime(retry_after)
                                if stamp.tzinfo is None:
                                    stamp = stamp.replace(tzinfo=timezone.utc)
                                requested_delay = (stamp - datetime.now(timezone.utc)).total_seconds()
                            except (TypeError, ValueError, OverflowError):
                                requested_delay = 0.0
                        if np.isfinite(requested_delay):
                            delay = max(delay, requested_delay)
                    self.retry_at = time.monotonic() + delay
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ValueError("Kalshi devolvió una respuesta incompleta.")
            except (requests.RequestException, ValueError) as exc:
                # Los errores tampoco se vuelven a consultar por cada sesión.
                if len(self.failures) >= 256:
                    self.failures.pop(next(iter(self.failures)))
                self.failures[key] = (time.monotonic() + 2.0, str(exc))
                raise
            self.rate_failures = 0
            self.retry_at = 0.0
            self.failures.pop(key, None)
            if len(self.cache) >= 256:
                self.cache.pop(next(iter(self.cache)))
            effective_ttl = float(ttl)
            if path == "/markets":
                # No reutilizar el listado de la ronda cerrada en el cambio de ronda.
                for market in payload.get("markets", []):
                    try:
                        close = datetime.fromisoformat(str(market["close_time"]).replace("Z", "+00:00"))
                        remaining = (close - datetime.now(timezone.utc)).total_seconds()
                        if remaining > 0:
                            effective_ttl = min(effective_ttl, remaining)
                    except (KeyError, TypeError, ValueError):
                        pass
            self.cache[key] = (time.monotonic() + effective_ttl, copy.deepcopy(payload))
            return payload


@st.cache_resource(validate=lambda reader: callable(getattr(reader, "current_market", None)) and hasattr(reader, "current_round"))
def _kalshi_public_reads():
    # Cambiar el cuerpo también invalida el recurso de versiones anteriores.
    reader = _KalshiPublicReads()
    return reader


def _kalshi_public_json(path, params=None, ttl=2.0, timeout=6):
    return _kalshi_public_reads().get(path, params=params, ttl=ttl, timeout=timeout)


def reconcile_history_once(limit=4, fetch_market=None):
    """Consulta resultados públicos fuera del motor de señales."""
    with _history_db() as conn:
        tickers = [row[0] for row in conn.execute('''SELECT ticker FROM round_history
            WHERE verification_status != 'official' AND ticker LIKE 'KXBTC15M-%'
            ORDER BY COALESCE(last_verification_attempt,''),closed_at DESC LIMIT ?''', (int(limit),))]
    verified = 0
    for ticker in tickers:
        try:
            with _history_db() as conn:
                conn.execute('UPDATE round_history SET last_verification_attempt=? WHERE ticker=?',
                             (datetime.now(timezone.utc).isoformat(), ticker))
            if fetch_market is None:
                market = _kalshi_public_json(
                    '/markets/' + ticker, ttl=30.0, timeout=5).get('market')
            else:
                market = fetch_market(ticker)
            outcome = verified_binary_outcome(market, ticker)
            if outcome is None:
                continue
            expiration = market.get('expiration_value')
            try:
                expiration = float(expiration)
                if not np.isfinite(expiration) or not 10000 < expiration < 1000000:
                    expiration = None
            except (ValueError, TypeError):
                expiration = None
            with _history_db() as conn:
                conn.execute('''UPDATE round_history SET final_outcome=?,
                    final_btc=COALESCE(?,final_btc),
                    result=CASE WHEN first_signal NOT IN ('UP','DOWN') OR first_signal IS NULL THEN 'NO TRADE'
                                WHEN first_signal=? THEN 'GANADA' ELSE 'PERDIDA' END,
                    verification_status='official',official_result=?,settlement_at=?,verified_at=?,verified_expiration_value=?
                    WHERE ticker=?''',
                    (outcome, expiration, outcome, market['result'], market['settlement_ts'],
                     datetime.now(timezone.utc).isoformat(), expiration, ticker))
            verified += 1
        except Exception:
            continue
    return verified


def _history_verification_loop():
    started = time.monotonic()
    while True:
        try:
            reconcile_history_once()
        except Exception as exc:
            print(f"[ALPHA HISTORY VERIFY] {type(exc).__name__}: {exc}")
        time.sleep(30)


@st.cache_resource(validate=lambda worker: worker.is_alive())
def start_history_verifier():
    worker = threading.Thread(target=_history_verification_loop, name='btc-history-verification-v2', daemon=True)
    worker.start()
    return worker


def load_history(limit=100):
    try:
        with _history_db() as conn:
            # Un registrador antiguo aún activo no puede convertir una observación en resultado oficial.
            conn.execute('''UPDATE round_history SET
                final_outcome=CASE official_result WHEN 'yes' THEN 'UP' WHEN 'no' THEN 'DOWN' ELSE final_outcome END,
                final_btc=COALESCE(verified_expiration_value,final_btc)
                WHERE verification_status='official' ''')
            conn.execute('''UPDATE round_history SET bot_signal=first_signal,
                result=CASE WHEN first_signal NOT IN ('UP','DOWN') OR first_signal IS NULL THEN 'NO TRADE'
                            WHEN verification_status != 'official' THEN 'PENDIENTE'
                            WHEN first_signal=final_outcome THEN 'GANADA' ELSE 'PERDIDA' END''')
            rows = conn.execute('''SELECT ticker,target,final_btc,
                CASE WHEN verification_status='official' THEN final_outcome ELSE 'PENDIENTE' END,
                bot_signal,result,first_signal,first_signal_time,closed_at
                FROM round_history ORDER BY closed_at DESC LIMIT ?''', (int(limit),)).fetchall()
        return pd.DataFrame(rows, columns=['Ronda','Target','BTC final','Resultado oficial','Señal bot','Estado','1ª señal','Hora 1ª señal','Cierre'])
    except Exception:
        return pd.DataFrame()


def history_stats(df):
    if df is None or df.empty:
        return dict(total=0,wins=0,losses=0,no_trade=0,pending=0,decided=0,win_rate=0.0)
    wins = int((df['Estado']=='GANADA').sum())
    losses = int((df['Estado']=='PERDIDA').sum())
    decided = wins + losses
    return dict(total=len(df),wins=wins,losses=losses,
                no_trade=int((df['Estado']=='NO TRADE').sum()),
                pending=int((df['Estado']=='PENDIENTE').sum()),decided=decided,
                win_rate=wins/decided*100 if decided else 0.0)


# =========================================================
# COINBASE — VELAS ORIGINALES DE 1 MINUTO
# =========================================================

def _validate_btc_candle_frame(frame, requested_at, source):
    """Common contract for a single BTC/USD venue; no filling/interpolation."""
    columns = ["time", "low", "high", "open", "close", "volume"]
    frame = frame[columns].copy()
    frame["time"] = pd.to_numeric(frame["time"], errors="coerce")
    frame["time"] = pd.to_datetime(frame["time"], unit="s", utc=True, errors="coerce")
    if frame["time"].isna().any():
        raise ValueError(source + ": fechas inválidas.")
    start = requested_at.replace(second=0, microsecond=0) - pd.Timedelta(minutes=299)
    frame = frame[(frame["time"] >= pd.Timestamp(start)) &
                  (frame["time"] <= pd.Timestamp(requested_at))]
    frame = frame.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
    if len(frame) < 30:
        raise ValueError(source + ": menos de 30 velas actuales.")
    for column in columns[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    values = frame[columns[1:]].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values[:, :4] <= 0).any() or (values[:, 4] < 0).any():
        raise ValueError(source + ": precios o volúmenes inválidos.")
    if ((frame["high"] < frame[["open", "close", "low"]].max(axis=1)).any()
            or (frame["low"] > frame[["open", "close", "high"]].min(axis=1)).any()):
        raise ValueError(source + ": máximos/mínimos inconsistentes.")
    if (frame["time"] != frame["time"].dt.floor("min")).any():
        raise ValueError(source + ": intervalos distintos de 1 minuto.")
    gaps = frame["time"].diff().dropna() != pd.Timedelta(minutes=1)
    if gaps.any():
        missing = frame.loc[gaps[gaps].index[0], "time"] - pd.Timedelta(minutes=1)
        raise ValueError(source + ": historial incompleto cerca de " + missing.strftime("%H:%M UTC") + ".")
    received_at = datetime.now(timezone.utc)
    latest = frame.iloc[-1]["time"]
    age = (received_at - latest.to_pydatetime()).total_seconds()
    if not -5 <= age <= 120:
        raise ValueError(source + f": última vela atrasada ({age:.0f} s).")
    frame.attrs.update(received_at=received_at.isoformat(), latest_candle_at=latest.isoformat(),
                       candle_age_seconds=age, candle_source=source, candle_pair="BTC/USD")
    return frame


def _fetch_btc_candle_source(source, requested_at):
    """Normalize real public 1m candles, retaining their original OHLCV."""
    start = requested_at.replace(second=0, microsecond=0) - pd.Timedelta(minutes=299)
    headers = {"User-Agent": "MacalyAlphaBot/4.6.1", "Cache-Control": "no-cache"}
    if source == "COINBASE":
        response = requests.get(
            "https://api.exchange.coinbase.com/products/BTC-USD/candles",
            params={"granularity": 60, "start": start.isoformat(), "end": requested_at.isoformat()},
            headers=headers, timeout=8)
        response.raise_for_status()
        rows = response.json()
        if (not isinstance(rows, list) or not rows or
                any(not isinstance(row, (list, tuple)) or len(row) != 6 for row in rows)):
            raise ValueError("COINBASE: respuesta de velas inválida.")
        frame = pd.DataFrame(rows, columns=["time", "low", "high", "open", "close", "volume"])
    elif source == "KRAKEN":
        response = requests.get("https://api.kraken.com/0/public/OHLC",
            params={"pair": "XBTUSD", "interval": 1, "since": int(start.timestamp())},
            headers=headers, timeout=8)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or data.get("error"):
            raise ValueError("KRAKEN: consulta de velas no disponible.")
        result = data.get("result")
        # Bind the response to the requested dollar market, never another pair.
        rows = result.get("XXBTZUSD") if isinstance(result, dict) else None
        if rows is None and isinstance(result, dict):
            rows = result.get("XBTUSD")
        if (not isinstance(rows, list) or not rows or
                any(not isinstance(row, (list, tuple)) or len(row) != 8 for row in rows)):
            raise ValueError("KRAKEN: respuesta BTC/USD inválida.")
        frame = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "vwap", "volume", "count"])
    else:
        raise ValueError("Fuente de velas desconocida.")
    return _validate_btc_candle_frame(frame, requested_at, source)


def _fetch_current_btc_candles():
    """Use one complete venue history, not bars stitched across exchanges.

    Coinbase stays primary. If its response is missing minute buckets, the
    entire analysis window comes from Kraken BTC/USD and is validated under
    the same contract. Both failures keep the existing no-signal behavior.
    """
    failures = []
    for source in ("COINBASE", "KRAKEN"):
        try:
            frame = _fetch_btc_candle_source(source, datetime.now(timezone.utc))
            frame.attrs["candle_fallback"] = bool(failures)
            return frame
        except Exception as error:
            failures.append(source + ": " + str(error))
    raise ValueError("No hay historial BTC/USD completo y actual. " + " | ".join(failures))


@st.cache_data(ttl=5)
def get_btc_data():
    return _fetch_current_btc_candles()


def get_coinbase_whale_flow(flow_state=None):
    """Lee presión agresiva de Coinbase en ventanas 10s/30s/60s y conserva alertas breves."""
    response = requests.get(
        "https://api.exchange.coinbase.com/products/BTC-USD/trades",
        params={"limit": 100},
        headers={"User-Agent": "MacalyAlphaBot/4.6.1"},
        timeout=6,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or not rows:
        raise ValueError("Coinbase no devolvió operaciones recientes.")

    now = pd.Timestamp.now(tz="UTC").timestamp()
    flow_state = st.session_state if flow_state is None else flow_state
    tape = flow_state.setdefault("whale_flow_tape", [])
    seen = flow_state.setdefault("whale_seen_ids", {})

    for row in reversed(rows):
        try:
            trade_id = str(row.get("trade_id", ""))
            if not trade_id or trade_id in seen:
                continue
            price = float(row.get("price", 0))
            size = float(row.get("size", 0))
            notional = price * size
            maker_side = str(row.get("side", "")).lower()
            aggressor = "COMPRA" if maker_side == "sell" else "VENTA" if maker_side == "buy" else ""
            ts = pd.to_datetime(row.get("time"), utc=True, errors="coerce")
            if pd.isna(ts):
                continue
            t = ts.timestamp()
            if (not np.isfinite(price) or not np.isfinite(size) or not np.isfinite(notional)
                    or price <= 0 or size <= 0 or not 0 <= now - t <= 75):
                continue
            if notional > 0 and aggressor:
                tape.append({"id": trade_id, "t": t, "notional": notional, "size": size, "side": aggressor})
                seen[trade_id] = t
        except Exception:
            continue

    tape[:] = [x for x in tape if 0 <= now - x["t"] <= 75]
    for k in [k for k, t in seen.items() if now - t > 90]:
        seen.pop(k, None)

    def window(seconds):
        w = [x for x in tape if 0 <= now - x["t"] <= seconds]
        buy = sum(x["notional"] for x in w if x["side"] == "COMPRA")
        sell = sum(x["notional"] for x in w if x["side"] == "VENTA")
        total = buy + sell
        imbalance = abs(buy - sell) / total if total else 0.0
        direction = "UP" if buy > sell else "DOWN" if sell > buy else None
        return buy, sell, total, imbalance, direction

    b10,s10,t10,i10,d10 = window(10)
    b30,s30,t30,i30,d30 = window(30)
    b60,s60,t60,i60,d60 = window(60)

    # Alert only when flow is materially one-sided AND supported beyond a tiny 4s snapshot.
    burst = t10 >= 750_000 and i10 >= 0.28
    sustained = t30 >= 1_750_000 and i30 >= 0.18
    same_side = d10 is not None and d10 == d30
    qualifies = bool(same_side and (burst or sustained))

    alert = flow_state.get("whale_flow_alert")
    if qualifies:
        alert = {
            "direction": d10, "time": now,
            "buy": b30, "sell": s30, "total": t30,
            "imbalance": i30, "buy10": b10, "sell10": s10,
        }
        flow_state["whale_flow_alert"] = alert
    elif alert and now - float(alert.get("time", 0)) > 12:
        alert = None
        flow_state["whale_flow_alert"] = None

    def traded_price(min_age, max_age):
        trades = [x for x in tape if min_age <= now - x["t"] < max_age and x.get("size", 0) > 0]
        size = sum(x["size"] for x in trades)
        return sum(x["notional"] for x in trades) / size if size else None

    recent_price, previous_price = traded_price(0, 5), traded_price(5, 10)
    move = recent_price - previous_price if recent_price is not None and previous_price is not None else None
    # Usa el último precio ejecutado de cada segundo para medir avance frente a ruido.
    recent_prices = {}
    for trade in tape:
        age = now - trade["t"]
        size = trade.get("size", 0)
        if 0 <= age < 10 and size > 0:
            second = int(trade["t"])
            if second not in recent_prices or trade["t"] > recent_prices[second][0]:
                recent_prices[second] = (trade["t"], trade["notional"] / size)
    price_path = [price for _, price in sorted(recent_prices.values())]

    return {
        "trade_price_move": move,
        "trade_price_path": price_path,
        "detected": alert is not None, "alert": alert,
        "live_buy": b10, "live_sell": s10, "live_total": t10,
        "imbalance": i10, "buy30": b30, "sell30": s30,
        "buy60": b60, "sell60": s60,
        "flow_direction": d10 if same_side else None,
        "flow_strength": max(i10, i30 if same_side else 0.0),
    }


def compact_usd(value):
    value = float(value or 0)
    if value >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    if value >= 1_000:
        return f"${value/1_000:.0f}K"
    return f"${value:,.0f}"


def render_whale_panel(whale, active):
    base = "margin:8px 0;padding:12px;border:1px solid #26384b;border-radius:13px;background:linear-gradient(180deg,#0c1724,#09111b)"
    if not whale or not whale.get("detected"):
        buy = compact_usd((whale or {}).get("live_buy", 0))
        sell = compact_usd((whale or {}).get("live_sell", 0))
        return f'''<section style="{base}">
          <div style="display:flex;justify-content:space-between;align-items:center"><b style="font-size:10px;color:#e4edf7">🐋 FLUJO BALLENA · EN VIVO</b><span style="font-size:8px;color:#00dfb5">● COINBASE</span></div>
          <div style="margin-top:8px;font-size:13px;font-weight:900;color:#91a2b5">SIN FLUJO EXTREMO AHORA</div>
          <div style="margin-top:6px;font-size:9px;color:#8da0b4">Últimos 10 s · COMPRAS {buy} · VENTAS {sell}</div>
          <div style="margin-top:4px;font-size:8px;color:#6f8195">Confirma presión con ventanas de 10 s y 30 s; no alerta por una operación aislada.</div>
        </section>'''

    a = whale["alert"]
    up = a["direction"] == "UP"
    color = "#00dfb5" if up else "#e64b4b"
    arrow = "↑" if up else "↓"
    label = "COMPRADOR · POSIBLE IMPULSO UP" if up else "VENDEDOR · POSIBLE IMPULSO DOWN"
    dominant = a["buy"] if up else a["sell"]
    relation = ""
    if active in ("UP", "DOWN"):
        relation = " · CONFIRMA SEÑAL" if active == a["direction"] else " · CONTRADICE SEÑAL"
    return f'''<section style="{base};border-color:{color};box-shadow:0 0 20px {color}33">
      <div style="display:flex;justify-content:space-between;align-items:center"><b style="font-size:10px;color:#e4edf7">🐋 FLUJO BALLENA · EN VIVO</b><span style="font-size:8px;color:{color}">● ALERTA</span></div>
      <div style="margin-top:8px;font-size:15px;font-weight:950;color:{color}">⚡ {arrow} FLUJO EXTREMO {label}</div>
      <div style="margin-top:6px;font-size:12px;font-weight:900;color:#f3f7fb">{compact_usd(dominant)} dominantes en ~30 s</div>
      <div style="margin-top:5px;font-size:9px;color:#aab8c7">COMPRAS {compact_usd(a['buy'])} · VENTAS {compact_usd(a['sell'])} · DOMINIO {a['imbalance']*100:.0f}%{relation}</div>
      <div style="margin-top:4px;font-size:8px;color:#7f91a5">Alerta temprana de presión extraordinaria en el flujo real de BTC/USD.</div>
    </section>'''


def get_btc_live_price():
    response = requests.get(
        "https://api.exchange.coinbase.com/products/BTC-USD/ticker",
        headers={
            "User-Agent": "MacalyAlphaBot/4.6.1",
            "Cache-Control": "no-cache",
        },
        params={"_": int(datetime.now(timezone.utc).timestamp())},
        timeout=6,
    )
    response.raise_for_status()
    data = response.json()
    return _valid_live_observation(data.get("price"), data.get("time"), "COINBASE")


# =========================================================
# KALSHI BTC 15 MIN
# =========================================================

def get_kalshi_btc_market():
    return _kalshi_public_reads().current_market()


def get_event_ticker_from_market(market):
    if not market:
        return None
    event_ticker = market.get("event_ticker")
    if event_ticker:
        return str(event_ticker)
    ticker = market.get("ticker")
    if not ticker:
        return None
    parts = str(ticker).split("-")
    return "-".join(parts[:-1]) if len(parts) >= 2 else None


def extract_kalshi_btc_price(data):
    if not isinstance(data, dict):
        return None

    live_data = data.get("live_data", data)
    details = live_data.get("details", {}) if isinstance(live_data, dict) else {}
    # Prefiere la observación fechada más reciente a un cierre anterior.
    timed_points = []
    points = details.get("timeseries", []) if isinstance(details, dict) else []
    for index, point in enumerate(points if isinstance(points, list) else []):
        if not isinstance(point, dict):
            continue
        try:
            stamp, value = float(point["t"]), float(point["v"])
        except (KeyError, TypeError, ValueError):
            continue
        if np.isfinite(stamp) and stamp > 0 and np.isfinite(value) and 10000 < value < 1000000:
            # La serie puede devolver epoch en segundos o milisegundos.
            stamp = stamp / 1000 if stamp > 100_000_000_000 else stamp
            timed_points.append((stamp, index, value))
    if timed_points:
        stamp, _, value = max(timed_points)
        try:
            price = _valid_live_observation(value, pd.to_datetime(stamp, unit="s", utc=True), "KALSHI LIVE")
            _PRICE_OBSERVATIONS.kalshi_points = [(t, p) for t, _, p in timed_points if stamp - 90 <= t <= stamp]
            # Preserve the full timestamped response for the OFFICIAL model.
            # The separate closing-reader tape above remains unchanged.
            _PRICE_OBSERVATIONS.kalshi_full_points = [(t, p) for t, _, p in timed_points if stamp - 900 <= t <= stamp]
            return price
        except (ValueError, TypeError, OverflowError):
            return None
    # Un precio sin fecha verificable no se anuncia como live.
    return None


def _merge_official_kalshi_points(reader, market, points, observation_ts):
    """Share genuine Kalshi observations across foreground and background.

    Bound the tape to this exact ticker and market interval. Never bridge
    a source switch, another round, or an older response with a future point.
    The public 15min response can repopulate the tape after restarting.
    """
    ticker = str((market or {}).get("ticker") or "")
    end = pd.to_datetime((market or {}).get("close_time"),utc=True,errors="coerce")
    if not ticker.startswith("KXBTC15M-") or pd.isna(end) or observation_ts is None:
        return []
    end_ts = float(end.timestamp())
    start_ts = end_ts - 900.0
    latest = _plan_number(observation_ts)
    if latest is None or not start_ts<=latest<end_ts:
        return []
    with reader.lock:
        store = getattr(reader,"official_kalshi_tapes",{})
        # Keep only the active and immediately adjacent historical tapes.
        store = {k:v for k,v in store.items()
                 if isinstance(v,dict) and v.get("end",0)>=end_ts-900}
        record = store.get(ticker)
        if not isinstance(record,dict) or record.get("end")!=end_ts:
            record={"end":end_ts,"points":{}}
        tape = record["points"]
        for pair in points or []:
            if not isinstance(pair,(list,tuple)) or len(pair)!=2:
                continue
            t,v = (_plan_number(z) for z in pair)
            if t is not None and v is not None and start_ts<=t<=latest and t<end_ts and 10000<v<1000000:
                tape[t]=v
        store[ticker]=record
        reader.official_kalshi_tapes=store
        # No sample newer than this observation may influence this decision.
        return [(float(t),float(v)) for t,v in sorted(tape.items()) if start_ts<=t<=latest]


def get_kalshi_live_btc(market):
    # Clear the previous snapshot even if this request fails.
    _PRICE_OBSERVATIONS.official_round_snapshot = None
    event_ticker = get_event_ticker_from_market(market)
    if not event_ticker:
        raise ValueError("La ronda no entregó event_ticker.")
    data = _kalshi_public_json(
        "/live_data/events/" + str(event_ticker),
        params={"range": "15min"}, ttl=2.0, timeout=6)
    # Siempre se valida la fecha original, incluso al compartir una respuesta.
    price = extract_kalshi_btc_price(data)
    if price is None:
        raise ValueError("Kalshi live respondió sin precio BTC válido.")
    stamp = getattr(_PRICE_OBSERVATIONS,"values",{}).get("KALSHI LIVE")
    points = _merge_official_kalshi_points(_kalshi_public_reads(),market,
                         getattr(_PRICE_OBSERVATIONS,"kalshi_full_points",[]),stamp)
    _PRICE_OBSERVATIONS.official_round_snapshot = {
        "ticker":str(market.get("ticker") or ""),"observed_ts":stamp,"points":points}
    return float(price)


# =========================================================
# INDICADORES ORIGINALES
# =========================================================

def _indicator_frame(df):
    x = df.copy().sort_values("time").reset_index(drop=True)
    close, high, low = x["close"], x["high"], x["low"]
    x["ema9"] = close.ewm(span=9, adjust=False).mean()
    x["ema21"] = close.ewm(span=21, adjust=False).mean()
    delta = close.diff(); gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
    ag = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    al = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = ag / al.replace(0, np.nan)
    rsi = 100 - 100 / (1 + rs)
    rsi = rsi.mask((al == 0) & (ag > 0), 100.0)
    rsi = rsi.mask((ag == 0) & (al > 0), 0.0)
    x["rsi"] = rsi.fillna(50.0)
    e12=close.ewm(span=12,adjust=False).mean(); e26=close.ewm(span=26,adjust=False).mean()
    x["macd"]=e12-e26; x["macd_signal"]=x["macd"].ewm(span=9,adjust=False).mean(); x["macd_hist"]=x["macd"]-x["macd_signal"]
    prev=close.shift(1); tr=pd.concat([(high-low),(high-prev).abs(),(low-prev).abs()],axis=1).max(axis=1)
    x["atr"]=tr.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    up=high.diff(); dn=-low.diff(); plus=up.where((up>dn)&(up>0),0.0); minus=dn.where((dn>up)&(dn>0),0.0)
    atr=x["atr"].replace(0,np.nan); pdi=100*plus.ewm(alpha=1/14,adjust=False).mean()/atr; mdi=100*minus.ewm(alpha=1/14,adjust=False).mean()/atr
    dx=100*(pdi-mdi).abs()/(pdi+mdi).replace(0,np.nan)
    x["plus_di"]=pdi; x["minus_di"]=mdi; x["adx"]=dx.ewm(alpha=1/14,adjust=False).mean()
    typical=(high+low+close)/3; vol=x["volume"].fillna(0); x["vwap"]=(typical*vol).rolling(60,min_periods=1).sum()/vol.rolling(60,min_periods=1).sum().replace(0,np.nan)
    x["vol_ratio"]=vol/vol.rolling(20).mean().replace(0,np.nan)
    return x

def _resample_indicators(df, minutes):
    if minutes == 1: return _indicator_frame(df)
    x=df.set_index("time").resample(f"{minutes}min").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"}).dropna().reset_index()
    return _indicator_frame(x)

def add_indicators(df):
    x=_indicator_frame(df)
    x["mom3"]=x["close"].pct_change(3)*100; x["mom5"]=x["close"].pct_change(5)*100; x["mom15"]=x["close"].pct_change(15)*100
    return x

def get_target_from_market(market):
    if not market:
        return None

    for key in ("floor_strike", "cap_strike"):
        value = market.get(key)
        if value not in [None, ""]:
            try:
                number = float(value)
                if number > 1000:
                    return number
            except Exception:
                pass
    return None


def get_seconds_remaining(market):
    if not market or not market.get("close_time"):
        return None
    try:
        close_dt = datetime.fromisoformat(
            str(market["close_time"]).replace("Z", "+00:00")
        )
        seconds = int(
            (close_dt - datetime.now(timezone.utc)).total_seconds()
        )
        return max(0, seconds)
    except Exception:
        return None


def format_countdown(seconds):
    if seconds is None:
        return "--:--"
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def numeric_kalshi_price(dollar_value, cent_value):
    if dollar_value not in [None, ""]:
        try:
            return float(dollar_value)
        except Exception:
            pass
    if cent_value not in [None, ""]:
        try:
            return float(cent_value) / 100
        except Exception:
            pass
    return None


def get_yes_ask(market):
    if not market:
        return None
    return numeric_kalshi_price(
        market.get("yes_ask_dollars"), market.get("yes_ask")
    )


def get_no_ask(market):
    if not market:
        return None

    direct = numeric_kalshi_price(
        market.get("no_ask_dollars"), market.get("no_ask")
    )
    if direct is not None:
        return direct

    yes_bid = numeric_kalshi_price(
        market.get("yes_bid_dollars"), market.get("yes_bid")
    )
    if yes_bid is not None:
        return max(0.0, min(1.0, 1.0 - yes_bid))
    return None


# =========================================================
# PROBABILIDAD ORIGINAL
# =========================================================

def estimated_probabilities(
    final_score, distance, seconds_left, mom3, mom5
):
    score = float(np.clip(final_score, -10, 10))
    up_prob = 50 + score * 4.2

    if mom3 > 0.04:
        up_prob += 3
    elif mom3 < -0.04:
        up_prob -= 3

    if mom5 > 0.06:
        up_prob += 2
    elif mom5 < -0.06:
        up_prob -= 2

    if (
        distance is not None
        and seconds_left is not None
        and seconds_left <= 180
    ):
        if distance > 0:
            up_prob += 3
        elif distance < 0:
            up_prob -= 3

    up_prob = float(np.clip(up_prob, 5, 95))
    return round(up_prob), round(100 - up_prob)


# =========================================================
# MOTOR ORIGINAL v4.6.1
# =========================================================

def _internal_impulse_context(one, price, atr, mom3, mom5, mom15, rvol):
    """Directional persistence / exhaustion in comparable ATR units.

    Informational internally; never imposes a permanent UP/DOWN lock.
    Percent momentum is converted to dollars before ATR normalization.
    Uses completed/current candle history, not fabricated price targets.
    """
    if not np.isfinite(price) or price <= 0 or not np.isfinite(atr) or atr <= 0:
        return {"up": 0.0, "down": 0.0, "exhaust_up": False,
                "exhaust_down": False, "reliable": False}
    close = one["close"].astype(float).tail(9).to_numpy()
    if len(close) < 7 or not np.all(np.isfinite(close)):
        return {"up": 0.0, "down": 0.0, "exhaust_up": False,
                "exhaust_down": False, "reliable": False}
    changes = np.diff(close)
    # Directional efficiency: net movement divided by total absolute movement.
    travel = float(np.sum(np.abs(changes[-5:])))
    efficiency = abs(float(close[-1] - close[-6])) / max(travel, 1e-8)
    recent = float(np.sum(changes[-2:])) / atr
    previous = float(np.sum(changes[-5:-2])) / atr
    m3 = float(np.clip(price * mom3 / 100.0 / atr, -3, 3))
    m5 = float(np.clip(price * mom5 / 100.0 / atr, -3, 3))
    m15 = float(np.clip(price * mom15 / 100.0 / atr, -3, 3))
    volume = float(np.clip(rvol, 0, 3)) if np.isfinite(rvol) else 1.0
    # No invented dollar target: these are dimensionless internal strengths.
    trend = .48 * m3 + .32 * m5 + .20 * m15
    strength = float(np.clip(trend * (.75 + .25 * efficiency) *
                             (.90 + .10 * min(volume, 1.5)), -3, 3))
    exhaust_up = (previous > .35 and recent < -.10) or (m5 > .35 and m3 < -.12)
    exhaust_down = (previous < -.35 and recent > .10) or (m5 < -.35 and m3 > .12)
    return {"up": max(0., strength), "down": max(0., -strength),
            "exhaust_up": bool(exhaust_up), "exhaust_down": bool(exhaust_down),
            "reliable": True, "efficiency": round(float(efficiency), 3),
            "recent_atr": round(recent, 3)}


def _official_current_direction(df, atr, whale=None):
    """Recognize a current turn before slow EMAs/MACD realign.

    This is a direction route, not a mandatory first-entry gate. Use genuine
    recent candles and, when available from the same venue, recent trades.
    Do not mix Kalshi's index price into Coinbase/Kraken OHLC.
    """
    result = {"direction": None, "basis": None, "strength_atr": 0.0}
    if df is None or len(df) < 3 or not np.isfinite(atr) or atr <= 0:
        return result
    last = df.iloc[-1]
    a, b, c = (float(v) for v in df["close"].iloc[-3:])
    op = float(last["open"])
    if not all(np.isfinite(v) for v in (a, b, c, op)):
        return result
    body = (c-op)/atr
    latest = (c-b)/atr
    previous = (b-a)/atr

    # The trade path contains real executions from Coinbase in the last 10s.
    # Never mix it with Kraken candles or use the closing reader's micro tape.
    trades = []
    if df.attrs.get("candle_source") == "COINBASE" and isinstance(whale, dict):
        for value in (whale.get("trade_price_path") or []):
            n = _plan_number(value)
            if n is not None and n > 0:
                trades.append(n)
    trade_move = 0.0
    trade_direction = None
    if len(trades) >= 4:
        half = len(trades)//2
        trade_move = (float(np.median(trades[half:])) -
                      float(np.median(trades[:half])))/atr
        # A sustained move across the sampled executions, not one price spike.
        end_move = (trades[-1]-trades[0])/atr
        if trade_move >= .15 and end_move > 0:
            trade_direction = "UP"
        elif trade_move <= -.15 and end_move < 0:
            trade_direction = "DOWN"

    # A fresh move confirmed by the real order flow can precede a candle
    # refresh. It takes priority over the older candle pattern.
    if trade_direction and whale.get("flow_direction") == trade_direction:
        return {"direction":trade_direction, "basis":"OPERACIONES + FLUJO ACTUAL",
                "strength_atr":float(abs(trade_move))}

    for side, sign in (("UP",1), ("DOWN",-1)):
        current = sign*body >= .12 and sign*latest >= .18
        continuation = sign*previous > 0 and sign*(previous+latest) >= .35
        strong_turn = sign*body >= .55 and sign*latest >= .45
        live_confirms = trade_direction == side
        # A contrary live trade trend is fresher than the current candle.
        if (current and (continuation or strong_turn or live_confirms)
                and trade_direction in (None, side)):
            return {"direction":side,
                    "basis":"VELA + OPERACIONES ACTUALES" if live_confirms else "VELAS RECIENTES",
                    "strength_atr":float(max(abs(latest), abs(trade_move)))}
    return result


def _round_settlement_projection(df, price, target, atr, seconds_left,
                                 round_close_time=None, observed_at=None, whale=None,
                                 price_source=None, kalshi_points=None, sample_ts=None):
    """Project settlement exclusively from real Kalshi BTC observations.

    The target, current price, historical path, realized volatility and
    directional drift all refer to the same index in this exact round.
    Coinbase candles/ATR/flow remain inputs for independent panels only.
    No support-percent threshold is used to choose a direction.
    """
    result = {"direction":None,"valid":False,"source":"KALSHI LIVE",
              "margin":None,"score":0.0,"round_rate":0.0,"recent_rate":0.0,
              "projected_drift":0.0,"sample_count":0,"round_span_seconds":0.0}
    seconds = _plan_number(seconds_left)
    px = _plan_number(price)
    strike = _plan_number(target)
    stamp = _plan_number(sample_ts)
    if (price_source!="KALSHI LIVE" or seconds is None or seconds<=0
            or px is None or strike is None or stamp is None):
        return result
    now = pd.Timestamp(observed_at or datetime.now(timezone.utc))
    now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
    end = pd.to_datetime(round_close_time,utc=True,errors="coerce")
    if pd.isna(end):
        return result
    end_ts = float(end.timestamp())
    start_ts = end_ts-900.0
    if (not start_ts<=stamp<end_ts or now.timestamp()>=end_ts
            or not -5<=now.timestamp()-stamp<=LIVE_PRICE_MAX_AGE):
        return result
    horizon = min(seconds,(end-now).total_seconds())/60.0
    if horizon<=0:
        return result

    # Keep original timestamps, reject out-of-round and future data, dedupe.
    actual={}
    for pair in kalshi_points or []:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2:
            continue
        t,v=(_plan_number(z) for z in pair)
        if t is not None and v is not None and start_ts<=t<=stamp and 10000<v<1000000:
            actual[t]=v
    actual[stamp]=px
    ordered=sorted(actual.items())
    if len(ordered)<2:
        return result

    # One real observation per five-second bucket prevents bursty polling
    # from overweighting one move. Preserve the actual first and last.
    buckets={}
    for t,v in ordered:
        buckets[int((t-start_ts)//5)]=(t,v)
    sampled=sorted(dict([ordered[0],*buckets.values(),ordered[-1]]).items())
    ts=np.asarray([t for t,_ in sampled],dtype=float)
    values=np.asarray([v for _,v in sampled],dtype=float)
    span=float(ts[-1]-ts[0])
    if span<=0:
        return result
    x=(ts-ts[0])/60.0

    def slope(mask):
        t=x[mask]; v=values[mask]
        if len(t)<2:
            return 0.0
        centered=t-t.mean()
        denominator=float(np.dot(centered,centered))
        if denominator<=0:
            return 0.0
        return float(np.dot(centered,v-v.mean())/denominator)

    round_rate=slope(np.ones(len(x),dtype=bool))
    recent_mask=ts>=ts[-1]-45.0
    recent_rate=slope(recent_mask) if recent_mask.sum()>=2 else round_rate
    fast_mask=ts>=ts[-1]-15.0
    fast_rate=slope(fast_mask) if fast_mask.sum()>=2 else recent_rate
    # Robust multi-window evidence. A single burst must not dominate the
    # settlement forecast; disagreement shrinks the estimated drift.
    windows = [fast_rate, recent_rate, round_rate]
    local_rate = float(np.median(windows))
    agreement = abs(sum(windows))/max(sum(abs(v) for v in windows), 1e-9)
    coverage = min(1.0, span/60.0)
    travel = float(np.abs(np.diff(values)).sum())
    efficiency = abs(float(values[-1]-values[0]))/max(travel, 1e-9)
    # When the latest movement opposes the earlier trend, use the latest
    # direction but shrink its extrapolation instead of chasing the reversal.
    if fast_rate*local_rate < 0:
        local_rate = fast_rate
        agreement *= .5
    rate = local_rate*coverage*agreement*efficiency

    # 1-minute realized movement scale from the same Kalshi observations.
    # A nonzero numerical floor is needed for a flat market, not an entry gate.
    dx=np.diff(values)
    elapsed_minutes=max(span/60.0,1/60.0)
    realized=float(np.sqrt(np.dot(dx,dx)/elapsed_minutes))
    range_scale=float((values.max()-values.min())/np.sqrt(elapsed_minutes))
    # The current index price supplies a small volatility floor so a nearly
    # flat early minute does not imply certainty for the next 14 minutes.
    scale=max(realized,range_scale,px*.0005,1.0)
    # Momentum is transient: do not project it farther than the observed
    # history, one minute, or the time actually remaining. This replaces
    # the earlier sqrt(horizon) multiplier that inflated the first-minute
    # trend up to almost four minutes.
    effective_horizon=min(horizon,span/60.0,1.0)
    # Shrink trend continuation when the remaining horizon is much longer
    # than the observed path. Bound drift by observed realized movement.
    reliability = span/60.0 / max(span/60.0 + horizon, 1e-9)
    drift=float(np.clip(rate*effective_horizon*reliability,-scale,scale))
    # Actual short-horizon movement scale for the active-signal reversal
    # decision, independent of the displayed support percentage.
    # It contracts as settlement approaches and does not gate first entries.
    recent_noise_mask=ts>=ts[-1]-60.0
    noise_t=ts[recent_noise_mask]
    noise_p=values[recent_noise_mask]
    if len(noise_t)>=2 and noise_t[-1]>noise_t[0]:
        noise_dx=np.diff(noise_p)
        noise_span=(noise_t[-1]-noise_t[0])/60.0
        recent_movement=float(np.sqrt(np.dot(noise_dx,noise_dx)/noise_span))
    else:
        recent_movement=realized
    reversal_noise_band=float(recent_movement*np.sqrt(min(horizon,.5)))
    distance=float(px-strike)
    margin=float(distance+drift)
    uncertainty=max(scale*np.sqrt(max(horizon,1/60)),1.0)
    score=float(margin/uncertainty)
    side="UP" if margin>0 else "DOWN" if margin<0 else None
    result.update(direction=side,valid=True,margin=margin,score=score,
                  round_rate=float(round_rate),recent_rate=float(recent_rate),
                  fast_rate=float(fast_rate),local_rate=float(local_rate),
                  reversal_noise_band=reversal_noise_band,
                  projected_drift=drift,trend_agreement=float(agreement),path_efficiency=float(efficiency),forecast_reliability=float(reliability),sample_count=int(len(sampled)),
                  raw_sample_count=int(len(ordered)),round_span_seconds=span,
                  current_distance=distance,observed_at_ts=float(stamp),
                  first_observation_ts=float(ts[0]),observed_seconds=float(stamp-start_ts),
                  realized_scale=float(scale),effective_horizon=float(effective_horizon),
                  sampled_points=[[float(t),float(v)] for t,v in sampled])
    return result


def _entry_route_checks(sig, seconds_left):
    """Evaluate both sides from the same evidence; shared by engine and UI."""
    if isinstance(sig,dict) and "round_projection_internal" in sig:
        projection = sig.get("round_projection_internal") or {}
        valid = sig.get("data_valid") is not False and projection.get("valid") is True
        sides={}
        for side in ("UP","DOWN"):
            checks=[("Precios reales de Kalshi en esta ronda",valid),
                    ("Proyección de cierre a favor",valid and projection.get("direction")==side)]
            sides[side]=[{"name":"PROYECCIÓN DE RONDA","checks":checks,
                          "met":sum(bool(ok) for _,ok in checks),"total":len(checks),
                          "complete":all(bool(ok) for _,ok in checks)}]
        return {"valid":valid,"sides":sides,"noise_ok":True}
    required = ("rsi", "rsi3", "rsi5", "adx", "vwap_atr", "macd1", "macd3",
                "vol_ratio", "mom3", "mom5", "target_atr", "price_ema9_atr")
    if sig.get("data_valid") is False or any(_plan_number(sig.get(k)) is None for k in required):
        return {"valid":False, "sides":{}, "noise_ok":False}
    r1,r3,r5,adx,vw,m1,m3,vol,mom,mom5,cushion,live_ema = (float(sig[k]) for k in required)
    d3,d5 = sig.get("trend3"), sig.get("trend5")
    impulse = sig.get("impulse_internal") or {}
    projection = sig.get("round_projection_internal") or {}
    noise_ok = not (abs(vw)<.18 and (sig.get("distance") is None or abs(cushion)<.22) and adx<20)
    sides = {}
    for side,sign,other in (("UP",1,"DOWN"),("DOWN",-1,"UP")):
        up = sign == 1
        exhausted = bool(impulse.get("exhaust_up" if up else "exhaust_down"))
        strength = float(impulse.get("up" if up else "down", 0))
        reliable = bool(impulse.get("reliable"))
        current = [
            ("EMA de 1 minuto y precio actual a favor", sig.get("ema") == ("BULL" if up else "BEAR") and live_ema*sign>0),
            ("RSI y momentum actuales a favor", (r1>=53 if up else r1<=47) and mom*sign>=.025),
            ("MACD de 1 minuto y VWAP a favor", m1*sign>0 and vw*sign>=.03),
            ("Impulso actual sin agotamiento detectado", not exhausted),
        ]
        early_five = d5 != other or (reliable and strength>=.75 and mom*sign>.04 and vol>=.9)
        rsi_vwap = (r1>=52 and vw>=.05) if up else (r1<=48 and vw<=-.05)
        routes = [
            ("IMPULSO ACTUAL", current),
            ("TENDENCIA ALINEADA", [
                ("Tendencias de 3 y 5 minutos a favor", d3==side and d5==side),
                ("Fuerza de tendencia o RSI suficientes", adx>=20 or ((r3>=52 and r5>=50) if up else (r3<=48 and r5<=50))),
                ("VWAP y momentum actual respaldan la tendencia", (vw>-.15 if up else vw<.15) and mom*sign>=.012),
                ("Sin agotamiento detectado", not exhausted),
            ]),
            ("TEMPRANA", [
                ("MACD de 3 minutos a favor", m3*sign>0),
                ("RSI de 1 minuto y VWAP a favor", rsi_vwap),
                ("Momentum de 3 minutos a favor", mom*sign>.015),
                ("Contexto de 5 minutos respaldado o superado por fuerza actual", early_five),
                ("Sin agotamiento detectado", not exhausted),
            ]),
            ("TEMPRANA ACELERADA", [
                ("MACD y momentum a favor", m3*sign>0 and mom*sign>.015),
                ("Contexto de 5 minutos no contrario", d5!=other),
                ("Impulso fuerte con volumen y ADX", reliable and strength>=.65 and adx>=20 and vol>=.8),
                ("Sin agotamiento detectado", not exhausted),
            ]),
            ("GIRO TEMPRANO", [
                ("MACD y momentum respaldan el giro", m3*sign>0 and mom*sign>.04),
                ("RSI de 1 y 3 minutos respaldan el giro", (r1>=54 and r3>=50) if up else (r1<=46 and r3<=50)),
                ("VWAP y distancia suficientes", vw*sign>=.08 and abs(cushion)>=.30),
                ("Impulso y volumen suficientes", reliable and strength>=.70 and vol>=.9),
                ("Sin agotamiento detectado", not exhausted),
            ]),
        ]
        flow = sig.get("flow_context_internal") or {}
        flow_ok = flow.get("direction")==side and flow.get("valid",False)
        routes.append(("FLUJO + IMPULSO", [
            ("Flujo agresor significativo a favor", flow_ok),
            ("RSI, MACD y precio actuales a favor", (r1>=50 if up else r1<=50) and m1*sign>0 and live_ema*sign>0),
            ("Momentum y VWAP a favor", mom*sign>=.012 and vw*sign>=-.04),
            ("Contexto contrario corroborado por momentum", d5!=other or (mom5*sign>=.025 and abs(mom)>=.025)),
            ("Impulso fiable sin agotamiento", reliable and not exhausted),
        ]))
        target_ok = True
        if sig.get("distance") is not None and seconds_left is not None:
            remaining = float(np.clip(seconds_left,0,900))
            weight = .12+.88*(1-remaining/900)**1.6
            tolerance = 1.8-1.4*weight
            if -sign*cushion>tolerance:
                target_ok = (reliable and strength>=.75 and mom*sign>.04 and not exhausted
                             and (all(ok for _,ok in current) or d3==side or d5==side))
        # Official direction: one settlement projection, not competing
        # routes that may authorize the opposite of the same score.
        projection_checks = [
            ("Datos de la ronda actual", bool(projection.get("valid"))),
            ("Proyección de cierre a favor", projection.get("direction")==side),
        ]
        sides[side] = [{"name":"PROYECCIÓN DE RONDA","checks":projection_checks,
                        "met":sum(bool(ok) for _,ok in projection_checks),
                        "total":len(projection_checks),
                        "complete":all(bool(ok) for _,ok in projection_checks)}]
        # Older records without the forecast can still display the legacy
        # checks. Live records show only the route actually used.
        for name,checks in (routes if "round_projection_internal" not in sig else []):
            checks = checks+[("Fuera de la zona de ruido",noise_ok),
                            ("Distancia al target y tiempo respaldan la dirección",target_ok)]
            sides[side].append({"name":name,"checks":checks,"met":sum(bool(ok) for _,ok in checks),
                                "total":len(checks),"complete":all(bool(ok) for _,ok in checks)})
    return {"valid":True,"sides":sides,"noise_ok":noise_ok}




def _structure_context(df, price, atr, rvol):
    """Same previous-20-candle levels used by the chart; no look-ahead.

    Distinguish confirmed breaks from rejection, rather than treating every
    touch of a level as a reversal. ATR scales the comparison to volatility.
    """
    candles = df.tail(22)
    if len(candles) < 21:
        return {"available": False, "support": None, "resistance": None,
                "up_blocked": False, "down_blocked": False, "event": "INSUFFICIENT_DATA"}
    prior = candles.iloc[-21:-1]
    last = candles.iloc[-1]
    support = float(prior["low"].min())
    resistance = float(prior["high"].max())
    op, hi, lo, close = (float(last[k]) for k in ("open", "high", "low", "close"))
    span = max(hi-lo, 1e-9)
    body = abs(close-op)
    upper_wick = hi-max(op, close)
    lower_wick = min(op, close)-lo
    # Rejection requires a level test and a meaningful counter-direction candle.
    rejection_up = (hi >= resistance and close < resistance and close < op
                    and upper_wick >= body * 0.7 and upper_wick/span >= .25)
    rejection_down = (lo <= support and close > support and close > op
                      and lower_wick >= body * 0.7 and lower_wick/span >= .25)
    # Confirmed continuation requires closing beyond the level with a body
    # in the breakout direction and volume or a meaningful ATR-sized body.
    break_up = (close > resistance and close > op and
                (rvol >= 1.15 or body >= atr*.45))
    break_down = (close < support and close < op and
                  (rvol >= 1.15 or body >= atr*.45))
    # Near a boundary without breakout confirmation, do not chase into it
    # when the last candle is already turning against the proposed entry.
    near_resistance = 0 <= resistance-price <= atr*.45
    near_support = 0 <= price-support <= atr*.45
    up_blocked = bool(rejection_up or (near_resistance and close < op and not break_up))
    down_blocked = bool(rejection_down or (near_support and close > op and not break_down))
    event = ("RESISTANCE_REJECTION" if rejection_up else
             "SUPPORT_REJECTION" if rejection_down else
             "BREAKOUT_UP" if break_up else "BREAKOUT_DOWN" if break_down else
             "NEAR_RESISTANCE" if near_resistance else
             "NEAR_SUPPORT" if near_support else "NONE")
    return {"available": True, "support": support, "resistance": resistance,
            "up_blocked": up_blocked, "down_blocked": down_blocked,
            "break_up": bool(break_up), "break_down": bool(break_down),
            "event": event}



def _level_decision_context(df, price, atr, seconds_left, target, mom3, rsi, rvol, whale):
    """Unified price-structure decision for the OFFICIAL signal only.

    Look for repeatedly tested zones, current rejection/continuation, and the
    remaining time relative to target distance. No fixed BTC dollar limits.
    """
    ctx = {"event":"NONE", "veto":None, "reversal":None,
           "support":None, "resistance":None, "breakout":None}
    if len(df) < 26 or not np.isfinite(atr) or atr <= 0:
        return ctx
    past = df.iloc[-65:-3]
    recent = df.iloc[-3:]
    if len(past) < 20:
        return ctx
    support = float(past["low"].min())
    resistance = float(past["high"].max())
    tol = float(atr) * .40
    upper_tests = int((past["high"] >= resistance-tol).sum())
    lower_tests = int((past["low"] <= support+tol).sum())
    latest = recent.iloc[-1]
    previous = recent.iloc[-2]
    close = float(latest["close"])
    prev_close = float(previous["close"])
    op = float(latest["open"])
    hi = float(latest["high"])
    lo = float(latest["low"])
    volume_ok = bool(rvol >= 1.05)
    whale = whale if isinstance(whale,dict) else {}
    buy = float(whale.get("buy30") or 0)
    sell = float(whale.get("sell30") or 0)
    bearish_pressure = mom3 < 0 and (rsi < 52 or sell > buy)
    bullish_pressure = mom3 > 0 and (rsi > 48 or buy > sell)
    # Breakout confirmation uses direction, continuation and volume/impulse.
    breakout_up = (close > resistance+tol and prev_close > resistance
                   and close >= prev_close and (volume_ok or mom3 > .04))
    breakout_down = (close < support-tol and prev_close < support
                     and close <= prev_close and (volume_ok or mom3 < -.04))
    ctx.update(support=support,resistance=resistance,
               resistance_tests=upper_tests,support_tests=lower_tests)
    if breakout_up:
        ctx.update(event="BREAKOUT_UP",breakout="UP")
        return ctx
    if breakout_down:
        ctx.update(event="BREAKOUT_DOWN",breakout="DOWN")
        return ctx
    # A rejection may begin with a wick, but requires a counter-move.
    rejected_resistance = (upper_tests >= 2
        and float(recent["high"].max()) >= resistance-tol
        and close < resistance and close < prev_close and bearish_pressure)
    rejected_support = (lower_tests >= 2
        and float(recent["low"].min()) <= support+tol
        and close > support and close > prev_close and bullish_pressure)
    if rejected_resistance:
        ctx.update(event="RESISTANCE_REJECTION",veto="UP",reversal="DOWN")
    elif rejected_support:
        ctx.update(event="SUPPORT_REJECTION",veto="DOWN",reversal="UP")
    else:
        # At an established boundary, don't chase an old trend into a new
        # counter-direction candle; no automatic opposite signal.
        if upper_tests >= 2 and resistance-tol <= price <= resistance+tol and close < op:
            ctx.update(event="RESISTANCE_WARNING",veto="UP")
        elif lower_tests >= 2 and support-tol <= price <= support+tol and close > op:
            ctx.update(event="SUPPORT_WARNING",veto="DOWN")
    # Close to settlement, countertrend calls need plausible target crossing.
    # Use observed recent volatility, not a fixed dollar or seconds cutoff.
    if ctx["reversal"] and seconds_left is not None and target is not None:
        seconds = max(0.,float(seconds_left))
        recent_speed = float(recent["close"].diff().abs().dropna().mean()) / 60.
        travel = max(recent_speed, float(atr)/60.*.35) * seconds
        distance = float(price)-float(target)
        required = max(0.,distance) if ctx["reversal"]=="DOWN" else max(0.,-distance)
        if seconds <= 0 or required > travel:
            ctx["reversal"] = None
            ctx["event"] += "_TARGET_UNREACHABLE"
    return ctx


def _opening_level_gate(df, price, atr, rvol, target=None):
    """Opening protection based on the SAME previous 20 candles as the chart.

    Block chasing a boundary, not a confirmed counter-direction rejection.
    A verified break can authorize continuation. This is an opening-entry
    gate, not a prohibition throughout the entire round.
    """
    result = {"blocked": ["UP", "DOWN"], "reason": "LEVEL_DATA_INSUFFICIENT",
              "support": None, "resistance": None,
              "break_up": False, "break_down": False}
    if (df is None or len(df) < 21 or price is None or target is None
            or not np.isfinite(float(price)) or not np.isfinite(float(target))
            or not np.isfinite(float(atr)) or float(atr) <= 0):
        return result
    ctx = _structure_context(df, float(price), float(atr), rvol)
    if not ctx.get("available"):
        return result
    support, resistance = ctx["support"], ctx["resistance"]
    width = float(atr) * .65
    near_support = abs(float(target)-support) <= width
    near_resistance = abs(float(target)-resistance) <= width
    blocked = []
    if near_resistance and not ctx["break_up"]:
        blocked.append("UP")
    if near_support and not ctx["break_down"]:
        blocked.append("DOWN")
    # When the target is clear, a live approach to the boundary also requires
    # rejection/breakout evidence before chasing through the level.
    if abs(float(price)-resistance) <= width and not ctx["break_up"]:
        blocked.append("UP")
    if abs(float(price)-support) <= width and not ctx["break_down"]:
        blocked.append("DOWN")
    result.update(blocked=list(dict.fromkeys(blocked)),
                  reason="OPENING_LEVEL_CAUTION" if blocked else "NONE",
                  support=support, resistance=resistance,
                  break_up=ctx["break_up"], break_down=ctx["break_down"])
    return result


def _signal_engine_without_trace(df, target, seconds_left, live_price=None, whale=None,
                                 round_close_time=None, observed_at=None, price_source=None,
                                 kalshi_points=None,sample_ts=None):
    one=add_indicators(df); three=_resample_indicators(df,3); five=_resample_indicators(df,5)
    l1,l3,l5=one.iloc[-1],three.iloc[-1],five.iloc[-1]
    candle_price=float(l1["close"]); price=float(live_price) if live_price is not None else candle_price
    def direction(row):
        bull=(row["ema9"]>row["ema21"] and row["macd_hist"]>=0 and row["plus_di"]>=row["minus_di"])
        bear=(row["ema9"]<row["ema21"] and row["macd_hist"]<=0 and row["minus_di"]>=row["plus_di"])
        return "UP" if bull else "DOWN" if bear else "NEUTRAL"
    d3,d5=direction(l3),direction(l5); aligned=d3 if d3==d5 and d3!="NEUTRAL" else "NEUTRAL"
    atr=float(l1["atr"]) if pd.notna(l1["atr"]) and l1["atr"]>0 else max(price*.0005,1)
    distance=(price-target) if target is not None else None; distance_pct=(distance/target*100) if target else None
    target_atr=(distance/atr) if distance is not None else 0.0
    vwap=float(l1["vwap"]) if pd.notna(l1["vwap"]) else price; vwap_atr=(price-vwap)/atr
    adx5=float(l5["adx"]) if pd.notna(l5["adx"]) else 0.0; rsi1=float(l1["rsi"]); rsi3=float(l3["rsi"]); rsi5=float(l5["rsi"])
    rvol=float(l1["vol_ratio"]) if pd.notna(l1["vol_ratio"]) else 1.0
    mom3=float(l1["mom3"]) if pd.notna(l1["mom3"]) else 0.0; mom5=float(l1["mom5"]) if pd.notna(l1["mom5"]) else 0.0; mom15=float(l1["mom15"]) if pd.notna(l1["mom15"]) else 0.0
    trend_strong=adx5>=20; near_noise=abs(vwap_atr)<0.18 and (distance is None or abs(target_atr)<0.22)
    impulse = _internal_impulse_context(one, price, atr, mom3, mom5, mom15, rvol)
    recent_direction = _official_current_direction(df, atr, whale)
    projection = _round_settlement_projection(df,price,target,atr,seconds_left,
                                               round_close_time,observed_at,whale,price_source,
                                               kalshi_points,sample_ts)
    # Evaluate all routes for both directions before choosing any candidate.
    flow_side = (whale or {}).get("flow_direction") if isinstance(whale,dict) else None
    flow_context = {"direction":flow_side, "valid":False}
    if isinstance(whale,dict):
        flow_context["valid"] = (flow_side in ("UP","DOWN") and
            float(whale.get("buy30") or 0)+float(whale.get("sell30") or 0)>=500_000 and
            float(whale.get("flow_strength") or 0)>=.20)
    route_input = {"rsi":rsi1,"rsi3":rsi3,"rsi5":rsi5,"adx":adx5,"vwap_atr":vwap_atr,
        "macd1":float(l1["macd_hist"]),"macd3":float(l3["macd_hist"]),"vol_ratio":rvol,
        "mom3":mom3,"mom5":mom5,"target_atr":target_atr,"distance":distance,
        "price_ema9_atr":(price-float(l1["ema9"]))/atr,
        "ema":"BULL" if l1["ema9"]>l1["ema21"] else "BEAR",
        "trend3":d3,"trend5":d5,"impulse_internal":impulse,"flow_context_internal":flow_context,
        "recent_direction_internal":recent_direction,"round_projection_internal":projection}
    route_view = _entry_route_checks(route_input, seconds_left)
    eligible = {side:[route for route in route_view["sides"].get(side,[])
                      if route["complete"] and route["name"]=="PROYECCIÓN DE RONDA"]
                for side in ("UP","DOWN")}
    # Preserve the existing chart and technical context independently.
    # The Coinbase/Kraken levels cannot authorize or veto an index forecast
    # based on another price source. The official route is determined solely
    # by the timestamped Kalshi projection above.
    structure = _structure_context(df,price,atr,rvol)
    structure["level_decision"] = _level_decision_context(
        df,price,atr,seconds_left,target,mom3,rsi1,rvol,whale)
    structure["chart_opening_level_gate"] = _opening_level_gate(df,price,atr,rvol,target)
    structure["opening_level_gate"] = {"blocked":[],"reason":"KALSHI_SAME_SOURCE"}
    choices = [side for side in ("UP","DOWN") if eligible[side]]
    candidate = choices[0] if len(choices)==1 else None
    quality = "PROYECCIÓN DE RONDA" if candidate else "SIN CONFIRMACIÓN"
    flow_support = {"used":quality=="FLUJO + IMPULSO", "direction":flow_side if flow_context["valid"] else None,
                    "reason":"FLUJO CORROBORADO" if quality=="FLUJO + IMPULSO" else "CONTEXTO"}
    # Compatibility score: descriptive evidence for existing UI/closing reader; no longer gates entries at +/-4.
    evidence=(1 if d3=="UP" else -1 if d3=="DOWN" else 0)+(1.5 if d5=="UP" else -1.5 if d5=="DOWN" else 0)+(0.75 if l3["macd_hist"]>0 else -0.75)+(0.75 if l5["plus_di"]>l5["minus_di"] else -0.75)+float(np.clip(target_atr,-2,2))
    # Closing support adapts continuously; it is NOT a calibrated win probability.
    if seconds_left is not None and 0 < seconds_left <= 180 and distance is not None:
        weight = .35 + .35 * (180 - seconds_left) / 180
        evidence = (1-weight)*evidence + weight*float(np.clip(target_atr, -2, 2))*3
    projected_score = float(projection["score"]) if projection["valid"] else 0.0
    up_probability = int(round(50+45*np.tanh(projected_score)))
    down_probability = 100-up_probability
    official_score = (up_probability-50)/7.0
    momentum="ALCISTA" if aligned=="UP" else "BAJISTA" if aligned=="DOWN" else "NEUTRAL"
    return {"price":price,"candle_price":candle_price,"rsi":rsi1,"rsi3":rsi3,"rsi5":rsi5,"mom3":mom3,"mom5":mom5,"mom15":mom15,"vol_ratio":rvol,"ema":"BULL" if l1["ema9"]>l1["ema21"] else "BEAR","technical_score":evidence,"target_score":target_atr,"final_score":official_score,"distance":distance,"distance_pct":distance_pct,"momentum":momentum,"up_probability":round(up_probability),"down_probability":round(down_probability),"candidate":candidate,"quality":quality,"trend3":d3,"trend5":d5,"adx":adx5,"plus_di":float(l5["plus_di"]),"minus_di":float(l5["minus_di"]),"macd3":float(l3["macd_hist"]),"macd5":float(l5["macd_hist"]),"atr":atr,"vwap":vwap,"vwap_atr":vwap_atr,"target_atr":target_atr,"impulse_internal":impulse,"recent_direction_internal":recent_direction,"round_projection_internal":projection,"entry_route_internal":quality,"flow_support_internal":flow_support,"flow_context_internal":flow_context,"structure_internal":structure,"macd1":float(l1["macd_hist"]),"price_ema9_atr":(price-float(l1["ema9"]))/atr}


def build_presignal(sig, seconds_left):
    """Round-local forecast; correlated candle indicators do not vote repeatedly.

    Support is a model score, not a calibrated probability of winning.
    """
    projection = sig.get("round_projection_internal") or {}
    if not projection.get("valid") or projection.get("source") != "KALSHI LIVE":
        return {"direction":"NEUTRAL", "percent":50, "bull":0.0, "bear":0.0}
    # Use the same index as settlement. Historical candle trends are not
    # independent evidence of a new round's direction.
    margin = float(projection.get("margin") or 0.0)
    score = float(projection.get("score") or 0.0)
    if not np.isfinite(margin) or not np.isfinite(score) or margin == 0:
        return {"direction":"NEUTRAL", "percent":50, "bull":0.0, "bear":0.0}
    # Abstain when the projected margin is indistinguishable from observed
    # short-term noise. Scale the band with remaining time, not support %.
    scale = float(projection.get("realized_scale") or 0.0)
    noise = float(projection.get("reversal_noise_band") or 0.0)
    span = float(projection.get("round_span_seconds") or 0.0)
    horizon = max(float(seconds_left or 0.0), 0.0) / 60.0
    band = max(noise, scale * np.sqrt(min(horizon, 0.5)))
    if (not np.isfinite(band) or span <= 0 or abs(margin) <= band):
        return {"direction":"NEUTRAL", "percent":50, "bull":0.0, "bear":0.0}
    up = float(0.5 + 0.5 * np.tanh(score))
    direction = "UP" if margin > 0 else "DOWN"
    percent = int(round(100 * (up if direction == "UP" else 1-up)))
    return {"direction":direction, "percent":percent, "bull":up, "bear":1-up}


def entry_quality(price, seconds_left):
    if price is None:
        return "PRECIO NO DISPONIBLE", "#94a3b8"
    if price <= 0.60:
        return "BUENA", "#00dfb5"
    if price <= 0.70:
        return "PRECAUCIÓN", "#fbbf24"
    return "CARA", "#fb7185"


# =========================================================
# CONTROL DE RONDA — EL CEREBRO MANDA
# =========================================================

def _retention_assessment(state, signal):
    """Use the same evidence families as entry/reversal decisions."""
    side = state.get("active_direction")
    if side not in ("UP", "DOWN"):
        return 0, 0
    families = _direction_evidence(signal)
    return (sum(v == side for v in families.values()),
            sum(v != side for v in families.values()))


def _retention_supported(state, signal, seconds_left):
    """Partial weakening is not sufficient to withdraw an existing signal."""
    if seconds_left is None or seconds_left <= 0:
        return False
    support, _ = _retention_assessment(state, signal)
    return support >= 2


def _reset_withdrawal(state):
    state.update(withdraw_direction=None, withdraw_source=None, withdraw_count=0,
                 withdraw_since=None, withdraw_last_at=None, retention_warning=None)


def _review_active_retention(state, signal, seconds_left, now):
    """Clear the old warning during confirmation. The informational notice
    is refreshed afterwards using the actual confirmed side and forecast."""
    _reset_withdrawal(state)


def _update_projection_notice(state, signal, seconds_left):
    # El motor anterior ya no determina la señal ni sus avisos.
    state["retention_warning"] = None
    state["projection_notice"] = None
    state["notice_projection_side"] = None
    state["notice_projection_peak"] = None


def _direction_evidence(signal):
    """Independent evidence families; price relative to target is NOT a trend vote."""
    if not isinstance(signal, dict) or signal.get("data_valid") is False:
        return {}
    families = {}
    ema = signal.get("ema")
    if ema in ("BULL", "BEAR"):
        families["trend"] = "UP" if ema == "BULL" else "DOWN"
    # Short and medium trend belong to one family; disagreement abstains.
    trends = [signal.get(k) for k in ("trend3", "trend5")]
    trends = [v for v in trends if v in ("UP", "DOWN")]
    if trends and len(set(trends)) == 1:
        families["structure"] = trends[0]
    rsi = _plan_number(signal.get("rsi"))
    if rsi is not None and abs(rsi - 50) >= 3:
        families["oscillator"] = "UP" if rsi > 50 else "DOWN"
    momentum = [_plan_number(signal.get(k)) for k in ("mom3", "mom5")]
    momentum = [v for v in momentum if v is not None and v != 0]
    if momentum and all(v > 0 for v in momentum):
        families["momentum"] = "UP"
    elif momentum and all(v < 0 for v in momentum):
        families["momentum"] = "DOWN"
    return families


def _direction_consistent(candidate, signal, active=None):
    """Single policy for entry and reversal, using nonduplicated families.

    Reversal requires stronger consensus than first entry; a transient
    oscillation cannot override a previously confirmed signal.
    """
    if candidate not in ("UP", "DOWN"):
        return False
    if not isinstance(signal, dict) or signal.get("data_valid") is False:
        return False
    projection = signal.get("round_projection_internal")
    if isinstance(projection,dict):
        return (projection.get("valid") is True
                and projection.get("direction")==candidate
                and signal.get("entry_route_internal")=="PROYECCIÓN DE RONDA")
    families = _direction_evidence(signal)
    if len(families) < 3:
        return False
    agree = sum(v == candidate for v in families.values())
    oppose = len(families) - agree
    if active in ("UP", "DOWN") and active != candidate:
        return agree >= 3 and oppose == 0
    return agree >= 3 and agree > oppose


def _round_opening_crosscheck(state, candidate, signal, now):
    """Require fresh directional evidence before the first entry of this ticker.

    Old candles remain context, never sufficient evidence for an opening entry.
    Each live feed has a separate short tape. The confirmed first direction is fixed.
    """
    if state.get("first_direction") in ("UP", "DOWN"):
        state["opening_conflict"] = None
        return candidate
    def wait(reason):
        state["opening_conflict"] = reason
        return None
    if state.get("opening_gate_revision") != "fresh_first_entry_v1":
        state.update(opening_gate_revision="fresh_first_entry_v1", opening_live_tapes={})
    if not signal or signal.get("data_valid") is False:
        return wait("Esperando datos actuales para la primera señal")
    price = _plan_number(signal.get("price"))
    atr = _plan_number(signal.get("atr"))
    source = signal.get("price_source")
    if (price is None or price <= 0 or atr is None or atr <= 0
            or source not in ("COINBASE", "KALSHI LIVE")):
        return wait("Esperando precio en vivo para la primera señal")
    stamp = now.timestamp()
    tapes = state.setdefault("opening_live_tapes", {})
    tape = tapes.get(source, [])
    if tape and (stamp < tape[-1][0] or stamp-tape[-1][0] > LIVE_PRICE_MAX_AGE):
        tape = []
    tape = [x for x in tape if 0 <= stamp-x[0] <= 30]
    if not tape or stamp-tape[-1][0] >= SIGNAL_CONFIRM_INTERVAL:
        tape.append([stamp, price])
    tapes[source] = tape
    if candidate not in ("UP", "DOWN"):
        return wait("Analizando fuerza actual antes de la primera señal")
    if len(tape) < 3 or tape[-1][0]-tape[0][0] < 6:
        return wait("Observando movimiento actual antes de la primera señal")
    prices = [float(x[1]) for x in tape]
    sign = 1 if candidate == "UP" else -1
    split = len(prices)//2
    net = sign*(prices[-1]-prices[0])
    recent = sign*(prices[-1]-prices[split])
    travel = sum(abs(y-x) for x,y in zip(prices,prices[1:]))
    efficiency = net/max(travel, 1e-8)
    minimum = max(2.0, .10*atr)
    latest = sign*(prices[-1]-prices[-2])
    if (net < minimum or recent < .5*minimum or efficiency < .60
            or latest < -.25*minimum):
        return wait("Sin fuerza actual suficiente para " + candidate)
    state["opening_conflict"] = None
    return candidate


def _confirmation_without_trace(state, candidate, market, seconds_left, now, signal=None):
    # La señal oficial refleja directamente la preseñal vigente.
    state.update(pending_direction=None, pending_count=0, pending_since=None,
                 pending_last_at=None, pending_price_source=None, opening_conflict=None)
    _reset_withdrawal(state)
    close_time = (market or {}).get("close_time")
    if close_time:
        end = pd.to_datetime(close_time, utc=True, errors="coerce")
        if pd.isna(end):
            candidate = None
        else:
            left = (end - pd.Timestamp(now)).total_seconds()
            seconds_left = left if seconds_left is None else min(left, seconds_left)
    if seconds_left is None or seconds_left <= 0 or not signal or signal.get("data_valid") is False:
        candidate = None
    elif candidate in ("UP", "DOWN"):
        candidate = (signal.get("presignal") or build_presignal(signal, seconds_left))["direction"]
    if candidate not in ("UP", "DOWN"):
        state.update(active_direction=None, active_since=None)
        return
    if state.get("active_direction") != candidate:
        state.update(active_direction=candidate, active_since=now)
    if state.get("first_direction") not in ("UP", "DOWN"):
        state.update(first_direction=candidate, first_signal_time=now,
                     first_signal_seconds=seconds_left,
                     first_signal_price=get_yes_ask(market) if candidate=="UP" else get_no_ask(market))


def _process_round_signal_without_coordinator(ticker, sig, market, seconds_left):
    now = datetime.now(timezone.utc)

    if ticker and ticker != "--" and st.session_state.active_ticker != ticker:
        previous_ticker = st.session_state.active_ticker
        if previous_ticker and previous_ticker in st.session_state.rounds:
            save_round_history(st.session_state.rounds.get(previous_ticker))
        st.session_state.active_ticker = ticker
        restored = load_round_state(ticker)
        st.session_state.rounds[ticker] = restored if restored is not None else new_round_state(ticker, seconds_left)
        st.session_state.micro_ticker = ticker
        st.session_state.micro_prices = []

    if not ticker or ticker == "--":
        return {
            "decision":"NO TRADE","signal":"SIN RONDA","icon":"•","color":"#fbbf24",
            "round_state":None,"reversal":False,"reversal_text":"","entry_price":None,
            "entry_quality":"SIN DATOS","entry_quality_color":"#94a3b8",
        }

    if ticker not in st.session_state.rounds:
        restored = load_round_state(ticker)
        st.session_state.rounds[ticker] = restored if restored is not None else new_round_state(ticker, seconds_left)

    state = st.session_state.rounds[ticker]
    restored_from_disk = bool(state.pop("_restored_from_disk", False))
    if sig.get("data_valid") is False:
        confirm_round_candidate(state, None, market, seconds_left, now, sig)
        save_round_state(state)
        return {
            "decision":"ESPERANDO", "signal":"SIN DATOS ACTUALES",
            "icon":"•", "color":"#38bdf8", "round_state":state,
            "reversal":False, "reversal_text":"", "entry_price":None,
            "entry_quality":"SIN DATOS", "entry_quality_color":"#94a3b8",
        }
    score = float(sig.get("final_score", 0.0))
    price = float(sig.get("price", 0.0))
    distance_now = sig.get("distance")
    if distance_now is not None:
        try:
            state["last_target"] = price - float(distance_now)
        except Exception:
            pass

    # Referencia exclusiva de pantalla: el trabajador no consume este delta.
    display_previous = st.session_state.setdefault("weakness_previous", {})
    previous_observation = display_previous.get(ticker, {})
    previous_live_price = previous_observation.get("price")
    state["previous_live_price"] = previous_live_price
    state["last_live_price"] = price
    price_change = price - previous_live_price if previous_live_price is not None else 0.0

    previous_score = float(previous_observation.get("score", score))
    display_previous.clear()
    display_previous[ticker] = {"price": price, "score": score}
    state["previous_score"] = previous_score
    state["last_score"] = score
    score_change = score - previous_score

    # La señal oficial usa la dirección vigente del indicador.
    candidate = sig.get("candidate")
    if restored_from_disk and candidate not in ("UP", "DOWN"):
        # No se mantiene una señal antigua ante una lectura neutral actual.
        pass
    confirm_round_candidate(state, candidate, market, seconds_left, now, sig)

    active = state.get("active_direction")
    reversal = False
    reversal_text = ""

    # The same warning computed after confirmation in both the background
    # worker and the screen. Do not reintroduce the old candle/UT warning.
    if active and state.get("retention_warning"):
        reversal = True
        reversal_text = state["retention_warning"]
    state["reversal_warning"] = reversal
    state["reversal_text"] = reversal_text

    if active == "UP":
        decision, signal, icon, color = "UP","SEÑAL UP","⬆","#00dfb5"
        current_entry_price = get_yes_ask(market)
    elif active == "DOWN":
        decision, signal, icon, color = "DOWN","SEÑAL DOWN","⬇","#e64b4b"
        current_entry_price = get_no_ask(market)
    else:
        decision, signal, icon, color = "ESPERANDO",(state.get("opening_conflict") or
            ("CONFIRMANDO " + state["pending_direction"] if state.get("pending_direction") in ("UP","DOWN") else "SIN CONFIRMACIÓN")),"•","#38bdf8"
        current_entry_price = None

    quality, quality_color = entry_quality(current_entry_price, seconds_left)
    save_round_state(state)
    if seconds_left is not None and seconds_left <= 0:
        save_round_history(state)
    return {
        "decision":decision,"signal":signal,"icon":icon,"color":color,
        "round_state":state,"reversal":reversal,"reversal_text":reversal_text,
        "entry_price":current_entry_price,"entry_quality":quality,
        "entry_quality_color":quality_color,
    }


# =========================================================
# REGISTRADOR AUTÓNOMO CONTINUO — SOLO HISTORIAL
# Sigue leyendo las rondas aunque no haya una sesión de Streamlit abierta,
# siempre que el proceso del servidor siga encendido.
# NO modifica el motor, la preseñal, el lector, ballenas ni la interfaz.
# =========================================================

BACKGROUND_RUN_SECONDS = 12 * 60 * 60
BACKGROUND_POLL_SECONDS = 2
BACKGROUND_DATA_REVISION = "continuous_history_presignal_v14"
_BACKGROUND_PRICE_SOURCE = threading.local()

def _background_get_btc_data():
    # Misma petición y misma comprobación de fechas para pantalla y fondo.
    return get_btc_data()

def _background_get_market():
    return get_kalshi_btc_market()

def _background_get_live_price(market):
    _BACKGROUND_PRICE_SOURCE.value = None
    try:
        if market:
            price = get_kalshi_live_btc(market)
            _BACKGROUND_PRICE_SOURCE.value = "KALSHI LIVE"
            return float(price)
    except Exception:
        pass
    response = requests.get(
        "https://api.exchange.coinbase.com/products/BTC-USD/ticker",
        headers={"User-Agent": "MacalyAlphaBot/4.6.1", "Cache-Control": "no-cache"},
        params={"_": int(datetime.now(timezone.utc).timestamp())},
        timeout=6,
    )
    response.raise_for_status()
    data = response.json()
    price = _valid_live_observation(data.get("price"), data.get("time"), "COINBASE")
    _BACKGROUND_PRICE_SOURCE.value = "COINBASE"
    return price

# =========================================================
# ALPHA AI SHADOW — observational only; NEVER alters UP/DOWN
# Stores one immutable decision-time snapshot per ticker.
# Training labels must come from official Kalshi settlement.
# =========================================================
SHADOW_AI_DB = "alpha_ai_shadow.db"
SHADOW_FEATURES = ("rsi", "rsi3", "rsi5", "mom3", "mom5", "mom15", "vol_ratio",
                   "technical_score", "target_score", "adx", "macd3", "macd5",
                   "atr", "vwap_atr", "target_atr", "distance_pct")

def _shadow_capture(ticker, sig, state, seconds_left):
    """Read-only capture of existing engine output; no signal writes or model inference."""
    if not ticker or not isinstance(sig, dict) or seconds_left is None:
        return
    try:
        remaining = float(seconds_left)
        if not 0 < remaining <= 900:
            return
        price = float(sig.get("price"))
        target = float(state.get("last_target"))
        if not np.isfinite(price) or not np.isfinite(target) or target <= 0:
            return
        def safe_float(value):
            try:
                number = float(value)
                return number if np.isfinite(number) else None
            except (TypeError, ValueError, OverflowError):
                return None
        features = {name: safe_float(sig.get(name)) for name in SHADOW_FEATURES}
        # Store the engine's original proposal so the training label evaluates
        # the proposal, not the AI-filtered display result.
        signal = sig.get("candidate_raw", sig.get("candidate"))
        if signal not in ("UP", "DOWN"):
            # Wait for the first actual proposal; otherwise a neutral first poll
            # would permanently occupy this ticker's one-snapshot slot.
            return
        with sqlite3.connect(SHADOW_AI_DB, timeout=3) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS snapshots (
                ticker TEXT PRIMARY KEY, observed_at TEXT NOT NULL,
                seconds_left REAL NOT NULL, btc_price REAL NOT NULL,
                target REAL NOT NULL, candidate TEXT, features_json TEXT NOT NULL)""")
            conn.execute("""INSERT INTO snapshots
                (ticker, observed_at, seconds_left, btc_price, target, candidate, features_json)
                VALUES (?,?,?,?,?,?,?)
                ON CONFLICT(ticker) DO UPDATE SET
                    observed_at=excluded.observed_at,
                    seconds_left=excluded.seconds_left,
                    btc_price=excluded.btc_price,
                    target=excluded.target,
                    candidate=excluded.candidate,
                    features_json=excluded.features_json
                WHERE snapshots.candidate IS NULL AND excluded.candidate IS NOT NULL""",
                (str(ticker), datetime.now(timezone.utc).isoformat(), remaining,
                 price, target, signal, json.dumps(features, allow_nan=False)))
    except (sqlite3.Error, TypeError, ValueError, OverflowError):
        return

def _background_update_state_without_coordinator(state, sig, market, seconds_left):
    now = datetime.now(timezone.utc)
    price = float(sig.get("price", 0.0))
    target = get_target_from_market(market)
    if target is not None:
        state["last_target"] = float(target)
    state["previous_live_price"] = state.get("last_live_price")
    state["last_live_price"] = price
    state["last_seconds_left"] = seconds_left
    state["previous_score"] = float(state.get("last_score", 0.0))
    state["last_score"] = float(sig.get("final_score", 0.0))
    confirm_round_candidate(state, sig.get("candidate"), market, seconds_left, now, sig)
    save_round_state(state)
    _shadow_capture(state.get("ticker"), sig, state, seconds_left)
    return state

def _background_history_loop(stop_event=None):
    flow_state = {}
    started = time.monotonic()
    active_ticker = None
    active_state = None
    while not (stop_event and stop_event.is_set()):
        try:
            market = _background_get_market()
            if not market:
                time.sleep(BACKGROUND_POLL_SECONDS); continue
            ticker = str(market.get("ticker") or "--")
            if ticker == "--":
                time.sleep(BACKGROUND_POLL_SECONDS); continue
            if active_ticker and ticker != active_ticker and active_state:
                save_round_history(active_state)
                active_state = None
            if ticker != active_ticker:
                active_ticker = ticker
                restored = load_round_state(ticker)
                if restored:
                    restored.pop("_restored_from_disk", None)
                active_state = restored or new_round_state(ticker, get_seconds_remaining(market))
            seconds_left = get_seconds_remaining(market)
            target = get_target_from_market(market)
            live_price = _background_get_live_price(market)
            btc_df = _background_get_btc_data()
            try:
                background_whale = get_coinbase_whale_flow(flow_state)
            except Exception:
                background_whale = None
            sig = build_signal(btc_df, target, seconds_left, live_price,
                               getattr(_BACKGROUND_PRICE_SOURCE, "value", None),
                               whale=background_whale,round_close_time=market.get("close_time"),
                               round_ticker=ticker)
            if stop_event and stop_event.is_set():
                break
            active_state = _background_update_state(active_state, sig, market, seconds_left)
            _shadow_capture(ticker, sig, active_state, seconds_left)
            if seconds_left is not None and seconds_left <= 0:
                save_round_history(active_state)
        except Exception as exc:
            print(f"[ALPHA HISTORY WORKER] {type(exc).__name__}: {exc}")
        if stop_event:
            stop_event.wait(BACKGROUND_POLL_SECONDS)
        else:
            time.sleep(BACKGROUND_POLL_SECONDS)

def _retire_history_workers():
    """Retira solo registradores propios; las versiones antiguas no tenían Event."""
    current = None
    retiring = []
    restore = []
    for worker in threading.enumerate():
        if worker.name not in ("btc-history-canonical-v2", "btc-history-source-v1"):
            continue
        if worker is threading.current_thread() or not worker.is_alive():
            continue
        if getattr(worker, "_btc_data_revision", None) == BACKGROUND_DATA_REVISION and current is None:
            current = worker
            continue
        stop = getattr(worker, "_btc_stop_event", None)
        if stop is not None:
            stop.set()
        else:
            target = getattr(worker, "_target", None)
            context = getattr(target, "__globals__", None)
            if getattr(target, "__name__", None) != "_background_history_loop" or not isinstance(context, dict) or "BACKGROUND_RUN_SECONDS" not in context:
                raise RuntimeError("No se puede retirar el registrador anterior con seguridad. Reinicia la app en Streamlit.")
            if context is globals():
                restore.append((context, context["BACKGROUND_RUN_SECONDS"]))
            context["BACKGROUND_RUN_SECONDS"] = 0
        retiring.append(worker)
    deadline = time.monotonic() + 45
    for worker in retiring:
        worker.join(max(0, deadline - time.monotonic()))
    if any(worker.is_alive() for worker in retiring):
        raise RuntimeError("El registrador anterior sigue ocupado. Reinicia la app en Streamlit antes de continuar.")
    for context, value in restore:
        context["BACKGROUND_RUN_SECONDS"] = value
    return current

@st.cache_resource(validate=lambda worker: worker.is_alive() and getattr(worker, "_btc_data_revision", None) == BACKGROUND_DATA_REVISION)
def start_continuous_history_worker():
    current = _retire_history_workers()
    if current is not None:
        return current
    stop_event = threading.Event()
    worker = threading.Thread(target=_background_history_loop, args=(stop_event,), name="btc-history-source-v1", daemon=True)
    worker._btc_stop_event = stop_event
    worker._btc_data_revision = BACKGROUND_DATA_REVISION
    worker.start()
    return worker

# =========================================================
# LECTOR DE CIERRE PRO — MICRO LECTURA ~2 SEGUNDOS
# Mantiene intacto el motor v4.6.1 y sus señales.
# No inventa velas REST de 1 segundo: construye una cinta
# de muestras del BTC live que ya recibe el dashboard.
# =========================================================

def update_micro_tape(ticker, live_price, price_source=None):
    if not ticker or ticker == "--" or live_price is None:
        return

    # Cada ronda empieza con su propia cinta.
    if (st.session_state.micro_ticker != ticker
            or st.session_state.get("micro_price_source") != price_source):
        st.session_state.micro_ticker = ticker
        st.session_state.micro_price_source = price_source
        st.session_state.micro_prices = []

    now_ts = datetime.now(timezone.utc).timestamp()
    observed_ts = getattr(_PRICE_OBSERVATIONS, "values", {}).get(price_source)
    if (observed_ts is None or not np.isfinite(float(live_price))
            or not -5 <= now_ts - observed_ts <= LIVE_PRICE_MAX_AGE):
        st.session_state.micro_prices = []
        return
    tape = st.session_state.micro_prices

    # Una pausa rompe la ventana micro; volver a reunir datos continuos.
    if tape and observed_ts - tape[-1]["t"] > SIGNAL_CONFIRM_MAX_GAP:
        tape.clear()
    # Evita duplicar muestras dentro del mismo refresco.
    if not tape or observed_ts - tape[-1]["t"] >= 1.0:
        tape.append({"t": observed_ts, "p": float(live_price)})

    # Conserva aproximadamente los últimos 90 segundos.
    cutoff = now_ts - 90
    st.session_state.micro_prices = [
        x for x in tape if x["t"] >= cutoff
    ]


def micro_reading():
    tape = st.session_state.micro_prices
    if (tape and (datetime.now(timezone.utc).timestamp() - tape[-1]["t"] > 6
                  or any(b["t"] - a["t"] > SIGNAL_CONFIRM_MAX_GAP
                         for a, b in zip(tape, tape[1:])))):
        tape = []

    if len(tape) < 4:
        return {
            "ready": False,
            "change_5s": None,
            "change_10s": None,
            "change_30s": None,
            "slope": 0.0,
            "up_ratio": 0.5,
            "pressure": "NEUTRAL",
        }

    now_t = tape[-1]["t"]
    current = tape[-1]["p"]

    def price_ago(seconds):
        target_t = now_t - seconds
        candidates = [x for x in tape if x["t"] <= target_t]
        if candidates and target_t - candidates[-1]["t"] <= SIGNAL_CONFIRM_INTERVAL:
            return candidates[-1]["p"]
        return None

    p5 = price_ago(5)
    p10 = price_ago(10)
    p30 = price_ago(30)

    changes = [
        tape[i]["p"] - tape[i - 1]["p"]
        for i in range(1, len(tape))
    ]
    nonzero = [x for x in changes if x != 0]
    up_ratio = (
        sum(1 for x in nonzero if x > 0) / len(nonzero)
        if nonzero else 0.5
    )

    # Regresión simple precio/tiempo para medir dirección micro.
    xs = np.array([x["t"] - tape[0]["t"] for x in tape], dtype=float)
    ys = np.array([x["p"] for x in tape], dtype=float)
    slope = float(np.polyfit(xs, ys, 1)[0]) if len(xs) >= 3 and xs[-1] > 0 else 0.0

    c5 = current - p5 if p5 is not None else None
    c10 = current - p10 if p10 is not None else None
    c30 = current - p30 if p30 is not None else None

    if slope > 0.35 and up_ratio >= 0.58:
        pressure = "ALCISTA"
    elif slope < -0.35 and up_ratio <= 0.42:
        pressure = "BAJISTA"
    else:
        pressure = "NEUTRAL"

    return {
        "ready": p10 is not None and p30 is not None,
        "change_5s": c5,
        "change_10s": c10,
        "change_30s": c30,
        "slope": slope,
        "up_ratio": up_ratio,
        "pressure": pressure,
    }


def closing_reader(sig, round_signal, seconds_left, micro):
    """Pronóstico independiente UP/DOWN con apoyo derivado de la MISMA decisión.

    El cálculo no lee ni cambia el estado de confirmación/retirada del motor.
    Distancia, tiempo y muestras observadas generan una única puntuación con
    signo: positivo UP, negativo DOWN. El porcentaje expresa intensidad del
    apoyo de este modelo heurístico, NO probabilidad calibrada de acierto.
    """
    from math import isfinite, sqrt, tanh

    def finite(value):
        try:
            result = float(value)
            return result if isfinite(result) else None
        except (TypeError, ValueError, OverflowError):
            return None

    seconds = finite(seconds_left)
    distance = finite(sig.get("distance"))
    price = finite(sig.get("price"))
    if seconds is None or distance is None or price is None or price <= 0:
        return {
            "percent": 0, "direction": None, "headline": "SIN DATOS",
            "note": "Faltan precio, target o tiempo de ronda.",
            "micro": "SIN DATOS", "color": "#94a3b8",
            "border": "rgba(148,163,184,.45)",
            "bg": "linear-gradient(135deg,rgba(30,41,59,.45),rgba(9,23,34,.72))",
        }

    if seconds <= 0:
        return {
            "percent": 0, "direction": None, "headline": "RONDA TERMINADA",
            "note": "El resultado oficial debe verificarse en Kalshi.",
            "micro": "RONDA CERRADA", "color": "#94a3b8",
            "border": "rgba(148,163,184,.45)",
            "bg": "linear-gradient(135deg,rgba(30,41,59,.45),rgba(9,23,34,.72))",
        }

    # Volatilidad observada en velas de un minuto: no supone que el precio
    # puede mantener durante minutos la velocidad de sus últimos 5 segundos.
    atr = finite(sig.get("atr"))
    if atr is None or atr <= 0:
        atr = max(price * 0.0005, 1.0)
    horizon = max(seconds / 60.0, 1.0 / 60.0)
    price_range = max(atr * sqrt(horizon), 1.0)

    # La distancia se evalúa contra el movimiento plausible en el tiempo que
    # resta. Un pequeño retroceso no invalida automáticamente una ventaja amplia.
    score = 1.65 * (distance / price_range)
    observed = 0
    for window, weight in ((5, 0.32), (10, 0.43), (30, 0.25)):
        movement = finite(micro.get(f"change_{window}s"))
        if movement is not None:
            observed += 1
            # Reescala al tamaño normal de un movimiento en esa ventana.
            micro_range = max(atr * sqrt(window / 60.0), 1.0)
            score += weight * tanh(movement / micro_range)

    # Slope solo se usa si hay lecturas suficientes; no se interpreta 0.0
    # (valor por defecto cuando faltan datos) como velocidad real.
    if observed >= 2:
        slope = finite(micro.get("slope"))
        if slope is not None:
            micro_range = max(atr / sqrt(60.0), 0.15)
            score += 0.22 * tanh(slope / micro_range)

    # Si BTC coincide exactamente con el target, el movimiento observado
    # decide. Las velas recientes se usan como desempate, nunca la señal activa.
    if abs(score) < 1e-9:
        momentum = finite(sig.get("mom3")) or 0.0
        score = 0.12 * tanh(momentum / 0.10)
        if abs(score) < 1e-9:
            score = 0.001 if sig.get("ema") == "BULL" else -0.001

    direction = "UP" if score > 0 else "DOWN"
    # Dirección y apoyo están alineados: jamás DOWN con apoyo menor a 50 %.
    percent = int(round(50 + 50 * tanh(abs(score) / 1.75)))

    color = "#00dfb5" if direction == "UP" else "#e64b4b"
    border = "rgba(0,223,181,.48)" if direction == "UP" else "rgba(230,75,75,.48)"
    bg = ("linear-gradient(135deg,rgba(4,86,43,.46),rgba(7,36,25,.78))"
          if direction == "UP" else
          "linear-gradient(135deg,rgba(102,20,31,.48),rgba(43,10,17,.80))")
    return {
        "percent": percent, "direction": direction,
        "headline": direction, "note": "",
        "micro": "LECTURAS DISPONIBLES" if observed else "SIN MICROLECTURA",
        "color": color, "border": border, "bg": bg,
    }


def render_live_candles(df, live_price, target, active, timeframe="1m"):
    # Renderiza velas BTC/USD para visualización sin cambiar el motor v4.6.1.
    # 3m y 5m se construyen agrupando las velas reales de Coinbase de 1 minuto.
    if df is None or len(df) < 5:
        return f'<div class="chartbox"><div class="charttitle">BTC/USD · {timeframe}</div><div class="chartempty">Esperando velas…</div></div>'

    tf_minutes = {"1m": 1, "3m": 3, "5m": 5}.get(timeframe, 1)
    source_df = df.copy().sort_values("time")
    if tf_minutes > 1:
        d = (
            source_df.set_index("time")
            .resample(f"{tf_minutes}min", label="left", closed="left")
            .agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            })
            .dropna()
            .reset_index()
        )
    else:
        d = source_df[["time", "open", "high", "low", "close", "volume"]].copy()

    # Solo actualiza una vela abierta con un precio de la misma fuente.
    bucket_start = pd.Timestamp(datetime.now(timezone.utc)).floor(f"{tf_minutes}min")
    if live_price is not None and len(d) and pd.Timestamp(d.iloc[-1]["time"]) == bucket_start:
        i = d.index[-1]
        d.loc[i, "close"] = float(live_price)
        d.loc[i, "high"] = max(float(d.loc[i, "high"]), float(live_price))
        d.loc[i, "low"] = min(float(d.loc[i, "low"]), float(live_price))

    close = d["close"].astype(float)
    ema9 = close.ewm(span=9, adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()
    d = d.tail(42).reset_index(drop=True)
    ema9 = ema9.tail(len(d)).reset_index(drop=True)
    ema21 = ema21.tail(len(d)).reset_index(drop=True)

    W, H = 760, 430
    left, right, top, bottom = 18, 142, 54, 82
    pw, ph = W-left-right, H-top-bottom
    vals = list(d["low"].astype(float)) + list(d["high"].astype(float))
    if target is not None: vals.append(float(target))
    if live_price is not None: vals.append(float(live_price))
    lo, hi = min(vals), max(vals)
    pad = max((hi-lo)*0.10, 8)
    lo, hi = lo-pad, hi+pad
    def y(v): return top + (hi-float(v))/(hi-lo)*ph
    n=len(d); step=pw/max(n,1); body=max(3.2, min(8, step*.58))

    svg=[]
    # horizontal grid + prices
    for k in range(5):
        yy=top+ph*k/4; price=hi-(hi-lo)*k/4
        svg.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{W-right}" y2="{yy:.1f}" stroke="#182536" stroke-width="1"/>')
        svg.append(f'<text x="{W-right+8}" y="{yy+4:.1f}" fill="#8392a7" font-size="12">{price:,.0f}</text>')
    # vertical grid
    for k in range(5):
        xx=left+pw*k/4
        svg.append(f'<line x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{top+ph}" stroke="#121e2d" stroke-width="1"/>')

    # volume scaled into bottom 52 px of plot
    vmax=max(float(d["volume"].max()),1)
    vbase=top+ph
    for i,row in d.iterrows():
        x=left+(i+.5)*step; vh=float(row["volume"])/vmax*48
        col='#16b97a' if float(row['close'])>=float(row['open']) else '#c43d59'
        svg.append(f'<rect x="{x-body/2:.1f}" y="{vbase-vh:.1f}" width="{body:.1f}" height="{vh:.1f}" fill="{col}" opacity=".55"/>')

    # candles
    for i,row in d.iterrows():
        x=left+(i+.5)*step
        o,c,h,l=map(float,[row['open'],row['close'],row['high'],row['low']])
        col='#00dfb5' if c>=o else '#e64b4b'
        svg.append(f'<line x1="{x:.1f}" y1="{y(h):.1f}" x2="{x:.1f}" y2="{y(l):.1f}" stroke="{col}" stroke-width="1.4"/>')
        yy=min(y(o),y(c)); hh=max(2.0,abs(y(o)-y(c)))
        svg.append(f'<rect x="{x-body/2:.1f}" y="{yy:.1f}" width="{body:.1f}" height="{hh:.1f}" rx=".7" fill="{col}"/>')

    # EMA paths
    def path(series,color):
        pts=' '.join(f'{left+(i+.5)*step:.1f},{y(v):.1f}' for i,v in enumerate(series))
        return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
    svg.append(path(ema9,'#df42e7'))
    svg.append(path(ema21,'#32d7ef'))

    # target line
    if target is not None and lo <= float(target) <= hi:
        ty=y(target)
        svg.append(f'<line x1="{left}" y1="{ty:.1f}" x2="{W-right}" y2="{ty:.1f}" stroke="#23e7c1" stroke-width="1.8" stroke-dasharray="7 6"/>')
        # La etiqueta queda en el margen derecho, fuera del área de velas.
        svg.append(f'<rect x="{W-right+18}" y="{ty-12:.1f}" width="96" height="23" rx="3" fill="#20e7bd"/>')
        svg.append(f'<text x="{W-right+25}" y="{ty+4:.1f}" fill="#061510" font-size="10" font-weight="800">TARGET</text>')
    # live price line + label
    if live_price is not None and lo <= float(live_price) <= hi:
        ly=y(live_price); lc='#00dfb5' if active=='UP' else '#e64b4b' if active=='DOWN' else '#38bdf8'
        svg.append(f'<line x1="{left}" y1="{ly:.1f}" x2="{W-right}" y2="{ly:.1f}" stroke="{lc}" stroke-width="1.3" stroke-dasharray="3 4"/>')
        svg.append(f'<rect x="{W-right+18}" y="{ly-12:.1f}" width="96" height="23" rx="3" fill="{lc}"/>')
        svg.append(f'<text x="{W-right+25}" y="{ly+4:.1f}" fill="#061510" font-size="11" font-weight="900">{float(live_price):,.0f}</text>')

    # time labels
    picks=[0, max(0,n//3), max(0,2*n//3), n-1]
    for idx in picks:
        tm=d.iloc[idx]['time'].to_pydatetime().astimezone(ZoneInfo("America/New_York")).strftime('%-I:%M %p')
        xx=left+(idx+.5)*step
        svg.append(f'<text x="{xx:.1f}" y="{H-52}" text-anchor="middle" fill="#8392a7" font-size="11">{tm}</text>')

    last=d.iloc[-1]
    change=float(last['close'])-float(last['open'])
    pct=(change/float(last['open'])*100) if float(last['open']) else 0
    direction_color='#00dfb5' if change>=0 else '#e64b4b'
    target_label=f'${float(target):,.0f}' if target is not None else '--'
    return f'''<section class="chartbox">
      <div class="charttop"><div><b>BTC/USD · {timeframe}</b><span class="chartlive">● LIVE</span></div><div class="charttf">{timeframe}</div></div>
      <div class="ohlc">O {float(last['open']):,.0f} &nbsp; H {float(last['high']):,.0f} &nbsp; L {float(last['low']):,.0f} &nbsp; C {float(last['close']):,.0f} &nbsp; <strong style="color:{direction_color}">{change:+,.0f} ({pct:+.2f}%)</strong></div>
      <div class="indicators"><span class="ema9dot">●</span> EMA9 {float(ema9.iloc[-1]):,.0f} &nbsp;&nbsp; <span class="ema21dot">●</span> EMA21 {float(ema21.iloc[-1]):,.0f} &nbsp;&nbsp; <span class="targetdot">━</span> TARGET {target_label}</div>
      <svg class="candlesvg" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{''.join(svg)}</svg>
      <div class="chartfoot"><span class="selected">{timeframe}</span><span>VELAS REALES COINBASE</span><span>ACTUALIZACIÓN LIVE</span></div>
    </section>'''


# =========================================================
# NAVEGACIÓN REAL — EL ENGRANAJE ABRE AJUSTES
# No muestra botones extra en la pantalla principal.
# =========================================================

def render_history_page():
    st.markdown("""
    <style>
    .settings-back{color:#d7e1ee!important;text-decoration:none!important;font-size:14px;font-weight:900}
    .settings-title{font-size:30px;font-weight:1000;color:#fff;margin:22px 0 4px}
    .settings-sub{font-size:14px;color:#c7d0dc;margin-bottom:20px}
    .history-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}
    .history-stat{background:#0d141d;border:1px solid #1d2b3a;border-radius:10px;padding:10px 5px;text-align:center}
    .history-label{font-size:9px;font-weight:1000;color:#fff!important;opacity:1!important;margin-bottom:7px}
    .history-value{font-size:22px;font-weight:1000;line-height:1}
    .history-note{margin-top:14px;color:#fff!important;opacity:1!important;font-size:10px;font-weight:900}
    
/* Strong neon and readable labels across both visual surfaces. */
.green{color:#00dfb5!important;text-shadow:0 0 5px #00dfb588,0 0 14px #00dfb555!important}
.red{color:#e64b4b!important;text-shadow:0 0 5px #e64b4b88,0 0 14px #e64b4b55!important}
.pup,.prob-up{background:#00dfb5!important;box-shadow:0 0 8px #00dfb588,0 0 22px #00dfb544!important}
.pdown,.prob-down{background:#e64b4b!important;box-shadow:0 0 8px #e64b4b88,0 0 22px #e64b4b44!important}
.prenote,.readerbody small,.finalnote,.analysistext span,.features span,.chartfoot{font-size:11px!important;color:#cbd5e1!important;line-height:1.5!important}
.pretitle,.prebadge,.readerhead,.finaltitle,.motionrow small,.analysistext small,.probbox small,.features strong{font-size:10px!important}
.rhero{filter:drop-shadow(0 0 9px var(--accent))}
.note,.footer,.sub,.card small,.metric small,.tooltip,.chartnav span,summary small{color:#cbd5e1!important;font-size:11px!important}
.floatcounts div{border-color:#00dfb5;box-shadow:0 0 9px #00dfb544}.floatcounts div:last-child{border-color:#e64b4b;box-shadow:0 0 9px #e64b4b44}
.canvas svg rect,.canvas svg line{shape-rendering:geometricPrecision}
@media(max-width:460px){.finalgrid{grid-template-columns:1fr 1fr}.finalcard.motion{grid-column:1 / -1}.features{grid-template-columns:1fr}.prehead{flex-wrap:wrap;gap:6px}.prebadge{max-width:100%}.finalanalysis{grid-template-columns:1fr 90px}}


/* Purple neon outlines, consistent across dashboard and chart cards. */
.rcard,.mini,.section,.close-reader,.reader,.presignal,.refapp>section[style],
.finalclose,.finalcard,.analysisbox,.probbox,.chartbox,
.panel,.card,.metric,details,.floatcounts div{
 border-color:#23685e!important;
 box-shadow:0 0 4px #00dfb51a,inset 0 0 4px #00dfb508!important;
}
.panel{border:1.5px solid #23685e!important;margin:8px 6px!important}
.rcard,.mini,.reader,.presignal,.card,.metric,details{border-width:1.5px!important}
.techrow,.rnav,.chartnav{border-color:#23685e!important}


/* Uniform turquoise presentation. Signal values and timing are unchanged. */
.stApp,[data-testid="stAppViewContainer"]{background:#06121a!important}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp>section[style],
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div{
 background:linear-gradient(125deg,#0c2026,#0a151e)!important;
 border-color:#23685e!important;box-shadow:none!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,.panel .chartnav{border-color:#244047!important}
.refapp .gear,.panel summary:after{color:#00dfb5!important;text-shadow:none!important}
.refapp .finalcard,.refapp .finalclose,.refapp .analysisbox,.refapp .probbox{border-color:#244047!important}
.stRadio label,[data-testid="stButton"] button,.panel .toggle,.panel .chartnav button{
 background:#0a151e!important;border-color:#23685e!important;color:#e3f0ee!important;
}
.panel{background:#06121a!important}

</style>""", unsafe_allow_html=True)
    df=load_history(2000); stats=history_stats(df)
    st.markdown(f"""
    <a class="settings-back" href="?page=signal" target="_self">← Señal</a>
    <div class="settings-title">⚙ Ajustes</div>
    <div class="settings-sub">Historial y rendimiento · registro automático por ronda</div>
    <div class="history-stats">
      <div class="history-stat"><div class="history-label">Rondas</div><div class="history-value" style="color:#54c6f5">{stats["total"]}</div></div>
      <div class="history-stat"><div class="history-label">Ganadas</div><div class="history-value" style="color:#00dfb5">{stats["wins"]}</div></div>
      <div class="history-stat"><div class="history-label">Perdidas</div><div class="history-value" style="color:#e64b4b">{stats["losses"]}</div></div>
      <div class="history-stat"><div class="history-label">Acierto</div><div class="history-value" style="color:#f7bd4d">{f"{stats['win_rate']:.1f}%" if stats['decided'] else "—"}</div></div>
    </div>
    <div class="history-note">Pendientes: {stats["pending"]} · NO TRADE: {stats["no_trade"]} · Acierto basado solo en resultados oficiales verificados.</div>
    """, unsafe_allow_html=True)



# =========================================================

# ORDER BOOK + ORDER FLOW: panel independiente, solo informativo.
@st.cache_data(ttl=5, show_spinner=False)
def get_coinbase_order_book():
    r = requests.get("https://api.exchange.coinbase.com/products/BTC-USD/book",
                     params={"level": 2}, timeout=6,
                     headers={"User-Agent": "MacalyAlphaBot/4.6.1"})
    r.raise_for_status()
    data = r.json()
    def notional(rows):
        value = 0.0
        for row in rows[:15]:
            price, size = float(row[0]), float(row[1])
            if not np.isfinite(price) or not np.isfinite(size) or price <= 0 or size < 0:
                raise ValueError("Nivel inválido")
            value += price * size
        return value
    bids, asks = data.get("bids", []), data.get("asks", [])
    if not bids or not asks:
        raise ValueError("Libro vacío")
    buy, sell = notional(bids), notional(asks)
    if buy + sell <= 0:
        raise ValueError("Sin liquidez")
    imbalance = (buy - sell) / (buy + sell)
    return {"direction": "UP" if imbalance >= .15 else "DOWN" if imbalance <= -.15 else None,
            "imbalance": imbalance, "reliable": True}


def get_order_flow_advisory(whale):
    if not whale:
        return {"direction": None, "imbalance": 0, "reliable": False}
    buy, sell = float(whale.get("buy30", 0) or 0), float(whale.get("sell30", 0) or 0)
    if buy + sell < 100_000:
        return {"direction": None, "imbalance": 0, "reliable": False}
    imbalance = (buy - sell) / (buy + sell)
    return {"direction": "UP" if imbalance >= .18 else "DOWN" if imbalance <= -.18 else None,
            "imbalance": imbalance, "reliable": True}


def render_intelligent_market_panel(book, flow, active):
    def describe(item):
        if not item or not item.get("reliable"):
            return "SIN DATOS", "—"
        d = item.get("direction")
        return ("PRESIÓN " + d if d else "EQUILIBRADO"), f"{abs(item['imbalance'])*100:.0f}%"
    book_label, book_pct = describe(book)
    flow_label, flow_pct = describe(flow)
    if not book or not flow.get("reliable"):
        headline, color, detail = "DATOS INSUFICIENTES", "#94a3b8", "Esperando lecturas válidas de Coinbase."
    elif book["direction"] and book["direction"] == flow["direction"]:
        direction = book["direction"]
        if active in ("UP", "DOWN"):
            contrary = active != direction
            headline = f"{active} EN RIESGO" if contrary else f"APOYO A {active}"
            color = "#ffb347" if contrary else ("#ef4444" if active == "DOWN" else "#00dfb5")
        else:
            headline, color = f"PRESIÓN CONJUNTA {direction}", ("#ef4444" if direction == "DOWN" else "#00dfb5")
        detail = "Order Book y Order Flow coinciden."
    else:
        headline, color, detail = "LECTURAS MIXTAS", "#e9bb66", "Sin confirmación conjunta entre indicadores."
    def pressure_color(label):
        return "#ef4444" if "DOWN" in label else "#00dfb5" if "UP" in label else "#cbd5e1"
    book_color = pressure_color(book_label)
    flow_color = pressure_color(flow_label)
    return f'''<section style="margin:12px 0;padding:18px;min-height:300px;display:flex;flex-direction:column;justify-content:center;border:1px solid {color};border-radius:18px;background:#0b1520;box-shadow:0 0 18px {color}20">
      <div style="font-size:13px;font-weight:900;color:#dce7f3">ANÁLISIS INTELIGENTE · BTC · COINBASE</div>
      <div style="margin-top:14px;font-size:clamp(25px,5vw,34px);font-weight:950;color:{color};text-shadow:0 0 16px {color}55">{headline}</div>
      <div style="margin-top:12px;font-size:14px;color:#cbd5e1"><b>ORDER BOOK:</b> <span style="color:{book_color};font-weight:900">{book_label} · {book_pct}</span></div>
      <div style="margin-top:9px;font-size:14px;color:#cbd5e1"><b>ORDER FLOW (30 s):</b> <span style="color:{flow_color};font-weight:900">{flow_label} · {flow_pct}</span></div>
      <div style="margin-top:14px;font-size:13px;color:#cbd5e1">{detail}</div>
      <div style="margin-top:15px;font-size:12px;color:#94a3b8">Solo informativo. No predice aciertos ni cambia la señal oficial. Las órdenes pueden cancelarse y el flujo puede ser incompleto.</div>
    </section>'''

# DETECTOR TEMPRANO DE REVERSIÓN (SOLO OBSERVACIÓN)
# Independiente: NO modifica build_signal, preseñal, ni señales oficiales.
# =========================================================

def detect_early_reversal(ticker, micro, whale, price):
    """Detector observacional autónomo: no consulta señal ni estado del cerebro.

    Busca un cambio de dirección entre el movimiento previo y los últimos
    10 segundos. El flujo Coinbase aporta contexto, no impide la lectura.
    """
    empty = {"status": "OBSERVANDO", "direction": None,
             "detail": "Reuniendo movimiento del precio.", "checks": 0}
    if ticker in (None, "--") or price is None:
        return empty
    tape = st.session_state.get("micro_prices", [])
    if len(tape) < 4 or not micro.get("ready"):
        return empty

    now = datetime.now(timezone.utc).timestamp()
    if now - float(tape[-1]["t"]) > 6:
        return {**empty, "detail": "Esperando precio actualizado."}

    last_t = float(tape[-1]["t"])
    current = float(tape[-1]["p"])
    def at_or_before(age):
        cutoff = last_t - age
        earlier = [x for x in tape if float(x["t"]) <= cutoff]
        return (float(earlier[-1]["p"])
                if earlier and cutoff - float(earlier[-1]["t"]) <= SIGNAL_CONFIRM_INTERVAL else None)

    p10 = at_or_before(10)
    p30 = at_or_before(30)
    if p10 is None or p30 is None:
        return {**empty, "detail": "Reuniendo 30 segundos de precio para comparar tendencias."}

    recent = current - p10
    previous = p10 - p30
    direction = None
    if previous < 0 and recent > 0:
        direction = "UP"
    elif previous > 0 and recent < 0:
        direction = "DOWN"

    buy = float((whale or {}).get("live_buy", 0) or 0)
    sell = float((whale or {}).get("live_sell", 0) or 0)
    total = buy + sell
    flow_direction = "UP" if buy > sell else "DOWN" if sell > buy else None
    flow_share = max(buy, sell) / total * 100 if total else 0
    detail = f"Tramo previo {previous:+.0f} USD · últimos 10s {recent:+.0f} USD"
    if total:
        detail += f" · flujo Coinbase {flow_direction} {flow_share:.0f}%"
    else:
        detail += " · flujo Coinbase no disponible"

    if direction:
        return {"status": "POSIBLE REVERSIÓN", "direction": direction,
                "detail": detail + " · cambio de dirección observado, no confirmado",
                "checks": 1}
    return {"status": "SIN REVERSIÓN OBSERVADA", "direction": None,
            "detail": detail, "checks": 0}


def render_early_reversal_panel(result):
    direction = result.get("direction")
    color = "#e64b4b" if direction == "DOWN" else "#00dfb5" if direction == "UP" else "#8fa3b8"
    title = result.get("status", "OBSERVANDO")
    detail = result.get("detail", "")
    return f'''<section style="margin:12px 0;padding:18px;min-height:300px;display:flex;flex-direction:column;justify-content:center;border:1px solid {color};border-radius:18px;background:#0b1520">
      <div style="font-size:13px;font-weight:900;color:#dce7f3">DETECTOR DE REVERSIÓN · EXPERIMENTAL</div>
      <div style="margin-top:14px;font-size:24px;line-height:1.3;font-weight:950;color:{color}">{title}{' → ' + direction if direction else ''}</div>
      <div style="margin-top:14px;font-size:14px;line-height:1.5;color:#cbd5e1">{detail}</div>
      <div style="margin-top:18px;font-size:12px;line-height:1.5;color:#94a3b8">Alerta informativa, no orden de compra ni predicción garantizada. No cambia la señal oficial.</div>
    </section>'''

# Panel visual independiente del motor. Sin envío de órdenes.
import html as _nh

@st.cache_data(ttl=10, show_spinner=False)
def _neon_chart_history(timeframe):
    granularity = {"15m": 900, "1h": 3600, "4h": 3600, "1D": 86400}[timeframe]
    response = requests.get(
        "https://api.exchange.coinbase.com/products/BTC-USD/candles",
        params={"granularity": granularity}, timeout=8,
        headers={"User-Agent": "BTCSignal/4.6.1-chart"},
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or not rows:
        raise ValueError("Sin velas para esta temporalidad")
    frame = pd.DataFrame(rows, columns=["time", "low", "high", "open", "close", "volume"])
    frame["time"] = pd.to_datetime(frame["time"], unit="s", utc=True)
    return frame.sort_values("time").drop_duplicates("time")


def _neon_payload(df, live_price, target, active, timeframe, sig, whale, market=None, round_df=None):
    intervals = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1D": 1440}
    minutes = intervals[timeframe]
    frame = df.copy().sort_values("time").drop_duplicates("time")
    frame["time"] = pd.to_datetime(frame["time"], utc=True)
    if timeframe in ("3m", "5m", "4h"):
        frame = frame.set_index("time").resample(f"{minutes}min").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        ).dropna().reset_index()
    now = pd.Timestamp.now(tz="UTC")
    bucket = now.floor(f"{minutes}min")
    price = float(live_price) if live_price is not None else None
    if price is not None and len(frame) and frame.iloc[-1]["time"] == bucket:
        idx = frame.index[-1]
        frame.loc[idx, "close"] = price
        frame.loc[idx, "high"] = max(float(frame.loc[idx, "high"]), price)
        frame.loc[idx, "low"] = min(float(frame.loc[idx, "low"]), price)
    close = frame["close"].astype(float)
    frame["ema9"] = close.ewm(span=9, adjust=False).mean()
    frame["ema21"] = close.ewm(span=21, adjust=False).mean()
    delta = close.diff()
    gains = delta.clip(lower=0).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    losses = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    frame["rsi"] = 100 - 100/(1 + gains/losses.replace(0, np.nan))
    frame.loc[(losses == 0) & (gains > 0), "rsi"] = 100
    frame.loc[(losses == 0) & (gains == 0), "rsi"] = 50
    # VWAP diario UTC de la historia disponible; nunca inventa volumen histórico.
    typical = (frame["high"] + frame["low"] + close)/3
    day = frame["time"].dt.floor("D")
    vol = frame["volume"].astype(float)
    frame["vwap"] = (typical*vol).groupby(day).cumsum()/vol.groupby(day).cumsum().replace(0, np.nan)
    frame = frame.tail(180).reset_index(drop=True)
    rows = []
    for _, row in frame.iterrows():
        item = {k: (float(row[k]) if pd.notna(row[k]) and np.isfinite(float(row[k])) else None)
                for k in ["open", "high", "low", "close", "volume", "ema9", "ema21", "rsi", "vwap"]}
        item["t"] = int(row["time"].timestamp())
        rows.append(item)
    tape = st.session_state.get("whale_flow_tape", []) if whale is not None else []
    stamp = now.timestamp()
    recent = [r for r in tape if 0 <= stamp-float(r["t"]) <= 30]
    buy = sum(float(r["notional"]) for r in recent if r["side"] == "COMPRA")
    sell = sum(float(r["notional"]) for r in recent if r["side"] == "VENTA")
    threshold = 10000
    mascot_events = [r for r in recent if r["notional"] >= threshold]
    mascot_last = max(mascot_events, key=lambda r: (float(r["t"]), str(r.get("id",""))), default=None)
    mascot_event = None if mascot_last is None else {
        "id": str(mascot_last.get("id") or mascot_last["t"]),
        "side": "UP" if mascot_last["side"] == "COMPRA" else "DOWN",
        "t": float(mascot_last["t"]),
    }
    buys = sum(r["side"] == "COMPRA" and r["notional"] >= threshold for r in recent)
    sells = sum(r["side"] == "VENTA" and r["notional"] >= threshold for r in recent)
    last10 = sum(r["notional"] for r in recent if stamp-r["t"] <= 10)
    prior20 = sum(r["notional"] for r in recent if 10 < stamp-r["t"] <= 30)
    activity = (last10/10)/(prior20/20) if prior20 > 0 else None
    imbalance = abs(buy-sell)/(buy+sell) if buy+sell else 0
    direction = "UP" if buy > sell else "DOWN" if sell > buy else "NEUTRAL"
    round_start = round_end = None
    latest = rows[-1]["close"] if rows else None
    recent_levels = rows[-21:-1]
    support = min((r["low"] for r in recent_levels), default=None)
    resistance = max((r["high"] for r in recent_levels), default=None)
    return {"rows": rows, "candle_source": df.attrs.get("candle_source", "COINBASE"), "timeframe": timeframe, "price": price or latest,
            "target": float(target) if target is not None else None,
            "signal": active if active in ("UP", "DOWN") else "ESPERANDO",
            "up": float(sig.get("up_probability", 50)),
            "down": float(sig.get("down_probability", 50)),
            "support": support, "resistance": resistance, "round_start": round_start, "round_end": round_end,
            "flow": {"ok": whale is not None, "buy": buy, "sell": sell,
                     "buys": buys, "sells": sells, "direction": direction,
                     "strength": "ALTA" if imbalance >= .6 else "MEDIA" if imbalance >= .3 else "BAJA",
                     "activity": activity, "threshold": threshold},
            "mascot_event": mascot_event, "mascot_stamp": stamp, "mascot_live": bool(price is not None and np.isfinite(price)),
            "mom3": sig.get("mom3"), "mom5": sig.get("mom5"), "mom15": sig.get("mom15"),
            "updated": now.strftime("%H:%M:%S UTC"),
            "age": max(0, stamp-rows[-1]["t"]) if rows else None}

def render_neon_chart(df, live_price, target, active, timeframe, sig, whale, market=None, round_df=None):
    payload = _neon_payload(df, live_price, target, active, timeframe, sig, whale, market, round_df)
    return _NEON_HTML.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c"))

_NEON_HTML = r'''<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;background:#06121a;color:#e8edf6;font-family:Inter,system-ui,sans-serif}button,summary{-webkit-tap-highlight-color:transparent}button{font:inherit;cursor:pointer}.panel{box-shadow:0 0 18px #00dfb555,inset 0 0 16px #00dfb518;border:1px solid #00dfb5;border-radius:27px;overflow:hidden;background:radial-gradient(ellipse at 95% 0,rgba(0,100,85,.12),transparent 40%),#06121a;box-shadow:inset 0 0 18px #7b3de31c,0 0 12px #9b54ff20;margin:4px 3px}.header{padding:24px 21px 17px;display:flex;align-items:start;justify-content:space-between;gap:8px}.header h2{margin:0;font-size:25px;letter-spacing:-.8px}.sub{color:#949bb6;font-size:11px;font-weight:700;letter-spacing:1px;margin-top:8px}.price{font-size:25px;letter-spacing:-1px;font-weight:900;color:#00dfb5;text-shadow:0 0 19px #00e4ba40}.live{font-size:10px;color:#00dfb5;text-align:right;margin-top:7px}.cards{padding:0 20px 20px;display:grid;grid-template-columns:1fr 1fr;gap:12px}.card{min-height:104px;padding:17px;border:1px solid #35324d;border-radius:19px;background:linear-gradient(130deg,#0c1421,#080a14)}.card .label{font-size:10px;letter-spacing:1.8px;font-weight:800;color:#7c879d}.card strong{font-size:24px;display:block;margin-top:10px;line-height:1.2}.card small{color:#7e8b9f;font-size:10px;display:block;margin-top:8px}.purple{color:#c080ff}.cyan{color:#54d5f7}.green{color:#00dfb5}.red{color:#e64b4b}.status{font-size:17px!important}.signal{border-color:#9e355b;background:linear-gradient(120deg,#21101e55,#0b0a15)}details{border-top:1px solid #26303c;border-bottom:1px solid #26303c;border-radius:20px;margin:0 0 12px;background:#070c14}summary{cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:22px 20px;font-size:14px;font-weight:850;letter-spacing:.5px}summary::-webkit-details-marker{display:none}summary small{font-size:9px;color:#758894;margin-left:auto;max-width:170px;letter-spacing:1px}summary:after{content:'+';color:#00dfb5;font-size:24px}details[open]>summary:after{content:'−'}.detail{padding:18px 20px 20px;border-top:1px solid #19232e}.detail h3{font-size:13px;margin:0 0 5px}.note{font-size:10px;color:#7e8b9f;line-height:1.7}.watch{font-size:14px;font-weight:800;color:#ffd057;padding:15px 0}.metrics{display:grid;grid-template-columns:1fr 1fr;gap:9px}.metric{border:1px solid #1c2733;background:#080d17;padding:15px;border-radius:13px}.metric small{display:block;color:#8692a9;font-size:10px;font-weight:750;letter-spacing:.4px}.metric b{display:block;font-size:20px;margin-top:9px}.bars{margin:20px 0}.bar{display:flex;gap:12px;align-items:center;font-size:10px;color:#8b96ac;margin:12px 0}.track{height:7px;background:#19202c;border-radius:8px;flex:1}.track i{height:100%;display:block;border-radius:8px}.bar b{width:65px;text-align:right}.count{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:16px}.count .metric{display:flex;align-items:center;justify-content:space-between;gap:6px}.count b{font-size:29px}.difference{margin-top:10px;display:flex;justify-content:space-between;align-items:center}.difference b{font-size:24px}.tools{padding:0 20px}.tools h3{font-size:12px;color:#7f8ca6;letter-spacing:2px;margin:15px 0 12px}.toggles{display:flex;flex-wrap:wrap;gap:9px}.toggle{padding:11px 13px;border:1px solid #23685e;border-radius:30px;background:#130f24;color:#e3e3f5;font-size:11px;font-weight:750}.toggle:before{content:'●';color:var(--c);margin-right:8px;text-shadow:0 0 11px var(--c)}.toggle span{font-size:9px;color:#9390a7;margin-left:6px}.toggle.off{opacity:.4}.legend{font-size:10px;color:#99a4bd;margin:16px 0 10px;display:flex;gap:10px;flex-wrap:wrap;font-weight:700}.canvas{position:relative;width:100%;touch-action:none;cursor:grab}.canvas svg{display:block;width:100%;height:auto;user-select:none}.floatcounts{display:flex;gap:10px;padding:0 20px;margin-top:4px}.floatcounts div{flex:1;border:1px solid #00dfb5;border-radius:14px;padding:10px;color:#00dfb5;font-size:11px;font-weight:800}.floatcounts div:last-child{border-color:#e64b4b;color:#e64b4b}.floatcounts b{font-size:22px;margin-left:8px}.chartnav{display:flex;align-items:center;gap:8px;padding:10px 20px;border-top:1px solid #202738;flex-wrap:wrap}.chartnav button{border:1px solid #393254;border-radius:8px;color:#bec2d6;background:#0e1421;padding:6px 11px;font-size:11px}.chartnav span{font-size:10px;color:#7b879d;margin-left:auto}.tooltip{min-height:33px;padding:6px 20px;color:#aab6cc;font-size:10px;line-height:1.6}.footer{font-size:9px;line-height:1.6;color:#7c889e;padding:10px 20px 18px}.empty{padding:80px 20px;text-align:center;color:#95a0b6}@media(max-width:460px){.header{padding:20px 16px 16px}.header h2,.price{font-size:22px}.cards{grid-template-columns:1fr;padding:0 16px 18px}.card{min-height:106px}.card strong{font-size:25px}.tools,.detail{padding-left:16px;padding-right:16px}summary{padding:20px 16px;font-size:13px}summary small{max-width:135px;font-size:8px}.toggle{padding:10px 12px}.count .metric{padding:10px}.count small{font-size:8px}.count b{font-size:25px}.metric b{font-size:20px}}

/* Strong neon and readable labels across both visual surfaces. */
.green{color:#00dfb5!important;text-shadow:0 0 5px #00dfb588,0 0 14px #00dfb555!important}
.red{color:#e64b4b!important;text-shadow:0 0 5px #e64b4b88,0 0 14px #e64b4b55!important}
.pup,.prob-up{background:#00dfb5!important;box-shadow:0 0 8px #00dfb588,0 0 22px #00dfb544!important}
.pdown,.prob-down{background:#e64b4b!important;box-shadow:0 0 8px #e64b4b88,0 0 22px #e64b4b44!important}
.prenote,.readerbody small,.finalnote,.analysistext span,.features span,.chartfoot{font-size:11px!important;color:#cbd5e1!important;line-height:1.5!important}
.pretitle,.prebadge,.readerhead,.finaltitle,.motionrow small,.analysistext small,.probbox small,.features strong{font-size:10px!important}
.rhero{filter:drop-shadow(0 0 9px var(--accent))}
.note,.footer,.sub,.card small,.metric small,.tooltip,.chartnav span,summary small{color:#cbd5e1!important;font-size:11px!important}
.floatcounts div{border-color:#00dfb5;box-shadow:0 0 9px #00dfb544}.floatcounts div:last-child{border-color:#e64b4b;box-shadow:0 0 9px #e64b4b44}
.canvas svg rect,.canvas svg line{shape-rendering:geometricPrecision}
@media(max-width:460px){.finalgrid{grid-template-columns:1fr 1fr}.finalcard.motion{grid-column:1 / -1}.features{grid-template-columns:1fr}.prehead{flex-wrap:wrap;gap:6px}.prebadge{max-width:100%}.finalanalysis{grid-template-columns:1fr 90px}}


/* Purple neon outlines, consistent across dashboard and chart cards. */
.rcard,.mini,.section,.close-reader,.reader,.presignal,.refapp>section[style],
.finalclose,.finalcard,.analysisbox,.probbox,.chartbox,
.panel,.card,.metric,details,.floatcounts div{
 border-color:#23685e!important;
 box-shadow:0 0 4px #00dfb51a,inset 0 0 4px #00dfb508!important;
}
.panel{border:1.5px solid #23685e!important;margin:8px 6px!important}
.rcard,.mini,.reader,.presignal,.card,.metric,details{border-width:1.5px!important}
.techrow,.rnav,.chartnav{border-color:#23685e!important}


/* Uniform turquoise presentation. Signal values and timing are unchanged. */
.stApp,[data-testid="stAppViewContainer"]{background:#06121a!important}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp>section[style],
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div{
 background:linear-gradient(125deg,#0c2026,#0a151e)!important;
 border-color:#23685e!important;box-shadow:none!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,.panel .chartnav{border-color:#244047!important}
.refapp .gear,.panel summary:after{color:#00dfb5!important;text-shadow:none!important}
.refapp .finalcard,.refapp .finalclose,.refapp .analysisbox,.refapp .probbox{border-color:#244047!important}
.stRadio label,[data-testid="stButton"] button,.panel .toggle,.panel .chartnav button{
 background:#0a151e!important;border-color:#23685e!important;color:#e3f0ee!important;
}
.panel{background:#06121a!important}


/* JC ALPHA EDGE — champagne claro de referencia; solo CSS */
:root{--jc-gold:#e1c99c;--jc-gold-soft:rgba(225,201,156,.92)}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp .chartbox,
.refapp>section[style],.refapp .tech,.refapp .rconf,
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div,
.panel .chartnav button,.panel .toggle,
#alpha-recent-alerts .ra93-panel,#alpha-recent-alerts .ra93-card{
 border-color:var(--jc-gold-soft)!important;
 box-shadow:0 0 2px rgba(225,201,156,.13)!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,
.refapp .motionrow>div,.panel .chartnav{
 border-color:rgba(225,201,156,.30)!important;
}
.refapp .prebadge,.refapp .readerhead em{
 border-color:var(--jc-gold-soft)!important;
}
.refapp .rtitle{color:#f1d6a5!important;text-shadow:none!important}
.refapp .gear{color:#f1d6a5!important;text-shadow:none!important}
.refapp .rconf{border-color:var(--jc-gold-soft)!important}
.refapp .rlive{color:#e7d5b8!important;border:1px solid var(--jc-gold-soft)!important;border-radius:18px!important;padding:3px 7px!important;bottom:-2px!important}
.refapp .rlive i{background:var(--accent)!important;box-shadow:0 0 9px var(--glow)!important}
/* Colores de señales, alertas, barras y números intactos. */

/* TradingView Lightweight Charts: gestures managed by the native library */
#canvas{height:420px!important;position:relative!important;overflow:hidden!important;touch-action:none!important;-webkit-user-select:none!important;user-select:none!important}
#canvas canvas{touch-action:none!important}
#rsi-pane{position:relative;overflow:hidden}
@media(max-width:480px){#canvas{height:375px!important}}

</style>
<section class="panel">
<!-- Panel BTC/USD y tarjetas visuales retirados. Se conservan los nodos que usa el JavaScript para actualizar datos. -->
<div style="display:none!important" aria-hidden="true"><span id="subtitle"></span><span id="price"></span><span id="live"></span><span id="signal"></span><span id="model"></span><span id="status"></span><span id="updated"></span></div>
<details id="whale"><summary>🐋 WHALE FLOW <small>EN VIVO · TOCA PARA ABRIR</small></summary><div class="detail"><h3>🐋 WHALE FLOW — LIVE</h3><div class="note">Operaciones observadas de Coinbase · últimos 30 s</div><div class="watch" id="watch"></div><div class="metrics"><div class="metric"><small>BUY FLOW</small><b class="green" id="buy"></b></div><div class="metric"><small>SELL FLOW</small><b class="red" id="sell"></b></div><div class="metric"><small>DIFERENCIA</small><b id="diff"></b></div><div class="metric"><small>ACTIVIDAD</small><b id="activity"></b></div><div class="metric"><small>FUERZA DEL DESEQUILIBRIO</small><b id="strength"></b></div></div><div class="bars"><div class="bar">BUY<div class="track"><i id="buybar" style="background:#00dfb5"></i></div><b id="buytotal"></b></div><div class="bar">SELL<div class="track"><i id="sellbar" style="background:#e64b4b"></i></div><b id="selltotal"></b></div></div><div class="count"><div class="metric"><small>🐋 BUY WHALES</small><b class="green" id="buys"></b></div><div class="metric"><small>🐋 SELL WHALES</small><b class="red" id="sells"></b></div></div><div class="metric difference"><small>DIFERENCIA DE OPERACIONES</small><b id="countdiff"></b></div><p class="note">«Whales»: operaciones individuales de al menos $10,000, no personas identificadas. Muestra recibida por la API; puede omitir operaciones entre consultas. Actividad: ritmo de los últimos 10 s frente a los 20 s anteriores. En el laboratorio, el flujo puede apoyar una candidatura solo con confirmación técnica; no decide por sí solo.</p></div></details>
<details id="momentum"><summary>⚡ SHORT-TERM MOMENTUM <small>EN VIVO · TOCA PARA ABRIR</small></summary><div class="detail"><h3>MOVIMIENTO RECIENTE DE BTC</h3><div class="metrics" id="momrows"></div><p class="note">Cambio porcentual calculado por el motor en 3, 5 y 15 minutos. La temporalidad de la gráfica no cambia estos valores.</p></div></details>
<div class="tools"><h3>INDICADORES</h3><div class="toggles" id="toggles"></div><div class="legend" id="legend"></div></div>
<div class="floatcounts"><div>🐋 BUY WHALES <b id="floatbuy"></b></div><div>🐋 SELL WHALES <b id="floatsell"></b></div></div>
<div class="tooltip" id="tooltip">Arrastra velas y escala de precios · pellizca para zoom · AHORA regresa al presente.</div><div class="canvas" id="canvas"></div><div id="rsi-pane" style="height:110px;display:none;background:#06121a;border-top:1px solid #294c69"></div>
<div class="chartnav"><button id="older" aria-label="Velas anteriores">←</button><button id="newer" aria-label="Velas siguientes">→</button><button id="zoomin" aria-label="Acercar">＋</button><button id="zoomout" aria-label="Alejar">−</button><button id="reset">AHORA</button><span id="viewtf"></span></div>
</section>
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<script>
let D=__PAYLOAD__; const $=id=>document.getElementById(id), fmt=(v,n=2)=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:n,maximumFractionDigits:n}), usd=v=>v==null?'—':'$'+fmt(v), compact=v=>v==null?'—':v>=1e6?'$'+(v/1e6).toFixed(2)+'M':v>=1000?'$'+(v/1000).toFixed(0)+'K':'$'+fmt(v,0);
let saved={};try{saved=JSON.parse(localStorage.getItem('btc-neon-panel-v1')||'{}')}catch(e){}
let toggles=Object.assign({ema9:true,ema21:true,vwap:true,volume:true,rsi:true,},saved.toggles),visible=saved.visible||32,offset=saved.offset||0,pricePan=Number.isFinite(saved.pricePan)?saved.pricePan:0;
function persist(){try{localStorage.setItem('btc-neon-panel-v1',JSON.stringify({toggles,visible,offset,pricePan,whale:$('whale').open,momentum:$('momentum').open}))}catch(e){}}
for(const name of ['whale','momentum']){$(name).open=!!saved[name];$(name).addEventListener('toggle',persist)}
function refreshLabels(){
$('subtitle').textContent=D.timeframe.toUpperCase()+' · '+(D.candle_source||'COINBASE')+' · BTC SIGNAL';$('price').textContent=usd(D.price);$('live').textContent=D.price==null?'● SIN COTIZACIÓN':'● PRECIO RECIBIDO';$('model').textContent=fmt(D.signal==='UP'?D.up:D.signal==='DOWN'?D.down:Math.max(D.up,D.down),1)+'%';$('status').textContent=D.rows.length?'DATOS RECIBIDOS':'SIN VELAS';$('updated').textContent='Actualizado '+D.updated;$('viewtf').textContent=D.timeframe+' · VELAS REALES';
const F=D.flow,total=F.buy+F.sell,known=F.ok;
$('watch').textContent=!known?'SIN DATOS DE FLUJO':total===0?'ESPERANDO OPERACIONES':F.direction==='NEUTRAL'?'FLUJO EQUILIBRADO':'WATCH '+F.direction;
for(const [id,value] of [['buy',F.buy],['sell',F.sell],['buytotal',F.buy],['selltotal',F.sell]])$(id).textContent=known?compact(value):'—';
$('diff').textContent=known?compact(Math.abs(F.buy-F.sell))+' '+(F.buy>F.sell?'BUY':F.sell>F.buy?'SELL':'NEUTRAL'):'—';$('diff').className=F.buy>F.sell?'green':'red';$('activity').textContent=known&&F.activity!=null?fmt(F.activity,1)+'×':'—';$('strength').textContent=known&&total?F.strength:'—';
for(const [id,v] of [['buys',F.buys],['sells',F.sells],['floatbuy',F.buys],['floatsell',F.sells]])$(id).textContent=known?v:'—';
$('countdiff').textContent=known?Math.abs(F.buys-F.sells)+' '+(F.buys>F.sells?'BUY':F.sells>F.buys?'SELL':'NEUTRAL'):'—';$('buybar').style.width=(total?100*F.buy/total:0)+'%';$('sellbar').style.width=(total?100*F.sell/total:0)+'%';
$('momrows').replaceChildren();
for(const key of ['mom3','mom5','mom15']){const v=D[key],box=document.createElement('div');box.className='metric';box.innerHTML='<small>'+key.slice(3)+' MINUTOS</small><b class="'+(v>=0?'green':'red')+'">'+(v==null?'—':(v>0?'+':'')+fmt(v,2)+'%')+'</b>';$('momrows').append(box)}
}
refreshLabels();
const colors={ema9:'#f000ff',ema21:'#00eaff',vwap:'#6261ff',volume:'#00d7b0',rsi:'#f000ff'};
for(const [key,label] of Object.entries({ema9:'EMA9',ema21:'EMA21',vwap:'VWAP',volume:'VOLUME',rsi:'RSI'})){const b=document.createElement('button');b.style.setProperty('--c',colors[key]);b.dataset.key=key;b.onclick=()=>{toggles[key]=!toggles[key];persist();draw()};$('toggles').append(b);b.dataset.label=label}
// The original custom SVG/pointer engine has been fully replaced by TradingView Lightweight Charts.
// The surrounding cards, signals, toolbars, Python payload and market calculations remain unchanged.
let lwChart=null, candleSeries=null, volumeSeries=null, overlays={}, levelLines=[], rsiChart=null, rsiSeries=null;
let applyingData=false, syncing=false;
const candleOptions={upColor:'#00dfb5',downColor:'#e64b4b',borderUpColor:'#00dfb5',borderDownColor:'#e64b4b',wickUpColor:'#00dfb5',wickDownColor:'#e64b4b'};
function chartRows(data){return (data.rows||[]).filter(r=>Number.isFinite(r.t)&&[r.open,r.high,r.low,r.close].every(Number.isFinite))
 .map(r=>({time:r.t,open:r.open,high:r.high,low:r.low,close:r.close}));}
function seriesRows(key){return (D.rows||[]).filter(r=>Number.isFinite(r.t)&&Number.isFinite(r[key]))
 .map(r=>({time:r.t,value:r[key]}));}
function refreshToggles(){
 for(const b of $('toggles').children){const k=b.dataset.key;b.className='toggle'+(toggles[k]?'':' off');b.setAttribute('aria-pressed',String(!!toggles[k]));b.innerHTML=b.dataset.label+'<span>'+(toggles[k]?'ON':'OFF')+'</span>'}
 const last=D.rows?.[D.rows.length-1];
 $('legend').innerHTML=last?['ema9','ema21','vwap'].filter(k=>toggles[k]).map(k=>'<span><i style="color:'+colors[k]+'">●</i> '+k.toUpperCase()+' '+usd(last[k])+'</span>').join(''):'';
}
function initChart(){
 if(!window.LightweightCharts){$('canvas').textContent='No se pudo cargar la gráfica de TradingView. Verifica la conexión de internet.';return false;}
 if(lwChart)return true;
 const L=window.LightweightCharts;
 lwChart=L.createChart($('canvas'),{
  width:$('canvas').clientWidth,height:$('canvas').clientHeight,
  layout:{background:{type:L.ColorType.Solid,color:'#06121a'},textColor:'#b9c8d9',fontFamily:'Inter,system-ui,sans-serif',fontSize:11},
  grid:{vertLines:{color:'#142b3a'},horzLines:{color:'#142b3a'}},
  rightPriceScale:{borderColor:'#34546c',scaleMargins:{top:.12,bottom:.17}},
  timeScale:{borderColor:'#34546c',rightOffset:2,barSpacing:11,minBarSpacing:3,timeVisible:true,secondsVisible:false,fixLeftEdge:false,fixRightEdge:false},
  crosshair:{mode:L.CrosshairMode.Normal,vertLine:{color:'#849cb7',style:L.LineStyle.Dashed,labelBackgroundColor:'#20354c'},horzLine:{color:'#849cb7',style:L.LineStyle.Dashed,labelBackgroundColor:'#20354c'}},
  kineticScroll:{touch:true,mouse:true},
  handleScroll:{mouseWheel:true,pressedMouseMove:true,horzTouchDrag:true,vertTouchDrag:true},
  handleScale:{axisPressedMouseMove:{time:true,price:true},mouseWheel:true,pinch:true,axisDoubleClickReset:true}
 });
 candleSeries=lwChart.addCandlestickSeries({...candleOptions,priceFormat:{type:'price',precision:2,minMove:.01},lastValueVisible:true,priceLineVisible:true});
 for(const k of ['ema9','ema21','vwap'])overlays[k]=lwChart.addLineSeries({color:colors[k],lineWidth:2,visible:!!toggles[k],lastValueVisible:false,priceLineVisible:false,...(k==='vwap'?{lineStyle:L.LineStyle.Dashed}:{})});
 volumeSeries=lwChart.addHistogramSeries({priceScaleId:'',visible:!!toggles.volume,priceLineVisible:false,lastValueVisible:false});
 volumeSeries.priceScale().applyOptions({scaleMargins:{top:.82,bottom:0}});
 rsiChart=L.createChart($('rsi-pane'),{
  width:$('rsi-pane').clientWidth,height:110,
  layout:{background:{type:L.ColorType.Solid,color:'#06121a'},textColor:'#b9c8d9',fontSize:10},
  grid:{vertLines:{color:'#142b3a'},horzLines:{color:'#142b3a'}},
  rightPriceScale:{borderColor:'#34546c'},timeScale:{visible:false,borderColor:'#34546c'},
  handleScroll:false,handleScale:false,crosshair:{mode:L.CrosshairMode.Normal}
 });
 rsiSeries=rsiChart.addLineSeries({color:colors.rsi,lineWidth:2,priceLineVisible:false,lastValueVisible:true});
 // Keep RSI time aligned with the BTC chart when panning/zooming.
 lwChart.timeScale().subscribeVisibleLogicalRangeChange(range=>{
  if(!range||syncing)return;
  syncing=true;try{rsiChart.timeScale().setVisibleLogicalRange(range)}catch(_){}syncing=false;
  if(!applyingData)persistView();
 });
 lwChart.subscribeCrosshairMove(param=>{
  if(!param||!param.time||!param.seriesData){return;}
  const r=param.seriesData.get(candleSeries);if(!r)return;
  const date=new Date(Number(param.time)*1000).toLocaleString('en-US',{timeZone:'America/New_York'});
  $('tooltip').textContent=date+' · O '+fmt(r.open)+' H '+fmt(r.high)+' L '+fmt(r.low)+' C '+fmt(r.close);
 });
 const resize=()=>{if(!lwChart)return;lwChart.applyOptions({width:$('canvas').clientWidth,height:$('canvas').clientHeight});rsiChart.applyOptions({width:$('rsi-pane').clientWidth,height:110})};
 if(window.ResizeObserver){new ResizeObserver(resize).observe($('canvas'));new ResizeObserver(resize).observe($('rsi-pane'))}else window.addEventListener('resize',resize);
 return true;
}
function persistView(){
 if(!lwChart)return;
 const range=lwChart.timeScale().getVisibleLogicalRange();
 if(!range)return;
 const n=D.rows.length;visible=Math.max(12,Math.round(range.to-range.from));offset=Math.max(0,Math.round((n-1)-range.to));persist();
}
function redrawData(preserve=true){
 refreshToggles();if(!initChart())return;
 applyingData=true;
 let oldRange=preserve?lwChart.timeScale().getVisibleLogicalRange():null;
 const newC=chartRows(D),newN=newC.length;
 if(!newN){applyingData=false;return;}
 candleSeries.setData(newC);
 for(const k of ['ema9','ema21','vwap']){overlays[k].setData(seriesRows(k));overlays[k].applyOptions({visible:!!toggles[k]});}
 volumeSeries.setData((D.rows||[]).filter(r=>Number.isFinite(r.t)&&Number.isFinite(r.volume)).map(r=>({time:r.t,value:r.volume,color:r.close>=r.open?'#00dfb573':'#e64b4b73'})));
 volumeSeries.applyOptions({visible:!!toggles.volume});
 rsiSeries.setData(seriesRows('rsi'));
 $('rsi-pane').style.display=toggles.rsi?'block':'none';
 for(const l of levelLines)candleSeries.removePriceLine(l);levelLines=[];
 for(const [value,label,color] of [[D.target,'TARGET','#f1c46b'],[D.support,'SUPPORT','#00dfb5'],[D.resistance,'RESISTANCE','#e64b4b']]){
  if(Number.isFinite(value))levelLines.push(candleSeries.createPriceLine({price:value,color,lineWidth:1,lineStyle:LightweightCharts.LineStyle.Dashed,axisLabelVisible:true,title:label}));
 }
 try{
  if(oldRange&&preserve){
   // Preserve the user's camera even when a new candle arrives.
   // Move one logical bar if old range was already anchored to the live edge.
   lwChart.timeScale().setVisibleLogicalRange(oldRange);
  }else if(saved.visible){
   lwChart.timeScale().setVisibleLogicalRange({from:Math.max(0,newN-saved.visible-saved.offset),to:newN-1-saved.offset});
  }else{
   // Show recent candles at a readable size, with only two future candle spaces.
   const count=Math.min(35,newN);
   lwChart.timeScale().setVisibleLogicalRange({from:newN-count-0.5,to:newN+1.5});
  }
 }catch(_) {lwChart.timeScale().fitContent()}
 applyingData=false;
 try{jcGuardian.observe(D)}catch(_){}
}

// A native series primitive: actor, floor and impacts all use actual chart coordinates.
// Not a separate overlay, not a signal generator, not a trading rule.
const jcGuardian=(()=>{
 const assets=["data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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"];
 const walkAssets=["data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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","data:image/webp;base64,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"];
 const eyeAnchors=[[0.501,0.421],[0.66,0.402],[0.585,0.464],[0.507,0.296],[0.518,0.42],[0.6,0.54]];
 const shades={UP:'#00ffd5',DOWN:'#ff557a',TARGET:'#ffd17c',IDLE:'#63e7ff'};
 const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches||false;
 const load=src=>{const i=new Image();i.src=src;return i};
 const poses=assets.map(load),walk=walkAssets.map(load);
 let installed=false,requestPaint=null,raf=0,lastRequest=-Infinity,receipt=0,inView=true;
 let market=null,flowSide=null,flowUntil=0,special=null;
 let previousPrice=null,previousTarget=null,previousTF=null;
 let route=null,cycleStart=0,observer=null,lastPaint=null;
 function observe(data){
  const now=performance.now();market=data;receipt=now;
  const price=data.mascot_live&&Number.isFinite(data.price)?data.price:null;
  const target=Number.isFinite(data.target)?data.target:null;
  const sameRound=previousTF===data.timeframe&&target!==null&&target===previousTarget;
  if(previousTF!==data.timeframe){route=null;cycleStart=now}
  if(!sameRound){special=null;previousPrice=null}
  const event=data.mascot_event;
  const age=Number.isFinite(event?.t)&&Number.isFinite(data.mascot_stamp)?data.mascot_stamp-event.t:Infinity;
  const buys=Number(data.flow?.buys||0),sells=Number(data.flow?.sells||0);
  // Match the existing large-trade counters exactly. Equal counts are neutral.
  flowSide=data.flow?.ok&&event&&age>=0&&age<30&&buys!==sells?(buys>sells?'UP':'DOWN'):null;
  flowUntil=flowSide?now+(30-age)*1000:0;
  if(sameRound&&previousPrice!==null&&price!==null&&
    ((previousPrice<target&&price>=target)||(previousPrice>target&&price<=target))){
   special={start:now,end:now+2200};
  }
  previousPrice=price;previousTarget=target;previousTF=data.timeframe;
  if(!installed&&typeof candleSeries?.attachPrimitive==='function'){
   // attachPrimitive is part of the exact Lightweight Charts 4.2 series API.
   candleSeries.attachPrimitive(guardianPrimitive);installed=true;
  }
  if(requestPaint)requestPaint();
 }
 function startPump(){
  if(raf)return;
  const pump=now=>{
   raf=0;if(!requestPaint)return;
   raf=requestAnimationFrame(pump);
   if(!inView||document.hidden||now-receipt>35000||now-lastRequest<50)return;
   lastRequest=now;requestPaint();
  };
  raf=requestAnimationFrame(pump);
 }
 function chooseRoute(scale,rows,W,w){
  // Keep the same real candle timestamps until a resize/pan takes them out of the pane.
  const coord=t=>{try{return scale.timeToCoordinate(t)}catch(_){return null}};
  if(route&&route.tf===market.timeframe){
   const x0=coord(route.a),x1=coord(route.b);
   if(Number.isFinite(x0)&&Number.isFinite(x1)&&x0>=w*.46&&x1<=W-w*.46&&x1-x0>=24)
     return {x0,x1,a:route.a,b:route.b};
  }
  const arr=[];
  for(const row of rows){
   const x=coord(row.t);if(Number.isFinite(x)&&x>=w*.46&&x<=W-w*.46)arr.push({x,t:row.t});
  }
  if(!arr.length)return null;
  const a=arr[0];
  let b=arr[Math.max(0,Math.floor((arr.length-1)*.68))];
  if(b.x-a.x<24)b=arr[arr.length-1];
  route={tf:market.timeframe,a:a.t,b:b.t};
  return {x0:a.x,x1:b.x,a:a.t,b:b.t};
 }
 function drawBolt(g,x1,y1,x2,y2,color,phase,fade){
  const line=(branch=0)=>{
   g.beginPath();g.moveTo(x1,y1);
   const count=Math.max(9,Math.floor(Math.hypot(x2-x1,y2-y1)/11));
   for(let i=1;i<count;i++){
    const q=i/count,wave=(Math.sin(i*3.7+phase*.041+branch*4)+.4*Math.sin(i*5.4-phase*.057))*Math.sin(Math.PI*q)*(branch?13:8);
    g.lineTo(x1+(x2-x1)*q,y1+(y2-y1)*q+wave);
   }g.lineTo(x2,y2);
  };
  g.save();g.globalAlpha=fade;g.lineCap='round';g.lineJoin='round';
  g.shadowBlur=12;g.shadowColor='#b275ff';g.strokeStyle='#a16bff';g.lineWidth=5;line();g.stroke();
  g.shadowBlur=7;g.shadowColor=color;g.strokeStyle=color;g.lineWidth=2.4;line();g.stroke();
  g.shadowBlur=0;g.strokeStyle='#f4ffff';g.lineWidth=1;line();g.stroke();
  g.globalAlpha=fade*.45;g.strokeStyle='#c5a5ff';g.lineWidth=1;line(1);g.stroke();
  g.globalAlpha=fade;g.shadowBlur=9;g.shadowColor=color;g.strokeStyle=color;
  const wave=(phase%400)/400;
  g.beginPath();g.arc(x2,y2,3+wave*13,0,Math.PI*2);g.stroke();
  for(let i=0;i<7;i++){
   const a=i*2.399,r=4+wave*18*(.65+(i%3)*.2);
   g.fillStyle=i%2?color:'#fff';g.beginPath();g.arc(x2+Math.cos(a)*r,y2+Math.sin(a)*r,1.3,0,Math.PI*2);g.fill();
  }g.restore();
 }
 function sprite(g,img,cx,footY,w,h,mirror,tone,active){
  if(!img?.complete||!img.naturalWidth)return;
  g.save();g.translate(cx,footY-h);
  if(mirror)g.scale(-1,1);
  g.shadowColor=tone;g.shadowBlur=active?8:2;
  g.drawImage(img,-w/2,0,w,h);g.restore();
 }
 function render(g,W,H,now){
  const data=market;
  if(!data||!Array.isArray(data.rows)||!data.rows.length||now-receipt>=35000||W<120||H<100)return;
  const rows=data.rows,scale=lwChart.timeScale();
  const current=rows[rows.length-1];
  const lastX=scale.timeToCoordinate(current.t);
  const range=scale.getVisibleLogicalRange();
  // Do not keep a live mascot on unrelated historical candle ranges.
  if(!range||range.to<rows.length-1||!Number.isFinite(lastX)||lastX<0||lastX>W)return;
  const w=Math.min(120,Math.max(83,W*.28)),h=w;
  const path=chooseRoute(scale,rows,W,w);if(!path)return;
  const attachedRows=rows.filter(r=>r.t>=path.a&&r.t<=path.b&&Number.isFinite(r.low));
  let floorPrice=data.support;
  let floorY=Number.isFinite(floorPrice)?candleSeries.priceToCoordinate(floorPrice):null;
  // Prefer the actual support line; if offscreen use an actual visible candle low.
  if(!Number.isFinite(floorY)||floorY<h+6||floorY>H-6){
   const visibleLows=attachedRows.map(r=>r.low).sort((a,b)=>a-b);
   floorPrice=null;floorY=null;
   for(const low of visibleLows){
    const y=candleSeries.priceToCoordinate(low);
    if(Number.isFinite(y)&&y>=h+6&&y<=H-6){floorPrice=low;floorY=y;break}
   }
  }
  if(!Number.isFinite(floorY))return;
  if(!cycleStart)cycleStart=now;
  const cycle=((now-cycleStart)%8000+8000)%8000;
  let position,walking,mirror;
  if(cycle<2800){position=cycle/2800;walking=true;mirror=false}
  else if(cycle<4800){position=1;walking=false;mirror=false}
  else if(cycle<7600){position=1-(cycle-4800)/2800;walking=true;mirror=true}
  else{position=0;walking=false;mirror=false}
  const canWalk=path.x1-path.x0>=24&&!reduced;
  if(!canWalk){position=.35;walking=false;mirror=false}
  // Each position is interpolated between two real candle times in the native time scale.
  const cx=path.x0+(path.x1-path.x0)*position;
  if(special&&now>=special.end)special=null;
  if(special){walking=false;mirror=false}
  const side=special?'TARGET':(flowSide&&now<flowUntil?flowSide:null);
  const level=special?data.target:side==='UP'?data.resistance:side==='DOWN'?data.support:null;
  const levelY=Number.isFinite(level)?candleSeries.priceToCoordinate(level):null;
  const shotPhase=special?now-special.start:cycle-2800;
  const attack=!!(side&&Number.isFinite(levelY)&&levelY>=1&&levelY<=H-1&&!walking&&!reduced&&shotPhase>=250&&shotPhase<1900);
  const charging=!!(side&&!walking&&!reduced&&shotPhase>=0&&shotPhase<250);
  const tone=side?shades[side]:shades.IDLE;
  let image,pose=1;
  if(walking){
   // The artwork contains eight genuine leg/arm walking poses; no static-image slide.
   const travel=mirror?cycle-4800:cycle;
   const frame=Math.floor(travel/105)%walk.length;
   image=walk[frame];
  }else{
   if(charging)pose=2;
   else if(attack)pose=levelY<floorY-h*.53-18?3:levelY>floorY-h*.53+18?5:4;
   else pose=cycle>=7600?0:1;
   image=poses[pose];
  }
  // Only paint inside the chart's candle pane; never over axes, volume card, or outside graph.
  g.save();g.beginPath();g.rect(0,0,W,H);g.clip();
  g.save();g.globalAlpha=.35;g.fillStyle=tone;
  g.beginPath();g.ellipse(cx,floorY,w*.23,2.5,0,0,Math.PI*2);g.fill();g.restore();
  const eye=eyeAnchors[pose]||[.57,.4];
  const eyeX=cx-w*.5+w*eye[0],eyeY=floorY-h+h*eye[1];
  if(attack){
   // The impact meets the live candle's actual x coordinate and the actual plotted price level.
   const time=shotPhase-250,fade=Math.min(1,time/125,(1900-shotPhase)/180);
   drawBolt(g,eyeX,eyeY,lastX,levelY,tone,time,Math.max(0,fade));
  }
  sprite(g,image,cx,floorY,w,h,mirror,tone,attack||charging);
  if(attack){
   g.save();g.shadowBlur=8;g.shadowColor=tone;g.fillStyle='#ecffff';
   g.beginPath();g.arc(eyeX,eyeY,1.6,0,Math.PI*2);g.fill();g.restore();
  }
  g.restore();
  lastPaint={x:cx,y:floorY,floorPrice,walking,mirror,side:side||'IDLE',attack};
 }
 const paneRenderer={draw(target){
  // 4.2 native Drawing Primitive canvas API; coordinates are CSS pixels.
  target.useMediaCoordinateSpace(({context,mediaSize})=>{
   try{render(context,mediaSize.width,mediaSize.height,performance.now())}catch(_){}
  });
 }};
 const paneView={zOrder:()=> 'top',renderer:()=>paneRenderer};
 const guardianPrimitive={
  attached({requestUpdate}){
   requestPaint=requestUpdate;
   if(window.IntersectionObserver){
    observer=new IntersectionObserver(entries=>{inView=entries.some(e=>e.isIntersecting);if(inView&&requestPaint)requestPaint()});
    observer.observe($('canvas'));
   }
   startPump();
  },
  detached(){
   if(raf)cancelAnimationFrame(raf);raf=0;requestPaint=null;
   observer?.disconnect();observer=null;installed=false;
  },
  paneViews:()=>[paneView],
  updateAllViews(){}
 };
 return {observe};
})();

function draw(){redrawData(true)}
$('zoomin').onclick=()=>{if(!lwChart)return;const t=lwChart.timeScale(),r=t.getVisibleLogicalRange();if(r){const m=(r.from+r.to)/2,w=(r.to-r.from)*.72;t.setVisibleLogicalRange({from:m-w/2,to:m+w/2})}};
$('zoomout').onclick=()=>{if(!lwChart)return;const t=lwChart.timeScale(),r=t.getVisibleLogicalRange();if(r){const m=(r.from+r.to)/2,w=(r.to-r.from)*1.35;t.setVisibleLogicalRange({from:m-w/2,to:m+w/2})}};
$('older').onclick=()=>{if(!lwChart)return;lwChart.timeScale().scrollToPosition(lwChart.timeScale().scrollPosition()+10,false)};
$('newer').onclick=()=>{if(!lwChart)return;lwChart.timeScale().scrollToPosition(lwChart.timeScale().scrollPosition()-10,false)};
$('reset').onclick=()=>{if(!lwChart)return;lwChart.timeScale().scrollToRealTime();persistView()};
// Controls call draw(), so toggles update the native series without a new chart element.
window.addEventListener('message',function(event){
 if(!event.data||event.data.kind!=='alpha-chart-update')return;
 const next=event.data.payload;
 if(!next||!Array.isArray(next.rows))return;
 const previous=D;
 const sameTimeframe=previous.timeframe===next.timeframe;
 D=next;refreshLabels();
 if(!initChart())return;
 if(!sameTimeframe){redrawData(false);return;}
 // Native data update never rebuilds the canvas; gestures and scroll are preserved.
 redrawData(true);
});
draw();
</script></html>'''


def signal_requirement_view(sig, seconds_left):
    return _entry_route_checks(sig, seconds_left)


def render_signal_requirements(sig, round_signal, market, seconds_left, now=None):
    """One visual box for individual conditions; never changes confirmation."""
    view = signal_requirement_view(sig, seconds_left)
    state = round_signal.get('round_state') or {}
    now = now or datetime.now(timezone.utc)
    end = pd.to_datetime((market or {}).get('close_time'), utc=True, errors='coerce')
    closed = seconds_left is not None and seconds_left <= 0
    if not pd.isna(end):
        closed = closed or end <= pd.Timestamp(now)
    ready = view['valid'] and bool(state) and not closed and not pd.isna(end)
    side = sig.get('candidate')
    if side not in ('UP', 'DOWN'):
        # La dirección histórica no decide qué requisitos se inspeccionan.
        # Sin candidatura válida, mostrar el lado de mayor evidencia ACTUAL,
        # sin convertirlo en señal oficial.
        current_score = sig.get('final_score')
        if current_score is not None:
            try:
                value = float(current_score)
                if np.isfinite(value) and value != 0:
                    side = 'UP' if value > 0 else 'DOWN'
            except (TypeError, ValueError):
                pass
    if side not in ('UP', 'DOWN') and view['valid']:
        side = max(('UP', 'DOWN'), key=lambda d: max(r['met']/r['total'] for r in view['sides'][d]))
    checks = []
    if view['valid'] and side in ('UP', 'DOWN'):
        routes = view['sides'][side]
        # Mostrar solo rutas de tendencia y entrada temprana.
        complete = [r for r in routes if r['complete']]
        route = complete[0] if complete else max(routes, key=lambda r: r['met']/r['total'])
        checks = route['checks']
    total = len(checks)
    met = sum(bool(ok) for _, ok in checks) if ready else 0
    # Cada nombre corresponde al mismo booleano que controla su barra.
    bars = ''.join(
        '<div class="sq-item"><i' + (' class="sq-on"' if ready and ok else '') +
        ' title="' + html.escape(label, quote=True) + '"></i>' +
        '<span>' + html.escape(label) + '</span></div>'
        for label, ok in checks
    )
    label = 'REQUISITOS ' + side if side in ('UP','DOWN') else 'REQUISITOS DE LA SEÑAL'
    note = 'RONDA TERMINADA' if closed else 'ESPERANDO DATOS' if not ready else 'Cada barra representa un requisito.'
    number = str(met) + '<small>/' + str(total) + '</small>' if total else '—'
    return '<style>.sq-box{margin:12px 0;padding:18px;border:1px solid #23685e;border-radius:18px;background:linear-gradient(125deg,#0c2026,#0a151e);color:#eef5f8}.sq-title{font-size:11px;font-weight:800;letter-spacing:1.5px;color:#8ca1ab}.sq-number{font-size:38px;font-weight:900;margin:14px 0;line-height:1.1}.sq-number small{font-size:20px;color:#81949f}.sq-bars{display:flex;gap:7px;margin:14px 0}.sq-bars .sq-item{flex:1;min-width:0;text-align:center}.sq-bars i{display:block;height:7px;width:100%;background:#1d3038;border-radius:9px}.sq-bars .sq-item span{display:block;margin-top:7px;font-size:9px;line-height:1.25;color:#a5b6be;overflow-wrap:anywhere}.sq-bars .sq-on{background:#00dfb5;box-shadow:0 0 10px #00dfb54d}.sq-note{font-size:11px;color:#a5b6be}.sq-down .sq-bars .sq-on{background:#e64b4b;box-shadow:0 0 10px #e64b4b4d}</style><section class="sq-box' + (' sq-down' if side == 'DOWN' else '') + '"><div class="sq-title">' + label + '</div><div class="sq-number">' + number + '</div><div class="sq-bars">' + bars + '</div><div class="sq-note">' + note + '</div></section>'


@st.fragment(run_every="2s")
def live_dashboard():
    btc_error = ""
    live_price_error = ""
    kalshi_error = ""
    kalshi_live_error = ""

    try:
        btc_df = add_indicators(get_btc_data())
        btc_ok = True
    except Exception as error:
        btc_ok = False
        btc_error = str(error)
        btc_df = None

    try:
        market = get_kalshi_btc_market()
        kalshi_ok = market is not None
        if market and market.get("_round_refresh_error"):
            kalshi_error = market["_round_refresh_error"]
    except Exception as error:
        kalshi_ok = False
        kalshi_error = str(error)
        market = None

    try:
        coinbase_live_price = get_btc_live_price()
        coinbase_live_ok = True
    except Exception as error:
        coinbase_live_ok = False
        live_price_error = str(error)
        coinbase_live_price = (
            float(btc_df.iloc[-1]["close"]) if btc_ok else None
        )

    kalshi_live_price = None
    kalshi_live_ok = False

    if market:
        try:
            kalshi_live_price = get_kalshi_live_btc(market)
            kalshi_live_ok = True
        except Exception as error:
            kalshi_live_error = str(error)

    if kalshi_live_price is not None:
        live_btc_price = kalshi_live_price
        source = "KALSHI LIVE"
    else:
        live_btc_price = coinbase_live_price
        source = (
            "COINBASE"
            if coinbase_live_ok else
            "COINBASE CANDLE" if live_btc_price is not None else "SIN DATOS"
        )

    if market:
        ticker = market.get("ticker", "--")
        target = get_target_from_market(market)
        seconds_left = get_seconds_remaining(market)
    else:
        ticker = "--"
        target = None
        seconds_left = None

    # Una sola lectura de Whale Flow por ciclo; la misma alimenta el panel.
    try:
        whale = get_coinbase_whale_flow()
    except Exception:
        whale = None

    if btc_ok:
        sig = build_signal(
            btc_df, target, seconds_left, live_btc_price, source, whale=whale,
            round_close_time=(market or {}).get("close_time"),round_ticker=ticker
        )
    else:
        _TRACE_CONTEXT.build_id = None
        _TRACE_CONTEXT.build_payload = None
        sig = {
            "data_valid": False,
            "data_error": btc_error,
            "price": live_btc_price if live_btc_price is not None else 0,
            "candle_price": 0,
            "rsi": 50,
            "mom3": 0,
            "mom5": 0,
            "mom15": 0,
            "vol_ratio": 0,
            "ema": "N/A",
            "technical_score": 0,
            "target_score": 0,
            "final_score": 0,
            "distance": None,
            "distance_pct": None,
            "momentum": "NEUTRAL",
            "up_probability": 50,
            "down_probability": 50,
        }

    round_signal = process_round_signal(
        ticker, sig, market, seconds_left
    )
    # Cinta live de segundos para el Lector de Cierre.
    update_micro_tape(ticker, live_btc_price, source)
    micro = micro_reading()
    # El panel permanece visible; solo la predicción se activa en los últimos 90 segundos.
    # La cinta de precios y las métricas continúan actualizándose durante toda la ronda.
    reader_active = seconds_left is not None and 0 < seconds_left <= 90
    reader = closing_reader(sig, round_signal, seconds_left, micro)
    if not btc_ok:
        reader = {**reader, "percent":0, "headline":"SIN DATOS ACTUALES",
                  "note":"No se puede validar la señal hasta recuperar las velas."}
    reader_percent_label = f"{reader['percent']}%" if reader.get("direction") and btc_ok else "—"
    if seconds_left is not None and seconds_left <= 0:
        # El reloj y el precio instantáneo no prueban la liquidación oficial.
        reader = {**reader, "percent": 0,
                  "headline": "RONDA TERMINADA · RESULTADO PENDIENTE",
                  "note": "Esperando verificación del resultado oficial de Kalshi."}
        reader_percent_label = "—"

    # Whale Flow: panel visual y apoyo opcional a candidatura en el laboratorio.
    # No se consulta por segunda vez ni modifica las confirmaciones temporales.

    state = round_signal.get("round_state")
    active = state.get("active_direction") if state else None
    current_signal_data = btc_ok and sig.get("data_valid") is not False

    # Read-only notices. These do not alter the official UP/DOWN or trading.
    # Render del panel de ballenas. Solo visual; no altera el motor v4.6.1.
    try:
        order_book = get_coinbase_order_book()
    except Exception:
        order_book = None
    order_flow = get_order_flow_advisory(whale)

    if active == "UP":
        accent = "#00dfb5"
        glow = "rgba(0,223,181,.46)"
        soft = "rgba(0,223,181,.10)"
        hero = "↑ UP"
        confidence = sig["up_probability"]
    elif active == "DOWN":
        accent = "#e64b4b"
        glow = "rgba(230,75,75,.45)"
        soft = "rgba(230,75,75,.10)"
        hero = "↓ DOWN"
        confidence = sig["down_probability"]
    else:
        accent = "#38bdf8"
        glow = "rgba(56,189,248,.30)"
        soft = "rgba(56,189,248,.09)"
        hero = None
        confidence = max(
            sig["up_probability"], sig["down_probability"]
        )

    market_live = kalshi_ok and live_btc_price is not None

    distance = sig["distance"]
    distance_pct = sig.get("distance_pct")
    up = int(sig["up_probability"])
    down = int(sig["down_probability"])
    target_text = f"${target:,.0f}" if target is not None else "--"
    countdown = format_countdown(seconds_left)

    if distance is None:
        distance_text, distance_sub = "--", "SIN TARGET"
        distance_color = "#94a3b8"
    else:
        distance_text = f"${abs(distance):,.0f}"
        distance_sub = f"{abs(distance_pct):.2f}%"
        distance_color = "#00dfb5" if distance > 0 else "#e64b4b" if distance < 0 else "#94a3b8"
    first_signal, first_time = "--", "--"
    first_display = st.session_state.get("first_signal_display")
    if first_display is not None and first_display[0] != ticker:
        st.session_state.pop("first_signal_display")
        first_display = None
    if first_display is None and active in ("UP", "DOWN") and state.get("ticker") == ticker:
        side = state.get("first_direction")
        signal_dt = state.get("first_signal_time")
        if side in ("UP", "DOWN") and signal_dt is not None:
            if signal_dt.tzinfo is None:
                signal_dt = signal_dt.replace(tzinfo=timezone.utc)
            clock = signal_dt.astimezone(ZoneInfo("America/New_York")).strftime("%-I:%M %p")
            first_display = (ticker, side, clock)
            st.session_state["first_signal_display"] = first_display
    if first_display is not None:
        _, first_signal, first_time = first_display
    first_color = {"UP": "#00dfb5", "DOWN": "#e64b4b"}.get(first_signal, "#38bdf8")

    # Etiqueta visual en español; el motor conserva internamente BULL/BEAR.
    ema_display = "ALCISTA" if sig.get("ema") == "BULL" else "BAJISTA" if sig.get("ema") == "BEAR" else sig.get("ema", "N/A")

    # PRESEÑAL independiente: permanece visible toda la ronda y NO copia
    # las probabilidades oficiales.
    ut = sig.get("ut_signal") or {}
    pre = sig.get("presignal") or build_presignal(sig, seconds_left)
    pre_direction = pre["direction"]
    pre_percent = pre["percent"]

    if pre_direction == "UP":
        pre_color, pre_bg, pre_glow = "#00dfb5", "rgba(18,91,57,.26)", "rgba(0,223,181,.20)"
        pre_label = "POSIBLE UP"
    elif pre_direction == "DOWN":
        pre_color, pre_bg, pre_glow = "#e64b4b", "rgba(104,25,37,.28)", "rgba(230,75,75,.20)"
        pre_label = "POSIBLE DOWN"
    else:
        pre_color, pre_bg, pre_glow = "#38bdf8", "rgba(24,73,101,.24)", "rgba(56,189,248,.18)"
        pre_label = "NEUTRAL"

    pre_badge = "COINCIDE CON LA SEÑAL" if active in ("UP", "DOWN") and pre_direction == active else "DIFIERE DE LA SEÑAL" if active in ("UP", "DOWN") and pre_direction in ("UP", "DOWN") else "OBSERVANDO"

    pre_html = f'''<section class="presignal" style="--precolor:{pre_color};--prebg:{pre_bg};--preglow:{pre_glow}">
      <div class="prehead"><span class="pretitle">PRESEÑAL</span><span class="prebadge">{pre_badge}</span></div>
      <div class="premain"><span class="predirection">{pre_label}</span><span class="prepercent">{pre_percent}%</span></div>
      <div class="prebar"><b style="width:{pre_percent}%"></b></div>
    </section>'''

    if active == "UP":
        hero_arrow, hero_word = "", "UP"
        btc_delta = f"{sig['mom3']:+.2f}%"
    elif active == "DOWN":
        hero_arrow, hero_word = "", "DOWN"
        btc_delta = f"{sig['mom3']:+.2f}%"
    else:
        hero_arrow, hero_word = "•", "ESPERANDO"
        btc_delta = f"{sig['mom3']:+.2f}%"

    ema_class = "green" if sig["ema"] == "BULL" else "red"
    rsi_class = "green" if sig["rsi"] >= 55 else "red" if sig["rsi"] <= 45 else ""
    mom_class = "green" if sig["mom3"] > 0 else "red" if sig["mom3"] < 0 else ""
    time_pct = max(0, min(100, int((seconds_left or 0) / 900 * 100)))

    # Panel de cierre de últimos segundos — solo lectura; NO cambia la señal principal.
    c30 = float(micro.get("change_30s", 0.0) or 0.0)
    c10 = float(micro.get("change_10s", 0.0) or 0.0)
    c5 = float(micro.get("change_5s", 0.0) or 0.0)
    motion_labels = {}
    for window in (5, 10, 30):
        value = micro.get(f"change_{window}s")
        motion_labels[window] = "—" if value is None else f"{'↑' if value > 0 else '↓' if value < 0 else '→'}<br>{value:+.0f}"
    speed_ready = micro.get("change_10s") is not None
    speed10 = c10 / 10.0
    speed_word = "SUBIENDO" if speed10 > 0.15 else "BAJANDO" if speed10 < -0.15 else "ESTABLE"
    speed_arrow = "↑" if speed10 > 0.15 else "↓" if speed10 < -0.15 else "→"
    speed_value = f"{speed10:+.1f}/s" if speed_ready else "—"
    if not speed_ready:
        speed_word, speed_arrow = "REUNIENDO DATOS", ""
    speed_color = "#00dfb5" if speed10 > 0.15 else "#e64b4b" if speed10 < -0.15 else "#94a3b8"
    market_side = "UP" if (distance or 0) > 0 else "DOWN" if (distance or 0) < 0 else "NEUTRAL"
    abs_final_distance = abs(distance or 0)

    # En el tramo final, tiempo + posición REAL frente al target mandan en este cuadro.
    # Así no muestra "CIERRE MUY DISPUTADO" solo porque la señal vieja o la velocidad
    # contradigan el lado que realmente está ganando a segundos del cierre.
    if seconds_left is not None and seconds_left <= 60 and market_side != "NEUTRAL":
        final_status = f"VENTAJA ACTUAL {market_side}"
        final_note = (
            f"Quedan {seconds_left}s · BTC está ${abs_final_distance:,.0f} "
            f"{'arriba' if distance > 0 else 'abajo'} del target · "
            f"ahora favorece {market_side}."
        )
    elif active in ("UP", "DOWN"):
        if market_side == active and ((active == "UP" and speed10 >= -0.15) or (active == "DOWN" and speed10 <= 0.15)):
            final_status = f"AÚN FAVORABLE A {active}"
            final_note = f"El precio se mantiene {'sobre' if active == 'UP' else 'bajo'} el target, con presión inmediata controlada."
        elif market_side != "NEUTRAL" and market_side != active and abs_final_distance >= 5:
            final_status = f"POSICIÓN ACTUAL {market_side}"
            final_note = f"BTC está al otro lado del target y la lectura actual favorece {market_side}."
        else:
            final_status = f"AÚN FAVORABLE A {market_side}" if market_side != "NEUTRAL" else "SIN VENTAJA CLARA"
            final_note = "La lectura sigue el lado actual del target y el movimiento reciente."
    else:
        final_status = f"VENTAJA FINAL {market_side}" if market_side != "NEUTRAL" else "SIN VENTAJA FINAL"
        final_note = "Lectura independiente basada en distancia, tiempo restante y movimiento de los últimos segundos."
    if seconds_left is None or seconds_left > 60:
        # Fuera del tramo final, esto describe posición, no pronostica cierre.
        final_status = f"POSICIÓN ACTUAL {market_side}" if market_side != "NEUTRAL" else "SIN VENTAJA ACTUAL"
        final_note = "Posición actual frente al target; todavía no es una lectura del cierre final."
    if seconds_left is not None and seconds_left <= 0:
        final_status = "RESULTADO OFICIAL PENDIENTE"
        final_note = "El precio mostrado al terminar no confirma la liquidación del contrato."
    final_distance_label = f"${abs(distance):,.0f}" if distance is not None else "—"
    final_dist_pct_label = f"{abs(distance_pct):.2f}%" if distance_pct is not None else "SIN TARGET"
    final_panel = f'''<div class="finalclose">
      <div class="finalgrid">
        <div class="finalcard motion"><div class="finaltitle">▥ &nbsp; MOVIMIENTO ÚLTIMOS SEGUNDOS</div><div class="motionrow">
          <div><small>30s</small><b style="color:{'#00dfb5' if c30>=0 else '#e64b4b'}">{motion_labels[30]}</b></div>
          <div><small>10s</small><b style="color:{'#00dfb5' if c10>=0 else '#e64b4b'}">{motion_labels[10]}</b></div>
          <div><small>5s</small><b style="color:{'#00dfb5' if c5>=0 else '#e64b4b'}">{motion_labels[5]}</b></div>
        </div></div>
        <div class="finalcard distance"><div class="finaltitle">▥ &nbsp; DISTANCIA AL TARGET</div><div class="finalbig" style="color:{distance_color}">{final_distance_label}</div><div class="finalsub" style="color:{distance_color}">{final_dist_pct_label}</div></div>
        <div class="finalcard speed"><div class="finaltitle">VELOCIDAD</div><div class="finalbig" style="color:{speed_color}">{speed_arrow} {speed_word}</div><div class="finalsub" style="color:{speed_color}">{speed_value}</div></div>
      </div>
      <div class="finalanalysis">
        <div class="analysisbox"><div class="analysisicon">◎</div><div class="analysistext"><small>POSICIÓN ACTUAL</small><b>{final_status}</b></div></div>
        <div class="probbox"><small>{'APOYO A ' + reader['direction'] if reader_active and reader.get('direction') else 'APOYO CALCULADO'}</small><b>{reader_percent_label}</b></div>
      </div>
    </div>'''

    # Advertencia compacta únicamente visual; usa el aviso existente del motor.
    # Aviso informativo: no modifica la señal.
    weakness_html = (
        '<div class="weakness-inline" role="status">⚠ ' +
        html.escape(round_signal.get("reversal_text") or "SEÑAL PERDIENDO FUERZA") +
        '</div>'
        if round_signal.get("reversal") and active in ("UP", "DOWN") else ""
    )

    reader_html = f'''
  <section class="reader jcclose" style="--rb:{reader['border']};--rbg:{reader['bg']};--rr:{reader['color']}">
    <div class="jcclose-title"><span><span class="jcclose-symbol">◎</span> LECTOR DE CIERRE</span><em>{"● ACTIVO" if reader_active else "● LEYENDO"}</em></div>
    <div class="jcclose-main">
      <div class="jcclose-signal" style="--signal:{reader['color']};visibility:{'visible' if reader_active else 'hidden'}">
        <span class="jcclose-double">{'❯❯' if reader.get('direction') == 'UP' else '❮❮' if reader.get('direction') == 'DOWN' else '◌'}</span>
        <strong>{reader.get('direction') or '—'}</strong>
      </div>
      <div class="jcclose-dial" style="--p:{reader['percent']};--dial:{reader['color']}"><span>{reader_percent_label}</span></div>
    </div>
    {final_panel}
  </section>

'''

    panel_html = f"""
<style>
/* app 31: conserve el encabezado dibujado en el fondo; solo un logo y titulo. */
.refapp .rhead.jc-bg-header {{
  display:block!important;visibility:visible!important;position:relative!important;
  height:154px!important;min-height:154px!important;max-height:154px!important;
  padding:0!important;margin:0!important;overflow:visible!important;
  background:transparent!important;box-shadow:none!important;
}}
.refapp .rhead .jc-bg-gear-hitbox {{
  position:absolute!important;display:block!important;z-index:70!important;
  top:24px!important;right:0px!important;width:43px!important;height:43px!important;
  background:transparent!important;border:0!important;text-decoration:none!important;
  opacity:0!important;cursor:pointer!important;
}}
.refapp .rhero {{margin-top:2px!important;}}
/* Solo tablet: separar la señal del título y la versión del encabezado.
   No modifica móvil, escritorio ni el motor de señales. */
@media screen and (min-width:601px) and (max-width:1199px) {{
  .refapp .rhero {{margin-top:42px!important;}}
}}
@media(max-width:400px){{
  .refapp .rhead.jc-bg-header{{height:145px!important;min-height:145px!important;max-height:145px!important}}
}}
/* Lector de cierre: diseño compacto, sin reglas sobre otros paneles. */
.refapp .reader.jcclose {{
 padding:9px 10px!important; background:linear-gradient(145deg,#031323,#06283b 72%,#02121e)!important;
 border:1px solid #d9af60!important;border-radius:16px!important;
 box-shadow:inset 0 0 11px rgba(0,223,181,.12),0 0 10px rgba(236,181,71,.28)!important;
}}
.refapp .jcclose-title {{display:flex;justify-content:space-between;align-items:center;color:#f6fbff;font-size:clamp(12px,3vw,15px);font-weight:800;font-style:italic;gap:8px}}
.refapp .jcclose-symbol {{color:#e8b84d;font-size:21px;vertical-align:middle;text-shadow:0 0 7px #ffd16e}}
.refapp .jcclose-title em {{font-style:normal;font-size:9px;color:#00dfb5;border:1px solid #08b88e;border-radius:25px;padding:4px 9px;white-space:nowrap}}
.refapp .jcclose-main {{display:grid;grid-template-columns:minmax(0,1fr) 99px;align-items:center;gap:9px;margin:8px 0 10px}}
.refapp .jcclose-signal {{height:82px;min-width:0;border:1px solid var(--signal);border-radius:15px;background:linear-gradient(155deg,#032034,#061729);box-shadow:0 0 12px color-mix(in srgb,var(--signal) 36%,transparent),inset 0 -9px 20px color-mix(in srgb,var(--signal) 12%,transparent);display:flex;align-items:center;justify-content:center;gap:11px;color:var(--signal)}}
.refapp .jcclose-signal strong {{font-size:clamp(30px,8vw,44px)!important;line-height:1!important;font-weight:950!important;font-style:italic;letter-spacing:.5px;color:#f4fbff;text-shadow:0 0 12px var(--signal)}}
.refapp .jcclose-double {{font-size:clamp(21px,5.7vw,32px)!important;line-height:.9;letter-spacing:-10px;padding-right:10px;transform:rotate(-90deg);color:var(--signal);text-shadow:0 0 10px currentColor}}
.refapp .jcclose-dial {{width:95px;height:95px;box-sizing:border-box;border-radius:50%;display:grid;place-items:center;position:relative;background:conic-gradient(var(--dial) calc(var(--p)*1%),#203a4b 0);box-shadow:0 0 14px color-mix(in srgb,var(--dial) 45%,transparent)}}
.refapp .jcclose-dial:before {{content:"";position:absolute;inset:12px;border-radius:50%;background:#041625}}
.refapp .jcclose-dial span {{z-index:1;font-size:24px;font-weight:900;color:#f1f9ff}}
.refapp .jcclose .finalnote {{display:none!important}}
.refapp .jcclose .analysistext span {{display:none!important}}
@media(max-width:380px){{.refapp .jcclose-main{{grid-template-columns:minmax(0,1fr) 80px}}.refapp .jcclose-dial{{width:78px;height:78px}}.refapp .jcclose-dial span{{font-size:19px}}.refapp .jcclose-signal{{height:72px}}}}
</style>
<div class="refapp dir-{active.lower() if active in ("UP","DOWN") else "wait"}" style="--accent:{accent};--glow:{glow};--soft:{soft};">
  <!-- El fondo ya incluye logo, título, mercado y engranaje. -->
  <header class="rhead jc-bg-header" aria-label="Encabezado JC Alpha Edge">
    <a class="jc-bg-gear-hitbox" href="?page=settings" target="_self" aria-label="Abrir ajustes" title="Ajustes"></a>
  </header>

  <section class="rhero {'waiting' if active not in ('UP','DOWN') else ''}" data-official-signal="{hero_word}">
    <div class="rsignal"><span class="cssarrow"></span><span>{hero_word}</span></div>
    <div class="rconf">{('APOYO DEL MOTOR ' + str(confidence) + '%' if current_signal_data else 'ÚLTIMA SEÑAL · SIN DATOS ACTUALES') if active in ('UP','DOWN') else round_signal["signal"]}</div>
  </section>

  {weakness_html}

  {pre_html}

  <div class="rgrid">
    <div class="rcard keycard">
      <div class="bigicon btcicon">₿</div>
      <div><div class="rlabel">BTC</div><div class="rvalue">${sig["price"]:,.0f}</div>
      <div class="rdelta {'green' if sig["mom3"] >= 0 else 'red'}">{btc_delta}</div></div>
    </div>
    <div class="rcard keycard">
      <div class="bigicon targeticon"><svg viewBox="0 0 64 64" aria-label="Target dorado" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="tgGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff4b5"/><stop offset=".45" stop-color="#ffc84e"/><stop offset="1" stop-color="#9b5b12"/></linearGradient></defs><circle cx="29" cy="36" r="23" fill="none" stroke="url(#tgGold)" stroke-width="5"/><circle cx="29" cy="36" r="14" fill="none" stroke="url(#tgGold)" stroke-width="4"/><circle cx="29" cy="36" r="5" fill="#ffcf59"/><path d="M29 36L51 13M45 8l7 5 6-1-6 7-1 7-5-7" fill="none" stroke="#ffd36a" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/></svg></div>
      <div><div class="rlabel">TARGET</div><div class="rvalue">{target_text}</div></div>
    </div>
    <div class="rcard keycard">
      <div class="bars" style="--accent:{distance_color}"><b></b><b></b><b></b></div>
      <div><div class="rlabel">DISTANCIA AL TARGET</div><div class="rvalue" style="color:{distance_color}">{distance_text}</div>
      <div class="rdelta" style="color:{distance_color}">{distance_sub}</div></div>
    </div>
    <div class="rcard keycard">
      <div class="clock"><svg viewBox="0 0 64 64" aria-label="Cronómetro dorado" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="clGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff4b5"/><stop offset=".5" stop-color="#ffca50"/><stop offset="1" stop-color="#99580e"/></linearGradient></defs><path d="M26 4h13v6H26zM44 14l6-6 6 6-6 6" fill="#f4b83c"/><circle cx="32" cy="37" r="23" fill="#14232c" stroke="url(#clGold)" stroke-width="5"/><path d="M32 19v18l-9 7" stroke="#ffd469" stroke-width="4" stroke-linecap="round" fill="none"/><circle cx="32" cy="37" r="4" fill="#ffe49b"/></svg></div>
      <div class="timecontent"><div class="rlabel">TIEMPO RESTANTE</div><div class="rvalue">{countdown}</div>
      <div class="timebar"><b style="width:{time_pct}%"></b></div></div>
    </div>
  </div>

  <section class="rcard probs">
    <div class="rlabel">APOYO CALCULADO · UP / DOWN</div>
    <div class="pbar"><div class="pup" style="width:{up}%">{up}%</div><div class="pdown" style="width:{down}%">{down}%</div></div>
    <div class="pleg"><span class="green">● &nbsp;UP&nbsp; {up}%</span><span class="red">● &nbsp;DOWN&nbsp; {down}%</span></div>
  </section>

  {reader_html}



  <section class="rcard tech">
    <div class="techhead"><span>DETALLES TÉCNICOS</span><span>⌃</span></div>
    <div class="techrow">
      <div><small>1ª SEÑAL</small><b style="color:{first_color}">{first_signal}</b><i>{first_time}</i></div>
      <div><small>KALSHI · PRECIO</small><b>{f"{round_signal['entry_price'] * 100:.0f}¢" if round_signal['entry_price'] is not None else "—"}</b><i>{round_signal["entry_quality"]}</i></div>
      <div><small>EMA</small><b class="{ema_class}">{ema_display}</b><i>9 / 21</i></div>
      <div><small>RSI</small><b class="{rsi_class}">{sig["rsi"]:.0f}</b><i>14</i></div>
      <div><small>MOMENTUM</small><b class="{mom_class}">{sig["mom3"]:+.2f}</b><i>3 MIN</i></div>
    </div>
  </section>

  <footer><span>BTC SIGNAL v4.6.1 &nbsp; | &nbsp; DISEÑADO PARA TRADERS REALES</span><span>MENOS RUIDO. MÁS RESULTADOS.</span></footer>
</div>
<div class="ticker">{ticker} • SCORE {sig["final_score"]:+.2f}</div>
"""
    # Cambia solo texto y atributos, manteniendo nodos existentes.
    # La UI vive fuera del fragmento; este fragmento sigue calculando cada 2 s.
    panel_data = json.dumps(panel_html, ensure_ascii=False).replace("<", "\\u003c")
    st.html(
        "<script>window.__alphaUpdatePanel(" + panel_data + ");</script>",
        unsafe_allow_javascript=True,
    )

    # Panel neón: capa visual independiente. No altera el motor de señales.
    if btc_ok:
        # Selector de temporalidad: mismo acabado dorado y franjas que las tarjetas.
        # Mantener el control nativo para preservar el estado y el ancho distribuido.
        st.markdown("""
        <style>
        @media (max-width: 1199px) {
          .st-key-chart_timeframe,
          .st-key-chart_timeframe [data-testid="stSegmentedControl"],
          .st-key-chart_timeframe [data-testid="stSegmentedControl"] > div,
          .st-key-chart_timeframe [role="group"],
          .st-key-chart_timeframe [data-baseweb="button-group"] {
            background: transparent !important;
            border: 0 !important;
            box-shadow: none !important;
          }
          .st-key-chart_timeframe [role="group"],
          .st-key-chart_timeframe [data-baseweb="button-group"],
          .st-key-chart_timeframe [data-testid="stSegmentedControl"] > div {
            display: flex !important;
            width: 100% !important;
            gap: 6px !important;
            justify-content: space-between !important;
          }
          .st-key-chart_timeframe button {
            flex: 1 1 0 !important;
            min-width: 0 !important;
            min-height: 47px !important;
            padding: 8px 2px !important;
            margin: 0 !important;
            background-image:
              repeating-linear-gradient(128deg,transparent 0px,transparent 18px,rgba(255,232,173,.12) 19px,rgba(255,232,173,.045) 31px,transparent 40px,transparent 78px),
              linear-gradient(145deg,#0c1c27,#07151e) !important;
            background-color: #09151f !important;
            background-blend-mode: screen,normal !important;
            color: #f2e7d6 !important;
            border: 1px solid rgba(228,190,120,.78) !important;
            border-radius: 9px !important;
            box-shadow: inset 0 1px 0 rgba(255,227,170,.18),0 0 8px rgba(215,166,79,.14) !important;
            font-size: 14px !important;
            font-weight: 800 !important;
            opacity: 1 !important;
          }
          .st-key-chart_timeframe button * {
            color: inherit !important;
            opacity: 1 !important;
          }
          .st-key-chart_timeframe button[aria-pressed="true"],
          .st-key-chart_timeframe button[aria-checked="true"],
          .st-key-chart_timeframe button[data-state="active"] {
            background-image:
              repeating-linear-gradient(128deg,transparent 0px,transparent 18px,rgba(255,180,180,.10) 19px,rgba(255,180,180,.035) 31px,transparent 40px,transparent 78px),
              linear-gradient(145deg,#43212b,#1a1821) !important;
            border-color: #f47786 !important;
            color: #ffc3c9 !important;
            box-shadow: inset 0 1px 0 rgba(255,195,195,.2),0 0 7px rgba(244,119,134,.35) !important;
          }
        }
        @media (max-width: 599px) {
          .st-key-chart_timeframe [role="group"],
          .st-key-chart_timeframe [data-baseweb="button-group"],
          .st-key-chart_timeframe [data-testid="stSegmentedControl"] > div {
            gap: 3px !important;
          }
          .st-key-chart_timeframe button {
            min-height: 40px !important;
            font-size: 12px !important;
            padding: 6px 0 !important;
          }
        }
        </style>
        """, unsafe_allow_html=True)
        chart_timeframe = st.segmented_control(
            "Temporalidad del gráfico",
            ["1m", "3m", "5m", "15m", "1h", "4h", "1D"],
            default="1m", key="chart_timeframe", label_visibility="collapsed",
            selection_mode="single", width="stretch",
        )
        try:
            chart_df = btc_df if chart_timeframe in ("1m", "3m", "5m") else _neon_chart_history(chart_timeframe)
            chart_html = render_neon_chart(
                chart_df, coinbase_live_price if coinbase_live_ok else None,
                target, active, chart_timeframe, sig, whale, market, btc_df,
            )
            # Keep the chart in its permanent host outside this 2-second fragment.
            # Send only new JSON payload; never recreate the iframe on each refresh.
            chart_payload = _neon_payload(
                chart_df, coinbase_live_price if coinbase_live_ok else None,
                target, active, chart_timeframe, sig, whale, market, btc_df,
            )
            st.session_state["_alpha_chart_html_initial"] = chart_html
            payload_script = json.dumps(chart_payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
            st.html(
                "<script>window.__alphaNextChart=" + payload_script + ";"
                "if(window.__alphaPushChart)window.__alphaPushChart(window.__alphaNextChart);</script>",
                unsafe_allow_javascript=True,
            )
        except Exception:
            st.warning("No se pudo cargar esta temporalidad. Prueba 1m o vuelve a seleccionarla.")

    if target is None and kalshi_ok:
        st.warning(
            "Kalshi está conectado, pero esta ronda no entregó un target numérico."
        )
    if btc_error:
        st.error("Error de velas BTC/USD: " + btc_error)
    if live_price_error and live_btc_price is None:
        st.warning("Coinbase live: " + live_price_error)
    if kalshi_live_error and coinbase_live_price is not None:
        st.warning(
            "Kalshi BTC live falló temporalmente; Coinbase solo para los paneles. Sin nueva confirmación oficial."
        )
    if kalshi_error:
        if market and market.get("_round_refresh_error"):
            st.warning("Kalshi no pudo refrescar: se conserva el target verificado de esta ronda y se reintentará. Cotización de contrato no disponible.")
        else:
            st.error("Error Kalshi: " + kalshi_error)


    st.session_state['_recent_alert_context'] = {
        'state': copy.deepcopy(state), 'signal': dict(sig),
        'market': dict(market) if market else None,
        'updated_at': datetime.now(timezone.utc).isoformat(),
    }


import zlib

SIGNAL_TRACE_DB = "btc_signal_decisions.db"
_TRACE_CONTEXT = threading.local()


def _trace_json(value):
    def encode(item):
        if isinstance(item, datetime):
            return item.isoformat()
        if isinstance(item, np.generic):
            return item.item()
        raise TypeError(type(item).__name__)
    return json.dumps(value, default=encode, ensure_ascii=False, allow_nan=False)


def _trace_event(kind, payload, ticker=None):
    """Diagnóstico independiente: un fallo de escritura no altera la decisión."""
    try:
        observed = datetime.now(timezone.utc).isoformat()
        thread_key = str(id(threading.current_thread()))
        packed = zlib.compress(_trace_json(payload).encode("utf-8"))
        # Give a brief competing writer time to finish, while bounding the
        # diagnostic delay. Long locks still fail without changing the signal.
        with sqlite3.connect(SIGNAL_TRACE_DB, timeout=0.2) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY, observed_at TEXT NOT NULL, thread_key TEXT NOT NULL, kind TEXT NOT NULL, ticker TEXT, build_id INTEGER, payload BLOB NOT NULL)")
            conn.execute("CREATE INDEX IF NOT EXISTS decisions_thread_kind ON decisions(thread_key,kind,id)")
            conn.execute("CREATE INDEX IF NOT EXISTS decisions_time ON decisions(observed_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS decisions_ticker ON decisions(ticker,id)")
            build_id = getattr(_TRACE_CONTEXT, "build_id", None) if kind == "confirmation" else None
            inserted = conn.execute("INSERT INTO decisions(observed_at,thread_key,kind,ticker,build_id,payload) VALUES(?,?,?,?,?,?)", (observed, thread_key, kind, ticker, build_id, packed))
            cutoff = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 12*3600, timezone.utc).isoformat()
            conn.execute("DELETE FROM decisions WHERE observed_at < ?", (cutoff,))
            event_id = inserted.lastrowid
        return event_id
    except Exception:
        # La observación nunca cambia señales ni bloquea por errores de diagnóstico.
        return




# =========================================================
# ALPHA AI GATE — supervised, conservative signal filter
# Learns only from official Kalshi settlements. It can BLOCK a
# weak UP/DOWN proposal, but it never invents or reverses a signal.
# =========================================================
AI_GATE_MIN_ROWS = 80
AI_GATE_MIN_HOLDOUT = 15
AI_GATE_MIN_BRIER_GAIN = 0.02
AI_GATE_BLOCK_BELOW = 0.45
_AI_GATE_CACHE = {"at": 0.0, "model": None, "status": "sin datos oficiales"}

def _ai_sigmoid(z):
    z = np.clip(np.asarray(z, dtype=float), -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))

def _ai_feature_vector(features, candidate=None):
    values = []
    for name in SHADOW_FEATURES:
        try:
            value = float(features.get(name))
            if not np.isfinite(value):
                value = np.nan
        except (TypeError, ValueError, OverflowError):
            value = np.nan
        values.append(value)
    # Direction matters: the same indicator values can mean different odds
    # for a proposed UP versus DOWN signal.
    values.append(1.0 if candidate == "UP" else 0.0 if candidate == "DOWN" else np.nan)
    return np.asarray(values, dtype=float)

def _ai_fit_logistic(X, y, epochs=900, lr=0.035):
    means = np.nanmean(X, axis=0)
    means = np.where(np.isfinite(means), means, 0.0)
    X = np.where(np.isfinite(X), X, means)
    scales = np.std(X, axis=0)
    scales = np.where(scales < 1e-8, 1.0, scales)
    Z = np.clip((X - means) / scales, -8, 8)
    Z = np.column_stack([np.ones(len(Z)), Z])
    weights = np.zeros(Z.shape[1], dtype=float)
    # Full-batch gradient descent with mild L2 regularization.
    for _ in range(epochs):
        p = _ai_sigmoid(Z @ weights)
        grad = (Z.T @ (p - y)) / len(y)
        grad[1:] += 0.01 * weights[1:]
        weights -= lr * grad
    return {"means": means, "scales": scales, "weights": weights}

def _ai_predict_model(model, X):
    X = np.asarray(X, dtype=float)
    means, scales = model["means"], model["scales"]
    X = np.where(np.isfinite(X), X, means)
    Z = np.clip((X - means) / scales, -8, 8)
    Z = np.column_stack([np.ones(len(Z)), Z])
    return _ai_sigmoid(Z @ model["weights"])

def _ai_official_training_rows():
    """Return only snapshots whose round has an official yes/no settlement."""
    try:
        with sqlite3.connect(SHADOW_AI_DB, timeout=2) as shadow:
            shadow.row_factory = sqlite3.Row
            shadow.execute("""CREATE TABLE IF NOT EXISTS snapshots (
                ticker TEXT PRIMARY KEY, observed_at TEXT NOT NULL,
                seconds_left REAL NOT NULL, btc_price REAL NOT NULL,
                target REAL NOT NULL, candidate TEXT, features_json TEXT NOT NULL)""")
            snapshots = shadow.execute(
                "SELECT ticker, observed_at, candidate, features_json "
                "FROM snapshots WHERE candidate IN ('UP','DOWN') ORDER BY observed_at"
            ).fetchall()
        if not snapshots:
            return []
        with _history_db() as history:
            history.row_factory = sqlite3.Row
            try:
                settled = {r["ticker"]: r["official_result"] for r in history.execute(
                    "SELECT ticker, official_result FROM round_history "
                    "WHERE verification_status='official' AND lower(official_result) IN ('yes','no')"
                ).fetchall()}
            except sqlite3.Error:
                return []
        rows = []
        for row in snapshots:
            outcome = settled.get(row["ticker"])
            if outcome not in ("yes", "no"):
                continue
            candidate = row["candidate"]
            won = (candidate == "UP" and outcome == "yes") or (candidate == "DOWN" and outcome == "no")
            try:
                features = json.loads(row["features_json"])
            except (TypeError, ValueError):
                continue
            rows.append((_ai_feature_vector(features, candidate), 1.0 if won else 0.0, row["observed_at"]))
        return rows
    except (sqlite3.Error, OSError, TypeError, ValueError):
        return []

def _ai_gate_model(force=False):
    now = time.monotonic()
    if not force and now - _AI_GATE_CACHE["at"] < 60:
        return _AI_GATE_CACHE["model"], _AI_GATE_CACHE["status"]
    _AI_GATE_CACHE["at"] = now
    _AI_GATE_CACHE["model"] = None
    rows = _ai_official_training_rows()
    if len(rows) < AI_GATE_MIN_ROWS:
        status = f"IA en aprendizaje: {len(rows)}/{AI_GATE_MIN_ROWS} rondas con resultado oficial"
        _AI_GATE_CACHE.update(model=None, status=status)
        return None, status
    X = np.vstack([r[0] for r in rows])
    y = np.asarray([r[1] for r in rows], dtype=float)
    split = max(int(len(rows) * 0.8), len(rows) - AI_GATE_MIN_HOLDOUT)
    split = min(split, len(rows) - AI_GATE_MIN_HOLDOUT)
    if split < 30 or len(np.unique(y[:split])) < 2 or len(np.unique(y[split:])) < 2:
        status = "IA sin filtro: faltan resultados variados para validar"
        _AI_GATE_CACHE.update(model=None, status=status)
        return None, status
    try:
        validation_model = _ai_fit_logistic(X[:split], y[:split])
        predictions = _ai_predict_model(validation_model, X[split:])
        baseline = float(np.mean(y[:split]))
        model_brier = float(np.mean((predictions - y[split:]) ** 2))
        baseline_brier = float(np.mean((baseline - y[split:]) ** 2))
        gain = baseline_brier - model_brier
        if gain < AI_GATE_MIN_BRIER_GAIN:
            status = f"IA en evaluación: no mejora el modelo base (ganancia Brier {gain:.3f}); no bloquea señales"
            _AI_GATE_CACHE.update(model=None, status=status)
            return None, status
        model = _ai_fit_logistic(X, y)
        status = f"Filtro IA validado en historial: {len(rows)} rondas oficiales; mejora Brier {gain:.3f}"
        _AI_GATE_CACHE.update(model=model, status=status)
        return model, status
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        status = f"IA sin filtro por validación: {type(exc).__name__}"
        _AI_GATE_CACHE.update(model=None, status=status)
        return None, status

def _apply_ai_signal_gate(sig):
    """Only block a proposed signal when a validated model estimates weak odds."""
    if not isinstance(sig, dict):
        return sig
    candidate = sig.get("candidate")
    sig["candidate_raw"] = candidate
    sig["ai_gate_active"] = False
    sig["ai_win_probability"] = None
    model, status = _ai_gate_model()
    sig["ai_gate_status"] = status
    if candidate not in ("UP", "DOWN") or model is None:
        return sig
    features = {name: sig.get(name) for name in SHADOW_FEATURES}
    vector = _ai_feature_vector(features, candidate).reshape(1, -1)
    try:
        p_win = float(_ai_predict_model(model, vector)[0])
    except (ValueError, TypeError, FloatingPointError):
        return sig
    sig["ai_win_probability"] = round(p_win * 100, 1)
    if p_win < AI_GATE_BLOCK_BELOW:
        sig["candidate"] = None
        sig["quality"] = "NO TRADE · FILTRO IA"
        sig["ai_gate_active"] = True
        sig["ai_gate_reason"] = f"Probabilidad estimada de acierto {p_win:.1%}, bajo el umbral {AI_GATE_BLOCK_BELOW:.0%}"
    else:
        sig["ai_gate_active"] = True
        sig["ai_gate_reason"] = f"Señal permitida; probabilidad estimada de acierto {p_win:.1%}"
    return sig


def build_signal(df, target, seconds_left, live_price=None, price_source=None, whale=None,
                 round_close_time=None,round_ticker=None):
    _TRACE_CONTEXT.build_id = None
    _TRACE_CONTEXT.build_payload = None
    snapshot = getattr(_PRICE_OBSERVATIONS,"official_round_snapshot",None) or {}
    same_round = (price_source=="KALSHI LIVE" and round_ticker is not None
                  and snapshot.get("ticker")==str(round_ticker))
    points = snapshot.get("points",[]) if same_round else []
    sample_ts = snapshot.get("observed_ts") if same_round else None
    sig = _signal_engine_without_trace(df, target, seconds_left, live_price, whale=whale,
                                       round_close_time=round_close_time,
                                       observed_at=datetime.now(timezone.utc),price_source=price_source,
                                       kalshi_points=points,sample_ts=sample_ts)
    sig["price_source"] = price_source
    pre = build_presignal(sig, seconds_left)
    sig["presignal"] = pre
    side = pre["direction"]
    up = pre["percent"] if side == "UP" else 100-pre["percent"] if side == "DOWN" else 50
    sig.update(candidate=side if side in ("UP", "DOWN") else None,
               up_probability=up, down_probability=100-up,
               final_score=(up-50)/7.0, quality="PRESEÑAL", entry_route_internal="PRESEÑAL")
    try:
        candles = [[row.time.isoformat(), float(row.open), float(row.high), float(row.low), float(row.close), float(row.volume)] for row in df.itertuples()]
        payload = {"candles":candles, "candle_metadata":dict(df.attrs), "target":target, "seconds_left":seconds_left, "live_price":live_price, "round_close_time":round_close_time, "signal":sig,
                   "official_price_observed_at_ts":sample_ts}
        _TRACE_CONTEXT.build_payload = payload
        _TRACE_CONTEXT.build_id = _trace_event("build", payload)
    except Exception:
        pass
    return sig


def confirm_round_candidate(state, candidate, market, seconds_left, now, signal=None):
    before = dict(state)
    if state.get("signal_engine_revision") != "presignal_round_noise_v16":
        # Migrate state without deleting the already confirmed direction.
        state["signal_engine_revision"] = "presignal_round_noise_v16"
        state.update(pending_direction=None, pending_count=0,
                     pending_since=None, pending_last_at=None,
                     pending_price_source=None)
        state.setdefault("opening_live_tapes", {})
        _reset_withdrawal(state)
    result = _confirmation_without_trace(state, candidate, market, seconds_left, now, signal)
    # Solo seguimiento: el resultado de confirmación y su primera señal no cambian.
    if not isinstance(state.get("exit_plan"), dict) and state.get("first_direction") in ("UP", "DOWN"):
        state["exit_plan"] = make_exit_plan(state, signal, seconds_left, now)
    update_exit_plan(state, signal, seconds_left, now)
    _update_projection_notice(state, signal, seconds_left)
    _capture_recent_alert(state, signal, market, now)

    try:
        payload = {"candidate":candidate, "seconds_left":seconds_left, "now":now, "before":before, "after":dict(state), "engine_variant":"limited_retention_exit_plan_v1", "quotes":{"yes":get_yes_ask(market), "no":get_no_ask(market)}}
        payload["data_revision"] = BACKGROUND_DATA_REVISION
        payload["price_source"] = signal.get("price_source") if signal else None
        if signal is not None and signal.get("data_valid") is False:
            payload["data_valid"] = False
            payload["data_error"] = signal.get("data_error", "")
        if getattr(_TRACE_CONTEXT, "build_id", None) is None:
            fallback = getattr(_TRACE_CONTEXT, "build_payload", None)
            if fallback is not None:
                payload["input_fallback"] = fallback
        _trace_event("confirmation", payload, state.get("ticker"))
    except Exception:
        pass
    finally:
        _TRACE_CONTEXT.build_id = None
        _TRACE_CONTEXT.build_payload = None
    return result


def export_round_diagnostics(ticker, limit=4000):
    """Exporta lecturas de una ronda y su verificación; no calcula señales."""
    import gzip
    import io
    if (not ticker.startswith('KXBTC15M-') or len(ticker) > 128
            or any(not (ch.isascii() and (ch.isalnum() or ch == '-')) for ch in ticker)):
        raise ValueError('Ronda no válida.')
    history = None
    try:
        with _history_db() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute('SELECT * FROM round_history WHERE ticker=?', (ticker,)).fetchone()
            history = dict(row) if row else None
    except Exception:
        pass
    output = io.BytesIO()
    with sqlite3.connect(SIGNAL_TRACE_DB, timeout=1) as conn:
        total, last_id = conn.execute("SELECT COUNT(*),MAX(id) FROM decisions WHERE kind='confirmation' AND ticker=?", (ticker,)).fetchone()
        rows = conn.execute("SELECT id,observed_at,thread_key,ticker,build_id,payload FROM decisions WHERE kind='confirmation' AND ticker=? AND id<=? ORDER BY id LIMIT ?", (ticker, last_id or 0, int(limit))).fetchall()
        header = dict(schema_version=1,ticker=ticker,engine_variant="limited_retention_v1",
                      exported_at=datetime.now(timezone.utc).isoformat(),
                      available_confirmations=total,exported_confirmations=len(rows),
                      truncated=total > len(rows),history=history)
        # Comprime cada fila por separado para evitar acumular todas las velas en memoria.
        with gzip.GzipFile(fileobj=output, mode='wb') as packed:
            packed.write((json.dumps(header, ensure_ascii=False, allow_nan=False)[:-1] + ',"entries":[').encode('utf-8'))
            for index, (event_id, observed, thread_key, round_ticker, build_id, payload) in enumerate(rows):
                confirmation = json.loads(zlib.decompress(payload))
                fallback = confirmation.pop("input_fallback", None)
                build = conn.execute("SELECT observed_at,payload FROM decisions WHERE id=? AND kind='build'", (build_id,)).fetchone() if build_id else None
                entry = dict(id=event_id,observed_at=observed,thread_key=thread_key,ticker=round_ticker,
                             confirmation=confirmation,build_observed_at=build[0] if build else None,
                             input=json.loads(zlib.decompress(build[1])) if build else fallback)
                if index:
                    packed.write(b',')
                packed.write(json.dumps(entry, ensure_ascii=False, allow_nan=False).encode('utf-8'))
            packed.write(b']}')
    return output.getvalue()


def render_signal_trace_page():
    """Página técnica separada; no cambia la pantalla de señales."""
    st.title("Datos de decisiones")
    ticker = str(st.query_params.get("ticker", ""))
    entries = str(st.query_params.get("view", "")) == "entries"
    if ticker and st.button("Preparar exportación de esta ronda", key="prepare_trace_export"):
        try:
            st.session_state["prepared_trace_export"] = (ticker, export_round_diagnostics(ticker))
        except Exception as error:
            st.info("No se pudo preparar la exportación: " + str(error))
    prepared = st.session_state.get("prepared_trace_export")
    if prepared and prepared[0] == ticker:
        st.download_button("Descargar lecturas de la ronda", prepared[1],
                           file_name=f"diagnostico_{ticker}.json.gz", mime="application/gzip",
                           key="download_trace_export")
    try:
        with sqlite3.connect(SIGNAL_TRACE_DB, timeout=1) as conn:
            if ticker:
                rows = conn.execute("SELECT id,observed_at,ticker,build_id,payload FROM decisions WHERE kind='confirmation' AND ticker=? ORDER BY id DESC LIMIT ?", (ticker, 2000 if entries else 10)).fetchall()
            else:
                rows = conn.execute("SELECT id,observed_at,ticker,build_id,payload FROM decisions WHERE kind='confirmation' ORDER BY id DESC LIMIT 10").fetchall()
            readings = []
            for event_id, observed, round_ticker, build_id, payload in rows:
                confirmation = json.loads(zlib.decompress(payload))
                fallback = confirmation.pop("input_fallback", None)
                if entries:
                    before, after = confirmation["before"], confirmation["after"]
                    changed = any(before.get(key) != after.get(key) for key in ("first_direction", "active_direction"))
                    if not changed:
                        continue
                build = conn.execute("SELECT observed_at,payload FROM decisions WHERE id=? AND kind='build'", (build_id,)).fetchone() if build_id else None
                readings.append({"id":event_id, "observed_at":observed, "ticker":round_ticker, "confirmation":confirmation, "build_observed_at":build[0] if build else None, "input":json.loads(zlib.decompress(build[1])) if build else fallback})
        st.json(readings)
    except Exception as error:
        st.info("Datos todavía no disponibles: " + str(error))



# Raíz visual estable: no se destruye con los ciclos del fragmento.
# Requiere Streamlit con st.html(..., unsafe_allow_javascript=True).
_ALPHA_STABLE_PANEL = r"""
<div id="alpha-stable-panel"></div>
<script>
(function () {
  if (window.__alphaUpdatePanel) return;
  const root = document.getElementById('alpha-stable-panel');
  function reconcile(current, fresh) {
    if (current.nodeType !== fresh.nodeType ||
        (current.nodeType === 1 && current.tagName !== fresh.tagName)) {
      current.replaceWith(fresh.cloneNode(true)); return;
    }
    if (current.nodeType === 3) {
      if (current.nodeValue !== fresh.nodeValue) current.nodeValue = fresh.nodeValue;
      return;
    }
    if (current.nodeType !== 1) return;
    // Preservar nodos existentes evita que Safari pierda altura y posición.
    for (const attr of Array.from(current.attributes))
      if (!fresh.hasAttribute(attr.name)) current.removeAttribute(attr.name);
    for (const attr of Array.from(fresh.attributes))
      if (current.getAttribute(attr.name) !== attr.value)
        current.setAttribute(attr.name, attr.value);
    let i = 0;
    while (i < fresh.childNodes.length) {
      if (!current.childNodes[i]) current.appendChild(fresh.childNodes[i].cloneNode(true));
      else reconcile(current.childNodes[i], fresh.childNodes[i]);
      i++;
    }
    while (current.childNodes.length > fresh.childNodes.length)
      current.lastChild.remove();
  }
  function syncOfficialSignal() {
    const frame = document.querySelector('#alpha-chart-stable-host iframe');
    const label = frame?.contentDocument?.getElementById('signal');
    if (!label) return;
    const side = root.querySelector('.rhero')?.dataset.officialSignal;
    const text = side === 'UP' ? '▲ UP' : side === 'DOWN' ? '▼ DOWN' : 'ESPERANDO';
    if (label.textContent !== text) {
      label.textContent = text;
      label.className = side === 'UP' ? 'green' : side === 'DOWN' ? 'red' : 'cyan';
    }
  }
  window.__alphaSyncOfficialSignal = syncOfficialSignal;
  window.__alphaUpdatePanel = function(html) {
    const template = document.createElement('template');
    template.innerHTML = html;
    const incoming = template.content;
    let i = 0;
    while (i < incoming.childNodes.length) {
      if (!root.childNodes[i]) root.appendChild(incoming.childNodes[i].cloneNode(true));
      else reconcile(root.childNodes[i], incoming.childNodes[i]);
      i++;
    }
    while (root.childNodes.length > incoming.childNodes.length)
      root.lastChild.remove();
    syncOfficialSignal();
  };
})();
</script>
"""

# =========================================================
# ALERTAS RECIENTES — observación de primeras confirmaciones
# No propone, confirma, retira ni cambia una señal del motor.
# Reutiliza los resultados oficiales del historial existente.
# =========================================================
RECENT_ALERTS_DB = 'btc_signal_recent_alerts.db'


def _recent_alert_time(value):
    try:
        value = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return value.astimezone(timezone.utc) if value.tzinfo else None
    except (TypeError, ValueError, OverflowError):
        return None


def _capture_recent_alert(state, sig, market, now):
    """Attach display metrics to the same persisted first-confirmation state."""
    try:
        side = state.get('first_direction')
        first = _recent_alert_time(state.get('first_signal_time'))
        if side not in ('UP', 'DOWN') or first is None or first != now:
            return
        ticker = state.get('ticker')
        if not ticker or (market or {}).get('ticker') != ticker:
            return
        previous = state.get('recent_alert_metrics') or {}
        if previous.get('side') == side and _recent_alert_time(previous.get('first_at')) == first:
            return
        support = _plan_number((sig or {}).get('up_probability' if side == 'UP' else 'down_probability'))
        if support is not None and not 0 <= support <= 100:
            support = None
        # save_round_state(), already called by both existing signal paths,
        # saves this metadata together with the confirmation in one transaction.
        state['recent_alert_metrics'] = {
            'side': side, 'first_at': first.isoformat(), 'support': support,
            'target': _plan_number(get_target_from_market(market)),
            'close_time': market.get('close_time'),
        }
    except Exception:
        pass


def _recent_alert_rows(current_state=None, sig=None, market=None, limit=4, now=None):
    """Read persisted signals and official results, with no API requests."""
    now = now or datetime.now(timezone.utc)
    items = {}
    current_ticker = (market or {}).get('ticker')

    def add_state(state):
        ticker = state.get('ticker')
        side = state.get('first_direction')
        at = _recent_alert_time(state.get('first_signal_time'))
        if not ticker or side not in ('UP', 'DOWN') or at is None:
            return
        metrics = state.get('recent_alert_metrics') or {}
        captured = metrics.get('side') == side and _recent_alert_time(metrics.get('first_at')) == at
        support = _plan_number(metrics.get('support')) if captured else None
        if support is not None and not 0 <= support <= 100:
            support = None
        target = _plan_number(state.get('last_target'))
        items[ticker] = dict(ticker=ticker, side=side, first_at=at.isoformat(),
                             support=support, target=target if target is not None else _plan_number(metrics.get('target')) if captured else None,
                             close_time=metrics.get('close_time') if captured else None, outcome=None, closed=False)

    conn = None
    try:
        conn = sqlite3.connect('file:' + ROUND_STATE_DB + '?mode=ro', uri=True, timeout=0.1)
        for row in conn.execute('SELECT payload FROM round_state ORDER BY updated_at DESC LIMIT 100'):
            try:
                add_state(json.loads(row[0]))
            except (ValueError, TypeError):
                continue
    except sqlite3.Error:
        pass
    finally:
        if conn is not None:
            conn.close()

    # The existing history is the authority for a round's first signal/outcome.
    conn = None
    try:
        conn = sqlite3.connect('file:' + HISTORY_DB + '?mode=ro', uri=True, timeout=0.1)
        conn.row_factory = sqlite3.Row
        for row in conn.execute('SELECT * FROM round_history ORDER BY closed_at DESC LIMIT 100'):
            data = dict(row)
            side = data.get('first_signal')
            at = _recent_alert_time(data.get('first_signal_time'))
            if side not in ('UP', 'DOWN') or at is None:
                continue
            ticker = data['ticker']
            item = items.setdefault(ticker, dict(ticker=ticker, support=None, edge=None, close_time=None))
            item.update(side=side, first_at=at.isoformat(), target=_plan_number(data.get('target')), closed=True,
                        outcome=data.get('official_result') if data.get('verification_status') == 'official' else None)
    except sqlite3.Error:
        pass
    finally:
        if conn is not None:
            conn.close()

    # Include a newly confirmed first signal before its next disk refresh.
    if current_state:
        ticker = current_state.get('ticker')
        if ticker not in items:
            add_state(current_state)
        if ticker in items and ticker == current_ticker:
            items[ticker]['close_time'] = (market or {}).get('close_time')
            current_target = _plan_number(get_target_from_market(market))
            if current_target is not None:
                items[ticker]['target'] = current_target

    # Historical support is only shown when captured at that confirmation.
    conn = None
    try:
        conn = sqlite3.connect('file:' + RECENT_ALERTS_DB + '?mode=ro', uri=True, timeout=0.1)
        conn.row_factory = sqlite3.Row
        for row in conn.execute('SELECT * FROM recent_signal_metrics ORDER BY first_at DESC LIMIT 100'):
            data = dict(row)
            item = items.get(data['ticker'])
            if item and item['side'] == data['side'] and _recent_alert_time(item['first_at']) == _recent_alert_time(data['first_at']):
                if item.get('support') is None:
                    item['support'] = _plan_number(data['support'])
                item['close_time'] = item.get('close_time') or data['close_time']
                if item.get('target') is None:
                    item['target'] = _plan_number(data['target'])
    except sqlite3.Error:
        pass
    finally:
        if conn is not None:
            conn.close()

    for item in items.values():
        end = _recent_alert_time(item.get('close_time'))
        if item.get('outcome') in ('yes', 'no'):
            won = (item['side'] == 'UP') == (item['outcome'] == 'yes')
            item['status'] = 'GANADA' if won else 'PERDIDA'
        elif item.get('closed') or (end is not None and now >= end):
            item['status'] = 'POR RESOLVER'
        elif item['ticker'] == current_ticker and sig and sig.get('data_valid') is not False and end and now < end:
            item['status'] = ('EN VIVO' if (current_state or {}).get('active_direction') == item['side'] else 'RETIRADA')
        else:
            item['status'] = 'SIN DATOS ACTUALES'
    return sorted(items.values(), key=lambda item: item['first_at'], reverse=True)[:limit]


def _recent_alerts_html(rows, live=False, now=None):
    now = now or datetime.now(timezone.utc)
    cards = []
    for item in rows:
        up = item['side'] == 'UP'
        at = _recent_alert_time(item.get('first_at'))
        minutes = max(0, int((now-at).total_seconds() // 60)) if at else None
        age = ('Hora no disponible' if minutes is None else 'Ahora' if minutes < 1 else
               f'Hace {minutes} min' if minutes < 60 else f'Hace {minutes//60} h' if minutes < 1440 else f'Hace {minutes//1440} d')
        support = _plan_number(item.get('support'))
        support_text = f'{support:.1f}%' if support is not None and 0 <= support <= 100 else '—'
        target = _plan_number(item.get('target'))
        target_text = f'${target:,.2f}' if target is not None else '—'
        local_at = at.astimezone(ZoneInfo('America/New_York')) if at else None
        date_label = local_at.strftime('%d/%m/%Y · %I:%M %p') if local_at else 'Hora no disponible'
        status = item['status']
        status_class = {'GANADA':'ra93-is-win', 'PERDIDA':'ra93-is-loss', 'EN VIVO':'ra93-is-live'}.get(status, 'ra93-is-waiting')
        cards.append(f'''<article class="ra93-card">
<div class="ra93-top"><div><span class="ra93-symbol">BTC 15M</span> <b class="ra93-direction {'ra93-up' if up else 'ra93-down'}">{'▲ UP' if up else '▼ DOWN'}</b></div><span class="ra93-status {status_class}">{html.escape(status)}</span></div>
<div class="ra93-grid"><div><div class="ra93-label" title="Apoyo del motor al confirmar; no es probabilidad de acierto">APOYO</div><div class="ra93-value">{support_text}</div></div><div><div class="ra93-label">OBJETIVO</div><div class="ra93-value">{target_text}</div></div></div>
<div class="ra93-bottom"><span title="{html.escape(item.get('first_at') or '', quote=True)}">{age}</span><span title="Primera señal · {html.escape(item['ticker'], quote=True)}">{date_label}</span></div></article>''')
    if not cards:
        cards.append('<div class="ra93-empty">Todavía no hay señales confirmadas guardadas.</div>')
    return f'''<section class="ra93-panel" aria-label="Alertas recientes">
<div class="ra93-heading"><div><h2>Alertas recientes</h2><p>BTC 15M · Señales del bot</p></div><span class="ra93-badge {'ra93-connected' if live else 'ra93-disconnected'}">● {'EN VIVO' if live else 'SIN DATOS ACTUALES'}</span></div>
{''.join(cards)}
</section>'''


def render_recent_alerts(state, sig, market):
    # Render actual HTML directly; no script message or pending browser host.
    now = datetime.now(timezone.utc)
    end = _recent_alert_time((market or {}).get('close_time'))
    live = bool(market and sig and sig.get('data_valid') is not False and end and now < end)
    try:
        content = _recent_alerts_html(_recent_alert_rows(state, sig, market, now=now), live, now)
    except Exception:
        content = '<section class="ra93-panel"><h2>Alertas recientes</h2><p class="ra93-note">No se pudo leer el historial de señales en esta actualización.</p></section>'
    st.markdown('<div id="alpha-recent-alerts">' + content + '</div>', unsafe_allow_html=True)


@st.fragment(run_every="2s")
def recent_alerts_panel():
    context = st.session_state.get('_recent_alert_context') or {}
    sig = dict(context.get('signal') or {})
    updated = _recent_alert_time(context.get('updated_at'))
    if updated is None or not 0 <= (datetime.now(timezone.utc)-updated).total_seconds() < 15:
        sig['data_valid'] = False
    render_recent_alerts(context.get('state'), sig, context.get('market'))


_RECENT_ALERTS_HOST = r'''
<style>
#alpha-recent-alerts{margin:20px 0 24px;color:#e6edf3;font-family:Inter,system-ui,sans-serif}
#alpha-recent-alerts .ra93-panel{padding:22px;border:1px solid #263844;border-radius:22px;background:#04121a}
#alpha-recent-alerts .ra93-heading{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:24px}
#alpha-recent-alerts h2{color:#e6edf3;font-size:25px;font-weight:750;line-height:1.25;letter-spacing:0;margin:0 0 8px;padding:0;border:0}
#alpha-recent-alerts .ra93-heading p{color:#7f909a;font-size:14px;margin:0;line-height:1.5}
#alpha-recent-alerts .ra93-badge{position:static;flex:0 0 auto;font-size:12px;white-space:nowrap;color:#81929e}
#alpha-recent-alerts .ra93-badge.ra93-connected{color:#45edbe}
#alpha-recent-alerts .ra93-card{background:#0b141e;border:1px solid #222d38;border-radius:18px;padding:20px;margin-top:15px}
#alpha-recent-alerts .ra93-top{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:22px}
#alpha-recent-alerts .ra93-symbol{font-size:15px;color:#889ba5}
#alpha-recent-alerts .ra93-direction{font-size:18px;font-weight:750;white-space:nowrap}
#alpha-recent-alerts .ra93-up{color:#45edbe}#alpha-recent-alerts .ra93-down{color:#ff5c7e}
#alpha-recent-alerts .ra93-status{position:static;flex:0 0 auto;font-size:11px;font-weight:800;letter-spacing:.7px;text-align:right}
#alpha-recent-alerts .ra93-status.ra93-is-win{color:#45edbe}#alpha-recent-alerts .ra93-status.ra93-is-loss{color:#ff5c7e}#alpha-recent-alerts .ra93-status.ra93-is-live{color:#efc864}#alpha-recent-alerts .ra93-status.ra93-is-waiting{color:#81929e}
#alpha-recent-alerts .ra93-grid{display:grid;grid-template-columns:1fr 1.4fr;gap:12px;margin-bottom:23px}
#alpha-recent-alerts .ra93-label{font-size:11px;color:#788c99;margin-bottom:7px}
#alpha-recent-alerts .ra93-value{font-size:22px;line-height:1.3;color:#e5edf2;font-variant-numeric:tabular-nums}
#alpha-recent-alerts .ra93-bottom{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;color:#70838f;font-size:11px;line-height:1.5}
#alpha-recent-alerts .ra93-bottom span:last-child{text-align:right;overflow-wrap:anywhere;min-width:0}
#alpha-recent-alerts .ra93-note{color:#80939f;font-size:11px;line-height:1.6;margin:18px 0 0}
#alpha-recent-alerts .ra93-empty{color:#8b9ca6;padding:22px 0;font-size:13px;line-height:1.6}
@media(max-width:480px){#alpha-recent-alerts .ra93-panel{padding:17px 12px}#alpha-recent-alerts h2{font-size:23px}#alpha-recent-alerts .ra93-heading p{font-size:11px}#alpha-recent-alerts .ra93-badge{font-size:9px}#alpha-recent-alerts .ra93-card{padding:13px 12px}#alpha-recent-alerts .ra93-direction{font-size:16px}#alpha-recent-alerts .ra93-symbol{font-size:12px}#alpha-recent-alerts .ra93-status{font-size:9px;max-width:100px;line-height:1.3}#alpha-recent-alerts .ra93-grid{gap:6px}#alpha-recent-alerts .ra93-value{font-size:16px}#alpha-recent-alerts .ra93-bottom{font-size:9px}#alpha-recent-alerts .ra93-top{margin-bottom:14px}#alpha-recent-alerts .ra93-grid{margin-bottom:15px}#alpha-recent-alerts .ra93-heading{margin-bottom:18px}}

/* JC ALPHA EDGE — champagne claro de referencia; solo CSS */
:root{--jc-gold:#e1c99c;--jc-gold-soft:rgba(225,201,156,.92)}
.refapp .rcard,.refapp .reader,.refapp .presignal,.refapp .finalclose,
.refapp .finalcard,.refapp .analysisbox,.refapp .probbox,.refapp .chartbox,
.refapp>section[style],.refapp .tech,.refapp .rconf,
.panel,.panel .card,.panel .metric,.panel details,.panel .floatcounts div,
.panel .chartnav button,.panel .toggle,
#alpha-recent-alerts .ra93-panel,#alpha-recent-alerts .ra93-card{
 border-color:var(--jc-gold-soft)!important;
 box-shadow:0 0 2px rgba(225,201,156,.13)!important;
}
.refapp .techrow,.refapp .techrow>div,.refapp .rnav,
.refapp .motionrow>div,.panel .chartnav{
 border-color:rgba(225,201,156,.30)!important;
}
.refapp .prebadge,.refapp .readerhead em{
 border-color:var(--jc-gold-soft)!important;
}
.refapp .rtitle{color:#f1d6a5!important;text-shadow:none!important}
.refapp .gear{color:#f1d6a5!important;text-shadow:none!important}
.refapp .rconf{border-color:var(--jc-gold-soft)!important}
.refapp .rlive{color:#e7d5b8!important;border:1px solid var(--jc-gold-soft)!important;border-radius:18px!important;padding:3px 7px!important;bottom:-2px!important}
.refapp .rlive i{background:var(--accent)!important;box-shadow:0 0 9px var(--glow)!important}
/* Colores de señales, alertas, barras y números intactos. */
</style>
'''


# Inicia una sola vez el registrador autónomo continuo.
start_continuous_history_worker()
start_history_verifier()

page = str(st.query_params.get("page", "signal"))
if page == "signal_trace":
    render_signal_trace_page()
elif page == "settings":
    render_history_page()
else:
    st.html(_ALPHA_STABLE_PANEL, unsafe_allow_javascript=True)
    live_dashboard()
    # Persistent chart host: not within the periodic Streamlit fragment.
    # Initial srcdoc contains the complete original chart markup and controls.
    initial_html = st.session_state.get("_alpha_chart_html_initial")
    if initial_html:
        safe_html = json.dumps(initial_html, ensure_ascii=False).replace("<", "\\u003c")
        st.html(
            '<div id="alpha-chart-stable-host" style="width:100%;min-height:0"></div>'
            '<script>(function(){'
            'const host=document.getElementById("alpha-chart-stable-host");'
            'if(!host)return;'
            'let frame=host.querySelector("iframe");'
            'if(!frame){frame=document.createElement("iframe");'
            'frame.setAttribute("title","Gráfica BTC interactiva");'
            'frame.style.cssText="width:100%;height:1830px;border:0;display:block;background:#06121a";'
            'frame.setAttribute("scrolling","yes");'
            'frame.srcdoc=' + safe_html + ';host.appendChild(frame);}'
            'window.__alphaPushChart=function(payload){'
            'window.__alphaNextChart=payload;'
            'if(frame.contentWindow)frame.contentWindow.postMessage({kind:"alpha-chart-update",payload:payload},"*");'
            '};'
            'function fitChartHeight(){try{'
            'const panel=frame.contentDocument&&frame.contentDocument.querySelector(".panel");'
            'if(!panel)return;const pixels=Math.max(360,Math.ceil(panel.getBoundingClientRect().bottom+8));'
            'if(frame.style.height!==pixels+"px")frame.style.height=pixels+"px";'
            '}catch(e){}}'
            'window.addEventListener("resize",fitChartHeight);'
            'frame.addEventListener("load",function(){'
            'if(window.__alphaSyncOfficialSignal)window.__alphaSyncOfficialSignal();'
            'if(window.__alphaNextChart)window.__alphaPushChart(window.__alphaNextChart);'
            'fitChartHeight();try{const panel=frame.contentDocument.querySelector(".panel");'
            'if(panel)new ResizeObserver(fitChartHeight).observe(panel);}catch(e){}'
            '});'
            'if(window.__alphaNextChart)window.__alphaPushChart(window.__alphaNextChart);'
            '})();</script>',
            unsafe_allow_javascript=True,
        )

    st.markdown(_RECENT_ALERTS_HOST, unsafe_allow_html=True)
    recent_alerts_panel()

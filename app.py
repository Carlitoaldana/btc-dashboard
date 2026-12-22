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
    page_title="JC Alpha Edge 205 · BTC 15M",
    page_icon="⚡",
    layout="wide",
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

if str(st.query_params.get("page","signal")) not in ("settings","signal_trace"):
    st.markdown("<style>header,footer,#MainMenu,[data-testid=stToolbar]{display:none!important}.stApp{background:#090a0c}div[data-testid=stVerticalBlock]{gap:0!important}</style>", unsafe_allow_html=True)
else:
    st.markdown("<style>.stApp{background:#090a0c;color:#eee}.block-container{max-width:920px!important}</style>", unsafe_allow_html=True)

# =========================================================
# SESSION STATE ORIGINAL
# =========================================================

if st.session_state.get('_jc_signal_version') != 'jc201_reset':
    for k in ('rounds','active_ticker','micro_prices','micro_ticker','first_signal_display','_recent_alert_context','weakness_reading'):
        st.session_state.pop(k,None)
    st.session_state['_jc_signal_version']='jc201_reset'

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

ROUND_STATE_DB = 'btc_signal_round_state_v2_jc201_reset.db'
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

HISTORY_DB = "btc_signal_history_v2_jc201_reset.db"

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
    worker = threading.Thread(target=_history_verification_loop, name='btc-history-verification-jc201_reset', daemon=True)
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
            return price
        except (ValueError, TypeError, OverflowError):
            return None
    # Un precio sin fecha verificable no se anuncia como live.
    return None


def get_kalshi_live_btc(market):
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

def _internal_impulse_context(one, price, atr, mom3, mom15, rvol):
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
    m15 = float(np.clip(price * mom15 / 100.0 / atr, -3, 3))
    volume = float(np.clip(rvol, 0, 3)) if np.isfinite(rvol) else 1.0
    # No invented dollar target: these are dimensionless internal strengths.
    trend = .80 * m3 + .20 * m15
    strength = float(np.clip(trend * (.75 + .25 * efficiency) *
                             (.90 + .10 * min(volume, 1.5)), -3, 3))
    exhaust_up = (previous > .35 and recent < -.10) or (m3 > .35 and recent < -.12)
    exhaust_down = (previous < -.35 and recent > .10) or (m3 < -.35 and recent > .12)
    return {"up": max(0., strength), "down": max(0., -strength),
            "exhaust_up": bool(exhaust_up), "exhaust_down": bool(exhaust_down),
            "reliable": True, "efficiency": round(float(efficiency), 3),
            "recent_atr": round(recent, 3)}


def _entry_route_checks(sig, seconds_left):
    """Evaluate both sides from the same evidence; shared by engine and UI."""
    required = ("rsi", "rsi3", "adx3", "vwap_atr", "macd1", "macd3",
                "vol_ratio", "mom3", "target_atr", "price_ema9_atr")
    if sig.get("data_valid") is False or any(_plan_number(sig.get(k)) is None for k in required):
        return {"valid":False, "sides":{}, "noise_ok":False}
    r1,r3,adx,vw,m1,m3,vol,mom,cushion,live_ema = (float(sig[k]) for k in required)
    d3 = sig.get("trend3")
    impulse = sig.get("impulse_internal") or {}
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
        early_three = d3 != other or (reliable and strength>=.75 and mom*sign>.04 and vol>=.9)
        rsi_vwap = (r1>=52 and vw>=.05) if up else (r1<=48 and vw<=-.05)
        routes = [
            ("IMPULSO ACTUAL", current),
            ("TENDENCIA ALINEADA", [
                ("Tendencia de 3 minutos a favor", d3 == side),
                ("Fuerza de tendencia o RSI suficientes", adx >= 20 or (r3 >= 52 if up else r3 <= 48)),
                ("VWAP y momentum actual respaldan la tendencia", (vw>-.15 if up else vw<.15) and mom*sign>=.012),
                ("Sin agotamiento detectado", not exhausted),
            ]),
            ("TEMPRANA", [
                ("MACD de 3 minutos a favor", m3*sign>0),
                ("RSI de 1 minuto y VWAP a favor", rsi_vwap),
                ("Momentum de 3 minutos a favor", mom*sign>.015),
                ("Tendencia de 3 minutos compatible o superada por fuerza actual", early_three),
                ("Sin agotamiento detectado", not exhausted),
            ]),
            ("TEMPRANA ACELERADA", [
                ("MACD y momentum a favor", m3*sign>0 and mom*sign>.015),
                ("Tendencia de 3 minutos compatible", d3 != other),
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
        context = sig.get("shadow_market_context") or {}
        absorbed = context.get("absorption") == ("POSIBLE ABSORCIÓN DE COMPRAS" if up else "POSIBLE ABSORCIÓN DE VENTAS")
        flow_ok = flow.get("direction")==side and flow.get("valid",False) and not absorbed
        routes.append(("FLUJO + IMPULSO", [
            ("Flujo agresor significativo a favor", flow_ok),
            ("RSI, MACD y precio actuales a favor", (r1>=50 if up else r1<=50) and m1*sign>0 and live_ema*sign>0),
            ("Momentum y VWAP a favor", mom*sign>=.012 and vw*sign>=-.04),
            ("Tendencia de 3 minutos compatible o momentum reforzado", d3 != other or mom * sign >= .025),
            ("Impulso fiable sin agotamiento", reliable and not exhausted),
        ]))
        target_ok = True
        if sig.get("distance") is not None and seconds_left is not None:
            remaining = float(np.clip(seconds_left,0,900))
            weight = .12+.88*(1-remaining/900)**1.6
            tolerance = 1.8-1.4*weight
            if -sign*cushion>tolerance:
                target_ok = (reliable and strength>=.75 and mom*sign>.04 and not exhausted
                             and (all(ok for _,ok in current) or d3 == side))
        sides[side] = []
        for name,checks in routes:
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


OPENING_TARGET_LEVEL_MIN_DISTANCE_USD = 60.0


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
    support_distance = abs(float(target) - support)
    resistance_distance = abs(float(target) - resistance)
    near_support = support_distance <= width
    near_resistance = resistance_distance <= width
    target_width = max(width, OPENING_TARGET_LEVEL_MIN_DISTANCE_USD)
    first_signal_blocked = {}
    if resistance_distance <= target_width and not (ctx["break_up"] and price > resistance):
        first_signal_blocked["UP"] = "Target cerca de la resistencia · esperando ruptura alcista"
    if support_distance <= target_width and not (ctx["break_down"] and price < support):
        first_signal_blocked["DOWN"] = "Target cerca del soporte · esperando ruptura bajista"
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
                  first_signal_blocked=first_signal_blocked,
                  reason="OPENING_LEVEL_CAUTION" if blocked else "NONE",
                  support=support, resistance=resistance,
                  break_up=ctx["break_up"], break_down=ctx["break_down"])
    return result


def _adaptive204(one, atr, prior, gap_atr, seconds_left):
    """Reduce el arrastre de 3m si el precio actual contradice la tendencia.
    Los cambios entre velas se calculan en un solo mercado. El objetivo
    se mide por separado con la fuente live seleccionada por el panel.
    """
    if seconds_left is None or not 0 < seconds_left <= 900 or not atr > 0:
        return prior, None
    # Descartar tramos anteriores a la apertura de la ronda actual.
    n = min(2, int((900-seconds_left)//60))
    recent = one.tail(n+1)
    if len(recent) and "time" in recent:
        times = pd.to_datetime(recent["time"],utc=True)
        recent = recent.loc[times>=times.iloc[-1].floor("15min")]
    if len(recent)<2:
        return 0.25*prior, None
    current, prev = recent.iloc[-1], recent.iloc[-2]
    steps = np.diff(recent["close"].to_numpy(dtype=float))
    net = float(steps.sum())
    travel = float(np.abs(steps).sum())
    efficiency = abs(net)/max(travel,1e-8)
    # Un retroceso aislado tiene menos peso que un giro sostenido.
    drift = float(np.tanh(net/atr))*efficiency
    acceleration = float(current["macd_hist"]-prev["macd_hist"])
    rsi_delta = float(current["rsi"]-prev["rsi"])
    coherent = net*steps[-1]>0 and acceleration*net>0 and rsi_delta*net>0
    freshness = min(1.,(900-seconds_left)/180.)
    carry = .25+.75*freshness
    if gap_atr*prior<0:
        carry /= 1.+abs(gap_atr)
    if prior*net<0:
        carry *= 1.-abs(drift)*(1. if coherent else .5)
    adjusted = prior*carry + drift*(2. if coherent else 1.)
    turn = None
    if (coherent and prior*net<0 and adjusted*net>0
            and len(steps)>=2 and steps[-1]*steps[-2]>0):
        turn = "UP" if net>0 else "DOWN"
    return float(adjusted), turn


def _signal_engine_without_trace(df, target, seconds_left, live_price=None, whale=None):
    one=add_indicators(df); three=_resample_indicators(df,3); five=_resample_indicators(df,5)
    l1,l3,l5=one.iloc[-1],three.iloc[-1],five.iloc[-1]
    candle_price=float(l1["close"]); price=float(live_price) if live_price is not None else candle_price
    def direction(row):
        bull=(row["ema9"]>row["ema21"] and row["macd_hist"]>=0 and row["plus_di"]>=row["minus_di"])
        bear=(row["ema9"]<row["ema21"] and row["macd_hist"]<=0 and row["minus_di"]>=row["plus_di"])
        return "UP" if bull else "DOWN" if bear else "NEUTRAL"
    d3,d5=direction(l3),direction(l5)
    atr=float(l1["atr"]) if pd.notna(l1["atr"]) and l1["atr"]>0 else max(price*.0005,1)
    distance=(price-target) if target is not None else None; distance_pct=(distance/target*100) if target else None
    target_atr=(distance/atr) if distance is not None else 0.0
    vwap=float(l1["vwap"]) if pd.notna(l1["vwap"]) else price; vwap_atr=(price-vwap)/atr
    adx3 = float(l3["adx"]) if pd.notna(l3["adx"]) else 0.0
    adx5=float(l5["adx"]) if pd.notna(l5["adx"]) else 0.0; rsi1=float(l1["rsi"]); rsi3=float(l3["rsi"]); rsi5=float(l5["rsi"])
    rvol=float(l1["vol_ratio"]) if pd.notna(l1["vol_ratio"]) else 1.0
    mom3=float(l1["mom3"]) if pd.notna(l1["mom3"]) else 0.0; mom5=float(l1["mom5"]) if pd.notna(l1["mom5"]) else 0.0; mom15=float(l1["mom15"]) if pd.notna(l1["mom15"]) else 0.0
    impulse = _internal_impulse_context(one, price, atr, mom3, mom15, rvol)
    # Evaluate all routes for both directions before choosing any candidate.
    flow_side = (whale or {}).get("flow_direction") if isinstance(whale,dict) else None
    flow_context = {"direction":flow_side, "valid":False}
    if isinstance(whale,dict):
        flow_context["valid"] = (flow_side in ("UP","DOWN") and
            float(whale.get("buy30") or 0)+float(whale.get("sell30") or 0)>=500_000 and
            float(whale.get("flow_strength") or 0)>=.20)
    route_input = {"rsi":rsi1,"rsi3":rsi3,"adx3":adx3,"vwap_atr":vwap_atr,
        "macd1":float(l1["macd_hist"]),"macd3":float(l3["macd_hist"]),"vol_ratio":rvol,
        "mom3":mom3,"target_atr":target_atr,"distance":distance,
        "price_ema9_atr":(price-float(l1["ema9"]))/atr,
        "ema":"BULL" if l1["ema9"]>l1["ema21"] else "BEAR",
        "trend3":d3,"impulse_internal":impulse,"flow_context_internal":flow_context}
    context = shadow_market_context(df, {"adx3": adx3, "atr": atr}, whale)
    route_input["shadow_market_context"] = context
    route_view = _entry_route_checks(route_input, seconds_left)
    eligible = {side:[route for route in route_view["sides"].get(side,[]) if route["complete"]]
                for side in ("UP","DOWN")}
    # One coherent structure evaluation, shared by all official entry routes.
    # PRESEÑAL is computed separately and is not modified.
    structure = _structure_context(df, price, atr, rvol)
    levels = _level_decision_context(
        df, price, atr, seconds_left, target, mom3, rsi1, rvol, whale)
    structure["level_decision"] = levels
    if levels["veto"] in ("UP", "DOWN"):
        eligible[levels["veto"]] = []
    if levels["reversal"] in ("UP", "DOWN"):
        side = levels["reversal"]
        opposite = "DOWN" if side == "UP" else "UP"
        if not eligible[opposite]:
            eligible[side].append({
                "name": "RECHAZO ESTRUCTURAL CONFIRMADO",
                "checks": [("Nivel probado previamente", True),
                           ("Rechazo y presión actual", True),
                           ("Tiempo y distancia al target compatibles", True)],
                "met": 3, "total": 3, "complete": True})
    # Preserve chart-level protection; confirmed breakouts may pass it.
    if structure["up_blocked"] and levels["breakout"] != "UP":
        eligible["UP"] = []
    if structure["down_blocked"] and levels["breakout"] != "DOWN":
        eligible["DOWN"] = []
    # Mandatory boundary gate on the OFFICIAL entry candidate, independent
    # of route scoring or EMA momentum. Presignal is untouched.
    opening_levels = _opening_level_gate(df, price, atr, rvol, target)
    structure["opening_level_gate"] = opening_levels
    for blocked_side in opening_levels["blocked"]:
        eligible[blocked_side] = []
    choices = [side for side in ("UP","DOWN") if eligible[side]]
    candidate = choices[0] if len(choices)==1 else None
    quality = eligible[candidate][0]["name"] if candidate else "SIN CONFIRMACIÓN" if not choices else "EVIDENCIA CONTRADICTORIA"
    flow_support = {"used":quality=="FLUJO + IMPULSO", "direction":flow_side if flow_context["valid"] else None,
                    "reason":"FLUJO CORROBORADO" if quality=="FLUJO + IMPULSO" else "CONTEXTO"}
    # Compatibility score: descriptive evidence for existing UI/closing reader; no longer gates entries at +/-4.
    trend_evidence = 2.5 if d3 == "UP" else -2.5 if d3 == "DOWN" else 0
    macd_evidence = .75 * np.sign(l3["macd_hist"])
    di_spread = _plan_number(l3["plus_di"] - l3["minus_di"])
    di_evidence = .75 * np.sign(di_spread or 0.0)
    prior = trend_evidence + macd_evidence + di_evidence
    adjusted, turn = _adaptive204(one,atr,prior,target_atr,seconds_left)
    evidence = adjusted + float(np.clip(target_atr, -2, 2))
    if turn:
        blocked = (turn in opening_levels.get("blocked",[]) or levels["veto"]==turn
                   or (structure[turn.lower()+"_blocked"] and levels["breakout"]!=turn))
        if not blocked and candidate in (None,turn):
            candidate, quality = turn, "RECUPERACIÓN ACTUAL"
        else:
            turn = None
    # Context contributes to direction selection, not just diagnostics.
    context_edge = _market_context_edge(context, mom3, target_atr, seconds_left)
    evidence += context_edge
    if candidate is None and len(choices) == 2 and abs(context_edge) >= .55:
        candidate = "UP" if context_edge > 0 else "DOWN"
        quality = "CONTEXTO + " + eligible[candidate][0]["name"]
    # Absorbed aggressive flow cannot alone justify continuation; other routes remain valid.
    # Closing support adapts continuously; it is NOT a calibrated win probability.
    if seconds_left is not None and 0 < seconds_left <= 180 and distance is not None:
        weight = .35 + .35 * (180 - seconds_left) / 180
        evidence = (1-weight)*evidence + weight*float(np.clip(target_atr, -2, 2))*3
    up_probability=float(np.clip(50+evidence*7,5,95)); down_probability=100-up_probability
    momentum="ALCISTA" if d3=="UP" else "BAJISTA" if d3=="DOWN" else "NEUTRAL"
    return {"shadow_market_context":context,"context_edge":context_edge,"turn204":turn,"price":price,"candle_price":candle_price,"rsi":rsi1,"rsi3":rsi3,"rsi5":rsi5,"mom3":mom3,"mom5":mom5,"mom15":mom15,"vol_ratio":rvol,"ema":"BULL" if l1["ema9"]>l1["ema21"] else "BEAR","technical_score":evidence,"target_score":target_atr,"final_score":evidence,"distance":distance,"distance_pct":distance_pct,"momentum":momentum,"up_probability":round(up_probability),"down_probability":round(down_probability),"candidate":candidate,"quality":quality,"trend3":d3,"trend5":d5,"adx":adx5,"adx3":adx3,"plus_di":float(l5["plus_di"]),"minus_di":float(l5["minus_di"]),"macd3":float(l3["macd_hist"]),"macd5":float(l5["macd_hist"]),"atr":atr,"vwap":vwap,"vwap_atr":vwap_atr,"target_atr":target_atr,"impulse_internal":impulse,"entry_route_internal":quality,"flow_support_internal":flow_support,"flow_context_internal":flow_context,"structure_internal":structure,"macd1":float(l1["macd_hist"]),"price_ema9_atr":(price-float(l1["ema9"]))/atr}


def build_presignal(sig, seconds_left):
    """PRESEÑAL INDEPENDIENTE Y REACTIVA.

    Usa la lectura ACTUAL y, a medida que se acerca
    el cierre, reduce el peso de señales lentas (3M/5M) y aumenta el peso de la
    posición actual frente al target. Así puede girar UP/DOWN sin quedarse
    pegada a una tendencia vieja.
    """
    bull = 0.0
    bear = 0.0

    ema = sig.get("ema")
    rsi1 = float(sig.get("rsi", 50) or 50)
    rsi3 = float(sig.get("rsi3", 50) or 50)
    rsi5 = float(sig.get("rsi5", 50) or 50)
    mom3 = float(sig.get("mom3", 0) or 0)
    mom5 = float(sig.get("mom5", 0) or 0)
    trend3 = sig.get("trend3", "NEUTRAL")
    trend5 = sig.get("trend5", "NEUTRAL")
    macd3 = float(sig.get("macd3", 0) or 0)
    macd5 = float(sig.get("macd5", 0) or 0)
    plus_di = float(sig.get("plus_di", 0) or 0)
    minus_di = float(sig.get("minus_di", 0) or 0)
    vwap_atr = float(sig.get("vwap_atr", 0) or 0)
    target_atr = float(sig.get("target_atr", 0) or 0)

    secs = 900 if seconds_left is None else max(0, int(seconds_left))
    # Los marcos lentos importan al principio; cerca del cierre mandan menos.
    slow = 1.0 if secs > 300 else 0.70 if secs > 180 else 0.45 if secs > 90 else 0.25

    if ema == "BULL": bull += 0.85
    elif ema == "BEAR": bear += 0.85

    if trend3 == "UP": bull += 1.10 * slow
    elif trend3 == "DOWN": bear += 1.10 * slow
    if trend5 == "UP": bull += 0.90 * slow
    elif trend5 == "DOWN": bear += 0.90 * slow

    if rsi1 >= 52: bull += 0.90
    elif rsi1 <= 48: bear += 0.90
    if rsi3 >= 51: bull += 0.55 * slow
    elif rsi3 <= 49: bear += 0.55 * slow
    if rsi5 >= 52: bull += 0.30 * slow
    elif rsi5 <= 48: bear += 0.30 * slow

    if mom3 > 0.015: bull += 1.15
    elif mom3 < -0.015: bear += 1.15
    elif mom3 > 0: bull += 0.30
    elif mom3 < 0: bear += 0.30
    if mom5 > 0.025: bull += 0.55 * slow
    elif mom5 < -0.025: bear += 0.55 * slow

    if macd3 > 0: bull += 0.70 * slow
    elif macd3 < 0: bear += 0.70 * slow
    if macd5 > 0: bull += 0.35 * slow
    elif macd5 < 0: bear += 0.35 * slow
    if plus_di > minus_di: bull += 0.50 * slow
    elif minus_di > plus_di: bear += 0.50 * slow

    if vwap_atr >= 0.03: bull += 0.70
    elif vwap_atr <= -0.03: bear += 0.70

    # El target gana importancia progresivamente. No inventa dirección:
    # usa únicamente dónde está BTC respecto al target en este instante.
    if secs > 300:
        tw = 0.65
    elif secs > 180:
        tw = 1.40
    elif secs > 90:
        tw = 2.40
    elif secs > 30:
        tw = 3.60
    else:
        tw = 5.00

    # Magnitud: una separación mayor en ATR da más convicción, sin bloquear
    # cambios cuando BTC cruza el target.
    target_strength = min(1.75, 0.55 + abs(target_atr) * 2.25)
    if target_atr > 0:
        bull += tw * target_strength
    elif target_atr < 0:
        bear += tw * target_strength

    total = bull + bear
    edge = bull - bear
    if total < 1.5 or abs(edge) < 0.35:
        return {"direction":"NEUTRAL", "percent":50, "bull":bull, "bear":bear}

    direction = "UP" if edge > 0 else "DOWN"
    dominant = max(bull, bear)
    share = dominant / total if total else 0.5

    # Porcentaje propio de la preseñal. Puede llegar a 100 solo cuando la
    # lectura actual es realmente dominante; no copia la probabilidad oficial.
    percent = int(round(np.clip(50 + (share - 0.5) * 92 + min(abs(edge), 6.0) * 1.8, 52, 100)))

    return {"direction":direction, "percent":percent, "bull":bull, "bear":bear}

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
    """Report weakening without silently withdrawing a confirmed direction.

    Direction changes are handled by the same confirmation path as entries.
    """
    side = state.get("active_direction")
    if side not in ("UP", "DOWN"):
        _reset_withdrawal(state)
        return
    support, contrary = _retention_assessment(state, signal)
    _reset_withdrawal(state)
    if contrary > support and contrary >= 2:
        state["retention_warning"] = side + " PERDIENDO FUERZA • REEVALUANDO RESPALDO"


def _direction_evidence(signal):
    """Independent evidence families; price relative to target is NOT a trend vote."""
    if not isinstance(signal, dict) or signal.get("data_valid") is False:
        return {}
    families = {}
    ema = signal.get("ema")
    if ema in ("BULL", "BEAR"):
        families["trend"] = "UP" if ema == "BULL" else "DOWN"
    trend = signal.get("trend3")
    if trend in ("UP", "DOWN"):
        families["structure"] = trend
    rsi = _plan_number(signal.get("rsi"))
    if rsi is not None and abs(rsi - 50) >= 3:
        families["oscillator"] = "UP" if rsi > 50 else "DOWN"
    momentum = _plan_number(signal.get("mom3"))
    if momentum is not None and momentum != 0:
        families["momentum"] = "UP" if momentum > 0 else "DOWN"
    return families


def _direction_consistent(candidate, signal, active=None):
    """Single policy for entry and reversal, using nonduplicated families.

    Reversal requires stronger consensus than first entry; a transient
    oscillation cannot override a previously confirmed signal.
    """
    if candidate not in ("UP", "DOWN"):
        return False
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
    Each live feed has a separate short tape. Later reversals are unrestricted.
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



def _flow202(whale):
    buy=_plan_number((whale or {}).get('buy30'))
    sell=_plan_number((whale or {}).get('sell30'))
    ok=buy is not None and sell is not None and min(buy,sell)>=0
    return dict(ok=ok,buy=buy if ok else 0,sell=sell if ok else 0,
                direction=('UP' if buy>sell else 'DOWN' if sell>buy else None) if ok else None)


def _consensus202(sig,market,state,now):
    if not sig or sig.get('data_valid') is False or not market or not market.get('ticker') or market['ticker']!=state.get('ticker'):
        return None
    up=_plan_number(sig.get('up_probability'))
    gap=_plan_number(sig.get('distance'))
    px=_plan_number(sig.get('price'))
    flow=sig.get('panel_flow202') or {}
    if (up is None or not 0<=up<=100 or up==50 or not gap or not px or px<=0 or px-gap<=0
        or not flow.get('ok') or sig.get('price_source') not in ('KALSHI LIVE','COINBASE')):
        return None
    side='UP' if up>50 else 'DOWN'
    if (gap>0)!=(side=='UP') or flow.get('direction')!=side:
        return None
    t=_plan_number(sig.get('observed202'))
    end=pd.to_datetime(market.get('close_time'),utc=True,errors='coerce')
    if t is None or pd.isna(end) or not end.timestamp()-900<=t<end.timestamp() or not 0<=now.timestamp()-t<=LIVE_PRICE_MAX_AGE:
        return None
    return side


def _fresh_observation205(signal,market,state,now):
    """Comprobar origen y vigencia sin exigir que BTC haya cruzado."""
    if not signal or not market or not market.get("ticker") or market["ticker"] != state.get("ticker"):
        return False
    target = _plan_number(get_target_from_market(market))
    price = _plan_number(signal.get("price"))
    stamp = _plan_number(signal.get("observed202"))
    if (target is None or price is None or price <= 0 or stamp is None
            or signal.get("price_source") not in ("KALSHI LIVE","COINBASE")
            or not 0 <= now.timestamp() - stamp <= LIVE_PRICE_MAX_AGE):
        return False
    end = pd.to_datetime(market.get("close_time"), utc=True, errors="coerce")
    return not pd.isna(end) and end.timestamp()-900 <= stamp < end.timestamp()


def _confirmation_without_trace(state, candidate, market, seconds_left, now, signal=None):
    """One confirmation path for foreground and background. Neutral readings
    cancel pending candidates, never erase a confirmed active direction.
    """
    consensus=None if state.get('first_direction') else _consensus202(signal,market,state,now)
    if consensus:
        candidate=consensus
        state['opening_conflict']=None
    else:
        # A candidate is not a confirmation when the available directional
        # evidence contradicts it. Keep the active signal while reassessing.
        recovering = (not state.get("first_direction") and signal
                      and signal.get("turn204")==candidate and signal.get("candidate")==candidate)
        if candidate in ("UP", "DOWN") and not recovering and not _direction_consistent(candidate, signal, state.get("active_direction")):
            candidate = None
        level_gate = ((signal or {}).get("structure_internal") or {}).get("opening_level_gate") or {}
        level_wait = level_gate.get("first_signal_blocked", {}).get(candidate)
        candidate = _round_opening_crosscheck(state, candidate, signal, now)
        # Opening-only veto. Once the round has a confirmed first direction,
        # subsequent retention/reversal is governed by its separate checks.
        if state.get("first_direction") not in ("UP", "DOWN"):
            if level_wait:
                state["opening_conflict"] = level_wait
                candidate = None
            elif candidate in level_gate.get("blocked", ["UP", "DOWN"]):
                candidate = None

    if (not state.get("first_direction") and candidate in ("UP","DOWN")
            and not _fresh_observation205(signal,market,state,now)):
        candidate = None

    # Recalcular el cierre aquí: las consultas de red pueden agotar el contador.
    closed = seconds_left is not None and seconds_left <= 0
    close_time = (market or {}).get("close_time")
    if close_time:
        end = pd.to_datetime(close_time, utc=True, errors="coerce")
        if pd.isna(end):
            candidate = None
        else:
            actual_left = (end - pd.Timestamp(now)).total_seconds()
            seconds_left = actual_left if seconds_left is None else min(seconds_left, actual_left)
            closed = seconds_left <= 0
    if closed:
        _reset_withdrawal(state)
        for key in ("pending_direction", "pending_since", "pending_last_at", "pending_price_source",
                    "active_direction", "active_since"):
            state[key] = None
        state["pending_count"] = 0
        return
    # La primera señal puede confirmarse desde la apertura con datos en vivo
    # y un reloj de ronda válido.
    if state.get("first_direction") is None and seconds_left is None:
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None
        state["pending_price_source"] = None
        state["opening_conflict"] = "Esperando el reloj de la ronda"
        return
    if signal is not None and signal.get("data_valid") is False:
        _reset_withdrawal(state)
        # Una interrupción no demuestra neutralidad ni permite confirmar.
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None
        if seconds_left is not None and seconds_left <= 0:
            state["active_direction"] = None
            state["active_since"] = None
        return
    source = signal.get("price_source") if signal else None
    if source in ("KALSHI LIVE", "COINBASE", "COINBASE CANDLE"):
        if state.get("pending_count", 0) and state.get("pending_price_source") != source:
            # Tres lecturas deben pertenecer a una misma referencia de precio.
            state["pending_direction"] = None
            state["pending_count"] = 0
            state["pending_since"] = None
            state["pending_last_at"] = None
        state["pending_price_source"] = source
    if candidate not in ("UP", "DOWN"):
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None
        _review_active_retention(state, signal, seconds_left, now)
        return

    _review_active_retention(state, signal, seconds_left, now)
    if not state.get("first_direction"):
        mode="consensus" if consensus else "technical"
        if state.get("pending_mode202")!=mode:
            state.update(pending_mode202=mode,pending_count=0,pending_direction=None,
                         pending_since=None,pending_last_at=None)
        stamp = float(signal["observed202"])
        if state.get("pending_direction")==candidate and stamp<=state.get("stamp202",0):
            return
        state["stamp202"]=stamp
    if candidate == state.get("active_direction"):
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None
        return

    last = state.get("pending_last_at")
    if isinstance(last, str):
        try:
            last = datetime.fromisoformat(last)
        except ValueError:
            last = None
    since = state.get("pending_since")
    if isinstance(since, str):
        try:
            since = datetime.fromisoformat(since)
        except ValueError:
            since = None

    if (last is not None and ((now - last).total_seconds() > SIGNAL_CONFIRM_MAX_GAP
                              or (now - last).total_seconds() < 0)):
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None
        last = since = None
    if state.get("pending_direction") != candidate:
        state["pending_direction"] = candidate
        state["pending_count"] = 1
        state["pending_since"] = now.isoformat()
        state["pending_last_at"] = now.isoformat()
        return

    if last is None or (now - last).total_seconds() >= SIGNAL_CONFIRM_INTERVAL:
        state["pending_count"] = int(state.get("pending_count", 0)) + 1
        state["pending_last_at"] = now.isoformat()

    elapsed = (now - since).total_seconds() if since else 0
    if (state["pending_count"] >= SIGNAL_CONFIRM_READINGS
            and elapsed >= SIGNAL_CONFIRM_INTERVAL * (SIGNAL_CONFIRM_READINGS - 1)):
        state["active_direction"] = candidate
        state["active_since"] = now
        if state.get("first_direction") is None:
            state["first_direction"] = candidate
            state["first_signal_time"] = now
            state["first_signal_seconds"] = seconds_left
            state["first_signal_price"] = (get_yes_ask(market) if candidate == "UP"
                                           else get_no_ask(market))
        state["pending_direction"] = None
        state["pending_count"] = 0
        state["pending_since"] = None
        state["pending_last_at"] = None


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

    # Aviso informativo solamente; nunca bloquea ni congela la señal.
    if active == "UP":
        weakness_points = 0
        if sig.get("impulse_internal", {}).get("exhaust_up"): weakness_points += 1
        if score < 0: weakness_points += 1
        if score_change <= -1.25: weakness_points += 1
        if sig.get("mom3",0) < -0.02: weakness_points += 1
        if sig.get("mom5",0) < 0: weakness_points += 1
        if price_change < -8: weakness_points += 1
        if weakness_points >= 2:
            reversal = True
            reversal_text = "UP PERDIENDO FUERZA • PRESIÓN CONTRARIA DETECTADA"

    elif active == "DOWN":
        weakness_points = 0
        if sig.get("impulse_internal", {}).get("exhaust_down"): weakness_points += 1
        if score > 0: weakness_points += 1
        if score_change >= 1.25: weakness_points += 1
        if sig.get("mom3",0) > 0.02: weakness_points += 1
        if sig.get("mom5",0) > 0: weakness_points += 1
        if price_change > 8: weakness_points += 1
        if weakness_points >= 2:
            reversal = True
            reversal_text = "DOWN PERDIENDO FUERZA • PRESIÓN CONTRARIA DETECTADA"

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
BACKGROUND_DATA_REVISION = "jc205_recovery_continuous_history_ia_shadow_v7_active_market_discovery_recent_support_v1_candle_sources_v2_early_signal_v2_multi_indicator49_v1_official_3m"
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
SHADOW_AI_DB = "alpha_ai_shadow_jc201_reset.db"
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
                               whale=background_whale)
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


def _show_weakness_warning(ticker, active, seconds_left, distance, speed10, weakening, previous):
    if not weakening or active not in ("UP", "DOWN") or seconds_left is None or seconds_left <= 0:
        return False, None

    if seconds_left <= 60:
        if distance is None:
            return False, None
        margin = distance if active == "UP" else -distance
        speed_toward_target = None if speed10 is None else (-speed10 if active == "UP" else speed10)
        crossed = margin < 0
        can_reach = speed_toward_target is not None and speed_toward_target > 0 and speed_toward_target * seconds_left >= margin
        return crossed or can_reach, None

    count = 1
    if previous and previous[:2] == (ticker, active):
        previous_seconds, previous_count = previous[2:]
        if 0 <= previous_seconds - seconds_left <= 10:
            count = previous_count + (seconds_left < previous_seconds)
    return count >= 2, (ticker, active, seconds_left, count)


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
    return _fetch190(timeframe)

def _fetch190(timeframe):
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


def _chart_ut_markers(candles, atr_period=10, sensitivity=1.0):
    """UT Bot Alerts by QuantNomad, using regular candles and Wilder's ATR."""
    ranges = []
    markers = []
    previous_close = None
    atr = None
    stop = None
    for candle in candles.itertuples(index=False):
        close = float(candle.close)
        high = float(candle.high)
        low = float(candle.low)
        true_range = high - low
        if previous_close is not None:
            true_range = max(true_range, abs(high - previous_close), abs(low - previous_close))
        prior_close, previous_close = previous_close, close

        if atr is None:
            ranges.append(true_range)
            if len(ranges) < atr_period:
                continue
            atr = sum(ranges) / atr_period
        else:
            atr += (true_range - atr) / atr_period
        gap = sensitivity * atr
        prior_stop = stop
        reference = 0.0 if prior_stop is None else prior_stop
        if close > reference and prior_close is not None and prior_close > reference:
            stop = max(reference, close - gap)
        elif close < reference and prior_close is not None and prior_close < reference:
            stop = min(reference, close + gap)
        else:
            stop = close - gap if close > reference else close + gap

        if prior_stop is None:
            continue
        if prior_close <= prior_stop and close > stop:
            markers.append({"time": int(candle.time.timestamp()), "direction": "UP"})
        elif prior_close >= prior_stop and close < stop:
            markers.append({"time": int(candle.time.timestamp()), "direction": "DOWN"})
    return markers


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
    reversal_markers = _chart_ut_markers(frame)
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
    if rows:
        reversal_markers = [mark for mark in reversal_markers if mark["time"] >= rows[0]["t"]]
    return {"rows": rows, "reversal_markers": reversal_markers,
            "candle_source": df.attrs.get("candle_source", "COINBASE"), "timeframe": timeframe, "price": price or latest,
            "target": float(target) if target is not None else None,
            "signal": active if active in ("UP", "DOWN") else "ESPERANDO",
            "up": float(sig.get("up_probability", 50)),
            "down": float(sig.get("down_probability", 50)),
            "support": support, "resistance": resistance, "round_start": round_start, "round_end": round_end,
            "flow": {"ok": whale is not None, "buy": buy, "sell": sell,
                     "buys": buys, "sells": sells, "direction": direction,
                     "strength": "ALTA" if imbalance >= .6 else "MEDIA" if imbalance >= .3 else "BAJA",
                     "activity": activity, "threshold": threshold},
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
 candleSeries.setMarkers((D.reversal_markers||[]).map(mark => {
  const up=mark.direction==='UP';
  return {time:mark.time,position:up?'belowBar':'aboveBar',
          shape:up?'arrowUp':'arrowDown',color:up?'#38eac3':'#ff7777',size:1.6};
 }));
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
}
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
            btc_df, target, seconds_left, live_btc_price, source, whale=whale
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
    active = (
        state.get("active_direction")
        if state and btc_ok
        else None
    )

    data=_view190(btc_df,market,sig,state,seconds_left,target,live_btc_price,coinbase_live_price,source,whale,reader,micro)
    payload=_trace_json(data).replace("<",r"\u003c")
    st.html("<script>window.jc190last="+payload+";if(window.jc190send)window.jc190send(window.jc190last)</script>",unsafe_allow_javascript=True)


import zlib

SIGNAL_TRACE_DB = "btc_signal_decisions_jc201_reset.db"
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
AI_GATE_MIN_ROWS = 15
AI_GATE_MIN_HOLDOUT = 5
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
        grad[1:] += 0.15 * weights[1:]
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
    if split < 10 or len(np.unique(y[:split])) < 2 or len(np.unique(y[split:])) < 2:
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


def shadow_market_context(df, sig, whale):
    """Estimate regime and possible absorption from existing market data."""
    out = {"regime": "SIN DATOS", "absorption": None, "ready": False}
    try:
        closes = np.asarray(df["close"].tail(16), dtype=float)
        if len(closes) >= 16 and np.isfinite(closes).all():
            changes = np.diff(closes)
            travel = float(np.abs(changes).sum())
            efficiency = abs(float(closes[-1]-closes[0])) / travel if travel else 0.0
            adx = float(sig.get("adx3") or 0)
            out["efficiency"] = round(efficiency, 3)
            out["regime"] = ("LATERAL" if efficiency <= .25 and adx < 25 else
                ("ALCISTA" if closes[-1] > closes[0] else "BAJISTA")
                if efficiency >= .55 and adx >= 20 else "TRANSICIÓN")
        w = whale or {}
        path = np.asarray(w.get("trade_price_path", []), dtype=float)
        b, v = float(w.get("live_buy") or 0), float(w.get("live_sell") or 0)
        b30, v30 = float(w.get("buy30") or 0), float(w.get("sell30") or 0)
        atr = float(sig.get("atr") or 0)
        if len(path) < 7 or not np.isfinite(path).all() or atr <= 0 or b+v < 750000 or b30+v30 < 1750000:
            return out
        i10, i30 = (b-v)/(b+v), (b30-v30)/(b30+v30)
        move = float(np.median(path[-3:])-np.median(path[:3]))
        out.update(ready=True, imbalance10=round(i10,3), imbalance30=round(i30,3), move_atr=round(move/atr,3))
        if abs(i10) >= .28 and abs(i30) >= .18 and i10*i30 > 0:
            direction = 1 if i10 > 0 else -1
            if direction*move <= .05*atr and float(np.ptp(path)) <= .65*atr:
                out["absorption"] = "POSIBLE ABSORCIÓN DE COMPRAS" if direction > 0 else "POSIBLE ABSORCIÓN DE VENTAS"
    except (TypeError, ValueError, KeyError, IndexError, OverflowError):
        pass
    return out


def _market_context_edge(context, mom3, target_atr, seconds_left):
    regime = context.get("regime")
    edge = 0.0
    if regime in ("ALCISTA", "BAJISTA"):
        direction = 1 if regime == "ALCISTA" else -1
        if direction * mom3 > 0:
            edge += direction * .65 * float(context.get("efficiency", 0))
    elif regime == "LATERAL":
        edge += .25 * float(np.clip(target_atr, -1, 1))
    absorption = context.get("absorption")
    if context.get("ready") and absorption:
        direction = -1 if absorption == "POSIBLE ABSORCIÓN DE COMPRAS" else 1
        edge += direction * (.85 if direction * mom3 > 0 else .35)
    return float(np.clip(edge, -1.25, 1.25))


def build_signal(df, target, seconds_left, live_price=None, price_source=None, whale=None):
    _TRACE_CONTEXT.build_id = None
    _TRACE_CONTEXT.build_payload = None
    sig = _signal_engine_without_trace(df, target, seconds_left, live_price, whale=whale)
    sig["price_source"] = price_source
    sig = _apply_ai_signal_gate(sig)
    sig["observed202"]=getattr(_PRICE_OBSERVATIONS,"values",{}).get(price_source) if live_price is not None else None
    sig["panel_flow202"]=_flow202(whale)
    try:
        candles = [[row.time.isoformat(), float(row.open), float(row.high), float(row.low), float(row.close), float(row.volume)] for row in df.itertuples()]
        payload = {"candles":candles, "candle_metadata":dict(df.attrs), "target":target, "seconds_left":seconds_left, "live_price":live_price, "signal":sig}
        _TRACE_CONTEXT.build_payload = payload
        _TRACE_CONTEXT.build_id = _trace_event("build", payload)
    except Exception:
        pass
    return sig


def confirm_round_candidate(state, candidate, market, seconds_left, now, signal=None):
    before = dict(state)
    if state.get("signal_engine_revision") != "recovery_205":
        # Migrate state without deleting the already confirmed direction.
        state["signal_engine_revision"] = "recovery_205"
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
RECENT_ALERTS_DB = 'btc_signal_recent_alerts_jc201_reset.db'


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
                             ask=_plan_number(state.get("first_signal_price")), support=support, target=target if target is not None else _plan_number(metrics.get('target')) if captured else None,
                             close_time=metrics.get('close_time') if captured else None, outcome=None, closed=False)

    conn = None
    try:
        conn = sqlite3.connect('file:' + ROUND_STATE_DB + '?mode=ro', uri=True, timeout=0.1)
        for row in conn.execute('SELECT payload FROM round_state ORDER BY updated_at DESC LIMIT 900'):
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
        for row in conn.execute('SELECT * FROM round_history ORDER BY closed_at DESC LIMIT 900'):
            data = dict(row)
            side = data.get('first_signal')
            at = _recent_alert_time(data.get('first_signal_time'))
            if side not in ('UP', 'DOWN') or at is None:
                continue
            ticker = data['ticker']
            item = items.setdefault(ticker, dict(ticker=ticker, support=None, edge=None, close_time=None))
            if item.get('side')!=side or _recent_alert_time(item.get('first_at'))!=at:
                item.update(ask=None,support=None)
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
        for row in conn.execute('SELECT * FROM recent_signal_metrics ORDER BY first_at DESC LIMIT 900'):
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



# Vista 190. Solo lectura de mercado y del historial de primeras señales.
from concurrent.futures import ThreadPoolExecutor
import base64

@st.cache_resource
def _chart_cache190():
    return ThreadPoolExecutor(max_workers=3), threading.Lock(), {}

def _long190(tf):
    pool,lock,cache=_chart_cache190()
    now=time.monotonic()
    with lock:
        stamp,old,job=cache.get(tf,(-1e9,None,None))
        if job is not None and job.done():
            try:
                old=job.result()
            except Exception:
                old=None
            job=None
        if job is None and now-stamp>60:
            job=pool.submit(_fetch190,tf)
            stamp=now
        cache[tf]=(stamp,old,job)
        return old

def _stats190(items,now):
    zone=ZoneInfo('America/New_York')
    start=now.timestamp()-7*86400
    hours=[[0,0] for _ in range(24)]
    rows=[]
    for item in items:
        ts=_recent_alert_time(item['first_at'])
        if ts is None or not start<=ts.timestamp()<=now.timestamp():
            continue
        local=ts.astimezone(zone)
        status=item['status']
        if status in ('GANADA','PERDIDA'):
            bucket=hours[local.hour]
            bucket[0]+=int(status=='GANADA')
            bucket[1]+=1
        price=_plan_number(item.get('ask'))
        price=round(100*price,2) if price is not None and 0<price<=1 else None
        rows.append(dict(at=local.strftime('%d/%m ')+local.strftime('%I:%M %p').lstrip('0'),side=item['side'],status=status,
                         support=item.get('support'),target=item.get('target'),price=price))
    return dict(hours=hours,rows=rows)

def _view190(df,market,sig,state,seconds,target,live,spot,source,whale,reader,micro):
    now=datetime.now(timezone.utc)
    market=market or {}
    state=state or {}
    items=_recent_alert_rows(state,sig,market,limit=900,now=now)
    out=_stats190(items,now)
    ok=df is not None and len(df)>0 and sig.get('data_valid') is not False
    first=state.get('first_direction')
    side=first if first in ('UP','DOWN') else None
    up=_plan_number(sig.get('up_probability')) if ok else None
    active=state.get('active_direction') if ok else None
    out.update(watchTime=now.timestamp(),askUp=get_yes_ask(market),askDown=get_no_ask(market),left=seconds,first=side,active=active,up=up,target=target,live=live,source=source,
               ticker=market.get('ticker'),ask=get_yes_ask(market) if side=='UP' else get_no_ask(market) if side=='DOWN' else None,
               initial=(state.get('recent_alert_metrics') or {}).get('support'),
               chart={},moves=[],flow={},reader=reader.get('headline'),note=reader.get('note'),
               pace=[_plan_number(micro.get('change_'+str(n)+'s')) for n in (30,10,5)],
               time=now.astimezone(ZoneInfo('America/New_York')).strftime('%I:%M:%S %p').lstrip('0'),
               error='Sin velas actuales' if not ok else 'Esperando ronda de Kalshi' if not market else '')
    if not ok:
        return out
    c=df.close.to_numpy(dtype=float)
    out['moves']=[round(float(c[-1]-c[-1-n]),2) if len(c)>n else None for n in (1,5,10,30)]
    if len(c)>=32 and seconds and live is not None:
        hist=c[:-1]
        d=np.diff(hist[-31:])
        sigma=float(np.sqrt(.65*np.mean(d[-10:]**2)+.35*np.mean(d**2)))
        drift=sum(w*(hist[-1]-hist[-1-n])/n for w,n in zip((.35,.30,.20,.15),(1,5,10,30)))
        out['sigma']=sigma
        out['projection']=float(live+np.clip(drift,-sigma,sigma)*3*(-math.expm1(-seconds/180)))
    for tf,minutes in [('1m',1),('5m',5),('15m',15),('1h',60),('4h',240),('1D',1440)]:
        candidates=[]
        if minutes>=15:
            try:
                remote=_long190('1h' if tf=='4h' else tf)
                if remote is not None and len(remote)>=16:
                    candidates.append((remote,tf))
            except Exception:
                pass
        if minutes<=60:
            candidates.append((df,'local'))
        for data,kind in candidates:
            try:
                base=data[['time','open','high','low','close','volume']].copy()
                base['time']=pd.to_datetime(base['time'],utc=True)
                base=base.sort_values('time').drop_duplicates('time')
                for col in ['open','high','low','close','volume']:
                    base[col]=pd.to_numeric(base[col],errors='coerce')
                base=base.dropna()
                if base.empty or not np.isfinite(base.iloc[:,1:].to_numpy(dtype=float)).all():
                    continue
                venue=base.attrs.get('candle_source','COINBASE')
                if kind=='local' and minutes in (15,60):
                    base=base.set_index('time').resample(str(minutes)+'min').agg(
                        {'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).dropna().reset_index()
                    base.attrs['candle_source']=venue+' · 1m agrupadas'
                if minutes==15 and kind!='local' and base.time.iloc[-1] < pd.Timestamp(now).floor('15min'):
                    continue
                chart=_neon_payload(base,spot if venue=='COINBASE' else None,target,active,tf,sig,whale,market)
                if tf=='1m':out['flow']=chart['flow']
                if len(chart['rows'])<2 or chart['age']>minutes*60+120:
                    continue
                out['chart'][tf]={k:chart[k] for k in ('rows','support','resistance','reversal_markers','candle_source')}
                break
            except (TypeError,ValueError,KeyError,IndexError,AttributeError,OverflowError):
                continue
    plan=state.get('exit_plan') or {}
    out['flow'].update(sig.get('panel_flow202') or {})
    if not side and state.get('pending_direction') in ('UP','DOWN'):
        out['pending202']='Confirmando '+state['pending_direction']+' · '+str(state.get('pending_count',0))+'/'+str(SIGNAL_CONFIRM_READINGS)
    out['plan']=[plan.get('target_btc'),plan.get('invalidation_btc')]
    return out

def _mount190():
    markup=zlib.decompress(base64.b64decode(_PAGE190)).decode()
    encoded=json.dumps(markup,ensure_ascii=False).replace('<',r'\u003c')
    st.html("""<style>.block-container{max-width:1160px!important;padding:0!important}.stApp{background:#090a0c!important}</style>
    <div id="jc190host"></div><script>(function(){
    const host=document.getElementById('jc190host');if(!host)return;
    const f=document.createElement('iframe');f.title="JC Alpha Edge BTC 15 minutos";
    f.style.cssText='width:100%;height:960px;display:block;background:#090a0c;border:0';
    window.jc190send=d=>{window.jc190last=d;if(f.contentWindow?.paint190)f.contentWindow.paint190(d)};
    window.jc190last=null;
    f.onload=()=>{const m=f.contentDocument.querySelector('main');if(!m)return;
    const size=()=>{f.style.height=Math.ceil(m.getBoundingClientRect().height+4)+'px'};
    new ResizeObserver(size).observe(m);size();
    if(window.jc190last)window.jc190send(window.jc190last)};
    f.srcdoc="""+encoded+""";host.replaceChildren(f);
    })()</script>""",unsafe_allow_javascript=True)


_PAGE190 = b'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'

def backup205():
    """Instantánea local única. Nunca sustituye archivos originales."""
    import os, tempfile
    from contextlib import closing
    for db in (HISTORY_DB,ROUND_STATE_DB,RECENT_ALERTS_DB):
        dest=db+'.antes205.bak'
        if not os.path.isfile(db) or os.path.exists(dest):
            continue
        try:
            with tempfile.NamedTemporaryFile(dir='.') as tmp:
                with closing(sqlite3.connect('file:'+db+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp.name)) as dst:
                    src.backup(dst)
                    if dst.execute('PRAGMA quick_check').fetchone()!=('ok',):
                        raise ValueError('Copia incompleta')
                os.link(tmp.name,dest)
        except FileExistsError:
            continue
        except (OSError,sqlite3.Error,ValueError):
            st.warning('No se pudo guardar la copia local de '+db+'. Conserva la base original.')

# Inicia una sola vez el registrador autónomo continuo.
backup205()
start_continuous_history_worker()
start_history_verifier()

page = str(st.query_params.get("page", "signal"))
if page == "signal_trace":
    render_signal_trace_page()
elif page == "settings":
    render_history_page()
else:
    _mount190()
    live_dashboard()

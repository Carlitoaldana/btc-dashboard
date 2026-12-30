#!/usr/bin/env python3
"""
TITAN · Centro de Operaciones — Kalshi Combos 15M (REAL)
=======================================================
Base: archivo original del usuario (Feed, discovery KX*15M, WebSocket, parse_market).
Estrategia: un combo ALL-UP + un combo ALL-DOWN por ronda de 15 minutos.
Flujo oficial: Multivariate Event Collection → Create Market → RFQ → Accept → Hold hasta liquidación.
Sin ventas anticipadas, sin SL, sin TP.
Sin fallback a órdenes individuales.

Ejecutar:
  streamlit run TITAN_KALSHI_COMBO_BOT.py

Variables de entorno:
  KALSHI_API_KEY_ID
  KALSHI_PRIVATE_KEY          (contenido PEM)  o  KALSHI_PRIVATE_KEY_PATH
  SIMULATION=1                (1 = solo simula, 0 = real)
  TARGET_COST_USD=2.00
  MIN_LEGS=6
  MAX_LEGS=14
"""

from __future__ import annotations

import json, time, re, math, threading, os, base64, zlib, hashlib, tempfile, uuid, csv
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Núcleo original del usuario (Feed + discovery + WebSocket + parse)
# ---------------------------------------------------------------------------

SYMBOLS = ('BTC', 'ETH', 'SOL', 'XRP', 'DOGE', 'BNB', 'ZEC', 'HYPE')
BASE = 'https://external-api.kalshi.com/trade-api/v2'
READ_BASE = 'https://external-api-read.kalshi.com/trade-api/v2'

def num(x):
    try:
        f = float(x)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None

def ts(x):
    try:
        return datetime.fromisoformat(x.replace('Z', '+00:00')).timestamp()
    except (ValueError, TypeError, AttributeError):
        return 0

def get_json(url, params=None, headers=None, timeout=8):
    if params:
        url += '?' + urlencode(params)
    h = {'User-Agent': 'TitanCombo/2.0', 'Accept': 'application/json'}
    if headers:
        h.update(headers)
    req = Request(url, headers=h)
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)

def kalshi(path, params=None):
    return get_json(BASE + path, params)

def kalshi_read(path, params=None):
    return get_json(READ_BASE + path, params)

def target(m):
    n = num(m.get('floor_strike'))
    if n is not None and n > 0:
        return n
    for key in ('yes_sub_title', 'subtitle', 'title', 'functional_strike'):
        s = str(m.get(key, ''))
        p = re.search(r'(?:price to beat|target|strike)\s*[:\-]?\s*\$?([\d,]+(?:\.\d+)?)', s, re.I)
        if p:
            n = num(p.group(1).replace(',', ''))
            if n and n > 0:
                return n
        p = re.search(r'\$([\d,]+(?:\.\d+)?)\s*(?:or (?:above|higher|more)|and above)', s, re.I)
        if p:
            n = num(p.group(1).replace(',', ''))
            if n and n > 0:
                return n
    return None

def cents(m, field):
    # Prioriza *_dollars (string) y cae a centavos enteros
    d = m.get(field + '_dollars')
    if d is not None:
        v = num(d)
        if v is not None:
            return round(v * 100, 4)
    v = num(m.get(field))
    if v is not None:
        # Si parece ya en dólares (< 2) lo convertimos
        if 0 <= v <= 1.5:
            return round(v * 100, 4)
        return v
    return None

def parse_market(symbol, m, now):
    close = ts(m.get('close_time'))
    start = ts(m.get('open_time'))
    ticker = m.get('ticker', '')
    if not (isinstance(ticker, str) and ticker.startswith('KX' + symbol + '15M-') and
            start > 0 and start <= now < close and close - 900 <= now and
            m.get('status') in ('active', 'open')):
        return None
    if m.get('strike_type') not in (None, '', 'greater', 'greater_or_equal'):
        return None
    yb, ya, nb, na = (cents(m, k) for k in ('yes_bid', 'yes_ask', 'no_bid', 'no_ask'))
    if nb is None and ya is not None:
        nb = 100 - ya
    if na is None and yb is not None:
        na = 100 - yb
    if yb is None or ya is None or nb is None or na is None or yb > ya or nb > na:
        return None
    if not all(0 <= v <= 100 for v in (yb, ya, nb, na)):
        return None
    if abs(na + yb - 100) > 0.051 or abs(nb + ya - 100) > 0.051:
        return None
    mid = (yb + ya) / 2
    return dict(
        symbol=symbol, ticker=ticker, close=close, open=close - 900,
        target=target(m), canClose=m.get('can_close_early', True),
        up=ya, down=na, upBid=yb, downBid=nb,
        upSize=num(m.get('yes_ask_size_fp')),
        downSize=num(m.get('no_ask_size_fp')) if num(m.get('no_ask_size_fp')) is not None else num(m.get('yes_bid_size_fp')),
        upBidSize=num(m.get('yes_bid_size_fp')),
        downBidSize=num(m.get('no_bid_size_fp')) if num(m.get('no_bid_size_fp')) is not None else num(m.get('yes_ask_size_fp')),
        probUp=round(mid, 2), mid=mid, quoteTime=now,
        event_ticker=m.get('event_ticker', ''),
        title=m.get('title', ''),
    )


class Feed:
    def __init__(self, start=True):
        self.lock = threading.Lock()
        self.snapshot = {'coins': [], 'results': {}, 'updated': 0, 'status': 'Conectando a Kalshi…'}
        self.watch = {}
        self.ids = {}
        self.close = {}
        self.series_refresh = 0
        self.hist = {}
        self.spot_hist = {}
        self.spot = {}
        self.spot_time = 0
        self.spot_refresh = 0
        self.last_access = time.time()
        self.refresh_event = threading.Event()
        self.last_refresh_request = 0
        self.result_cache = {}
        self.result_checks = {}
        self.ws_quotes = {}
        self.ws_tickers = ()
        self.ws_lock = threading.Lock()
        self.ws_enabled = bool(os.getenv('KALSHI_API_KEY_ID') and (
            os.getenv('KALSHI_PRIVATE_KEY') or os.getenv('KALSHI_PRIVATE_KEY_PATH')))
        self.http_rows = {}
        self.http_at = 0
        if start and self.ws_enabled:
            threading.Thread(target=self.ws_loop, daemon=True).start()
        if start:
            self.thread = threading.Thread(target=self.loop, daemon=True)
            self.thread.start()
            self.spot_thread = threading.Thread(target=self.spot_loop, daemon=True)
            self.spot_thread.start()

    def ws_loop(self):
        delay = 2
        while True:
            sock = None
            try:
                import websocket
                from cryptography.hazmat.primitives import hashes, serialization
                from cryptography.hazmat.primitives.asymmetric import padding
                key = os.getenv('KALSHI_PRIVATE_KEY')
                if not key:
                    key = open(os.environ['KALSHI_PRIVATE_KEY_PATH'], 'rb').read().decode()
                private = serialization.load_pem_private_key(
                    key.replace('\\n', '\n').encode(), password=None)
                with self.ws_lock:
                    tickers = self.ws_tickers
                if not tickers or time.time() - self.last_access > 120:
                    time.sleep(2)
                    continue
                stamp = str(int(time.time() * 1000))
                path = '/trade-api/ws/v2'
                sig = private.sign(
                    (stamp + 'GET' + path).encode(),
                    padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32),
                    hashes.SHA256())
                sock = websocket.create_connection(
                    'wss://external-api.kalshi.com' + path,
                    header=[
                        'KALSHI-ACCESS-KEY: ' + os.environ['KALSHI_API_KEY_ID'],
                        'KALSHI-ACCESS-TIMESTAMP: ' + stamp,
                        'KALSHI-ACCESS-SIGNATURE: ' + base64.b64encode(sig).decode()
                    ],
                    timeout=5)
                sock.send(json.dumps({
                    'id': 1, 'cmd': 'subscribe',
                    'params': {'channels': ['ticker'], 'market_tickers': list(tickers)}
                }))
                while True:
                    with self.ws_lock:
                        if tickers != self.ws_tickers:
                            break
                    if time.time() - self.last_access > 120:
                        break
                    try:
                        raw = sock.recv()
                    except Exception:
                        continue
                    if not raw:
                        break
                    event = json.loads(raw)
                    if event.get('type') == 'error':
                        raise RuntimeError('WS subscription error')
                    if event.get('type') != 'ticker':
                        continue
                    m = event.get('msg', {})
                    t = m.get('market_ticker')
                    if t not in tickers:
                        continue
                    yb, ya = cents(m, 'yes_bid'), cents(m, 'yes_ask')
                    if yb is None or ya is None or yb > ya:
                        continue
                    with self.ws_lock:
                        self.ws_quotes[t] = (time.time(), yb, ya)
                    delay = 2
                    self.refresh_event.set()
            except Exception:
                time.sleep(delay)
                delay = min(60, delay * 2)
            finally:
                if sock:
                    try:
                        sock.close()
                    except Exception:
                        pass
                with self.ws_lock:
                    self.ws_quotes.clear()

    def request_refresh(self):
        with self.lock:
            now = time.time()
            if now - self.last_refresh_request < 1.5:
                return
            self.last_refresh_request = now
        self.refresh_event.set()

    def spot_loop(self):
        while True:
            try:
                self.update_spot(time.time())
            except Exception:
                pass
            time.sleep(4)

    def read(self, ticker=None):
        self.last_access = time.time()
        with self.lock:
            snap = dict(self.snapshot)
            if ticker and ticker in self.watch:
                self.watch[ticker] = time.time()
            return snap

    def discover(self, s, now):
        try:
            data = kalshi('/markets', {
                'series_ticker': 'KX' + s + '15M',
                'status': 'open',
                'limit': 20
            })
            markets = data.get('markets', [])
            best = None
            for m in markets:
                c = parse_market(s, m, now)
                if c and (best is None or c['close'] < best['close']):
                    best = c
            return best
        except Exception:
            return None

    def update_spot(self, now):
        # Spot opcional desde CoinGecko / Binance (no crítico para combos)
        try:
            url = 'https://api.binance.com/api/v3/ticker/price'
            data = get_json(url)
            mapping = {
                'BTC': 'BTCUSDT', 'ETH': 'ETHUSDT', 'SOL': 'SOLUSDT',
                'XRP': 'XRPUSDT', 'DOGE': 'DOGEUSDT', 'BNB': 'BNBUSDT'
            }
            spots = {}
            for item in data:
                for sym, pair in mapping.items():
                    if item.get('symbol') == pair:
                        spots[sym] = num(item.get('price'))
            with self.lock:
                self.spot = spots
                self.spot_time = now
        except Exception:
            pass

    def loop(self):
        while True:
            try:
                self.cycle()
            except HTTPError as e:
                if e.code == 429:
                    time.sleep(8)
                else:
                    time.sleep(2)
            except Exception:
                time.sleep(3)
            self.refresh_event.wait(timeout=2.5)
            self.refresh_event.clear()

    def cycle(self):
        now = time.time()
        if now - self.series_refresh > 0:
            for s in SYMBOLS:
                c = self.discover(s, now)
                if c:
                    with self.lock:
                        self.ids[s] = c['ticker']
                        self.close[s] = c['close']
                        self.watch[c['ticker']] = now
            self.series_refresh = time.time() + (45 if len(self.ids) < len(SYMBOLS) else 180)

        with self.lock:
            watch = {k for k, v in self.watch.items() if now - v < 180}
        tickers = list(set(self.ids.values()) | watch)
        if not tickers:
            with self.lock:
                self.snapshot = {
                    'coins': [], 'results': {}, 'updated': 0,
                    'status': 'Sin contratos vigentes verificados'
                }
            return

        with self.ws_lock:
            self.ws_tickers = tuple(sorted(self.ids.values()))
            live = {t: q for t, q in self.ws_quotes.items()
                    if now - q[0] <= 3 and t in self.ids.values()}
        all_live = bool(self.ids) and all(t in live for t in self.ids.values())

        if not all_live or now - self.http_at >= 5 or any(t not in self.http_rows for t in tickers):
            rows = []
            for i in range(0, len(tickers), 80):
                try:
                    chunk = kalshi('/markets', {
                        'tickers': ','.join(tickers[i:i + 80]),
                        'limit': 100
                    }).get('markets', [])
                    rows.extend(chunk)
                except HTTPError as e:
                    if e.code == 429:
                        raise
            self.http_rows = {m.get('ticker'): m for m in rows}
            self.http_at = time.time()

        marketmap = {t: dict(m) for t, m in self.http_rows.items()}
        for t, (qt, yb, ya) in live.items():
            if t not in marketmap or time.time() - qt > 3:
                continue
            m = marketmap[t]
            for field, value in [('yes_bid', yb), ('yes_ask', ya),
                                 ('no_bid', 100 - ya), ('no_ask', 100 - yb)]:
                m[field + '_dollars'] = str(value / 100)

        quote_time = time.time()
        with self.lock:
            spot = dict(self.spot)
            spot_time = self.spot_time

        result = {}
        coins = []
        for s, t in list(self.ids.items()):
            c = parse_market(s, marketmap.get(t, {}), quote_time)
            if not c:
                continue
            hist = self.hist.setdefault(t, deque(maxlen=180))
            hist.append((quote_time, c['mid']))
            c['history'] = [v for _, v in hist]
            recent_hist = [(tm, v) for tm, v in hist if tm >= quote_time - 60]
            c['recentHistory'] = [v for _, v in recent_hist]
            c['sampleInterval'] = ((recent_hist[-1][0] - recent_hist[0][0]) /
                                   (len(recent_hist) - 1) if len(recent_hist) > 1 else None)
            recent = [v for tm, v in hist if tm >= quote_time - 20]
            c['momentum'] = recent[-1] - recent[0] if len(recent) >= 3 else None
            c['samples'] = len(recent)
            c['spot'] = spot.get(s) if time.time() - spot_time <= 20 else None
            c['spotTime'] = spot_time if c['spot'] else None
            if c['spot']:
                sh = self.spot_hist.setdefault(s, deque(maxlen=180))
                if not sh or sh[-1][0] != spot_time:
                    sh.append((spot_time, c['spot']))
                while sh and spot_time - sh[0][0] > 900:
                    sh.popleft()
                c['spotMomentum'] = ((sh[-1][1] / sh[0][1] - 1) * 100
                                     if len(sh) >= 2 else None)
            else:
                c['spotMomentum'] = None
            coins.append(c)

        self.hist = {k: v for k, v in self.hist.items() if k in self.ids.values()}
        with self.lock:
            self.snapshot = {
                'coins': coins,
                'results': result,
                'updated': quote_time if coins else 0,
                'status': (f'Kalshi · {len(coins)}/{len(SYMBOLS)} contratos · '
                           + ('WS' if all_live else 'HTTP')
                           if coins else 'Sin contratos vigentes verificados')
            }


# ---------------------------------------------------------------------------
# Capa de autenticación y cliente REST (endpoints oficiales)
# ---------------------------------------------------------------------------

class KalshiAuth:
    def __init__(self):
        self.api_key_id = os.getenv('KALSHI_API_KEY_ID', '')
        key = os.getenv('KALSHI_PRIVATE_KEY')
        if not key and os.getenv('KALSHI_PRIVATE_KEY_PATH'):
            key = Path(os.environ['KALSHI_PRIVATE_KEY_PATH']).read_text()
        if not self.api_key_id or not key:
            self.private_key = None
            return
        from cryptography.hazmat.primitives import serialization
        self.private_key = serialization.load_pem_private_key(
            key.replace('\\n', '\n').encode(), password=None)

    def available(self) -> bool:
        return bool(self.api_key_id and self.private_key)

    def headers(self, method: str, path: str) -> Dict[str, str]:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding, ed25519
        import base64 as b64
        ts_ms = str(int(time.time() * 1000))
        path_clean = path.split('?')[0]
        msg = f"{ts_ms}{method.upper()}{path_clean}".encode()
        if isinstance(self.private_key, ed25519.Ed25519PrivateKey):
            sig = self.private_key.sign(msg)
        else:
            sig = self.private_key.sign(
                msg,
                padding.PSS(mgf=padding.MGF1(hashes.SHA256()),
                            salt_length=padding.PSS.DIGEST_LENGTH),
                hashes.SHA256())
        return {
            'KALSHI-ACCESS-KEY': self.api_key_id,
            'KALSHI-ACCESS-TIMESTAMP': ts_ms,
            'KALSHI-ACCESS-SIGNATURE': b64.b64encode(sig).decode(),
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }


class KalshiTradeClient:
    """Cliente que solo usa endpoints documentados oficialmente."""

    def __init__(self, auth: KalshiAuth):
        self.auth = auth

    def _req(self, method: str, path: str, body: Any = None, read: bool = False) -> Dict:
        base = READ_BASE if read else BASE
        url = base + path
        headers = self.auth.headers(method, path)
        data = None
        if body is not None:
            data = json.dumps(body).encode()
        req = Request(url, data=data, headers=headers, method=method)
        with urlopen(req, timeout=12) as resp:
            if resp.status == 204 or not resp.length:
                return {}
            return json.load(resp)

    # Multivariate
    def list_collections(self, status: str = 'open') -> List[Dict]:
        data = self._req('GET', f'/multivariate_event_collections?status={status}&limit=100', read=True)
        return data.get('multivariate_contracts', [])

    def create_combo_market(self, collection_ticker: str,
                            selected_markets: List[Dict]) -> Dict:
        """
        POST /multivariate_event_collections/{collection_ticker}
        selected_markets = [{"event_ticker": "...", "market_ticker": "..."}, ...]
        """
        body = {
            'selected_markets': selected_markets,
            'with_market_payload': True
        }
        return self._req('POST', f'/multivariate_event_collections/{collection_ticker}', body)

    # RFQ
    def create_rfq(self, market_ticker: str, target_cost_dollars: str,
                   rest_remainder: bool = False) -> str:
        body = {
            'market_ticker': market_ticker,
            'rest_remainder': rest_remainder,
            'target_cost_dollars': target_cost_dollars,
            'obscure_creator_id': True,
        }
        data = self._req('POST', '/communications/rfqs', body)
        return data['id']

    def get_quotes(self, rfq_id: str) -> List[Dict]:
        data = self._req('GET', f'/communications/quotes?rfq_id={rfq_id}', read=True)
        return data.get('quotes', [])

    def accept_quote(self, rfq_id: str, quote_id: str, side: str) -> Dict:
        body = {'accepted_side': side}
        return self._req('PUT',
                         f'/communications/rfqs/{rfq_id}/quotes/{quote_id}/accept',
                         body)

    def delete_rfq(self, rfq_id: str) -> None:
        try:
            self._req('DELETE', f'/communications/rfqs/{rfq_id}')
        except Exception:
            pass

    # Portfolio
    def get_positions(self) -> List[Dict]:
        data = self._req('GET', '/portfolio/positions', read=True)
        return data.get('market_positions', [])

    def get_fills(self, limit: int = 50) -> List[Dict]:
        data = self._req('GET', f'/portfolio/fills?limit={limit}', read=True)
        return data.get('fills', [])

    def get_balance(self) -> Dict:
        return self._req('GET', '/portfolio/balance', read=True)


# ---------------------------------------------------------------------------
# Motor de combos (UP + DOWN)
# ---------------------------------------------------------------------------

HISTORY_FILE = Path('titan_combo_history.csv')
HISTORY_FIELDS = [
    'timestamp', 'round_id', 'mode', 'side', 'market_ticker',
    'legs', 'cost_usd', 'rfq_id', 'quote_id', 'accepted_side',
    'status', 'pnl_usd', 'notes'
]


class ComboEngine:
    def __init__(self, feed: Feed, client: Optional[KalshiTradeClient], simulation: bool = True):
        self.feed = feed
        self.client = client
        self.simulation = simulation
        self.min_legs = int(os.getenv('MIN_LEGS', '6'))
        self.max_legs = int(os.getenv('MAX_LEGS', '14'))
        self.target_cost = float(os.getenv('TARGET_COST_USD', '2.00'))
        self.lock = threading.Lock()
        self.history: List[Dict] = []
        self.current_round: Optional[Dict] = None
        self._load_history()

    def _load_history(self):
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, newline='', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    self.history = list(reader)
            except Exception:
                self.history = []

    def _save_row(self, row: Dict):
        self.history.append(row)
        write_header = not HISTORY_FILE.exists()
        with open(HISTORY_FILE, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=HISTORY_FIELDS)
            if write_header:
                w.writeheader()
            w.writerow({k: row.get(k, '') for k in HISTORY_FIELDS})

    def get_open_coins(self) -> List[Dict]:
        snap = self.feed.read()
        coins = snap.get('coins') or []
        # Solo los que tienen event_ticker y están vivos
        return [c for c in coins if c.get('event_ticker') and c.get('ticker')]

    def find_collection(self, event_tickers: List[str]) -> Optional[Dict]:
        if not self.client:
            return None
        try:
            cols = self.client.list_collections(status='open')
        except Exception as e:
            return None
        best = None
        best_overlap = 0
        for col in cols:
            assoc = set(col.get('associated_event_tickers') or [])
            overlap = len([e for e in event_tickers if e in assoc])
            size_min = col.get('size_min') or 1
            size_max = col.get('size_max') or 99
            if overlap >= self.min_legs and size_min <= overlap <= size_max:
                if overlap > best_overlap:
                    best_overlap = overlap
                    best = col
        return best

    def build_selected(self, coins: List[Dict]) -> List[Dict]:
        selected = []
        for c in coins[:self.max_legs]:
            selected.append({
                'event_ticker': c['event_ticker'],
                'market_ticker': c['ticker'],
            })
        return selected

    def run_round(self) -> Dict:
        """
        Ejecuta una ronda completa:
        1. Toma los contratos abiertos de la misma ventana
        2. Crea (o reutiliza) el mercado combo ALL-UP
        3. Crea el mercado combo ALL-DOWN (si la collection lo permite)
        4. Lanza RFQ de ambos
        5. Acepta la mejor quote disponible
        6. Registra y espera liquidación
        """
        coins = self.get_open_coins()
        if len(coins) < self.min_legs:
            return {
                'ok': False,
                'msg': f'Solo {len(coins)} contratos abiertos (mínimo {self.min_legs})'
            }

        # Agrupar por close_time aproximado (misma ronda de 15m)
        groups: Dict[str, List[Dict]] = {}
        for c in coins:
            key = str(int(c['close'] // 60))  # minuto de cierre
            groups.setdefault(key, []).append(c)
        best_group = max(groups.values(), key=len)
        if len(best_group) < self.min_legs:
            return {
                'ok': False,
                'msg': f'La ronda más completa solo tiene {len(best_group)} legs'
            }

        event_tickers = list({c['event_ticker'] for c in best_group})
        selected = self.build_selected(best_group)
        round_id = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
        cost_str = f'{self.target_cost:.4f}'

        result = {
            'ok': True,
            'round_id': round_id,
            'legs': len(selected),
            'symbols': [c['symbol'] for c in best_group[:self.max_legs]],
            'up': None,
            'down': None,
            'simulation': self.simulation,
        }

        # ---------- SIMULATION ----------
        if self.simulation or not self.client:
            for side_name in ('UP', 'DOWN'):
                row = {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'round_id': round_id,
                    'mode': 'SIM',
                    'side': side_name,
                    'market_ticker': f'SIM-{side_name}-{uuid.uuid4().hex[:8]}',
                    'legs': len(selected),
                    'cost_usd': self.target_cost,
                    'rfq_id': '',
                    'quote_id': '',
                    'accepted_side': 'yes',
                    'status': 'simulated',
                    'pnl_usd': '',
                    'notes': ','.join(result['symbols']),
                }
                self._save_row(row)
                result[side_name.lower()] = row
            self.current_round = result
            return result

        # ---------- REAL ----------
        collection = self.find_collection(event_tickers)
        if not collection:
            return {
                'ok': False,
                'msg': 'No se encontró Multivariate Collection abierta que cubra estas legs'
            }
        collection_ticker = collection['collection_ticker']

        # 1) Crear mercado combo UP (todas las legs en el sentido YES de la collection)
        try:
            up_resp = self.client.create_combo_market(collection_ticker, selected)
            up_ticker = up_resp['market_ticker']
        except Exception as e:
            return {'ok': False, 'msg': f'Error creando combo UP: {e}'}

        # 2) Intentar crear mercado combo DOWN
        #    Nota oficial: si la collection es is_all_yes=true, el segundo create
        #    devolverá el mismo market_ticker. En ese caso no podemos tener DOWN real.
        down_ticker = None
        try:
            down_resp = self.client.create_combo_market(collection_ticker, selected)
            down_ticker = down_resp['market_ticker']
            if down_ticker == up_ticker:
                # Collection no distingue lados → no hay DOWN real
                down_ticker = None
        except Exception:
            down_ticker = None

        # 3) RFQ UP
        up_rfq = None
        try:
            up_rfq = self.client.create_rfq(up_ticker, cost_str)
        except Exception as e:
            return {'ok': False, 'msg': f'Error RFQ UP: {e}'}

        # 4) RFQ DOWN (solo si existe mercado distinto)
        down_rfq = None
        if down_ticker:
            try:
                down_rfq = self.client.create_rfq(down_ticker, cost_str)
            except Exception as e:
                # Cancelamos UP para no dejar RFQs abiertas
                self.client.delete_rfq(up_rfq)
                return {'ok': False, 'msg': f'Error RFQ DOWN: {e}'}

        # 5) Esperar quotes y aceptar (polling REST porque el WS de communications
        #    requiere suscripción adicional; usamos el endpoint oficial de quotes)
        time.sleep(3.0)  # dar tiempo a los makers
        up_quote = self._best_quote(up_rfq, 'yes')
        down_quote = self._best_quote(down_rfq, 'yes') if down_rfq else None

        up_accepted = False
        down_accepted = False

        if up_quote:
            try:
                self.client.accept_quote(up_rfq, up_quote['id'], 'yes')
                up_accepted = True
            except Exception:
                pass

        if down_quote and down_rfq:
            try:
                self.client.accept_quote(down_rfq, down_quote['id'], 'yes')
                down_accepted = True
            except Exception:
                pass

        # Registrar
        for side_name, ticker, rfq, quote, accepted in [
            ('UP', up_ticker, up_rfq, up_quote, up_accepted),
            ('DOWN', down_ticker, down_rfq, down_quote, down_accepted),
        ]:
            if not ticker:
                continue
            row = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'round_id': round_id,
                'mode': 'REAL',
                'side': side_name,
                'market_ticker': ticker,
                'legs': len(selected),
                'cost_usd': self.target_cost,
                'rfq_id': rfq or '',
                'quote_id': (quote or {}).get('id', ''),
                'accepted_side': 'yes',
                'status': 'accepted' if accepted else 'no_quote_or_reject',
                'pnl_usd': '',
                'notes': ','.join(result['symbols']),
            }
            self._save_row(row)
            result[side_name.lower()] = row

        self.current_round = result
        # El maker tiene ~3 s (HVM) para confirmar. La liquidación ocurre al close_time.
        return result

    def _best_quote(self, rfq_id: Optional[str], side: str) -> Optional[Dict]:
        if not rfq_id or not self.client:
            return None
        try:
            quotes = self.client.get_quotes(rfq_id)
        except Exception:
            return None
        key = 'yes_bid' if side == 'yes' else 'no_bid'
        valid = []
        for q in quotes:
            try:
                price = float(q.get(key) or 0)
                if price > 0:
                    valid.append((price, q))
            except (TypeError, ValueError):
                continue
        if not valid:
            return None
        # Mejor = precio más bajo (compramos barato)
        valid.sort(key=lambda x: x[0])
        return valid[0][1]

    def check_settlements(self) -> List[Dict]:
        """Revisa posiciones y actualiza PnL de las filas pendientes."""
        if not self.client or self.simulation:
            return []
        try:
            positions = self.client.get_positions()
            fills = self.client.get_fills(limit=30)
        except Exception:
            return []
        updated = []
        # Lógica simple: si el market_ticker ya no tiene posición abierta y hay fill,
        # marcamos como settled (el usuario puede refinar con settlement_value).
        open_tickers = {p.get('ticker') for p in positions if num(p.get('position_fp') or p.get('position') or 0)}
        for row in self.history:
            if row.get('status') not in ('accepted', 'pending_settlement'):
                continue
            t = row.get('market_ticker')
            if t and t not in open_tickers and row.get('mode') == 'REAL':
                row['status'] = 'settled'
                # PnL aproximado desde fills (mejorable)
                updated.append(row)
        return updated


# ---------------------------------------------------------------------------
# Interfaz Streamlit renovada (colores vivos + profesional)
# ---------------------------------------------------------------------------

def run_app():
    import streamlit as st

    st.set_page_config(
        page_title="TITAN · Combos Kalshi 15M",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Estilos vivos y limpios
    st.markdown("""
    <style>
    .stApp { background: linear-gradient(165deg, #0a1628 0%, #0d2137 40%, #0f172a 100%); }
    h1, h2, h3 { color: #e2e8f0 !important; letter-spacing: -0.02em; }
    .metric-card {
        background: linear-gradient(145deg, #1e293b, #0f172a);
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.35);
    }
    .up-badge { color: #4ade80; font-weight: 700; }
    .down-badge { color: #f87171; font-weight: 700; }
    .status-ok { color: #34d399; }
    .status-warn { color: #fbbf24; }
    .status-err { color: #f87171; }
    div[data-testid="stMetricValue"] { font-size: 1.6rem; }
    .stButton > button {
        background: linear-gradient(90deg, #3b82f6, #8b5cf6);
        color: white; border: none; border-radius: 10px;
        font-weight: 600; padding: 0.55rem 1.4rem;
    }
    .stButton > button:hover {
        background: linear-gradient(90deg, #2563eb, #7c3aed);
    }
    </style>
    """, unsafe_allow_html=True)

    # ---------- Estado ----------
    if 'feed' not in st.session_state:
        st.session_state.feed = Feed(start=True)
    if 'auth' not in st.session_state:
        st.session_state.auth = KalshiAuth()
    if 'client' not in st.session_state:
        st.session_state.client = (
            KalshiTradeClient(st.session_state.auth)
            if st.session_state.auth.available() else None
        )
    if 'engine' not in st.session_state:
        sim = os.getenv('SIMULATION', '1') == '1'
        st.session_state.engine = ComboEngine(
            st.session_state.feed,
            st.session_state.client,
            simulation=sim
        )
    if 'last_result' not in st.session_state:
        st.session_state.last_result = None

    feed = st.session_state.feed
    engine = st.session_state.engine
    client = st.session_state.client

    # ---------- Sidebar ----------
    with st.sidebar:
        st.title("⚡ TITAN Combos")
        st.caption("Kalshi 15M · Multivariate + RFQ")

        mode = st.radio(
            "Modo",
            ["Simulación", "Real"],
            index=0 if engine.simulation else 1,
            help="Simulación no envía RFQs ni crea mercados."
        )
        engine.simulation = (mode == "Simulación")

        engine.target_cost = st.number_input(
            "Importe por combo (USD)",
            min_value=0.50, max_value=50.0,
            value=float(engine.target_cost), step=0.50
        )
        engine.min_legs = st.slider("Mínimo de legs", 4, 12, engine.min_legs)
        engine.max_legs = st.slider("Máximo de legs", 6, 16, engine.max_legs)

        st.divider()
        auth_ok = st.session_state.auth.available()
        st.markdown(
            f"**API Key:** "
            f"{'<span class=\"status-ok\">conectada</span>' if auth_ok else '<span class=\"status-err\">no configurada</span>'}",
            unsafe_allow_html=True
        )
        if not auth_ok:
            st.info("Configura KALSHI_API_KEY_ID y KALSHI_PRIVATE_KEY (o PATH) para modo Real.")

        if st.button("🔄 Forzar refresh de mercados"):
            feed.request_refresh()
            st.rerun()

    # ---------- Header ----------
    st.markdown("# TITAN · Combos Kalshi 15M")
    snap = feed.read()
    status = snap.get('status', '')
    coins = snap.get('coins') or []
    st.caption(status)

    # ---------- Métricas en vivo ----------
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Contratos abiertos", len(coins))
    with c2:
        st.metric("Símbolos", len({c['symbol'] for c in coins}))
    with c3:
        st.metric("Historial de combos", len(engine.history))
    with c4:
        bal = "—"
        if client and not engine.simulation:
            try:
                b = client.get_balance()
                bal = f"${float(b.get('balance', 0) or 0) / 100:.2f}"
            except Exception:
                pass
        st.metric("Balance", bal)

    st.divider()

    # ---------- Tabla de mercados en vivo ----------
    st.subheader("Mercados 15M en vivo")
    if coins:
        rows = []
        for c in sorted(coins, key=lambda x: x.get('close', 0)):
            remaining = max(0, c['close'] - time.time())
            rows.append({
                'Símbolo': c['symbol'],
                'Ticker': c['ticker'][-18:],
                'Target': f"${c['target']:,.2f}" if c.get('target') else '—',
                'UP Ask': f"{c['up']:.1f}¢",
                'DOWN Ask': f"{c['down']:.1f}¢",
                'Mid': f"{c['mid']:.1f}",
                'Restante': f"{int(remaining // 60)}m {int(remaining % 60)}s",
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay contratos 15M abiertos en este momento.")

    st.divider()

    # ---------- Ejecutar ronda de combos ----------
    st.subheader("Ejecutar ronda de combos (UP + DOWN)")
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.markdown(
            "Se creará **un combo ALL-UP** y **un combo ALL-DOWN** de la misma ronda, "
            "se lanzarán RFQs y se aceptará la mejor quote disponible. "
            "Las posiciones se mantienen hasta el vencimiento."
        )
    with col_b:
        run_btn = st.button("▶ Ejecutar ronda ahora", use_container_width=True)

    if run_btn:
        with st.spinner("Creando combos y solicitando quotes…"):
            res = engine.run_round()
        st.session_state.last_result = res
        if res.get('ok'):
            st.success(
                f"Ronda {res['round_id']} · {res['legs']} legs · "
                f"Modo {'SIM' if res['simulation'] else 'REAL'}"
            )
            if res.get('up'):
                st.markdown(f"**UP** → `{res['up'].get('market_ticker')}` · status: `{res['up'].get('status')}`")
            if res.get('down'):
                st.markdown(f"**DOWN** → `{res['down'].get('market_ticker')}` · status: `{res['down'].get('status')}`")
            else:
                st.warning(
                    "No se pudo crear un mercado DOWN distinto. "
                    "La collection actual probablemente es is_all_yes. "
                    "El bot no sustituye por órdenes individuales."
                )
        else:
            st.error(res.get('msg', 'Error desconocido'))

    # ---------- Último resultado ----------
    if st.session_state.last_result:
        with st.expander("Detalle de la última ronda", expanded=False):
            st.json(st.session_state.last_result)

    st.divider()

    # ---------- Historial ----------
    st.subheader("Historial de combos")
    if engine.history:
        # Mostrar últimas 30
        recent = list(reversed(engine.history[-30:]))
        st.dataframe(recent, use_container_width=True, hide_index=True)
        if st.button("Comprobar liquidaciones"):
            updated = engine.check_settlements()
            if updated:
                st.success(f"{len(updated)} posiciones marcadas como settled")
            else:
                st.info("No hay cambios de liquidación detectados")
    else:
        st.info("Aún no hay combos registrados.")

    # Auto-refresh suave
    time.sleep(0.3)
    st.rerun()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    run_app()

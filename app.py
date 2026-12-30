#!/usr/bin/env python3
"""
Kalshi Real Combo Bot (Multivariate + RFQ)
=========================================
Un combo ALL-UP y un combo ALL-DOWN por ronda de 15 min de cripto.
Hold hasta vencimiento. Sin fallback a órdenes individuales.
Sin SL/TP. Sin ventas anticipadas.

Requiere:
  - KALSHI_API_KEY_ID
  - KALSHI_PRIVATE_KEY_PEM  (o ruta al archivo .pem)
  - Opcional: KALSHI_DEMO=1 para demo environment
"""

from __future__ import annotations

import os
import sys
import time
import json
import uuid
import logging
import asyncio
import signal
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, ed25519
import websockets

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

class Config:
    # Credenciales
    API_KEY_ID: str = os.getenv("KALSHI_API_KEY_ID", "")
    PRIVATE_KEY_PEM: str = os.getenv("KALSHI_PRIVATE_KEY_PEM", "")
    PRIVATE_KEY_PATH: str = os.getenv("KALSHI_PRIVATE_KEY_PATH", "")

    # Entorno
    DEMO: bool = os.getenv("KALSHI_DEMO", "0") == "1"
    BASE_URL: str = (
        "https://demo-api.kalshi.co/trade-api/v2"
        if DEMO
        else "https://external-api.kalshi.com/trade-api/v2"
    )
    READ_URL: str = (
        "https://demo-api.kalshi.co/trade-api/v2"
        if DEMO
        else "https://external-api-read.kalshi.com/trade-api/v2"
    )
    WS_URL: str = (
        "wss://demo-api.kalshi.co/trade-api/ws/v2"
        if DEMO
        else "wss://api.elections.kalshi.com/trade-api/ws/v2"
    )

    # Trading
    TARGET_COST_USD: float = float(os.getenv("TARGET_COST_USD", "2.00"))   # costo objetivo por combo
    MIN_LEGS: int = int(os.getenv("MIN_LEGS", "6"))
    MAX_LEGS: int = int(os.getenv("MAX_LEGS", "16"))
    CRYPTO_SERIES: List[str] = [
        s.strip().upper()
        for s in os.getenv(
            "CRYPTO_SERIES",
            "BTC,ETH,SOL,BNB,DOGE,XRP,NEAR,HYPE"
        ).split(",")
        if s.strip()
    ]

    # Comportamiento
    SIMULATION: bool = os.getenv("SIMULATION", "1") == "1"
    POLL_INTERVAL_SEC: float = float(os.getenv("POLL_INTERVAL_SEC", "8.0"))
    RFQ_WAIT_SEC: float = float(os.getenv("RFQ_WAIT_SEC", "25.0"))   # tiempo máximo esperando quote
    ACCEPT_SIDE_UP: str = "yes"     # lado que queremos comprar en el combo UP
    ACCEPT_SIDE_DOWN: str = "yes"   # en el combo DOWN también compramos el YES del mercado combo
                                    # (porque el mercado combo ya está construido con legs NO)

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "kalshi_combo_bot.log")


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(Config.LOG_FILE, encoding="utf-8"),
    ],
)
log = logging.getLogger("KalshiCombo")


# ---------------------------------------------------------------------------
# Autenticación RSA / Ed25519
# ---------------------------------------------------------------------------

class KalshiAuth:
    def __init__(self, api_key_id: str, private_key_pem: str):
        self.api_key_id = api_key_id
        self.private_key = serialization.load_pem_private_key(
            private_key_pem.encode() if isinstance(private_key_pem, str) else private_key_pem,
            password=None,
        )

    def sign(self, timestamp: str, method: str, path: str) -> str:
        # path sin query string
        path_clean = path.split("?")[0]
        message = f"{timestamp}{method.upper()}{path_clean}".encode()
        if isinstance(self.private_key, ed25519.Ed25519PrivateKey):
            signature = self.private_key.sign(message)
        else:
            signature = self.private_key.sign(
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.DIGEST_LENGTH,
                ),
                hashes.SHA256(),
            )
        import base64
        return base64.b64encode(signature).decode()

    def headers(self, method: str, path: str) -> Dict[str, str]:
        ts = str(int(time.time() * 1000))
        return {
            "KALSHI-ACCESS-KEY": self.api_key_id,
            "KALSHI-ACCESS-TIMESTAMP": ts,
            "KALSHI-ACCESS-SIGNATURE": self.sign(ts, method, path),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }


# ---------------------------------------------------------------------------
# Cliente REST
# ---------------------------------------------------------------------------

class KalshiClient:
    def __init__(self, auth: KalshiAuth):
        self.auth = auth
        self.session = requests.Session()

    def _request(
        self,
        method: str,
        path: str,
        base: str = None,
        json_body: Any = None,
        params: Dict = None,
        timeout: float = 15.0,
    ) -> Dict:
        base = base or Config.BASE_URL
        url = f"{base}{path}"
        headers = self.auth.headers(method, path)
        resp = self.session.request(
            method,
            url,
            headers=headers,
            json=json_body,
            params=params,
            timeout=timeout,
        )
        if resp.status_code >= 400:
            try:
                err = resp.json()
            except Exception:
                err = {"raw": resp.text}
            log.error("HTTP %s %s → %s | %s", method, path, resp.status_code, err)
            resp.raise_for_status()
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # ---- Markets & Events ----
    def get_markets(self, **params) -> List[Dict]:
        data = self._request("GET", "/markets", base=Config.READ_URL, params=params)
        return data.get("markets", [])

    def get_events(self, **params) -> List[Dict]:
        data = self._request("GET", "/events", base=Config.READ_URL, params=params)
        return data.get("events", [])

    # ---- Multivariate ----
    def get_multivariate_collections(self, status: str = "open", **params) -> List[Dict]:
        params = {"status": status, **params}
        data = self._request(
            "GET",
            "/multivariate_event_collections",
            base=Config.READ_URL,
            params=params,
        )
        return data.get("multivariate_contracts", [])

    def create_combo_market(
        self,
        collection_ticker: str,
        selected_markets: List[Dict[str, str]],
        with_payload: bool = True,
    ) -> Dict:
        """
        selected_markets: [{"event_ticker": "...", "market_ticker": "..."}, ...]
        Devuelve event_ticker + market_ticker del combo creado (o existente).
        """
        body = {
            "selected_markets": selected_markets,
            "with_market_payload": with_payload,
        }
        return self._request(
            "POST",
            f"/multivariate_event_collections/{collection_ticker}",
            json_body=body,
        )

    # ---- RFQ ----
    def create_rfq(
        self,
        market_ticker: str,
        target_cost_dollars: str,
        rest_remainder: bool = False,
        obscure: bool = True,
    ) -> str:
        body = {
            "market_ticker": market_ticker,
            "rest_remainder": rest_remainder,
            "target_cost_dollars": target_cost_dollars,
            "obscure_creator_id": obscure,
        }
        data = self._request("POST", "/communications/rfqs", json_body=body)
        return data["id"]

    def get_rfq(self, rfq_id: str) -> Dict:
        return self._request("GET", f"/communications/rfqs/{rfq_id}", base=Config.READ_URL)

    def get_quotes(self, rfq_id: str) -> List[Dict]:
        data = self._request(
            "GET",
            "/communications/quotes",
            base=Config.READ_URL,
            params={"rfq_id": rfq_id},
        )
        return data.get("quotes", [])

    def accept_quote(self, rfq_id: str, quote_id: str, accepted_side: str) -> Dict:
        body = {"accepted_side": accepted_side}
        return self._request(
            "PUT",
            f"/communications/rfqs/{rfq_id}/quotes/{quote_id}/accept",
            json_body=body,
        )

    def delete_rfq(self, rfq_id: str) -> None:
        self._request("DELETE", f"/communications/rfqs/{rfq_id}")

    # ---- Portfolio ----
    def get_positions(self, **params) -> List[Dict]:
        data = self._request("GET", "/portfolio/positions", base=Config.READ_URL, params=params)
        return data.get("market_positions", [])

    def get_fills(self, **params) -> List[Dict]:
        data = self._request("GET", "/portfolio/fills", base=Config.READ_URL, params=params)
        return data.get("fills", [])

    def get_balance(self) -> Dict:
        return self._request("GET", "/portfolio/balance", base=Config.READ_URL)


# ---------------------------------------------------------------------------
# WebSocket Communications (quotes)
# ---------------------------------------------------------------------------

class CommunicationsWS:
    def __init__(self, auth: KalshiAuth):
        self.auth = auth
        self.ws = None
        self._quotes: Dict[str, List[Dict]] = {}   # rfq_id -> list of quotes
        self._lock = asyncio.Lock()

    async def connect(self):
        # Kalshi WS usa el mismo esquema de firma en el handshake
        ts = str(int(time.time() * 1000))
        path = "/trade-api/ws/v2"
        headers = {
            "KALSHI-ACCESS-KEY": self.auth.api_key_id,
            "KALSHI-ACCESS-TIMESTAMP": ts,
            "KALSHI-ACCESS-SIGNATURE": self.auth.sign(ts, "GET", path),
        }
        self.ws = await websockets.connect(
            Config.WS_URL,
            additional_headers=headers,
            ping_interval=20,
            ping_timeout=20,
        )
        # Suscribirse al canal communications (solo nuestras RFQs)
        sub = {
            "id": 1,
            "cmd": "subscribe",
            "params": {
                "channels": ["communications"],
                "user_filter": "self",
            },
        }
        await self.ws.send(json.dumps(sub))
        log.info("WebSocket communications conectado y suscrito")

    async def listen(self):
        if not self.ws:
            return
        async for raw in self.ws:
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            typ = msg.get("type") or msg.get("msg", {}).get("type")
            payload = msg.get("msg") or msg

            if typ == "quote_created":
                rfq_id = payload.get("rfq_id")
                quote = payload
                async with self._lock:
                    self._quotes.setdefault(rfq_id, []).append(quote)
                log.info(
                    "Quote recibida | rfq=%s | yes_bid=%s | no_bid=%s | id=%s",
                    rfq_id,
                    quote.get("yes_bid"),
                    quote.get("no_bid"),
                    quote.get("id"),
                )
            elif typ in ("quote_accepted", "quote_executed"):
                log.info("RFQ evento %s → %s", typ, payload.get("id") or payload.get("quote_id"))

    async def get_best_quote(self, rfq_id: str, side: str = "yes") -> Optional[Dict]:
        async with self._lock:
            quotes = self._quotes.get(rfq_id, [])
        if not quotes:
            return None
        # Elegimos la mejor (más baja) bid del lado que queremos comprar
        key = "yes_bid" if side == "yes" else "no_bid"
        valid = [q for q in quotes if float(q.get(key, "1")) > 0]
        if not valid:
            return None
        return min(valid, key=lambda q: float(q.get(key, "1")))

    async def close(self):
        if self.ws:
            await self.ws.close()


# ---------------------------------------------------------------------------
# Lógica de negocio
# ---------------------------------------------------------------------------

@dataclass
class RoundState:
    round_id: str
    up_market_ticker: Optional[str] = None
    down_market_ticker: Optional[str] = None
    up_rfq_id: Optional[str] = None
    down_rfq_id: Optional[str] = None
    up_accepted: bool = False
    down_accepted: bool = False
    up_fill: Optional[Dict] = None
    down_fill: Optional[Dict] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ComboBot:
    def __init__(self):
        if not Config.API_KEY_ID:
            raise RuntimeError("Falta KALSHI_API_KEY_ID")
        pem = Config.PRIVATE_KEY_PEM
        if not pem and Config.PRIVATE_KEY_PATH:
            pem = Path(Config.PRIVATE_KEY_PATH).read_text()
        if not pem:
            raise RuntimeError("Falta KALSHI_PRIVATE_KEY_PEM o KALSHI_PRIVATE_KEY_PATH")

        self.auth = KalshiAuth(Config.API_KEY_ID, pem)
        self.client = KalshiClient(self.auth)
        self.ws = CommunicationsWS(self.auth)
        self.current: Optional[RoundState] = None
        self.running = True
        self._ws_task: Optional[asyncio.Task] = None

    # ------------------------------------------------------------------
    # Descubrimiento de mercados 15m de cripto
    # ------------------------------------------------------------------
    def find_open_15m_crypto(self) -> List[Dict]:
        """Devuelve lista de markets abiertos de 15 min de las series configuradas."""
        markets = []
        # Buscamos mercados abiertos recientes (status = open)
        raw = self.client.get_markets(status="open", limit=200)
        for m in raw:
            title = (m.get("title") or "").upper()
            ticker = m.get("ticker", "")
            event = m.get("event_ticker", "")
            # Heurística: contiene "15" y alguna de las series
            if "15" not in title and "15 MIN" not in title and "15M" not in title:
                continue
            for series in Config.CRYPTO_SERIES:
                if series in title or series in ticker or series in event:
                    markets.append(m)
                    break
        # Ordenamos por close_time ascendente
        markets.sort(key=lambda x: x.get("close_time") or "")
        log.info("Encontrados %d mercados 15m cripto abiertos", len(markets))
        return markets

    def find_suitable_collection(self, event_tickers: List[str]) -> Optional[Dict]:
        """Busca una collection abierta que permita combinar estos eventos."""
        collections = self.client.get_multivariate_collections(status="open", limit=100)
        for col in collections:
            assoc = set(col.get("associated_event_tickers") or [])
            if not assoc:
                continue
            # ¿cubre al menos MIN_LEGS de nuestros eventos?
            overlap = [e for e in event_tickers if e in assoc]
            if len(overlap) >= Config.MIN_LEGS:
                log.info(
                    "Collection candidata: %s | overlap=%d | size_min=%s size_max=%s",
                    col.get("collection_ticker"),
                    len(overlap),
                    col.get("size_min"),
                    col.get("size_max"),
                )
                return col
        return None

    # ------------------------------------------------------------------
    # Creación de los dos combos
    # ------------------------------------------------------------------
    def build_selected_markets(
        self, markets: List[Dict], side: str
    ) -> List[Dict[str, str]]:
        """
        side = "yes" → all UP
        side = "no"  → all DOWN
        Nota: en muchos collections el side se determina por el market_ticker
        (algunos markets son solo YES). Aquí usamos el market_ticker tal cual
        y dejamos que la collection valide.
        """
        selected = []
        for m in markets[: Config.MAX_LEGS]:
            selected.append(
                {
                    "event_ticker": m["event_ticker"],
                    "market_ticker": m["ticker"],
                }
            )
        return selected

    def create_round_combos(self, markets: List[Dict]) -> Optional[RoundState]:
        if len(markets) < Config.MIN_LEGS:
            log.warning("Solo %d legs disponibles (mínimo %d)", len(markets), Config.MIN_LEGS)
            return None

        event_tickers = list({m["event_ticker"] for m in markets})
        collection = self.find_suitable_collection(event_tickers)
        if not collection:
            log.warning("No se encontró Multivariate Collection adecuada")
            return None

        collection_ticker = collection["collection_ticker"]
        selected = self.build_selected_markets(markets, "yes")

        # --- Combo UP (todas YES) ---
        log.info("Creando combo ALL-UP con %d legs…", len(selected))
        if Config.SIMULATION:
            up_ticker = f"SIM-UP-{uuid.uuid4().hex[:8]}"
            down_ticker = f"SIM-DOWN-{uuid.uuid4().hex[:8]}"
            log.info("[SIM] up_ticker=%s  down_ticker=%s", up_ticker, down_ticker)
        else:
            try:
                up_resp = self.client.create_combo_market(collection_ticker, selected)
                up_ticker = up_resp["market_ticker"]
                log.info("Combo UP creado → %s", up_ticker)
            except Exception as e:
                log.error("Error creando combo UP: %s", e)
                return None

            # Para DOWN necesitamos las mismas legs pero lado NO.
            # Algunas collections son is_all_yes=true y no permiten NO.
            # Intentamos de nuevo; si falla, abortamos la ronda (sin fallback).
            try:
                # Reutilizamos la misma selección; el motor de Kalshi interpreta
                # el side según la collection. Si la collection solo permite YES,
                # este segundo create fallará y saldremos.
                down_resp = self.client.create_combo_market(collection_ticker, selected)
                down_ticker = down_resp["market_ticker"]
                # Si devolvió el mismo ticker, la collection no distingue sides → no sirve
                if down_ticker == up_ticker:
                    log.error(
                        "La collection solo produce un mercado (is_all_yes?). "
                        "No se puede crear el combo DOWN. Abortando ronda."
                    )
                    return None
                log.info("Combo DOWN creado → %s", down_ticker)
            except Exception as e:
                log.error("Error creando combo DOWN: %s", e)
                return None

        state = RoundState(
            round_id=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M"),
            up_market_ticker=up_ticker,
            down_market_ticker=down_ticker,
        )
        return state

    # ------------------------------------------------------------------
    # RFQ + Accept
    # ------------------------------------------------------------------
    async def place_rfqs_

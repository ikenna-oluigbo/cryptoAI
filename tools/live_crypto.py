"""
Live crypto market-data tools for the CrewAI agents, built on ccxt.

Only public market-data endpoints are used: no API keys, no trading.

Tools:
    ticker_tool         price, bid/ask, 24h range, change and volume per exchange
    order_book_tool     top of the order book and buy/sell depth per exchange
    trades_tool         summary of the most recent trades per exchange
    price_history_tool  hourly candles (48h): momentum, volume trend, volatility

Tickers can be given as a bare base ("BTC") or as a ccxt unified symbol
("BTC/USDT"). A bare base is matched against USDT, USD and USDC pairs.

Every tool returns a compact text summary. When data is missing, the text
says so explicitly, so the agents do not have to guess.
"""

import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import ccxt
from crewai.tools import tool

# --------------------------------------------------------------------------
# CONFIG
# --------------------------------------------------------------------------

EXCHANGE_IDS = [
    "binance",
    "coinbase",
    "bitget",
    "bybit",
    "okx",
    "kucoin",
    "mexc",
    "gate",
]

GUESS_QUOTES = ["USDT", "USD", "USDC"]  # tried in this order for a bare base

REQUEST_TIMEOUT_MS = 10000
MARKETS_TTL_S = 3600           # reload each exchange's market list hourly

ORDER_BOOK_DEPTH = 20          # levels fetched (20 is accepted by all listed exchanges)
ORDER_BOOK_SHOWN = 5           # levels printed per side
TRADES_FETCHED = 50
TRADES_SHOWN = 5
HISTORY_TIMEFRAME = "1h"
HISTORY_CANDLES = 48

MAX_ERROR_CHARS = 200


# --------------------------------------------------------------------------
# EXCHANGE CACHE
# Exchanges are created once and their market lists are cached, instead of
# being rebuilt and reloaded on every tool call.
# --------------------------------------------------------------------------

_exchanges = {}
_markets_loaded_at = {}
_locks = {eid: threading.Lock() for eid in EXCHANGE_IDS}


def _get_exchange(exchange_id):
    """Return a ready exchange with markets loaded. Call while holding its lock."""
    exchange = _exchanges.get(exchange_id)
    if exchange is None:
        exchange = getattr(ccxt, exchange_id)({
            "enableRateLimit": True,     # ccxt throttles requests per exchange
            "timeout": REQUEST_TIMEOUT_MS,
        })
        _exchanges[exchange_id] = exchange

    loaded_at = _markets_loaded_at.get(exchange_id)
    if loaded_at is None or time.time() - loaded_at > MARKETS_TTL_S:
        exchange.load_markets(reload=loaded_at is not None)
        _markets_loaded_at[exchange_id] = time.time()
    return exchange


# --------------------------------------------------------------------------
# HELPERS
# --------------------------------------------------------------------------

def _normalize(crypto):
    return (crypto or "").strip().lstrip("$").upper().replace("-", "/")


def _resolve_symbol(exchange, requested):
    """Match the request against the exchange's markets ("BTC" -> "BTC/USDT")."""
    if requested in exchange.markets:
        return requested
    if "/" not in requested:
        for quote in GUESS_QUOTES:
            candidate = f"{requested}/{quote}"
            if candidate in exchange.markets:
                return candidate
    return None


def _short_error(exc):
    text = f"{type(exc).__name__}: {exc}"
    return text if len(text) <= MAX_ERROR_CHARS else text[:MAX_ERROR_CHARS] + "..."


def _num(value):
    try:
        if value is None:
            return None
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def _fmt(value):
    """Readable number: thousands separators for large values, full precision for tiny ones."""
    value = _num(value)
    if value is None:
        return "n/a"
    if value == 0:
        return "0"
    if abs(value) >= 1:
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    return f"{value:.10f}".rstrip("0").rstrip(".")


def _fmt_pct(value):
    value = _num(value)
    return "n/a" if value is None else f"{value:+.2f}%"


def _pct_change(old, new):
    old, new = _num(old), _num(new)
    if old in (None, 0) or new is None:
        return None
    return (new - old) / old * 100


def _scan(crypto, fetch_fn, title):
    """
    Run fetch_fn(exchange, symbol) -> list[str] on every exchange in parallel
    and assemble one text report, including where the coin was not listed and
    which exchanges failed.
    """
    requested = _normalize(crypto)
    if not requested:
        return "No ticker was given. Pass a symbol such as BTC or BTC/USDT."

    def worker(exchange_id):
        try:
            with _locks[exchange_id]:
                exchange = _get_exchange(exchange_id)
                symbol = _resolve_symbol(exchange, requested)
                if symbol is None:
                    return exchange_id, "not_listed", None
                return exchange_id, "ok", (symbol, fetch_fn(exchange, symbol))
        except Exception as exc:  # one exchange failing must not sink the others
            return exchange_id, "error", _short_error(exc)

    with ThreadPoolExecutor(max_workers=len(EXCHANGE_IDS)) as pool:
        outcomes = list(pool.map(worker, EXCHANGE_IDS))

    sections, not_listed, errors = [], [], []
    for exchange_id, status, payload in outcomes:
        if status == "ok":
            symbol, lines = payload
            sections.append(f"[{exchange_id} | {symbol}]\n" + "\n".join(f"  {l}" for l in lines))
        elif status == "not_listed":
            not_listed.append(exchange_id)
        else:
            errors.append(f"  {exchange_id}: {payload}")

    out = [f"{title} for {requested} ({len(sections)} of {len(EXCHANGE_IDS)} exchanges returned data)"]
    if sections:
        out.append("")
        out.append("\n\n".join(sections))
    else:
        out.append(
            f"NO DATA: {requested} returned no data on any exchange checked. "
            "Do not estimate or invent values; report that the data is unavailable."
        )
    if not_listed:
        out.append(f"\nNot listed on: {', '.join(not_listed)}")
    if errors:
        out.append("\nErrors:\n" + "\n".join(errors))

    print(f"[{title}] {requested}: {len(sections)} ok, {len(not_listed)} not listed, {len(errors)} errors")
    return "\n".join(out)


# --------------------------------------------------------------------------
# PER-EXCHANGE FETCHERS (each fetches only what its tool needs)
# --------------------------------------------------------------------------

def _fetch_ticker(exchange, symbol):
    t = exchange.fetch_ticker(symbol)
    base, quote = symbol.split("/")[0], symbol.split("/")[1].split(":")[0]

    bid, ask = _num(t.get("bid")), _num(t.get("ask"))
    spread = None
    if bid and ask:
        spread = (ask - bid) / ((ask + bid) / 2) * 100

    high, low = _num(t.get("high")), _num(t.get("low"))
    day_range = (high - low) / low * 100 if high is not None and low else None

    quote_volume = _num(t.get("quoteVolume"))
    if quote_volume is None and _num(t.get("baseVolume")) is not None and _num(t.get("last")) is not None:
        quote_volume = _num(t["baseVolume"]) * _num(t["last"])  # approximation

    return [
        f"Last price: {_fmt(t.get('last'))} {quote}",
        f"Bid / Ask: {_fmt(bid)} / {_fmt(ask)}"
        + (f" (spread {spread:.3f}%)" if spread is not None else ""),
        f"24h open / high / low: {_fmt(t.get('open'))} / {_fmt(high)} / {_fmt(low)}",
        f"24h change: {_fmt(t.get('change'))} {quote} ({_fmt_pct(t.get('percentage'))})",
        f"24h range (high vs low): "
        + (f"{day_range:.2f}%" if day_range is not None else "n/a"),
        f"24h VWAP: {_fmt(t.get('vwap'))}",
        f"24h volume: {_fmt(t.get('baseVolume'))} {base} (~{_fmt(quote_volume)} {quote})",
    ]


def _fetch_order_book(exchange, symbol):
    if not exchange.has.get("fetchOrderBook"):
        raise ccxt.NotSupported("order book not available")
    ob = exchange.fetch_order_book(symbol, limit=ORDER_BOOK_DEPTH)
    bids = ob.get("bids") or []
    asks = ob.get("asks") or []

    def levels(rows):
        return ", ".join(f"{_fmt(r[0])} x {_fmt(r[1])}" for r in rows[:ORDER_BOOK_SHOWN]) or "none"

    bid_depth = sum(_num(r[1]) or 0 for r in bids[:ORDER_BOOK_DEPTH])
    ask_depth = sum(_num(r[1]) or 0 for r in asks[:ORDER_BOOK_DEPTH])
    total = bid_depth + ask_depth
    imbalance = f"{bid_depth / total * 100:.1f}% bids / {ask_depth / total * 100:.1f}% asks" if total else "n/a"

    return [
        f"Top {ORDER_BOOK_SHOWN} bids (price x size): {levels(bids)}",
        f"Top {ORDER_BOOK_SHOWN} asks (price x size): {levels(asks)}",
        f"Depth in top {ORDER_BOOK_DEPTH} levels: bids {_fmt(bid_depth)}, asks {_fmt(ask_depth)} ({imbalance})",
    ]


def _fetch_trades(exchange, symbol):
    if not exchange.has.get("fetchTrades"):
        raise ccxt.NotSupported("recent trades not available")
    trades = exchange.fetch_trades(symbol, limit=TRADES_FETCHED) or []
    if not trades:
        return ["No recent trades returned."]
    trades = sorted(trades, key=lambda tr: tr.get("timestamp") or 0)[-TRADES_FETCHED:]

    buy_vol = sum(_num(tr.get("amount")) or 0 for tr in trades if tr.get("side") == "buy")
    sell_vol = sum(_num(tr.get("amount")) or 0 for tr in trades if tr.get("side") == "sell")
    total_amount = sum(_num(tr.get("amount")) or 0 for tr in trades)
    notional = sum((_num(tr.get("price")) or 0) * (_num(tr.get("amount")) or 0) for tr in trades)
    vwap = notional / total_amount if total_amount else None

    first_ts, last_ts = trades[0].get("timestamp"), trades[-1].get("timestamp")
    span = f"{(last_ts - first_ts) / 1000:.0f}s" if first_ts and last_ts else "n/a"

    lines = [
        f"{len(trades)} trades from {trades[0].get('datetime')} to {trades[-1].get('datetime')} (span {span})",
        f"Buy volume {_fmt(buy_vol)} vs sell volume {_fmt(sell_vol)}; trade VWAP {_fmt(vwap)}",
        f"Last {TRADES_SHOWN} trades (time, side, price, amount):",
    ]
    for tr in trades[-TRADES_SHOWN:]:
        lines.append(f"  {tr.get('datetime')}  {tr.get('side') or '?'}  {_fmt(tr.get('price'))}  {_fmt(tr.get('amount'))}")
    return lines


# --------------------------------------------------------------------------
# PRICE HISTORY (one exchange is enough: first one that has the pair)
# --------------------------------------------------------------------------

def _summarize_history(candles, quote):
    closes = [_num(c[4]) for c in candles]
    volumes = [_num(c[5]) or 0 for c in candles]
    if len(closes) < 2 or any(c is None for c in closes):
        return ["Not enough candle data."]
    last = closes[-1]

    def change(hours):
        return _fmt_pct(_pct_change(closes[-1 - hours], last)) if len(closes) > hours else "n/a"

    def sma(n):
        return sum(closes[-n:]) / n if len(closes) >= n else None

    returns = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes)) if closes[i - 1]]
    if len(returns) > 1:
        mean = sum(returns) / len(returns)
        hourly_vol = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)) * 100
    else:
        hourly_vol = None

    vol_last = sum(volumes[-24:])
    vol_prev = sum(volumes[-48:-24]) if len(volumes) >= 48 else None
    vol_trend = _fmt_pct(_pct_change(vol_prev, vol_last)) if vol_prev else "n/a"

    sma12, sma24 = sma(12), sma(24)
    if sma12 is not None and sma24 is not None:
        cross = "12h SMA above 24h SMA (short-term up)" if sma12 > sma24 else "12h SMA below 24h SMA (short-term down)"
    else:
        cross = "n/a"

    highs = [_num(c[2]) for c in candles if _num(c[2]) is not None]
    lows = [_num(c[3]) for c in candles if _num(c[3]) is not None]

    lines = [
        f"{len(candles)} hourly candles; last close {_fmt(last)} {quote} (latest candle may still be open)",
        f"Change: 1h {change(1)}, 4h {change(4)}, 12h {change(12)}, 24h {change(24)}, 47h {change(47)}",
        f"Range over period: high {_fmt(max(highs) if highs else None)}, low {_fmt(min(lows) if lows else None)}",
        f"SMA 12h {_fmt(sma12)}, SMA 24h {_fmt(sma24)}: {cross}",
        f"Hourly volatility (std dev of returns): "
        + (f"{hourly_vol:.2f}% (~{hourly_vol * math.sqrt(24):.2f}% per day)" if hourly_vol is not None else "n/a"),
        f"Volume last 24h {_fmt(vol_last)} vs previous 24h {_fmt(vol_prev)}: {vol_trend}",
        "Last 6 candles (open, high, low, close, volume):",
    ]
    for c in candles[-6:]:
        stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(c[0] / 1000))
        lines.append(f"  {stamp}  {_fmt(c[1])}  {_fmt(c[2])}  {_fmt(c[3])}  {_fmt(c[4])}  {_fmt(c[5])}")
    return lines


def _price_history(crypto):
    requested = _normalize(crypto)
    if not requested:
        return "No ticker was given. Pass a symbol such as BTC or BTC/USDT."

    tried = []
    for exchange_id in EXCHANGE_IDS:
        try:
            with _locks[exchange_id]:
                exchange = _get_exchange(exchange_id)
                symbol = _resolve_symbol(exchange, requested)
                if symbol is None:
                    tried.append(f"{exchange_id}: not listed")
                    continue
                if not exchange.has.get("fetchOHLCV"):
                    tried.append(f"{exchange_id}: no candle data")
                    continue
                candles = exchange.fetch_ohlcv(symbol, HISTORY_TIMEFRAME, limit=HISTORY_CANDLES)
        except Exception as exc:
            tried.append(f"{exchange_id}: {_short_error(exc)}")
            continue

        if not candles:
            tried.append(f"{exchange_id}: no candles returned")
            continue
        candles = sorted(candles, key=lambda c: c[0])[-HISTORY_CANDLES:]
        quote = symbol.split("/")[1].split(":")[0]
        print(f"[Price history] {requested}: {len(candles)} candles from {exchange_id}")
        return f"Price history for {requested} [{exchange_id} | {symbol}]\n" + "\n".join(
            f"  {l}" for l in _summarize_history(candles, quote)
        )

    return (
        f"NO DATA: no price history for {requested}. Do not estimate or invent values.\n"
        + "\n".join(f"  {t}" for t in tried)
    )


# --------------------------------------------------------------------------
# CREWAI TOOLS
# --------------------------------------------------------------------------

@tool("Live Crypto Ticker Information Tool")
def ticker_tool(crypto: str) -> str:
    """Live price data for a crypto from 8 major exchanges: last price, bid/ask and spread,
    24h open/high/low, 24h change and percentage, 24h range, VWAP and 24h trading volume.

    Args:
        crypto (str): Ticker of the crypto, e.g. BTC, ETH or BTC/USDT

    Returns:
        str: One section per exchange, plus where the coin is not listed and any errors
    """
    return _scan(crypto, _fetch_ticker, "Ticker data")


@tool("Live Crypto Order Book Tool")
def order_book_tool(crypto: str) -> str:
    """Current order book for a crypto on 8 major exchanges: the top 5 bids and asks
    (price x size) and the total bid vs ask size in the top 20 levels (buy/sell pressure).

    Args:
        crypto (str): Ticker of the crypto, e.g. BTC, ETH or BTC/USDT

    Returns:
        str: One section per exchange, plus where the coin is not listed and any errors
    """
    return _scan(crypto, _fetch_order_book, "Order book")


@tool("Live Crypto Trades Information Tool")
def trades_tool(crypto: str) -> str:
    """Summary of the most recent trades for a crypto on 8 major exchanges: time span covered,
    buy vs sell volume, trade VWAP and the last 5 trades. Covers seconds to minutes of
    activity only; use the price history tool for trends.

    Args:
        crypto (str): Ticker of the crypto, e.g. BTC, ETH or BTC/USDT

    Returns:
        str: One section per exchange, plus where the coin is not listed and any errors
    """
    return _scan(crypto, _fetch_trades, "Recent trades")


@tool("Crypto Price History Tool")
def price_history_tool(crypto: str) -> str:
    """Last 48 hourly candles for a crypto, summarized: price change over 1h/4h/12h/24h/47h,
    high/low, 12h vs 24h moving averages, hourly volatility and volume trend
    (last 24h vs previous 24h). Use this for momentum, trend and volatility.

    Args:
        crypto (str): Ticker of the crypto, e.g. BTC, ETH or BTC/USDT

    Returns:
        str: The summary and the last 6 candles, from the first exchange that lists the coin
    """
    return _price_history(crypto)


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:] or ["BTC"]:
        for fn in (_fetch_ticker, _fetch_order_book, _fetch_trades):
            print(_scan(arg, fn, fn.__name__.replace("_fetch_", "")), "\n")
        print(_price_history(arg), "\n")

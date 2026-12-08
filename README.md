<div align="center">

<img src="assets/banner.svg" alt="CryptoAI Crew: multi-agent crypto market analysis with CrewAI and ccxt" width="100%"/>

<br/>

![Python](https://img.shields.io/badge/Python-3.10%20to%203.13-3776AB?style=for-the-badge)
![CrewAI](https://img.shields.io/badge/CrewAI-multi--agent-FF5A50?style=for-the-badge)
![ccxt](https://img.shields.io/badge/ccxt-8%20exchanges-F7931A?style=for-the-badge)
![Groq](https://img.shields.io/badge/LLM-Groq%20%7C%20Ollama-8A2BE2?style=for-the-badge)

![No API keys for market data](https://img.shields.io/badge/market%20data-public%20endpoints%20only-2EE59D?style=flat-square)
![No trading](https://img.shields.io/badge/trading-never%20places%20orders-FF4D6D?style=flat-square)
![Parallel](https://img.shields.io/badge/exchanges-queried%20in%20parallel-3EE8FF?style=flat-square)
![Status](https://img.shields.io/badge/status-experimental-FFD23F?style=flat-square)

**Two AI agents read live market data from 8 crypto exchanges, write an analysis,<br/>and give a short-term 🟢 Buy / 🔴 Sell / 🟡 Hold signal, with a confidence level and the risks.**

[✨ Features](#-features) •
[🧠 How it works](#-how-it-works) •
[🚀 Quick start](#-quick-start) •
[🛠️ Tools](#%EF%B8%8F-the-tools) •
[⚙️ Configuration](#%EF%B8%8F-configuration) •
[🩺 Troubleshooting](#-troubleshooting) •
[⚠️ Disclaimer](#%EF%B8%8F-disclaimer)

</div>

---

## 📖 Table of contents

- [✨ Features](#-features)
- [🧠 How it works](#-how-it-works)
- [🔄 One run, step by step](#-one-run-step-by-step)
- [🛠️ The tools](#%EF%B8%8F-the-tools)
- [📊 The signals it calculates](#-the-signals-it-calculates)
- [⚡ Performance](#-performance)
- [🖥️ Example output](#%EF%B8%8F-example-output)
- [🚀 Quick start](#-quick-start)
- [⚙️ Configuration](#%EF%B8%8F-configuration)
- [📁 Project structure](#-project-structure)
- [🧩 Extending the crew](#-extending-the-crew)
- [🩺 Troubleshooting](#-troubleshooting)
- [🗺️ Ideas for the roadmap](#%EF%B8%8F-ideas-for-the-roadmap)
- [🤝 Contributing](#-contributing)
- [⚠️ Disclaimer](#%EF%B8%8F-disclaimer)

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🔍 Analyst agent
Pulls **live tickers, order books and 48 hours of hourly candles** and writes a structured report: price, 24h change, volume, volatility, trend, liquidity and differences between exchanges.

</td>
<td width="50%" valign="top">

### 💹 Trader agent
Reads the analyst's report, checks **recent order flow and momentum**, and returns a **Buy / Sell / Hold** signal with a **Low / Medium / High** confidence level, the justification and the risks.

</td>
</tr>
<tr>
<td valign="top">

### 🌐 8 exchanges at once
Binance · Coinbase · Bitget · Bybit · OKX · KuCoin · MEXC · Gate, all queried **in parallel** through [ccxt](https://github.com/ccxt/ccxt). Public endpoints only, so **no exchange API keys** are needed.

</td>
<td valign="top">

### 🛡️ Built against made-up numbers
Each tool returns a compact text report that says plainly when a coin is **not listed**, an exchange **failed**, or a figure is **n/a**. The agents are told to report gaps instead of estimating.

</td>
</tr>
<tr>
<td valign="top">

### 🔁 Swap the model easily
Runs on **Groq** (`gpt-oss-120b` by default) or on a **local Ollama** model. Switch with one line in `.env`.

</td>
<td valign="top">

### ⚡ Light on API calls
Exchange connections and market lists are **cached for an hour**, and each tool fetches only the data it needs.

</td>
</tr>
</table>

---

## 🧠 How it works

```mermaid
flowchart LR
    U(["👤 You<br/>type a ticker: BTC"]):::user --> M["🖥️ crypto_main.py"]:::main
    M --> C{{"🤝 CrewAI Crew<br/>sequential process"}}:::crew

    C --> A["🔍 Analyst Agent"]:::analyst
    A -- report --> T["💹 Trader Agent"]:::trader
    T --> S(["📈 Signal<br/>Buy / Sell / Hold<br/>+ confidence + risks"]):::signal

    A -.uses.-> T1["📋 Ticker tool"]:::tool
    A -.uses.-> T2["📚 Order book tool"]:::tool
    A -.uses.-> T3["🕯️ Price history tool"]:::tool
    T -.uses.-> T3
    T -.uses.-> T4["🔄 Trades tool"]:::tool

    T1 & T2 & T3 & T4 --> X[("🌐 ccxt<br/>8 exchanges")]:::ex

    classDef user fill:#FFD23F,stroke:#B8860B,color:#1a1040,stroke-width:2px
    classDef main fill:#7A5CFF,stroke:#4B2FD1,color:#fff,stroke-width:2px
    classDef crew fill:#FF8C42,stroke:#C25E14,color:#fff,stroke-width:2px
    classDef analyst fill:#3EE8FF,stroke:#0FA3B8,color:#0b2540,stroke-width:2px
    classDef trader fill:#FF6FB5,stroke:#C2307A,color:#fff,stroke-width:2px
    classDef signal fill:#2EE59D,stroke:#139965,color:#0b2540,stroke-width:2px
    classDef tool fill:#F3F0FF,stroke:#7A5CFF,color:#2b1263
    classDef ex fill:#1a1040,stroke:#3EE8FF,color:#fff,stroke-width:2px
```

| Agent | 🎯 Job | 🧰 Tools | 📤 Produces |
|:--|:--|:--|:--|
| 🔍 **Crypto Market Analyst** | Describe the market, using only data from the tools | Ticker · Order book · Price history | Bullet-point market report |
| 💹 **Strategic Crypto Trader** | Turn the report into a short-term decision | Trades · Price history | Signal, confidence, justification, risks |

---

## 🔄 One run, step by step

```mermaid
sequenceDiagram
    autonumber
    actor You as 👤 You
    participant Main as 🖥️ crypto_main.py
    participant An as 🔍 Analyst
    participant Tr as 💹 Trader
    participant Tools as 🛠️ Tools (ccxt)
    participant LLM as 🧠 LLM (Groq / Ollama)

    You->>Main: BTC
    Main->>An: kickoff(crypto: BTC)
    rect rgba(62, 232, 255, 0.15)
        An->>Tools: ticker · order book · price history
        Tools-->>An: compact text reports (8 exchanges)
        An->>LLM: write the analysis
        LLM-->>An: market report
    end
    An->>Tr: market report (task context)
    rect rgba(255, 111, 181, 0.15)
        Tr->>Tools: recent trades · price history
        Tools-->>Tr: order flow and momentum
        Tr->>LLM: decide signal and confidence
        LLM-->>Tr: Buy / Sell / Hold
    end
    Tr-->>Main: final signal
    Main-->>You: 📈 printed result
```

---

## 🛠️ The tools

All four tools live in [`tools/live_crypto.py`](tools/live_crypto.py). You can give them a bare coin (`BTC`, matched to USDT, USD or USDC pairs in that order) or a full pair (`ETH/USDT`).

| | Tool | What it returns | Used by |
|:-:|:--|:--|:-:|
| 📋 | **Live Crypto Ticker Information Tool** | Last price, bid/ask and spread, 24h open/high/low, 24h change and %, 24h range, VWAP, 24h volume, **per exchange** | 🔍 |
| 📚 | **Live Crypto Order Book Tool** | Top 5 bids and asks, and the bid vs ask size in the top 20 levels (buy/sell pressure), **per exchange** | 🔍 |
| 🔄 | **Live Crypto Trades Information Tool** | Last 50 trades summarized: time span, buy vs sell volume, trade VWAP, last 5 trades, **per exchange** | 💹 |
| 🕯️ | **Crypto Price History Tool** | 48 hourly candles: 1h/4h/12h/24h/47h change, high/low, 12h vs 24h SMA, volatility, volume trend | 🔍 💹 |

Every per-exchange report also ends with:

> 🟢 **Exchanges that returned data**  ·  🟡 **Not listed on:** …  ·  🔴 **Errors:** …  
> and, if nothing came back, a clear **`NO DATA … do not estimate`** line for the agent.

---

## 📊 The signals it calculates

<div align="center">
<img src="assets/indicators.svg" alt="Chart of 48 hourly candles with 12h and 24h moving averages, a 24h change arrow and volume bars comparing the last 24 hours with the previous 24 hours (synthetic data)" width="95%"/>
<br/><sub>Synthetic data, drawn only to show what each indicator means.</sub>
</div>

<br/>

```mermaid
mindmap
  root((📈 Signals))
    💲 Price
      Last price per exchange
      Spread between bid and ask
      Price differences across exchanges
    🚀 Momentum
      Change over 1h 4h 12h 24h 47h
      12h SMA vs 24h SMA
    🌊 Volatility
      24h high vs low range
      Std dev of hourly returns
    📦 Volume
      24h volume per exchange
      Last 24h vs previous 24h
    ⚖️ Order flow
      Bid vs ask depth
      Buy vs sell volume in recent trades
```

| Signal | How it is calculated |
|:--|:--|
| 🎯 **Spread** | `(ask − bid) / mid-price × 100` |
| 📏 **24h range** | `(24h high − 24h low) / 24h low × 100` |
| 🚀 **N-hour change** | `(last close − close N hours ago) / close N hours ago × 100` |
| 〰️ **SMA 12h / 24h** | Average of the last 12 or 24 hourly closes. 12h above 24h means short-term up. |
| 🌊 **Hourly volatility** | Standard deviation of hourly returns, also shown scaled to a day (× √24) |
| 📦 **Volume trend** | Volume of the last 24 candles vs the 24 before them |
| ⚖️ **Book imbalance** | Bid size vs ask size across the top 20 order-book levels |

---

## ⚡ Performance

Each exchange connection and its market list is created **once** and reused for an hour. Each tool fetches **only** what it needs, and all exchanges are queried **at the same time**.

```mermaid
xychart-beta
    title "Exchange API calls per run (ticker, order book and trades tools, each called once)"
    x-axis ["Earlier version", "Now: first run", "Now: later runs"]
    y-axis "ccxt calls" 0 --> 100
    bar [96, 32, 24]
```

| | Earlier version | Now |
|:--|:-:|:-:|
| Market-list loads per run | 🔴 24 | 🟢 8 on the first run, then cached for an hour |
| Data fetched per tool | 🔴 ticker + order book + trades, every time | 🟢 only what that tool reports |
| Exchanges queried | 🔴 one after another, with sleeps | 🟢 in parallel |
| Trades output size | 🔴 ~320 raw lines | 🟢 short summary per exchange |

<sub>Counts are ccxt method calls, assuming each tool is called once. Some exchanges make several HTTP requests for one market-list load. The price history tool adds about one call per use.</sub>

---

## 🖥️ Example output

<div align="center">
<img src="assets/sample-output.svg" alt="Terminal showing a BTC run: tool logs, then a Hold signal with Low confidence, bullet points on price, momentum, volume and order flow, a justification, risks and a not-financial-advice note" width="90%"/>
<br/><sub>Layout of a typical run. The values are illustrative, not real market data.</sub>
</div>

---

## 🚀 Quick start

### 1️⃣ Clone and install

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

> 💡 Requires **Python 3.10 to 3.13** (the range CrewAI supports).

### 2️⃣ Add your API key

Copy `.env.example` to `.env` and fill it in:

```dotenv
GROQ_API_KEY=your_groq_api_key_here
```

You can get a key from the [Groq console](https://console.groq.com/keys). Prefer to run everything locally? See [Using Ollama](#-using-ollama-instead-of-groq).

### 3️⃣ Run the crew

```bash
python crypto_main.py
```

```text
Enter crypto ticker (e.g. BTC, ETH/USDT), or 'quit': BTC
```

Type `quit`, `exit` or `q`, or press <kbd>Ctrl</kbd>+<kbd>C</kbd>, to stop.

### 🧪 Test the data tools without spending LLM credits

```bash
python -m tools.live_crypto BTC ETH SOL
```

This prints the raw output of all four tools, with no agents and no LLM calls.

---

## ⚙️ Configuration

### 🔐 Environment variables (`.env`)

| Variable | Default | Purpose |
|:--|:--|:--|
| `GROQ_API_KEY` | none | **Required** when using Groq |
| `LLM_PROVIDER` | `groq` | `groq` or `ollama` |
| `GROQ_MODEL` | `groq/openai/gpt-oss-120b` | Any Groq model, in LiteLLM format |
| `OLLAMA_MODEL` | `ollama/qwen3.6:latest` | Any model you have pulled in Ollama |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where Ollama is running |

### 🦙 Using Ollama instead of Groq

```dotenv
LLM_PROVIDER=ollama
OLLAMA_MODEL=ollama/qwen3.6:latest
```

Start Ollama and pull the model first (`ollama pull <model>`). Smaller local models follow tool instructions less reliably than large hosted ones.

### 🎛️ Settings in `tools/live_crypto.py`

| Constant | Default | What it controls |
|:--|:--|:--|
| `EXCHANGE_IDS` | 8 exchanges | Which exchanges to query (any [ccxt exchange id](https://github.com/ccxt/ccxt#supported-cryptocurrency-exchanges)) |
| `GUESS_QUOTES` | `USDT, USD, USDC` | Quote currencies tried for a bare coin such as `BTC` |
| `REQUEST_TIMEOUT_MS` | `10000` | Per-request timeout |
| `MARKETS_TTL_S` | `3600` | How long market lists are cached |
| `ORDER_BOOK_DEPTH` / `ORDER_BOOK_SHOWN` | `20` / `5` | Order-book levels fetched / printed |
| `TRADES_FETCHED` / `TRADES_SHOWN` | `50` / `5` | Trades fetched / printed |
| `HISTORY_TIMEFRAME` / `HISTORY_CANDLES` | `1h` / `48` | Candle size and how many candles |

---

## 📁 Project structure

```text
📦 CryptoAI Crew
├── 🖥️ crypto_main.py          # Interactive entry point: asks for a ticker, runs the crew
├── 🤝 crypto_multiagent.py    # Builds the Crew (agents + tasks, sequential)
├── 🧠 llm.py                  # Shared LLM setup (Groq or Ollama)
├── 📋 requirements.txt
├── 🔐 .env.example            # Copy to .env and add your key
├── 🙈 .gitignore
├── 🤖 agents/
│   ├── analyst_agent.py       # 🔍 Crypto Market Analyst
│   └── trader_agent.py        # 💹 Strategic Crypto Trader
├── 📝 tasks/
│   ├── analyst_task.py        # What the analyst must report
│   └── trade_task.py          # What the trader must decide (receives the analyst's report)
├── 🛠️ tools/
│   └── live_crypto.py         # ccxt tools: ticker, order book, trades, price history
└── 🎨 assets/                 # Images used in this README
```

---

## 🧩 Extending the crew

<details>
<summary>➕ <b>Add or remove an exchange</b></summary>

<br/>

Edit `EXCHANGE_IDS` in `tools/live_crypto.py`:

```python
EXCHANGE_IDS = ["binance", "kraken", "okx"]
```

Any id from `ccxt.exchanges` works. Exchanges that don't support a feature (for example order books) are listed under **Errors** in that tool's report instead of breaking the run.

</details>

<details>
<summary>🛠️ <b>Add a new tool</b></summary>

<br/>

Write a fetcher that returns a list of text lines, then wrap it with `_scan`, which handles every exchange in parallel, missing listings and errors:

```python
def _fetch_funding(exchange, symbol):
    rate = exchange.fetch_funding_rate(symbol)
    return [f"Funding rate: {_fmt_pct((rate.get('fundingRate') or 0) * 100)}"]

@tool("Funding Rate Tool")
def funding_tool(crypto: str) -> str:
    """Current perpetual funding rate for a crypto on each exchange."""
    return _scan(crypto, _fetch_funding, "Funding rate")
```

Then add it to an agent's `tools=[...]` list. Note that funding rates apply to perpetual futures pairs (such as `BTC/USDT:USDT`), not spot pairs.

</details>

<details>
<summary>🤖 <b>Add a third agent</b></summary>

<br/>

For example, a risk manager that reviews the trader's signal:

1. Create `agents/risk_agent.py` with a new `Agent(...)` using `from llm import llm`.
2. Create `tasks/risk_task.py` with `context=[trade_decision]`.
3. Add both to the lists in `crypto_multiagent.py`.

</details>

<details>
<summary>🧠 <b>Use a different LLM</b></summary>

<br/>

Set `GROQ_MODEL` or `OLLAMA_MODEL` in `.env`, or add another provider in `llm.py`. CrewAI accepts LiteLLM model names such as `openai/...` or `anthropic/...`, each with its own API key.

</details>

---

## 🩺 Troubleshooting

| 😵 Problem | 💊 Fix |
|:--|:--|
| `RuntimeError: GROQ_API_KEY is not set` | Create `.env` next to `crypto_main.py` with your key, or set `LLM_PROVIDER=ollama`. |
| `ModuleNotFoundError: tools` / `agents` | Run commands from the project folder (`python crypto_main.py`, `python -m tools.live_crypto`). |
| An exchange always shows under **Errors** | It may be blocked in your region, rate-limiting you, or temporarily down. The others keep working. Remove it from `EXCHANGE_IDS` if it never works for you. |
| `NO DATA` for a coin | The coin isn't listed against USDT, USD or USDC on these exchanges. Try a full pair such as `PEPE/USDT`, or add exchanges. |
| Rate-limit errors from Groq | Wait and retry, or switch to a smaller or local model. The main loop catches the error and asks for the next ticker. |
| CrewAI errors after `pip install -U` | `llm.py` patches a CrewAI internal. Pin `crewai` in `requirements.txt` to a version that works for you. |
| The first run is slow | Market lists load on the first run, then stay cached for an hour. |

---

## 🗺️ Ideas for the roadmap

- [ ] 📉 More indicators (RSI, MACD, Bollinger Bands) in the price history tool
- [ ] 🗞️ A news and sentiment agent
- [ ] 💾 Save each report to Markdown or JSON with a timestamp
- [ ] 🧪 Backtest the signals on historical candles to measure whether they help
- [ ] 🌐 A small web UI
- [ ] ✅ Unit tests for the tools using a mocked exchange

---

## 🤝 Contributing

Contributions are welcome! 🎉

1. 🍴 Fork the repository
2. 🌿 Create a branch: `git checkout -b feature/my-idea`
3. 💾 Commit your changes: `git commit -m "Add my idea"`
4. 🚀 Push and open a pull request

Please **never commit your `.env` file**. It is already listed in `.gitignore`.

---

## ⚠️ Disclaimer

> [!WARNING]
> **This project is for education and experimentation. It is not financial advice.**
>
> The signals come from a language model reading **one to two days of public market data**. Crypto prices are highly volatile, and language models can misread data or state conclusions with more confidence than the data supports. Never trade money you cannot afford to lose because of this tool's output. Do your own research and consider talking to a licensed financial adviser.

> [!NOTE]
> CryptoAI Crew only **reads** public market data. It has no exchange API keys and **cannot place orders**.

---

## 📄 License

No license has been chosen yet. Add a `LICENSE` file (for example [MIT](https://choosealicense.com/licenses/mit/)) to let others use and modify the code.

<div align="center">

<br/>

Made with 🐍 Python, 🤝 CrewAI and 🌐 ccxt

⭐ **If this project helps you, consider giving it a star!** ⭐

</div>

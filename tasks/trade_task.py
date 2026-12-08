from crewai import Task

from agents.trader_agent import agent_trader
from tasks.analyst_task import get_crypto_analysis

trade_decision = Task(
    description="""
        Using the analyst's report and live market data for {crypto}, decide on a short-term
        trading signal: **Buy**, **Sell** or **Hold**.
        Weigh the current price and 24h change, momentum and moving averages from the price
        history tool, the volume trend, and recent order flow from the trades tool.
        Rate your confidence (Low / Medium / High) according to how clearly the signals agree.
        If the signals conflict or key data is missing, prefer Hold with Low confidence.
        Use only numbers from the analyst's report or your tools; never invent figures.
        """,
    expected_output="""
        A trading signal with:
        - Signal: Buy / Sell / Hold, and Confidence: Low / Medium / High
        - Current price and 24h change
        - Momentum, volume and order-flow observations
        - Justification based on these signals and the risk/reward outlook
        - Main risks, and what would invalidate the signal
        - A closing note that this is a short-term signal from public market data, not financial advice
        """,
    agent=agent_trader,
    context=[get_crypto_analysis],
)

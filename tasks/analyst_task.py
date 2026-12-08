from crewai import Task

from agents.analyst_agent import agent_analyst

get_crypto_analysis = Task(
    description="""
        Analyze the current market for the crypto: {crypto}.
        1. Use the ticker tool for price, bid/ask spread, 24h change, 24h range and volume on each exchange.
        2. Use the price history tool for momentum, moving averages, volatility and the volume trend.
        3. Use the order book tool for liquidity and buy/sell pressure.
        Summarize how the crypto is performing and highlight the key observations, including any
        notable price differences between exchanges.
        Use only numbers returned by the tools. If a tool reports NO DATA or a figure is "n/a",
        write "not available" and do not estimate it.
        """,
    expected_output="""
        A clear bullet-point summary of:
        - Current price (and the range across exchanges)
        - 24h change and change percentage
        - Volume (24h, and the trend versus the previous 24h) and volatility
        - Short-term trend and momentum (1h / 4h / 24h changes, moving averages)
        - Liquidity and order-book pressure
        - Any other notable observations, and any data that was unavailable
        """,
    agent=agent_analyst,
)

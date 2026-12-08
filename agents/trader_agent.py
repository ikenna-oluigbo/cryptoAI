from llm import llm  # imported first: applies the CrewAI workaround before Agent is used

from crewai import Agent

from tools.live_crypto import price_history_tool, trades_tool

agent_trader = Agent(
    role="Strategic Crypto Trader",
    goal="""
        Turn the analyst's report and live market data into a Buy, Sell or Hold signal for a
        given crypto, with an honest confidence level and the risks that could prove it wrong.
        """,
    backstory="""
        You are a disciplined crypto trader focused on entry and exit timing and on risk.
        You base decisions on recent price movement, momentum, volume trends and order flow,
        and you know that a day or two of market data supports only short-term, low-certainty
        calls. You state uncertainty plainly instead of sounding more confident than the
        data allows.
        """,
    llm=llm,
    tools=[trades_tool, price_history_tool],
    verbose=True,
)

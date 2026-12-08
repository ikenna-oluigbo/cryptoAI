# Role-based multi-agent system: the analyst reports, then the trader decides.

from crewai import Crew, Process

from agents.analyst_agent import agent_analyst
from agents.trader_agent import agent_trader
from tasks.analyst_task import get_crypto_analysis
from tasks.trade_task import trade_decision

crypto_crew = Crew(
    agents=[agent_analyst, agent_trader],
    tasks=[get_crypto_analysis, trade_decision],
    process=Process.sequential,
    verbose=True,
)

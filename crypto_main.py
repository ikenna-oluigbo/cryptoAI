# Setup:   pip install -r requirements.txt
# Config:  put GROQ_API_KEY=... in a .env file next to this script
#          (or LLM_PROVIDER=ollama to use a local Ollama model; see llm.py)
# Run:     python crypto_main.py

from crypto_multiagent import crypto_crew


def run(crypto: str):
    result = crypto_crew.kickoff(inputs={"crypto": crypto})
    print("\n" + "=" * 60)
    print(result)
    print("=" * 60 + "\n")


if __name__ == "__main__":
    while True:
        try:
            ticker = input("Enter crypto ticker (e.g. BTC, ETH/USDT), or 'quit': ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not ticker:
            continue
        if ticker.lower() in ("quit", "exit", "q"):
            break

        try:
            run(ticker.upper())
        except KeyboardInterrupt:
            print("\nRun cancelled.\n")
        except Exception as exc:  # e.g. rate limit, network error, bad API key
            print(f"\nRun failed for {ticker.upper()}: {type(exc).__name__}: {exc}\n")

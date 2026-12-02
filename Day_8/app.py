import logging
import os
import uuid
from langgraph.types import Command
from langgraph.errors import GraphRecursionError

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "team.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
)

from team import graph


def run_cli() -> None:
    """Interactive terminal loop for running the supervised AI marketing agency workforce."""
    print("Type a founder message, or start with 'Owner:' for marketing drafts. 'quit' to stop.")
    while True:
        msg = input("\n> ").strip()
        if msg.lower() == "quit":
            break
        if not msg:
            continue

        config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 15}
        try:
            result = graph.invoke({"message": msg, "done": []}, config)
            if "__interrupt__" in result:
                o = result["__interrupt__"][0].value["order"]
                print(
                    f"OWNER, approve? {o['client_name']} ({o['startup_name']}) · "
                    f"{o['qty']} x {o['service']} · {o['platform']} · "
                    f"{o['target_date']} · Rs {o['total_price']}"
                )
                result = graph.invoke(Command(resume=input("yes / no: ")), config)
            print("Agent:", result["reply"])
        except GraphRecursionError:
            print("Agent: Sorry, that took longer than expected. The agency owner will reply personally.")
        except Exception:
            logging.getLogger("team").exception("error")
            print("Agent: Sorry, something went wrong. Please try again.")


if __name__ == "__main__":
    run_cli()

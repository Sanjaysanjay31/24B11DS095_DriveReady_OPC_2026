import uuid
from langgraph.types import Command
from graph import graph


def run_cli() -> None:
    """Interactive terminal loop for processing founder orders with owner approval."""
    while True:
        msg = input("\nFounder (or 'quit'): ").strip()
        if msg.lower() == "quit":
            break
        if not msg:
            continue

        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        try:
            result = graph.invoke({"message": msg}, config)
            if "__interrupt__" in result:
                o = result["__interrupt__"][0].value["order"]
                print(
                    f"OWNER, approve? {o['client_name']} ({o['startup_name']}) · "
                    f"{o['qty']} x {o['service']} · {o['platform']} · "
                    f"{o['target_date']} · Rs {o['total_price']}"
                )
                answer = input("yes / no: ")
                result = graph.invoke(Command(resume=answer), config)
            print("Agent:", result["reply"])
        except Exception as e:
            print(
                "Agent: Sorry, I couldn't read that order. Please include your name, "
                "startup name, valid service, platform, quantity, and target date."
            )
            print("   (error:", e, ")")


if __name__ == "__main__":
    run_cli()

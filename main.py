"""Run the Shramii Voice AI Agent in local demonstration mode."""
import json
from pathlib import Path
from dotenv import load_dotenv
from agents.calling_agent import CallingAgent, MockCallingAdapter
from agents.rag_agent import RepairRAG
from database.postgres import BookingRepository
from database.mongo import ConversationLogger
from graph.workflow import build_graph

def main():
    load_dotenv()
    print("\n=== Shramii Voice AI Agent | Demo Mode ===")
    print("No real calls or paid APIs are used.\n")
    caller = CallingAgent()
    print("CALLING AGENT")
    response = input("Simulate customer response (yes/no/reschedule/blank/other): ").strip()
    result = caller.handle(response or None)
    print(f"{result.status}: {result.message}")
    print("Mock2 call adapter:", MockCallingAdapter().call("9000000000", "Appointment reminder"))

    rag = RepairRAG()
    question = input("\nAsk repair FAQ/pricing (or press Enter to skip): ").strip()
    if question:
        print("\nRAG answer:\n", rag.answer(question))

    sample_path = Path("data/mock_customers.json")
    customers = json.loads(sample_path.read_text(encoding="utf-8"))
    print("\nDETAIL + DECISION AGENTS")
    print("Available mock customers:")
    for i, c in enumerate(customers, 1):
        print(f"{i}. {c['customer_name']} ({c['language']})")
    choice = input("Choose customer number [1]: ").strip() or "1"
    customer = customers[int(choice)-1]
    repo, logger = BookingRepository(), ConversationLogger()
    app = build_graph(repo, logger)
    state = app.invoke({"request": customer, "urgent": False})
    print("\nAgent response:", state["response"])
    print("Saved demo booking:", state.get("booking", "No booking created; details missing."))
    print(f"Demo transcript/decision log records: {len(logger.records)}")
    print("\nTip: set APP_MODE=production and configure PostgreSQL/MongoDB to enable database persistence.")

if __name__ == "__main__":
    main()
    

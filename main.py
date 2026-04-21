import os
import psycopg
from typing import Literal
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from src.state import AgentState
from src.agents import pm_agent, developer_agent, qa_agent

load_dotenv()

DB_URI = os.getenv("POSTGRES_URI")

def build_graph():
    # Initialize the graph
    workflow = StateGraph(AgentState)

    # Add our agent nodes
    workflow.add_node("pm", pm_agent)
    workflow.add_node("developer", developer_agent)
    workflow.add_node("qa", qa_agent)

    # Define the starting edge
    workflow.add_edge(START, "pm")
    
    # Note: With Command patterns inside nodes, we don't necessarily 
    # need workflow.add_edge(...) for the nodes that return a Command.
    # However, to maintain the interrupt logic, we can still define edges 
    # or just let Command handle it. 

    return workflow

def run_app():
    # Setup the Postgres checkpointer for long-term memory
    with psycopg.connect(DB_URI, autocommit=True) as conn:
        checkpointer = PostgresSaver(conn)
        checkpointer.setup()

    with ConnectionPool(conninfo=DB_URI, max_size=20) as pool:
        checkpointer = PostgresSaver(pool)
        
        # Compile the graph with interrupts for Human-in-the-Loop
        app = build_graph().compile(
            checkpointer=checkpointer,
            interrupt_before=["developer"] 
        )

        # 1. SAVE GRAPH VISUALIZATION
        print("\n--- Saving Project Graph Visualization to 'graph.png' ---")
        try:
            with open("graph.png", "wb") as f:
                f.write(app.get_graph().draw_mermaid_png())
        except Exception as e:
            print(f"Could not save graph image: {e}")
            print("Falling back to ASCII:")
            app.get_graph().print_ascii()

        # Example usage with a specific thread ID for persistence
        thread_config = {"configurable": {"thread_id": "advanced-dev-team-002"}}
        
        initial_input = {
            "task": "Create a simple Python FastAPI endpoint that returns 'Hello World'.",
            "messages": []
        }

        # Run the graph until the first interrupt
        print("\n--- Starting the AI Dev Team workflow ---")
        for event in app.stream(initial_input, thread_config, stream_mode="values"):
            if "specification" in event and event["specification"]:
                print(f"\n[PM] Specification created:\n{event['specification']}")

        # At this point, the graph is interrupted before 'developer'
        snapshot = app.get_state(thread_config)
        if snapshot.next:
            print(f"\n--- INTERRUPT: Workflow paused before '{snapshot.next[0]}' agent ---")
            
            # REAL HUMAN-IN-THE-LOOP INPUT
            user_approval = input("\nReview the specification above.\nType 'yes' to proceed to development, or provide feedback: ")
            
            if user_approval.lower() == "yes":
                print("\n[Human] Approved! Proceeding to Development...")
                # Resume execution
                for event in app.stream(None, thread_config, stream_mode="values"):
                    if "code_draft" in event and event["code_draft"]:
                        print(f"\n[Developer] Code generated:\n{event['code_draft']}")
                    if "qa_feedback" in event and event["qa_feedback"]:
                        print(f"\n[QA] Feedback:\n{event['qa_feedback']}")
            else:
                print(f"\n[Human] Feedback provided: {user_approval}")

        print("\n--- Workflow Complete ---")

if __name__ == "__main__":
    run_app()

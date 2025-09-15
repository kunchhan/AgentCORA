# studio/AgentCORA.py

from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from studio.state import PPState
from studio.nodes import plan_intake, plan_model, plan_explain
from studio.tools import domain_tools

# Create a welcome message node
def node_welcome(state: PPState) -> PPState:
    # Only greet once, or when there are no messages yet
    msgs = state.get("messages") or []
    if not msgs:
        welcome = {
            "role": "assistant",
            "content": "Hello , I am AgentCORA! How may I help you with production planning today?"
        }
        state["messages"] = [welcome]
    return state

def need_model_or_solution(state: PPState) -> str:
    if state.get("solution"):
        return "plan_explain"
    elif state.get("scenario"):
        return "plan_model"
    else:
        return "plan_intake"


def intake_router(state: PPState) -> str:
    # If the assistant just made a tool call, go to the tools node
    if tools_condition(state) == "tools":
        return "tools"
    # Otherwise route based on scenario/solution presence
    return need_model_or_solution(state)


def model_router(state: PPState) -> str:
    if tools_condition(state) == "tools":
        return "tools"
    return need_model_or_solution(state)


def build_graph():
    builder = StateGraph(PPState)
    #builder.add_node("welcome", node_welcome)
    builder.add_node("plan_intake", plan_intake)
    builder.add_node("plan_model", plan_model)
    builder.add_node("plan_explain", plan_explain)
    builder.add_node("tools", ToolNode(domain_tools))

    # First Start with welcome
    builder.add_edge(START, "welcome")
    # Second go to intake
    builder.add_edge("welcome", "plan_intake")
    
    # Use our router that returns a BRANCH KEY; map KEYS -> NODE NAMES
    builder.add_conditional_edges(
        "plan_intake",
        intake_router,
        {
            "tools": "tools",
            "plan_intake": "plan_intake",
            "plan_model": "plan_model",
            "plan_explain": "plan_explain",
        },
    )

    builder.add_conditional_edges(
        "plan_model",
        model_router,
        {
            "tools": "tools",
            "plan_intake": "plan_intake",
            "plan_model": "plan_model",
            "plan_explain": "plan_explain",
        },
    )

    # After tools finish, go back to intake (assistant will produce next turn)
    builder.add_edge("tools", "plan_intake")

    builder.add_edge("plan_explain", END)

    return builder.compile()
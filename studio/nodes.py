from .prompts import sys_msg
from .tools import domain_tools
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(model="gpt-4o")
llm_with_tools = llm.bind_tools(domain_tools)

def plan_intake(state):
    msg = llm_with_tools.invoke([sys_msg] + state.get("messages", []))
    return {"messages": [msg]}

def plan_model(state):
    msg = llm_with_tools.invoke([sys_msg] + state.get("messages", []))
    return {"messages": [msg]}

def plan_explain(state):
    msg = llm_with_tools.invoke([sys_msg] + state.get("messages", []))
    return {"messages": [msg]}
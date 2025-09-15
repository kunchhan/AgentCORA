from studio import build_graph, PPState

graph = build_graph()

if __name__ == "__main__":
    state: PPState = {"messages": []}
    print("Welcome to AgentCORA – Production Planning Assistant")
    while True:
        user_in = input("You: ")
        if user_in.lower() in ["quit", "exit"]:
            break
        state["messages"].append({"role": "user", "content": user_in})
        state = graph.invoke(state)
        reply = state["messages"][-1].content if state["messages"] else ""
        print("AgentCORA:", reply)
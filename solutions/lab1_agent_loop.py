"""LAB 1 solution."""


def run_agent(question, model, tools, max_steps=5):
    messages = [{"role": "user", "content": question}]
    for _ in range(max_steps):
        step = model(messages)
        if "answer" in step:
            return step["answer"], messages
        name = step["tool"]
        tool = tools.get(name)
        result = tool(step["input"]) if tool else f"error: there is no tool called {name}"
        messages.append({"role": "tool", "name": name, "content": result})
    return "Stopped: too many steps.", messages

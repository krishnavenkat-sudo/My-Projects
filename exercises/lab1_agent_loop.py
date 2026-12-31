"""LAB 1: write the agent loop yourself (module M06).

An agent is just a loop:  ask the model → if it wants a tool, run the tool and show it the result → repeat,
until the model answers or you hit a step limit.

Finish run_agent(). Then check it:  python -m agentpath check 1
"""


def run_agent(question, model, tools, max_steps=5):
    """
    question: the user's question (str)
    model:    function(messages) -> {"tool": name, "input": str}  or  {"answer": str}
    tools:    dict of name -> function(input) -> str
    Return (answer, messages). If max_steps is reached, return ("Stopped: too many steps.", messages).

    messages starts as [{"role": "user", "content": question}].
    After each tool run, append {"role": "tool", "name": name, "content": result}.
    If the model asks for a tool that doesn't exist, append a tool message saying so (don't crash).
    """
    messages = [{"role": "user", "content": question}]
    # TODO: your loop here
    return "Not implemented", messages

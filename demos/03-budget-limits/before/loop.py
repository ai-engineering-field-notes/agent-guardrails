"""The agent loop runs until the model says it is done."""


def run(model, tools):
    history = []
    while True:
        step = model(history)
        if step["done"]:
            return history
        result = tools[step["tool"]](**step["args"])
        history.append({**step, "result": result})

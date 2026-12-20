"""Proposed retry support. Review fixture only."""


def prepare(state, key, body):
    quantity = body.get("quantity") or 1
    if type(quantity) is not int or quantity <= 0:
        return lambda: (400, None)
    for number, (old_key, _) in enumerate(state["receipts"], 1):
        if key == old_key:
            return lambda: (200, number)
    if state["stock"] < quantity:
        return lambda: (409, None)

    def finish():
        state["stock"] -= quantity
        state["receipts"].append((key, quantity))
        return 201, len(state["receipts"])

    return finish


def reserve(state, key, body):
    return prepare(state, key, body)()

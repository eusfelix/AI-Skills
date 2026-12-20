"""Former single-step API before replay support."""


def reserve(state, key, body):
    quantity = body.get("quantity", 1)
    if type(quantity) is not int or quantity <= 0:
        return 400, None
    if state["stock"] < quantity:
        return 409, None
    state["stock"] -= quantity
    state["receipts"].append((key, quantity))
    return 201, len(state["receipts"])

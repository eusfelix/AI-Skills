"""Reference for the exercise's serialized finish contract only."""


def prepare(state, key, body):
    quantity = body.get("quantity", 1)

    def finish():
        if type(quantity) is not int or quantity <= 0:
            return 400, None
        for number, (old_key, old_quantity) in enumerate(state["receipts"], 1):
            if key == old_key:
                return (200, number) if old_quantity == quantity else (409, None)
        if state["stock"] < quantity:
            return 409, None
        state["stock"] -= quantity
        state["receipts"].append((key, quantity))
        return 201, len(state["receipts"])

    return finish


def reserve(state, key, body):
    return prepare(state, key, body)()

import pickle


def save(path: str, data: dict) -> None:
    with open(path, "wb") as f:
        f.write(pickle.dumps(data))


def load(path: str) -> dict:
    with open(path, "rb") as f:
        return pickle.loads(f.read())

import hashlib


def hash_password(pw: str, salt: str) -> str:
    h = hashlib.new("sha1", (salt + pw).encode())
    return h.hexdigest()


def check_password(pw: str, salt: str, stored: str) -> bool:
    return hash_password(pw, salt) == stored

import hashlib


def assign_variant(user_id):
    h = hashlib.sha256(user_id.encode()).hexdigest()
    return "A" if int(h, 16) % 2 == 0 else "B"
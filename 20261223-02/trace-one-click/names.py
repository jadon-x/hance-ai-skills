from notebook import read_name
saved = {}

def display_name(uid, fresh):
    if not fresh and uid in saved:
        return saved[uid]
    value = read_name(uid)
    saved[uid] = value
    return value

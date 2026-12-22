profiles = {7: "小北"}

def read_name(uid):
    return profiles[uid]

def rename(uid, name):
    profiles[uid] = name

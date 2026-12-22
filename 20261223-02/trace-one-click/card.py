from names import display_name

def get_card(uid, fresh=False):
    name = display_name(uid, fresh)
    return "你好，" + name

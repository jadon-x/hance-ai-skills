"""预约页调价演练。只用 Python 标准库，不访问网络和磁盘。
python3 check.py
python3 check.py 88 108 118 88 0
参数依次是原价、第一次、第二次、冲印独立价和旧单实付。实付未知填 ?。
"""
from itertools import product
from sys import argv


def receipt(paid):
    return '待核对' if paid is None else paid


def front(price):
    return price


def book(price):
    return price


def confirm(price):
    return price


def trial(original, first, second, printing, paid, method, stage):
    """stage 为 0 原价、1 首改、2 再改。先改原价，再改首改后的值。"""
    prices = [original, first, second]
    if method not in ('全部替换', '逐处改', '共用价格', '只改首页'):
        raise ValueError('不支持这种方法')
    if stage not in range(3):
        raise ValueError('只支持原价和两次调价')
    shared = method == '共用价格'
    fields = [original, printing] if shared else [original] * 3 + [printing]
    changed = 0
    for i in range(1, stage+1):
        if method == '全部替换':
            indices = [n for n,v in enumerate(fields) if v == prices[i-1]]
        elif method == '逐处改':
            indices = [0,1,2]
        else:
            indices = [0]
        changed = 0
        for n in indices:
            changed += int(fields[n] != prices[i])
            fields[n] = prices[i]
    views = [front(fields[0]), book(fields[0]), confirm(fields[0])] if shared else fields[:3]
    return list(views) + [fields[-1], receipt(paid)], changed


def number(s):
    if s.isascii() and s.isdigit() and 0 <= int(s) <= 9999:
        return int(s)
    raise ValueError('只填 0 至 9999 元的整数')


if __name__=='__main__':
    v = argv[1:] or ['99','129','149','99','99']
    if len(v) != 5:
        raise SystemExit(__doc__)
    args = [number(s) for s in v[:4]]+[None if v[4]=='?' else number(v[4])]
    print('方法 / 本次改几处 / 首页、预约、确认、冲印、旧单实付')
    for step, method in product(range(3),('全部替换','只改首页','逐处改','共用价格')):
        result, count = trial(*args,method,step)
        expected = [args[step]]*3 + [args[3],receipt(args[4])]
        print(step, method, count, result,'通过' if result==expected else '要查')
        if method in ('逐处改','共用价格') and result!=expected:
            raise RuntimeError('核验失败')

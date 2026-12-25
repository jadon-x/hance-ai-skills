"""python3 check.py essay.txt question.json   Python 3.9+ 只查原句位置和格式。"""
import json,sys
from pathlib import Path
def check(t,d):
    units=lambda v:len(v.encode("utf-16-le"))//2
    if not t.strip() or units(t)>2800:raise ValueError('请缩短原段或检查空文')
    if type(d)!=dict or sorted(d)!=['a','b','q'] or any(type(v)!=str or v!=v.strip() for v in d.values()): raise ValueError('检查字段或空格')
    q=d['q']
    if units(q)>160 or len(q)<2 or q[-1] not in '?？' or any(x in q[:-1] for x in '?？\r\n'):raise ValueError('仅限一个问句')
    a,b=d['a'],d['b']
    rows=[]
    pos=0
    for x in ([a,b] if b else [a]):
        if not x or units(x)>200 or t.find(x)<pos or t.find(x)!=t.rfind(x):raise ValueError('引句不唯一、缺失、顺序有误或重叠')
        pos=t.index(x)+len(x)
        rows.append((t.index(x)+1,pos,x))
    return rows
if __name__=='__main__':
    if len(sys.argv)!=3:sys.exit('python3 check.py essay.txt question.json')
    try:
        t,d=[Path(p).read_text(encoding='utf-8') for p in sys.argv[1:]]
        for x,y,s in check(t,json.loads(d)):print(x,y,s)
        print('从第一个字符数起，含首尾。只核引文，未核提问中的推断。')
    except (OSError,ValueError) as e:sys.exit('请核对原文与问题。'+str(e))

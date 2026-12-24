"""只校验练习题格式和选项，不判定自然语言正误。python3 check.py 或另给一个 JSON 路径。"""
import json
from pathlib import Path
import sys
def check(q):
    if type(q) is not list or not 1<=len(q)<=30:
        raise ValueError('需要 1 到 30 道题')
    for i,r in enumerate(q,1):
        if not (type(r)==list and len(r)==7 and all(type(r[j])==str and 0<len(r[j].strip()) and len(r[j])<=130 for j in (0,1,5,6)) and type(r[2])==str and len(r[2])<=130 and type(r[3])==list and len(r[3])==3 and all(type(x)==str and x.strip() and len(x)<=10 for x in r[3]) and len({x.strip() for x in r[3]})==3 and type(r[4])==int and 1<=r[4]<=3):
            raise ValueError('第 %d 题格式不对'%i)
    return [r[3][r[4]-1] for r in q]
if __name__=='__main__':
    if len(sys.argv)>1:q=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    else:q=json.loads(Path(__file__).with_name('read.html').read_text(encoding='utf8').split('const deck=')[1].split(';/*end*/')[0])
    for n,answer in enumerate(check(q),1):print(n,answer)

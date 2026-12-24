"""python3 check.py 可检查内置稿，也可传入四行原话.txt 和回稿.json。"""
import sys,json,re
from pathlib import Path

def check(row,original):
    def need(x,hint):
        if not x:raise ValueError(hint)
    keys='场景 台词 承接 停顿 抽掉 变化 替换 判断'.split()
    def plain(x,n):
        return isinstance(x,str) and 0<len(x)<=n and x==x.strip() and not re.search(r'[\x00-\x1f\x7f\u2028\u2029\u202a-\u202e\u2066-\u2069]',x)
    need(isinstance(row,dict) and set(row)==set(keys),'字段不匹配')
    need(isinstance(row['台词'],list) and len(original)==len(row['台词'])==4,'请准备四行原话')
    for i,line in enumerate(row['台词']):
        need(plain(line,100) and re.match(r'^[^：\s]{1,6}：\S',line) and line==original[i],f'请核对第 {i+1} 句原话和说话人')
    for k in keys:
        if k!='台词':need(plain(row[k],120),k+' 内容或长度不合适')
    a,b=row['停顿'],row['抽掉']
    i=a.find(b)
    need(i>=0 and i==a.rfind(b) and (not i or a[i-1] in '。！？') and b[-1] in '。！？' and a!=b,'未找到唯一且完整的删句')
    need(a!=row['替换'],'没有换动作')
    print('四句一致，抽掉后读到',a.replace(b,''),'换条件后请自行复查动作和判断。')

if __name__=='__main__':
    if len(sys.argv)==1:
        page=Path(__file__).with_name('read.html').read_text(encoding='utf-8')
        rows=json.JSONDecoder().raw_decode(page.split('const built=',1)[1])[0]
        for r in rows:check(r,r['台词'])
    elif len(sys.argv)==3:
        check(json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig')),Path(sys.argv[1]).read_text(encoding='utf-8-sig').strip().splitlines())
    else:raise SystemExit('python3 check.py 原话.txt 回稿.json')

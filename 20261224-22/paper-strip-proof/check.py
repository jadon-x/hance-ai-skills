"""只核同一批条带是否用全、上下是否同步，不自动判断哪句是原句。"""
import json,re,sys
from pathlib import Path
def verify(obj):
 if type(obj)!=dict or set(obj)!=set(('strips','orders')):raise ValueError('只给 strips 和 orders')
 a=obj['strips'];o=obj['orders']
 if type(a)!=list or not 3<=len(a)<=10:raise ValueError('需要 3 到 10 条')
 ids='ABCDEFGHIJ'[:len(a)]
 for i,x in enumerate(a):
  if type(x)!=list or len(x)!=3 or x[0]!=ids[i]:raise ValueError('条带必须从 A 起顺排')
  if not all(isinstance(z,str) and 1<=len(z)<=3 and z.strip() and not re.search(r'[\x00-\x1f\x7f]',z) for z in x[1:]):
   raise ValueError('每格需要 1 到 3 个可见字')
 if type(o)!=list or len(o)!=2 or not all(isinstance(v,str) and sorted(v)==list(ids) for v in o) or o[0]==o[1]:
  raise ValueError('两种不同的完整顺序，每条一次')
 return [[''.join(a[ids.index(c)][k] for c in q) for k in (1,2)] for q in o]
if __name__=='__main__':
 try:
  raw=Path(sys.argv[1]).read_text(encoding='utf8') if len(sys.argv)>1 else '{"strips":[["A","去","明"],["B","东门","天"],["C","取件","早上"]],"orders":["ABC","ACB"]}'
  if len(raw.encode('utf-16-le'))>12000:raise ValueError('请检查输入长度')
  a,b=verify(json.loads(raw))
  print('第一种',*a,sep='\n');print('第二种',*b,sep='\n')
  print('下行完全相同，不能靠它区分。' if a[1]==b[1] else '下行有不同，还要核原稿。')
 except (OSError,ValueError,RecursionError) as e:sys.exit(str(e))

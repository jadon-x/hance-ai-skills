"""仅核对试验参数。实际遮挡在 read.html 的画布上比较。"""
import sys,json
from pathlib import Path
def check(p):
 limits={'x':(32,248),'gift':(135,193),'radius':(14,40)}
 if type(p)!=dict or set(p)!=set(limits):raise ValueError('只交 x、gift 和 radius')
 for k,(a,b) in limits.items():
  if type(p[k])!=int or not a<=p[k]<=b:raise ValueError(k+' 需要是 '+str(a)+' 到 '+str(b)+' 的整数')
 return p
if __name__=='__main__':
 try:
  raw=Path(sys.argv[1]).read_text(encoding='utf8') if len(sys.argv)>1 else '{"x":158,"gift":187,"radius":17}'
  if len(raw.encode('utf-16-le'))>1000:raise ValueError('请检查长度')
  print(json.dumps(check(json.loads(raw)),separators=(',',':')))
 except (ValueError,OSError,RecursionError) as error:sys.exit(str(error))

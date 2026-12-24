"""可选。检查 Skill 输出格式，不判断留言含义。python3 check.py [文件名]"""
from pathlib import Path
import json,re,sys
def check(data):
 if not isinstance(data,list) or not 1<=len(data)<=60:raise ValueError("需要 1 到 60 项")
 ids=set()
 for i,r in enumerate(data,1):
  valid=(isinstance(r,list) and len(r)==4
         and all(isinstance(s,str) and s.strip() and not re.search(r'[\x00-\x1f\x7f]',s) for s in r)
         and re.fullmatch(r'[A-Za-z0-9]{1,12}',r[0]) and r[0] not in ids
         and len(r[1])<=80 and r[2] in ('单穿','背包','敞衫','拉上','其他')
         and r[3] in ('买','不买','仅偏好','未知'))
  if not valid:raise ValueError('检查第 '+str(i)+' 条的编号、短摘、穿法和表态')
  ids.add(r[0])
 return len(ids)
if __name__=='__main__':
 try:
  if len(sys.argv)>1:
   t=Path(sys.argv[1]).read_text(encoding='utf8')
   if len(t.encode('utf-16-le'))>48000:raise ValueError('请分批核对')
   data=json.loads(t)
  else:data=[['1','背包会挡，我不买背印','背包','不买']]
  print('格式通过',check(data),'条，另核原句和表态。')
 except (ValueError,OSError,RecursionError) as e:sys.exit(str(e))

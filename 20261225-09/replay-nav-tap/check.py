"""离线核对导航数据，用等宽分格独立预测旧中心和靠边点所在的格子。"""
import json,sys,re
from pathlib import Path
def parse(s):
    if len(s)>600:raise ValueError("数据过长")
    data=json.loads(s)
    if type(data)!=dict or set(data)!={"old","next"}:raise ValueError("只需要 old 和 next")
    for row in data.values():
        if type(row)!=list or not 2<=len(row)<=5 or any(type(k)!=str or not re.fullmatch(r"[一-鿿]{1,4}",k) for k in row) or len(set(row))!=len(row):raise ValueError("每行二至五个不同的中文短名，每个一至四字")
    if len(set(data["old"]+data["next"]))>6:raise ValueError("最多六种名称")
    return data
def predict(old,new,i,part=5):
    k,edge=divmod((i*10+part)*len(new),10*len(old))
    return new[k] if edge else "分界"
if __name__=="__main__":
    try:
        r=parse(Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv)>1 else '{"old":["首页","发现","发布","订阅","我的"],"next":["首页","发现","发布","我的"]}')
        for i,k in enumerate(r["old"]): print(k,"由左到右",*[predict(r["old"],r["next"],i,j) for j in (2,5,8)])
    except (OSError,ValueError,RecursionError) as err:sys.exit(str(err))

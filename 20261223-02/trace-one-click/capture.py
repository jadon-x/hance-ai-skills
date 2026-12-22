"""只记录这份自编、纯虚构的同步示例。python3 -B capture.py 输出到标准输出。"""
from pathlib import Path
import sys, json
import card, names, notebook
modules=(card,names,notebook)
source={Path(m.__file__).name:Path(m.__file__).read_text(encoding="utf-8") for m in modules}
tracked={str(Path(m.__file__).resolve()) for m in modules}
records=[]
def request(tag, fresh):
    steps=[]
    def follow(frame,event,arg):
        code=frame.f_code
        if code.co_filename not in tracked: return None
        row=[Path(code.co_filename).name,code.co_name,frame.f_lineno,event]
        if event=="return":row.append(arg)
        if event=="call":row.append(dict(frame.f_locals))
        steps.append(row)
        return follow
    sys.settrace(follow)
    try:
        result=card.get_card(7, fresh)
    finally:
        sys.settrace(None)
    records.append(dict(id=tag,input={"uid":7,"fresh":fresh},events=steps,result=result))
request("A",False)
notebook.rename(7,"阿梨")
request("B",False)
request("C",True)
request("D",False)
print(json.dumps(dict(note="虚构名片。A 初次打开，随后将 profiles[7] 从小北改为阿梨。B 普通刷新，C 强制重读，D 再普通刷新。四次在同一进程连续完成。",scope="完整跟踪这三个文件内每次 get_card 的同步调用和返回。每行依次为文件、函数、行号、事件、可选参数或返回值。只代表这次本地运行。",source=source,requests=records),ensure_ascii=False,indent=2))

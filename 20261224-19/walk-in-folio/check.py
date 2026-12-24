"""在网页旁边运行 python3 check.py [lune.html]。只查文件结构，点开看稿仍需自己核对。"""
from pathlib import Path
from html.parser import HTMLParser
import sys,base64

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes={}
    def handle_starttag(self, tag, attrs):
        values=dict(attrs)
        key=values.get('id')
        if key:
            if key in self.nodes:
                raise ValueError('重复标记 '+key)
            self.nodes[key]=values

def check(file):
    doc=Page()
    doc.feed(Path(file).read_text(encoding='utf-8'))
    count=0
    for key in ['door','room','catalog','back','list','entry','save']:
        if key not in doc.nodes:
            raise ValueError('缺少 '+key)
    for k in ['bag','poster','menu']:
        for key in [k,'work'+k,'p'+k,'f'+k,'to'+k.title()]:
            if key not in doc.nodes:
                raise ValueError('缺少 '+key)
        item=doc.nodes['p'+k]
        data=item.get('src','')
        if not data and 'hidden' in item:
            continue
        if 'hidden' in item or not data.startswith(('data:image/png;base64,','data:image/jpeg;base64,')):
            raise ValueError('图片格式错误 '+k)
        raw=base64.b64decode(data.split(',',1)[1],validate=True)
        if len(raw)>2000000 or not raw.startswith((bytes([137,80,78,71,13,10,26,10]),bytes([255,216,255]))):
            raise ValueError('请检查图片 '+k)
        count+=1
    if count not in (0,3):
        raise ValueError('没有带齐三张图')
    print('入口齐全。'+('带有三张自选图。' if count else '使用内置示例。')+'请打开网页核对位置和内容。')

if __name__=='__main__':
    check(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('read.html'))

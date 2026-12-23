"""本机草稿演练。仅用于同一用户的本地目录，不能控制外部发送或识别冒名。"""
import json
import multiprocessing as mp
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

HOME = Path(__file__).resolve().parent / 'desk.sqlite3'

def act(path, op, ticket, version=None, who='', text=''):
    if not ticket.strip() or op not in ('new','claim','draft','revise','read'):
        raise ValueError('检查动作与单号')
    if op in ('claim','draft','revise') and (type(version) is not int or version < 1):
        raise ValueError('必须写明版次')
    if op in ('claim','draft') and not who.strip():
        raise ValueError('需要领取者')
    if op in ('new','draft','revise') and not text.strip():
        raise ValueError('内容不能为空')
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute('CREATE TABLE IF NOT EXISTS desk (id TEXT PRIMARY KEY, v INTEGER, brief TEXT, owner TEXT, draft TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS old (id TEXT, v INTEGER, brief TEXT, owner TEXT, draft TEXT, PRIMARY KEY(id,v))')
        changed = 0
        if op != 'read':
            with db:
                db.execute('BEGIN IMMEDIATE')
                if op == 'new':
                    c = db.execute('INSERT OR IGNORE INTO desk VALUES (?,1,?,NULL,NULL)',(ticket,text))
                if op == 'claim':
                    c = db.execute('UPDATE desk SET owner=? WHERE id=? AND v=? AND owner IS NULL',(who,ticket,version))
                if op == 'draft':
                    c = db.execute('UPDATE desk SET draft=? WHERE id=? AND v=? AND owner=? AND draft IS NULL',(text,ticket,version,who))
                if op == 'revise':
                    db.execute('INSERT INTO old SELECT * FROM desk WHERE id=? AND v=?',(ticket,version))
                    c = db.execute('UPDATE desk SET v=v+1,brief=?,owner=NULL,draft=NULL WHERE id=? AND v=?',(text,ticket,version))
                changed = c.rowcount
        row = db.execute('SELECT * FROM desk WHERE id=?',(ticket,)).fetchone()
        return dict(op=op,who=who,requested=version,changed=changed,row=dict(row) if row else None)
    finally:
        db.close()

def worker(path,who,pipe,signal):
    pipe.send(os.getpid())
    if not signal.wait(15):
        return
    pipe.send(act(path,'claim','K17',1,who))
    while True:
        args=pipe.recv()
        if args is None:
            break
        op,v,text=args
        pipe.send(act(path,op,'K17',v,who,text))

def demo(change='下午四点'):
    """两个独立进程参加同一轮，演示只用新建的临时库。"""
    ctx=mp.get_context('spawn')
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'trial.sqlite3'
        log=[act(path,'new','K17',text='下午三点')]
        event=ctx.Event()
        pipes={}
        processes=[]
        for name in '甲乙':
            p,c=ctx.Pipe()
            proc=ctx.Process(target=worker,args=(path,name,c,event))
            proc.start()
            c.close()
            pipes[name]=p
            processes.append(proc)
        try:
            ids={name:p.recv() for name,p in pipes.items()}
            event.set()
            answers=[p.recv() for p in pipes.values()]
            log.extend(answers)
            win,=[r['who'] for r in answers if r['changed']==1]
            other='乙' if win=='甲' else '甲'
            def run(name,op,v=None,t=''):
                pipes[name].send((op,v,t))
                log.append(pipes[name].recv())
            run(win,'draft',1,'下午三点可以来取。')
            run(other,'read')
            log.append(act(path,'revise','K17',1,text=change))
            run(win,'claim',2)
            run(win,'draft',1,'下午三点可以来取。')
            run(win,'draft',2,change+'可以来取。')
            run(other,'read')
            return dict(processes=ids,log=log)
        finally:
            for p in pipes.values():
                p.send(None)
                p.close()
            for proc in processes:
                proc.join(5)

def main(argv):
    if argv and argv[0]=='demo' and len(argv)<=2:
        return demo(*argv[1:])
    if len(argv)==3 and argv[0]=='new':
        return act(HOME,'new',argv[1],text=argv[2])
    if len(argv)==2 and argv[0]=='read':
        return act(HOME,*argv)
    if len(argv)==4 and argv[0]=='revise':
        return act(HOME,'revise',argv[1],int(argv[2]),text=argv[3])
    if (len(argv)==4 and argv[0]=='claim') or (len(argv)==5 and argv[0]=='draft'):
        return act(HOME,argv[0],argv[1],int(argv[2]),*argv[3:])
    raise SystemExit('python3 relay.py demo | new 单号 要求 | read 单号 | claim 单号 版次 名字 | draft 单号 版次 名字 草稿 | revise 单号 原版次 新要求')

if __name__=='__main__':
    print(json.dumps(main(sys.argv[1:]),ensure_ascii=False,indent=2))

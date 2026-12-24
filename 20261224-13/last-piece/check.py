"""One local SQLite file per experiment. No network, real orders or payments.
Run python3 check.py or python3 check.py --stock 3 --people 5.
The 'ordinary' branch is a deliberately incomplete example for comparison.
"""
import argparse
import json
import sqlite3
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

def setup(path,n):
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.executescript("""
            CREATE TABLE stock(n INTEGER NOT NULL CHECK(n>=0));
            CREATE TABLE orders(id INTEGER PRIMARY KEY, buyer TEXT NOT NULL, request TEXT NOT NULL);
            CREATE TABLE decisions(buyer TEXT, request TEXT, item TEXT NOT NULL, ticket INTEGER,
                                   PRIMARY KEY(buyer, request));
            """)
            db.execute('INSERT INTO stock VALUES(?)',(n,))

def audit(path):
    with closing(sqlite3.connect(path)) as db:
        return dict(left=db.execute('SELECT n FROM stock').fetchone()[0],
                    rows=[list(r) for r in db.execute('SELECT id,buyer,request FROM orders ORDER BY id')],
                    decisions=[list(r) for r in db.execute('SELECT buyer,request,item,ticket FROM decisions ORDER BY buyer,request')])

def book(path, buyer, request, gate=None, ordinary=False, fail='',item='蛋糕'):
    with closing(sqlite3.connect(path,timeout=12)) as db:
        seen=db.execute('SELECT n FROM stock').fetchone()[0]
        if gate is not None:
            gate.wait(timeout=12)  # All clients have seen the same number.
        view=dict(buyer=buyer,request=request,seen=seen,item=item)
        if ordinary:
            if seen<1:return dict(view,status='sold_out',ticket=None)
            with db:
                db.execute('UPDATE stock SET n=?',(seen-1,))
                num=db.execute('INSERT INTO orders(buyer,request) VALUES(?,?)',(buyer,request)).lastrowid
            return dict(view,status='confirmed',ticket=num)
        with db:
            db.execute('BEGIN IMMEDIATE')
            prior=db.execute('SELECT item,ticket FROM decisions WHERE buyer=? AND request=?',(buyer,request)).fetchone()
            if prior:
                if prior[0]!=item:return dict(view,status='different_item',ticket=None)
                return dict(view,status='repeat' if prior[1] else 'sold_out',ticket=prior[1])
            if item!='蛋糕':return dict(view,status='unknown_item',ticket=None)
            won=db.execute('UPDATE stock SET n=n-1 WHERE n>0').rowcount==1
            if won and fail=='before_order':raise InterruptedError('before_order')
            num=None
            if won:
                num=db.execute('INSERT INTO orders(buyer,request) VALUES(?,?)',(buyer,request)).lastrowid
            db.execute('INSERT INTO decisions VALUES(?,?,?,?)',(buyer,request,item,num))
            if fail=='before_commit':raise InterruptedError('before_commit')
        if fail=='after_commit':raise InterruptedError('after_commit')
        return dict(view,status='confirmed' if won else 'sold_out',ticket=num)

def trial(count,items,parallel=True,ordinary=False):
    with tempfile.TemporaryDirectory() as tmp:
        path=str(Path(tmp)/'store.db')
        setup(path,count)
        if parallel:
            gate=threading.Barrier(len(items))
            with ThreadPoolExecutor(max_workers=len(items)) as pool:
                replies=list(pool.map(lambda x:book(path,*x,gate=gate,ordinary=ordinary),items))
        else:replies=[book(path,*x,ordinary=ordinary) for x in items]
        return dict(start=count,replies=replies,**audit(path))

def reconnect(count,fail,new_key=False):
    with tempfile.TemporaryDirectory() as tmp:
        path=str(Path(tmp)/'store.db')
        setup(path,count)
        try:book(path,'小林','A',fail=fail)
        except InterruptedError as e:
            if str(e)!=fail:raise
        else:raise AssertionError("fault was not injected")
        midway=audit(path)
        reply=book(path,'小林','B' if new_key else 'A')
        return dict(start=count,stage=fail,midway=midway,replies=[reply],**audit(path))

def run(n=1,people=2):
    buyers=['小林','小周']+['顾客'+str(i) for i in range(3,people+1)]
    items=[(b,chr(65+i)) for i,b in enumerate(buyers)]
    return dict(serial=trial(n,items,False,True),ordinary=trial(n,items,True,True),
                fixed=trial(n,items),double=trial(2,[items[0],items[0]]),
                before=reconnect(1,'before_order'),before_commit=reconnect(1,'before_commit'),
                lost=reconnect(1,'after_commit'),same=reconnect(2,'after_commit'),
                new=reconnect(2,'after_commit',True))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='本地预约样例。人数与件数仅改变前三组，故障对照固定。')
    parser.add_argument('--stock',type=int,default=1,choices=range(1,11))
    parser.add_argument('--people',type=int,default=2,choices=range(2,13))
    args=parser.parse_args()
    print(json.dumps(run(args.stock,args.people),ensure_ascii=False,indent=2))

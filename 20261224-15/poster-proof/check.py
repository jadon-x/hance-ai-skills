"""Check flat colour pairs in the local poster example. No dependencies.
Run python3 check.py or python3 check.py '#FF681F' '#FFF9EF'.
The first value is the lettering, the second the surface just below it.
"""
import argparse
import re

def channel(c):
    t=c/255
    return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4

def brightness(h):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',h):
        raise ValueError('请填不透明纯色，例如 #FF681F')
    rgb=[channel(v) for v in bytes.fromhex(h[1:])]
    return sum(k*v for k,v in zip((.2126,.7152,.0722),rgb))

def measure(a,b):
    lo,hi=sorted([brightness(a),brightness(b)])
    return (hi+.05)/(lo+.05)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description='普通小字与实际底色，两组色码都要加引号')
    arg.add_argument('colors',nargs='*')
    c=arg.parse_args().colors
    if len(c) not in (0,2):arg.error('请提供文字、底色两个值，或者省略两者运行示例。')
    pairs=[c] if c else [(x,y) for x in ['#FF681F','#6437CC','#43D5A1'] for y in ['#FFF9EF','#191924']]+[('#FFF9EF','#FF681F'),('#191924','#FF681F')]
    for a,b in pairs:
        value=measure(a,b)
        print(a,b,format(value,'.5f'),'达到 4.5' if value>=4.5 else '未到 4.5')

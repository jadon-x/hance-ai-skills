"""Blender 5.3.1 | Gallery blockout. Use a blank scene in a new project.
Replace the text inside PLAN, never paste executable model output.
"""
from collections import deque
import bpy, math
from mathutils import Vector

PLAN = """
#########
#...G...#
#.......#
####.####
#.......#
#.......#
##.######
#...S...#
#########
"""
def parse(raw):
    a=[s.strip() for s in raw.splitlines() if s.strip()]
    if not 5<=len(a)<=17 or not 5<=len(a[0])<=17 or any(len(r)!=len(a[0]) for r in a):
        raise ValueError("需要宽高各 5 至 17 格的矩形")
    if set(''.join(a))-set('#.SG') or any(''.join(a).count(k)!=1 for k in 'SG'):
        raise ValueError("只用 # . S G，起点 S 与目标 G 各一个")
    if any(c!='#' for c in a[0]+a[-1]+''.join(r[0]+r[-1] for r in a)):
        raise ValueError("外圈要封好")
    cells={(x,y):c for y,r in enumerate(a) for x,c in enumerate(r) if c!='#'}
    s=next(p for p,c in cells.items() if c=='S')
    g=next(p for p,c in cells.items() if c=='G')
    back={s:None};q=deque([s])
    while q:
        x,y=q.popleft()
        for p in ((x,y-1),(x+1,y),(x-1,y),(x,y+1)):
            if p in cells and p not in back:
                back[p]=(x,y);q.append(p)
    if g not in back:raise ValueError("没有从起点到目标的路")
    if len(back)!=len(cells):raise ValueError("有无法到达的地板")
    path=[];p=g
    while p is not None:path.append(p);p=back[p]
    return a,s,g,path[::-1]

def point(c,z=0):
    return Vector((c[0]*2+1,-c[1]*2-1,z))
def targets(a):
    return {(x,y) for y,r in enumerate(a) for x,c in enumerate(r) if c=='#'}

def material(name,col):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1)
    return m
def geom(name,v,f,mat):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.materials.append(mat);m.update()
    return m
def box(name,dx,dy,b,t,mat):
    vs=[(x*dx,y*dy,z) for z in [b,t] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return geom(name,vs,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4)for i in range(4)],mat)
def prop(c,name,data,location):
    o=bpy.data.objects.new(name,data);c.objects.link(o);o.location=location;return o
def build(raw):
    a,s,g,path=parse(raw)
    c=bpy.data.collections.new('Gallery | '+str(len(a[0]))+' x '+str(len(a)))
    bpy.context.scene.collection.children.link(c)
    floor=box('Floor',len(a[0]),len(a),-.08,0,material('Slate',(.27,.31,.31)))
    prop(c,'Floor',floor,(len(a[0]),-len(a),0))
    m=box('2 m module',1,1,0,3.4,material('Limestone',(.80,.71,.57)))
    walls={p:prop(c,'Wall %02d %02d'%p,m,point(p))for p in sorted(targets(a))}
    v=[(.43*math.cos(i*math.pi/3),.43*math.sin(i*math.pi/3),1.66) for i in range(6)]+[(0,0,1.11),(0,0,2.07)]
    f=[face for i in range(6) for face in [(i,(i+1)%6,7),((i+1)%6,i,6)]]
    jewel=prop(c,'Gold | G',geom('Gem',v,f,material('Gold',(1.0,.53,.029))),point(g))
    prop(c,'Stand',box('Stand',.38,.38,0,.85,material('Stand',(.10,.23,.25))),point(g))
    lens=bpy.data.cameras.new('Start preview');lens.lens=19
    cam=prop(c,'Start | S',lens,point(s,1.55));cam.rotation_euler=(math.pi/2,0,0)
    lamp=bpy.data.lights.new('Test light','POINT');lamp.energy=1000
    prop(c,'Light',lamp,point(g,2.8))
    bpy.context.view_layer.update()
    return dict(collection=c,walls=walls,grid=a,player=s,target=g,path=path,camera=cam,gem=jewel)
def revise(state,raw):
    a,s,g,path=parse(raw)
    old=state['grid']
    if (s,g,len(a),len(a[0]))!=(state['player'],state['target'],len(old),len(old[0])):
        raise ValueError('改门时保持尺寸、S 与 G 不变')
    src=sorted(targets(old)-targets(a));dst=sorted(targets(a)-targets(old))
    if len(src)!=len(dst):raise ValueError("改门要保持相同墙量")
    walls=state['walls']
    for i,j in zip(src,dst):
        o=walls.pop(i);o.location=point(j);o.name='Wall %02d %02d'%j;walls[j]=o
    state.update(grid=a,path=path);bpy.context.view_layer.update()
    return list(zip(src,dst))

if __name__=='__main__':
    gallery=build(PLAN)
    print("Gallery ready",len(gallery['walls']),"walls | steps",len(gallery['path'])-1)

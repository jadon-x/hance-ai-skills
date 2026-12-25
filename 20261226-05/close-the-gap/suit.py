"""Blender 5.3.1. Run on a copy. Make a demo or stitch one upright, unrigged mesh.
Run in Object mode. Change MODE to 'COPY' to process the active mesh instead.
"""
MODE = "DEMO"
import bpy, bmesh, math
from math import sin, cos, pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Face generator returned by ChatGPT. The surrounding checks and scene are separate.
def patch(waist, left, right, seam):
    groups = (waist, left, right, seam)
    all_ids = sum((list(x) for x in groups), [])
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("四组编号不能重复")
    n, m = len(waist), len(left)
    if n < 4 or n % 2 or len(right) != m:
        raise ValueError("腰圈须为偶数边，两腿数量须相同")
    h = n // 2
    if len(seam) != m - h - 1:
        raise ValueError("接缝点数量不匹配")
    L = waist[:h+1] + seam
    R = [waist[0]] + list(reversed(waist[h+1:])) + [waist[h]] + seam
    if len(L) != m or len(R) != m:
        raise ValueError("边界数量不匹配")
    return ([(L[i], L[(i+1)%m], left[(i+1)%m], left[i])
             for i in range(m)] +
            [(R[(i+1)%m], R[i], right[i], right[(i+1)%m])
             for i in range(m)])

def sample(w=12,l=8,r=8):
    """One continuous-looking suit, initially three disconnected pieces."""
    vs=[]; fs=[]; tags=[]; rings=[]
    def ring(n,x,y,z,rx,ry,sgn=-1,start=0,cut=0):
        ids=[]
        for i in range(n):
            a=start+2*pi*i/n
            ids.append(len(vs))
            vs.append((x+sgn*rx*sin(a),y-ry*cos(a),z-cut*max(-sin(a),0)**3))
        return ids
    def span(a,b,tag):
        for i in range(len(a)):
            j=(i+1)%len(a); fs.append([a[i],a[j],b[j],b[i]]); tags.append(tag)
    def section(zs,n,sgn,x,top):
        prev=None
        for z,y,rx,ry,tag,cut in zs:
            a=ring(n,x,y,z,rx,ry,sgn,0 if top else -(n-w//2)*pi/n,cut)
            if prev:span(prev,a,tag)
            else:rings.append(a)
            prev=a
        fs.append(a);tags.append(tag)
    section([(2.54,0,1.04,.64,0,0),(2.65,0,1.045,.65,0,0),(2.69,0,1.08,.68,1,0),(2.88,0,1.08,.68,1,0),(2.92,0,1.02,.62,0,0),(3.35,0,1.11,.70,0,0),(3.74,.03,1.05,.64,0,0),(3.96,.035,.72,.52,0,0),(4.01,.035,.69,.5,1,0),(4.13,.035,.69,.5,2,0)],w,-1,0,True)
    for side,n in [(-1,l),(1,r)]:
        section([(2.16,0,.51,.52,0,.28),(1.70,0,.485,.5,0,.03),(1.36,-.025,.46,.47,0,0),(1.28,-.03,.47,.48,2,0),(1.11,-.03,.47,.48,2,0),(.96,0,.445,.45,0,0),(.69,0,.43,.435,0,0),(.65,0,.475,.49,1,0),(.43,-.05,.5,.54,1,0),(.31,-.21,.52,.72,1,0),(.12,-.21,.525,.745,1,0),(0,-.21,.54,.75,3,0)],n,side,side*.585,False)
    return vs,fs,tags,rings

def make(w=12,l=8,r=8):
    vs,fs,tags,rings=sample(w,l,r)
    mesh=bpy.data.meshes.new("Suit practice")
    mesh.from_pydata(vs,[],fs)
    for title,c in [('Azure',(.1,.5,.77)),('Boot',(.045,.109,.206)),('Bone',(.90,.88,.74)),('Sole',(.07,.07,.08))]:
        mat=bpy.data.materials.new(title);mat.diffuse_color=(*c,1);mesh.materials.append(mat)
    for f,t in zip(mesh.polygons,tags): f.material_index=t
    b=bmesh.new(); b.from_mesh(mesh);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(mesh);b.free()
    obj=bpy.data.objects.new('Suit | 3 openings',mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def loops(b):
    b.verts.ensure_lookup_table(); b.verts.index_update()
    edges=[e for e in b.edges if e.is_boundary]
    if any(not (e.is_manifold or e.is_boundary) for e in b.edges):raise ValueError("有悬空边或共用超过两面的边")
    if any(not v.link_faces for v in b.verts):raise ValueError("有孤立的点")
    pool={v for e in edges for v in e.verts}; out=[]
    while pool:
        seed=min(pool,key=lambda v:v.index);p=None; v=seed;idx=[]
        while v in pool:
            ns=[e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(ns)!=2: raise ValueError("开口不成圈")
            pool.remove(v);idx.append(v.index)
            p,v=v,next(x for x in ns if x!=p)
        if v!=seed:raise ValueError("开口交叉")
        out.append(idx)
    return out

def bad_contacts(b):
    t=BVHTree.FromBMesh(b)
    b.faces.ensure_lookup_table();b.faces.index_update()
    return [(a,c) for a,c in t.overlap(t) if a<c and not set(b.faces[a].verts).intersection(b.faces[c].verts)]

def components(b):
    remaining=set(b.verts);count=0
    while remaining:
        count+=1;queue=[remaining.pop()]
        while queue:
            v=queue.pop()
            for e in v.link_edges:
                u=e.other_vert(v)
                if u in remaining:remaining.remove(u);queue.append(u)
    return count

def order(b):
    if len(b.faces)>100000 or components(b)!=3:raise ValueError("需三片分离网格，最多十万面")
    rings=loops(b)
    if len(rings)!=3:raise ValueError("需要单独的躯干和两条腿，只有三个敞口")
    def pt(i):return b.verts[i].co
    def mid(a):return sum([pt(i) for i in a], Vector())/len(a)
    w=max(rings,key=lambda r:mid(r).z);rings.remove(w)
    l,r=sorted(rings,key=lambda a:mid(a).x)
    n=len(l);h=len(w)//2;k=n-h
    if n!=len(r) or len(w)%2 or not 2<=k<=4 or h<4 or n>48:raise ValueError("仅支持偶数腰圈，两腿等边，每条腿比半腰多 2 至 4 边，半腰至少 4 边，单腿至多 48 边")
    if not max(pt(i).z for i in l+r)<min(pt(i).z for i in w):raise ValueError("请先把腰口置于两腿正上方")
    C=mid(w)
    if not max(pt(i).x for i in l)<C.x<min(pt(i).x for i in r):raise ValueError("左右腿应分居中线两侧")
    start=min(range(len(w)),key=lambda j:pt(w[j]).y)
    w=w[start:]+w[:start]
    if pt(w[1]).x>pt(w[-1]).x:w=w[:1]+w[1:][::-1]
    if max(abs(pt(i).x-C.x) for i in (w[0],w[h]))>(mid(r).x-mid(l).x)*.09 or pt(w[h]).y<C.y:raise ValueError("腰口前后正中要各有一个点，朝向 -Y")
    # Fit the outer arc first. This is a geometric estimate, not a rig test.
    def align(a,q,sgn):
        best=None
        for u in [a,a[::-1]]:
            for j in range(n):
                v=u[j:]+u[:j]
                if (pt(v[h//2]).x-mid(a).x)*sgn<=0 or pt(v[0]).y>=pt(v[h]).y:continue
                score=sum((pt(v[i])-pt(q[i])).xy.length_squared for i in range(h+1))
                if best is None or score<best[0]:best=(score,v)
        if not best:raise ValueError("未辨认外侧边")
        return best[1]
    return w,align(l,w[:h+1],-1),align(r,[w[0]]+w[:h:-1]+[w[h]],1)

def plan(b):
    w,l,r=order(b);h=len(w)//2
    seam=[]
    for i in range(h+1,len(l)):
        u,v=[b.verts[q[i]].co for q in [l,r]]
        z=(u+v)/2
        z.z+=.30*(min(b.verts[w[0]].co.z,b.verts[w[h]].co.z)-z.z)
        a=b.verts.new(z);seam.append(a)
        b.verts.index_update();b.verts.ensure_lookup_table()
    return w,l,r,[a.index for a in seam]

def stitch(obj):
    if obj.type!='MESH' or obj.mode!='OBJECT' or obj.data.shape_keys or obj.modifiers or obj.parent or obj.vertex_groups or obj.animation_data or obj.constraints:
        raise ValueError("只接受无绑定、无形态键、无父级、无修改器和动画的静态网格副本")
    if any(abs(s-1)>1e-5 for s in obj.scale) or obj.matrix_world.to_quaternion().angle>1e-4: raise ValueError("请先在副本上应用旋转与缩放")
    b=bmesh.new()
    try:
        b.from_mesh(obj.data); count=len(b.faces)
        w,l,r,s=plan(b)
        new=patch(w,l,r,s)
        for f in new:
            a=b.faces.new([b.verts[i] for i in f]);a.material_index=len(obj.data.materials)
        bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
        if any(not e.is_manifold or not e.is_contiguous for e in b.edges) or any(not v.is_manifold for v in b.verts) or any(f.calc_area()<1e-10 for f in b.faces) or bad_contacts(b):
            raise ValueError("有破面、朝向异常或不相邻的面碰撞，保留原样")
        if components(b)!=1 or len(b.verts)-len(b.edges)+len(b.faces)!=2:raise ValueError("不符合单层封闭样衣条件")
        mesh=obj.data.copy();mat=bpy.data.materials.new("Bridge | coral")
        mat.diffuse_color=(.99,.27,.07,1);mesh.materials.append(mat)
        b.to_mesh(mesh);mesh.update()
        out=bpy.data.objects.new("Suit | check seams",mesh)
        out.location=obj.location.copy();out.location.x+=obj.dimensions.x*1.35
        bpy.context.collection.objects.link(out)
        print("BRIDGE",len(w),len(l),len(r),"interior",len(s),"new quads",len(new))
        return out,(w,l,r,s,new)
    finally:b.free()

def bind_demo(obj,soft=.62):
    """One left hip. Only for this practice suit, not for anyone else's rig."""
    arm=bpy.data.armatures.new("Hip test")
    rig=bpy.data.objects.new("Trial | lift",arm)
    rig.location=obj.location.copy()
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bone=arm.edit_bones.new("Lift")
        bone.head=(-.585,0,2.20);bone.tail=(-.585,0,.30)
        base=arm.edit_bones.new("Hold")
        base.head=(0,0,2.54);base.tail=(0,0,3.74)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    g=obj.vertex_groups.new(name="Lift");hold=obj.vertex_groups.new(name="Hold")
    for v in obj.data.vertices:
        # Three sample rings at the left hip have less influence at the join.
        x,y,z=v.co
        t=(1 if z<1.75 else soft) if x<-.02 and z<2.30 else 0
        if t:g.add([v.index],t,'REPLACE')
        if t<1:hold.add([v.index],1-t,'REPLACE')
    mod=obj.modifiers.new("Lift test",'ARMATURE');mod.object=rig
    pose=rig.pose.bones["Lift"];pose.rotation_mode='XYZ'
    return pose

def lift(pose,angle):
    pose.rotation_euler.x=-math.radians(angle)
    bpy.context.view_layer.update()

if __name__=='__main__':
    if bpy.context.mode!='OBJECT':raise ValueError("请先切回物体模式")
    if MODE in ('DEMO','POSE'):obj=make()
    elif MODE=='COPY' and bpy.context.active_object:obj=bpy.context.active_object
    else:raise ValueError("选中单个物体")
    out,report=stitch(obj)
    if MODE=='POSE':
        pose=bind_demo(out)
        for frame,angle in ((1,0),(25,24),(73,72),(97,0)):
            lift(pose,angle);pose.keyframe_insert(data_path="rotation_euler",frame=frame)
        print("第 1 帧站立，25 帧抬起 24 度，73 帧抬起 72 度。只给样衣左腿做了测试。")
    print("对照保留在原位，接好的副本在右边。请检查立体形状，新面的 UV 和权重需要另做。")

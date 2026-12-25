"""在当前相机两侧移动矩形白色灯板。只在工作副本运行。"""
import bpy
from math import sin,cos,radians,isfinite
from mathutils import Vector

def inspect_target():
    scene=bpy.context.scene
    cam=scene.camera
    target=bpy.context.view_layer.objects.active
    if scene.render.engine!='CYCLES':
        raise ValueError('请先在工作副本中使用 Cycles。')
    if not cam or cam.data.type!='PERSP':
        raise ValueError('请先设置透视相机。')
    if not target or target.type!='MESH' or target.mode!='OBJECT':
        raise ValueError('请在物体模式下选中单个直立的产品外壳。')
    if target.library or target.hide_render:
        raise ValueError('请使用本地且可渲染的物体。')
    box=[target.matrix_world @ Vector(b) for b in target.bound_box]
    mid=sum(box,Vector())/8
    height=max(v.z for v in box)-min(v.z for v in box)
    rad=max((v-mid).xy.length for v in box)
    delta=cam.matrix_world.translation-mid
    if min(height,rad)<1e-5 or not isfinite(height+rad):
        raise ValueError('物体没有可用的高度或宽度。')
    if delta.xy.length<rad*1.2:
        raise ValueError('相机过近或接近顶视，请换成侧前方视角。')
    if height<rad*.5:
        raise ValueError('物体太平，不能把这套摆法用于俯拍。')
    return scene,cam,target,mid,height,rad,delta

def place(angle=-62, strength=1.0):
    if not -85<=angle<=85 or not 0.05<=strength<=4:
        raise ValueError('角度限于 -85 至 85 度，亮度系数限于 0.05 至 4。')
    scene,cam,target,mid,h,r,delta=inspect_target()
    toward=Vector((delta.x,delta.y,0)).normalized()
    right=Vector((-toward.y,toward.x,0))
    u=radians(angle)
    dist=max(2.35*r,h*1.14)
    pos=mid+(toward*cos(u)+right*sin(u))*dist
    pos.z-=min(h*.57,max(-h*.57,dist*delta.z/delta.xy.length))
    name='Strip test / '+target.name[:34]
    panel=bpy.data.objects.get(name)
    if panel is not None:
        if panel.type!='LIGHT' or panel.get('studio_strip')!=1 or panel.data.users!=1 or panel.name not in scene.objects or len(panel.users_scene)!=1:
            raise ValueError('同名对象已存在，未更改。')
    else:
        lamp=bpy.data.lights.new(name,type='AREA')
        panel=bpy.data.objects.new(name,lamp)
        scene.collection.objects.link(panel)
        panel['studio_strip']=1
    panel.location=pos
    panel.rotation_euler=Vector((mid.x-pos.x,mid.y-pos.y,0)).to_track_quat('-Z','Y').to_euler()
    lamp=panel.data
    lamp.shape='RECTANGLE'
    lamp.size=dist*.39
    lamp.size_y=h*1.94
    lamp.energy=dist*dist*16*strength
    lamp.color=(1,1,1)
    return panel

if __name__=='__main__':
    print(place(-62).name)

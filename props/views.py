from pathlib import Path
import bpy
from mathutils import Vector
exec(Path('build_props.py').read_text().split('dims={}')[0])
p=Path('turnarounds');p.mkdir(exist_ok=True)
for i,n in enumerate(('box','bucket','bale','basket'),1):
 ID=f'HOBJ-{i:03d}'
 bpy.ops.wm.open_mainfile(filepath=str(Path(ID+'.blend').resolve()))
 palette()
 sc=bpy.context.scene
 target=Vector((0,0,(.13,.11,.19,.12)[i-1]))
 render_scene(sc,n,target.z)
 sc.render.resolution_x=440;sc.render.resolution_y=330;sc.cycles.samples=12
 floor=bpy.data.objects['撮影床'];cam=sc.camera
 for tag,offset in [('back',(-.5,.9,.56)),('side',(.9,-.01,.24)),('top',(0,-.03,.9)),('bottom',(0,-.03,-.9)),('exploded',(.85,-1,.72))]:
  cam.location=target+Vector(offset);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  floor.hide_render=tag in ('bottom','exploded')
  if tag=='exploded':
   bpy.context.view_layer.update()
   for o in sc.objects:
    if o.parent is None or o.type!='MESH':continue
    local=Vector((0,0,0))
    for pt in o.bound_box:local+=Vector(pt)/8
    center=o.matrix_world@local
    delta=(center-target)*.34
    if '蓋' in o.name or '口縁' in o.name:delta.z+=.09
    if '底' in o.name:delta.z-=.032
    if '箍' in o.name or '縄' in o.name:delta.z+=.055
    if '藁の筋' in o.name or '端面' in o.name:delta*=.53
    o.location+=delta
  sc.render.filepath=str((p/(ID+'-'+tag+'.png')).resolve());bpy.ops.render.render(write_still=True)

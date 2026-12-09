"""Exhibition meshes in metres. Dimensions are artistic estimates, not excavation measurements."""
import bpy, math, random
from mathutils import Vector
from pathlib import Path
from math import pi,sin,cos
P=Path(__file__).resolve().parent
def mat(n,c,r=.85,m=0):
 a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True;b=a.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m;return a
def mesh(n,v,f,m):
 g=bpy.data.meshes.new(n);g.from_pydata(v,[],f);g.update();o=bpy.data.objects.new(n,g);bpy.context.collection.objects.link(o);o.data.materials.append(m)
 for face in g.polygons:face.use_smooth=True
 return o
def turn(n,profile,m,N,ox=0,oy=0,ruff=0):
 v=[(ox+(r+ruff*sin(3*a+z*7))*cos(a),oy+(r+ruff*sin(3*a+z*7))*sin(a),z) for r,z in profile for a in [i*2*pi/N for i in range(N)]]
 f=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(len(profile)-1) for i in range(N)]
 f.extend([tuple(range(N-1,-1,-1)),tuple((len(profile)-1)*N+i for i in range(N))]);return mesh(n,v,f,m)
def tube(n,pts,r,m,N):
 cr=bpy.data.curves.new(n,'CURVE');cr.dimensions='3D';cr.resolution_u=3;cr.bevel_depth=r;cr.bevel_resolution=2 if N>24 else 0;cr.use_fill_caps=True;s=cr.splines.new('POLY');s.points.add(len(pts)-1)
 for p,(x,y,z) in zip(s.points,pts):p.co=(x,y,z,1)
 o=bpy.data.objects.new(n,cr);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
def loop(n,r,z,w,m,N,x=0,y=0):return tube(n,[(x+r*cos(i*2*pi/N),y+r*sin(i*2*pi/N),z) for i in range(N+1)],w,m,N)
def beam(n,a,b,w,m,N):return tube(n,[a,b],w,m,N)
def build(k,N):
 bpy.ops.wm.read_factory_settings(use_empty=True);random.seed(317)
 clay=mat('焼成土・参考',(.34,.117,.051)); dark=mat('煤色',(.069,.049,.036)); wood=mat('木肌・参考',(.28,.135,.058)); bind=mat('縄・参考',(.44,.28,.12)); flax=mat('藁・参考',(.55,.38,.17))
 if k=='pot':
  turn('煮炊き容器：内面も造形',[(.015,0),(.14,.012),(.196,.056),(.233,.13),(.25,.188),(.247,.205),(.234,.208),(.229,.185),(.215,.12),(.174,.06),(.13,.032),(.014,.027)],dark,N,ruff=.001)
  loop('鍔',.235,.177,.008,dark,N)
 elif k=='jar':
  turn('甕：開口・肩・胴',[(.01,0),(.11,0),(.144,.024),(.206,.115),(.217,.204),(.199,.29),(.147,.355),(.103,.376),(.101,.412),(.117,.423),(.119,.439),(.1,.441),(.086,.431),(.089,.383),(.133,.348),(.185,.284),(.203,.202),(.19,.12),(.134,.04),(.01,.024)],clay,N,ruff=.002)
  for z,r in [(.346,.154),(.35,.151),(.355,.146)]:loop('轆轤の筋・参考',r,z,.0015,dark,N)
 elif k=='mortar':
  turn('臼',[(.015,0),(.16,0),(.175,.019),(.179,.105),(.174,.18),(.192,.25),(.19,.288),(.153,.288),(.147,.264),(.13,.221),(.083,.191),(.011,.19)],wood,N,ruff=.002)
  turn('立てて展示した杵',[(.018,0),(.052,.009),(.056,.054),(.042,.102),(.022,.147),(.021,.40),(.026,.434),(.014,.45)],wood,N,ox=.27)
  for i in range(N//3): 
   a=i*2*pi/(N//3);tube('縦の木目',[(r*cos(a+.015*sin(z*23)),r*sin(a+.015*sin(z*23)),z) for r,z in [(.177,.06),(.18,.115),(.176,.18),(.19,.235)]],.0007,bind,N)
 elif k=='sandal':
  for side in [-.075,.075]:
   for j in range(N//3):
    y=-.13+j*.26/(N//3-1);w=.036*max(.28,(1-(y/.147)**2)**.5)
    tube('藁の横編み',[(side-w+2*w*i/8,y,.008+.002*cos(i*pi)) for i in range(9)],.004,flax,N)
   for dx in [-.015,.015]:
    tube('鼻緒・参考',[(side+dx,-.067,.014),(side+2*dx,.004,.043),(side+dx*.24,.082,.05),(side,.098,.013)],.005,bind,N)
 elif k=='rainwear':
  turn('笠・後世形態を比較',[(.005,.205),(.04,.2),(.124,.152),(.21,.08),(.255,.032),(.259,.025),(.245,.025),(.197,.068),(.118,.139),(.039,.191),(.005,.195)],flax,N,ox=-.12)
  for i in range(N//2):
   a=2*pi*i/(N//2);tube('笠の編目',[(r*cos(a)-.12,r*sin(a),z) for r,z in [(.035,.201),(.123,.154),(.210,.083),(.255,.032)]],.0016,bind,N)
  for i in range(N):
   x=.14+i*.32/(N-1);j=random.uniform(-.009,.009);tube('畳んだ蓑・藁',[(x*.83+.07,.05,.082),(x,-.04,.039),(x+j,-.19,.013+abs(j))],.008,flax,N)
  beam('束ね縄',(.18,-.047,.058),(.46,-.047,.058),.006,bind,N)
 else:
  for x in [-.132,.132]:
   tube('曲げた縦木',[(x,0,.012),(x,0,.26),(x,.025,.53),(x,.045,.60)],.015,wood,N)
   tube('背負い紐：展示仮説',[(x,.02,.53),(x,-.10,.38),(x,-.083,.21),(x,0,.16)],.008,bind,N)
   tube('足と荷台',[(x,0,.013),(x,.22,.013),(x,.208,.149),(x,.012,.149)],.012,wood,N)
  for z in [.16,.31,.45,.56]:beam('横木',(-.145,.02,z),(.145,.02,z),.012,wood,N)
  for x in [-.085,-.043,0,.043,.085]:beam('荷台編み',(x,.012,.151),(x,.205,.151),.005,bind,N)
 bpy.context.scene.unit_settings.system='METRIC'
 # Normalize each asset to Y-up exported floor, using evaluated curves and meshes.
 bpy.context.view_layer.update(); dep=bpy.context.evaluated_depsgraph_get()
 ground=float('inf')
 for o in bpy.context.scene.objects:
  ev=o.evaluated_get(dep); me=ev.to_mesh();ground=min(ground,min((o.matrix_world @ v.co).z for v in me.vertices));ev.to_mesh_clear()
 for o in bpy.context.scene.objects:o.location.z-=ground
 if N==48:bpy.ops.wm.save_as_mainfile(filepath=str(P/'editing'/f'W3-{k}.blend'))
 bpy.ops.export_scene.gltf(filepath=str(P/'assets'/f'W3-{k}-'+Path('x'))) if False else None
 bpy.ops.export_scene.gltf(filepath=str(P/'assets'/f"W3-{k}-{'display' if N==48 else 'light'}.glb"),export_format='GLB')
for k in ['pot','jar','mortar','sandal','rainwear','frame']:
 for N in [48,20]:build(k,N)

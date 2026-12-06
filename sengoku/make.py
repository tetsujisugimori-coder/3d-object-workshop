"""Blender 4.3: blender -b -t 6 -P sengoku/make.py -- OUTPUT."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.render.fps=24
sc.frame_start=1;sc.frame_end=73
def mat(n,c,r=.72,t=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r
 if t:
  tex=m.node_tree.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=168
  b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.24;b.inputs['Distance'].default_value=t
  m.node_tree.links.new(tex.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
 return m
cloth=mat('未染め風布（推定）',(.55,.455,.31),.8,.0007);edge=mat('折り縁',(.43,.344,.226),.82,.0007)
ink=mat('紋の交換用顔料',(.054,.033,.021),.84,.0003);wood=mat('竹・木の参考材質',(.125,.065,.024),.46,.001)
worn=mat('節と継ぎ',(.084,.04,.018),.51);cord=mat('生成色の取付布',(.56,.39,.21),.83,.001)
base=mat('展示用取付台（架空）',(.105,.117,.116),.8);ground=mat('撮影背景',(.16,.183,.177),.75)
def mesh(n,vs,fs,m,c):
 d=bpy.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();o=bpy.data.objects.new(n,d);c.objects.link(o);d.materials.append(m)
 for p in d.polygons:p.use_smooth=True
 return o
def cyl(n,start,end,ra,rb,m,c,seg):
 a,b=Vector(start),Vector(end);dir=b-a
 bpy.ops.mesh.primitive_cone_add(vertices=seg,radius1=ra,radius2=rb,depth=dir.length,location=(a+b)/2)
 o=bpy.context.object;o.name=n;o.rotation_euler=dir.to_track_quat('Z','Y').to_euler()
 for old in list(o.users_collection):old.objects.unlink(o)
 c.objects.link(o);o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=len(f.vertices)<8
 return o
def point(x,z,y,c,wind):
 W,H,T,R,dx=c
 u=max(0,min(1,(x-dx-.048)/W));v=max(0,min(1,(T-z)/H))
 return x-(.009+.025*wind)*u*u*v, y+.035*u*v*sin(2*pi*(u*.6-v*.45))+.100*wind*u*v*sin(2*pi*(.4+u*.67-v*.52)),z-(.023+.013*wind)*u*u*v
def dynamic(n,raw,fs,m,c,p,morph):
 o=mesh(n,[point(x,z,y,p,0) for x,y,z in raw],fs,m,c)
 if morph:
  o.shape_key_add(name='無風・自重近似')
  for name,a in [('Breeze',.50),('Gust',1.0)]:
   key=o.shape_key_add(name=name)
   for k,(x,y,z) in zip(key.data,raw): k.co=point(x,z,y,p,a)
 return o
def grid(n,rect,nx,nz,y,m,c,p,morph):
 a,b,d,e=rect
 raw=[(a+(b-a)*i/nx,y,d+(e-d)*j/nz) for j in range(nz+1) for i in range(nx+1)]
 fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]
 return dynamic(n,raw,fs,m,c,p,morph)
def elliptical(cx,cz,rx,rz,n=14,rot=0):
 return [(cx+rx*cos(a)*cos(rot)-rz*sin(a)*sin(rot),cz+rx*cos(a)*sin(rot)+rz*sin(a)*cos(rot)) for a in (2*pi*i/n for i in range(n))]
def glyph_polys(design):
 if design=='hojo':
  return [[(x-.48,z),(x+.48,z),(x,z+.82)] for x,z in [(-.505,-.53),(.505,-.53),(0,.34)]]
 polys=[]
 for rot in [-.81,0,.81]:
  polys.append(elliptical(.43*sin(rot),-.37,.195,.58,18,-rot))
 for i,(x,num) in enumerate([(-.53,5),(0,7),(.53,5)]):
  top=.98 if i==1 else .73
  polys.append(elliptical(x,.36,.039,(top-.28)/2,12))
  polys.append(elliptical(x,top,.052,.051,12))
  for j in range(1,(num+1)//2):
   for s in (-1,1):
    polys.append(elliptical(x+.096*s,top-j*.128,.064,.048,10,s*.4))
 return polys
def mark(kind,design,c,p,morph):
 W,H,T,R,dx=p;cx=dx+.048+.49*W;cz=T-.37*H;s=min(W*.33,H*.19)
 raw=[];faces=[]
 for sign in [-1,1]:
  for poly in glyph_polys(design):
   mid=tuple(sum(x[i] for x in poly)/len(poly) for i in range(2))
   n=5 if max(max(q[i] for q in poly)-min(q[i] for q in poly) for i in range(2))>.24 else 1
   for a,b in zip(poly,poly[1:]+poly[:1]):
    ids={}
    for i in range(n+1):
     for j in range(n+1-i):
      ids[i,j]=len(raw)
      x=mid[0]+i/n*(a[0]-mid[0])+j/n*(b[0]-mid[0])
      z=mid[1]+i/n*(a[1]-mid[1])+j/n*(b[1]-mid[1])
      raw.append((cx+s*x,.0022*sign,cz+s*z))
    for i in range(n):
     for j in range(n-i):
      faces.append((ids[i,j],ids[i+1,j],ids[i,j+1])[::sign])
      if i+j<n-1:faces.append((ids[i+1,j],ids[i+1,j+1],ids[i,j+1])[::sign])
 return dynamic(kind+'_mark_'+design,raw,faces,ink,c,p,morph)
def tie(c,n,origin,a,b,r,seg,m):
 raw=[];f=[]
 for i in range(seg):
  a0=2*pi*i/seg
  for j in range(6):
   q=2*pi*j/6
   raw.append(Vector(origin)+Vector(a)*(cos(a0)*(1+r*cos(q)))+Vector(b)*(sin(a0)*(1+r*cos(q)))+Vector((0,.014*sin(q),0)))
 for i in range(seg):
  for j in range(6):f.append((i*6+j,i*6+(j+1)%6,((i+1)%seg)*6+(j+1)%6,((i+1)%seg)*6+j))
 return mesh(n,raw,f,m,c)
P={'nobori':(.70,1.76,2.70,.031),'sashimono':(.34,.85,1.05,.018)}
def design(kind,dx=0,lite=False):
 W,H,T,R=P[kind];p=(W,H,T,R,dx); c=bpy.data.collections.new(kind+('_lite' if lite else ''));sc.collection.children.link(c)
 x=dx+.048;z=T-H;nx,nz=(10,18) if lite else (26,54)
 grid(kind+'_cloth',(x,x+W,z,T),nx,nz,0,cloth,c,p,not lite)
 for j,(a,b,d,e,n1,n2) in enumerate([(x,x+W,z,z+.016,nx,2),(x,x+W,T-.016,T,nx,2),(x,x+.013,z+.016,T-.016,2,nz),(x+W-.013,x+W,z+.016,T-.016,2,nz)]):
  for side in [-1,1]:grid(f'{kind}_hem_{j}_{side}',(a,b,d,e),n1,n2,side*.001,edge,c,p,not lite)
 if not lite:
  for d in ('hojo','toyotomi'):mark(kind,d,c,p,True)
 cyl(kind+'_pole',(dx,0,-.28 if kind=='sashimono' else 0),(dx,0,T+.11),R,R*.68,wood,c,12 if lite else 28)
 cyl(kind+'_crosspiece',(dx-.033,0,T+.034),(x+W+.033,0,T+.034),R*.56,R*.43,wood,c,12 if lite else 24)
 for i,z0 in enumerate([T*.32,T*.66,T+.013]):
  cyl(f'{kind}_pole_joint_{i}',(dx,0,z0-.008),(dx,0,z0+.008),R*.90,R*.89,worn,c,12 if lite else 24)
 for i in range(4):
  z0=T-.075-(H-.15)*i/3
  tie(c,f'{kind}_side_tie_{i}',(dx+.019,0,z0),(.039,0,0),(0,.026,0),.102,12 if lite else 24,cord)
  a=dx+.12+(W-.124)*i/3
  # Vertical loop around the head bar; center portion reaches the cloth border.
  tie(c,f'{kind}_head_tie_{i}',(a,0,T+.018),(0,0,.024),(0,.020,0),.126,12 if lite else 24,cord)
 return c
def select(c):
 bpy.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 return list(c.objects)
def export(c,file):
 select(c);bpy.ops.export_scene.gltf(filepath=str(file),use_selection=True,export_yup=True,export_animations=False,export_materials='EXPORT')
def emit(kind):
 c=design(kind);export(c,out/(kind+'.glb'))
 q=design(kind,lite=True);export(q,out/(kind+'-lite.glb'))
 for o in list(q.objects):bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(q)
 # Isolate editable model; no studio support or camera exported.
 sc.frame_set(1)
 for o in c.objects:
  if '_mark_' in o.name:o.hide_set(True);o.hide_render=True
 bpy.ops.wm.save_as_mainfile(filepath=str(out/(kind+'.blend')))
 for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(c)
for k in P:emit(k)
screen=bpy.data.collections.new('撮影ステージ');sc.collection.children.link(screen)
def configure():
 sc.render.engine='CYCLES';sc.cycles.samples=20;sc.cycles.use_denoising=False
 sc.render.resolution_x=1440;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=88
 sc.world=bpy.data.worlds.new('撮影の環境光');sc.world.color=(.24,.24,.24)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.008));bpy.context.object.data.materials.append(ground)
 for p,w,s,col in [((2,-5,7),1600,5,(1,.88,.73)),((1,4,4),1050,4,(.76,.86,1)),((-4,-2,3),550,3,(.86,.95,1))]:
  bpy.ops.object.light_add(type='AREA',location=p);o=bpy.context.object;o.data.energy=w;o.data.shape='DISK';o.data.size=s;o.data.color=col
  o.rotation_euler=(Vector((.6,0,1.2))-o.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add();sc.camera=bpy.context.object;sc.camera.data.type='ORTHO'
def render(name,target,camera,scale):
 sc.camera.location=Vector(target)+Vector(camera)
 sc.camera.rotation_euler=(Vector(target)-sc.camera.location).to_track_quat('-Z','Y').to_euler()
 sc.camera.data.ortho_scale=scale;sc.render.filepath=str(out/(name+'.jpg'));bpy.ops.render.render(write_still=True)
def crest(c,d):
 for o in c.objects:
  if '_mark_' in o.name:o.hide_render=(not o.name.endswith(d))
configure()
a=design('nobori',-.64);b=design('sashimono',.62)
cyl('展示台A',(-.64,0,0),(-.64,0,.065),.16,.14,base,screen,44)
cyl('展示台B',(.62,0,0),(.62,0,.055),.13,.115,base,screen,36)
# Gallery staging uses a vertical taller support for the sashimono scale comparison.
for o in b.objects:o.location.z+=.66
cyl('装着位置比較用の展示支柱',(.62,0,.05),(.62,0,.40),.039,.028,base,screen,24)
crest(a,'none');crest(b,'none');render('plain',(.17,0,1.39),(3,-8,2.15),4.02)
crest(a,'hojo');crest(b,'toyotomi');render('crest',(.17,0,1.39),(2,-8,1.5),4.02)
render('rear',(.17,0,1.39),(-2,8,1.7),4.02)
render('detail',(-.30,0,2.57),(1.4,-4,1.15),1.0)
for o in a.objects:
 if '_cloth' in o.name or '_hem_' in o.name or '_mark_' in o.name:
  o.location.x+=1.03
 if '_tie_' in o.name:o.location.x+=.43
for o in b.objects:o.hide_render=True
render('exploded',(-.05,0,1.44),(2.2,-8,1.8),4.23)

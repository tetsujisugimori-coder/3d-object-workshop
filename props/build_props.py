import bpy, math, random, pathlib, json, struct, hashlib
from mathutils import Vector
from math import pi,sin,cos
out=pathlib.Path.cwd()
rng=random.Random(244)
mats={}
def mat(k,c,rough=.78):
 m=bpy.data.materials.new(k);m.diffuse_color=(*c,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough
 mats[k]=m;return m
def palette():
 mats.clear()
 for i,k in enumerate(((.28,.13,.058),(.39,.195,.082),(.32,.15,.054),(.47,.255,.105),(.24,.105,.036))):mat('木'+str(i),k)
 for i,k in enumerate(((.56,.34,.098),(.73,.52,.20),(.45,.26,.063),(.63,.42,.14))):mat('藁'+str(i),k)
 for i,k in enumerate(((.29,.20,.066),(.53,.37,.106),(.64,.48,.177),(.38,.283,.094))):mat('竹'+str(i),k)
 mat('縄',(.28,.135,.044));mat('木釘',(.135,.062,.022));mat('背景',(.135,.16,.134));mat('藁下地',(.44,.27,.082))
def apply(o,m):
 o.data.materials.append(mats[m]);return o
def box(n,loc,dim,m,b=.002):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if b:
  mod=o.modifiers.new('角の面取り','BEVEL');mod.width=b;mod.segments=2
  o.modifiers.new('面法線','WEIGHTED_NORMAL')
 return apply(o,m)
def mesh(n,v,f,m,smooth=False):
 q=bpy.data.meshes.new(n);q.from_pydata(v,[],f);q.update()
 o=bpy.data.objects.new(n,q);bpy.context.collection.objects.link(o)
 if smooth:
  for p in q.polygons:p.use_smooth=True
 return apply(o,m)
def stave(n,a0,a1,m):
 v=[]
 for z,r in [(.0,.120),(.220,.140)]:
  for s in [r,r-.010]:
   for a in [a0,a1]:v.append((s*cos(a),s*sin(a),z))
 return mesh(n,v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m)
def ring(n,z,r,w,h,m,seg=40):
 v=[]
 for i in range(seg):
  a=i*2*pi/seg
  v.extend([(R*cos(a),R*sin(a),Z) for R,Z in [(r-w,z-h/2),(r,z-h/2),(r,z+h/2),(r-w,z+h/2)]])
 f=[]
 for i in range(seg):
  j=(i+1)%seg
  for e in range(4):
   k=(e+1)%4;f.append((i*4+e,j*4+e,j*4+k,i*4+k))
 return mesh(n,v,f,m)
def tube(n,pts,rad,m,sides=5,closed=False):
 v=[]
 for i,p in enumerate(pts):
  p=Vector(p);a=Vector(pts[(i-1)%len(pts)] if closed else pts[max(i-1,0)]);b=Vector(pts[(i+1)%len(pts)] if closed else pts[min(i+1,len(pts)-1)])
  t=(b-a).normalized();ref=Vector((0,0,1)) if abs(t.z)<.9 else Vector((1,0,0))
  u=t.cross(ref).normalized();w=t.cross(u).normalized()
  for k in range(sides):v.append(tuple(p+rad*(u*cos(2*pi*k/sides)+w*sin(2*pi*k/sides))))
 f=[]
 for j in range(len(pts) if closed else len(pts)-1):
  q=(j+1)%len(pts)
  for k in range(sides):e=(k+1)%sides;f.append((j*sides+k,j*sides+e,q*sides+e,q*sides+k))
 if not closed:f.extend([tuple(reversed(range(sides))),tuple(range((len(pts)-1)*sides,len(pts)*sides))])
 return mesh(n,v,f,m,True)
def cyl(n,loc,r,depth,m,s=36,axis='z'):
 bpy.ops.mesh.primitive_cylinder_add(vertices=s,radius=r,depth=depth,location=loc,rotation=((0,pi/2,0) if axis=='x' else (0,0,0)))
 return apply(bpy.context.object,m) if not setattr(bpy.context.object,'name',n) else None
def wooden_box(low):
 box('底板',(0,0,.010),(.450,.300,.020),'木0')
 for y in [-.141,.141]:
  for i,z in enumerate([.071,.177]):
   box('長辺板',(0,y,z),(.450,.018,.104),'木'+str((i+1+(y>0))%4))
 for x in [-.216,.216]:
  for i,z in enumerate([.071,.177]):
   box('短辺板',(x,0,z),(.018,.264,.104),'木'+str((i+2+(x>0))%4))
 for i in range(3):box('外せる蓋・板'+str(i),(0,(i-1)*.10,.240),(.450,.099,.020),'木'+str(i+1))
 if not low:
  for x in [-.197,.197]:
   for y in [-.132,.132]:
    cyl('木釘表現',(x,y,.2498),.0026,.0004,'木釘',10)
def bucket(low):
 cyl('底板',(0,0,.010),.114,.020,'木2',42)
 N=20 if low else 24
 for i in range(N):stave('縦側板%02d'%i,2*pi*i/N+.002,2*pi*(i+1)/N-.002,'木'+str(i%5))
 for z in [.047,.167]:
  outer=.120+.020*z/.220
  ring('箍',z,outer+.002,.005,.013,'竹0',40 if low else 64)
def bale(low):
 # Horizontal long X, radius around X; compressed end circles.
 R=.185;zc=.190;segs=24 if low else 48
 levels=[(-.300,.145),(-.281,.172),(-.24,.185),(.24,.185),(.281,.172),(.300,.145)]
 v=[(x,r*cos(2*pi*j/segs),zc+r*sin(2*pi*j/segs)) for x,r in levels for j in range(segs)]
 f=[tuple(reversed(range(segs))),tuple(range((len(levels)-1)*segs,len(levels)*segs))]
 for i in range(len(levels)-1):
  for j in range(segs):a=i*segs+j;b=i*segs+(j+1)%segs;f.append((a,b,b+segs,a+segs))
 mesh('包み輪郭',v,f,'藁下地',True)
 for x in [-.215,-.073,.073,.215]:
  tube('結束縄',[(x,.186*cos(a*2*pi/32),zc+.186*sin(a*2*pi/32)) for a in range(32)],.004,'縄',6,True)
 for j in range(24 if low else 72):
  a=j*2*pi/(24 if low else 72)
  ps=[(x,.1858*cos(a+.009*sin(i+j)),zc+.1858*sin(a+.009*sin(i+j))) for i,x in enumerate([-.245,-.16,0,.16,.245])]
  tube('藁の筋',ps,.0011,'藁'+str(j%4),3 if low else 4)
 if not low:
  for sign in [-1,1]:
   for i in range(15):
    a=i*2*pi/15
    tube('端面の藁',[(sign*.300,r*cos(a+.3*r),zc+r*sin(a+.3*r)) for r in [.015,.068,.128]],.0012,'藁'+str(i%4),4)
def basket(low):
 cyl('底編みの下地',(0,0,.006),.110,.012,'竹0')
 for i in range(-8,9):
  a=i*.011; r=math.sqrt(.107**2-a*a)
  for k in range(2):
   box('底の編組',((a,0) if k else (0,a))+(.013+(.001 if k else 0),),((.005,r*2) if k else (r*2,.005))+(.002,),'竹'+str((i+k)%4),0)
 N=22 if low else 36; rows=10 if low else 18
 for i in range(N):
  a=i*2*pi/N
  pts=[]
  for j in range(rows+1):
   z=.014+j*.218/rows;r=.108+.048*j/rows+(.0023 if j%2 else -.0023)
   pts.append((r*cos(a),r*sin(a),z))
  tube('縦芯%02d'%i,pts,.0022,'竹'+str(i%4),4)
 for j in range(rows):
  z=.024+j*.198/max(1,rows-1);orig=.108+.048*(z-.014)/.218
  # Zig-zag around the stakes; alternating parity at the same stakes.
  pts=[((orig+.0028*(1 if (i+j)%2 else -1))*cos(i*2*pi/N),(orig+.0028*(1 if (i+j)%2 else -1))*sin(i*2*pi/N),z) for i in range(N)]
  tube('横編み%02d'%j,pts,.0025,'竹'+str((j%3)+1),4,True)
 ring('口縁',.234,.160,.010,.012,'竹1',44 if low else 72)
 if not low:
  ring('口縁芯',.225,.158,.008,.004,'竹0',56)
def scene(name,low):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 palette();sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='METERS'
 # Asset parent nearest floor contact, floor-centered world origin, unrelated scene objects excluded from GLB.
 root=bpy.data.objects.new(name,None);sc.collection.objects.link(root)
 dict(box=wooden_box,bucket=bucket,bale=bale,basket=basket)[name](low)
 for o in list(sc.objects):
  if o.type=='MESH':o.parent=root
 return sc,root
def render_scene(sc,name,z):
 box('撮影床',(0,0,-.016),(200,200,.03),'背景',0)
 sc.world=bpy.data.worlds.new('環境');sc.world.color=(.18,.18,.18)
 s=1 if name=='bale' else .82
 target=Vector((0,0,z));loc=target+Vector((1,-1.7,1.15))*.79*s
 bpy.ops.object.camera_add(location=loc);cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=(.83 if name=='bale' else .64);sc.camera=cam
 for i,(loc,energy,size) in enumerate([((-.65,-.45,.9),40,.8),((.45,.15,.68),28,.75),((0,.7,.35),15,.6)]):
  bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
 sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=False;sc.render.resolution_x=660;sc.render.resolution_y=520;sc.render.resolution_percentage=100;sc.view_settings.view_transform='AgX'
 sc.render.image_settings.file_format='PNG'
def manifest():
 outrows={}
 for p in sorted(out.glob('*.glb')):
  b=p.read_bytes();magic,version,total,jsz,t=struct.unpack('<4s4I',b[:20]);assert magic==b'glTF' and version==2 and total==len(b) and t==0x4e4f534a
  j=json.loads(b[20:20+jsz]);tri=0;mins=[float('inf')]*3;maxs=[-float('inf')]*3
  assert all(m.get('pbrMetallicRoughness',{}).get('baseColorFactor') for m in j['materials'])
  for n in j['nodes']:
   if 'mesh' not in n:continue
   for q in j['meshes'][n['mesh']]['primitives']:
    tri+=j['accessors'][q['indices']]['count']//3
  # Independent parser verifies header and budget; world dimensions checked separately by Blender before export.
  if '-light' in p.name:assert tri<=5000 and len(b)<=1024*1024,(p,tri,len(b))
  outrows[p.name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'triangles':tri,'nodes':len(j['nodes']),'materials':len(j['materials'])}
 (out/'manifest.json').write_text(json.dumps(outrows,indent=2,ensure_ascii=False)+'\n')
dims={}
for i,(name,mid) in enumerate([('box',.13),('bucket',.11),('bale',.19),('basket',.12)],1):
 ID=f'HOBJ-{i:03d}'
 for low in [True,False]:
  sc,root=scene(name,low);bpy.context.view_layer.update()
  vv=[o.matrix_world@Vector(v) for o in sc.objects if o.type=='MESH' for v in o.bound_box]
  mm=[[round(min(v[i] for v in vv)*1000,3),round(max(v[i] for v in vv)*1000,3)] for i in range(3)]
  assert abs(mm[2][0])<1 and abs(mm[0][0]+mm[0][1])<3 and abs(mm[1][0]+mm[1][1])<3,(name,mm)
  key=ID+('-light' if low else '-display')
  dims[key]=mm
  bpy.ops.export_scene.gltf(filepath=str(out/(key+'.glb')),export_format='GLB',export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
  if not low:
   bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+'.blend')))
   render_scene(sc,name,mid);sc.render.filepath=str(out/(ID+'.png'));bpy.ops.render.render(write_still=True)
manifest()
(out/'dimensions.json').write_text(json.dumps(dims,indent=2)+'\n')

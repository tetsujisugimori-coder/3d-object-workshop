# Blender 4.x: blender -b --factory-startup --python build_water.py -- /tmp/out
import bpy, math, sys, random, json
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
r=random.Random(1590)
def mat(name,rgb,rough=.65):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough;return m
wood=[mat(f'Stave / warm cedar reference {i+1}',(.29+i*.018,.126+i*.011,.049+i*.006)) for i in range(6)]
rim=mat('Dark wooden rim',(.125,.055,.028))
band=mat('Bound cane / visible material reference',(.171,.085,.031))
grain=mat('Low-contrast grain scoring',(.247,.111,.045))
polewood=mat('Muted hardwood reference',(.339,.174,.065))
poleyoke=mat('Brown wrapping reference',(.152,.069,.033))
def mesh(n,v,f,m):
 d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update();o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);d.materials.append(m);return o
def arc(n,a,b,r0,r1,z0,z1,h,m,steps):
 v=[]
 for i in range(steps+1):
  t=a+(b-a)*i/steps;c,s=cos(t),sin(t)
  v += [(r0*c,r0*s,z0),(r1*c,r1*s,z1),((r1-h)*c,(r1-h)*s,z1),((r0-h)*c,(r0-h)*s,z0)]
 f=[]
 for i in range(steps):
  k=i*4;l=k+4
  for j in range(4):
   g=(j+1)%4;f.append((k+j,l+j,l+g,k+g))
 f.extend([(3,2,1,0),(4*steps,4*steps+1,4*steps+2,4*steps+3)])
 return mesh(n,v,f,m)
def cylinder(n,radius,dep,z,material):
 bpy.ops.mesh.primitive_cylinder_add(vertices=36,radius=radius,depth=dep,location=(0,0,z));o=bpy.context.object;o.name=n;o.data.materials.append(material);return o
def pipe(n,points,radii,m,seg):
 v=[]
 for p,a in zip(points,radii):
  for k in range(seg):
   t=2*pi*k/seg;v.append((p[0],p[1]+a*cos(t),p[2]+a*sin(t)))
 f=[]
 for i in range(len(points)-1):
  for k in range(seg):
   q=i*seg+k;qq=i*seg+(k+1)%seg;f.append((q,qq,qq+seg,q+seg))
 f.extend([tuple(reversed(range(seg))),tuple(range(len(v)-seg,len(v)))])
 o=mesh(n,v,f,m)
 for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o
def tub(dense):
 n=24 if dense else 16
 cylinder('Recessed solid base',.263,.035,.035,rim)
 for i in range(n):
  a=2*pi*i/n+.004;b=2*pi*(i+1)/n-.004
  arc(f'Visible wooden stave {i+1:02}',a,b,.28,.34,0,.622+(r.uniform(-.003,.003) if dense else 0),.023,wood[i%6],4 if dense else 1)
 for k,z in enumerate([.126,.397,.556]):
  r0=.28+.06*z/.622+.010
  arc(f'Circumferential band {k+1}',0,2*pi,r0,r0+.002,z,z+.024,.012,band,64 if dense else 24)
  if dense:
   for zz in [z+.005,z+.018]:
    rr=.28+.06*zz/.622+.012
    arc(f'Band edge {k+1} {zz:.2f}',0,2*pi,rr,rr,zz,zz+.003,.006,rim,64)
 if dense:
  for i in range(n):
   a=2*pi*(i+.36)/n
   arc(f'Stave grain {i+1:02}',a,a+.012,.291,.326,.10,.489,.0017,grain,1)
def pole(dense):
 # Nonuniform elliptical appearance, no reconstructed original nor joinery claim.
 coords=[(-.82,0,.023),(-.60,0,.046),(-.29,0,.075),(0,0,.084),(.29,0,.075),(.60,0,.046),(.82,0,.023)]
 pipe('Shaped hardwood balancing pole',coords,[.023,.025,.030,.035,.030,.025,.023],polewood,16 if dense else 7)
 for j,x in enumerate([-.659,-.629,-.599,.599,.629,.659]):
  p=(x,0,.039)
  pipe(f'Visible bound segment {j+1}',[(p[0]-.007,0,p[2]),(p[0]+.007,0,p[2])],[.027,.027],poleyoke,16 if dense else 7)
def clear():
 for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
def setup_render(pole_mode):
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False
 s.render.resolution_x=820;s.render.resolution_y=620;s.render.resolution_percentage=100
 s.world.color=(.23,.24,.26)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002));o=bpy.context.object;o.name='Studio ground (not exported)';o.data.materials.append(mat('Studio gray',(.12,.14,.14),.85))
 target=(0,0,.04 if pole_mode else .29);pos=(.75,-1.55,1.27) if pole_mode else (1.19,-1.26,1.04)
 bpy.ops.object.camera_add(location=pos);cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.90 if pole_mode else 1.16;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
 for position,power,size in [((2,-3,3),440,4),((-3,-.4,1.8),220,3),((.4,1,2.6),220,2)]:
  bpy.ops.object.light_add(type='AREA',location=position);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
bpy.context.preferences.filepaths.save_version=0
for name,gen in [('AGAV-water-vat',tub),('AGAV-carrying-pole',pole)]:
 for mode in ['display','light']:
  clear();gen(mode=='display')
  bpy.ops.export_scene.gltf(filepath=str(out/(f'{name}-{mode}.glb')),export_format='GLB')
  if mode=='display':
   setup_render('pole' in name)
   bpy.context.scene.render.filepath=str(out/(name+'.jpg'))
   bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
   bpy.ops.render.render(write_still=True)

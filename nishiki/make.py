"""Blender 4.3+: blender -b -t 6 -P nishiki/make.py -- absolute-output-dir"""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'
def material(name,col,rough,metal,t=0,kind=''):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;n=m.node_tree.nodes;p=n.get('Principled BSDF')
 for key,value in [('Base Color',(*col,1)),('Metallic',metal),('Roughness',rough),('Sheen Weight',t)]:p.inputs[key].default_value=value
 if kind:
  tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=85 if kind=='wood' else 220;tex.inputs['Detail'].default_value=2
  if kind=='wood':
   coord=n.new('ShaderNodeTexCoord');scale=n.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(4,4,.12);m.node_tree.links.new(coord.outputs['Generated'],scale.inputs[0]);m.node_tree.links.new(scale.outputs[0],tex.inputs['Vector'])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.0014;m.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m
red=material('01 Vermilion figured silk',(.24,.008,.012),.55,.04,.35,'cloth')
edge=material('02 Crimson silk folded hem',(.225,.008,.018),.63,0,.28,'cloth')
gold=material('03 Gold thread solar disk',(.78,.48,.105),.42,.47,.16,'cloth')
silver=material('04 Silver thread lunar crescent',(.68,.73,.77),.45,.45,.14,'cloth')
wood=material('05 Dark lacquered timber',(.08,.036,.018),.36,.08,0,'wood')
cord=material('06 Undyed fastening ribbon',(.56,.38,.24),.68,0,.2,'cloth')
base=material('07 Exhibition base',(.075,.066,.055),.8,0)
back=material('Backdrop',(.038,.042,.052),.86,0)
def addmesh(name,v,faces,mat,coll):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],faces);mesh.update()
 o=bpy.data.objects.new(name,mesh);coll.objects.link(o);o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return o
def move(o,coll):
 for c in list(o.users_collection):c.objects.unlink(o)
 coll.objects.link(o)
def cyl(name,r,depth,p,mat,coll,r2=None):
 bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r if r2 is None else r2,depth=depth,location=p)
 o=bpy.context.object;o.name=name;move(o,coll);o.data.materials.append(mat)
 for f in o.data.polygons:f.use_smooth=len(f.vertices)<8
 mod=o.modifiers.new('Soft edges','BEVEL');mod.width=min(r*.16,.005);mod.segments=3
 return o
def point(x,z,side=0):
 u=(x-.064)/.82;v=(2.84-z)/1.66
 return (x,.081*u**1.08*sin(2*pi*(v*.81+u*.25))+.029*u*sin(2*pi*(2.5*u-.7*v))+side,z-.08*u*u*(.45+.55*v))
def grid(name,xa,xb,za,zb,nx,nz,mat,coll):
 v=[point(xa+(xb-xa)*i/nx,za+(zb-za)*j/nz) for j in range(nz+1) for i in range(nx+1)]
 f=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]
 o=addmesh(name,v,f,mat,coll)
 m=o.modifiers.new('Cloth thickness','SOLIDIFY');m.thickness=.0025;m.offset=0
 return o
def emblem(name,typ,mat,coll):
 R=.222;gap=.118; cx=.474; cz=2.35
 v=[];f=[]; segments=96;steps=12
 for side in [-.002,.002]:
  off=len(v)
  if typ=='sun':
   # Analytic annular slices including the disk center, without degenerate faces.
   v.append(point(cx,cz,side))
   for j in range(1,steps+1):
    for i in range(segments):
     a=2*pi*i/segments;r=R*j/steps
     v.append(point(cx+r*cos(a),cz+r*sin(a),side))
   for i in range(segments):f.append((off,off+1+i,off+1+(i+1)%segments))
   for j in range(steps-1):
    for i in range(segments):
     k=off+1+j*segments
     f.append((k+i,k+segments+i,k+segments+(i+1)%segments,k+(i+1)%segments))
  else:
   # Two circle arcs sharing endpoints. A silver crescent; orientation is interpretive.
   limit=math.acos(gap/(2*R)); dz=R*sin(limit)
   v.append(point(cx+gap/2,cz-dz,side))
   for i in range(1,segments):
    a=-pi/2+(pi/2-limit)+2*limit*i/segments
    theta=pi-a
    # Parametrize the long outer and short inner arcs with uncrossed strip segments.
    oa=-(pi-limit)+2*(pi-limit)*i/segments; ia=-limit+2*limit*i/segments
    left=(-R*cos(oa),R*sin(oa));right=(gap-R*cos(ia),R*sin(ia))
    for j in range(steps+1):
     t=j/steps;v.append(point(cx+(1-t)*left[0]+t*right[0],cz+(1-t)*left[1]+t*right[1],side))
   end=len(v);v.append(point(cx+gap/2,cz+dz,side));stride=steps+1
   for j in range(steps):f.append((off,off+1+j+1,off+1+j))
   for i in range(segments-2):
    for j in range(steps):
     k=off+1+i*stride+j;f.append((k,k+1,k+stride+1,k+stride))
   for j in range(steps):k=end-stride+j;f.append((k,k+1,end))
 return addmesh(name,v,f,mat,coll)
def build(kind):
 c=bpy.data.collections.new(kind);sc.collection.children.link(c)
 grid(kind+'_cloth',.064,.884,1.18,2.84,54,90,red,c)
 # Edge bands lift a fraction above the two visible faces.
 for name,xa,xb,za,zb in [('top',.064,.884,2.821,2.84),('bottom',.064,.884,1.18,1.204),('fly',.865,.884,1.204,2.821),('hoist',.064,.087,1.204,2.821)]:
  o=grid(kind+'_hem_'+name,xa,xb,za,zb,54 if xb-xa>.4 else 2,90 if zb-za>.5 else 2,edge,c)
  mod=o.modifiers[-1];mod.thickness=.005;mod.offset=0
 emblem(kind+'_insignia',kind,gold if kind=='sun' else silver,c)
 cyl(kind+'_pole',.023,2.95,(0,0,1.55),wood,c,.018)
 cyl(kind+'_finial',.032,.085,(0,0,3.066),wood,c,.013)
 cyl(kind+'_plinth',.238,.07,(0,0,.035),base,c)
 cyl(kind+'_socket',.055,.10,(0,0,.12),wood,c,.039)
 for i in range(5):
  z=1.245+i*.38
  v=[];f=[]
  for j in range(37):
   a=(-.34+j/36*(2*pi+.68));x=.020*cos(a); y=.018*sin(a);x=max(x,.0) if j in (0,36) else x
   if j in (0,36):x=.070
   v.extend([(x,y,z-.014),(x,y,z+.014)])
  for j in range(36): f.append((2*j,2*j+1,2*j+3,2*j+2))
  o=addmesh(f'{kind}_tie_{i+1}',v,f,cord,c);o.modifiers.new('Ribbon thickness','SOLIDIFY').thickness=.003
 return c
sun=build('sun');moon=build('moon')
for c in [sun,moon]:
 bpy.ops.object.select_all(action='DESELECT')
 for o in c.objects:o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(out/(c.name+'.glb')),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
for o in moon.objects:o.location.x+=1.30
studio=bpy.data.collections.new('Studio | not exported');sc.collection.children.link(studio)
bpy.ops.mesh.primitive_plane_add(size=200);p=bpy.context.object;move(p,studio);p.data.materials.append(back)
def aim(o,pos):o.rotation_euler=(Vector(pos)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,xyz,size,power,color):
 l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=size;l.color=color
 o=bpy.data.objects.new(name,l);studio.objects.link(o);o.location=xyz;aim(o,(.9,0,1.8))
light('Softbox',(-2.0,-4.0,5),4.2,710,(1,.85,.72))
light('Fill',(4,-2.4,3.4),3,390,(.71,.82,1))
light('Rim',(1.2,2,4.2),3,880,(1,.73,.55))
sc.world=bpy.data.worlds.new('Gallery ambience');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.14,.16,.20,1);sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.25
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));studio.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO'
sc.render.engine='CYCLES';sc.cycles.samples=42;sc.cycles.use_denoising=False
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=91
sc.view_settings.view_transform='AgX'
def config(visible,location,target,scale,width,height):
 for c in [sun,moon]:
  for o in c.objects:o.hide_render=c.name not in visible
 cam.location=location;aim(cam,target);cam.data.ortho_scale=scale
 sc.render.resolution_x=width;sc.render.resolution_y=height;sc.render.resolution_percentage=100
def shot(name,*args):
 config(*args);sc.render.filepath=str(out/(name+'.jpg'));bpy.ops.render.render(write_still=True)
config(['sun','moon'],(1.0,-7,2.7),(1,0,1.55),3.80,1200,1200)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'nishiki-mihata.blend'))
shot('pair',['sun','moon'],(1,-7,2.6),(1,0,1.55),3.72,1440,1440)
shot('sun',['sun'],(.39,-6,2.05),(.39,0,1.56),3.47,850,1200)
shot('moon',['moon'],(1.69,-6,2.05),(1.69,0,1.56),3.47,850,1200)
shot('oblique',['sun','moon'],(4.5,-5,3.0),(1,0,1.57),3.56,1200,1200)
shot('detail',['sun'],(1.1,-6,2.65),(.36,0,2.53),1.05,1200,890)
shot('rear',['moon'],(1.69,6,2.22),(1.69,0,1.60),3.49,850,1200)

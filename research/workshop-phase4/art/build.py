"""Blender 4+, run: blender -b --factory-startup -t 2 -P build.py."""
import bpy as b, math, random, os
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parent; random.seed(172); LIGHT=False
def mat(name,c,rough):
 m=b.data.materials.get(name) or b.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; n=m.node_tree.nodes.get('Principled BSDF'); n.inputs['Base Color'].default_value=(*c,1); n.inputs['Roughness'].default_value=rough; return m
wood=mat('素木',(.34,.17,.07),.65); pale=mat('木口',(.54,.31,.13),.8); dark=mat('旧木',(.18,.077,.03),.76); bark=mat('樹皮',(.11,.053,.026),.97); rope=mat('縄',(.54,.38,.16),.93); soot=mat('煤',(.027,.019,.014),.98); ash=mat('灰',(.24,.20,.18),.98); clay=mat('粘土',(.36,.19,.12),.91); clay2=mat('赤土斑',(.32,.14,.084),.89); clay3=mat('乾いた土',(.40,.235,.155),.96); ceramic=mat('焼締',(.19,.09,.059),.67); lacquer=mat('参考・黒漆',(.07,.021,.014),.22)
def use(name,m):
 o=b.context.object; o.name=name; o.data.materials.append(m); return o
def box(name,d,xyz,m,be=.01):
 b.ops.mesh.primitive_cube_add(size=1,location=xyz); o=use(name,m); o.dimensions=d; b.ops.object.transform_apply(location=False, rotation=False, scale=True); mod=o.modifiers.new('角の摩耗','BEVEL');mod.width=be;mod.segments=2;mod=o.modifiers.new('面の法線','WEIGHTED_NORMAL');return o
def tube(name,a,c,r,m,n=14,r2=None):
 v=Vector(c)-Vector(a);mid=(Vector(a)+Vector(c))/2
 b.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2,depth=v.length,location=mid);o=use(name,m);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def mesh(name,v,f,m):
 me=b.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=b.data.objects.new(name,me);b.context.collection.objects.link(o);me.materials.append(m);return o
def lathe(name,profile,m,n=64,jitter=.002):
 v=[]
 for j,(r,z) in enumerate(profile):
  for i in range(n):
   a=math.tau*i/n;rr=r*(1+jitter*math.cos(5*a+j*.11)+jitter*.65*math.sin(13*a));v.append((rr*math.cos(a),rr*math.sin(a),z+min(r,1)*jitter*.27*math.cos(7*a)))
 # The walk goes bottom-outside to rim then inwards; sides face out.
 f=[tuple(reversed(range(n)))]+[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]+[tuple(range((len(profile)-1)*n,len(profile)*n))]
 o=mesh(name,v,f,m)
 for poly in o.data.polygons:
  poly.use_smooth=(len(poly.vertices)==4)
 return o
def ring(name,r,z,size,m):
 b.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=8,location=(0,0,z),major_radius=r,minor_radius=size);return use(name,m)
def hearth():
 # Every layer is a sculpted horseshoe with intentional front opening.
 for j in range(5):
  n=48; v=[]
  for i in range(n+1):
   a=-math.pi/2+.54+(math.tau-1.08)*i/n;f=1+j*.015
   drift=1+.035*math.sin(9*a+j)+.016*math.cos(15*a-j)
   for r,z in ((.40/f,.012+j*.087),(.268/f,.017+j*.087),(.262/f,.106+j*.087),(.39/f,.104+j*.087)):
    v.append((r*drift*math.cos(a),r*.86*drift*math.sin(a),z+.009*math.sin(4*a+j)))
  faces=[(3,2,1,0)]+[(4*i+k,4*(i+1)+k,4*(i+1)+(k+1)%4,4*i+(k+1)%4) for i in range(n) for k in range(4)]+[(4*n,4*n+1,4*n+2,4*n+3)]
  o=mesh(f'土の積み肌{j+1}',v,[tuple(reversed(f)) for f in faces],[clay,clay2,clay,clay3,clay][j]);o.data.materials.append(clay2);o.data.materials.append(soot)
  for p in o.data.polygons:
   if p.index%4==2: p.material_index=2 if j<4 else 1
   if p.index%27==0: p.material_index=1
 box('炉床',(.47,.36,.038),(0,-.015,.019),ash,.019)
 for a in (math.radians(19),math.radians(150),math.radians(221)):
  o=box('鍋を読むための受け表現',(.148,.103,.074),(.30*math.cos(a),.255*math.sin(a),.451),clay3,.018);o.rotation_euler.z=a
def pit():
 for a in range(4):
  angle=math.pi*a/2
  def miter(name,outer,inner,low,high,m):
   points=[(-outer,outer),(outer,outer),(inner,inner),(-inner,inner)]
   v=[(x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle),z) for z in (low,high) for x,y in points]
   o=mesh(name,v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m)
   mod=o.modifiers.new('框の縁','BEVEL');mod.width=.003;mod.segments=2
  miter(f'框{a+1}',.42,.338,.006,.116,wood)
  miter(f'内側の炉縁{a+1}',.338,.313,.016,.059,soot)
 box('灰床',(.62,.62,.024),(0,0,.016),ash,.007)
 for i in range(22):
  x,y=[random.uniform(-.27,.27) for _ in range(2)]; r=random.uniform(.014,.042)
  o=box('炭片',(r*1.7,r,r*.52),(x,y,.031+r*.16),soot,.004);o.rotation_euler.z=random.uniform(0,6)
def splitlog(idx,x,y,z,l,r,angle):
 # Uneven segmented cross section plus distinct cut ends and growth markings.
 v=[];n=5 if LIGHT else 7
 for side in (-1,1):
  for i in range(n):
   a=math.tau*i/n; rr=r*(1+random.uniform(-.18,.15));u=side*l/2; w=rr*math.cos(a)
   v.append((x+u*math.cos(angle)-w*math.sin(angle),y+u*math.sin(angle)+w*math.cos(angle),z+rr*math.sin(a)))
 f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 o=mesh('割材 '+str(idx),v,f,bark);o.data.materials.append(pale);o.data.materials.append(wood)
 for p in o.data.polygons:p.material_index=1 if p.index<2 else (2 if p.index%3==1 else 0)
def logs(bundle):
 for i,(y,z,l,r) in enumerate([(-.058,.058,.53,.050),(.060,.043,.44,.039),(0,.117,.50,.041),(.102,.090,.463,.034),(0,.186,.454,.038),(-.09,.145,.51,.033)] if bundle else [(-.086,.045,.52,.041),(.067,.045,.41,.037),(.165,.048,.46,.04),(-.018,.093,.37,.037)]):
  splitlog(i,0,y,z,l,r,(-.03+i*.018) if bundle else (-.18+i*.11))
 if bundle:
  for x in (-.155,.155):
   steps=10 if LIGHT else 20
   points=[(x,.16*math.cos(a),.108+.113*math.sin(a)) for a in (i*math.tau/steps for i in range(steps+1))]
   for i in range(len(points)-1):tube('束ね縄',points[i],points[i+1],.007,rope,5 if LIGHT else 6)
   tube('結び目',(x-.02,.014,.218),(x+.025,.052,.228),.012,rope,8)
def brazier():
 lathe('鉢・内壁一体',[(.135,.021),(.148,.028),(.173,.067),(.193,.139),(.195,.205),(.191,.223),(.179,.226),(.171,.215),(.172,.153),(.147,.096),(.106,.072),(.041,.071)],ceramic,jitter=.012)
 for a in range(3):
  t=a*math.tau/3
  box('鉢の低い脚',(.064,.059,.035),(.11*math.cos(t),.11*math.sin(t),.018),ceramic,.009)
 lathe('灰の薄層',[(.093,.074),(.113,.078),(.115,.083),(.016,.085)],ash,36,.03)
 ring('口縁の薄い轆轤線',.181,.218,.003,clay2)
def tray():
 box('板面',(.45,.322,.021),(0,0,.058),wood,.008)
 for y in (-.144,.144):box('前後の木縁',(.45,.034,.030),(0,y,.079),dark,.005)
 for x in (-.208,.208):box('左右の木縁',(.034,.253,.030),(x,0,.079),dark,.005)
 for x in (-.154,.154):
  o=box('低い脚木',(.044,.278,.051),(x,0,.0255),dark,.005)
 for i in range(0 if LIGHT else 7):
  y=-.108+i*.036;box('板目の色差',(.373,.0022,.0015),(0,y,.069),pale,.001)
def bowl():
 lathe('挽物の器体',[(.048,.0),(.050,.005),(.050,.015),(.057,.024),(.086,.041),(.104,.067),(.112,.087),(.110,.091),(.105,.091),(.100,.074),(.089,.055),(.065,.035),(.033,.028),(.006,.027)],wood,jitter=.007)
 ring('縁の色差',.108,.088,.0022,dark)
def plate():
 lathe('浅い挽物の器体',[(.075,0),(.075,.008),(.098,.012),(.127,.023),(.141,.039),(.142,.043),(.138,.045),(.126,.039),(.111,.027),(.074,.020),(.018,.018)],pale,jitter=.006)
 ring('縁の轆轤線',.138,.042,.0015,wood)
def bench():
 box('座板',(.73,.245,.039),(0,0,.310),wood,.013)
 for x in (-.25,.25):
  o=box('板脚',(.050,.188,.29),(x,0,.152),dark,.008);o.rotation_euler.y=.09 if x>0 else -.09
 box('貫の表現',(.49,.043,.051),(0,0,.18),pale,.007)
def matting():
 for i in range(28):
  y=-.267+i*.019;box('横材',(.87,.015,.013),(0,y,.0065),[rope,pale,rope][i%3],.003)
 for x in (-.42,-.22,0,.22,.42):
  for i in range(15):
   y=-.275+i*.037; tube('編みの交差',(x,y,.010),(x,y+.026,.013),.004,dark,5)
assets={'kamado':hearth,'irori':pit,'logs':lambda:logs(False),'bundle':lambda:logs(True),'brazier':brazier,'tray':tray,'bowl':bowl,'plate':plate,'bench':bench,'mat':matting}
def clear():
 b.ops.object.select_all(action='SELECT');b.ops.object.delete(use_global=False)
def export(out):
 b.ops.export_scene.gltf(filepath=str(out),export_format='GLB', export_apply=True,export_yup=True, export_cameras=False,export_lights=False)
for id,fn in ([] if os.environ.get("W4_RENDER_ONLY") else assets.items()):
 if os.environ.get("W4_ASSETS") and id not in os.environ["W4_ASSETS"].split(","): continue
 random.seed(1700+list(assets).index(id));clear(); fn()
 b.context.scene.unit_settings.system='METRIC';b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(P/'models'/f'{id}.blend'))
 export(P/'models'/f'{id}.glb')
 if id in ("logs","bundle","tray"):
  LIGHT=True;random.seed(1700+list(assets).index(id));clear();fn()
 # Bake Blender modifiers, triangulate, and independently decimate substantial meshes.
 for o in list(b.context.scene.objects):
  b.context.view_layer.objects.active=o
  for mod in list(o.modifiers):b.ops.object.modifier_apply(modifier=mod.name)
  tri=o.modifiers.new('LOD triangulate','TRIANGULATE'); b.ops.object.modifier_apply(modifier=tri.name)
  if len(o.data.polygons)>72:
   mod=o.modifiers.new('表示用簡略化','DECIMATE'); mod.ratio=.43; b.ops.object.modifier_apply(modifier=mod.name)
 export(P/'models'/f'{id}-lite.glb');LIGHT=False
# Two actual Blender renders from opposed bearings, distinguish model geometry from site evidence.
clear()
for (idx,(id,fn)) in enumerate(assets.items()):
 before=set(b.context.scene.objects);random.seed(1700+idx);fn()
 x=((idx%5)-2)*1.09;y=(.75 if idx<5 else -.75)
 for o in set(b.context.scene.objects)-before:o.location+=Vector((x,y,0))
 box('展示台',(.97,1.0,.045),(x,y,-.025),mat('台',(.26,.25,.22),.82),.012)
box('背景面',(200,200,.02),(0,0,-.063),mat('背景',(.085,.095,.09),.94),.002)
def point(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,pow,s in [((-3,-4,6),750,5),((3,2,4),650,4),((1,-1,6),450,5)]:
 b.ops.object.light_add(type='AREA',location=loc);o=b.context.object;o.data.energy=pow;o.data.shape='DISK';o.data.size=s;point(o,(0,0,0))
s=b.context.scene; s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=False
s.world.color=(.24,.24,.24);s.render.resolution_x=1380;s.render.resolution_y=750;s.render.resolution_percentage=100
for i,loc in enumerate(((.15,-6.2,5.1),(.25,6.2,4.7)),1):
 b.ops.object.camera_add(location=loc);o=b.context.object;point(o,(0,0,.06));o.data.type='ORTHO';o.data.ortho_scale=6.1;s.camera=o
 s.render.filepath=str(P/'images'/f'asset-angle-{i}.png');b.ops.render.render(write_still=True)

"""Blender 4.3.2: blender -b -t 2 --python generate.py"""
import bpy, math, random, json, hashlib, struct
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi,sqrt
P=Path(__file__).resolve().parent
for d in ('glb','blend','renders'): (P/d).mkdir(exist_ok=True)
DATA={
 'sieve':('平竹ざる','低い縁と面状の編み目を持つ水切り用。従来の深い竹籠とは別用途。','https://jmapps.ne.jp/tsuruga/det.html?data_id=824','敦賀市立博物館の旧商家の細目ざるは用途・編組の比較。材・形・年代を戦国東国へ転用しない。'),
 'paddle':('木べら','浅いヘラ先と握りが一体の炊事用。既存の柄杓のような汲み取り用ではない。','https://bunkazai.pref.fukui.lg.jp/search_category/content?detail_id=582-0','一乗谷出土の生活用木製品は時代比較。木べら自体の形・用途は裏付けない。'),
 'broom':('束穂箒','掃除場面用。穂先を開き、柄との境を三巻きで表現。','https://www.city.nagano.nagano.jp/museum/pdf/dayori/128.pdf#page=8','長野市立博物館による後世の藁細工の比較。材種と箒の戦国期形状は未確認。'),
 'rope':('束ね縄','物資受入で荷造りするための縄の巻き束。','https://jmapps.ne.jp/tsuruga/det.html?data_id=1429','敦賀市立博物館収蔵の縄は後世の民具比較。寸法、撚り、原料、荷造り用途を山中城の史実とはしない。'),
 'trough':('小型木製こね鉢','側壁と内底を一体で表現した開口の広いこね鉢。深い臼や個人用の椀とは別用途。','https://asakura-museum.pref.fukui.lg.jp/database_list/046_archaeologicaldata/detail.php?id=214','一乗谷の曲物は戦国期の木製容器の比較。この刳物形状、用途、樹種を裏付けない。'),
 'rack':('水切りすのこ','床置きで濡れた道具を乾かす低い桟付きの台。腰掛および筵とは別用途。','https://jmapps.ne.jp/tsuruga/det.html?data_id=886','敦賀市立博物館の足つきざるに水切れの説明あり。用途の傍証にとどまり、すのこの存在・仕様は未確認。')}
PALETTE={'wood':(.34,.176,.073),'edge':(.47,.28,.12),'dark':(.156,.073,.027),'pale':(.57,.40,.181),'bamboo':(.56,.405,.16),'green':(.33,.291,.12),'fiber':(.52,.365,.127),'fiber2':(.33,.213,.074),'cord':(.39,.248,.081)}
def mesh(name,v,f,k,smooth=False):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.data.materials.append(bpy.data.materials[k])
 for p in m.polygons:p.use_smooth=smooth
 return o
def tube(name,path,radii,k,n=8):
 v=[];f=[]
 for i,p in enumerate(path):
  tangent=(Vector(path[min(i+1,len(path)-1)])-Vector(path[max(i-1,0)])).normalized()
  q=Vector((0,0,1)) if abs(tangent.z)<.95 else Vector((1,0,0))
  a=tangent.cross(q).normalized();b=tangent.cross(a)
  rr=radii if isinstance(radii,(float,int,tuple)) else radii[i]
  ry=rr if isinstance(rr,(float,int)) else rr[1]; rx=rr if isinstance(rr,(float,int)) else rr[0]
  v.extend(Vector(p)+a*(rx*cos(2*pi*j/n))+b*(ry*sin(2*pi*j/n)) for j in range(n))
 f.extend((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(path)-1) for j in range(n))
 f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
 return mesh(name,v,f,k,True)
def ring(name,r,z,w,k,n):
 return tube(name,[(r*cos(a*2*pi/n),r*sin(a*2*pi/n),z) for a in range(n+1)],w,k,8 if n>40 else 5)
def board(name,loc,size,k,bevel):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(bpy.data.materials[k]);m=o.modifiers.new('Edge radius','BEVEL');m.width=bevel;m.segments=3 if hi else 1
 return o
def sieve():
 n=64 if hi else 28
 for r,z,w,k in ((.207,.049,.008,'edge'),(.199,.044,.006,'green'),(.163,.01,.007,'edge'),(.19,.031,.004,'bamboo')):ring('Bound rim',r,z,w,k,n)
 gaps=.011 if hi else .025
 for axis in (0,1):
  for i in range(-int(.176/gaps),int(.176/gaps)+1):
   y=i*gaps;span=sqrt(max(.0001,.185**2-y*y));path=[]
   for j in range(22 if hi else 8):
    x=span*(-1+2*j/((22 if hi else 8)-1));z=.012+.03*((x*x+y*y)/.185**2)**3+.0014*cos(pi*x/gaps+pi*i+axis*pi);path.append((x,y,z) if not axis else (y,x,z))
   tube('Alternating weave',path,(.0035,.0015),'bamboo' if i%3 else 'pale',4)
def paddle():
 vals=[(-.172,.004,.003),(-.159,.017,.005),(-.118,.017,.006),(-.043,.016,.007),(-.008,.020,.006),(.039,.041,.005),(.090,.049,.004),(.126,.042,.004),(.151,.022,.003),(.157,.003,.002)]
 o=tube('Carved wooden paddle',[(0,y,.009+.03*max(0,y)) for y,w,d in vals],[(w,d) for y,w,d in vals],'edge',16 if hi else 8)
 if hi:
  for i in (-1,0,1):tube('Cutter trace',[(i*.009,y,.014+.03*y) for y in (.052,.067,.080,.095,.108)],.0007,'wood',4)
def broom():
 tube('Bamboo handle',[(0,-.36,.024),(0,-.02,.023),(.003,.18,.024)],.012,'green',12 if hi else 7)
 rng=random.Random(101)
 for i in range(66 if hi else 23):
  x=rng.uniform(-.111,.111); y=rng.uniform(.24,.385)
  tube('Bundle fiber',[(x*.115,.034,.025+rng.uniform(-.009,.01)),(x*.26,.132,.025),(x*.63,.213,.017),(x,y,rng.uniform(.004,.018))],[.004,.0038,.0027,.0012],'fiber' if i%3 else 'fiber2',5 if hi else 4)
 for y in (.075,.091,.107):
  n=24 if hi else 12
  tube('Binding turn',[(.038*cos(t*2*pi/n),y,.025+.014*sin(t*2*pi/n)) for t in range(n+1)],.0028,'dark',6)
def rope():
 path=[]; n=400 if hi else 128
 for i in range(n):
  t=i/(n-1);a=t*8.75*pi;r=.039+.092*t; path.append(Vector((r*cos(a),r*sin(a),.009+.003*sin(a*.5)**2)))
 if hi:
  for strand in range(3):
   pts=[]
   for i,p in enumerate(path):
    t=i/(n-1);a=t*8.75*pi;spin=t*189*pi+strand*2*pi/3; pts.append(p+Vector((cos(a)*cos(spin),sin(a)*cos(spin),sin(spin)))*.0025)
   tube('Rope strand',pts,.0033,['fiber','cord','fiber2'][strand],4)
 else:tube('Coiled rope',path,.0056,'cord',6)
 tube('Free tail',[path[-1],(-.133,.081,.010),(-.151,.070,.008),(-.164,.040,.007),(-.145,.014,.006)],.0052,'fiber',6)
def trough():
 n=64 if hi else 28
 profile=[(0.034,0,.75),(.109,.002,.75),(.137,.018,.75),(.168,.057,.75),(.170,.063,.75),(.161,.064,.75),(.152,.056,.75),(.118,.028,.75),(.093,.022,.75),(.025,.021,.75)]
 v=[];f=[]
 for r,z,aspect in profile:
  for j in range(n):
   a=j*2*pi/n; rr=r*(1+.012*sin(a*5)+.009*sin(a*9));v.append((rr*cos(a),aspect*rr*sin(a),z+(.0014*sin(3*a)*z/.064)))
 for i in range(len(profile)-1):f.extend((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for j in range(n))
 f += [tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))]
 o=mesh('Hollowed trough and rim',v,f,'wood',True);o.data.materials.append(bpy.data.materials['edge']);o.data.materials.append(bpy.data.materials['pale'])
 for p in o.data.polygons:p.material_index=1 if n*3 <= p.index < n*6 else (2 if n*6 <= p.index else 0)
def rack():
 for x in (-.145,.145):board('Long runner',(x,0,.021),(.039,.365,.042),'dark',.005)
 for i in range(7):
  y=(i-3)*.047
  o=board('Wood slat',(0,y,.051),(.386,.038,.023),'edge' if i%2 else 'wood',.006)
  o.rotation_euler.z=.009*sin(i*17)
  for x in (-.145,.145):
   tube('Wooden peg end',[(x,y,.061),(x,y,.0628)],.004,'dark',8 if hi else 5)
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 s=bpy.context.scene;s.unit_settings.system='METRIC';s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.device='CPU';s.cycles.use_denoising=False
 for k,c in PALETTE.items():
  m=bpy.data.materials.new(k);m.diffuse_color=(*c,1);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=.62 if k in ('wood','edge') else .79
 return s
def hashfile(p):
 return dict(path=p.relative_to(P).as_posix(),byteSize=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def parse(p):
 b=p.read_bytes();size=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+size]); a=g['accessors'];prim=[q for m in g['meshes'] for q in m['primitives']]
 v=sum(a[q['attributes']['POSITION']]['count'] for q in prim)
 t=sum(a[q['indices']]['count']//3 for q in prim)
 return dict(vertices=v,triangles=t,primitives=len(prim))
def points():
 dg=bpy.context.evaluated_depsgraph_get()
 return [o.matrix_world@v.co for o in bpy.context.scene.objects if o.type=='MESH' for v in o.evaluated_get(dg).data.vertices]
def minmax(ps):
 return [[round(fn(v[k] for v in ps),8) for k in range(3)] for fn in (min,max)]
def stage(s,bounds,path):
 a,b=map(Vector,bounds); c=(a+b)*.5; l=max(b[i]-a[i] for i in range(3)); camdata=bpy.data.cameras.new('Exhibit');cam=bpy.data.objects.new('Exhibit',camdata);s.collection.objects.link(cam);cam.location=c+Vector((1,-1.52,1.65))*l;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=l*1.40;s.camera=cam
 s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.25,.31,.34,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.45
 for name,v,power,sz in [('Window',(-2,-1.6,3),235,2),('Bounce',(2,1.1,2),115,1.7),('Rim',(-1,2,2),125,1.3)]:
  d=bpy.data.lights.new(name,'AREA');d.energy=power*l*l;d.size=sz*l;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=c+Vector(v)*l;o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
 board('Backdrop',(c.x,c.y,-.032),(l*7,l*7,.06),'dark',.004)
 s.render.resolution_x=560;s.render.resolution_y=420;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.filepath=str(path)
 bpy.ops.render.render(write_still=True)
out={}
for key,(name,note,source,limits) in DATA.items():
 out[key]={'id':'W5-'+key.upper(),'name':name,'note':note,'level':'展示仮説・山中城未確認','history':'UNKNOWN','source':source,'sourceLimits':limits,'version':'1','units':'m','coordinates':'Blender Z-up / glTF Y-up'}
 for hi in (True,False):
  s=reset();globals()[key]();bpy.context.view_layer.update(); bounds=minmax(points());offset=bounds[0][2]
  for o in s.objects:o.location.z-=offset
  bpy.context.view_layer.update();bounds=minmax(points())
  if hi:
   p=P/'blend'/f'{key}.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);out[key]['native']=hashfile(p)
   out[key]['support']={'axis':'GLB +Y','nominalPlaneM':0,'kind':'display bottom envelope, not contact or load certification','dimensionsM':dict(x=bounds[1][0]-bounds[0][0],y=bounds[1][2]-bounds[0][2],z=bounds[1][1]-bounds[0][1])}
  bpy.ops.object.select_all(action='SELECT')
  for o in list(s.objects):
   bpy.context.view_layer.objects.active=o
   for mod in list(o.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
  bpy.context.view_layer.objects.active=next(iter(s.objects))
  bpy.ops.object.join();bpy.context.object.name=key
  p=P/'glb'/f'{key}{"" if hi else "-light"}.glb'
  bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_yup=True,export_apply=True)
  out[key]['normal' if hi else 'light']=dict(hashfile(p),**parse(p),meshBoundsBlender=bounds)
  if hi:
   p=P/'renders'/f'{key}.png';stage(s,bounds,p);out[key]['render']=hashfile(p)
 (P/'catalog.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')

import sys,struct,json,math,hashlib,re
from pathlib import Path
import numpy as np
root=Path(__file__).parent
def parse(f):
 raw=f.read_bytes();m,v,n,j,t=struct.unpack_from('<5I',raw);assert(m,v,n,t)==(0x46546c67,2,len(raw),0x4e4f534a)
 doc=json.loads(raw[20:20+j]); bin=raw[28+j:]
 def read(i):
  a=doc['accessors'][i]; b=doc['bufferViews'][a['bufferView']];dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];nc={'VEC3':3,'SCALAR':1,'VEC2':2,'VEC4':4}[a['type']]; d=np.dtype(dtype)
  return np.ndarray((a['count'],nc),dtype=d,buffer=bin,offset=a.get('byteOffset',0)+b.get('byteOffset',0),strides=(b.get('byteStride',d.itemsize*nc),d.itemsize))
 return raw,doc,read
def tf(n):
 if 'matrix' in n:return np.array(n['matrix']).reshape((4,4)).T
 x,y,z,w=n.get('rotation',[0,0,0,1]); rot=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]);m=np.identity(4);m[:3,:3]=rot@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);return m
def metrics(f):
 raw,j,read=parse(f); a=[];n=nt=bad=0
 def visit(i,m):
  nonlocal n,nt,bad
  d=j['nodes'][i];m=m@tf(d)
  if 'mesh' in d:
   n+=1
   for p in j['meshes'][d['mesh']]['primitives']:
    assert(p.get('mode',4)==4);v=read(p['attributes']['POSITION'])
    q=m[:3,:3]@v.T+m[:3,3,None];a.append(q.T)
    if 'indices' in p:
     ix=read(p['indices']).ravel();assert ix.size%3==0 and ix.max()<len(v);nt+=ix.size//3
    else:assert len(v)%3==0;nt+=len(v)//3
    if 'NORMAL' in p:
     norm=read(p['attributes']['NORMAL']);bad+=int(sum(np.abs(np.linalg.norm(norm,axis=1)-1)>.02));assert np.isfinite(norm).all()
  for ch in d.get('children',[]):visit(ch,m)
 for i in j['scenes'][j.get('scene',0)]['nodes']:visit(i,np.eye(4))
 q=np.vstack(a);assert np.isfinite(q).all() and bad==0
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'triangles':nt,'meshNodes':n,'bounds_m':[q.min(0).tolist(),q.max(0).tolist()],'nonUnitNormals':bad}
A=root/'demo/assets'; measured={p.name:metrics(p) for p in sorted(A.glob('*.glb')) if '-R6-' not in p.name}
pr16=json.loads((root/'existing/props/manifest.json').read_text())
for f,orig in pr16.items():assert all(measured[f][i]==orig[i] for i in ('bytes','triangles','sha256')),f
ad=json.loads((root/'ad/geometry.json').read_text())['models']
for n in ['hishaku','teoke']:assert all(measured[n+'.glb'][x]==ad[n][x] for x in ('bytes','triangles','sha256'))
for f,k in measured.items():assert abs(k['bounds_m'][0][1])<.006,(f,k)
(root/'metrics.json').write_text(json.dumps(measured,ensure_ascii=False,indent=2))
names=['木箱','結桶','米俵','竹籠','柄杓','手桶','大型貯水桶','天秤棒']
bases=['HOBJ-001','HOBJ-002','HOBJ-003','HOBJ-004','hishaku','teoke','AGAV-water-vat','AGAV-carrying-pole']
objects={k:{'name':n,'display':k+('-display' if k not in ('hishaku','teoke') else '')+'.glb','light':k+('-light' if k not in ('hishaku','teoke') else '')+'.glb'} for k,n in zip(bases,names)}
sets={'storage':{'name':'物資保管','members':[[bases[0],-.57,.0],[bases[2],.04,.02],[bases[3],.67,-.06]],'why':'各用途を比較する仮の床配置。特定の兵糧庫・内容物は想定しない。'},'water':{'name':'水場','members':[[bases[1],-.55,-.04],[bases[5],-.13,.18],[bases[4],.29,.33],[bases[6],.43,-.26]],'why':'すくう・運ぶ・貯めるを分けた参考展示。井戸や水源位置は未特定。'},'carry':{'name':'運搬準備','members':[[bases[3],-.53,.25],[bases[1],-.09,.25],[bases[2],.55,.22],[bases[7],0,-.35]],'why':'担ぐ直前の床置き参考配置。天秤棒は後世民具からの仮説で、城内の使用を未確認。'}}
for k,s in sets.items():
 boxes=[]
 for n,x,z in s['members']:
  b=measured[objects[n]['display']]['bounds_m'];boxes.append((n,[b[0][0]+x,b[1][0]+x,b[0][2]+z,b[1][2]+z]))
 for i,(n,p) in enumerate(boxes):
  for m,q in boxes[i+1:]:assert min(p[1],q[1])<=max(p[0],q[0]) or min(p[3],q[3])<=max(p[2],q[2]),(k,n,m,p,q)
geo=json.loads((root/'r6/viewer/features-r6.json').read_text())
def ground(f):
 raw,j,r=parse(f); p=j['meshes'][0]['primitives'][0];v=r(p['attributes']['POSITION']);ix=r(p['indices']).reshape((-1,3))
 tr=v[ix]; x,z=np.unique(v[:,0]),np.unique(v[:,2]); step=x[1]-x[0]; assert step==1 and z[1]-z[0]==1
 cells={}
 for t in tr:
  lo=t.min(axis=0);cells.setdefault((int(round(lo[0]-x[0])),int(round(lo[2]-z[0]))),[]).append(t)
 def sample(e,s):
  for t in cells.get((math.floor(e-x[0]),math.floor(s-z[0])),[]):
   p=t[:,:][:,[0,2]]
   b=np.linalg.solve(np.array([p[1]-p[0],p[2]-p[0]]).T,np.array([e,s])-p[0])
   if min(b)>=-1e-7 and sum(b)<=1+1e-7:return float((1-sum(b))*t[0,1]+b[0]*t[1,1]+b[1]*t[2,1])
 return sample
def distance(e,s,a,b):
 p=np.array([e,s]);a=np.array([a[0],a[2]]);b=np.array([b[0],b[2]])
 d=b-a;l=float(d@d);return float(np.linalg.norm(p-(a+d*np.clip(((p-a)@d)/l,0,1)))) if l else float(np.linalg.norm(p-a))
segments=[(s,t) for r in geo['routes'] for s,t in zip(r['points'],r['points'][1:])]
placements={}
for area,selection in [('honmaru','storage'),('ninomaru','water')]:
 settings=next(a for a in geo['areas'] if a['id']==area);x0,h0,z0=settings['anchor'];f=settings['file'];g=ground(A/f); best=None
 for dx in range(-12,13):
  for dz in range(-12,13):
   e,s=x0+dx,z0+dz;positions=[]
   for n,x,z in sets[selection]['members']:
    a,b=measured[objects[n]['display']]['bounds_m'];px,pz=e+x,s+z;hy=g(px,pz)
    if hy is None:break
    q=[g(px+ix,pz+iz) for ix in [a[0],(a[0]+b[0])/2,b[0]] for iz in [a[2],(a[2]+b[2])/2,b[2]]]
    if None in q:break
    cut=max(0,max(q)-hy);gap=max(0,hy-min(q))
    positions.append({'asset':n,'xyz':[px,hy-a[1],pz],'groundMinM':min(q),'groundMaxM':max(q),'proxyCornersMaxUndersideM':gap,'proxyCornersMaxOverlapM':cut})
   if len(positions)!=len(sets[selection]['members']):continue
   d=min(distance(e,s,a,b) for a,b in segments)
   if d<3.4:continue
   metric=max(max(p['proxyCornersMaxUndersideM'],p['proxyCornersMaxOverlapM']) for p in positions)+abs(dx+dz)*.0001
   if best is None or metric<best[0]:best=(metric,e,s,positions,d)
 assert best
 _,e,s,positions,d=best
 placements[area]={'name':settings['name']+'・隔離仮配置','set':selection,'terrain':f,'anchor':[e,g(e,s),s],'objects':positions,'minDistanceToSchematicRouteM':d,'limitations':'現況Aの1m三角形に対する9点/品のAABB下端診断。実歩行路・建物・小地形・用途・考古学的配置は確認しない。'}
# Third existing set remains available only as neutral tabletop.
d={'coordinate':'glTF Y-up / metre; location R6 local X=east Y=elevation Z=south EPSG:6676','objects':objects,'metrics':measured,'sets':sets,'placements':placements}
(root/'demo/household-data.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
print('METRICS',[(k,v['bytes'],v['triangles'],v['bounds_m'][0][1]) for k,v in measured.items()])
print('PLACEMENTS',json.dumps(placements,ensure_ascii=False))

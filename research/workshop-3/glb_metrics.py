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

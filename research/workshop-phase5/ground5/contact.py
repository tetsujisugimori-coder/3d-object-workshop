"""Deterministic GLB model-to-DEM geometric contact, not structural verification."""
import itertools, math, struct, json, hashlib
from pathlib import Path
import numpy as np
EPS = 2e-10

def glb(path):
    raw=Path(path).read_bytes()
    magic,version,size,j,t=struct.unpack_from('<5I',raw)
    if (magic,version,size,t)!=(0x46546c67,2,len(raw),0x4e4f534a): raise ValueError('bad GLB header')
    d=json.loads(raw[20:20+j]); bl,bt=struct.unpack_from('<2I',raw,20+j)
    if bt!=0x004e4942 or 28+j+bl!=len(raw): raise ValueError('bad GLB BIN')
    binary=raw[28+j:]
    def read(i):
        a=d['accessors'][i]; v=d['bufferViews'][a['bufferView']]
        if a.get('sparse') or a.get('normalized') or v['buffer']!=0: raise ValueError('unsupported accessor encoding')
        dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]); nc={'SCALAR':1,'VEC3':3}[a['type']]
        return np.ndarray((a['count'],nc),dtype=dt,buffer=binary,offset=a.get('byteOffset',0)+v.get('byteOffset',0),strides=(v.get('byteStride',nc*dt.itemsize),dt.itemsize))
    def matrix(n):
        if 'matrix' in n: return np.asarray(n['matrix']).reshape(4,4).T
        x,y,z,w=n.get('rotation',[0,0,0,1])
        r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        q=np.eye(4);q[:3,:3]=r@np.diag(n.get('scale',[1,1,1]));q[:3,3]=n.get('translation',[0,0,0]);return q
    out=[]
    def visit(i,m):
        n=d['nodes'][i]; m=m@matrix(n)
        if 'mesh' in n:
            for p in d['meshes'][n['mesh']]['primitives']:
                if p.get('mode',4)!=4: raise ValueError('not triangles')
                xyz=read(p['attributes']['POSITION']).astype(float)@m[:3,:3].T+m[:3,3]
                ix=read(p['indices']).ravel() if 'indices' in p else np.arange(len(xyz))
                out.append(xyz[ix.reshape(-1,3)])
        for child in n.get('children',[]): visit(child,m)
    for i in d['scenes'][d.get('scene',0)]['nodes']:visit(i,np.eye(4))
    q=np.concatenate(out)
    if not np.isfinite(q).all(): raise ValueError('non-finite geometry')
    return q,hashlib.sha256(raw).hexdigest()

def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def area(p):
    q=np.asarray(p)
    if len(q)<3: return 0.
    u=q-q[0]
    return abs(np.sum(u[:-1,0]*u[1:,1]-u[:-1,1]*u[1:,0]))/2

def clipping(p, a, b, sign=1):
    if not len(p): return []
    out=[]; u=p[-1]; du=cross(b-a,u-a)*sign
    for v in p:
        dv=cross(b-a,v-a)*sign
        if (du < -EPS)!=(dv < -EPS): out.append(u+(v-u)*du/(du-dv))
        if dv >= -EPS: out.append(v)
        u,du=v,dv
    return out

def polyclip(p,q):
    sign=1 if cross(q[1]-q[0],q[2]-q[0])>0 else -1
    for a,b in zip(q,np.roll(q,-1,axis=0)):p=clipping(p,a,b,sign)
    return p

def fit(t):
    xz=t[:,[0,2]]; xy=xz[0]; h=np.linalg.solve(xz[1:]-xy,t[1:,1]-t[0,1])
    return xz,xy,h,t[0,1],xz.min(0),xz.max(0)

def eval_fit(tab,xz):return (xz-tab[1])@tab[2]+tab[3]

class Ground:
    def __init__(self,tris,bucket=2):
        self.bucket=bucket; self.cells={}
        for t in tris:
            p=t[:,[0,2]]
            if area(p)<EPS:continue
            tab=fit(t)
            a=np.floor(p.min(0)/bucket).astype(int); b=np.floor(p.max(0)/bucket).astype(int)
            for ix,iz in itertools.product(range(a[0],b[0]+1),range(a[1],b[1]+1)):
                self.cells.setdefault((ix,iz),[]).append(tab)
    def sample(self,p):
        p=np.asarray(p)
        for tab in self.cells.get(tuple(np.floor(p/self.bucket).astype(int)),[]):
            q=tab[0];sign=1 if cross(q[1]-q[0],q[2]-q[0])>0 else -1
            if all(cross(b-a,p-a)*sign>=-EPS for a,b in zip(q,np.roll(q,-1,axis=0))): return float(eval_fit(tab,p))
        return None
    def relevant(self,p):
        a=np.floor(p.min(0)/self.bucket).astype(int);b=np.floor(p.max(0)/self.bucket).astype(int)
        seen=set()
        for k in itertools.product(range(a[0],b[0]+1),range(a[1],b[1]+1)):
            for t in self.cells.get(k,[]):
                if id(t) not in seen:
                    seen.add(id(t));yield t

def hull_margin(points,center):
    pts=sorted(set(tuple(np.round(p,9)) for p in points))
    if len(pts)<3:return None
    def half(ps):
        s=[]
        for p in ps:
            p=np.array(p)
            while len(s)>1 and cross(s[-1]-s[-2],p-s[-1])<=EPS:s.pop()
            s.append(p)
        return s
    q=half(pts)[:-1]+half(reversed(pts))[:-1]
    if len(q)<3 or area(q)<EPS:return None
    return float(min(cross(b-a,np.array(center)-a)/np.linalg.norm(b-a) for a,b in zip(q,np.roll(q,-1,axis=0))))

def slabpoly(poly, distance, threshold, side):
    result=[];p=poly[-1];d=side*(distance[-1]-threshold)
    for q,v in zip(poly,distance):
        e=side*(v-threshold)
        if (d<0)!=(e<0):result.append(p+(q-p)*d/(d-e))
        if e>=0:result.append(q)
        p,d=q,e
    return result

def contact(tris, translation, ground, band=.006, tolerance=.005, reference_xz=None):
    """Signed surface clearance (>0 air). Float uses explicitly selected low band only.
    Downward winding required, transformed model is in identical XYZ meters. Exact on piecewise-linear input."""
    normal_y=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])[:,1]
    underside=tris[normal_y < -EPS]
    if not len(underside): return {'classification':'UNKNOWN_NO_DOWNWARD_SURFACE'}
    base=float(tris[:,:,1].min())
    terrain_overlap=False; clear=[]; covers=[]; patches=[]; n=0; min_all=math.inf; max_base=-math.inf; min_base=math.inf;missing=0.
    for loc in underside:
        lowface=np.max(loc[:,1])<=base+band
        t=loc+translation
        f=fit(t); p=f[0]; wanted=area(p); covered=0.; touched=[]
        px0,pz0=f[4]; px1,pz1=f[5]
        for dem in ground.relevant(p):
            dx0,dz0=dem[4]; dx1,dz1=dem[5]
            if dx1<=px0 or dz1<=pz0 or dx0>=px1 or dz0>=pz1: continue
            poly=polyclip(p,dem[0]); a=area(poly)
            if a<EPS:continue
            covered+=a
            if any(area(polyclip(prior,dem[0]))>1e-8 for prior in touched): terrain_overlap=True
            touched.append(poly)
            v=np.asarray(poly); dd=eval_fit(f,v)-eval_fit(dem,v)
            min_all=min(min_all,float(min(dd)))
            if lowface:
                aa=slabpoly(poly,dd,tolerance,-1)
                if aa:
                    da=np.array([eval_fit(f,b)-eval_fit(dem,b) for b in aa])
                    aa=slabpoly(aa,da,-tolerance,1)
                patches.extend(aa)
                covers.append(area(aa));max_base=max(max_base,float(max(dd)));min_base=min(min_base,float(min(dd)));n+=1
                clear.extend([ [float(c[0]),float(c[1]),float(d)] for c,d in zip(v,dd)])
        if lowface:missing+=max(0.,wanted-covered)
    out={'classification':'RESEARCH_ONLY','lowBandM':band,'contactToleranceM':tolerance,'lowBandPatches':n,'uncoveredBaseM2':missing,
         'maxGapBaseM':max(0.,max_base) if n else None,'maxPenetrationAnyDownfaceM':max(0.,-min_all) if math.isfinite(min_all) else None,
         'signedBaseMinM':min_base if n else None,'signedBaseMaxM':max_base if n else None,'contactAreaSumM2':float(sum(covers)),
         'referencePointHullMarginM':hull_margin(patches,((translation[0],translation[2]) if reference_xz is None else reference_xz)),
         'clearanceVertices':clear}
    if terrain_overlap:out['classification']='UNKNOWN_OVERLAPPING_TERRAIN'
    elif not n:out['classification']='UNKNOWN_NO_BASE_AT_GROUND'
    elif missing>1e-7:out['classification']='UNKNOWN_PARTIAL_BASE_COVERAGE'
    elif out['maxPenetrationAnyDownfaceM']>tolerance+1e-8:out['classification']='PENETRATION_AT_COMPARISON_TOLERANCE'
    elif out['referencePointHullMarginM'] is None or out['referencePointHullMarginM']<0:out['classification']='REFERENCE_OUTSIDE_CONTACT_ENVELOPE'
    elif out['maxGapBaseM']>tolerance+1e-8:out['classification']='PARTIAL_BASE_CONTACT'
    else:out['classification']='GEOMETRIC_CONTACT_ONLY'
    return out

def slab(x,z,w,d,y):
    a,b,c,e=[[x+i*w/2,y,z+j*d/2] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return np.array([[a,b,c],[a,c,e]],float) # Downward normals in Y-up XYZ.

def legacy(tris,translation,ground):
    b=tris.reshape(-1,3); lo,hi=b.min(0),b.max(0); x,y,z=translation
    vals=[ground.sample([x+u,z+v]) for u in np.linspace(lo[0],hi[0],9) for v in np.linspace(lo[2],hi[2],9)]
    if None in vals: return None
    return {'gapM':max(0.,y+lo[1]-min(vals)),'penetrationM':max(0.,max(vals)-y-lo[1]),'samples':81}

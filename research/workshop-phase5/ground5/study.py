"""Workshop 5 geometric study; no R7/R8 writes. Run: python3 study.py R7.zip R8.zip Workshop4.zip."""
from contact import *
import tempfile,sys,zipfile
a,b,w=map(Path,sys.argv[1:])
finger=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as temp:
 p=Path(temp)/"part.glb"
 with zipfile.ZipFile(a) as r7,zipfile.ZipFile(b) as r8,zipfile.ZipFile(w) as old:
  doc=lambda z,n:json.loads(z.read(n))
  feat=doc(r8,'viewer/features-r6.json'); oldfeat=doc(r7,'viewer/features-r6.json')
  led=doc(r8,'viewer/facilities-r7.json'); orig=doc(r7,'viewer/facilities-r7.json')
  assert feat['crs']==oldfeat['crs']==led['crs']==orig['crs']=='EPSG:6676'
  assert feat['localOriginEN']==oldfeat['localOriginEN']==led['localOriginEN']==orig['localOriginEN']
  spec=next(v for v in feat['areas'] if v['id']=='ninomaru')
  path='viewer/assets/'+spec['file']; raw=r8.read(path); assert raw==r7.read(path)
  p.write_bytes(raw); land,dh=glb(p);assert dh==spec['stats']['sha256']
  vt=next(x for x in orig['props'] if x['asset']=='AGAV-water-vat'); x0,y0,z0=vt['position']
  p.write_bytes(old.read('phase3/assets/AGAV-water-vat-display.glb'));vat,vh=glb(p)
  phase4=doc(old,'ground/placement-data.json');assert phase4['assetSHA256']['AGAV-water-vat']==vh
  lp='viewer/assets/'+vt['file']; raw=r7.read(lp);assert raw==r8.read(lp)==old.read('phase3/assets/AGAV-water-vat-light.glb')
  p.write_bytes(raw);lite,lh=glb(p);assert lh==vt['sha256']
  bp='viewer/assets/prop-HOBJ-001-light.glb'; p.write_bytes(r8.read(bp));crate,ch=glb(p)
  op=json.loads(old.read('phase3/placement-phase3.json'))
  oldrel=next(x for x in op['relocate'] if x['asset']=='AGAV-water-vat')['xyz']
  start=next(x for x in led['facilities'] if x['id']=='y7-ninomaru')['positionLocal']
  from subprocess import check_output
  import re
  (Path(temp)/'architecture.mjs').write_bytes(r8.read('viewer/architecture.mjs'))
  arch=json.loads(check_output(['node','--input-type=module','-e',"import {architecture,parts} from './architecture.mjs';const s=architecture.find(q=>q.id==='r8-store');console.log(JSON.stringify({design:s,detail:parts(s,true),overview:parts(s,false)}))"],cwd=temp))
  scenery=r7.read('viewer/r7-scenery.js').decode()
  assert re.search(r'floor\s*=\s*y\s*\+\s*\.47',scenery) and re.search(r'\.23\s*,',scenery)
  s8=r8.read('viewer/r8-scenery.js').decode()
  assert 'const ids=[\'HOBJ-001\',\'HOBJ-003\',\'HOBJ-004\']' in s8
  assert 'prop.position.y+=b.floorTop-before.min.y' in s8
  floor_parts=[p for p in arch['detail'] if p['id'].startswith('deck-')]
  assert all(math.isclose(p['max'][1],arch['design']['floorTop']) for p in floor_parts)
  floor_flat=next(p for p in arch['overview'] if p['id']=='deck')
  f_top=floor_flat['max'][1]; ft=floor_flat['max'][1]-floor_flat['min'][1]
  assert math.isclose(f_top,.59) and math.isclose(ft,.19)
near=land[np.all(land[:,:,[0,2]].min(1)<[x0+8,z0+8],axis=1)&np.all(land[:,:,[0,2]].max(1)>[x0-8,z0-8],axis=1)]
g=Ground(near,bucket=1)
def without_samples(d):return {k:v for k,v in d.items() if k!='clearanceVertices'}
def translated(t,x,z,y=0):
 return t+np.array([x,y,z])
def exact(t,x,z,y,terrain=g):return contact(t,[x,y,z],terrain,band=.006,tolerance=.005)
def balanced(t,x,z,terrain=g):
 y=terrain.sample([x,z])
 d=exact(t,x,z,y,terrain)
 if d['signedBaseMaxM'] is None:return None,None
 y-=(d['signedBaseMaxM']+d['signedBaseMinM'])/2
 return y,exact(t,x,z,y,terrain)
def level_probe(x,z):
 # Coarse preselection only. The 5×5 probes are not the reported support results.
 ys=[g.sample([x+u,z+v]) for u,v in itertools.product(np.linspace(-.37,.37,5),repeat=2)]
 return max(ys)-min(ys) if None not in ys else math.inf
route_lines=[(np.array(q)[[0,2]],np.array(r)[[0,2]]) for line in feat['routes'] for q,r in zip(line['points'],line['points'][1:])]
def point_distance(p,a,b):
 v=b-a;s=v@v
 return float(np.linalg.norm(p-a-v*np.clip((p-a)@v/s,0,1))) if s else float(np.linalg.norm(p-a))
def route_distance(x,z): return min(point_distance([x,z],a,b) for a,b in route_lines)
probes=sorted((level_probe(x0+ix*.25,z0+iz*.25),x0+ix*.25,z0+iz*.25) for ix,iz in itertools.product(range(-16,17),repeat=2))
pool=[]
down=vat[np.cross(vat[:,1]-vat[:,0],vat[:,2]-vat[:,0])[:,1]<-EPS]
vat_support=down[down[:,:,1].max(axis=1)<=vat[:,:,1].min()+.006]
print(len(vat_support), "support triangles",flush=True)
for span,x,z in probes[:32]:
 y,res=balanced(vat_support,x,z)
 if y is None:continue
 worst=max(res['maxGapBaseM'],res['maxPenetrationAnyDownfaceM'])
 pool.append((worst,x,z,y,span,res))
assert len(pool)==32
pool.sort(key=lambda p:p[:3]); best=pool[0]
def local_slope(x,z):
 qp=[g.sample([x-.5,z]),g.sample([x+.5,z]),g.sample([x,z-.5]),g.sample([x,z+.5])]
 return math.hypot(qp[1]-qp[0],qp[3]-qp[2])
cases=[]
def add(label,xyz,terrain=g,support=None,note='',supportSurface=None):
 x,y,z=xyz
 d=exact(vat,x,z,y,terrain); ld=exact(lite,x,z,y,terrain)
 cut=[]
 for u in np.linspace(-.8,.8,161):
  gp=g.sample([x+u,z]); surf=terrain.sample([x+u,z]);
  cut.append([float(u),round((gp-y)*1000,4) if gp is not None else None,round((surf-y)*1000,4) if surf is not None else None])
 base=vat[np.cross(vat[:,1]-vat[:,0],vat[:,2]-vat[:,0])[:,1]<-EPS]
 base=base[base[:,:,1].max(axis=1)<=vat[:,:,1].min()+.006]
 vpts=np.array(d['clearanceVertices'])
 cases.append({'label':label,'xyz':xyz,'detailed':without_samples(d),'light':without_samples(ld),'support':support,
               'plot':{'terrainProfile':cut,'trianglesXZ':base[:,:,[0,2]].round(7).tolist(), 'clearance':np.c_[vpts[:,0]-x,vpts[:,1]-z,vpts[:,2]].round(7).tolist() if len(vpts) else [],'supportSurface':supportSurface},
               'routeCenterDistanceModelM':route_distance(x,z),'localSlopeMPerM':local_slope(x,z),'note':note})
 return d
add('旧配置（R7表示と同じ位置）',[x0,y0,z0],note='第4次の結果の再現。敷地は歴史的に未比定。')
y,_=balanced(vat,x0,z0);add('旧位置・高さだけ補正',[x0,y,z0],note='最小と最大の中間高さ。埋没ゼロ条件とは異なる。')
add('第4次・移設候補',oldrel)
_,x,z,y,_,_=best
add('第5次・自然地面の候補',[x,y,z],note='0.25 mステップ、±4 mの粗い候補から32点を実底面の支持候補で再比較。最適な場所の保証はない。')
for label,span,thick in [('敷板（剛体、厚75 mm）',1.06,.075),('台座（剛体、厚140 mm）',.95,.14)]:
 rect=slab(0,0,span,span,0);y,_=balanced(rect,x,z)
 if y is None:continue
 su=without_samples(exact(rect,x,z,y))
 add(label,[x,y+thick,z],Ground(slab(x,z,span,span,y+thick)),su,'桶‐板天端と板下面‐地形の二界面。どちらも評価し、未検証荷重は含めない。',{'spanM':span,'thicknessM':thick})
# Hypothetical grade plane; exact local cut/fill area integration not delivered.
span=1.06;y=best[3];rect=slab(0,0,span,span,0)
add('局所整地の参考値（不採用）',[x,y,z],Ground(slab(x,z,span,span,y)),without_samples(exact(rect,x,z,y)),
    '下側の欄は現況と平面の差で、実際の敷板下面ではない。数量・排水・整地範囲の妥当性は未評価。',{'spanM':span,'thicknessM':0})
def r8_crate():
 x,y,z0=start; b=arch['design']; lx=-.29*b['width']; lz=.25*b['depth'];
 # Each physical upper strip, including modelled 9 mm plank gaps.
 patches=[]
 for p in floor_parts:
  l,h=p['min'],p['max'];
  patches.extend(slab(x+(l[0]+h[0])/2,z0+(l[2]+h[2])/2,h[0]-l[0],h[2]-l[2],y+h[1]))
 m=float(crate[:,:,1].min());groom=Ground(np.array(patches),bucket=1)
 right=without_samples(exact(crate,x+lx,z0+lz,y+f_top-m,groom))
 wrong=without_samples(exact(crate,x+lx,z0+lz,y+f_top-ft/2-m,groom))
 assert wrong['maxPenetrationAnyDownfaceM']>.0949
 return {'facility':'r8-store','asset':'HOBJ-001','worldVerticalCoordinateM':y+f_top,'loweringToBoardCenterFaultM':ft/2,'upperSurface':right,'centerFault':wrong,
         'intentionalPlankGapM':.009,'deckCount':len(floor_parts),'note':'板の隙間は意図した 9 mm。部分欠測の判定は解除せず、板間での補間を行わない。添え木の荷重は未評価。'}
result={'schema':'workshop5-ground-v1','provenance':{'R7zip':finger(a),'R8zip':finger(b),'Workshop4zip':finger(w),'terrainR7AndR8':dh,'vatDisplay':vh,'vatLightR7AndR8':lh,'R8CrateSceneLight':ch,'CRS':feat['crs'],'horizontalOriginEN':feat['localOriginEN'],'axes':'X east / Y up / Z south; m','terrainGridM':spec['stats']['nativeCentreStrideM']},
'floors':{'R7floorCenterM':.47,'R7plankThicknessM':.23,'R7floorTopM':.585,'R8floorTopM':f_top,'R8plankThicknessM':ft,'R8floorCenterM':f_top-ft/2,'R8vatInRoom':False,'test':r8_crate()},
'plan':{'candidateLatticeM':.25,'searchHalfWidthM':4,'preselectionCandidates':len(probes),'exactCandidates':len(pool),'searchedPatchDoesNotRepresentSite':True,'candidateGroundViewOrigin':[x0,y0,z0],'terrainTriangles':np.round(near - [x0,y0,z0],5).tolist()},
'sceneVatTriangles':lite.round(5).tolist(),'comparisonToleranceM':.005,'status':'REFERENCE_CANDIDATE_ONLY','cases':cases,
'limitations':['現況 1m DEM の表面三角形との幾何比較。地面の測量精度・小起伏・季節変化は UNKNOWN。0.25m は探索間隔で測量解像度ではない。','最低点 +6mm 帯の下向き面を支持候補とし、丸い外周と底面内部を実三角形で評価。全下向き面で最大貫入を比較。接触面積は面の合計で和集合ではない。','5mm は模型間比較用の閾値で現地の工学許容値ではない。荷重中心・荷重・滑動・沈下・腐朽・実支持力は未確認。','通路への距離は R6 関係線に対するモデル中心距離であり、通行・作業・排水の確保を証明しない。周辺の現況用途及び雨天時も UNKNOWN。']}
Path(__file__).with_name('data.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
for o in cases:
 d=o['detailed']; print(o['label'],o['xyz'],*(round(d[k]*1000,2) for k in ['maxGapBaseM','maxPenetrationAnyDownfaceM']),o['support'] and [round(o['support'][k]*1000,2) for k in ['maxGapBaseM','maxPenetrationAnyDownfaceM']],d['classification'])
print('floor',result['floors'])

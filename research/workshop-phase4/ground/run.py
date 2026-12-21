from contact import *
import sys
source=Path(sys.argv[1]); r7=Path(sys.argv[2]); out=Path(__file__).parent
w=json.loads((source/'household-baseline.json').read_text()); opt=json.loads((source/'placement-phase3.json').read_text())
ledger=json.loads((r7/'facilities-r7.json').read_text()); f=json.loads((r7/'features-r6.json').read_text())
assert ledger['crs']==f['crs']=='EPSG:6676' and ledger['localOriginEN']==f['localOriginEN'] and ledger['unit']=='m'
name='AGAV-water-vat'; obj={}; map_ids={x['id']:x for x in f['areas']}
for a in w['objects']:
    p=source/'assets'/w['objects'][a]['display']
    obj[a]=glb(p) # Exact display; never use container bounds to infer the basis.
grounds={}; source_hash={}; profile=[]
def get(area):
    if area not in grounds:
        tt,hh=glb(r7/'assets'/map_ids[area]['file']); grounds[area]=(Ground(tt),tt); source_hash[area]=hh
    return grounds[area]
p0=next(p['xyz'] for p in w['placements']['ninomaru']['objects'] if p['asset']==name)
choices=[('旧配置',p0,None)]
for k,label in [('height','A 高さ補正'),('relocate','B 位置変更'),('board','C 敷板'),('plinth','D 台座')]:
    p=next(p for p in opt[k] if p['asset']==name); choices.append((label,p['xyz'],p.get('support')))
g,tt=get('ninomaru'); tc=obj[name][0]; details=[]
def record(label,pose,under,ground=g,foot=None,assumed=False,scale_probe=True):
    scene_match=contact(tc,np.array(pose),ground)
    if foot:
        supports=[contact(t,[0,0,0],g,reference_xz=(pose[0],pose[2])) for t in foot]
        # The points fit the low band on the object side only if its full projection is validated; not inferred here.
        scene_match['supportInterfaces']=supports
    lims=((-0.75,0.75),(-1,1)); xr=np.arange(*lims[0],.015); yref=pose[1]; sect=[]
    for a in xr:
        p=[pose[0]+a,pose[2]]; ht=ground.sample(p); orig=g.sample(p)
        # Independent lowest surface at cross section. Evaluating downward faces only.
        if a==xr[0]:
            down=tc[np.cross(tc[:,1]-tc[:,0],tc[:,2]-tc[:,0])[:,1]<-EPS]+pose
            tabs=[fit(d) for d in down]
        ys=[]
        for tab in tabs:
            q=tab[0]; point=np.array(p); sg=1 if cross(q[1]-q[0],q[2]-q[0])>0 else -1
            if all(cross(b-a,point-a)*sg>=-EPS for a,b in zip(q,np.roll(q,-1,axis=0))): ys.append(float(eval_fit(tab,point)))
        def gap_val(x):return round((x-yref)*1000,3) if x is not None else None
        sect.append([round(float(a),3),gap_val(orig),gap_val(ht),gap_val(min(ys) if ys else None)])
    details.append({'label':label,'pose':pose,'sourceProxy':legacy(tc,pose,g),'contact':scene_match,'supports':under,'isAssumption':assumed,'section':sect})
for label,pose,s in choices:
    if not s:record(label,pose,None)
    else:
        x,y,z=pose; xx=x+s['x']; zz=z+s['z']; bottom=y-s['height']
        interface=slab(xx,zz,s['width'],s['depth'],bottom)
        record(label,pose,s,Ground(slab(xx,zz,s['width'],s['depth'],y)),[interface],True)
x,y,z=p0
pad=slab(x,z,1.04,1.04,y)
record('E 局所平坦面・独立仮説',p0,None,Ground(pad),assumed=True)
# Four discrete feet; body y = datum + minimum 120 mm support. Whole receiver patches
# remain finite rectangles, so slope under each foot is checked rather than sampled at its center only.
top=y+.12; foot=[]; top_geom=[]; seats=[]
for a,b in [(-.18,-.18),(.18,-.18),(.18,.18),(-.18,.18)]:
    hx,hz=x+a,z+b; bottom=g.sample([hx,hz]); foot.append(slab(hx,hz,.12,.12,bottom));top_geom.append(slab(hx,hz,.12,.12,top))
    seats.append([hx,bottom,hz,.12,.12,top])
feet_model=[float(v) for v in [x,top,z]]
record('F 4点支持・仮説',feet_model,{'seats':seats},g,foot,True)
# Bodies overhang feet intentionally. Intersect only known top patches and keep the anchor check
# separate from an actual load centre. Missing support outside feet is intentional, not measured coverage.
upper=contact(tc,feet_model,Ground(np.concatenate(top_geom)))
upper['classification']='DISCRETE_TOP_PATCH_DIAGNOSTIC_ONLY'
details[-1]['contact']['objectToTopPatches']=upper
floor=slab(x,z,1.45,1.55,y+.34)
record('G 建物床面を想定・独立仮説',[x,y+.34,z],None,Ground(floor),assumed=True)
# Sensitivity: resample the original DEM triangulation (not a newer survey) onto a 2m grid.
# Reverse the coarse cell diagonals for a measurable interpolation-scheme contrast.
cell=[]
for xi,zi in itertools.product(range(math.floor(x)-3,math.floor(x)+3,2),range(math.floor(z)-3,math.floor(z)+3,2)):
    q=[[u,g.sample([u,v]),v] for u,v in [(xi,zi),(xi+2,zi),(xi+2,zi+2),(xi,zi+2)]]
    if all(a[1] is not None for a in q):cell.extend([[q[0],q[1],q[3]],[q[1],q[2],q[3]]])
sensitivity=contact(tc,p0,Ground(np.array(cell)))
# Preserve observed DEM, compare only the phases' placements and source labels.
def p_dist(p,a,b):
    a=np.array(a)[[0,2]]; b=np.array(b)[[0,2]]; p=np.array(p)
    d=b-a; return float(np.linalg.norm(p-a-d*np.clip((p-a)@d/(d@d),0,1))) if d@d else float(np.linalg.norm(p-a))
def aabb(t,p):
    k=t.reshape(-1,3)+p;lo=k.min(0);hi=k.max(0);return [lo.tolist(),hi.tolist()]
def near_box(p,lo,hi):
    p=np.array(p);return float(np.linalg.norm(np.maximum(0,np.maximum(np.asarray(lo)-p,p-np.asarray(hi)))))
def collision(b,c):
    return all(min(b[1][i],c[1][i])>max(b[0][i],c[0][i]) for i in range(3))
routes=[(a,b) for route in f['routes'] for a,b in zip(route['points'],route['points'][1:])]
placements={}
for k in ('honmaru','ninomaru','kitanomaru'):
    rg,tri=get(k)
    if k in w['placements']:
        pose=[list(p['xyz']) for p in w['placements'][k]['objects']]
        models=[p['asset'] for p in w['placements'][k]['objects']]
    else:
        models=['HOBJ-004','HOBJ-001','teoke']; xx,_,zz=map_ids[k]['anchor']
        pose=[[x,rg.sample([x,z])-float(obj[a][0][:,:,1].min()),z] for a,x,z in zip(models,[xx+.8,xx+1.45,xx+1.98],[zz+.8,zz+.7,zz+.98])]
    records=[]
    relevant=next(a for a in ledger['facilities'] if a['id']=='y7-'+k)
    rpos=np.array(relevant['positionLocal']); rw,_,rd=relevant['dimensions']
    # R7 markers are approximate known envelopes only. For fence, scene geometry posts along a single centerline. 
    clo=rpos[[0,2]]-np.array([rw,rd])/2; chi=rpos[[0,2]]+np.array([rw,rd])/2
    bbox=[aabb(obj[a][0],p) for a,p in zip(models,pose)]
    for i,(a,p) in enumerate(zip(models,pose)):
        contact_row=contact(obj[a][0],p,rg);contact_row.pop('clearanceVertices',None)
        p_xz=np.array(p)[[0,2]]; thebb=bbox[i]
        radius=float(np.linalg.norm(np.asarray(thebb[1])[[0,2]]-np.asarray(thebb[0])[[0,2]])/2)
        records.append({'id':a,'translation':p,'file':w['objects'][a]['display'],'aabb':thebb,'contact':contact_row,
                        'centreToR7ReferenceEnvelopeM':near_box(p_xz,clo,chi),
                        'footprintMayOverlapR7ReferenceEnvelope': bool(np.all(np.asarray(thebb[0])[[0,2]]<=chi) and np.all(np.asarray(thebb[1])[[0,2]]>=clo)),
                        'minCentroidToSchematicLinkM':min(p_dist(p_xz,u,v) for u,v in routes),
                        'collisionBroadPhase':[models[j] for j in range(len(models)) if j!=i and collision(thebb,bbox[j])]})
    # Local visualization window only. Preserve original source triangles as records in model-relative units.
    origin=[float(pose[0][0]),float(pose[0][1]),float(pose[0][2])]
    sels=np.all((tri[:,:,[0,2]]-np.asarray(origin)[[0,2]]).min(1)<[4.5,3.5],axis=1)&np.all((tri[:,:,[0,2]]-np.asarray(origin)[[0,2]]).max(1)>[-4.5,-3.5],axis=1)
    reduced=np.round(tri[sels]-origin,6).reshape(-1,3).tolist()
    placements[k]={'name':map_ids[k]['name'],'type':'仮の兵糧置き場' if k=='honmaru' else ('仮の水場' if k=='ninomaru' else '仮の運搬・見張り準備'),'origin':origin,'terrainTriangles':reduced,'objects':records,'nearbyR7Facility':relevant['id'],'nearbyR7EnvelopeXZ':[clo.tolist(),chi.tolist()]}
for d in details:
    d['contact'].pop('clearanceVertices',None)
    for u in d['contact'].get('supportInterfaces',[]):u.pop('clearanceVertices',None)
    if 'objectToTopPatches' in d['contact']:d['contact']['objectToTopPatches'].pop('clearanceVertices',None)
sensitivity.pop('clearanceVertices',None)
result={'version':'phase4-ground-v1','coordinate':{'epsg':ledger['crs'],'originEN':ledger['localOriginEN'],'axes':'X east / Y elevation / Z south, metre'},'assetSHA256':{a:o[1] for a,o in obj.items()},'terrainSHA256':source_hash,'vatOptions':details,'coarseProxy':sensitivity,'placements':placements,
        'limits':['1m DEMの三角形を計算対象とする。観測精度や歴史地盤、沈下・摩擦・地盤支持力・安定性は示さない。','下向き全三角面の最小離隔で貫入を検出。浮きは模型最低点から6mmの帯域に完全に入る下向き面のみ。側面の干渉、ひっくり返ったモデル、閉じていない法線は別途検査。','5mmは比較閾値（実用・受入公差ではない）。接触面積は面のクリップ後の合計で、重複があれば和集合ではない。参照点はモデル原点の鉛直投影で重心でない。凸包は接触域をまたぐことがあり、安定性を表さない。','周辺建物はR7仮説の平面近似、通路は模式関係線への距離のみ。物品干渉はAABB広域判定で、重なり候補の精密検査は未実施。','E/Gは水平な仮定面、R7地形・建物資産自体は変更しない。Fは各支持材の下面の全矩形、および上面パッチの接触を比較。'] }
(out/'placement-data.json').write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
for r in details:
    d=r['contact'];print(r['label'],*(r['sourceProxy'][k]*1000 for k in ('gapM','penetrationM')),d['classification'],d['maxGapBaseM'],d['maxPenetrationAnyDownfaceM'],[p['classification'] for p in d.get('supportInterfaces',[])])
print('coarse2m',sensitivity)
for k,r in placements.items():print(k,[(a['id'],a['contact']['classification'],a['collisionBroadPhase'],a['footprintMayOverlapR7ReferenceEnvelope']) for a in r['objects']])

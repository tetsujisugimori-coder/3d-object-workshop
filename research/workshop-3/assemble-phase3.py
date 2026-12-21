from glb_metrics import *
from copy import deepcopy
o=json.loads((root/'household-baseline.json').read_text())
baseline=deepcopy(o)
for f,v in baseline['metrics'].items(): assert hashlib.sha256((root/'assets'/f).read_bytes()).hexdigest()==v['sha256']
def asset(k,n): 
 a='W3-'+k;o['objects'][a]={'name':n,'display':a+'-display.glb','light':a+'-light.glb'}
 for f in [o['objects'][a]['display'],o['objects'][a]['light']]:
  x=metrics(root/'assets'/f);assert abs(x['bounds_m'][0][1])<.0001;o['metrics'][f]=x
 return a
p,j,m,s,r,f=(asset(k,n) for k,n in zip(['pot','jar','mortar','sandal','rainwear','frame'],['煮炊きの鍋','陶製の甕','臼・杵','草鞋','蓑・笠','背負子']))
o['sets']={'kitchen':{'name':'炊事場','members':[[p,-.66,-.28],[j,.09,-.38],[m,.63,-.29],['AGAV-water-vat',-.62,.48],['teoke',.09,.47],['hishaku',.64,.46]],'why':'歴史展示の作業場仮説。各品の出土場所や山中城の炊事場ではない。'},'stores':{'name':'兵糧保管','members':[['HOBJ-001',-.72,.21],['HOBJ-003',0,.1],['HOBJ-004',.72,.14],[j,0,-.59]],'why':'米俵と容器の保管場面。建物・保管内容とも未比定。'},'transport':{'name':'運搬と身支度','members':[[s,-.73,.3],[r,.0,.49],[f,.63,.13],['AGAV-carrying-pole',0,-.46],['HOBJ-004',-.72,-.1]],'why':'草鞋・蓑笠・背負子は後世や他地域との外観比較。山中城の支給品とはしない。'},**o['sets']}
c=o['placements']['ninomaru'];sampler=ground(root/'assets'/c['terrain'])
records={}
for kind in ['height','board','plinth','relocate']:
 d=deepcopy(c);d['name']={'height':'二ノ丸・高さ補正','board':'二ノ丸・敷板','plinth':'二ノ丸・台座','relocate':'二ノ丸・位置変更'}[kind]
 for item in d['objects']:
  a,b=o['metrics'][o['objects'][item['asset']]['display']]['bounds_m'];x,y,z=item['xyz']
  def sample(x,z):
   return [sampler(x+u,z+v) for u in np.linspace(a[0],b[0],9) for v in np.linspace(a[2],b[2],9)]
  level=y+a[1]
  if kind=='relocate':
   pts=[(np.ptp(q),abs(dx)+abs(dz),x+dx,z+dz,q) for dx in np.linspace(-1.5,1.5,13) for dz in np.linspace(-1.5,1.5,13) if None not in (q:=sample(x+dx,z+dz))]
   # Only shift the arrangement altogether below; this per-item location is diagnostic, not simultaneous scene.
   if item['asset']=='AGAV-water-vat': _,_,x,z,h=min(pts);level=(min(h)+max(h))/2
   else: h=sample(x,z)
  else:
   h=sample(x,z);level=max(h)+(0.075 if kind=='board' else 0.144 if kind=='plinth' else 0)
  for old in ['proxyCornersMaxUndersideM','proxyCornersMaxOverlapM']:
   if old in item:item['baseline_'+old]=item.pop(old)
  if kind in {'board','plinth'}:
   t=.075 if kind=='board' else .144
   item['support']={'x':(a[0]+b[0])/2,'z':(a[2]+b[2])/2,'width':b[0]-a[0]+.004,'depth':b[2]-a[2]+.004,'height':t}
   item['supportGroundGapM']=max(h)-min(h)
  item.update(groundMinM=min(h),groundMaxM=max(h),xyz=[x,level-a[1],z],gapM=max(0,level-min(h)),overlapM=max(0,max(h)-level),samples=len(h))
 d['limitations']='R6現況1m DEMと模型外接範囲内81点。床・歩行・斜面の安定性は未確認。敷板・台座上面は水平だが下面の浮きは残る。場所変更は貯水桶のみ、他の配置との干渉未試験。'
 o['placements']['nino-'+kind]=d;records[kind]=d['objects']
(root/'placement-phase3.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
(root/'household-data.json').write_text(json.dumps(o,ensure_ascii=False,indent=2))

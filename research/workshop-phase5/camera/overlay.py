"""Overlay camera-only changes over the exact Phase 4 shipped art viewer (no binary changes)."""
from pathlib import Path
import argparse
import shutil

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("art_dir", type=Path, help="Directory with shipped index.html and viewer.mjs")
p.add_argument("--base-viewer", type=Path, help="Optional immutable Phase 4 viewer source, useful for repeated builds")
p.add_argument("--emit-art-dir", type=Path, help="Destination; default is art_dir")
a=p.parse_args()
base=a.base_viewer or a.art_dir/"viewer.mjs"
t=base.read_text(encoding="utf-8")
out=a.emit_art_dir or a.art_dir
out.mkdir(parents=True, exist_ok=True)

def replace(old,new):
    global t
    if t.count(old)!=1:
        raise SystemExit(f"Phase 4 viewer contract changed: {old}")
    t=t.replace(old,new,1)

replace("import * as T from 'three';","import * as T from 'three';\nimport {fitOverview,visibleBounds} from './overview.mjs';")
replace("function closeCamera(near=false){","""let overviewActive=true;
function overview(){
 overviewActive=true;
 const b=visibleBounds(group);
 // Settle the previous manual orbit before switching to the fixed full-scene bearing.
 const damp=ctl.enableDamping;ctl.enableDamping=false;ctl.update();ctl.enableDamping=damp;
 const fit=fitOverview(camera,b);
 if(fit){
  ctl.target.copy(fit.center);
  // Orbit must not clamp a narrow viewport's nominal fit (or zoom through its target).
  ctl.maxDistance=Math.max(14,fit.distance*2);
  ctl.minDistance=Math.min(.17,fit.distance*.35);
  // Keep the initial exact fit, but give manual pan/orbit/zoom useful depth coverage.
  camera.near=Math.max(1e-9,Math.min(camera.near,fit.distance*.004));
  camera.far=Math.max(camera.far,80,fit.distance*10);
  camera.updateProjectionMatrix();
  ctl.update();camera.updateMatrixWorld(true);
 }
}
ctl.addEventListener('start',()=>{overviewActive=false});
function closeCamera(near=false){
 if(!near){overview();return;}
 overviewActive=false;""")
replace("const sel=q('#scene');", """const sceneFeed=await fetch('./phase5-scenes.json').then(resp=>resp.status===404?null:resp.ok?resp.json():Promise.reject(new Error('追加展示一覧の取得に失敗しました'))).catch(error=>{console.warn(error.message);return null;});
if(sceneFeed&&typeof sceneFeed==='object'){
 for(const [id,entry] of Object.entries(sceneFeed)){
  if(Object.hasOwn(modes,id)||!/^phase5-[a-z0-9-]+$/.test(id)||!Array.isArray(entry)||entry.length!==3)continue;
  const [title,story,rows]=entry;
  if(typeof title!=='string'||typeof story!=='string'||!Array.isArray(rows)||!rows.length||!rows.every(row=>Array.isArray(row)&&row.length>=3&&row.length<=4&&(Object.hasOwn(cat,row[0])||Object.hasOwn(past,row[0]))&&row.slice(1).every(Number.isFinite)))continue;
  modes[id]=[title,story,rows];
 }
}
const sel=q('#scene');""")
replace("room.visible=sel.value", "next.updateMatrixWorld(true);room.visible=sel.value")
replace("function size(){const {width,height}=area.getBoundingClientRect();camera.aspect=width/height;camera.updateProjectionMatrix();r.setSize(width,height);}","""function size(){
 const width=area.clientWidth,height=area.clientHeight;
 if(width<1||height<1)return;
 camera.aspect=width/height;camera.updateProjectionMatrix();r.setSize(width,height);
 if(overviewActive&&group)overview();
}""")
replace("i++;}});});\n};","i++;}});});\n if(overviewActive)overview();\n};")
replace("window.__art4={scene,r,modes,","window.__art4={scene,r,modes,camera,T,")
(out/"viewer.mjs").write_bytes(t.encode("utf-8"))
shutil.copyfile(Path(__file__).with_name("overview.mjs"),out/"overview.mjs")

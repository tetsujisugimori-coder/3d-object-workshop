import {Box3, Matrix4, Vector3} from 'three';

const corners=b=>[b.min.x,b.max.x].flatMap(x=>[b.min.y,b.max.y].flatMap(y=>[b.min.z,b.max.z].map(z=>new Vector3(x,y,z))));
/** Scope intentionally selected by caller. Hidden compositions, lights and aids do not contribute. */
export function visibleBounds(roots,{include=o=>o.isMesh && o.userData.overviewExclude!==true}={}) {
  const out=new Box3(),instance=new Matrix4(),world=new Matrix4();
  for(const root of Array.isArray(roots)?roots:[roots]){
    if(!root)continue;
    let excluded=false;
    for(let o=root;o;o=o.parent)if(!o.visible || o.userData.overviewExclude===true){excluded=true;break;}
    if(excluded)continue;
    root.updateWorldMatrix(true,true);
    function visit(o){
      if(!o.visible || o.userData.overviewExclude===true)return;
      if(include(o)&&o.geometry){
        let local=o.geometry.boundingBox;
        if(o.isSkinnedMesh){o.computeBoundingBox();local=o.boundingBox;}
        else if(!local){o.geometry.computeBoundingBox();local=o.geometry.boundingBox;}
        if(local&&!local.isEmpty()){
          if(o.isInstancedMesh){
            for(let i=0;i<o.count;i++){
              o.getMatrixAt(i,instance);
              out.union(local.clone().applyMatrix4(world.multiplyMatrices(o.matrixWorld,instance)));
            }
          }else out.union(local.clone().applyMatrix4(o.matrixWorld));
        }
      }
      o.children.forEach(visit);
    }
    visit(root);
  }
  return out;
}

/** Unparented camera. marginX,Y are fractions of total viewport per edge; default 6% each edge.
 * Empty or invalid selection leaves user view unchanged. Bounds must be recomputed on asset/visibility changes. */
export function fitOverview(camera,bounds,{toward=new Vector3(1.04,.86,1.18),aspect=camera.aspect,marginX=.06,marginY=.06}={}){
  if(!bounds||bounds.isEmpty())return null;
  if(!Number.isFinite(aspect)||aspect<=0||![marginX,marginY].every(m=>Number.isFinite(m)&&m>=0&&m<.49)||
     ![...bounds.min.toArray(),...bounds.max.toArray(),...toward.toArray()].every(Number.isFinite)||!toward.lengthSq())return null;
  const radial=toward.clone().normalize(),right=new Vector3().crossVectors(camera.up,radial);
  if(right.lengthSq()<1e-12)return null;
  right.normalize();
  const up=new Vector3().crossVectors(radial,right);
  const center=bounds.getCenter(new Vector3());
  const radius=bounds.getSize(new Vector3()).length()/2;
  const pad=Math.max(radius*.025,1e-9,Math.max(...center.toArray().map(Math.abs))*Number.EPSILON*128);
  const limits=[1-2*marginX,1-2*marginY];
  const p=corners(bounds).map(c=>{c.sub(center);return [c.dot(right),c.dot(up),c.dot(radial)]});
  let d=Math.max(...p.map(v=>v[2]))+pad;
  if(camera.isPerspectiveCamera){
    const t=Math.tan(camera.getEffectiveFOV()*Math.PI/360);
    for(const [x,y,z] of p)d=Math.max(d,z+Math.max(Math.abs(x)/(t*aspect*limits[0]),Math.abs(y)/(t*limits[1]))+pad);
    camera.aspect=aspect;
  }else if(camera.isOrthographicCamera){
    const h=Math.max(pad,...p.map(([x,y])=>Math.max(Math.abs(x)/(aspect*limits[0]),Math.abs(y)/limits[1])))+pad;
    Object.assign(camera,{left:-h*aspect*camera.zoom,right:h*aspect*camera.zoom,bottom:-h*camera.zoom,top:h*camera.zoom});
    d+=radius;
  }else throw new TypeError('Expected a perspective or orthographic camera');
  const depths=p.map(v=>d-v[2]);
  camera.near=Math.max(pad*.01,Math.min(...depths)-pad*.5);
  camera.far=Math.max(camera.near+pad,Math.max(...depths)+pad);
  camera.position.copy(center).addScaledVector(radial,d);
  camera.lookAt(center);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  return {center,distance:d};
}

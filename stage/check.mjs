import assert from 'node:assert/strict';
import {cloth,modes,clothDimensions as d} from './deform.mjs';
const N=32,M=40;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const frames=[0,.5,1,1.5,2,2.5,3,3.5,4];
const res=[];
for(const mode of modes){
 let lo=1,hi=1,clear=1;
 for(const t of frames){
  for(let j=0;j<=M;j++)for(let i=0;i<=N;i++){
   const u=i/N,v=j/M,p=cloth(u,v,mode,t),flat=cloth(u,v,'flat',0);
   if(!i||!j)assert.deepEqual(p,flat,'sewn edge changed');
   clear=Math.min(clear,p[0]-.031);
   if(i){const r=dist(p,cloth((i-1)/N,v,mode,t))/(d.width/N);lo=Math.min(lo,r);hi=Math.max(hi,r);}
   if(j){const r=dist(p,cloth(u,(j-1)/M,mode,t))/(d.height/M);lo=Math.min(lo,r);hi=Math.max(hi,r);}
  }
  assert.ok(hi<1.06&&lo>.94,'unreasonable edge length');assert.ok(clear>.012,'pole separation');
 }
 for(let j=0;j<=M;j++)for(let i=0;i<=N;i++)
  assert.ok(dist(cloth(i/N,j/M,mode,0),cloth(i/N,j/M,mode,d.period))<1e-12,'loop seam');
 res.push({mode,minEdgeRatio:lo,maxEdgeRatio:hi,minPlaneAxisMarginM:clear,sampledFrames:frames.length});
}
for(const a of [[-.5,.1,'flat',0],[0,0,'bad',0],[0,1.01,'flat',0],[0,0,'flat',NaN]])assert.throws(()=>cloth(...a));
console.log(JSON.stringify({results:res,negative:4},null,2));

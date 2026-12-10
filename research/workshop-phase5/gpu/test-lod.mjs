import assert from 'node:assert/strict';
import {keepDetail} from './lod-policy.js';
const cases=[[100,100,undefined,true],[101,100,undefined,false],[105,100,true,true],[105,100,false,false],[95,100,true,true],[95,100,false,false],[111,100,true,false],[89,100,false,true]];
for(const [distance,edge,old,expected] of cases)assert.equal(keepDetail(distance,edge,old),expected);
for(const bad of [NaN,-1,Infinity])assert.throws(()=>keepDetail(bad,100),RangeError);
let state=true, stable=0, baseline=0, previous=true;
for(const distance of [99,101,99,101,99,101,99,101,99,101,99,101]){
 const s=keepDetail(distance,100,state), b=distance<=100;
 stable+=(state!==s);baseline+=(previous!==b);state=s;previous=b;
}
assert.equal(stable,0);assert.equal(baseline,11);
console.log('12/12 LOD rule and boundary-noise contrast');

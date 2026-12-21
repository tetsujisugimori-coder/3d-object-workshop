const tau=2*Math.PI;
export const clothDimensions={width:.70,height:1.76,left:.048,top:2.70,period:4};
export const modes=['flat','drape','fold','wind'];
export function cloth(u,v,mode,t=0){
 if(![u,v,t].every(Number.isFinite)||u<0||u>1||v<0||v>1||!modes.includes(mode))throw new Error('invalid cloth parameter');
 const {width,height,left,top,period}=clothDimensions;
 const k=u*v,x=left+width*u,z=top-height*v;
 if(mode==='flat'||k===0)return [x,z,0];
 if(mode==='drape')return [x-.008*k*u,z-.018*k*u,.018*k];
 if(mode==='fold')return [x-.008*k*u,z-.018*k*u,.029*k*Math.sin(tau*(1.65*u-.4*v))];
 return [x-.008*k*u,z-.018*k*u,.037*k*Math.sin(tau*(t/period+1.1*u-.55*v))];
}

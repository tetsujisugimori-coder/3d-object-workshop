// Schmitt trigger. Ratios are experimental, not a project-wide standard.
export function keepDetail(distance, edge, previous, ratio=.1) {
 if(!Number.isFinite(distance)||distance<0||!Number.isFinite(edge)||edge<=0||!Number.isFinite(ratio)||ratio<0||ratio>=1) throw new RangeError('invalid LOD input');
 if(previous===undefined)return distance<=edge;
 return previous?distance<=edge*(1+ratio):distance<=edge*(1-ratio);
}

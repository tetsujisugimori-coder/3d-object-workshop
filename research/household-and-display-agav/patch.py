from pathlib import Path
s=Path('original.html').read_text()
a='window.flagStage={state:"loading",bench:qu};'
assert s.count(a)==1
audit="""window.flagStage.counterAudit=(n,mode,on=true,face='front')=>{
 const field=document.querySelector('#side');
 field.value=face;bl('rows'); El(n,mode);
 let p=[]; Ii.children.forEach((flag,i)=>{const f=mesh=>{if(!mesh.isMesh)return;mesh.frustumCulled=on;p.push({i,name:mesh.geometry.name||'None',tris:(mesh.geometry.index?.count??mesh.geometry.attributes.position.count)/3,
 instance:mesh.count||1,submitted:false});const row=p.at(-1);mesh.onAfterRender=()=>row.submitted=true;};
 flag.traverse(f);});
 Gn();
 const expected=p.reduce((a,b)=>a+b.tris*b.instance,0);
 return {on,face,n,mode,viewport:[innerWidth,innerHeight],stage:[ii.clientWidth,ii.clientHeight],expected,observed:dn.info.render.triangles,
 calls:dn.info.render.calls,renderedFromCallbacks:p.filter(q=>q.submitted).reduce((a,b)=>a+b.tris*b.instance,0),
 callsFromCallbacks:p.filter(q=>q.submitted).length,notSubmitted:p.filter(q=>!q.submitted)};
};"""
Path('diagnostic.html').write_text(s.replace(a,a+audit))

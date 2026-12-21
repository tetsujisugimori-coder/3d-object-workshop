import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve,join} from 'node:path';
import {tmpdir} from 'node:os';
const [bundler,out]=process.argv.slice(2),base=resolve(new URL('.',import.meta.url).pathname);
const tmp=mkdtempSync(join(tmpdir(),'flag-stage-'));
try{
 const app=join(tmp,'bundle.js');
 execFileSync(bundler,[join(base,'viewer.mjs'),'--bundle','--minify','--format=esm','--alias:three='+join(base,'../vendor/build/three.module.js'),'--alias:three/addons='+join(base,'../vendor/addons'),'--outfile='+app]);
 const inline={asset:'data:model/gltf-binary;base64,'+readFileSync(join(base,'../sengoku/media/nobori-lite.glb')).toString('base64'),poster:'data:image/jpeg;base64,'+readFileSync(join(base,'../sengoku/media/plain.jpg')).toString('base64')};
 const html=readFileSync(join(base,'index.html'),'utf8').replace(/<script type="importmap">[^<]*<\/script>/,'')
 .replace('src="../sengoku/media/plain.jpg"','src="'+inline.poster+'"')
 .replace('<script type=module src="./viewer.mjs"></script>',()=>'<script>globalThis.stageInline='+JSON.stringify(inline)+'</script><script type=module>'+readFileSync(app,'utf8').replace(/<\/script/gi,'<\\/script')+'</script>');
 writeFileSync(out,html);
} finally {rmSync(tmp,{recursive:true,force:true});}

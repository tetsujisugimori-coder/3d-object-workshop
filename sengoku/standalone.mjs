// node sengoku/standalone.mjs path/to/esbuild absolute-output.html
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
const base=fileURLToPath(new URL('./',import.meta.url)),[bundler,out]=process.argv.slice(2);
const temp=mkdtempSync(join(tmpdir(),'sengoku-'));
try{
const bundle=join(temp,'viewer.js');
execFileSync(bundler,[join(base,'viewer.mjs'),'--bundle','--format=esm','--minify','--alias:three='+join(base,'../vendor/build/three.module.js'),'--alias:three/addons='+join(base,'../vendor/addons'),'--outfile='+bundle]);
const uris=Object.fromEntries(['nobori.glb','nobori-hojo.glb','nobori-toyotomi.glb','sashimono.glb','sashimono-hojo.glb','sashimono-toyotomi.glb','plain.jpg','crest.jpg','rear.jpg','detail.jpg','exploded.jpg'].map(f=>[f,'data:'+(f.endsWith('.glb')?'model/gltf-binary':'image/jpeg')+';base64,'+readFileSync(join(base,'media',f)).toString('base64')]));
const html=readFileSync(join(base,'index.html'),'utf8')
.replace(/<script type="importmap">[^<]+<\/script>/,'')
.replace('<script type="module" src="./viewer.mjs"></script>',()=>'<script>globalThis.sengokuInline='+JSON.stringify(uris)+'</script><script type="module">'+readFileSync(bundle,'utf8').replace(/<\/script/gi,'<\\/script')+'</script>')
.replace('src="./media/plain.jpg"','src="'+uris['plain.jpg']+'"')
.replace('<a href="../" id="workshop">3D造形工房</a>','<span>3D造形工房</span>');
writeFileSync(out,html);
}finally{rmSync(temp,{recursive:true,force:true});}

import { mkdir, cp, writeFile } from 'node:fs/promises';
import path from 'node:path';
const dest=process.argv[2] || 'dist';
if (path.resolve(dest) === process.cwd()) throw Error('Build to a separate directory');
await mkdir(dest,{recursive:true});
for (const f of ['index.html','style.css','gallery.mjs','watch-viewer.mjs','room.mjs','andon.html','andon.mjs','andon.css','vendor','assets','data','nishiki/index.html','nishiki/viewer.mjs','nishiki/media','sengoku/index.html','sengoku/viewer.mjs','sengoku/media']) await cp(f,path.join(dest,f),{recursive:true});
await writeFile(path.join(dest,'.nojekyll'),'');

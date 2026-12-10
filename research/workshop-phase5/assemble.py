"""Select immutable phase-4 household inputs, then apply an isolated phase-5 overlay."""
import argparse,hashlib,shutil,zipfile,json
from pathlib import Path,PurePosixPath

R4='7363c022ea81df5b01f7312478cbd0aaed1ea06b5e9c8d97afec93b21ba75a20'
sha=lambda b:hashlib.sha256(b).hexdigest()
base=Path(__file__).resolve().parent
def safe(n):
    p=PurePosixPath(n)
    return not p.is_absolute() and '..' not in p.parts and '\\' not in n and len(p.parts)>0
def policy(n):
    # Embedded phase-3 special museum is not a phase-5 household input.
    return n in ['portal.css','device-test.html','device-test.js',
                 'phase3/flags/asset.glb','phase3/flags/results-phase3.json'] or (
           n.startswith(('art/','gpu/','ground/')) and
           PurePosixPath(n).suffix.lower() in ('.html','.mjs','.cjs','.js','.md','.py','.glb','.blend','.json','.png','.txt','.jpg')) or (
           n.startswith(('art/vendor/','phase3/vendor/','phase3/assets/')) and
           PurePosixPath(n).suffix.lower() in ('.glb','.mjs','.js',''))
def extract(old,root):
    if sha(old.read_bytes())!=R4: raise SystemExit('Phase 4 original SHA-256 mismatch')
    with zipfile.ZipFile(old) as z:
        cases=[n for n in z.namelist() if not n.endswith('/')]
        if len(cases)!=len(set(cases)) or any(not safe(n) for n in cases): raise SystemExit('archive path or duplicate')
        manifest=dict((i.split('  ',1)[1].removeprefix('./'),i.split('  ',1)[0]) for i in z.read('SHA256SUMS').decode('utf-8-sig').splitlines() if '  ' in i)
        refs={}
        for n in cases:
            if not policy(n):continue
            data=z.read(n);digest=sha(data)
            if digest!=manifest.get(n): raise SystemExit('Phase 4 manifest mismatch '+n)
            f=root/n; f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
            if n.endswith(('.glb','.blend')):refs[n]=digest
        return refs
def verify(base,refs):
    for n,h in refs.items():
        if sha((base/n).read_bytes())!=h: raise SystemExit('attempted mutation of Phase 4 asset '+n)
def add_manifest(directory):
    paths=sorted(x.relative_to(directory).as_posix() for x in directory.rglob('*') if x.is_file() and not x.is_symlink() and '__pycache__' not in x.parts and x.name!='SHA256SUMS')
    (directory/'SHA256SUMS').write_text(''.join(f'{sha((directory/x).read_bytes())}  {x}\n' for x in paths),encoding='utf-8',newline='\n')
    return sorted(paths+['SHA256SUMS'])
def pack(directory,output):
    with zipfile.ZipFile(output,'x') as z:
      for n in add_manifest(directory):
        info=zipfile.ZipInfo(n,(2026,12,10,0,0,0)); info.external_attr=0o100644<<16
        z.writestr(info,(directory/n).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    with zipfile.ZipFile(output) as z:
      assert z.testzip() is None
    print(output.stat().st_size,sha(output.read_bytes()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='op',required=True)
    e=s.add_parser('extract');e.add_argument('input',type=Path);e.add_argument('output',type=Path)
    x=s.add_parser('pack');x.add_argument('folder',type=Path);x.add_argument('output',type=Path)
    a=p.parse_args()
    if a.op=='extract':
      a.output.mkdir(parents=True,exist_ok=False)
      refs=extract(a.input,a.output)
      (a.output/'BASELINE-PHASE4-GLB.json').write_text(json.dumps(refs,indent=2,sort_keys=True)+'\n',encoding='utf-8')
      for p in sorted((base/'portal').iterdir()):
        if p.suffix=='.cmd':(a.output/p.name).write_bytes(p.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
        elif p.name=='phase5-scenes.json':shutil.copyfile(p,a.output/'art'/p.name)
        else:shutil.copyfile(p,a.output/p.name)
      (a.output/'device-test.html').write_text((a.output/'device-test.html').read_text().replace('起動画面の4リンクを開ける','鑑賞室・地盤・描画画面を開ける').replace('縦横画面、戻る操作、再表示ができる','縦横切替後に全景へ戻り、物品が切れない'),encoding='utf-8')
      (a.output/'device-test.js').write_text((a.output/'device-test.js').read_text().replace('Workshop4-device-result','Workshop5-device-result'),encoding='utf-8')
    else:
      verify(a.folder,json.loads((a.folder/'BASELINE-PHASE4-GLB.json').read_text()))
      pack(a.folder,a.output)

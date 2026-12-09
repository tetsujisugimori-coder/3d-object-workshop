import hashlib, json, sys, zipfile
from pathlib import Path, PurePosixPath
def sha(b):return hashlib.sha256(b).hexdigest()
def check(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None,'CRC mismatch'
        names=z.namelist()
        assert len(names)==len(set(names)),'duplicate archive paths'
        assert not any(PurePosixPath(p).is_absolute() or '..' in PurePosixPath(p).parts or '\\' in p for p in names),'unsafe path'
        manifest={}
        for line in z.read('SHA256SUMS').decode().splitlines():
            h,p=line.split('  ',1)
            assert p not in manifest,'duplicate manifest row'
            manifest[p]=h
        assert set(manifest)==set(names)-{'SHA256SUMS'},'different manifest coverage'
        for p,h in manifest.items():assert sha(z.read(p))==h,('digest mismatch',p)
        assert {'index.html','START-WORKSHOP-4.cmd','START-WORKSHOP-4-LAN.cmd','art/index.html','ground/index.html','gpu/index.html','device-test.html'}.issubset(manifest)
        return {'bytes':Path(zip_path).stat().st_size,'sha256':sha(Path(zip_path).read_bytes()),'crc':len(names),'manifest':len(manifest)}
if __name__=='__main__':print(json.dumps(check(sys.argv[1])))

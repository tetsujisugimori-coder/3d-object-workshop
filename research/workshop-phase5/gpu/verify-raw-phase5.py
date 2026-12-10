"""Cross-check browser counts independently from GLB binary JSON and recorded populations."""
from pathlib import Path
from struct import unpack_from
import argparse, hashlib, json
P=argparse.ArgumentParser()
P.add_argument('raw',type=Path)
P.add_argument('packageRoot',type=Path)
args=P.parse_args()
def inspect(meta):
    b=(args.packageRoot/'gpu'/meta['url']).read_bytes()
    assert len(b)==meta['bytes']
    assert hashlib.sha256(b).hexdigest()==meta['sha']
    magic,version,n,l,typ=unpack_from('<4sIIII',b)
    assert (magic,version,n,typ)==(b'glTF',2,len(b),0x4E4F534A)
    j=json.loads(b[20:20+l]); parts=tri=vertices=0
    def visit(i):
        nonlocal parts,tri,vertices
        node=j['nodes'][i]
        if 'mesh' in node:
            for p in j['meshes'][node['mesh']]['primitives']:
                assert p.get('mode',4)==4
                vertices += j['accessors'][p['attributes']['POSITION']]['count']
                num=j['accessors'][p.get('indices',p['attributes']['POSITION'])]['count']
                assert num%3==0
                tri+=num//3;parts+=1
        for child in node.get('children',[]):visit(child)
    for root in j['scenes'][j.get('scene',0)]['nodes']:visit(root)
    return parts,tri,vertices
n=0
for r in json.loads(args.raw.read_text())['rows']:
    if r['status']!='PASS_MEASURED': continue
    p,t,v=inspect(r['assets']['hi'])
    lod=r['mode'].startswith('lod')
    if lod: lp,lt,lv=inspect(r['assets']['lo'])
    for f in r['frames']:
        if lod:
            h,l=f['highN'],f['lowN']
            assert h+l==r['n']
            expected=(p*bool(h)+lp*bool(l),t*h+lt*l,v*h+lv*l)
        else:
            expected=(p*(r['n'] if r['mode']=='individual' else 1),t*r['n'],v*r['n'])
        assert expected==(f['calls'],f['triangles'],f['authoredVertexRecords']), (r['kind'],r['n'],r['mode'],expected,f)
        n+=1
print(f'{n}/{n} original GLB-based frame reconciliation')

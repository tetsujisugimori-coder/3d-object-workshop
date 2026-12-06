"""Validate PR #13 proposed supply manifest, model exclusivity and failure controls."""
import json,sys
from pathlib import Path
from exclusive import FIXED,STYLES,chosen,inspect,need,sha

def verify(root):
    rows=json.loads((root/"supply-manifest.json").read_text())["assets"]
    seen=set()
    for r in rows:
        kind=r["kind"]; style=r["crest"]
        need(kind in FIXED and style in STYLES and r["grade"] in ("display","landscape"),"unknown type")
        lite=r["grade"]=="landscape"; key=(kind,"lite" if lite else style)
        need(key not in seen and (not lite or style=="none"),"duplicate or light crest")
        expected=kind+("-lite" if lite else "-"+style if style!="none" else "")+".glb"
        need(r["filename"]==expected and r["asset"]==FIXED[kind][2],"asset filename or ID mismatch")
        val=inspect((root/expected).read_bytes(),kind,style,lite)
        need(all(val[x]==r[x] for x in val),"manifest differs")
        need(r["source_sha256"]==FIXED[kind][1 if lite else 0],"source mismatch")
        need(not lite or val["triangles"]==2180,"light budget")
        print(expected, val)
        seen.add(key)
    need(len(seen)==8,"incomplete manifest")
    return rows

root=Path(sys.argv[1])
rows=verify(root)
def reject(fn,tag):
    try:
        fn()
    except (ValueError,StopIteration):
        print("rejected",tag)
    else:
        raise RuntimeError("negative accepted: "+tag)
plain=(root/"nobori.glb").read_bytes()
hojo=(root/"nobori-hojo.glb").read_bytes()
reject(lambda:inspect(hojo,"nobori","none"),"crest in plain")
reject(lambda:inspect(hojo,"nobori","toyotomi"),"wrong family")
reject(lambda:inspect(plain[:-1],"nobori","none"),"truncated binary")
reject(lambda:chosen(hojo,"none"),"different source contract")
if len(sys.argv)>2:
    p=(Path(sys.argv[2])/"nobori.glb").read_bytes()
    need(sha(p)==FIXED["nobori"][0],"negative source mismatch")
    reject(lambda:inspect(p,"nobori","hojo"),"two crests in generic viewer")

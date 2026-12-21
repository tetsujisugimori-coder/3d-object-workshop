"""Consolidate the fixed #13 display GLBs into exclusive variants; keep source immutable.

python3 sengoku/exclusive.py ORIGINAL_GLB_DIRECTORY LITE_GLB_DIRECTORY OUTPUT_MEDIA_DIRECTORY
"""
import copy
import hashlib
import json
import struct
import sys
from pathlib import Path

FIXED = {
    "nobori": ("75ecb015eb49b3d343b5e50ea40b506f71eb06a6ff9226e1ba0c65860fe0ba60", "02d79f8e1c9a4d7d111f25581e11070dea8734dd8d351572e38e7b84df879d17", "HOBJ-006-P01", 2.81, 0.0),
    "sashimono": ("10e73ec72480405497c8941e2b8d561f564dc04c279ea1682f762d9a2f666ea5", "d3cac2498c4757602cc487f30820040db66d6b012c4633e300c392282b4b5323", "HOBJ-005-P01", 1.16, -.28),
}
STYLES = ("none", "hojo", "toyotomi")
def need(ok, message):
    if not ok:
        raise ValueError(message)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def read(b):
    need(len(b) >= 28 and struct.unpack_from("<4sII", b) == (b"glTF", 2, len(b)), "bad GLB header")
    size, typ = struct.unpack_from("<I4s", b, 12)
    need(typ == b"JSON" and 20 + size + 8 <= len(b), "bad GLB JSON chunk")
    j = json.loads(b[20:20+size])
    size2, typ2 = struct.unpack_from("<I4s", b, 20+size)
    need(typ2 == b"BIN\0" and size2 == len(b)-28-size, "bad GLB binary chunk")
    need(len(j.get("buffers", [])) == 1 and "uri" not in j["buffers"][0]
         and abs(size2-j["buffers"][0]["byteLength"]) <= 3, "nonlocal BIN")
    return j, b[28+size:]
def write(j, bin):
    js = json.dumps(j, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    js += b" " * (-len(js)%4)
    bin += b"\0" * (-len(bin)%4)
    return (struct.pack("<4sII", b"glTF",2,len(js)+len(bin)+28)
            + struct.pack("<I4s",len(js),b"JSON") + js
            + struct.pack("<I4s",len(bin),b"BIN\0") + bin)
def chosen(source, style):
    need(style in STYLES, "unknown style")
    j, raw = read(source)
    need(set(j) <= {"asset","scene","scenes","nodes","materials","meshes","accessors","bufferViews","buffers"},
         "unsupported optional GLB features")
    need(len(j["scenes"]) == 1 and j.get("scene",0) == 0
         and j["scenes"][0]["nodes"] == list(range(len(j["nodes"])))
         and all(set(n) <= {"name","mesh","translation","rotation","scale"} for n in j["nodes"]), "not flat fixed scene")
    marks=[n["name"].rsplit("_",1)[1] for n in j["nodes"] if "_mark_" in n["name"]]
    need(sorted(marks)==["hojo","toyotomi"],"fixed input crest membership")
    out = {"asset":copy.deepcopy(j["asset"]),"scene":0,"scenes":[{"name":"Scene","nodes":[]}],
           **{k:[] for k in ("nodes","materials","meshes","accessors","bufferViews","buffers")}}
    packed = bytearray()
    pairs = {k:{} for k in ("materials","meshes","accessors","bufferViews")}
    def convert(k, idx):
        if idx in pairs[k]:
            return pairs[k][idx]
        old=copy.deepcopy(j[k][idx])
        if k=="bufferViews":
            need(old["buffer"]==0,"unsupported buffer")
            p=old.get("byteOffset",0); n=old["byteLength"]
            need(0<=p<=p+n<=len(raw),"bufferView out of range")
            packed.extend(b"\0"*(-len(packed)%4))
            old["byteOffset"]=len(packed)
            packed.extend(raw[p:p+n])
        elif k=="accessors":
            if "bufferView" in old:
                old["bufferView"]=convert("bufferViews",old["bufferView"])
            if "sparse" in old:
                for child in ("indices","values"):
                    old["sparse"][child]["bufferView"]=convert("bufferViews",old["sparse"][child]["bufferView"])
        elif k=="meshes":
            for p in old["primitives"]:
                need(set(p)<={"attributes","indices","material","targets","mode"}, "unsupported primitive")
                p["indices"]=convert("accessors",p["indices"])
                p["material"]=convert("materials",p["material"])
                p["attributes"]={x:convert("accessors",a) for x,a in p["attributes"].items()}
                if "targets" in p:
                    p["targets"]=[{x:convert("accessors",a) for x,a in t.items()} for t in p["targets"]]
        else:
            need(not ({"extensions","normalTexture","emissiveTexture","occlusionTexture"} & old.keys())
                 and not (set(old.get("pbrMetallicRoughness",{})) & {"baseColorTexture","metallicRoughnessTexture"}),
                 "unsupported material")
        pairs[k][idx]=len(out[k]); out[k].append(old)
        return pairs[k][idx]
    for n in j["nodes"]:
        if "_mark_" in n["name"] and not (style!="none" and n["name"].endswith("_"+style)):
            continue
        nn=copy.deepcopy(n); nn["mesh"]=convert("meshes",nn["mesh"])
        out["scenes"][0]["nodes"].append(len(out["nodes"])); out["nodes"].append(nn)
    out["buffers"]=[{"byteLength":len(packed)}]
    return write(out,packed)
def inspect(b, kind, style, lite=False):
    j,_=read(b)
    marks=[(n["name"],n["mesh"]) for n in j["nodes"] if "_mark_" in n["name"]]
    meshes=[(m["name"],i) for i,m in enumerate(j["meshes"]) if "_mark_" in m["name"]]
    exp=[] if style=="none" else [kind+"_mark_"+style]
    need([n for n,_ in marks]==exp and [n for n,_ in meshes]==exp and marks==meshes,"visible or latent crest mismatch")
    need(len(j["nodes"])==(22+len(exp)) and len(j["meshes"])==len(j["nodes"]),"part count mismatch")
    need(len(j["scenes"])==1 and j["scenes"][0]["nodes"]==list(range(len(j["nodes"]))),"scene root mismatch")
    need(sum("_tie_" in n["name"] for n in j["nodes"])==8, "tie count mismatch")
    need(not j.get("images") and not j.get("textures"),"unexpected texture data")
    acc=j["accessors"]
    prim=[p for m in j["meshes"] for p in m["primitives"]]
    need(all(p.get("mode",4)==4 and acc[p["indices"]]["count"]%3==0 for p in prim),"not indexed triangles")
    tri=sum(acc[p["indices"]]["count"]//3 for p in prim)
    morphs=[p.get("targets",[]) for p in prim]
    need(sum(bool(t) for t in morphs)==(0 if lite else 9+len(exp)) and all(len(t) in (0,2) for t in morphs), "morph mismatch")
    pole=next(n for n in j["nodes"] if n["name"].startswith(kind+"_pole") and "joint" not in n["name"])
    a=acc[j["meshes"][pole["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
    zmin,zmax=FIXED[kind][4],FIXED[kind][3]
    need(abs((max(a["max"])-min(a["min"]))-(zmax-zmin))<.0001
         and abs(pole["translation"][1]-(zmax+zmin)/2)<.0001,"pole axis, origin or units mismatch")
    return dict(triangles=tri, bytes=len(b), sha256=sha(b), parts=len(j["nodes"]))
def main():
    src,lite,dst=map(Path,sys.argv[1:]); dst.mkdir(parents=True,exist_ok=True)
    allrows=[]
    for kind,(expected,expected_lite,asset,ymax,ymin) in FIXED.items():
        original=(src/(kind+".glb")).read_bytes()
        scene=(lite/(kind+"-lite.glb")).read_bytes()
        need(sha(original)==expected and sha(scene)==expected_lite,"fixed input SHA mismatch")
        for style in STYLES:
            data=chosen(original,style)
            name=kind+("-"+style if style!="none" else "")+".glb"
            info=inspect(data,kind,style)
            allrows.append(dict(filename=name,asset=asset,kind=kind,grade="display",crest=style,source_sha256=expected,**info))
            (dst/name).write_bytes(data)
        name=kind+"-lite.glb"
        info=inspect(scene,kind,"none",True)
        allrows.append(dict(filename=name,asset=asset,kind=kind,grade="landscape",crest="none",source_sha256=expected_lite,**info))
        (dst/name).write_bytes(scene)
    manifest=dict(schema=1,revision="p02-candidate",historic_attribution="reference_inference_not_verified_use",
                  basis={"head":"a8a1d5a495783ccef90a7bfe3a030d65b6a7b771","tree":"1e2a96786c2c71c38fff7a109e9b794dbc704a7f"},
                  axis="right-handed glTF Y-up",units="m",attachment={
                    "nobori":{"origin":[0,0,0],"use":"pole foot on terrain","pole_span_y_m":[0,2.81]},
                    "sashimono":{"origin":[0,0,0],"use":"reference body-back attachment datum; not ground placement","pole_span_y_m":[-.28,1.16],"fitted_to_human_or_armor":False}},
                  assets=allrows)
    (dst/"supply-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":
    main()

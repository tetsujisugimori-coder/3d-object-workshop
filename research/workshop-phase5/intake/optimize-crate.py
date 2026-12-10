import copy, hashlib as h, json, struct as s, sys, pathlib
PIN="1cbf944a94870385ade881150c23ebce87532a5ff5dfe811ef2e411fad94d14f"
def sha(b): return h.sha256(b).hexdigest()
def parse(b):
    assert s.unpack_from("<4sII",b)==(b"glTF",2,len(b))
    n,k=s.unpack_from("<I4s",b,12)
    m,l=s.unpack_from("<I4s",b,20+n)
    assert (k,l)==(b"JSON",b"BIN\0") and 28+n+m==len(b)
    return json.loads(b[20:20+n]), b[28+n:]
def pack(j,b):
    a=json.dumps(j,separators=(",",":"),ensure_ascii=False).encode()
    a+=b" "*(-len(a)%4)
    b+=b"\0"*(-len(b)%4)
    return s.pack("<4sIII4s",b"glTF",2,28+len(a)+len(b),len(a),b"JSON")+a+s.pack("<I4s",len(b),b"BIN\0")+b
def read(j,b,idx):
    a=j["accessors"][idx];v=j["bufferViews"][a["bufferView"]]
    assert not ({"sparse","extensions"} & a.keys()) and "byteStride" not in v and v["buffer"]==0
    n={5126:4,5123:2}[a["componentType"]]*{"SCALAR":1,"VEC2":2,"VEC3":3}[a["type"]]
    start=v.get("byteOffset",0)+a.get("byteOffset",0)
    end=start+n*a["count"]
    assert end<=v.get("byteOffset",0)+v["byteLength"]<=len(b)
    return a,[b[x:x+n] for x in range(start,end,n)]
def tri(j,b,p):
    assert p.get("mode",4)==4 and not ({"extensions","targets"} & p.keys())
    t=sorted(p["attributes"])
    ar=[read(j,b,p["attributes"][k]) for k in t]
    ia,ir=read(j,b,p["indices"])
    assert ia["componentType"]==5123 and len(ir)%3==0 and len({len(rows) for _,rows in ar})==1
    return t,ar,[s.unpack("<H",x)[0] for x in ir]
def digest(j,b):
    accum=h.sha256()
    for mesh in j["meshes"]:
        for p in mesh["primitives"]:
            keys,ar,idx=tri(j,b,p)
            accum.update(json.dumps([mesh["name"],p["material"],keys,len(idx)]).encode())
            for i in idx:
                for _,rows in ar: accum.update(rows[i])
    return accum.hexdigest()
def convert(src):
    assert sha(src)==PIN,"fixed Antigravity light crate only"
    j,b=parse(src)
    assert set(j)==set("asset scene scenes nodes materials meshes accessors bufferViews buffers".split())
    q=copy.deepcopy(j);q["accessors"]=[];q["bufferViews"]=[];buf=bytearray();vc0=vc1=tc=pc=0
    acache={}; details=[]
    def add(a,rows,target):
        raw=b"".join(rows);a={k:v for k,v in a.items() if k not in {"bufferView","byteOffset","count"}}
        key=(json.dumps(a,sort_keys=True),raw,target)
        if key in acache:return acache[key]
        a["bufferView"]=len(q["bufferViews"]);a["count"]=len(rows)
        buf.extend(b"\0"*(-len(buf)%4))
        q["bufferViews"].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(raw),target=target))
        buf.extend(raw);ix=len(q["accessors"]);q["accessors"].append(a);acache[key]=ix
        return ix
    for old,new in zip(j["meshes"],q["meshes"]):
        for p,r in zip(old["primitives"],new["primitives"]):
            keys,ar,idx=tri(j,b,p)
            count=len(ar[0][1]);seen={};used=[];out=[]
            assert set(idx)==set(range(count)) # retain original accessor min/max
            for i in idx:
                key=tuple(rows[i] for _,rows in ar)
                if key not in seen:
                    seen[key]=len(used);used.append(i)
                out.append(seen[key])
            r["attributes"]={k:add(a,[rows[i] for i in used],34962) for k,(a,rows) in zip(keys,ar)}
            r["indices"]=add(dict(componentType=5123,type="SCALAR"),[s.pack("<H",i) for i in out],34963)
            vc0+=count;vc1+=len(used);tc+=len(out)//3;pc+=1
            details.append([old["name"],count,len({r for r in ar[keys.index("POSITION")][1]}),len(used)])
    q["buffers"]=[dict(byteLength=len(buf))];res=pack(q,bytes(buf))
    q2,bb=parse(res)
    assert digest(j,b)==digest(q2,bb)
    assert all(j[k]==q2[k] for k in ("nodes","scenes","scene","materials","asset"))
    return res,dict(input_bytes=len(src),input_sha256=sha(src),bytes=len(res),sha256=sha(res),expanded_corner_sha256=digest(q2,bb),vertices_before=vc0,vertices_after=vc1,triangles=tc,primitives=pc,parts=details)
if __name__=="__main__":
    src=sys.stdin.buffer.read() if sys.argv[1]=="-" else pathlib.Path(sys.argv[1]).read_bytes()
    out,report=convert(src)
    if len(sys.argv)>2:
        with pathlib.Path(sys.argv[2]).open("xb") as f:f.write(out)
    print(json.dumps(report))

"""Verify GLB integrity, compare ANT-crate against HOBJ-001, and assemble models-catalog.json."""
import hashlib
import json
import struct
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
V1_DIR = ROOT / "models" / "v1"
V2_DIR = ROOT / "models" / "v2"
TEX_DIR = ROOT / "textures"
REF_DIR = Path(r"C:\Users\tetsu\.gemini\antigravity\brain\46e80e52-8ecc-4bbb-82a8-03398a5714bd\scratch\ref")


def inspect_glb(path: Path) -> dict:
    raw = path.read_bytes()
    magic, ver, total, jlen, jtype = struct.unpack_from("<5I", raw, 0)
    assert magic == 0x46546C67 and ver == 2 and total == len(raw) and jtype == 0x4E4F534A, f"Bad GLB header: {path}"
    g = json.loads(raw[20:20 + jlen])
    assert g["asset"]["version"] == "2.0"
    for img in g.get("images", []):
        assert "uri" not in img, f"External image URI in {path}"
    for buf in g.get("buffers", []):
        assert "uri" not in buf, f"External buffer URI in {path}"

    bin_data = raw[20 + jlen + 8:]

    def read_acc(idx):
        a = g["accessors"][idx]
        bv = g["bufferViews"][a["bufferView"]]
        dt = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        stride = bv.get("byteStride", nc * dt.itemsize)
        return np.ndarray((a["count"], nc), dtype=dt, buffer=bin_data, offset=bv.get("byteOffset", 0) + a.get("byteOffset", 0), strides=(stride, dt.itemsize))

    def node_mat(n):
        if "matrix" in n:
            return np.asarray(n["matrix"], dtype=float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
        r = np.array([
            [1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
            [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
            [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)],
        ], dtype=float)
        m = np.eye(4, dtype=float)
        m[:3, :3] = r @ np.diag(n.get("scale", [1.0, 1.0, 1.0]))
        m[:3, 3] = n.get("translation", [0.0, 0.0, 0.0])
        return m

    pts = []
    tris = 0
    verts = 0
    normals_ok = True
    groups = {}

    def visit(ni, pm, top_group=None):
        nonlocal tris, verts, normals_ok
        n = g["nodes"][ni]
        wm = pm @ node_mat(n)
        grp = top_group or n.get("name", "Root")
        if "mesh" in n:
            mesh = g["meshes"][n["mesh"]]
            for p in mesh.get("primitives", []):
                pos = read_acc(p["attributes"]["POSITION"]).astype(float)
                if not np.isfinite(pos).all():
                    raise ValueError(f"Non-finite vertex in {path}")
                if "NORMAL" in p["attributes"]:
                    nrm = read_acc(p["attributes"]["NORMAL"]).astype(float)
                    lens = np.linalg.norm(nrm, axis=1)
                    if not np.all(np.isfinite(lens)) or np.any(lens < 0.5):
                        normals_ok = False
                else:
                    normals_ok = False
                wpos = pos @ wm[:3, :3].T + wm[:3, 3]
                pts.append(wpos)
                verts += len(pos)
                t_cnt = (read_acc(p["indices"]).size // 3) if "indices" in p else (len(pos) // 3)
                tris += t_cnt
                groups.setdefault(grp, []).append(n.get("name", ""))
        for ch in n.get("children", []):
            visit(ch, wm, grp if top_group or ("mesh" not in n) else top_group)

    for ri in g["scenes"][g.get("scene", 0)]["nodes"]:
        visit(ri, np.eye(4, dtype=float), None)

    all_pts = np.concatenate(pts, axis=0)
    lo = all_pts.min(axis=0)
    hi = all_pts.max(axis=0)
    return {
        "file": path.name,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "vertices": int(verts),
        "triangles": int(tris),
        "materials": len(g.get("materials", [])),
        "images": len(g.get("images", [])),
        "normalsValid": bool(normals_ok),
        "selfContained": True,
        "boundsMinM": [round(float(v), 5) for v in lo],
        "boundsMaxM": [round(float(v), 5) for v in hi],
        "extentsM": [round(float(hi[i] - lo[i]), 4) for i in range(3)],
        "groups": {k: len(v) for k, v in groups.items()},
    }


def main():
    build = json.loads((DATA / "build-metrics.json").read_text(encoding="utf-8"))
    tex_manifest = json.loads((TEX_DIR / "textures-manifest.json").read_text(encoding="utf-8"))

    # Inspect HOBJ-001 reference vs ANT-crate
    crate_comp = {"comparisonSubject": "戦国期物資保管用木箱（450x300x250 mm）同一条件比較"}
    if (REF_DIR / "HOBJ-001-display.glb").exists():
        crate_comp["existing_HOBJ001_display"] = inspect_glb(REF_DIR / "HOBJ-001-display.glb")
        crate_comp["existing_HOBJ001_light"] = inspect_glb(REF_DIR / "HOBJ-001-light.glb")
    crate_comp["antigravity_v1"] = inspect_glb(V1_DIR / "ANT-crate-v1.glb")
    crate_comp["antigravity_v2_display"] = inspect_glb(V2_DIR / "ANT-crate-display.glb")
    crate_comp["antigravity_v2_light"] = inspect_glb(V2_DIR / "ANT-crate-light.glb")
    (DATA / "comparison-hobj001.json").write_text(json.dumps(crate_comp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Metadata & historical distinctions per item
    meta = {
        "ANT-crate": {
            "category": "生活用品（比較対照）",
            "historicalStatus": "先行類例（草戸千軒町遺跡・一乗谷第40次）を参考にした展示仮説。全体寸法450×300×250mm・蓋仕様は推定。",
            "conjectures": ["全体寸法 450×300×250 mm", "蓋板3枚割り・裏面反り止め桟", "下端の黒ずみ経年変化"],
            "knownIssues": ["軽量版はPBR画像テクスチャを省略した単色近似のため木目表現が簡素化"],
            "v1ToV2Diff": "v1の単純板組（144三角形）に対し、v2では四隅補強縦桟・蓋裏反り止め桟・角面取り・木釘・木口/下端汚れ表現を追加（2,088三角形）。",
            "sources": [
                {"label": "広島県：草戸千軒町遺跡指定品目録（木製品PDF）", "url": "https://www.pref.hiroshima.lg.jp/uploaded/attachment/591434.pdf"},
                {"label": "朝倉氏遺跡発掘調査報告（一乗谷第40次）", "url": "https://doi.org/10.24484/sitereports.140345"}
            ],
            "partGroups": ["Crate_Body", "Crate_Lid"]
        },
        "ANT-yumi-nuriyumi": {
            "category": "武具（非機能展示CG）",
            "historicalStatus": "小田原城跡（幸田口跡付近）出土の戦国期漆塗弓（弓胎弓）を一次参考とした共通・実戦用黒漆塗弓モデル。",
            "conjectures": ["全長約2.21m・握り位置の曲線比", "静止状態の張弦シルエット", "展示用木製架台の付加"],
            "knownIssues": ["1590年段階の武将・足軽間の弓構造差は史料不足のため断定せず、共通基準として扱う"],
            "v1ToV2Diff": "v1の直線的8角断面（96三角形）を、v2では中反り・姫反りを伴う上下非対称S字曲線、角丸矩形断面、革握り・弭表現・展示台付き（784三角形）へ改修。",
            "sources": [
                {"label": "小田原市郷土文化館：展示記録（幸田口跡出土弓）", "url": "https://www.city.odawara.kanagawa.jp/public-i/facilities/kyodo/topics/exhibition2023-1.html"},
                {"label": "小田原市：北条家定書（和田家文書）", "url": "https://www.city.odawara.kanagawa.jp/public-i/facilities/kyodo/topics/exhibition-wada2022.html"}
            ],
            "partGroups": ["Yumi_Body", "Yumi_Grip", "Yumi_String", "Display_Stand"]
        },
        "ANT-yumi-shigetou": {
            "category": "武具（比較候補・非機能展示CG）",
            "historicalStatus": "文化遺産オンライン（重籐弓・江戸時代作例）を参照した装飾比較候補。1590年戦場での武将専用制式とは断定しない。",
            "conjectures": ["籐巻帯10箇所の間隔と太さ", "戦国末期東国における格式比較としての採用仮説"],
            "knownIssues": ["時代外作例（江戸時代）の比較表現であり、山中城出土事実ではない"],
            "v1ToV2Diff": "v1共通素体から、v2では重籐の籐巻リング10組と籐テクスチャを追加（1,304三角形）し、軽量版は390三角形へ削減。",
            "sources": [
                {"label": "文化遺産オンライン：重籐弓（比較参照・江戸時代）", "url": "https://online.bunka.go.jp/heritages/detail/388744"},
                {"label": "小田原市郷土文化館：展示記録", "url": "https://www.city.odawara.kanagawa.jp/public-i/facilities/kyodo/topics/exhibition2023-1.html"}
            ],
            "partGroups": ["Yumi_Body", "Yumi_Grip", "Yumi_String", "Display_Stand"]
        },
        "ANT-armor-commander": {
            "category": "戦国甲冑（武将用当世具足）",
            "historicalStatus": "文化遺産オンライン（鉄黒漆塗紺糸威異製最上胴具足）及び山中城出土甲冑部品・漆塗皮革知見に基づく武将用当世具足参考モデル。",
            "conjectures": ["無銘の記号的三日月前立（特定武将・家紋ではない）", "各部位の標準的寸法比率（全高1.65m）", "展示素体架台"],
            "knownIssues": ["草摺・佩楯間は静的クリアランスを確保したが、可動関節リグは未実装"],
            "v1ToV2Diff": "v1の円筒胴・直立草摺（3,776三角形）から、v2では桶側胴のくびれ・12本筋兜・5段錣・外開き草摺（佩楯干渉回避）・篠籠手・立挙脛当を追加（8,148三角形、部品群8分割）。",
            "sources": [
                {"label": "文化遺産オンライン：鉄黒漆塗紺糸威異製最上胴具足", "url": "https://bunka.nii.ac.jp/heritages/detail/183750"},
                {"label": "三島市公式：山中城跡環境整備事業（出土武具・漆塗皮革）", "url": "https://www.city.mishima.shizuoka.jp/page/1301.html"}
            ],
            "partGroups": ["Kabuto", "Dou", "Sode", "Kusazuri", "Haidate", "Kote", "Suneate", "DisplayStand"]
        },
        "ANT-armor-ashigaru": {
            "category": "戦国甲冑（足軽用御貸具足）",
            "historicalStatus": "戦国大名の貸与具足（御貸具足）の一般考証と山中城出土の軽快な漆塗装備知見に基づく簡素装備モデル。",
            "conjectures": ["陣笠の角度・黒漆艶消し質感", "小鰭（肩当）・3段草摺の簡略構成", "貸与番号等の銘は未記載"],
            "knownIssues": ["北条方固有の御貸具足寸法や裏書様式は未確定のため一般的参考モデルに留める"],
            "v1ToV2Diff": "v1の単純円錐笠・円柱胴（1,668三角形）から、v2では反り付き陣笠・顎紐・段差胴・2段小鰭・脛当を追加し艶を抑えた塗肌へ修正（2,896三角形）。",
            "sources": [
                {"label": "三島市公式：山中城跡環境整備事業（出土武具・漆塗皮革）", "url": "https://www.city.mishima.shizuoka.jp/page/1301.html"},
                {"label": "おだわらデジタルミュージアム", "url": "https://www.odawara-digital-museum.jp/"}
            ],
            "partGroups": ["Kabuto", "Dou", "Sode", "Kusazuri", "Kote", "Suneate", "DisplayStand"]
        },
        "ANT-matchlock": {
            "category": "火縄銃（非機能・外観限定展示CG）",
            "historicalStatus": "三島市（山中城堀底出土の鉄砲玉・大筒玉報告）及び博物館公開寸法（全長128–130cm前後）を参照した非機能・閉塞外観モデル。",
            "conjectures": ["非機能閉塞形状（銃腔・内腔・からくり内部機構は安全上完全に省略）", "博物館水平架台", "胴金3箇所の配置"],
            "knownIssues": ["AGENTS.md第9項および安全制約に従い、実銃身内腔・発火機関・製造寸法は意図的に非収録"],
            "v1ToV2Diff": "v1の角柱銃床・均一太さ筒（592三角形）から、v2では日本式頬当て曲線銃床・先細八角閉塞銃身（銃口膨らみのみ外観表現）・胴金・外形火挟シルエットを追加（1,508三角形）。",
            "sources": [
                {"label": "三島市公式：山中城跡環境整備事業（堀底出土鉄砲玉）", "url": "https://www.city.mishima.shizuoka.jp/page/1301.html"},
                {"label": "種子島開発総合センター（鉄砲館）", "url": "https://tanekan.jp/"}
            ],
            "partGroups": ["Stock_Solid", "Barrel_Solid_Exterior", "Mount_Bands", "Lock_Plate_Exterior", "Ramrod_Exterior", "Display_Stand"]
        }
    }

    catalog = {
        "schema": "antigravity-phase1-v1",
        "environment": "Galleria Windows 11 / Blender 4.3.2 / Antigravity (Gemini 4 Hydrogen)",
        "safetyNote": "All weapons/armor are non-functional closed-solid museum display CGs. No CAD manufacturing drawings, bore holes, or firing mechanisms.",
        "texturesTotalBytes": sum(t["bytes"] for t in tex_manifest),
        "textures": tex_manifest,
        "models": [],
    }
    for mid, mdata in meta.items():
        disp = inspect_glb(V2_DIR / f"{mid}-display.glb")
        lite = inspect_glb(V2_DIR / f"{mid}-light.glb")
        v1 = inspect_glb(V1_DIR / f"{mid}-v1.glb")
        binfo = build[mid]["blend"]
        catalog["models"].append({
            "id": mid,
            "title": build[mid]["title"],
            "category": mdata["category"],
            "originAxis": "Blender Z-up m / GLB Y-up m, origin at bottom-center (minY=0)",
            "scale": "1:1 Museum Display Scale (approximate historical silhouette)",
            "method": "Blender 4.3.2 Python procedural geometry + NumPy PBR PNG textures",
            "aiTool": "Antigravity (Gemini 4 Hydrogen) + Blender 4.3.2",
            "blend": binfo,
            "v1": v1,
            "display": disp,
            "light": lite,
            "triReductionPct": build[mid]["triReductionPct"],
            "byteReductionPct": build[mid]["byteReductionPct"],
            "historicalStatus": mdata["historicalStatus"],
            "conjectures": mdata["conjectures"],
            "knownIssues": mdata["knownIssues"],
            "v1ToV2Diff": mdata["v1ToV2Diff"],
            "sources": mdata["sources"],
            "partGroups": mdata["partGroups"],
        })

    (DATA / "models-catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Verified all GLBs and wrote models-catalog.json ({len(catalog['models'])} models)")


if __name__ == "__main__":
    main()

"""Evaluate compatibility & hypothetical placement of Antigravity Phase 1 models on Yamanaka Castle R7."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
YAMANAKA = Path(r"c:\Users\tetsu\3d-object-workshop antigravity\yamanaka-historical-terrain\research\r7-study\viewer")


def main():
    r7 = json.loads((YAMANAKA / "facilities-r7.json").read_text(encoding="utf-8"))
    cat = json.loads((DATA / "models-catalog.json").read_text(encoding="utf-8"))
    by_id = {m["id"]: m for m in cat["models"]}
    fac_by_id = {f["id"]: f for f in r7["facilities"]}

    # R7 architecture floor & eaves assumptions from r7-scenery.js:
    # floor = y + 0.47 m, eaves_height above floor = 3.05 m (hall) or 2.43 m (store/lookout)
    candidates = [
        {
            "scenarioId": "YAM-SCEN-01",
            "name": "物資保管場所（二ノ丸・仮設蔵）",
            "facilityId": "y7-ninomaru",
            "assets": ["ANT-crate"],
            "placementMode": "建物床面仮設（r7-scenery.js floor y+0.47m）",
            "historicalBasis": "三島市公式1301（西ノ丸・兵糧庫で生活遺物比較的多数）。二ノ丸での木箱実在は未確認（展示仮説）。",
        },
        {
            "scenarioId": "YAM-SCEN-02",
            "name": "建物内部（本丸・詰所仮説空間）",
            "facilityId": "y7-honmaru",
            "assets": ["ANT-armor-commander", "ANT-yumi-nuriyumi", "ANT-crate"],
            "placementMode": "建物床面仮設（r7-scenery.js floor y+0.47m）",
            "historicalBasis": "三島市公式1301（甲冑基本セット出土報告）。本丸建物内での武将具足展示は展示仮説。",
        },
        {
            "scenarioId": "YAM-SCEN-03",
            "name": "武具保管・見張り場所（元西櫓周辺）",
            "facilityId": "y7-motonishi-yagura",
            "assets": ["ANT-armor-ashigaru", "ANT-matchlock", "ANT-yumi-nuriyumi"],
            "placementMode": "建物床面または架台仮設（展示仮説）",
            "historicalBasis": "三島市公式1301（西櫓・出丸で武器武具出土顕著、堀底から鉄砲玉出土）。火縄銃は非機能展示CGのみ。",
        },
        {
            "scenarioId": "YAM-SCEN-04",
            "name": "人物展示組合せ候補（西ノ丸・岱崎出丸）",
            "facilityId": "y7-daizaki",
            "assets": ["ANT-armor-ashigaru", "ANT-yumi-shigetou"],
            "placementMode": "屋外参考景観（1m DEM参考標高上・傾斜未補正の要検証）",
            "historicalBasis": "出丸での武具出土報告に基づく人物装備規模比較。重籐弓は時代外比較候補のため正式採用不可。",
        },
    ]

    results = []
    for c in candidates:
        fac = fac_by_id[c["facilityId"]]
        ftype = fac.get("type", "outdoor")
        eaves_h = 3.05 if ftype == "hall" else (2.43 if ftype in ("store", "lookout") else None)
        floor_w, floor_d = fac["dimensions"][0], fac["dimensions"][2]
        dem_min, dem_max = fac.get("demGroundRangeM", [None, None])
        slope_m = round(dem_max - dem_min, 4) if dem_min is not None else None

        checks = []
        for aid in c["assets"]:
            m = by_id[aid]
            w, h, d = m["light"]["extentsM"]
            fits_eaves = (h <= eaves_h - 0.10) if eaves_h else True
            footprint_ok = (w <= floor_w * 0.5) and (d <= floor_d * 0.5)
            checks.append({
                "assetId": aid,
                "lightTriangles": m["light"]["triangles"],
                "lightBytes": m["light"]["bytes"],
                "extentsM": [w, h, d],
                "minY_m": m["light"]["boundsMinM"][1],
                "eavesClearanceM": round(eaves_h - h, 3) if eaves_h else None,
                "fitsInteriorHeight": fits_eaves,
                "fitsFloorArea": footprint_ok,
                "outdoorSlopeWarning": (c["facilityId"] == "y7-daizaki" and (slope_m or 0) > 0.05),
            })

        results.append({
            **c,
            "facilityName": fac["name"],
            "facilityDimsM": fac["dimensions"],
            "eavesClearanceBudgetM": eaves_h,
            "demGroundSlopeRangeM": slope_m,
            "totalLightTriangles": sum(x["lightTriangles"] for x in checks),
            "totalLightBytes": sum(x["lightBytes"] for x in checks),
            "assetChecks": checks,
            "adoptionStatus": "HYPOTHESIS_ONLY_NOT_SUPPLIED",
        })

    out = {
        "schema": "yamanaka-r7-compatibility-v1",
        "r7Version": r7["version"],
        "r7BaseSha": r7["base"],
        "crs": r7["crs"],
        "note": "R7正式モデルや公開サイトは変更せず、R7施設台帳寸法・座標に対する適合性評価のみを実施。すべての配置は展示仮説。",
        "scenarios": results,
    }
    (DATA / "yamanaka-fit.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote yamanaka-fit.json ({len(results)} scenarios)")


if __name__ == "__main__":
    main()

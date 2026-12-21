# 山中城向け生活小物4品 参考模型 v0.1（T）

仕様：[工房 Issue #8](https://github.com/tetsujisugimori-coder/3d-object-workshop/issues/8)。他城・集落の遺物と図像は根拠・類例として示し、下記の寸法・形態・材質色・組み方は模型用の推定。山中城での出土・使用・配置を示さない。写真・史料図版は再配布していない。正式供給・現地採用は別判定。

|資産ID|基本構造・模型上の原点/基準|根拠・限界|
|---|---|---|
|HOBJ-001 木箱|450×300×250 mm。底、長短辺の板、蓋、展示のみ木釘。底面中心・長辺X|[草戸千軒 木製品目録 pp.15–16](https://www.pref.hiroshima.lg.jp/uploaded/attachment/591434.pdf#page=15)の側板・合欠・木釘。完形・蓋は推定|
|HOBJ-002 結桶|口径280・底径240・高さ220 mm。24の側板、底、箍2本。底面中心|[一乗谷40次 表2・図56 No.939/940](https://doi.org/10.24484/sitereports.140345)の側板。完形寸法、箍、用途は推定|
|HOBJ-003 米俵|長600 mm・径380 mm。横置きで長手X、底面接点中心。包み、表面の藁、縄を分離|[東京大学史料編纂所の図像分析](https://www.hi.u-tokyo.ac.jp/personal/fujiwara/center40rakugaizu.html)の運搬類例。実寸・容量・縄本数・本城での使用は不明|
|HOBJ-004 竹籠|口径320・底径220・高240 mm。持ち手なし。底の編組、縦芯、横編み、縁。底面中心|[広島県立歴史博物館の展示](https://www.pref.hiroshima.lg.jp/site/rekishih/minitenji-r06.html)と[出土資料集成](https://www.jstage.jst.go.jp/article/hisbot/20/1/20_3/_article/-char/ja)。竹種・網目・寸法は推定|

## 正本と軽量化
BLENDの独立部材は編集可能。Blender右手系Z上m → glTF右手系Y上m (X,Z,-Y)。木箱の展示版と軽量版との差は木釘表現、桶は側板・箍の分割数、俵は藁筋の本数・端面、籠は編組密度と縁の簡略化。GLBの予算は軽量版各5,000三角形・1 MiB。全件ハッシュ・実測は manifest.json、dimensions.json（Blender、mm）。正面は箱と俵の長手が横に見える向き。容器に中身はない。
実モデル画像の撮影床・ライト・カメラはGLB・正本に含まない。CG幾何であり、実物の製法・強度・収納容量を証明しない。

## 再生成・鑑賞
Work Cloud Debian、Blenderで `OMP_NUM_THREADS=4 blender -b -t 4 --python-exit-code 1 -P build_props.py`。PNGをJPEGに変換し、Node/esbuild/Three 0.180.0で `node bundle.mjs`（通常のNode解決。別置きは `ESBUILD_MODULE` と `THREE_NODE_MODULES` で指定）。HTMLはWindows Edge／Chromeで直接開く。外部通信不要。3Dが読めなければ実画像に切替。単体と実機で異なる結果は区別する。

## 検証記録 v0.1
- GLB全8件を独自のBINアクセサー読込で実頂点から検査。SHA-256、寸法（設計値との差4 mm内）、接地（Y≒0）、水平原点、編集部位名。GLB先頭破損8対照を拒否。生記録 `checks.json`。
- 軽量版の三角形：木箱1,296、桶1,044、俵2,444、籠4,508。最大141,196 B。正面はGLB +Z側（Blender -Y）、底面中心を水平配置点とする。詳細版の縄・藁は表示用、実強度や産地を示さない。
- Chromium 141／WPE WebKit 26、各1280・390 px、file://、ネット遮断：四品×二LOD、視点・分解の操作正常。WebGL無効・同サイズGLB破損各エンジン2対照では実レンダー画像に切り替え。ブラウザー結果 `browser-results.json`。別担当レビュー、実機iPhone、本番公開、複数景観配置は結果に含まない。
- 初回に使用したBlenderのOpenImageDenoiseが未搭載でレンダー止まり。正本を改変せず再生成し、CPU Cycles（36 samples、デノイズなし）でレンダー完了。初回ログは `attempt1/build.log`。
向き90度・30 mmめり込み・材質欠落/白化の対照12件は geometry-faults.json。

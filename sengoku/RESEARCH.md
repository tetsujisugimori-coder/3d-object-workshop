# 戦国旗類・幟と背負い式旗指物 v0.1
Issue #9（親 #7、生活用品 #8 は待機）。錦の御旗 #11 とは別時代・別目的・別PR。本資産は参考形状・暫定制作物であり、山中城への正式供給・現地採用・Pages公開ではない。

## 根拠と限界
- [企画台帳・旗類調査](https://github.com/tetsujisugimori-coder/historical-experience-museum/blob/8b45bf01a85841fcc5ee46f9f616ddd6c6859941/catalog/historical-objects/flags-and-takeda.md)：HOBJ-006（無紋の幟）、HOBJ-005（装着表示用の旗指物）を維持。
- [福岡市博物館「旗指物」](https://museum.city.fukuoka.jp/archives/leaflet/283/index.html) は旗／幟の役割と多様性の比較資料。背負い式と立てる幟を別型にした。
- [東京国立博物館・指物 F-20138-4](https://emuseum.nich.go.jp/detail?content_base_id=100509&content_part_id=4&content_pict_id=0&langId=ja&webView=)：紺染絹、金箔の日輪と「無」、丈156・幅73 cmの四半旗。参考寸法の比較資料で、本模型の生成色・丈・支持を裏付けない。図像の複製なし。
- [神奈川県立歴史博物館・狭山北条氏](https://ch.kanagawa-museum.jp/exhibition/3718) および[出品目録#108](https://ch.kanagawa-museum.jp/uploads/R03_nempo.pdf#page=53)：江戸期の三鱗紋旗指物。後代の紋比較であり、1590年山中城の使用証拠ではない。
- [大阪歴史博物館・豊臣期金箔押桐文方形飾瓦](https://dom.ocm.osaka/treasure/database/175)：16世紀末の五七桐文を確認。旗の図柄・配置・配色、豊臣方の各隊での使用を裏付けない。五七桐は点と葉の自作簡略図。
- 土台・色・結び付け・各寸法は参考設計。人物モデルや実装着具、作戦上の配置は制作していない。旧武具資産は再利用していない。

## ID・寸法・座標・組み替え
|試作ID|布寸法|竿（原点から）|原点|
|---|---|---|---|
|HOBJ-006-P01|700×1760 mm|0～2810 mm|地表と主竿軸の交点|
|HOBJ-005-P01|340×850 mm|−280～1160 mm|人物背面の装着基準点。展示の台差とは別|
CAD正本ではなく Blender 編集正本。メートル、Blender Z-up、GLB Y-up、正面は GLB +Z。横竿・主竿・節・上辺4/脇4の取付布・縁・本布・紋を編集可能。再寸法変更は make.py の P を編集して再出力。衣服や鎧との固定ではなく、装着原点だけを定義。
鑑賞GLBは無紋22部材、紋付き23部材。無紋、三鱗、五七桐を別のファイルに分離し、紋付きファイルにはその紋だけを含む。旧 #13 固定版の各24部材GLBは履歴と原証拠に保持し、公開・正式供給の対象外とする。exclusive.py は不要な紋ノード・メッシュ・専用accessor・binary領域を物理的に除外し、共通形状、材質、位置、形態キーのデータを再利用する。景観用 -lite.glb は既存供給候補をバイト単位で確認してそのまま追加。無紋・静的・22部材／2,180三角形のみ。家紋付き景観GLBや実装着を意味しない。展示土台は配信GLBに含めない。無風・微風・強風は教育展示用の形状切替で、物理演算や連続風ではない。
制作データ・手続き生成形状と画像は新規。Three.jsは既存の工房vendorを使用。参照図版の転載なし。保存・公開・供給は個別に承認を確認する。

## 再生成・確認
```sh
# 元の混在GLBは旧 #13 の固定版、軽量GLBは照合済みの編集保全ZIPを使用。
python3 sengoku/exclusive.py /path/to/pr13/sengoku/media /path/to/editing-archive-assets sengoku/media
python3 sengoku/check.py sengoku/media /path/to/pr13/sengoku/media
(cd sengoku && sha256sum -c PUBLISHED.sha256)
node sengoku/standalone.mjs /absolute/path/to/esbuild /absolute/path/to/Sengoku-Flags-Exclusive.html
node scripts/build.mjs /absolute/path/to/site
```
単一HTMLは追加通信・サーバー・ZIP展開不要。画像モードでは自由回転と風切替は利用できない。動的切替・故障対照は browser.cjs。Work Cloudで制作・試験。iPhone実機は未確認。正式CIと供給は未実施。手続きと機材を確定後に正式審査する。

## 先行供給票（未供給）
用途は歴史景観・展示比較。HOBJ-006-P01 は地表原点、HOBJ-005-P01 は人物背面ローカル原点。任意寸法の変更は別版として記録する。景観用の軽量GLBは無紋・固定形状。山中城との座標合わせ、設置位置・服飾上の取り合わせ・史実適合・ライセンスの最終指定は未審査。編集正本は所有者保全用の成果物に別置き。軽量GLBは候補配信資産に同梱し、ID・版・SHA-256・三角形数・原点を media/supply-manifest.json に記録。紋・色の採用や実際の配置をこの票では許可しない。

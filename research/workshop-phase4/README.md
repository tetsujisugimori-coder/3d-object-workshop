# 3D造形工房｜第4次生活用品・支持・描画の隔離研究 BR–CC

既存 main と配信ルートは変更しない。正式受入・公開・供給の申請ではない。作品は参考景観・史料からの推定であり、山中城での発見・使用・位置を証明しない。

## 作業の再開

1. 第3次 #18 HEAD `8293c9b654d3caad6348f8fa8d01b9bcb8beb81e` / tree `4fed1867e9f5e9df24b64bceecef1f0c7fb42a06`。本人用第3次パックの SHA-256 `b075030efe93197d94da04f99ebf124d3c4257de4a65f6c44bf1729726013b11`。
2. 山中城 [R7 #98](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/98) HEAD `b50737c8a8a70f2fab6b11cd330569261970174b` / tree `2567231f304c36270131d3cb40903971abff245d`。本人用R7パックの SHA-256 `f672501298500d0b71e4e13a3f802fdd545a1a96721e9a98d4a0e9dc2e3ea9e3`。既存DEM・山中城正本を変更しない。
3. 当ディレクトリは試作ソースのレビュー用。編集正本・確認用ZIP・画像・原票は本人用提出物であり、第三者への再配布はしない。正式な閲覧用パッケージや本番サイトではない。確認版のハッシュや対象版はPRの保全票に記録。
4. 実物の地盤支持力・構造安全性、地形修正の採否、歴史的設置場所は本試験の判定外。公開案件には CI・保全認定・独立審査に加え、対象を固定した受入が必要。

## 試験の再開条件

- [既存8件棚卸し](existing-drafts.md)。正式CIは対象HEADの既存Runのみ。準備が不足する状態で自動起動させない。
- 公式保全は [中央 #29](https://github.com/tetsujisugimori-coder/git-preservation-gate/issues/29) の用途範囲を確認。v0.4.0の採用は中央の新規審査・規約解釈からで、案件への自動遡及適用なし。[v0.5.0・Drive #43](https://github.com/tetsujisugimori-coder/git-preservation-gate/pull/43) はDraft、Drive合成再取得は運用認定ではない。
- 比較の入力は、同じカメラ状態・同じ個数・同じ素材／三角形で方式間を合わせる。LOD・カリングでは三角形数が変わるため別枠。CPU側提出時間・描画間隔・GPUタイマークエリを混同しない。
- 接地検査はモデル下面および地形TINを使う幾何学的診断。1 m DEMに対するmm表示は算出桁であり実測精度ではない。地盤支持力・歴史的地表・通路確保そのものは別判定。

# BR：既存Draftごとの受入判定

2026-12-10 JST / Work Cloud / 八兵衛 / Git 2系・GitHub REST読み戻し。
基準 main: `b287ab96c3367a09369a3d35a1b638b63c6769f7` / tree `4240533c16f1e8decb8857784ed8eb4a426d1246`。
現行8件はすべてDraft・未マージ。公開・正式供給はこの棚卸しでは行わない。

## [#11 特別展示 第1便：錦の御旗（日像・月像）](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/11)
- HEAD `f300d20f08475ff8c1981121721d3c4f378230cc` / tree `a55137e0358eedab39e69e2d6d239aac9e904b8c`。PR基底 `main`。
- 技術・史料：日像・月像の固定姿勢試作。初期旗の完形現存は未確認。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：共通CI適用・認定先による原物保全・限定承認。山中城供給の対象外。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#12 共通：単一HTML鑑賞仕様 v0.1・布表現試験計画](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/12)
- HEAD `c9a119cdb8cceeaa2650ad1061714163f3a95c9b` / tree `f4bbe35962d6026246bf15285a95685f04bd84ce`。PR基底 `main`。
- 技術・史料：鑑賞仕様の文書試作。静的負対照6/6は実機の代替ではない。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：共通CIと運用承認、検証対象とした実試作品を固定。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#13 戦国旗類：幟・背負い式旗指物の参考模型と鑑賞展示（#9）](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/13)
- HEAD `d419d3dcc63c58b6a09321dff20544c767dc6056` / tree `315f69534f70fd7738fd385ecdb9f6388f843176`。PR基底 `main`。
- 技術・史料：旗の意匠を別GLB化。山中城での配置・使用の証拠なし。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：受入順は現行本文に従い #14→#12→#11→#13。#15研究は非依存。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#14 工房共通：展示資産・ブラウザー・CI実行版の検証](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/14)
- HEAD `559775db370991bd333d4dff9d857eab84b78943` / tree `6962ade2650be0c7955a7ca50fa8d1089e4af7ba`。PR基底 `main`。
- 技術・史料：共通CI。現行HEADの試験公式成功（1 Run）。提出本文の旧HEADとは別でtree同一。 正式CI：[47716252459](https://github.com/tetsujisugimori-coder/3d-object-workshop/actions/runs/47716252459) success。
- 正式受入 HOLD：原ログの正式保全・独立再取得記録と受入条件を再判定。別候補へPASSを流用しない。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#15 研究：旗の大量配置と布の段階試作](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/15)
- HEAD `e4b655f203b7cdc3bc8ebc42988b8e996bb9e721` / tree `99ffd6c2cbf75e9a8bf8aa6ff7fbe317a3e831c5`。PR基底 `exhibit/sengoku-flags-p01`。
- 技術・史料：3D反復配置と布の研究。#13が基底。従来の失敗記録を保持。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：研究成果と旗そのものの正式採否は分離。実GPU/iPhone条件は別。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#16 生活小物4品：木箱・結桶・米俵・竹籠の参考模型](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/16)
- HEAD `217a6ec93e1a5465108af851b932c4708ce2c106` / tree `38404eafe787f793cc92cf42a16c8360da2f38d6`。PR基底 `main`。
- 技術・史料：4品・GLB8体の研究版。山中城の出土・使用根拠にはならない。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：実物・史料審査、CI・証拠保全、供給先の採否承認。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#17 生活用品第2次と隔離配置・旗描画の検証記録](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/17)
- HEAD `01ff142c2e0102b05030ae881b3081d9d592222c` / tree `c783fee342c6b5c1e5cbe00c648d35cbedb490b9`。PR基底 `main`。
- 技術・史料：水場他3セット、R6隔離配置、旗の旧差分条件再現。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：二ノ丸接地、実機、CI・証拠保全、供給先受入。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。

## [#18 生活用品第3次と接地・配置試作](https://github.com/tetsujisugimori-coder/3d-object-workshop/pull/18)
- HEAD `8293c9b654d3caad6348f8fa8d01b9bcb8beb81e` / tree `4fed1867e9f5e9df24b64bceecef1f0c7fb42a06`。PR基底 `main`。
- 技術・史料：第3次6分類。所有者レビューは限定成果を支持し正式受入等はHOLD。 正式CI：現行HEAD 0件（NOT_RUN）。
- 正式受入 HOLD：正式CI、実機検証、認定先原証拠、配置の適否と供給先受入。 配布照合は正式保全・権限・保持期間の証明ではない。未提示の独立審査や実機結果はPASSにしない。


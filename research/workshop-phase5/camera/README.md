# 共通全景カメラ（第1次参照実装）

対象のワールド包絡矩形を取り、8頂点がカメラの前・後クリップと画面内の横／縦6%ずつの余白に収まる最小条件を解きます。画面の幅ではなく描画枠の内寸でaspectを設定。親階層・回転・非一様拡大縮小・インスタンス姿勢を含みます。非表示枝と `userData.overviewExclude=true` を除外します。空選択は既存視点を維持します。

呼出し側が、城域全部、曲輪、建物、展示品等のルートだけを渡します。透視・平行投影の参照関数は実装済み、展示UIは透視投影。初回・展示選択・全景復帰で適用し、全景中の画面サイズと展開状態の変化に追従。ドラッグ等で手動操作に移った後のリサイズでは手動視点を維持します。台、壁、補助線などはこの展示の収まり判定から除外しています。選択範囲を大きくすると余白が増えます。古いフレーム構成を保存する機能は本ビューア自体にないため、追加していません。

`fitOverview(camera, visibleBounds(root), {aspect, marginX, marginY})`。カメラは無親、通常の中心投影（filmOffset、view-offsetなし）が前提。画面枠を動かすたび renderer もリサイズしてください。舞台の厳密なピクセル可視性、前後関係による隠れ、透明材の有無は判定しません。動的頂点変形を使う資産、例としてシェーダ変形する旗には、その変形を包む明示的な保守的 bounds が必要です。EPSGの原座標直置きよりローカル原点を推奨します。

## 配布と試験

1. R4（造形工房第4次）の配布ZIPを独立フォルダーに展開する。
2. トラッキングされた元版から更新: `python research/workshop-phase5/camera/overlay.py <展開先>/art --base-viewer research/workshop-phase4/art/viewer.mjs`。配布版には変換不要の適用済みファイルを入れる。
3. 配布版標準ランチャーで開く。試験では対象HTTPディレクトリーを `W5_TEST_URL` で指定する（初期値 `http://127.0.0.1:8847/art/`）。
4. Node.js と Playwright（Chromium/WebKitおよび対応OSの依存関係・ブラウザーホストが必要）。通常の Node 解決で `playwright` を読めない環境は `W5_PLAYWRIGHT_MODULE` を指定。既存ブラウザーは `W5_CHROMIUM_EXECUTABLE` / `W5_WEBKIT_EXECUTABLE` を指定。特殊なChromium引数は `W5_CHROMIUM_ARGS` にJSON配列で渡す。選択は `W5_TEST_ENGINES=chromium,webkit`。
5. `node research/workshop-phase5/camera/browser-check.cjs`。結果は `W5_TEST_OUTPUT`（初期値 w5-camera-results.json）へ保存。任意の `W5_TEST_SCREENSHOTS` で実画面も保存する。
6. 数学試験: 展開済み配布の `art/vendor/build/three.module.js` を `W5_THREE_MODULE` に設定して `node --test research/workshop-phase5/camera/overview.test.mjs`。

実画面の検査では改修前の固定距離の投影を再現し、実GLBの各頂点をカメラ行列で別計算。改修実装の外接範囲を正解に使わない。強制ズームで見切れを検知できる負対照も実施し、GLB欠落から復帰、縦横切替、分解時の更新も確認。これは実機iPhoneのタッチ・性能試験や正式CI・正式受入ではありません。

追加シーンは任意の `art/phase5-scenes.json` で供給。キー `phase5-*`、値 `[名称,根拠確度を注記した説明,[[資産ID,X,Z,任意の高さ],...]]`。X/Z/高さはm、各資産は既存カタログに登録してから参照します。無効な行を含むシーンは登録しません。

第5次のパッケージ試験は環境変数 W5_PHASE5_REQUIRED=1 を付けて、追加3場面が本当に登録されることを先に確認します。JSONが読めず旧6場面だけ表示されても第5次受入をPASSにしません。

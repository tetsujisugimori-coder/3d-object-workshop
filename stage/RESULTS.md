# 戦国旗の布と配置の試作（研究用・供給対象外）

Work Cloud（Debian、Node v24.22.3、Three.js 0.180、Chromium 141.0.7390.0 SwiftShader、WPE WebKit 26.0）。単一HTML版は既定で布表現、本数は手操作で段階的に選ぶ。比較は固定草色の無紋幟 HOBJ-006-P01（軽量GLB 54,672 B、22部材、2,180三角形）。生活用品・錦旗・山中城本編の受入条件にしない。戦闘や実配置の再現ではない。

## R｜配置・描画（限定PASS）

同じ静止姿勢の固定幟を1.9 m間隔に置き、同一の画角設定・材料・原点で比較。繰り返し配置では位置のみを移し、実装着や地形との設置確認は未実施。布の色差はインスタンス属性の参考表示で、意匠・風を個別アニメーションさせた性能は未測定。

|本数|描画三角形|個別オブジェクト・ジオメトリ共有のdraw calls|部材単位InstancedMeshのdraw calls|
|---:|---:|---:|---:|
|1|2,180|22|22|
|10|21,800|220|22|
|50|109,000|1,100|22|
|100|218,000|2,200|22|
|500|1,090,000|11,000|22|

幟の三角形負荷は同じ。別途、個別ジオメトリ複製は50本までとし、50本で1,100 draw calls。各条件のrAF 7間隔とCPU submit、生成時間、レンダラーのgeometry数を収録。Chromium 1280幅で500本は、形状共有複製54.76 ms・インスタンス19.11 ms、390幅では複製41.66 ms・インスタンス114.49 ms。採取時刻・順序、動作中ソフトウェア描画の影響を除けない短時間の観測で、速度差・実機性能を保証しない。GPU専用メモリはUNKNOWN。WebKitは1本・50本の操作のみ。iPhone実機SafariはNOT_TESTED。初回読込時間と各条件の描画計測は原票JSONを参照。

## S｜布形状（限定PASS）

幅0.70 m、丈1.76 m、主竿半径最大0.031 mを固定した平面・垂れ近似・固定しわ・周期風の4形状を同一カメラ・照明・材質で切替。上端と竿側縁は固定。8区間9位相で固定辺の一致、節点・辺、竿の軸方向平面の離隔17 mm以上、周期境界を検査。基準辺長比の標本範囲は0.979～1.049。布物性・縫い目・風力・接触、人体使用は未評価。周期4秒は表示アニメーションの時間モデルで、実物の物理再現ではない。布は両面材質。再生・停止・初期化と背面表示をChromiumとWPE WebKitの1280/390幅で確認。物理シミュレーション・織りの比較は後工程。

## 再現

- `node stage/check.mjs`（入力対照4件）
- `node stage/standalone.mjs /path/to/esbuild /out/Sengoku-Flags-Cloth-and-Placement.html`
- Playwrightを利用して `PLAYWRIGHT_MODULE=/path/to/playwright node stage/browser.cjs /out/Sengoku-Flags-Cloth-and-Placement.html /out/raw /path/to/chromium /path/to/wpe`。
- 本試作は旧 `scripts/build.mjs` に登録しない。公開・供給はしていない。

# 生活小物4品 同縮尺比較（AA / AB）
元資産：3d-object-workshop PR #16 固定 HEAD `217a6ec93e1a5465108af851b932c4708ce2c106`／tree `38404eafe787f793cc92cf42a16c8360da2f38d6`。詳細・軽量の8 GLBを変更せず使用。モデルを改変せず SHA-256 と長さを読込時照合する。史実の配置、現地地形への接触、実機、供給・公開の根拠ではない。

## 共通CI組込み候補
既存の単体・契約・回帰ランを維持する。この試験は Preview 配信物に props/ の必要ファイルが明示的に含まれる候補に対する追加ゲート。現時点の build.mjs は props/ を公開ディレクトリーに配らない。候補版を本番 build ステップに追加しない。既存の Node / Playwright、ブラウザー、ループバック HTTP、証拠 artifact を共用できる。入力は exact PR #16 の `props/HOBJ-00{1,2,3,4}-{display,light}.glb` と `props/manifest.json`。チェックアウトから隔離用配信領域に `props/assembly`、これら9ファイル、既存 vendor をコピーし、次を既存 engine ループから実行する。

```sh
export TEST_HEAD="$(git rev-parse HEAD)" TEST_TREE="$(git rev-parse 'HEAD^{tree}')"
node scripts/household-browser.cjs "$base" "$engine" "evidence/$engine-household"
```

出力は `results.json` と PC・携帯幅の PNG。失敗時は非ゼロ終了。正式CIは未起動、workflowsは未変更。組付けの前に最新共通CIとPR #16権限・予算・保全・公開条件を照合する。

## 判定の意味
GLB読込、8資産のSHA/サイズ、専用に固定した寸法許容値、Y-up/m、原点、床面との接地（±6mm）、品同士の境界箱重なり（全3軸2mm超）、実WebGL描画、4品・単体切替、軽量/詳細、再入射時のカメラを検査。幅 1280 と390。8件の異常は試験用HTTPインターセプトまたはWebGL無効化だけで注入し、配信資産は変更しない。境界箱判定は体積干渉や部材接合、実地の嵌合ではない。平床上の展示から山中城の正式配置は推定しない。Chromeのソフトウェア描画およびWPEの結果は Windows/iPhone Safari 実機の代用ではない。個別模型を含む3Dはブラウザー操作で確認し、原物資産を再生成していない。

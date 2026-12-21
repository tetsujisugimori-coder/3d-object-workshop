# 工程G：3D資産制作・編集・再出力手順書

本書は、`research/antigravity-phase1/` の 3D 資産（`.blend` 正本および表示版／軽量版 `.glb`）を Blender 4.3.2 上で再編集・再出力するための実務マニュアルです。

## 1. 共通座標・縮尺・ノード規約

- **単位系**：メートル（1 Blender Unit = 1.0 m、博物館 1:1 概算スケール）
- **軸変換**：Blender 内部は Z-up（右座標系）、glTF/GLB 出力時は標準の Y-up（`export_yup=True`）へ変換。
- **原点・接地基準**：底面中央を原点とし、GLB 出力後のワールド座標で `minY = 0.0 m`（軽量版デシメート誤差は最大 `0.00053 m` ≒ 0.5 mm 以内）。
- **階層構造**：部品ごとに Blender Collection と同名の親 `Empty` ノードを作成し、その配下に各メッシュを配置。Web 展示室の「部位別単独表示」「分解表示」はこのノード名（`Kabuto`, `Dou`, `Sode`, `Kusazuri`, `Haidate`, `Kote`, `Suneate`, `DisplayStand` 等）を参照しています。
- **自己完結性**：表示版 GLB はテクスチャを内蔵（外部ファイル参照なし）。軽量版 GLB は画像テクスチャを省き、ベースカラー・粗さ・金属度パラメータのみで軽量化しています。

## 2. Blender 4.3.2 での手動編集手順

1. Windows 確認用 ZIP またはローカル作業フォルダから `models/v2/<MODEL_ID>.blend` を Blender 4.3.2 で開きます。
2. Outliner で部位コレクション（例：`ANT-armor-commander` の `Kabuto` / `Dou` / `Sode` / `Kusazuri` 等）を確認し、不要部位を非表示にしながら個別編集します。
3. 形状編集後、オブジェクトのスケール・回転が変更されている場合は `Ctrl+A` → `Apply Scale & Rotation` を実行し、底面が `Z = 0.0 m` に接していることを確認します。
4. マテリアルを調整する場合は、Shader Editor の `Principled BSDF` に接続された `textures/` の PNG（Albedo / Roughness）を差し替えます。
5. GLB を手動エクスポートする際の推奨設定（`File > Export > glTF 2.0 (.glb)`）：
   - Format: `glTF Binary (.glb)`
   - Include: 必要に応じて `Selected Objects` または全体
   - Transform: `+Y Up` を ON
   - Geometry: `Apply Modifiers` ON、`UVs` ON、`Normals` ON
   - Material: 表示版は `Export`（画像同梱）、軽量版はテクスチャノードを外し頂点削減後に再出力

## 3. コマンドラインによる一括再生成パイプライン

手続き生成スクリプトから全テクスチャ・全 `.blend`・全 `.glb`・検査台帳・4 方向レンダリングを一括再現できます（PowerShell 5.1 例）：

```powershell
# 1. 手続き PBR テクスチャ 14 点を生成
python research/antigravity-phase1/scripts/generate_textures.py

# 2. Blender 4.3.2 で全 6 モデル（v1, v2 display, v2 light, .blend）をビルド
& "<path-to>\blender.exe" --background --python-exit-code 1 --python research/antigravity-phase1/scripts/build_models.py

# 3. GLB 整合性検査・HOBJ-001 比較・台帳 JSON 生成
python research/antigravity-phase1/scripts/inspect_models.py

# 4. 山中城 R7 施設台帳に対する適合性検査（R7 側は無変更）
python research/antigravity-phase1/scripts/check_yamanaka_fit.py

# 5. Blender 4.3.2 Cycles CPU で .blend 再読込検証＋確認画像 36 枚をレンダリング
& "<path-to>\blender.exe" --background --python-exit-code 1 --python research/antigravity-phase1/scripts/render_views.py
```

## 4. 既知のハードウェア注意点（RTX 5050 Laptop GPU）

Blender 4.3.2 の Cycles CUDA バックエンドは Blackwell 世代（SM_120）の事前コンパイル済みカーネルを含まないため、`NVIDIA GeForce RTX 5050 Laptop GPU` で CUDA レンダリングを試行すると `Loading render kernels` で停止します。`scripts/render_views.py` は安定再現のため **CPU Cycles（24 スレッド / 16 samples / AgX）** を使用しています。GPU Cycles を利用する場合は Blackwell 対応版 Blender（4.4 以降または 4.5 LTS 系）での再検証が必要です。

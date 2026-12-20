# 工房共通検証と原証拠

既存の検証ワークフローを共通化する候補。公開処理・課金設定・各作品の正式受入を追加しない。既存作品資産は変更しない。

- 固定版: checkout直後に実HEAD、tree、ref、ワークフロー参照とSHA、Run/Attempt、環境を記録。PRでは通常テスト用マージコミットが対象になり、PRのHEADと同一とは仮定しない。実HEADとイベントSHAの不一致はエラー。
- 静的: 既存時計・角行灯契約と共通反例。配信用buildとcheckout元を直接照合。公開GLBは既存台帳または作品manifestに登録必須。ヘッダー、必須チャンク、自己完結、BIN範囲、シーングラフ、POSITIONの宣言・範囲、既知部品数を点検。実寸や原点・材質の用途、史料適合は共通ヘッダー判定だけでは証明しない。作品固有の寸法と材質の検査は残す。
- 実ブラウザー: Chromium/WebKitの同じURLとPC/携帯幅。外部通信を遮断・試行検出、HTTP起動、作品操作、欠落・破損・WebGL初期化失敗のフォールバック。単一HTMLがある作品だけ file:// を実測。旧時計・行灯は HTTP_ONLY。実機iPhone、ChatGPT添付プレビューは未試験。既存の時計・行灯固有回帰を共通試験とは別に実行。
- 作品登録: 時計と行灯は従来台帳、錦の御旗・戦国旗は既存の固有manifestを使い、同一ハッシュを重複管理しない。戦国旗の意匠排他性・供給軽量版は共通GLB正常性とは別判定。新作は workshop-exhibits/<id>.json に schema:1、id、page、axis、unit、origin、offline、assets(path/sha256/bytes) を記録し、ビルド許可範囲とブラウザーアダプターをレビューして追加。未登録の公開GLB・アダプターのない作品は成功扱いしない。作品ファイルは自動公開しない。
- 証拠: ログ・配信manifest・試験結果・必要な画面をまとめ、SHA-256一覧と7日保持を記録。artifactは一時回収先であり長期保全ではない。認証、内部保存先、設定環境の全dump、非公開入力は出さない。後から作った資料は失った原物とは区別する。
- 実行ゲート: 固定HEAD/tree、権限、実効予算・残額・停止、取消経路、保存残量、同時実行、原証拠回収先。UNKNOWNのまま正式CIを起動しない。Draft作成・更新にも自動起動条件を考慮する。Actions Reliability Labの固定SHA・失敗時保全の考え方を汎用化し、外部研究コードに依存しない。既存18分上限を維持、正式所要時間は未計測。
- Work Cloud再現: node --test scripts/*.test.mjs、node scripts/build.mjs ../web/workshop、node scripts/exhibit-contract.mjs . ../web/workshop > release.json。ローカルサーバーを起動して WORKSHOP_MANIFEST=release.json node scripts/exhibit-browser.cjs http://127.0.0.1:8784/workshop/ chromium <evidence-dir>。WebKitは別指定。WORKSHOP_OFFLINE は単一HTML生成先。

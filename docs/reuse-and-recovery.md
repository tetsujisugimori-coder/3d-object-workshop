# 第1便：既存技術と制作資料の回収監査（C・E・J）

確認日：2026-12-05、Work Cloud。Gitの固定ツリー、既存展示の公開HTTP応答、過去の納品・評価記録を区別して確認した。関連リポジトリ、元展示、保全物には書き込んでいない。

## C：城郭3Dパーツの再利用境界

[castle-3d-parts 固定版](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04)（main確認時のHEAD `878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04`、tree `bb055e600261fa767dc55ab5d05602bd201c9359`）。このツリーに一般的な名前の LICENSE / COPYING ファイルは見つからず、**閲覧可能＝コード・素材一式の転載許諾**とは扱わない。既存の動作・試験を参照し、汎用部分を独立したデータ／実装に落とす。MITのThree.jsはそのライセンス表示を同梱する場合に限り、別個の依存としてそのまま利用できる。

| 機能 | 区分 | 第1便での境界 |
|---|---|---|
| Three.jsによるGLB表示 | そのまま再利用（ライブラリと技術経路） | [共用ビューアー](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/site/shared/gate-viewer.mjs)は門固有コードを含むので直接依存しない。 |
| 回転・パン・ズーム・視点プリセット | 改修して再利用 | OrbitControls相当の操作と境界箱によるフィットを採用。門の向きは持ち込まず、作品の前・上・右を明示。 |
| 部品選択・表示切替・組立／分解 | 改修して再利用 | ノードID単位の表示・変換は汎用。時計の状態切替と城郭工房の拘束／スナップは別。 |
| 部品の編集・移動・軸回転 | 将来検討 | [工房UI](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/assembly/stage4a/workshop-ui.mjs)の操作設計を参照し、閲覧の回転と作品データの編集を分ける。 |
| 寸法・単位・座標 | 改修して再利用 | CADのmm、GLBのm、各データの上方向と変換を区別。山中城の地理座標とローカル作品座標を同一視しない。 |
| JSON保存・復元 | 改修して再利用 | [Stage 4-A契約](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/assembly/stage4a/contract.mjs)の版管理と不正データ拒否を参照。保存互換を約束せず、第1便で城郭v2を読み込まない。 |
| 台帳・供給票 | 改修して再利用 | [需要台帳](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/assembly/stage4a/yamanaka-demand.json)の固定版・座標・ハッシュに、公開可否・編集性・出典／第三者権利・研究履歴を加える。供給先が採否を判断する。 |
| CAD資産の原本と配信物の分離 | そのまま再利用（運用） | [AGENTS.md](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/AGENTS.md)を参照。格式や変換成功を造形評価の代わりにしない。 |
| 自動試験・Pages | 改修して再利用 | 固定tree、単体、契約、実ブラウザー、配信スモークと故障対照を分離。閲覧用サイトだけを配信し、編集原本と非公開研究素材は含めない。[Pagesワークフロー](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04/.github/workflows/pages.yml)の権限分離を参照。 |
| 成果物保全 | そのまま再利用（中央規約への従属） | [git-preservation-gate](https://github.com/tetsujisugimori-coder/git-preservation-gate)を規約正本とし、規約の複写を作らない。過去の同一担当／同一環境の再取得を今回の独立照合としない。 |
| 非建築の作品・評価・研究資料館 | 新規制作 | 作品と研究のIDを分け、非公開の原本へのURL・内部参照を公開JSONに持たせない。 |

役割の境界：山中城は現地配置・採否、歴史体験ミュージアムは史料解釈、城郭パーツは建築資産、本工房は小物・機械・工芸品など。相互リンクは参照であり、データの自動同期を意味しない。

## E：Waltham既存成果の回収

- [既存展示](https://waltham-pocket-watch-3d.tetsuji-sugimori.chatgpt.site/)は、Cookie・認証ヘッダーなしのWork CloudからHTML、`viewer.mjs`、CSS、画像、部品JSON、GLB、同梱Three.jsのLICENSEをHTTP 200で取得した。既存展示の**公開配信の観測**であり、アカウントの共有権限の検査、WebGL試験、Sitesの編集正本の取得、他の場所への公開許諾を意味しない。
- 取得した配信物：`assets/watch.glb` 9,603,828 B、SHA-256 `7d8b7135ab3a95ca5fa7c092bda3be8ac33aa07a2e94f4ce6cb74f20f60eb42b`。`assets/parts-index.json` 19,899 B、SHA-256 `0db513be8f9354c9c597d0262dd02b68af5bc0cc03c5acf97b2600e8c95d60d3`。`assets/watch-preview.jpg` 77,990 B、SHA-256 `57825b51eeaa4dc72d33b2745eacb809513b4a627ba7c07ad6911bd1c2e02523`。配信版と原本の同一性はそれぞれの元ファイル単位で判定する。
- 2026-12-05 JSTの依頼・納品報告とLibraryメタデータから、当初プロンプト、報告、`Watch-offline-gallery.zip`（4,469,443 B）、`Watch-CAD-Blender-originals.zip`（14,559,849 B）、`Watch-renders-and-review.zip`（17,559,938 B）を識別した。この監査での独立したZIP全バイト検証とは区別する。原本には内部参照を付けず、非公開保全とする。
- [Smithsonian所蔵 Waltham Riverside](https://www.si.edu/object/nmah_853954) は1879年の参照作例。閉蓋・エナメル文字盤等の資料記述と復元推定を分ける。[Auckland Museum 1985.79](https://www.aucklandmuseum.com/collection/object/1203) は A. Lugrin、1890年頃の別個体。写真は Jennifer Carol 撮影、© Auckland Museum CC BY 4.0。比較資料であって同じ時計の寸法根拠ではない。公式所蔵画像はこの監査資料には転載していない。
- 過去の自己評価は「外装42＋内部43の教育模型として成立」、個別CAD部品の再読込と離散姿勢の検査を報告。実機駆動、巻上げ、時刻設定、連続動作の立証ではない。ねじ頭と受けの意図的な簡略化交差2件、風防の試行STEP不一致、実機Safari未試験を残す。
- 過去の別担当は題名を隠した画像で蓋付き懐中時計と高い確信で認識（特定製品の同定ではない）。目盛りの弱さ、内蓋の奥行き、金属反射の均一さが残った。風防の初版からの改善は制作報告に基づく。新しい展示の造形評価・ブラウザー検査とは分ける。

## J：過去試作の回収、公開範囲

| ID | 目的と既存結果 | 当時の独立・技術評価 | 制約・失敗原因の境界 |
|---|---|---|---|
| AI3D-001 | 種子島銃の鑑賞模型。初期レリーフと、後の独立した不作動外観モデルは別版。評価対象は後者。 | 題名無し画像では木柄の道具に見えた。外観平均3.6/10、技術読込PASS、認識・美術・目的適合FAIL。本人の承認評価や今回の再採点は未確認。 | 丸い端部・均一な金属と木の反射は観測済み造形課題。安全上省略した形状だけを失敗原因とはしない。当初から何が起因したかは未確定。 |
| AI3D-002 | 村正刀身を含む鑑賞目的。実物は[文化遺産オンライン F-20022](https://online.bunka.go.jp/heritages/detail/511290)。成果は鞘入り展示のみで、抜身再現は未達。 | 題名無しで鞘入り日本刀と識別。村正本人への同定ではない。厚い鍔、丸い鞘先、樹脂のような反射。調整後も全体の質感改善は立証せず。 | 抜身を含めなかったのは安全上の明示された範囲。質感とシルエットの弱点はそれと区別。所蔵品の拵は未確認。 |
| AI3D-003 | Waltham教育展示。成果は既存GLB・操作画面・制作資料。 | 認識性は高いが美観は部分達成。技術再読込、参照外観、実機機械性能を別判定。 | 武器に関する形状制約なし。別対象・異なる資料・ツール条件なので、他2件との差を単一要因に帰属させない。 |

制作・評価報告は読み戻し済み。AI3D-001/002の原スライド・個別スクリーンショットの新規転載・再配布、編集武具データの復元は行わない。制約・未達・観測した造形課題の**テキストのみ**を比較し、キャラクター候補にも同様に権利審査前の画像・モデルを含めない。過去の失敗試作は消去・上書きせず、本人限定原本の版が別途追跡可能な形を優先する。

### 公開配信GLBの読み取り結果

GLB 2.0のヘッダーとJSONチャンクを直接解析した。生成器表記は Khronos glTF Blender I/O v4.3.47、85ノード・85メッシュ・10材質・1バッファ。GLBにはアニメーションクリップは内包されていない。既存Sitesでの動作と、GLB単体の挙動を混同しない。Three.js 同梱ライセンスは MIT / Copyright © 2010–2025 three.js authors。同ライセンスは時計モデル、元写真、Sites独自コードに自動で及ばない。

# 外部制作技術調査（2026-12-05）｜Issue #4

調査のみ。米ドル表示は公開料金の比較（税別の可能性、クレジット・単位→実行単価を区別）。入力送信、生成、購入、契約・設定変更、モデル取得・導入は0。編集性・品質・実測時間は未検証。事前に一回の最大見積もりと許諾を再確認。選定はタスク単位で行う。

## 商用メッシュ生成（fal と提供元）
| モデル・一次資料 | 入出力と機能 | fal公開例／直接APIとの差 |
|---|---|---|
| [Hunyuan 3D Pro v3.1](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d) | テキスト・単画像・複数参照のエンドポイント。GLB、材質・面数オプション | 基本 $0.375、PBR・複数視点・面数設定各+$0.15、全部 $0.825 の表示。ライブ $0.02/計量単位で単位換算詳細は未確認。Tencent公開モデル2.1とは別。 |
| [Tripo H3.1単画像](https://fal.ai/models/tripo3d/h3.1/image-to-3d)・[複数視点](https://fal.ai/models/tripo3d/h3.1/multiview-to-3d) | 単画像または正面・左右・背面2–4画像、GLB。材質・高詳細・四角面の選択 | fal裸 $0.20／標準 $0.30／HD $0.40、詳細 +$0.20・四角面 +$0.05。ライブ $0.01/credit。[直接API](https://developers.tripo3d.ai/en/models/v3-1) は単画像・複数 $0.20–0.50、文章 $0.10–0.40、部品分割 +$0.20 の別機能あり。 |
| [Hyper3D Rodin V2.5](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5) | テキスト／最大5参照、GLB等、PBRまたはShaded | fal基本 $0.40、高精細 +$0.80。直接APIは[0.5 creditsから](https://hyper3d.ai/features/api)、[価格別掲](https://hyper3d.ai/pricing)。同一モデル・同一オプションの価格とは未照合。 |
| [TRELLIS 2](https://fal.ai/models/fal-ai/trellis-2) | 単画像、GLB・PBR、512/1024/1536 | fal $0.25/0.30/0.35 表示、ライブは $0.05/単位。Microsoftの公開重みは別実行経路。 |

- ライブ単価は計量単位。正式な1回見積もりは取得不可。無料枠・再生成・高詳細を無償と見なさない。[fal FAQ](https://fal.ai/docs/documentation/model-apis/faq) は5xx非課金と422課金の可能性を区別。[fal出力の期限](https://fal.ai/docs/documentation/model-apis/media-expiration) と保管・閲覧可能性を確認し、個人資料を置かない。[Tripo APIライフサイクル](https://developers.tripo3d.ai/en/docs/task-lifecycle) は失敗・取消時の凍結解消と出力7日、[直接利用規約](https://developers.tripo3d.ai/en/terms) では無料と有料条件が異なる。改変・展示・再配布まで個々のモデルと提供経路で要確認。
- GLBをBlenderで編集、Three.jsで表示する基本経路はあるが、尺・分離部品・PBRの忠実性は保証されない。メッシュをFreeCADへ持ち込めても寸法拘束と部品履歴は復元されない。調達候補としては変換後に実物寸法・法線・交差・材質・可動部を検査する。

## Runway
[Runway Devモデル](https://docs.dev.runwayml.com/guides/models/)・[出力](https://docs.dev.runwayml.com/assets/outputs/)では画像・映像とは別に text/image-to-mesh の実GLBがある（TRELLIS 2、Tripo H3.1、Hunyuan 3D 3.1 Pro、入力方式はモデル別）。今回接続済み環境の読み取り確認ではメッシュ機能なし。公開API仕様＝接続済みアカウントで利用可ではない。展示短尺映像・参照画像は別用途。既存画像・映像入力可否は個別モデル仕様を確認し、所有者資料は未送信。
[Dev料金](https://docs.dev.runwayml.com/guides/pricing/) $0.01/credit。初回追加最低 $10 は[Dev設定](https://docs.dev.runwayml.com/guides/setup/)の条件。例：Gen-4 Image $0.05/0.08 (720p/1080p)、Gen-4.5 $0.12/秒、5秒 $0.60。TRELLIS 2 $0.25/0.30/0.35、Tripo裸テキスト/画像 $0.10/$0.20、Hunyuan基本約$0.38。Webアプリは[Free 125一度限り](https://help.runwayml.com/hc/en-us/articles/50404627334547-Free-plan-details)でAPI枠とは別。出力URL24–48時間、モデレーション失敗の課金可能性は[失敗仕様](https://docs.dev.runwayml.com/errors/task-failures/)参照。自由な再配布や無料メッシュの利用可は確認していない。

## ローカル比較
| 候補 | 公開・ライセンス | メーカー公称条件・制約 |
|---|---|---|
| [TripoSR](https://github.com/VAST-AI-Research/TripoSR) | コード・重みMIT、単画像、OBJ/GLB | 約6 GB VRAM。 [重み配布](https://huggingface.co/stabilityai/TripoSR/tree/main) 約1.68 GB。A100で推論0.5秒未満は公称で全工程時間ではない。CPU・実機未計測。 |
| [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | コード・モデルMIT、単画像、PBR GLB | Linux確認、NVIDIA 24 GB以上、CUDA 12.4、A100/H100。H100推論512/1024/1536 約3/17/60秒。重み約16.2 GB、全依存やRAMは別。CPUでの一部処理は全CPU推論の意味でない。 |
| [初代TRELLIS](https://github.com/microsoft/TRELLIS) | 主体と重みMIT（依存は個別）、GLB等 | Linuxで検証済、NVIDIA 16 GB以上。Windowsは同等動作未確認。 |
| [Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | 公開コード・重み、独自[ライセンス](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE) | 形状10、質感21、全体29 GB VRAM目安。CUDA/PyTorchのビルド依存。配布重み約14.9 GB。CPU全工程・RAM・設置全容量未確認。欧州連合・英国・韓国を除く地域条件は成果物の展示・配布にも及ぶため、世界公開候補として無条件採用しない。 |
| [Stable Fast 3D](https://github.com/Stability-AI/stable-fast-3d) | コード公開、重み要条件、Community License | 約6 GB VRAM、GLB。WindowsはVS2022/CUDA等。MITと同扱い不可。 |

ギャラリアのGPU/VRAMは未採取。ホストRAMとVRAMを混同しない。将来のNVIDIA 32GB級 Linuxは公称要件上TRELLIS.2候補だが導入は未検証。軽量MITのTripoSRを次の隔離試験候補にし、権利確認済みの非武器画像と比較条件を固定してから実行を検討する。行灯は現時点で商用不要。精密機械・供給向けはCADを優先。

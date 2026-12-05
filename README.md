# 3D Object Workshop｜3D造形工房

小物・工芸品・生活用品・精密機械などを **つくる・展示する・供給する・研究する** 工房です。Stage 0–1では、作品台帳とWeb展示、AI造形研究資料館を分け、第1号にウォルサムの懐中時計を登録しました。

```sh
node --test scripts/catalog.test.mjs
python3 -m http.server --bind 127.0.0.1 8784
```

ブラウザーで http://127.0.0.1:8784/ を開いてください。Windowsでは `python3` の代わりに `py -3` を使えます。外部CDNやログインは不要。iPhoneでPCのループバックURLは開けません。Pages公開は別の受入判断とし、実機Safariは実際に検証するまで未試験扱いです。

- [運用・ロードマップ・研究方針](docs/foundation.md)
- [過去制作の回収と再利用](docs/reuse-and-recovery.md)
- [共通データ仕様](docs/catalog-contract.md)
- [作品・研究台帳](data/catalog.json)

所蔵館写真・過去の非公開原本は同梱しません。Three.jsのライセンスは [vendor/LICENSE](vendor/LICENSE)。模型は展示用であり、歴史的寸法や精度は保証しません。

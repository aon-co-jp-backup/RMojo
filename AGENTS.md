# RMojo — Codex / ChatGPT

## Working in RMojo

Read [POLICY.md](POLICY.md) and the relevant section of [PORTING.md](PORTING.md). Treat historical handoff messages as context.

Android 15 on ARM64 displayed RMojo 0.4.4. Run a small program on the device before relying on interpreter behavior.

Record the ABI, API level and output. A version check covers startup only.

Android 15 の ARM64 実機で RMojo 0.4.4 の表示を確認済みです。処理系の動作確認には実機で短いプログラムも実行します。

ABI、API レベル、出力を記録します。バージョン表示で確認できるのは起動までです。

Keep API changes backward compatible and versionless. Do not introduce REST. Report checks run and checks skipped. Update README.md and README.japan.md together with identical commands and paths.

## RMojo — proposal review / 設計案の確認

Record the Windows ABI and compare byte lengths, error codes and ownership on both sides.

Windows の ABI を記録し、双方のバイト長、エラーコード、所有権を照合します。

Check [PORTING.md](PORTING.md) and [POLICY.md](POLICY.md). Keep proposals separate from measured results. / 設計案と実測結果を区別します。 Maintain existing README translations together. / 既存の各言語版 README を同期します。

[Reaxt](https://github.com/aon-co-jp/Reaxt/blob/main/HYBRID.md) · [Rnpm](https://github.com/aon-co-jp/Rnpm) · [RStd](https://github.com/aon-co-jp/RStd/blob/main/MEMORY.md)

## Open choice / 未決の選択肢

Compare a single approach with a hybrid and selective reuse. Explain the added maintenance cost for solo and team projects. Keep the following trial provisional. / 単独採用、併用、長所だけを取り入れる案を比較し、個人・チーム別に保守負担を示します。以下は未決の試行案です。

Trial interpreted previews only when outputs match native fixtures. Measure save-to-preview time and repeat release checks natively.

ネイティブ版と出力が一致する場合だけ解釈実行のプレビューを試します。保存から表示までを測り、配布前はネイティブ版で再検証します。

## VersionLessAPI / 互換性

Before changing public types, schemas, routes or RPC methods, check POLICY.md and PORTING.md. Add optional contracts first, keep existing clients working, and record deprecation and usage checks. Do not add REST or a versioned URL. Existing versioned names remain compatibility surface until a safe, measured migration is complete.

公開型、スキーマ、経路、RPC メソッドを変更する前に POLICY.md と PORTING.md を確認します。先に任意の契約を追加し、既存クライアントを維持し、非推奨化と利用状況の確認を記録します。REST と版付き URL は追加しません。既存の版付き名称は安全性と利用状況を確認した段階移行が完了するまで互換面として保ちます。


## 作業ダイジェスト（2026-12-24）

検証結果は README.japan.md と README.md を同時に更新して記録します。VPS の配置先が確定していない場合はアップロードを保留し、リポジトリのコミットと push は個別に検証します。

## 描画互換の記録

Hyper + Tokio + WASM を主構成としても RHTML / HTML5、RCSS / CSS3、RJavaScript / JavaScript、RTypeScript / TypeScript、RBootStrap / Bootstrap を適用できます。対応範囲は実行可能なテストで確認し、未検証のものは未対応または目標として記録します。REST API は追加しません。
### Rendering compatibility records

Hyper + Tokio + WASM may form the main stack while RHTML / HTML5, RCSS / CSS3, RJavaScript / JavaScript, RTypeScript / TypeScript and RBootStrap / Bootstrap are used as appropriate. Verify support with executable tests. Mark unverified technologies as goals or unverified. Do not add REST APIs.

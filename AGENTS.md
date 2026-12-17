# RMojo — Codex / ChatGPT

## Working in RMojo

Read [POLICY.md](POLICY.md) and the relevant section of [PORTING.md](PORTING.md). Treat historical handoff messages as context.

Android 15 on ARM64 displayed RMojo 0.4.4. Run a small program on the device before relying on interpreter behavior.

Record the ABI, API level and output. A version check covers startup only.

Android 15 の ARM64 実機で RMojo 0.4.4 の表示を確認済みです。処理系の動作確認には実機で短いプログラムも実行します。

ABI、API レベル、出力を記録します。バージョン表示で確認できるのは起動までです。

Keep API changes backward compatible and versionless. Do not introduce REST. Report checks run and checks skipped. Update README.md and README.japan.md together with identical commands and paths.

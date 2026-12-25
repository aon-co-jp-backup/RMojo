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

## 2026-12-21 · Python compatibility for self-ported programs / 自己移植向け Python 互換

**English.** Added `str % args` formatting (`%d %i %s %r %f %x %X %o %c %%`, flags `-0+ `, width, precision), a `__name__` that is `"__main__"`, and no second automatic `main()` when the program has an `if __name__ == "__main__":` guard. Measured: `python3 tests/run.py ./target/release/rmojo` reports differences=0 including the new `tests/t15_format_guard.py`; a Rust sample converted by pl2pl `rust2py` printed the same as rustc under `rmojo run`. `cargo test` fails to build the lib tests because `open-cpu` requires `panic=abort` (existing, unrelated; not fixed). Still missing for running pl2pl itself: `re`, `json`, file, process and import support.

**日本語.** `str % args` 書式（`%d %i %s %r %f %x %X %o %c %%`、フラグ `-0+ `、幅、精度）、`"__main__"` を返す `__name__`、`if __name__ == "__main__":` ガードがあるときは `main()` を二重に自動実行しない動作を追加。実測: `python3 tests/run.py ./target/release/rmojo` は新規 `tests/t15_format_guard.py` を含めて differences=0。pl2pl の `rust2py` で変換した Rust 見本は `rmojo run` で rustc と同じ出力でした。`cargo test` は `open-cpu` が `panic=abort` を要求するためライブラリのテストをビルドできません（既存の問題で今回とは無関係、未修正）。pl2pl 自身の実行に未対応: `re`・`json`・ファイル・プロセス・import。

**Resume message / 再開メッセージ (portable / 引っ越し可能)**
- EN: Branch `rmojo-pycompat` of `aon-co-jp/rmojo`. Build needs a sibling checkout of `aon-co-jp/open-cpu` at `../open-cpu`. Verify with `python3 tests/run.py ./target/release/rmojo`. Next: static native modules `re`, `json`, `os`, `subprocess` (RFaRea style) so pl2pl can run; fix the `panic=abort` test build.
- JA: `aon-co-jp/rmojo` のブランチ `rmojo-pycompat`。ビルドには `../open-cpu` に `aon-co-jp/open-cpu` の隣接チェックアウトが必要。検証は `python3 tests/run.py ./target/release/rmojo`。次: pl2pl を動かすための静的ネイティブモジュール `re`・`json`・`os`・`subprocess`（RFaRea 方式）、`panic=abort` のテストビルドの修正。

## Spec (owner, 2026-12-21) / 仕様(所有者指示)
- EN: RMojo is the Mojo-compatible language for Windows, macOS, Linux, Android, iPhone and iPad. Python look and syntax, Rust inside, **no C++ at all**. It can call Rust low-level memory libraries, and also supports direct calls into Rust.
- JA: RMojo は Windows・Mac・Linux・Android・iPhone・iPad に対応する Mojo 互換言語。見た目と構文は Python、中身は Rust で、**C++ は一切使わない**。Rust の低メモリ操作ライブラリを呼び出して使え、直接呼び出しにも対応する。
- Status / 現状: not implemented yet (no FFI to Rust libraries; iOS/iPadOS runnable package unverified). / 未実装(Rust ライブラリ呼び出し口なし、iOS/iPadOS は未確認)。
- Resume / 再開: next step is a `rust_call` native-module bridge in `src/native_module.rs`. / 次は `src/native_module.rs` に Rust 呼び出し橋を作る。

## RMojo 仕様の確認 / Spec confirmed (2026-12-21, owner instruction)
**日本語**: RMojo は Mojo の Windows 対応版で、**Windows・Mac・Linux・Android・iPhone・iPad** をすべて対象にする。見た目と構文は Python、中身は **Rust のみ。C++ は一切使わない**(C/C++ のソース・`cc`/`cmake`/`bindgen` 等のビルド依存も入れない)。Rust の低メモリ操作ライブラリ(`std::ptr`・`MaybeUninit`・`bytemuck` 系など)を RMojo から呼び出せ、直接利用もできるようにする。現状(実測): リポジトリと `open-cpu` に C/C++ ファイルなし。未実装: 低メモリ操作ライブラリの公開 API、iOS/iPadOS の実行パッケージ(実機未確認)。
**English**: RMojo is the Windows-capable Mojo targeting **Windows, Mac, Linux, Android, iPhone and iPad**. Python look and syntax, **Rust-only inside; no C++ at all** (no C/C++ sources and no `cc`/`cmake`/`bindgen` build dependencies). RMojo can call Rust low-level memory libraries (`std::ptr`, `MaybeUninit`, `bytemuck`-style crates) and use them directly. Measured now: no C/C++ files in this repo or `open-cpu`. Not yet done: public API for the low-memory libraries; iOS/iPadOS runnable package (no real device).
**Resume / 再開**: next = expose a safe low-memory module (`rmem`) as a static native module, then re-run `python3 tests/run.py ./target/release/rmojo`.

## Mojo 1.3 互換の差分試験 / Mojo 1.3 compatibility checks (2026-12-21)
**日本語**: pl2pl の `rust2mojo` が作る `.mojo` を、rustc・公式 Mojo 1.3・RMojo で比べた。RMojo に `str.format`(`{}` `{N}` `{{` `}}` だけ)・`removesuffix`/`removeprefix`・`@fieldwise_init`・`List[T](length=, fill=)` を追加(実測: pl2pl の試料7件のうち変換できた5件、手書き2件で RMojo の出力は公式 Mojo と一致)。**公式 Mojo 1.3 の癖(RMojo も同じにして差を隠さない)**: `{:.2f}` などの書式指定は通らない(補助関数で自作)、`len(String)` は不可(`byte_length()`)、最初の代入に `var`、引数に型、`def` の `raise` には `raises`、最上位に `if` を置けない、`"0" + s` の自己代入は別名エラー。`Float64` の `print` は `3.0`(Rust の `{}` は `3`)。試験: `python3 tests/run_mojo.py ./target/release/rmojo`(期待値は公式 `mojo run` の出力)、`python3 tests/run.py ./target/release/rmojo`(差分0)。**未了**: pl2pl 側の配列・構造体の変換(TODO が出る)、RMojo の `raises` 検査、`{:.2f}` を通すかの方針。
**English**: Compared the `.mojo` files made by pl2pl `rust2mojo` across rustc, official Mojo 1.3 and RMojo. RMojo gained `str.format` (`{}`, `{N}`, `{{`, `}}` only), `removesuffix`/`removeprefix`, `@fieldwise_init` and `List[T](length=, fill=)` (measured: RMojo matches official Mojo on the 5 of 7 pl2pl samples that convert, plus 2 hand-written files). **Official Mojo 1.3 quirks (RMojo copies them so differences are not hidden)**: format specs such as `{:.2f}` are rejected (write a helper), no `len(String)` (use `byte_length()`), `var` on the first assignment, typed arguments, `raises` on a `def` that raises, no top-level `if`, and `s = "0" + s` is an aliasing error. `print` of a `Float64` shows `3.0` (Rust `{}` shows `3`). Tests: `python3 tests/run_mojo.py ./target/release/rmojo` (expected output taken from official `mojo run`) and `python3 tests/run.py ./target/release/rmojo` (0 differences). **Not done**: pl2pl array/struct conversion (emits TODO), a `raises` check in RMojo, and whether to accept `{:.2f}`.
**再開 / Resume**: `cd rmojo && cargo build --release && python3 tests/run.py ./target/release/rmojo && python3 tests/run_mojo.py ./target/release/rmojo`; then extend with pl2pl samples in `pl2pl/tests/mojo`.

## pl2pl / read_utf8_or_ascii

通常の実行や埋め込みにファイルアクセスを追加しません。ホストが指定した内容だけを渡し、実行間の分離を確認します。

Keep default execution and embedding free of filesystem access from guest code. Supply only host-selected snapshots and verify isolation between runs.

## pl2pl / write_text_file

埋め込みでは既定で書き込みを拒否します。`run_source_with_io` の書き込み先はホスト側で検査してください。

Embedding denies writes by default. Validate destinations in the host callback supplied to `run_source_with_io`.

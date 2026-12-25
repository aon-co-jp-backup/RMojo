# RMojo PORTING / 再開メモ

## 日本語
**状態**: v0.3.0。Windows x64インストーラー・Android実機(Android 14)・Android TVエミュレーター(i686)で確認済み。Windows ARM64(Snapdragon)ネイティブビルドとRMojo-Setup-arm64.exeをCIに追加(CI成功、実機未確認)。
**未了**: Snapdragon実機、BSD実機、iOS実行パッケージ、リスト多用時の速度(CPythonの約3.5倍遅い)、set内包・ネストしたf-string書式・WSLでのAndroidビルド(Linux版NDKが必要。Windows側cargoでは scripts/android-i686-wsl.sh の代わりに cargo ndk -t x86)。
**再開用メッセージ**: 「`F:\runo\PORTING.md` 末尾の「2026-11-15 別アカウントでの再開用メモ」と、`F:$1\PORTING.md` を読んで、未了の続きを確認なしで開発・TEST・DEBUG・commit・pushして。チャットは日本語のみ。」
**テスト**: python tests/run.py target/release/rmojo (CPythonとの差分 / differential vs CPython)

## English
**Status**: v0.3.0. Verified on the Windows x64 installer, a real Android 14 phone and the Android TV emulator (i686). Native Windows ARM64 (Snapdragon) build and RMojo-Setup-arm64.exe added in CI (CI green, no real device).
**Open**: Snapdragon hardware, BSD hardware, iOS runnable package, list-heavy speed (~3.5x slower than CPython), set comprehensions / nested f-string specs / Android build in WSL (needs a Linux NDK; with Windows cargo use cargo ndk -t x86).
**Resume message**: "Read the 2026-11-15 section at the end of `F:\runo\PORTING.md` and `F:$1\PORTING.md`, then continue the open items without asking (develop, test, debug, commit, push). Chat in Japanese only."
**Tests**: python tests/run.py target/release/rmojo (CPythonとの差分 / differential vs CPython)

## API 方針: REST 全廃・gRPC / Connect へ (2026-11-04)

### 日本語
- **REST は全廃する。新しい API は REST で作らない。** ブラウザや `curl` から呼ぶ API は **Connect の単純呼び出し**(`POST /<パッケージ>.<Service>/<Method>`、`content-type: application/json`、本文は JSON)、サービス間は **gRPC / gRPC-web**(RPoem の管理API `open_runo.admin.v1.Admin` と同じ流儀)。ストリーミングは、必要になってから。
- **既存の REST は、触るときに順に移す。** 移したら旧 REST の経路は消す。移行が終わるまで残るが、**新規には追加しない**。
- **JSON は RJSON に統一**する(読み込みは `from_str_secure` / `parse_secure` でサイズ・深さ・重複キーの上限つき、書き出しは `rjson::fast`)。ブラウザの WASM に `prost` は入れない(サイズが増えるため)。
- **例外(自分たちの API ではなく、相手の規格が決めているもの)**: ACME、OAuth/OIDC のコールバック、第三者(GitHub など)からの Webhook、ヘルスチェック、静的ファイル配信、OTLP など。これらは規格どおりの HTTP を受ける。
- 参考実装: `RPoem`(`open_runo.admin.v1.Admin`)、`open-easy-web`(`server/src/connect.rs`、`proto/open_easy_web/admin/v1/admin.proto`)。
- ※ このリポジトリのコードが既に方針どおりかどうかは、各リポジトリの現状による。この節は方針の記録であり、コードの変更を意味しない。

### English
- **REST is being abolished. New APIs are not built as REST.** APIs called from browsers or `curl` use **Connect unary calls** (`POST /<package>.<Service>/<Method>`, `content-type: application/json`, JSON body); service-to-service calls use **gRPC / gRPC-web** (the same style as RPoem's admin API `open_runo.admin.v1.Admin`). Streaming only when it is actually needed.
- **Existing REST endpoints are migrated one by one, when they are touched.** The old REST route is removed once migrated. Until migration is finished they remain, but **no new ones are added**.
- **JSON is unified on RJSON**: reading with `from_str_secure` / `parse_secure` (size, depth and duplicate-key limits), writing with `rjson::fast`. `prost` is not put into browser WASM (it would grow the binary).
- **Exceptions (shapes dictated by someone else's standard, not our own API)**: ACME, OAuth/OIDC callbacks, webhooks from third parties (e.g. GitHub), health checks, static file serving, OTLP, and so on. These accept plain HTTP as the standard requires.
- Reference implementations: `RPoem` (`open_runo.admin.v1.Admin`) and `open-easy-web` (`server/src/connect.rs`, `proto/open_easy_web/admin/v1/admin.proto`).
- Note: whether the code in a given repository already follows this policy depends on that repository. This section records the policy; it does not mean the code has been changed.

### Deutsch (KI-Übersetzung, redaktionell überarbeitet; noch nicht von Muttersprachlern geprüft)
- **REST wird vollständig abgeschafft; neue APIs entstehen nicht mehr als REST.** APIs, die aus dem Browser oder per `curl` aufgerufen werden, verwenden **unäre Connect-Aufrufe** (`POST /<Paket>.<Service>/<Methode>`, `content-type: application/json`, JSON-Body). Zwischen Diensten kommen **gRPC bzw. gRPC-web** zum Einsatz, im selben Stil wie die Admin-API von RPoem (`open_runo.admin.v1.Admin`). Streaming wird erst ergänzt, wenn es tatsächlich gebraucht wird.
- **Bestehende REST-Endpunkte werden schrittweise umgestellt, und zwar immer dann, wenn man ohnehin an ihnen arbeitet.** Sobald ein Endpunkt umgestellt ist, wird die alte REST-Route entfernt. Bis zum Abschluss der Migration bleiben die übrigen bestehen, es werden aber **keine neuen mehr hinzugefügt**.
- **JSON wird einheitlich über RJSON verarbeitet**: Gelesen wird mit `from_str_secure` bzw. `parse_secure` (mit Obergrenzen für Größe, Verschachtelungstiefe und doppelte Schlüssel), geschrieben mit `rjson::fast`. `prost` wird nicht in das Browser-WASM aufgenommen, da es die Datei vergrößern würde.
- **Ausnahmen (Schnittstellen, deren Form ein fremder Standard vorgibt und die nicht zu unserer eigenen API gehören)**: ACME, OAuth/OIDC-Callbacks, Webhooks von Drittanbietern (z. B. GitHub), Health-Checks, die Auslieferung statischer Dateien, OTLP und Ähnliches. Diese nehmen, wie vom jeweiligen Standard verlangt, gewöhnliches HTTP entgegen.
- Referenzimplementierungen: `RPoem` (`open_runo.admin.v1.Admin`) und `open-easy-web` (`server/src/connect.rs`, `proto/open_easy_web/admin/v1/admin.proto`).
- Hinweis: Ob der Code eines einzelnen Repositorys diese Richtlinie bereits erfüllt, hängt vom jeweiligen Repository ab. Dieser Abschnitt dokumentiert lediglich die Richtlinie; er besagt nicht, dass der Code schon angepasst wurde.

### Русский (перевод выполнен с помощью ИИ и отредактирован; носителями языка пока не проверен)
- **От REST мы полностью отказываемся; новые API больше не создаются в стиле REST.** API, к которым обращаются из браузера или через `curl`, используют **унарные вызовы Connect** (`POST /<пакет>.<Service>/<Method>`, `content-type: application/json`, тело запроса — JSON). Для взаимодействия между сервисами применяются **gRPC и gRPC-web** — в том же стиле, что и административный API RPoem (`open_runo.admin.v1.Admin`). Потоковая передача данных добавляется лишь тогда, когда в ней действительно возникает необходимость.
- **Существующие REST-эндпоинты переводятся поэтапно — по мере того, как с ними приходится работать.** После перевода старый REST-маршрут удаляется. Пока миграция не завершена, оставшиеся эндпоинты сохраняются, но **новые не добавляются**.
- **Работа с JSON унифицирована на основе RJSON**: чтение — через `from_str_secure` или `parse_secure` (с ограничениями на размер, глубину вложенности и повторяющиеся ключи), запись — через `rjson::fast`. `prost` в браузерный WASM не включается, поскольку это увеличило бы размер файла.
- **Исключения (интерфейсы, форму которых определяет чужой стандарт, а не наш собственный API)**: ACME, обратные вызовы OAuth/OIDC, вебхуки сторонних сервисов (например, GitHub), проверки работоспособности, раздача статических файлов, OTLP и тому подобное. Такие интерфейсы принимают обычный HTTP, как того требует соответствующий стандарт.
- Эталонные реализации: `RPoem` (`open_runo.admin.v1.Admin`) и `open-easy-web` (`server/src/connect.rs`, `proto/open_easy_web/admin/v1/admin.proto`).
- Примечание: соответствует ли код конкретного репозитория этой политике, зависит от самого репозитория. Данный раздел лишь фиксирует политику и не означает, что код уже изменён.

## API 方針の補足: 用語の整理と使い分け (2026-11-04)

### 日本語
**1つに統一するものではなく、別の層の話です。** 「REST の代わり」になるのは Connect・gRPC・GraphQL だけで、WASM は画面を作る技術です。

| 用語 | 何か | REST の代わりか |
|---|---|---|
| REST | URL と HTTP メソッドで操作を表す API の作り方 | 全廃する側 |
| **Connect** | `POST /サービス名/メソッド名` に JSON を送る形式。`curl` でもブラウザの `fetch` でも呼べる | はい(**採用**) |
| **gRPC** | 同じ「サービス/メソッド」の考え方を、バイナリ(protobuf)と HTTP/2 で行う形式。速く、ストリーミングも得意 | はい(**サービス同士に採用**) |
| gRPC-web | gRPC のブラウザ向けの変形版 | はい(必要なら) |
| GraphQL | 欲しい項目を問い合わせる形式 | 一部だけ(**問い合わせ(読み取り)専用**) |
| WASM | Rust をブラウザの中で動かす仕組み | いいえ(画面を作る技術) |

- **ブラウザの画面や `curl` から呼ぶ API は Connect**(POST、JSON を RJSON で読み書き)。ブラウザの WASM は素の gRPC を話せず、Connect なら `fetch` のままで、`prost` を足さずに済む(画面のサイズも増えない)。
- **サービス同士の通信(サーバー間、重い処理、ストリーミング)は gRPC。** 多くは Connect で足りるので、ストリーミングが必要になった所だけ gRPC に上げる。
- **GraphQL は、まとめて問い合わせたいときの読み取り専用。** 書き込み(操作)には使わない。
- **WASM は画面を作る技術として、そのまま使う。** 画面から呼ぶ API が Connect になっただけ。
- 外部の規格が形を決めるもの(ACME、OAuth のコールバック、第三者の Webhook、ヘルスチェック、静的ファイル、OTLP)は、規格どおりの HTTP のまま。
- **迷ったら Connect。**

### English
**These are not alternatives to unify; they sit at different layers.** Only Connect, gRPC and GraphQL can replace REST; WASM is a way to build the UI.

| Term | What it is | Replaces REST? |
|---|---|---|
| REST | API style that expresses operations through URLs and HTTP methods | The thing being abolished |
| **Connect** | `POST /Service/Method` with a JSON body; callable from `curl` and from a browser `fetch` | Yes (**adopted**) |
| **gRPC** | The same service/method idea over binary (protobuf) and HTTP/2; fast, good at streaming | Yes (**for service-to-service**) |
| gRPC-web | A browser-friendly variant of gRPC | Yes (if needed) |
| GraphQL | A query language: ask for exactly the fields you want | Partly (**read-only queries**) |
| WASM | Runs Rust inside the browser | No (a UI technology) |

- **APIs called from browser screens or `curl` use Connect** (POST, JSON read and written with RJSON). Browser WASM cannot speak plain gRPC; with Connect it stays a `fetch`, and `prost` is not needed (the binary does not grow).
- **Service-to-service calls (server to server, heavy work, streaming) use gRPC.** Connect is enough in most places; move a call to gRPC only where streaming is actually needed.
- **GraphQL is read-only**, for queries that gather several pieces of data. It is not used for writes (operations).
- **WASM stays as the way to build the UI.** The API it calls simply became Connect.
- Interfaces whose shape an outside standard dictates (ACME, OAuth callbacks, third-party webhooks, health checks, static files, OTLP) stay plain HTTP.
- **When in doubt, use Connect.**

### Deutsch (KI-Übersetzung, sprachlich überarbeitet; noch nicht von Muttersprachlern geprüft)
**Es geht nicht darum, eine einzige Technik auszuwählen – die Begriffe liegen auf unterschiedlichen Ebenen.** Als Ersatz für REST kommen nur Connect, gRPC und GraphQL in Frage; WASM dagegen ist eine Technik, mit der die Benutzeroberfläche gebaut wird.

| Begriff | Was ist das? | Ersatz für REST? |
|---|---|---|
| REST | Ein API-Stil, bei dem Operationen über URLs und HTTP-Methoden ausgedrückt werden | wird abgeschafft |
| **Connect** | `POST /Dienst/Methode` mit JSON im Body; aufrufbar mit `curl` ebenso wie mit `fetch` im Browser | ja (**gewählt**) |
| **gRPC** | Dasselbe Prinzip aus Dienst und Methode, aber über binäres protobuf und HTTP/2; schnell und gut für Streaming geeignet | ja (**zwischen Diensten**) |
| gRPC-web | Eine für den Browser angepasste Variante von gRPC | ja (bei Bedarf) |
| GraphQL | Abfragesprache, mit der man genau die benötigten Felder anfordert | teilweise (**nur für lesende Abfragen**) |
| WASM | Führt Rust-Code direkt im Browser aus | nein (Technik für die Oberfläche) |

- **APIs, die von Browseroberflächen oder per `curl` aufgerufen werden, verwenden Connect** (POST; JSON wird mit RJSON gelesen und geschrieben). WASM im Browser kann kein reines gRPC sprechen. Mit Connect bleibt es bei einem gewöhnlichen `fetch`, und `prost` ist nicht nötig – die WASM-Datei wird dadurch nicht größer.
- **Für die Kommunikation zwischen Diensten (Server zu Server, rechenintensive Aufgaben, Streaming) wird gRPC eingesetzt.** In den meisten Fällen reicht Connect aus; auf gRPC wird nur dort umgestellt, wo Streaming tatsächlich gebraucht wird.
- **GraphQL dient ausschließlich lesenden Abfragen**, wenn mehrere Informationen gebündelt abgefragt werden sollen. Für Schreibzugriffe (Operationen) wird es nicht verwendet.
- **WASM bleibt die Technik für die Oberfläche.** Geändert hat sich lediglich, dass die aufgerufene API nun auf Connect beruht.
- Schnittstellen, deren Form durch einen externen Standard festgelegt ist (ACME, OAuth-Callbacks, Webhooks von Drittanbietern, Health-Checks, statische Dateien, OTLP), bleiben gewöhnliches HTTP.
- **Im Zweifel: Connect.**

### Русский (перевод выполнен с помощью ИИ и литературно отредактирован; носителями языка пока не проверен)
**Это не варианты, из которых нужно выбрать один, а технологии разных уровней.** Заменить REST могут только Connect, gRPC и GraphQL; WASM же — это способ создания пользовательского интерфейса.

| Термин | Что это | Заменяет REST? |
|---|---|---|
| REST | Стиль построения API, при котором операции выражаются через URL и HTTP-методы | отменяется |
| **Connect** | `POST /Сервис/Метод` с телом в формате JSON; вызывается как из `curl`, так и из браузерного `fetch` | да (**выбран**) |
| **gRPC** | Тот же принцип «сервис — метод», но поверх двоичного формата protobuf и HTTP/2; работает быстро и хорошо подходит для потоковой передачи | да (**для связи между сервисами**) |
| gRPC-web | Адаптированный для браузера вариант gRPC | да (при необходимости) |
| GraphQL | Язык запросов: клиент запрашивает ровно те поля, которые ему нужны | частично (**только запросы на чтение**) |
| WASM | Позволяет выполнять код на Rust прямо в браузере | нет (технология для интерфейса) |

- **API, которые вызываются из браузерных интерфейсов или через `curl`, строятся на Connect** (POST; JSON читается и записывается через RJSON). Браузерный WASM не умеет работать с «чистым» gRPC. С Connect достаточно обычного `fetch`, а `prost` не требуется — размер WASM-файла не увеличивается.
- **Для обмена между сервисами (сервер — сервер, ресурсоёмкие задачи, потоковая передача) применяется gRPC.** В большинстве случаев достаточно Connect; на gRPC переходят только там, где потоковая передача действительно необходима.
- **GraphQL используется только для чтения**, когда нужно получить сразу несколько связанных данных. Для записи (операций) он не применяется.
- **WASM по-прежнему остаётся технологией для интерфейса.** Изменилось лишь то, что вызываемый им API теперь построен на Connect.
- Интерфейсы, форма которых задана внешним стандартом (ACME, обратные вызовы OAuth, вебхуки сторонних сервисов, проверки работоспособности, статические файлы, OTLP), остаются обычным HTTP.
- **Если есть сомнения — выбирайте Connect.**

## 補足: ストリーミングの対応状況 (2026-11-07)

### 日本語
- **server-streaming は対応済み**(`RPoem` の `open-runo-connect-*`、RPoem main `1570371`・`34cb595`)。Connect は `application/connect+json` のエンベロープ、gRPC / gRPC-web でも受ける。途中エラーは終端フレームで返し、件数・時間の上限、切断時の資源解放、実 TCP での `WatchEvents` 試験を通過。**VPS には未反映**。
- **使いどころ**: 変更の監視、進捗の逐次通知、長い生成の逐次返却など、サーバーから複数回返したい所。1回で済む呼び出しは従来どおり Connect の単純呼び出し。client-streaming / 双方向は、必要になってから。
- 独語・露語は未追記(日英のみ)。

### English
- **Server-streaming is supported** (`open-runo-connect-*` in RPoem, main `1570371` / `34cb595`): `application/connect+json` envelopes, also via gRPC / gRPC-web; mid-stream errors end with a terminal frame; item/time limits, resource release on disconnect, and a real-TCP `WatchEvents` test pass. **Not yet deployed to the VPS.**
- **When to use**: watching changes, progress updates, incremental results. One-shot calls stay plain Connect unary. Client-streaming / bidirectional only when needed.
- German and Russian not yet added.

## Windows インストーラー方針 / Windows installer policy
**日本語**: インストーラーを持つ製品の Windows 版は、すべて `.exe`(Inno Setup/NSIS、必要なら PyInstaller 同梱)で配布する。PowerShell スクリプトは開発用に残すだけで、利用者向けの入口にしない。RMojo は `RMojo-Setup-x64/arm64.exe` を配布済み、2FastAPI は v0.3.1 から `2FastAPI-Setup-x64/arm64.exe`。RFastAPI は pip の wheel 配布でインストーラーを持たない(Windows でも `pip install rfastapi`)。
**English**: Every product that has an installer ships its Windows build as an `.exe` (Inno Setup/NSIS, with PyInstaller bundling where needed); PowerShell scripts stay for development only. RMojo ships `RMojo-Setup-x64/arm64.exe`; 2FastAPI ships `2FastAPI-Setup-x64/arm64.exe` since v0.3.1. RFastAPI has no installer (wheel only: `pip install rfastapi`, also on Windows).

## 2026-11-16 対応した構文 / Newly supported syntax
**日本語**: 集合型(`{1,2}`・集合内包表記・`set()`・`in`/`len`/反復・`add`/`remove`/`discard`/`clear`/`union`/`intersection`/`difference`)と連鎖代入(`a = b = v`、名前のみ)を追加。CPython と出力が一致(`tests/t8_sets.py`・`t9_chain.py`、差分0)。**未対応**: `try/else`、引数なしの `raise`、dict の `**` 展開、f文字列の入れ子の書式指定、集合の演算子(`|` `&` `-`)。
**English**: Added the set type (literals, set comprehensions, `set()`, `in`/`len`/iteration, `add`/`remove`/`discard`/`clear`/`union`/`intersection`/`difference`) and chained assignment (`a = b = v`, names only); output matches CPython (`tests/t8_sets.py`, `t9_chain.py`, 0 differences). **Still unsupported**: `try/else`, bare `raise`, `**` dict unpacking, nested f-string format specs, set operators (`|` `&` `-`).

## 2026-11-16 追加対応(続き) / More syntax supported
**日本語**: 集合演算子(`|` `&` `^` `-`)、整数のビット演算(`|` `&` `^` `<<` `>>`)、`try/else`、引数なし `raise`(再送出)、dict の `**` 展開、f文字列の入れ子の書式指定(`{x:{w}.{p}f}`)に対応。`tests/t10_flow.py`・`t11_misc.py` を追加し CPython との差分0。**`except` は型で振り分け**(`except A:` / `except (A, B):` / `Exception`・`ArithmeticError`・`LookupError`、`tests/t12_except.py`)。型が合わなければ外側へ伝播。**制限**: 利用者定義の例外クラスの継承は未対応、`raise` の再送出は直近の例外。
**English**: Added set operators (`|` `&` `^` `-`), integer bit operations (`|` `&` `^` `<<` `>>`), `try/else`, bare `raise` (re-raise), `**` dict unpacking and nested f-string format specs (`{x:{w}.{p}f}`). `tests/t10_flow.py` and `t11_misc.py` added; 0 differences vs CPython. **`except` now dispatches by type** (`except A:`, `except (A, B):`, `Exception`/`ArithmeticError`/`LookupError`; `tests/t12_except.py`); unmatched errors propagate outward. **Limits**: user-defined exception class inheritance is unsupported, and a bare `raise` re-raises the most recent exception.

## 2026-11-16 速度と例外の継承 / Speed and exception inheritance
**日本語**: `list.append` を専用の高速経路にし、素数ふるい(`tests/bench_list.py`、300万要素)が CPython の約3.5倍遅い → **約1.2倍**になった。利用者定義の例外クラスの継承に対応(`class NotFound(AppError)` を `except AppError:` / `except Exception:` が受ける、`tests/t13_userexc.py`、CPython と差分0)。**未了**: Snapdragon・BSD・iOS の実機/実行パッケージ(実機が手元に無い)、`while` と添字代入が中心のループは CPython の約1.5倍遅い(バイトコード化が要る)、WSL での Android ビルド。
**English**: `list.append` got a dedicated fast path: the sieve benchmark (`tests/bench_list.py`, 3M elements) went from ~3.5x slower than CPython to **~1.2x**. User-defined exception class inheritance is supported (`class NotFound(AppError)` is caught by `except AppError:` / `except Exception:`; `tests/t13_userexc.py`, 0 differences vs CPython). **Open**: Snapdragon / BSD / iOS hardware or runnable packages (no devices at hand); `while` + index-assignment heavy loops are ~1.5x slower than CPython (needs a bytecode stage); Android build in WSL.

## 2026-11-17 到達点 / Status
**日本語**: v0.4.1 公開(macOS/Linux x64+arm64、Android aarch64、`RMojo-Setup-x64/arm64.exe`)。Windows・Android実機・TVエミュレーター(i686)で確認済み。`sorted(set/tuple/dict/str)`を修正(`tests/t8_sorted_iter.py`)。未了: 実機Snapdragon、WSLでのLinux版NDKビルド。
**English**: v0.4.1 released (macOS/Linux x64+arm64, Android aarch64, Windows x64/arm64 installers); verified on Windows, a real Android phone and the Android TV (i686) emulator. `sorted()` over set/tuple/dict/str fixed. Open: real Snapdragon hardware, Linux-NDK build inside WSL.

## open-cpu の同梱と、アクセラレーターの扱い(2026-11-17)
- **同梱済み(実行時に AVX-512BW > AVX2 > NEON > スカラーを自動選択、`OPEN_CPU_MAX_ISA`で上限指定可)**: RFastAPI(`--cpu`、長いクエリ文字列の探索)、RMojo(`rmojo cpu`、`str.find`/`str.count`)、open-web-server・open-easy-web(起動時の要約、`System/GetCpu`、FastCGIヘッダー走査)。実機はNEONをSnapdragon端末2台で、AVX-512BWはCIで確認(開発PCはAVX2まで)。
- **2FastAPI**: 変換ツール(Python)で、実行時の計算処理を持たないため open-cpu は使わない。
- **open-cuda / aruaru-llm / open-directx は同梱しない**: 共有基盤を1回だけVPSに入れ、各サイトはConnect/gRPCで呼ぶ方針(本ファイル冒頭の配備アーキテクチャ方針)に従う。
- **ブラウザ(Windows/Linux/Mac/Android/iPhone)**: 計算はサーバー側で行うため、どの端末のブラウザからでも利用できる。RMojoのWASM(`wasm32-unknown-unknown`の`cargo check`は通過)は将来の遊び場候補。WASMでは open-cpu のSIMD自動選択は使わない。
- **スマホのアクセラレーター化**: `open-cpu/remote`(`open-cpu-remote`)。実測では手元PCが速いため自動判断は「手元のみ」で、手元が非力な場合に効く。詳細は`open-cpu/remote/README.md`。

## 起動時の自動バージョンアップ(2026-11-17)/ Self-update at startup
**日本語**: 起動のたびに前回の確認から24時間以上たっていれば、切り離した子プロセスで GitHub の最新リリースを調べ、新しければ取得して入れ替える(起動は遅くならない。更新は次回の起動から有効で、その旨を一度だけ表示)。**リリースの `<ファイル名>.sha256` と一致したときだけ**入れ替え、`.sha256` が無いリリース・GitHub 以外の取得先・先行版(-alpha 等)へは更新しない。信頼の根拠は GitHub への TLS と SHA-256(電子署名ではない)。手動実行と停止は下表。失敗は黙って次回に回し、理由は状態ディレクトリの `last_error` に残る。
**English**: On each start, if 24 h have passed since the last check, a detached child process queries the latest GitHub release and, if newer, downloads and swaps it in (startup is not delayed; the update takes effect on the next start, announced once). It installs **only if the SHA-256 matches the release's `<file>.sha256`**; releases without `.sha256`, non-GitHub hosts and pre-releases are refused. Trust = TLS to GitHub + SHA-256 (not a signature). Failures are silent and recorded in `last_error` in the state directory.
- RMojo: Linux/macOS/Android は `tar.gz` の `rmojo` を同じ場所へ rename で入れ替え(実行中でも安全)、Windows は公式 `RMojo-Setup-<arch>.exe` を静かに実行(利用者権限)。手動: `rmojo update`、停止: `RMOJO_NO_UPDATE=1`(`CI` 設定時も停止)。状態: `~/.rmojo/`。Windows 実機で v0.4.3 のダウンロード→SHA-256 検証→Setup 静か実行→アンインストールまで確認済み(2026-11-17)。

## 上流の新版への追従(2026-11-17)/ Following upstream releases
- **定期試験**: CI を毎日(UTC 03:23)実行し、最新の Python・Flask・Django・FastAPI・Starlette(RMojo は最新の CPython との差分試験)で再試験。失敗したら日付つきの issue を1件起こす。
- **easy-web.tokyo**: `runo/scripts/refresh_versions.py` を VPS のタイマー(`easy-web-intros-refresh.timer`、1時間ごと)で実行し、RFastAPI・RMojo・2FastAPI・2FastAPI-VSC の最新版と上流(Python・Flask・Django・FastAPI・Starlette・Rust・Mojo)の最新版を各紹介ページと `/demo` に表示(`<製品>/versions.json`)。ページはダウンロード専用のまま。
- **未了**: 上流の新版が出たときに、利用者の環境(Flask/Django 等)まで自動で上げる機能は無い(本製品が更新するのは本製品自身)。aruaru-llm の同梱は未着手(open-cpu は同梱済み)。iPhone・iPad には対応していない。

## 他OSでの自動更新の試験(2026-11-17)/ Updater tests on other OSes
**日本語**: Android実機(arm64、Android 14)で、版を0.0.1に偽装したビルドが `rmojo update` で実リリース v0.4.3 を取得→SHA-256検証→置換し、次回起動で更新通知が出ることを確認(`cargo ndk -t arm64-v8a`、`adb`、Git Bashでは `MSYS_NO_PATHCONV=1` が要る)。macOS(x64/arm64)・Linux(x64/arm64)は CI の `update-test` ジョブ(版を0.0.1に偽装→実リリースへ更新→通知まで)で毎回確認。**未了**: iOS(実行パッケージが無く対象外)、Snapdragon/BSD実機。
**English**: On a real Android 14 arm64 phone, a build disguised as 0.0.1 ran `rmojo update`, fetched the real v0.4.3, verified SHA-256, replaced itself, and announced the update on the next start (`cargo ndk -t arm64-v8a`; Git Bash needs `MSYS_NO_PATHCONV=1` for adb). macOS (x64/arm64) and Linux (x64/arm64) are covered on every CI run by the `update-test` job. **Open**: iOS (no runnable package), Snapdragon/BSD hardware.

## 2026-11-18 追記 / Addendum (v0.4.4)
**日本語**: 更新の競合を修正。起動時に裏で動く更新ワーカーと明示の`rmojo update`が同じ`rmojo.new`を奪い合い、`No such file`で失敗した(CIのLinux/macOSで再現)。作業ファイル名にPIDを入れて解消、GitHub APIが取れない(レート制限)ときは`releases/latest`のリダイレクトで代替、失敗箇所をエラーに明記。`updater-e2e`ワークフロー(週次・手動)を追加し、Linux x64/arm64・macOS arm64で実リリースへの更新を確認。macOS Intelはランナーが動かず未確認。**再開用メッセージ**: 「`F:\RMojo` を開き `cargo test --release` で確認、PORTING.mdの未了(Snapdragon/BSD実機、macOS Intel)を続けて。」
**English**: Fixed an updater race: the background worker spawned at startup and an explicit `rmojo update` fought over the same `rmojo.new` (reproduced in CI on Linux/macOS). The staged name now includes the PID; if the GitHub API fails (rate limit) it falls back to the `releases/latest` redirect; errors name the failing step. A weekly/manual `updater-e2e` workflow verifies updating to the real release on Linux x64/arm64 and macOS arm64 (macOS Intel: runner never started, unverified). **Resume**: open `F:\RMojo`, run `cargo test --release`, continue with Snapdragon/BSD hardware and macOS Intel.

## 2026-11-18 追記2 / Addendum 2
**日本語**: **Snapdragon実機**: M06(SM7435=Snapdragon 7s Gen 2、Cortex-A55×4+A78×4)で v0.4.4 を実行し、`rmojo cpu`(neon/dotprod/lse等)と、版を0.0.1に偽装した `cargo ndk` ビルドの `rmojo update` → 実リリース v0.4.4 への置換を確認。**BSD**: GitHub の FreeBSD 14.2 仮想マシン(`freebsd.yml`、週次・手動)でビルド・全11試験・`rmojo cpu` が成功。BSD向けの配布物は無いので、更新は何もしないのが正しい動作(試験もそう直した)。実機のBSDは未確認。
**English**: **Snapdragon hardware**: on the M06 (SM7435 = Snapdragon 7s Gen 2, Cortex-A55 x4 + A78 x4) v0.4.4 ran `rmojo cpu` (neon/dotprod/lse...), and a `cargo ndk` build disguised as 0.0.1 updated itself to the real v0.4.4 with `rmojo update`. **BSD**: the build, all 11 tests and `rmojo cpu` pass in a GitHub FreeBSD 14.2 VM (`freebsd.yml`, weekly/manual). There is no BSD release asset, so the updater correctly does nothing there (the test now says so). Real BSD hardware is unverified.

## 2026-11-22 追記: FreeBSD 14.5 での試験 / FreeBSD 14.5 test
**日本語**: Windows 上の QEMU(WHPX)で起動した FreeBSD 14.5-RELEASE で、`cargo test --release` 11件成功、`rmojo update` は「最新です(0.4.4)」。BSD 用のリリース添付は無いので更新機能は何もしないのが正しい。詳細は `F:\runo\PORTING.md` 末尾。実機 BSD は未確認。
**English**: On FreeBSD 14.5-RELEASE booted in QEMU (WHPX) on Windows, `cargo test --release` passes 11 tests and `rmojo update` prints "up to date (0.4.4)". With no BSD release asset the updater correctly does nothing. See the end of `F:\runo\PORTING.md`. Real BSD hardware is unverified.

## 2026-11-23 追記: RFastAPI からの利用設計
RMojo を FastAPI 互換サーバー(RFastAPI)のハンドラ実行系にする設計を `RFastAPI/DESIGN-MOJO.md` に書いた。RMojo 側の必要作業は(1)`rmojo-core` へのライブラリ化(動作を変えない分割、`tests/run.py` 差分0)、(2)ステップ/時間/メモリ上限(実測で無限ループ・メモリ増加は現状止まらない、再帰のみ上限あり)、(3)`Program::call` API。実装は未着手。

## 2026-11-23 追記: ライブラリ化(段階1) / Library split (stage 1)
**日本語**: `src/main.rs` を `src/lib.rs`(コア)と薄い `main.rs` に分け、公開API `compile_source(src)` / `CompiledProgram::call(name, &[Value])`(`Value`=Int/Float/Bool/Str/Null)を追加。CPython との差分0(`tests/run.py`)・単体11件・`tests/api.rs` 成功。**未了**: `Limits`(ステップ数・時間・メモリ。`while True` と `list.append` は5秒でも止まらない実測のため新規実装が要る)、リスト/辞書の値、RFastAPI(`runtime:"rmojo"`)からの呼び出し。設計は `RFastAPI/DESIGN-MOJO.md`。
**English**: `src/main.rs` is split into `src/lib.rs` (core) and a thin `main.rs`, with a public API `compile_source(src)` / `CompiledProgram::call(name, &[Value])`. Zero differences against CPython, 11 unit tests and `tests/api.rs` pass. **Open**: `Limits` (steps/time/memory; infinite loops are not stopped today), list/dict values, and calling from RFastAPI (`runtime:"rmojo"`).

## 2026-11-23 追記: ステップ上限(段階2の一部) / Step limit
**日本語**: `Limits{max_steps}` と `CompiledProgram::call_limited` を追加。while/for(型付き整数パスを含む)の反復ごとに1減らし、尽きると `LimitError: step limit exceeded`。無限の `while True`(list.append・型付き整数)が止まることを試験で確認、CPython との差分0。**未了**: 経過時間・メモリ上限、再帰以外の大きな単発処理(巨大な `range`・文字列の掛け算)、ForIn の反復、RFastAPI からの呼び出し。
**English**: Added `Limits{max_steps}` and `call_limited`: each while/for iteration (including the typed-int path) costs one step; at zero the call fails with `LimitError`. Infinite loops now stop (tested); zero differences vs CPython. **Open**: wall-time and memory limits, large one-shot operations, ForIn iterations, and the RFastAPI call path.

## 2026-11-23 追記: 時間上限(段階1の続き) / Wall-time limit
**日本語**: `Limits` に `max_ms` を追加(ループ1024回ごとに時計を確認、超過で `LimitError: time limit exceeded`)。無限ループ(整数・list.append)が100msで止まる試験を追加、`cargo test` 14件成功、CPython との差分0。**未了**: メモリ上限、巨大な `range`・文字列の掛け算など反復を伴わない単発処理、RFastAPI からの呼び出し(段階2: `rmojo-py`)。
**English**: Added `Limits.max_ms` (clock checked every 1024 loop iterations; `LimitError: time limit exceeded`). Infinite loops stop at 100 ms (tested); all tests pass, zero diffs vs CPython. **Open**: memory limit, one-shot heavy operations, and the RFastAPI call path (stage 2).

## 2026-11-24 メモリ上限 / Memory caps
上記の上限を追加。`cargo test` 全成功。RFastAPI の段階0の未了(メモリ上限)は、要素数の上限で一部解消(RSS 上限は未了)。次は段階2 `rmojo-py`。
Caps added; `cargo test` passes. RFastAPI stage-0's memory item is partly covered by the element cap (RSS cap open). Next: stage 2 `rmojo-py`.

## 2026-11-25 現況・未了 / Status and open items

### 日本語

現状: Mojo との互換を目指す言語。見た目は Python 構文、中身は Rust(C++ なし)。最近は実行の上限を追加した(ループ回数、時間 Limits.max_ms、リスト・文字列・range の要素数の上限で MemoryError)。POLICY.md も新設した。残り: Mac・iPhone の実機での確認(ここには実機がありません)。翻訳: AI 翻訳(ja/en 以外)、ネイティブの確認はまだです。

### English

Status: a language aiming at Mojo compatibility: Python syntax on the surface, Rust inside (no C++). Recently it gained execution limits (loop steps, a time limit Limits.max_ms, and element-count caps on lists, strings and ranges that raise MemoryError). POLICY.md was also added. Open: checks on a real Mac and iPhone (no such devices here). Translations: AI-translated (other than ja/en), not yet checked by native speakers.

<!-- directive-20261125-1130 -->
## 2026-11-25 指示(11:30 まで確認不要) / Directive (no confirmation until 11:30)
**日本語**: 2026-11-25 11:30 まで、未了は確認なしで完成まで自動で進める。需要が少ない・必要性が低いと判断される、あるいは1から大規模に作り直す必要があっても、別の方式で済ませず、正面から作り直す。同時に開発する対象: COBOL_to・Java_to・RFastAPI・2RFastAPI(他の言語・フレームワークから RFastAPI 互換へ。Node.js・TypeScript は例外的に選べ、選ばない選択も可能)・RMojo・RPoRea(RPoem と Reaxt の統合)・2RPoRea(他の言語・フレームワークから RPoRea へ)・Reaxt(React+Next.js+Nuxt.js+Nest.js の統合)。1つ変えたら他を確認し、README・CLAUDE・PORTING・POLICY を日英で同じ日に更新する。
**English**: Until 2026-11-25 11:30, carry unfinished work through to completion automatically without asking. Even if demand looks low or a large from-scratch rewrite is needed, do not substitute another approach; do the real work. Developed together: COBOL_to, Java_to, RFastAPI, 2RFastAPI (converts other languages and frameworks to RFastAPI-compatible code; Node.js and TypeScript are an optional exception and choosing neither is allowed), RMojo, RPoRea (RPoem and Reaxt integrated), 2RPoRea (converts other languages and frameworks to RPoRea) and Reaxt (React + Next.js + Nuxt.js + Nest.js integrated). When one changes, check the others and update README, CLAUDE, PORTING and POLICY in Japanese and English the same day.

<!-- directive-20261125-mojo -->
## 2026-11-25 追記: RFastAPI は Mojo から使えること / Addendum: RFastAPI must be usable from Mojo
**日本語**: RFastAPI は **Mojo から使用できる仕様**を保つ(Python 構文・Rust 実装・Mojo 対応、Windows では RMojo の `compat/wsl-bridge` 経由で WSL 上の Mojo を使う)。2RFastAPI の変換結果も Mojo から使えること。現状: `mojo/` は参照実装で、段階B・Cのサーバーは実験的。Mojo からの呼び出しの実機確認は、確認済みの範囲だけを「確認済み」と書く。11:30 まで確認なしで自動で進める。
**English**: RFastAPI keeps the **specification of being usable from Mojo** (Python syntax, Rust core, Mojo support; on Windows the real Mojo in WSL is driven through RMojo's `compat/wsl-bridge`). Output of 2RFastAPI must be usable from Mojo too. Current state: `mojo/` is a reference implementation and its stage B/C servers are experimental. Only what was actually run is called "verified". Continue automatically without asking until 11:30.

## 2026-11-25 追記: COBOL→Mojo 変換(最小範囲) / COBOL to Mojo (small scope)
**日本語**: `tools/cobol2mojo/cobol_py2mojo.py` を追加。COBOL_to の Python 出力(`--target fastapi` の `programs/*.py`)を読み、整数・文字列の項目、段落、PERFORM、IF、WHILE、加減乗算、`_tdiv`/`_rdiv`/`_fmt`、DISPLAY、GO TO、STOP RUN だけを `.mojo` に変換する。それ以外は変換せず TODO として報告する。WSL(Ubuntu-24.04、`/root/mojo-venv`、Mojo 1.2)で `tools/cobol2mojo/verify.sh` を使い、COBOL_to の試験用20本のうち **hello・calc・eval・eval2 の4本で Python 出力と完全一致**(警告なし、1本あたり約7〜11秒。ほぼコンパイル時間)。**TODO(16本)**: comp3・features・search1(表=リスト項目)、fileio・merge1・sort1・sort2・sql1(ファイル入出力)、sql2〜sql7(SQL)、inspect2(INSPECT)、misc(DISPLAY の別形式)。
**English**: Added `tools/cobol2mojo/cobol_py2mojo.py`. It reads COBOL_to's Python output (`programs/*.py` from `--target fastapi`) and converts only integer/string fields, paragraphs, PERFORM, IF, WHILE, + - *, `_tdiv`/`_rdiv`/`_fmt`, DISPLAY, GO TO and STOP RUN into `.mojo`; anything else is reported as TODO, not converted. Verified in WSL (Ubuntu-24.04, `/root/mojo-venv`, Mojo 1.2) with `tools/cobol2mojo/verify.sh`: of COBOL_to's 20 sample programs, **hello, calc, eval and eval2 match the Python output exactly** (no warnings; about 7 to 11 s each, mostly compile time). **TODO (16)**: comp3, features, search1 (tables/list fields), fileio, merge1, sort1, sort2, sql1 (file I/O), sql2 to sql7 (SQL), inspect2 (INSPECT), misc (another DISPLAY form).

## 2026-11-26 cobol2mojo の拡張(12/20本が一致) / cobol2mojo extended (12 of 20 match)
**日本語**: `tools/cobol2mojo/cobol_py2mojo.py` を拡張した。追加: 表(`[0]*N` → `List[Int]`)、段落内の局所変数、`abs`・`10 ** k`、改行なしの DISPLAY、文字列操作(連結・UNSTRING の分割・数え上げ・置換・大文字化・数字判定・INSPECT の検索/切り出し/先頭一致回数)、ファイル入出力(`_FILES` の固定長レコードの OPEN/READ/WRITE/CLOSE と FILE STATUS)、SORT/MERGE(ファイル読込・安定ソート・書き出し、INPUT/OUTPUT PROCEDURE)。CALL は Python と同じく例外で停止する。WSL(Ubuntu-24.04、Mojo 1.2)の `verify.sh` で、**hello・calc・eval・eval2・comp3・features・search1・inspect2・fileio・merge1・sort1・sort2 の12本が Python 出力と完全一致**(Mojo の警告・エラーなし)。**TODO(8本)**: sql1〜sql7(Python 側の `SQL_HANDLER`=SQL 処理系を Mojo に写す必要があり未着手)、misc(Python 自身が CALL "GREET" で NotImplementedError になり正常出力が無いため、一致を確認できない。変換自体はでき、Mojo も同じ例外で止まる)。数値の読み取り `_num` は Python の `int()` のうち符号と数字だけを扱う(`1_0` 等は未対応)。
**English**: Extended `tools/cobol2mojo/cobol_py2mojo.py` with tables (`[0]*N` to `List[Int]`), paragraph locals, `abs` and `10 ** k`, DISPLAY without newline, string operations (concatenation, UNSTRING split, count, replace, upper, numeric test, INSPECT find/slice/leading count), file I/O (fixed-length records from `_FILES`: OPEN/READ/WRITE/CLOSE with FILE STATUS) and SORT/MERGE (read files, stable sort, write, INPUT/OUTPUT PROCEDURE). CALL raises, as in Python. With `verify.sh` in WSL (Ubuntu-24.04, Mojo 1.2), **12 programs match the Python output exactly: hello, calc, eval, eval2, comp3, features, search1, inspect2, fileio, merge1, sort1, sort2** (no Mojo warnings or errors). **TODO (8)**: sql1 to sql7 (the Python `SQL_HANDLER`, an SQL engine, must be mirrored in Mojo; not started) and misc (Python itself raises NotImplementedError at CALL "GREET", so there is no normal output to compare; it converts, and Mojo stops with the same error). `_num` handles only sign and digits of Python's `int()` (no `1_0` etc.).

## 2026-11-26 cobol2mojo: SQL・CALL を Python 連携で対応(チェックポイント) / SQL and CALL through the Python bridge (checkpoint)
**日本語**: SQL(`SQL_HANDLER`・カーソル・PREPARE)と CALL の文は、Mojo の Python 連携(`std.python`)で、生成元の COBOL_to モジュールのソースを埋め込んで実行する(sqlite3 は Python 側の標準のまま)。項目は文ごとに Mojo⇔Python で同期する。CALL の登録先は `tools/cobol2mojo/c2m_external.py`(`register(EXTERNAL)`)で、`verify.sh` が Python 側・Mojo 側の両方に同じ登録をする。実測: **misc と sql1 は Python 出力と一致**(Mojo の警告・エラーなし)。sql2〜sql7 は変換はできており、20本まとめての再検証が実行中(未確認)。注意: SQL は Mojo 自前ではなく Python の sqlite3 を呼ぶ方式で、純 Mojo の SQL 処理系は未着手。
**再開用メッセージ**: `F:\RMojo` で `python -X utf8 tools/cobol2mojo/cobol_py2mojo.py F:\_work_mojo3\programs F:\_work_mojo4m` を実行し、WSL(Ubuntu-24.04)で `bash /mnt/f/RMojo/tools/cobol2mojo/verify.sh /mnt/f/_work_mojo3 /mnt/f/_work_mojo4m sql2 sql3 sql4 sql5 sql6 sql7` を実行して結果を確認する。DIFF なら `/tmp/c2m_err_<名前>.txt` を見て直す。確認できたものだけを日英で記録して push する。
**English**: SQL statements (`SQL_HANDLER`, cursors, PREPARE) and CALL now run through Mojo's Python interop (`std.python`): the generated COBOL_to module source is embedded and exec'd, so sqlite3 stays on the Python side. Fields are synced between Mojo and Python around each such statement. CALL targets are registered in `tools/cobol2mojo/c2m_external.py` (`register(EXTERNAL)`), and `verify.sh` applies the same registration on both sides. Measured: **misc and sql1 match the Python output** (no Mojo warnings or errors). sql2 to sql7 convert; the full 20-program re-check is still running (unverified). Note: SQL calls Python's sqlite3, not a pure-Mojo SQL engine (not started).
**Resume message**: in `F:\RMojo`, run `python -X utf8 tools/cobol2mojo/cobol_py2mojo.py F:\_work_mojo3\programs F:\_work_mojo4m`, then in WSL (Ubuntu-24.04) run `bash /mnt/f/RMojo/tools/cobol2mojo/verify.sh /mnt/f/_work_mojo3 /mnt/f/_work_mojo4m sql2 sql3 sql4 sql5 sql6 sql7`. For a DIFF, read `/tmp/c2m_err_<name>.txt` and fix. Record only verified results in Japanese and English, then push.

## 2026-11-26 cobol2mojo: 20本すべて一致 / all 20 samples match
**日本語**: 直前のチェックポイントの再検証が終わり、WSL(Ubuntu-24.04、Mojo 1.2)の `verify.sh` で **COBOL_to の試験用20本すべて(hello・calc・eval・eval2・comp3・features・search1・inspect2・fileio・merge1・sort1・sort2・misc・sql1〜sql7)が Python 出力と完全一致**(Mojo の警告・エラーなし)。前節の「sql2〜sql7 は未確認」はこれで解消。ただし SQL と CALL は Mojo の Python 連携で Python 側(sqlite3・登録関数)を呼ぶ方式で、純 Mojo の SQL 処理系は未着手。misc の CALL は試験用の登録先 `c2m_external.py` を使った比較。
**English**: The re-check from the previous checkpoint finished. With `verify.sh` in WSL (Ubuntu-24.04, Mojo 1.2), **all 20 COBOL_to sample programs (hello, calc, eval, eval2, comp3, features, search1, inspect2, fileio, merge1, sort1, sort2, misc, sql1 to sql7) match the Python output exactly** (no Mojo warnings or errors), which resolves the "sql2 to sql7 unverified" note above. SQL and CALL still go through Mojo's Python interop (sqlite3 and the registered functions run in Python); a pure-Mojo SQL engine is not started. misc's CALL is compared using the test registry `c2m_external.py`.

## 2026-11-27 追記: 純 Mojo の SQL への手がかり(FFI で SQLite を直接呼べる) / Lead for a pure-Mojo SQL path (calling SQLite directly over FFI)
**日本語**: SQL を Python の sqlite3 に頼らず Mojo だけで動かす道を調べた。**実測**: WSL(Ubuntu-24.04、Mojo 1.2)で、Mojo から C の `libsqlite3.so.0` を直接呼べた(`from std.ffi import OwnedDLHandle`、`OwnedDLHandle("libsqlite3.so.0").get_function[Int32]("sqlite3_libversion_number")()` が `3045001` を返す)。書き方の落とし穴: `get_function` の型引数は関数型ではなく**戻り値の型**(`get_function[Int32]("名前")`)で、引数は呼ぶときに渡す。これで `sqlite3_open`・`sqlite3_prepare_v2`・`sqlite3_bind_*`・`sqlite3_step`・`sqlite3_column_*` を使う純 Mojo の `SQL_HANDLER` を書けば、Python を介さずに済む見込み。**まだ作っていない理由(正直に)**: 現在の変換は COBOL_to の Python 出力を Mojo へ訳す方式で、SQL の文は `_c, _r = SQL_HANDLER(..)`・`self._cur[名前] = [_r, 0]`・`SQL_NULL` との比較など、Python のタプル展開・辞書・リストを使う形で出る(`COBOL_to/src/convert.rs` の約3500〜3700行)。これらを全部 Mojo の文へ訳す(カーソル・PREPARE・NULL 指示変数を含む)のは大きな作業で、20本の一致を保つ再検証が要る。**次の手**: (1) 純 Mojo の `SQL_HANDLER`(open/exec/行の取得/SQLCODE)を試作して sql1 で Python 版と比較、(2) 変換器にタプル展開・カーソルの辞書の訳を足す。それまで SQL は従来どおり Mojo の Python 連携(20本すべて一致)。
**English**: I looked into running SQL in pure Mojo without Python's sqlite3. **Measured**: in WSL (Ubuntu-24.04, Mojo 1.2), Mojo called the C library `libsqlite3.so.0` directly (`from std.ffi import OwnedDLHandle`; `OwnedDLHandle("libsqlite3.so.0").get_function[Int32]("sqlite3_libversion_number")()` returned `3045001`). Pitfall: the type argument of `get_function` is the **return type**, not a function type (`get_function[Int32]("name")`), and the arguments are passed at the call. A pure-Mojo `SQL_HANDLER` built on `sqlite3_open`, `sqlite3_prepare_v2`, `sqlite3_bind_*`, `sqlite3_step` and `sqlite3_column_*` should therefore avoid Python entirely. **Why it is not built yet (honestly)**: the converter translates COBOL_to's Python output into Mojo, and SQL statements come out as Python tuple unpacking, dicts and lists (`_c, _r = SQL_HANDLER(..)`, `self._cur[name] = [_r, 0]`, comparisons with `SQL_NULL`; about lines 3500-3700 of `COBOL_to/src/convert.rs`). Translating all of that to Mojo statements (cursors, PREPARE, NULL indicator variables) is a large job that needs the 20-program match to be re-verified. **Next**: (1) prototype a pure-Mojo `SQL_HANDLER` (open/exec/fetch/SQLCODE) and compare with the Python version on sql1; (2) teach the converter tuple unpacking and the cursor dict. Until then SQL keeps using Mojo's Python interop (all 20 programs match).

## 2026-11-27 追記(2): 純 Mojo の SQL_HANDLER を試作して動いた / Pure-Mojo SQL_HANDLER prototype works
**日本語**: 前節で「次の手」にした (1) を実施。`tools/cobol2mojo/c2m_sql.mojo` に、C の `libsqlite3.so.0` を FFI で直接呼ぶ純 Mojo の `SqlRt.handler(sql, params) -> SQLCODE`(行は `rt.rows` に文字列で入る。NULL は COBOL_to と同じ `\x00NULL`)を試作した。WSL(Ubuntu-24.04、Mojo 1.2)で `mojo tools/cobol2mojo/c2m_sql.mojo` を実行し、sql1 と同じ文の結果が出た: `CREATE`=0、`COUNT(*)`=3、`SELECT … WHERE ID = ?`=`BOB 20.25`、該当なし=0行(変換側の `_r` が空なら SQLCODE 100 にする既存の規則と同じ形)、カーソル相当の `AMT > 6 ORDER BY ID`=`ROW 1 ALICE` `ROW 2 BOB`、構文エラー=-1(Python 版の `sqlite3.Error` → -1 と同じ)。**Mojo の警告・エラーなし**(`alloc` は使わず `List[Int]` を出力引数の置き場にした)。**まだ**: 変換器への組み込み(タプル展開 `_c, _r = SQL_HANDLER(..)`・カーソルの辞書 `self._cur[名前] = [_r, 0]`・`SQL_NULL` との比較を Mojo の文へ訳す)と、20本の再検証。浮動小数の文字列表現(Python の `str(float)` と SQLite の `column_text`)が桁によって違う可能性は未検証。
**English**: Did step (1) of the previous section's "next steps". `tools/cobol2mojo/c2m_sql.mojo` prototypes a pure-Mojo `SqlRt.handler(sql, params) -> SQLCODE` that calls the C `libsqlite3.so.0` over FFI (rows land in `rt.rows` as strings; NULL is the same `\x00NULL` as COBOL_to). Running `mojo tools/cobol2mojo/c2m_sql.mojo` in WSL (Ubuntu-24.04, Mojo 1.2) reproduced sql1's statements: `CREATE` = 0, `COUNT(*)` = 3, `SELECT … WHERE ID = ?` = `BOB 20.25`, no match = 0 rows (the same shape as the existing rule where an empty `_r` becomes SQLCODE 100), a cursor-like `AMT > 6 ORDER BY ID` = `ROW 1 ALICE` and `ROW 2 BOB`, and a syntax error = -1 (same as the Python version's `sqlite3.Error` → -1). **No Mojo warnings or errors** (no `alloc`; a `List[Int]` holds the output arguments). **Not yet**: wiring it into the converter (translating the tuple unpacking `_c, _r = SQL_HANDLER(..)`, the cursor dict `self._cur[name] = [_r, 0]` and comparisons with `SQL_NULL` into Mojo statements) and the 20-program re-check. Whether Python's `str(float)` and SQLite's `column_text` differ for some magnitudes is unverified.

## 2026-11-27 追記: SQL を純 Mojo で変換(Python 連携なし) / Update: SQL translated to pure Mojo
**日本語**: `tools/cobol2mojo` が、COBOL_to の Python 出力にある SQL 文(`SQL_HANDLER`・SQLCODE・NULL 指示変数・カーソルの OPEN/FETCH/CLOSE・PREPARE/EXECUTE・`_sqlnum`)を、Python の埋め込みなしの Mojo に訳すようになった。実行時は `c2m_sql.mojo`(C の `libsqlite3` を FFI で直接呼ぶ `SqlRt`)を生成物へ取り込む。**実測**(WSL Ubuntu-24.04、Mojo 1.2): COBOL_to の試験用20本すべてが Python 出力と一致(`verify.sh`)、うち sql1〜sql7 は生成物に `_pyx`(Python 連携)が0。認識できない SQL の形が出たら、従来どおり Python 連携に戻る(失敗させない)。COMMIT/ROLLBACK は開いたトランザクションが無ければ 0 を返す(Python 版と同じ)。**未了**: ファイル SORT/MERGE の一部(merge1・sort1・sort2)と misc(CALL)は、まだ Python 連携を使っている。`COBOL_SQL_DB`(DB ファイル指定)は純 Mojo 版では未対応(常にメモリ DB)。
**English**: `tools/cobol2mojo` now translates the SQL statements found in COBOL_to's Python output (`SQL_HANDLER`, SQLCODE, NULL indicator variables, cursor OPEN/FETCH/CLOSE, PREPARE/EXECUTE, `_sqlnum`) into Mojo with no embedded Python. At run time the generated file includes `c2m_sql.mojo` (`SqlRt`, which calls C `libsqlite3` directly over FFI). **Measured** (WSL Ubuntu-24.04, Mojo 1.2): all 20 COBOL_to sample programs match the Python output (`verify.sh`), and sql1 to sql7 contain zero `_pyx` (Python bridge) calls. If an unrecognised SQL shape appears, it falls back to the Python bridge as before (it does not fail). COMMIT/ROLLBACK return 0 when no transaction is open, as in the Python version. **Open**: file SORT/MERGE parts (merge1, sort1, sort2) and misc (CALL) still use the Python bridge; `COBOL_SQL_DB` (DB file selection) is not supported in the pure-Mojo path (always an in-memory DB).

## 2026-11-27 追記(2): ファイル SORT/MERGE の不要な Python 連携を除去 / Update (2): no needless Python bridge for SORT/MERGE
**日本語**: merge1・sort1・sort2 は文を全部 Mojo に訳せているのに、ファイル SORT/MERGE のループ変数(タプル)を「Python が必要」と誤判定し、使われない Python 連携の部品(`_pyx` など)を出力に含めていた。判定から `for` の対象を外し、**Python 連携が残るのは CALL を使う misc だけ**になった。20本すべてが Python 出力と一致(`verify.sh`、WSL Ubuntu-24.04、Mojo 1.2)。**未了**: misc の `CALL`(登録した外部関数を呼ぶ部分)の純 Mojo 化、`COBOL_SQL_DB` の対応。
**English**: merge1, sort1 and sort2 were fully translated to Mojo, but the loop variable (a tuple) of the file SORT/MERGE was misjudged as needing Python, so unused Python-bridge parts (`_pyx` and so on) were included in the output. `for` targets are now excluded from that check, and **only misc (which uses CALL) keeps the Python bridge**. All 20 programs still match the Python output (`verify.sh`, WSL Ubuntu-24.04, Mojo 1.2). **Open**: a pure-Mojo `CALL` (calling registered external functions) for misc, and `COBOL_SQL_DB` support.

## 2026-11-27 追記(3): 純 Mojo の SQL で DB ファイルを指定できる(COBOL_SQL_DB) / Update (3): COBOL_SQL_DB in pure-Mojo SQL
**日本語**: 純 Mojo の SQL 処理系が、Python 版と同じく環境変数 `COBOL_SQL_DB` で SQLite の DB ファイルを指定できるようになった(未設定ならメモリ DB)。**実測**: `COBOL_SQL_DB=/tmp/x.db` で sql1 を実行するとファイルが作られ、出力は従来と同じ。20本すべて Python 出力と一致(`verify.sh`)。**補足**: misc の `CALL` は、呼び先が Python で登録する外部関数(`EXTERNAL`)なので、Python 連携を使うのが仕様。純 Mojo で呼ぶには Mojo 側の登録先が別途必要(未着手)。
**English**: The pure-Mojo SQL runtime can now select the SQLite database file through the environment variable `COBOL_SQL_DB`, as the Python version does (in-memory DB when unset). **Measured**: running sql1 with `COBOL_SQL_DB=/tmp/x.db` creates the file and prints the same output as before; all 20 programs still match the Python output (`verify.sh`). **Note**: misc's `CALL` targets external functions registered from Python (`EXTERNAL`), so using the Python bridge is by design; calling them from pure Mojo would need a separate Mojo-side registry (not started).


## 2026-11-27 追記(4): CALL の純 Mojo 化 / Update (4): pure-Mojo CALL
**日本語**: `cobol_py2mojo.py` の第3引数に Mojo ファイルを渡すと(`python3 cobol_py2mojo.py <programs> <out> c2m_external.mojo`)、`def c2m_ext_名前(引数...) raises -> Int` と書いた関数が `CALL "名前" USING ...` の呼び先になる(出力にそのファイルを取り込む。USING の項目は型つきの引数)。登録された呼び先だけの場合、Python 連携(`_pyinit` など)は出力に入らない。登録のない名前は従来どおり Python 連携または「登録されていない」エラー。`tools/cobol2mojo/c2m_external.mojo` に GREET を置いた。**実測**: COBOL_to の試験20本を WSL Ubuntu-24.04(Mojo 1.2)で Python 出力と比べ、20本すべて一致(misc は Python 連携なし)。**限界**: 戻り値は捨てる、引数は USING の項目をそのまま渡す(BY REFERENCE の書き戻しなし)。
**English**: Passing a Mojo file as the third argument of `cobol_py2mojo.py` (`python3 cobol_py2mojo.py <programs> <out> c2m_external.mojo`) makes functions written as `def c2m_ext_NAME(args...) raises -> Int` the targets of `CALL "NAME" USING ...` (the file is included in the output; USING items are typed arguments). When every CALL target is registered this way, no Python bridge (`_pyinit` etc.) is emitted. Unregistered names keep the old behaviour (Python bridge or the "not registered" error). `tools/cobol2mojo/c2m_external.mojo` provides GREET. **Measured**: COBOL_to's 20 sample programs compared with the Python output in WSL Ubuntu-24.04 (Mojo 1.2): all 20 match (misc runs with no Python bridge). **Limits**: the return value is discarded and arguments are passed by value (no BY REFERENCE write-back).

## Versionless API の方針 / Versionless API policy (2026-11-25)
**日本語**: このリポジトリのAPIは **Versionless**(URL・パッケージ名に `v1` 等を付けず、互換性を壊さず足すだけで進化させる)。欄は足すだけ・足す欄は省略可能・知らない欄は無視・名前変更は新名を足して旧を非推奨に(期限は既定で6か月以上、使用0を確認してから削除)・enumは未知の値を許容・安全上の緊急修正は例外。既存の `.v1` は呼び出し側を壊さないよう当面残し、版なしの別名を追加して段階的に畳む。詳細・出典は [`runo/API-POLICY.md`](https://github.com/aon-co-jp/runo/blob/main/API-POLICY.md) 末尾。適用はこれから順に行う。
**English**: This repository's APIs are **Versionless**: no `v1` in URLs or package names; evolve by adding only, without breaking compatibility. Only add fields, new fields are optional, ignore unknown fields, rename by adding the new name and deprecating the old (default deadline 6 months or more, remove only after confirming zero use), tolerate unknown enum values, emergency security fixes are the exception. Existing `.v1` names stay for now so callers do not break; a versionless alias is added and `.v1` is retired in stages. Details and sources: the end of [`runo/API-POLICY.md`](https://github.com/aon-co-jp/runo/blob/main/API-POLICY.md). Rollout is step by step.

## 完成まで作り切る方針 / Finish everything policy (2026-11-27)
**日本語**: 全リポジトリで、**未確認は自動で確認し、未実施は実施し、未了は完成させる**(確認を求めず進める)。使用頻度が低いと判断される機能や、**1から作り直す大規模開発になる内容でも、やめずに最後まで開発・TEST・DEBUGする**(別の方式で済ませない、後回しにしない)。進め方: 調査(英語・日本語の検索とGitHub) → 設計 → 実装 → 実機/実データで確認 → 失敗は原因を直して再試験 → README・CLAUDE・PORTING・POLICY を日英で更新 → push。「できた」と書くのは実測した範囲だけ、確認できなかった所は「未確認」と正直に書く。例外(確認を取る): 元に戻せない削除、秘密の公開、所有者の認証・決済・実機操作が要るもの、利用者のシステム設定の変更。
**English**: In every repository, **verify what is unverified, do what is not yet done, and finish what is unfinished** automatically, without asking. Even features that look rarely used, or work that means **a large rewrite from scratch, are developed, tested and debugged to the end** (no substituting another approach, no postponing). Method: research (English and Japanese search plus GitHub) -> design -> implement -> verify on real devices or data -> fix causes and retest on failure -> update README, CLAUDE, PORTING and POLICY in Japanese and English -> push. Write "done" only for what was measured, and say "unverified" honestly for the rest. Exceptions that still need confirmation: irreversible deletions, publishing secrets, anything needing the owner's authentication, payment or real-device actions, and changes to the user's system settings.
## 2026-12-02 再検証 / Re-verification (COBOL→Mojo)
**日本語**: 最新の `main` から変換し直し(`cobol_py2mojo.py ... c2m_external.mojo`)、WSL(Ubuntu-24.04、Mojo 1.2)の `verify.sh` で **20本(hello・calc・eval・eval2・comp3・features・search1・inspect2・fileio・merge1・sort1・sort2・misc・sql1〜sql7)すべて Python 出力と一致**を実測(sql1〜7・misc も MATCH、Mojo の警告・エラーなし)。未一致は無し。SQL は純 Mojo(FFI の libsqlite3)、misc の CALL は Mojo 側の登録(`c2m_external.mojo`)。限界: CALL の戻り値は捨て、BY REFERENCE の書き戻しなし。
**English**: Re-converted from the latest `main` and re-ran `verify.sh` in WSL (Ubuntu-24.04, Mojo 1.2): **all 20 programs (including sql1-7 and misc) match the Python output** (MATCH, no Mojo warnings or errors). No mismatches remain. SQL is pure Mojo (libsqlite3 over FFI); misc's CALL uses the Mojo-side registry (`c2m_external.mojo`). Limits: CALL return values are discarded and there is no BY REFERENCE write-back.

## 2026-12-10 Python→Mojo と FastAPI/RFastAPI 経路→Mojo の変換 / Python→Mojo and FastAPI/RFastAPI routes→Mojo
**日本語**: `tools/py2mojo/` を追加(`tools/cobol2mojo` と同じ流儀: Python の `ast` で読み、対応外は `Unsupported` で TODO と報告し、黙って誤変換しない)。
- `py2mojo.py`: 単純な Python(型注釈つき関数、if/elif/else、for(range・リスト・辞書のキー・`items()`)、while・break・continue、リスト(append・len・添字・添字代入)、辞書(リテラル・代入・`in`・`get`)、print、f-string、`str`/`int`/`abs`/`min`/`max`/`list()`/`dict()`、`upper`/`lower`)を Mojo へ。最上位の文は `def main() raises:` になる。Python の「同じリストを2つの名前で共有」(`ys = xs`)は Mojo ではコピーになり意味が変わるため、**変換を拒否**して `list(xs)` と書くよう促す。浮動小数・クラス・内包表記・try・リストの print は未対応(TODO)。
- `fastapi2mojo.py`: FastAPI(または `from rfastapi import FastAPI` の RFastAPI)の `@app.get/post/put/delete/patch` の経路を、Mojo の関数と `handle(method, target) -> "STATUS BODY"` に変換。経路の定数/`{param}` 部分、int/str の経路・クエリ引数(既定値あり/必須)、不正な int・必須欠落は 422、404 `{"detail":"Not Found"}`、メソッド違いは 405、`raise HTTPException(status_code=N, detail=...)`、戻り値は int/str/bool/list[int]/list[str] の辞書を FastAPI の JSONResponse と同じ詰めた JSON で返す。`REQUESTS` の一覧が `main()` になる。要求本文・依存性・レスポンスモデル・ヘッダーは未対応。422 の本文(FastAPI の検証エラー詳細)は再現せず、状態コードだけ比べる。HTTP サーバーは作らない(新しい REST は作らない方針のため、経路処理だけを Mojo の関数にする)。
- **実測**(WSL Ubuntu-24.04、Mojo 1.2.0、`bash tools/py2mojo/verify.sh`): **basics・algos(素の Python、python3 と比較)、api_items(FastAPI)・api_rfastapi(RFastAPI の書き方。参照側は rfastapi 未導入のため FastAPI で実行)の4本すべて MATCH**(Mojo の警告・エラーなし)。FastAPI 側の参照は本物の FastAPI 0.166.0 の TestClient(`/root/fa-venv`、mojo-venv とは別)。試験 `python tools/py2mojo/test_py2mojo.py`(Mojo 不要: 見本の再変換が `samples/*.mojo` と一致、対応外の拒否)6件成功。
- 未確認: 生成した Mojo を RMojo 自身(`rmojo run`)で動かすこと(RMojo は `Dict`・`raises`・`^` 等の Mojo 構文を一部しか読まない)。
**English**: Added `tools/py2mojo/` in the same style as `tools/cobol2mojo` (Python `ast`; anything unsupported raises `Unsupported` and is reported as TODO, never silently mis-converted).
- `py2mojo.py`: simple Python (annotated functions, if/elif/else, for over range/list/dict keys/`items()`, while/break/continue, lists with append/len/index/index assignment, dicts with literals/assignment/`in`/`get`, print, f-strings, `str`/`int`/`abs`/`min`/`max`/`list()`/`dict()`, `upper`/`lower`) to Mojo; top-level statements become `def main() raises:`. Python aliasing (`ys = xs` sharing one list) would become a copy in Mojo, so it is **refused** with a hint to write `list(xs)`. Floats, classes, comprehensions, try and printing a list are TODO.
- `fastapi2mojo.py`: converts the `@app.get/post/put/delete/patch` routes of a FastAPI app (or an RFastAPI app, `from rfastapi import FastAPI`) into Mojo functions plus `handle(method, target) -> "STATUS BODY"`: literal and `{param}` segments, int/str path and query params (default or required), 422 for a bad int or a missing required param, 404 `{"detail":"Not Found"}`, 405 when only the method differs, `raise HTTPException(status_code=N, detail=...)`, and dict returns of int/str/bool/list[int]/list[str] written as the same compact JSON as FastAPI's JSONResponse. The `REQUESTS` list becomes `main()`. Request bodies, dependencies, response models and headers are not supported. The 422 body (FastAPI's validation detail) is not reproduced; only the status is compared. No HTTP server is generated (no new REST): only the routing becomes Mojo functions.
- **Measured** (WSL Ubuntu-24.04, Mojo 1.2.0, `bash tools/py2mojo/verify.sh`): **all 4 samples MATCH: basics and algos (plain Python vs python3), api_items (FastAPI) and api_rfastapi (RFastAPI style; the reference runs it on FastAPI because rfastapi is not installed there)**, with no Mojo warnings or errors. The FastAPI reference is the real FastAPI 0.166.0 TestClient (`/root/fa-venv`, separate from mojo-venv). Test `python tools/py2mojo/test_py2mojo.py` (no Mojo needed: re-conversion equals `samples/*.mojo`, unsupported input is refused): 6 passed.
- Unverified: running the generated Mojo with RMojo itself (`rmojo run`); RMojo reads only part of Mojo syntax (`Dict`, `raises`, `^` ...).

## 2026-12-10 追記: py2mojo に例外とリストの print / py2mojo: exceptions and printing lists
**日本語**: `tools/py2mojo/py2mojo.py` に追加: `raise ValueError/RuntimeError/KeyError/Exception("…")` → `raise Error(…)`、`try` + 1つの `except:` / `except Exception [as e]:`(入れ子・再送出も可)、`list[int]`・`list[str]` の print(Python の repr と同じ `[1, 2]`・`['a', "it's"]`)。Mojo の例外は型が1つ(`Error`)なので、`except ValueError:` のような型別の受け、`finally`・`else`、複数の except は**拒否**(TODO)。`as e` の `e` は Python と同じく文字列ではなく、print・`str(e)`・f-string でだけ使える(`"x" + e` は拒否。見本を書く途中で Python 側が TypeError になることで気づいた)。**実測**(WSL Ubuntu-24.04、Mojo 1.2.0、`verify.sh`): 新しい見本 `errors` を含む **5本すべて MATCH**(basics・algos・errors・api_items・api_rfastapi、Mojo の警告・エラーなし)。`test_py2mojo.py` 7件成功。VPS(conoha)には RMojo の git クローンが無い(`/root/easy-web-intros/RMojo` は紹介ページの静的ファイルで git 管理外)ため、ff 反映の対象なし。
**English**: `tools/py2mojo/py2mojo.py` now handles `raise ValueError/RuntimeError/KeyError/Exception("…")` → `raise Error(…)`, `try` with one `except:` / `except Exception [as e]:` (nesting and re-raising work), and printing `list[int]` / `list[str]` with Python's repr (`[1, 2]`, `['a', "it's"]`). Mojo has a single error type (`Error`), so typed handlers such as `except ValueError:`, `finally`, `else` and several handlers are **refused** (TODO). As in Python, `e` from `as e` is not a str: it is usable only through print, `str(e)` and f-strings (`"x" + e` is refused; found while writing the sample, where Python itself raised TypeError). **Measured** (WSL Ubuntu-24.04, Mojo 1.2.0, `verify.sh`): **all 5 samples MATCH** (basics, algos, the new errors, api_items, api_rfastapi; no Mojo warnings or errors). `test_py2mojo.py`: 7 passed. The VPS (conoha) has no git clone of RMojo (`/root/easy-web-intros/RMojo` holds static intro pages, not under git), so there was nothing to fast-forward.

## 2026-12-10 追記(2): py2mojo の浮動小数 / py2mojo: floats
**日本語**: `float` を `Float64` に変換するようにした。四則演算・`/`(常に真の除算)・`//`・`%`(床除算・床剰余)、int との混在(int 側を `Float64(...)` に)、`int()`・`float()`(文字列は `atof`)・`round()`(1引数、どちらも偶数丸め、Python に合わせ `Int` を返す)・`abs`/`min`/`max`・f-string・比較に対応。**実測**: Mojo 1.2 の Float64 の print は Python の表記(`0.30000000000000004`・`1e+20`・`1e-05`・`1000000000000000.0`・`-0.0` など)と一致した。**見本を書く途中で見つけた違い**: Python の注釈は値を変えないため `big: float = 1` の `big` は int のまま(`10**25` が `10000000000000000000000000` と出る)。Mojo へ Float64 として訳すと `9.999999999999999e+24` になって一致しない。そこで「float と注釈した所(代入・引数・戻り値)に int を渡す」書き方は**拒否**し、`1.0` と書くよう促す。0 での割り算(Python は ZeroDivisionError、Mojo の Float64 は inf)は未対応で、見本では避けている。未使用のループ変数は Mojo の警告を避けて `_` にする。**実測**(WSL Ubuntu-24.04、Mojo 1.2.0、`verify.sh`): 新しい見本 `floats` を含む **6本すべて MATCH**(Mojo の警告・エラーなし)。`test_py2mojo.py` 7件成功。VPS の `/root/repository/RMojo` を ff で反映。
**English**: `float` now maps to `Float64`: arithmetic, `/` (always true division), `//` and `%` (floor semantics), mixing with int (the int side becomes `Float64(...)`), `int()`, `float()` (`atof` for strings), one-argument `round()` (both round half to even; returns `Int` as Python does), `abs`/`min`/`max`, f-strings and comparisons. **Measured**: Mojo 1.2 prints Float64 exactly like Python (`0.30000000000000004`, `1e+20`, `1e-05`, `1000000000000000.0`, `-0.0` ...). **A difference found while writing the sample**: Python annotations convert nothing, so `big: float = 1` keeps an int (`10**25` prints as `10000000000000000000000000`), while a Float64 translation prints `9.999999999999999e+24`. Passing an int where `float` is annotated (assignment, argument, return) is therefore **refused**, with a hint to write `1.0`. Division by zero (ZeroDivisionError in Python, inf for Mojo Float64) is not handled; the samples avoid it. Unused loop variables become `_` to avoid Mojo warnings. **Measured** (WSL Ubuntu-24.04, Mojo 1.2.0, `verify.sh`): **all 6 samples MATCH**, including the new `floats` (no Mojo warnings or errors). `test_py2mojo.py`: 7 passed. The VPS clone `/root/repository/RMojo` was fast-forwarded.

## 2026-12-10 追記(3): 内包表記と、生成 Mojo を RMojo 自身で実行 / Comprehensions, and running the generated Mojo on RMojo itself
**日本語**:
- py2mojo: リスト・辞書の内包表記(`if` 条件・複数の `for` も可)を、代入の右辺全体に限り、空のコレクションとループに展開する。内包表記のループ変数が既存の名前と重なる場合は拒否(Python は外へ漏らさないため)。`d.items()` のループは `for k in d.keys(): var v = d[k]` に変えた(Mojo と RMojo の両方で動く形)。
- RMojo 本体: py2mojo の生成コードを `rmojo run` で動かせるようにした。`src/mojo_syntax.rs` に `List[T]([...])`、`t[byte=a:b]`、移動記号 `x^`、文字列中の `\"` の扱いを追加。`src/lib.rs` に組み込みの `round`(偶数丸め)、`atol`/`atof`、文字列の `byte_length()`、リスト・辞書の `copy()` を追加。
- **実測**: 実 Mojo(WSL Ubuntu-24.04、Mojo 1.2.0、`verify.sh`)で新しい見本 `comps` を含む **7本すべて MATCH**。**同じ7本を RMojo(Windows、`python tools/py2mojo/verify_rmojo.py target/release/rmojo.exe`)でも MATCH**(API の2本は本物の FastAPI の出力 `samples/api_*.expected` と比較)。既存の回帰: `tests/run.py` 差分0、`cargo test` 成功(12件+4件)、`test_py2mojo.py` 7件成功。
- 注意: RMojo の `len(str)` は文字数、Mojo の `byte_length()` はバイト数で、非 ASCII 文字列では値が違う(見本は ASCII のみ)。
**English**:
- py2mojo: list and dict comprehensions (with `if` filters and several `for` clauses) are expanded into an empty collection plus loops, only as the whole right-hand side of an assignment; a loop name that already exists is refused (Python does not leak it). `d.items()` loops now become `for k in d.keys(): var v = d[k]`, which runs on both Mojo and RMojo.
- RMojo itself: the generated code now runs with `rmojo run`. `src/mojo_syntax.rs` learned `List[T]([...])`, `t[byte=a:b]`, the transfer sigil `x^` and `\"` inside strings; `src/lib.rs` gained the builtins `round` (ties to even), `atol`/`atof`, string `byte_length()` and list/dict `copy()`.
- **Measured**: on real Mojo (WSL Ubuntu-24.04, Mojo 1.2.0, `verify.sh`) **all 7 samples MATCH**, including the new `comps`. **The same 7 also MATCH on RMojo** (Windows, `python tools/py2mojo/verify_rmojo.py target/release/rmojo.exe`; the two API samples are compared with the real FastAPI output saved as `samples/api_*.expected`). Regressions: `tests/run.py` 0 differences, `cargo test` passed (12 + 4), `test_py2mojo.py` 7 passed.
- Note: RMojo's `len(str)` counts characters while Mojo's `byte_length()` counts bytes; they differ for non-ASCII strings (the samples are ASCII only).

## 2026-12-10 追記(4): 0 除算と ASCII 以外の文字列 / Division by zero and non-ASCII strings
**日本語**:
- py2mojo: `/`・`//`・`%`(と `/=`・`//=`・`%=`)で、割る数が 0 でない定数でないときは補助関数 `_nz`/`_nzf` を通し、0 なら Python と同じ文の `ZeroDivisionError` 相当(`raise Error(…)`)を出す(Mojo のままだと int は異常終了、Float64 は inf)。**文言は Python の版で違う**ことを実測: 3.12 は `integer division or modulo by zero`・`integer modulo by zero`・`float division by zero`・`float floor division by zero`・`float modulo`、3.14 はすべて `division by zero`。そこで変換器は**変換に使った Python で実際に 0 除算して文言を取る**。保存している `samples/*.mojo` は WSL の Python 3.12(`verify.sh` の基準と同じ)で作る。`test_py2mojo.py` のゴールデン比較は 3.12 の文言の Python でだけ行い、他の版では飛ばす(`verify_rmojo.py` は手元の Python で変換し直して比べる)。
- py2mojo: 文字列の `len()` と添字(負の添字も)を、Python と同じ**文字(コードポイント)単位**にした(`_ulen`・`_uat`、範囲外は `string index out of range`)。Mojo の `upper()` は `é`→`É` を含め Python と同じ結果だった。
- RMojo 本体: `s[byte=a:b]` を文字単位の切り出しではなく、新しい文字列メソッド `byte_slice(a, b)`・`byte_at(i)`(UTF-8 のバイト位置)に読み替えるようにした。`as_bytes()` も追加。
- **実測**: 新しい見本 `unicode_div`(`héllo`・`日本語`・`naïve café`、int/float の 0 除算と `//=`)を含む **8本すべて、実 Mojo(WSL Ubuntu-24.04、Mojo 1.2.0、Python 3.12 基準)と RMojo(Windows、Python 3.14 基準)の両方で MATCH**。回帰: `tests/run.py` 差分0、`cargo test` 成功、`test_py2mojo.py` 7件成功(Windows の 3.14 ではゴールデン1件を飛ばす)。
- 未対応: クラス→struct、POST の JSON 本文、本物の rfastapi を基準にした比較(WSL に rfastapi 未導入)。
**English**:
- py2mojo: for `/`, `//`, `%` (and `/=`, `//=`, `%=`) whose divisor is not a non-zero literal, the divisor goes through `_nz`/`_nzf`, which raise `Error` with Python's ZeroDivisionError text (plain Mojo would crash for Int and give inf for Float64). **Measured: the text depends on the Python version**: 3.12 says `integer division or modulo by zero`, `integer modulo by zero`, `float division by zero`, `float floor division by zero`, `float modulo`; 3.14 says `division by zero` for all. The converter therefore **divides by zero in the Python that runs it** to get the text. The committed `samples/*.mojo` are generated with WSL's Python 3.12 (the same reference as `verify.sh`); the golden comparison in `test_py2mojo.py` runs only under a Python with the 3.12 texts and is skipped otherwise (`verify_rmojo.py` re-converts with the local Python).
- py2mojo: string `len()` and indexing (negative indexes too) now count **code points** as Python does (`_ulen`, `_uat`; out of range gives `string index out of range`). Mojo's `upper()` matched Python, including `é`→`É`.
- RMojo itself: `s[byte=a:b]` is now read as the new string methods `byte_slice(a, b)` / `byte_at(i)` (UTF-8 byte offsets) instead of a character slice; `as_bytes()` was added.
- **Measured**: **all 8 samples MATCH on both real Mojo (WSL Ubuntu-24.04, Mojo 1.2.0, Python 3.12 reference) and RMojo (Windows, Python 3.14 reference)**, including the new `unicode_div` (`héllo`, `日本語`, `naïve café`, int/float division by zero and `//=`). Regressions: `tests/run.py` 0 differences, `cargo test` passed, `test_py2mojo.py` 7 passed (one golden test skipped under Windows Python 3.14).
- Not done: classes to structs, POST JSON bodies, comparison against the real rfastapi (not installed in WSL).

## 2026-12-10 追記(5): FastAPI/RFastAPI の POST 本文(JSON) / POST JSON bodies for FastAPI/RFastAPI routes
**日本語**:
- `fastapi2mojo.py`: pydantic の `BaseModel`(int/str/bool の欄、定数の既定値可)1つで受ける JSON 本文に対応。各欄は Mojo の引数 `<引数名>__<欄名>` になり、処理本体の `item.name` もそれに読み替える。経路側では本文の JSON を自前の小さな解析(`_jfield`: 最上位のオブジェクトだけ、入れ子・配列は読み飛ばし、同じキーは後勝ち)で読み、必須欄の欠落・型違い・壊れた JSON・オブジェクト以外は 422。int は JSON の整数と引用符つきの整数(pydantic の lax モードと同じ)を受け、str は JSON 文字列だけ、bool は true/false だけ。知らないキーは無視。`REQUESTS` の3つ目に本文を書く。
- 非 ASCII を含む JSON の書き出し(`_js`)と文字列の取り出し(`_junq`)をバイト列で走査する形に直した(1バイトずつ切ると Mojo が「コードポイントの境界でない」で停止したため)。
- **実測**: 新しい見本 `api_body`(16要求: 既定値、余分なキーと入れ子、`"45"` の int、400、欠落・型違い・壊れた JSON・配列で 422、`\"` と `\\` を含む文字列、`café 日本`、405、経路引数とクエリと本文の併用、`{}`)が、本物の FastAPI 0.166.0 の TestClient の出力と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全見本9本が両方で MATCH。`test_py2mojo.py` 8件成功(WSL の 3.12 は全件、Windows の 3.14 はゴールデン1件を飛ばす)。RMojo 本体は変更なし。
- 未対応: float の欄・入れ子のモデル・複数の本文モデル、本文の文字列内の `\uXXXX`、クラス→struct、本物の rfastapi を基準にした比較。
**English**:
- `fastapi2mojo.py`: JSON request bodies bound to one pydantic `BaseModel` (int/str/bool fields, literal defaults allowed). Each field becomes a Mojo argument `<param>__<field>`, and `item.name` in the handler body is read as that argument. The router reads the body with a small built-in JSON scan (`_jfield`: top-level object only, nested values and arrays are skipped, the last duplicate key wins) and returns 422 for a missing required field, a wrong type, malformed JSON or a non-object. int accepts a JSON integer or a quoted integer (as pydantic's lax mode does), str only a JSON string, bool only true/false; unknown keys are ignored. The body is the third item of a `REQUESTS` entry.
- JSON writing (`_js`) and string extraction (`_junq`) now scan bytes and cut only at ASCII escapes (slicing one byte at a time made Mojo stop with "not a codepoint boundary" on non-ASCII text).
- **Measured**: the new sample `api_body` (16 requests: defaults, extra keys with nesting, `"45"` for an int, 400, 422 for missing/wrong-type/malformed/array bodies, strings with `\"` and `\\`, `café 日本`, 405, path+query+body together, `{}`) **matches the real FastAPI 0.166.0 TestClient on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 9 samples MATCH on both. `test_py2mojo.py`: 8 passed (all under WSL Python 3.12; one golden test skipped under Windows Python 3.14). RMojo itself is unchanged.
- Not done: float fields, nested models, several body models, `\uXXXX` inside body strings, classes to structs, comparison against the real rfastapi.

## 2026-12-10 追記(6): クラス → struct / Classes to structs
**日本語**:
- py2mojo: 基底クラス・デコレーターのない素のクラスを Mojo の `struct` に変換する。欄は `__init__` の最上位の `self.x = …`(注釈つき `self.xs: list[int] = []` も可)から型を決めて `var x: T` にし、`__init__` は `def __init__(out self, …) raises:`、`self` を書き換えるメソッド(欄への代入・`+=`・添字代入・`self.xs.append`、またはそれを呼ぶメソッド)は `mut self`、それ以外は `self`。欄の読み書き・メソッド呼び出し・コンストラクター呼び出しに対応。
- **設計上の制限(意味を守るため拒否)**: Python のオブジェクトは参照、Mojo の struct は値なので、インスタンスは1つのローカル変数の中だけで使う。別名(`q = p`)、比較(`==` は同一性か値か)、print、リスト・辞書への格納、関数の引数や戻り値にすること、リスト・辞書の欄の別名(`ys = obj.xs`)は**拒否**。継承・`__str__` などの特殊メソッドも拒否。
- **実測**: 新しい見本 `classes`(Counter: 欄・リストの欄・`mut` の連鎖、Account: float の欄・辞書の欄・例外・0 除算)が**実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で Python と一致**(RMojo 本体は変更なし)。全見本10本が両方で MATCH。`test_py2mojo.py` 9件成功(拒否の試験を追加。Windows の 3.14 ではゴールデン1件を飛ばす)。
- 未対応: インスタンスを引数・戻り値・コレクションで扱う形(参照の扱いの設計が要る)、継承、特殊メソッド、本物の rfastapi を基準にした比較。
**English**:
- py2mojo: plain classes (no bases, no decorators) become Mojo `struct`s. Field types come from the top-level `self.x = …` statements of `__init__` (annotated `self.xs: list[int] = []` works too) and become `var x: T`; `__init__` becomes `def __init__(out self, …) raises:`; methods that change `self` (field assignment, `+=`, index assignment, `self.xs.append`, or calling such a method) take `mut self`, the others `self`. Field reads/writes, method calls and constructor calls are supported.
- **Design limits (refused to keep the meaning)**: Python objects are references and Mojo structs are values, so an instance may only live in one local variable. Aliasing (`q = p`), comparing (`==`: identity or value?), printing, storing an instance in a list/dict, passing or returning it, and aliasing a list/dict field (`ys = obj.xs`) are **refused**, as are inheritance and special methods such as `__str__`.
- **Measured**: the new sample `classes` (Counter: fields, a list field, chained `mut`; Account: a float field, a dict field, exceptions, division by zero) **matches Python on both real Mojo (WSL, Mojo 1.2.0) and RMojo** (RMojo itself unchanged). All 10 samples MATCH on both. `test_py2mojo.py`: 9 passed (refusal tests added; one golden test skipped under Windows Python 3.14).
- Not done: instances as arguments, return values or collection items (needs a design for references), inheritance, special methods, comparison against the real rfastapi.

## 2026-12-10 追記(7): Web・GitHub 調査 / Web and GitHub research
**日本語**:
- 出典と取り入れた点:
  - Mojo v0.26.2 の変更記録 https://mojolang.org/releases/v0.26.2/ : `def` は暗黙に例外を投げなくなり、投げるなら `raises` が要る。→ py2mojo は例外の可能性がある関数・`main` に `raises` を明示する現行の方式を維持(正しいことを確認)。
  - Mojo v1.0.0b2 https://mojolang.org/releases/v1.0.0b2/ : 旧 `fn` はコンパイルエラー。→ 生成コードに `fn` を使わない方針を維持。
  - Mojo 1.2(パターンマッチ・`if case`/`while case`・リストの分解。二次情報: https://linuxiac.com/?p=221755 、公式 https://docs.modular.com/mojo/changelog ): 生成コードでは使わない(RMojo の構文読み替えが未対応で、両方で動く形を優先)。今後タプル展開の変換に使えるか要検討。
  - 先行事例 msaelices/py2mojo https://github.com/msaelices/py2mojo (MIT、最終更新 2024-05): ast で一部だけ置き換え「残りは Mojo が Python の上位集合なので有効」とする方式。→ 現在の Mojo は上位集合ではない(上記の `raises`・`fn` 廃止)ため、**本ツールは対応外を拒否して TODO にする方式を維持**。コードは参照のみで写していない。
  - py2many https://github.com/py2many/py2many (多言語向け ast 変換、Mojo 出力あり): 型推論の層を持つ設計。→ 本ツールは型注釈必須で推論しない(誤変換を避けるため)ことを再確認。コードは写していない。
- 既知の落とし穴(本ツールで実測して対処済み): 参照と値の違い(別名・クラス)、注釈が値を変えない、0 除算の文言の版差、文字列のバイト/文字数。
**English**:
- Sources and what was taken:
  - Mojo v0.26.2 notes https://mojolang.org/releases/v0.26.2/ : `def` no longer raises implicitly; raising needs `raises`. → py2mojo keeps writing `raises` explicitly (confirmed correct).
  - Mojo v1.0.0b2 https://mojolang.org/releases/v1.0.0b2/ : the legacy `fn` is a compile error. → generated code never uses `fn`.
  - Mojo 1.2 (pattern matching, `if case`/`while case`, list destructuring; secondary source https://linuxiac.com/?p=221755 , official https://docs.modular.com/mojo/changelog ): not used in generated code (RMojo's syntax mapping lacks it; output must run on both). May help tuple unpacking later.
  - Prior art msaelices/py2mojo https://github.com/msaelices/py2mojo (MIT, last push 2024-05): replaces parts via ast and assumes "the rest is valid because Mojo is a Python superset". → current Mojo is not a superset (`raises`, no `fn`), so **this tool keeps refusing anything unsupported as TODO**. Code was only read, not copied.
  - py2many https://github.com/py2many/py2many (multi-language ast transpiler with a Mojo backend): has a type-inference layer. → this tool requires annotations and infers nothing, to avoid mis-conversion. No code copied.
- Known pitfalls (measured and handled here): references vs values (aliasing, classes), annotations convert nothing, version-dependent ZeroDivisionError texts, byte vs code-point string length.

## 2026-12-10 追記(8): 本物の RFastAPI を基準にした比較 / Comparison against the real RFastAPI
**日本語**:
- **わかったこと**: 本物の rfastapi(`F:\RFastAPI`、0.2.6)には `FastAPI` クラスが無い。使い方は「素の FastAPI アプリを作り、最後に `rfastapi.accelerate(app)`」で、ルート探索の候補の絞り込みだけを置き換え、応答は FastAPI のまま(RFastAPI 側の等価性試験で保証、8ルート未満では何もしない)。これまでの見本 `api_rfastapi` の `from rfastapi import FastAPI` は実在しない書き方だった。
- 対応: 見本 `api_rfastapi` を本物の書き方(`import rfastapi`・`from fastapi import …`・最後に `rfastapi.accelerate(app)`、8ルート・17要求)に直した。`fastapi2mojo.py` は `import rfastapi` と `rfastapi.accelerate(app)` の文を受け付ける(経路の結果を変えないため読み飛ばす)。旧い書き方も読める。
- 基準の実行: `F:\RFastAPI` の `python/`・`c/`・`setup_cext.py` だけを WSL の `/root/rfa` に写して C 拡張 `rfastapi_cext` をビルドし(元フォルダーは変更なし。WSL の `/tmp` は再起動で消えるため `/root` に置く)、`verify.sh` が `PYTHONPATH=/root/rfa/python`(`RFASTAPI_PY` で変更可)で TestClient を動かす。`ref_fastapi.py` は使われた実装(`backend: cext`)と、実際に加速されたこと(`accelerated: True`)を stderr に出す。
- **実測**: 本物の rfastapi(cext で加速済み)の出力と、変換後の Mojo の出力が**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全10見本が両方で MATCH、`test_py2mojo.py` は WSL 3.12 で全件・Windows 3.14 で9件成功(ゴールデン1件を飛ばす)。
- 調査: lightbug_http(Mojo の HTTP ライブラリ)はミラーの記載では 2026-05-12 にアーカイブ(公式では未確認)、経路処理は対象外で別プロジェクト lightbug_api(FastAPI 風、現況不明)に分かれていた。出典 https://github.com/Lightbug-HQ/lightbug_http 、https://gh.r-mj.com/Lightbug-HQ/lightbug_api 。→ 採否: 外部の Mojo HTTP ライブラリには依存せず、経路処理だけを Mojo の関数にする今の設計を維持(新しい REST を作らない方針とも合う)。
**English**:
- **Finding**: the real rfastapi (`F:\RFastAPI`, 0.2.6) has no `FastAPI` class. It is used as "build a plain FastAPI app, then call `rfastapi.accelerate(app)`", which only replaces the narrowing of route candidates while responses stay FastAPI's (guaranteed by RFastAPI's equivalence tests; it does nothing below 8 routes). The old sample's `from rfastapi import FastAPI` was a shape that does not exist.
- Change: the `api_rfastapi` sample now uses the real shape (`import rfastapi`, `from fastapi import …`, `rfastapi.accelerate(app)` at the end; 8 routes, 17 requests). `fastapi2mojo.py` accepts `import rfastapi` and the `rfastapi.accelerate(app)` statement and skips them (routing results do not change). The old shape is still read.
- Reference run: only `python/`, `c/` and `setup_cext.py` of `F:\RFastAPI` are copied to WSL `/root/rfa` and the C extension `rfastapi_cext` is built there (the source folder is untouched; WSL `/tmp` is wiped on restart, hence `/root`). `verify.sh` runs TestClient with `PYTHONPATH=/root/rfa/python` (override with `RFASTAPI_PY`). `ref_fastapi.py` prints the backend in use (`backend: cext`) and that the app really was accelerated (`accelerated: True`) to stderr.
- **Measured**: the output of the real rfastapi (accelerated through cext) **matches the converted Mojo on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 10 samples MATCH on both; `test_py2mojo.py` passes fully under WSL 3.12 and 9 under Windows 3.14 (one golden test skipped).
- Research: according to a mirror, lightbug_http (a Mojo HTTP library) was archived on 2026-05-12 (not confirmed officially); routing was out of its scope and lived in a separate FastAPI-style project, lightbug_api (current status unknown). Sources: https://github.com/Lightbug-HQ/lightbug_http , https://gh.r-mj.com/Lightbug-HQ/lightbug_api . → Decision: depend on no external Mojo HTTP library and keep turning only the routing into Mojo functions (also in line with building no new REST).

## 2026-12-10 追記(9): 本文モデルの float 欄 / float fields in body models
**日本語**:
- `fastapi2mojo.py`: `BaseModel` の欄に `float` を追加(既定値は float の定数だけ。`x: float = 1` は pydantic が既定値を検証せず int のまま残るため**拒否**)。JSON の数値(整数も可、`3` は `3.0` になる)と、引用符つきの数値(pydantic の lax モード)を受ける。数値の形は JSON の文法(`-?数字(.数字)?([eE][+-]?数字)?`、補助関数 `_is_num`)に限り、`1.`・`"abc"`・配列・`null`・欠落は 422。戻り値の float は FastAPI の JSON と同じ表記(`0.15000000000000002`・`1e+20`・`2.5e-05`・`-0.0`)。
- **実測**: 新しい見本 `api_float`(14要求: 整数→float、`1e20`・`2.5E-5`、`"7.25"`、`-0.0`、400、422 の各種)が本物の FastAPI 0.166.0 の出力と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全11見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件、Windows 3.14 で8件成功(ゴールデン1件を飛ばす)。
- 未対応: 引用符つきの数値のうち JSON 文法から外れる形(前後の空白・`"inf"`・`"1_0"` など。pydantic は一部受ける)、`inf`/`nan` の応答、入れ子のモデル・リストの欄、本文の `\uXXXX`。
**English**:
- `fastapi2mojo.py`: `BaseModel` fields may now be `float` (defaults only as float literals; `x: float = 1` is **refused** because pydantic does not validate defaults and the value would stay an int). A JSON number (integers too: `3` becomes `3.0`) or a quoted number (pydantic lax mode) is accepted; the number must follow the JSON grammar (`-?digits(.digits)?([eE][+-]?digits)?`, helper `_is_num`), and `1.`, `"abc"`, arrays, `null` and a missing field give 422. Returned floats use FastAPI's JSON spelling (`0.15000000000000002`, `1e+20`, `2.5e-05`, `-0.0`).
- **Measured**: the new sample `api_float` (14 requests: int to float, `1e20`, `2.5E-5`, `"7.25"`, `-0.0`, 400 and several 422s) **matches the real FastAPI 0.166.0 output on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 11 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12, 8 under Windows 3.14 (one golden test skipped).
- Not done: quoted numbers outside the JSON grammar (surrounding spaces, `"inf"`, `"1_0"` ...; pydantic accepts some), `inf`/`nan` in responses, nested models and list fields, `\uXXXX` in bodies.

## 2026-12-11 追記(10): 本文の JSON エスケープ(`\uXXXX` など) / JSON escapes in bodies (`\uXXXX` and others)
**日本語**:
- `fastapi2mojo.py`: 本文の文字列で JSON の全エスケープ(`\" \\ \/ \b \f \n \r \t \uXXXX`)を読むようにした。`\uXXXX` はサロゲートの対(`😀` → 😀)を1文字にまとめる。不正なエスケープ(`\x41`・`\u12G4`・桁不足)と文字列中の生の制御文字(タブなど)は Python の `json`(strict)と同じく壊れた JSON として 422。対になっていないサロゲートは Mojo 側で例外にする(FastAPI 側も応答を UTF-8 にできず失敗するため、見本では使わない)。
- 応答の JSON の書き出し(`_js`)も Python の `json.dumps` に合わせた: `\b`・`\f`、その他の制御文字は `\u00XX`(小文字の16進)。DEL(0x7f)はそのまま。
- 生成コード: クエリ引数を使う経路が無いとき、使わない変数 `qs` を出さない(Mojo の警告を避けるため。見本を書く途中で `verify.sh` が警告で DIFF にして気づいた)。
- RMojo 本体: 組み込みの `chr`(コードポイント → 1文字)を追加(`src/lib.rs`)。
- **実測**: 新しい見本 `api_escapes`(12要求: `café`、`日本語`、サロゲート対の絵文字、`\/`、`\b \f \u0000 \u001b`、DEL、不正なエスケープ3種、生のタブ)が本物の FastAPI 0.166.0 と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全12見本が両方で MATCH。回帰: `tests/run.py` 差分0、`cargo test` 成功(12件+4件)、`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(ゴールデン1件を飛ばす)。
- 未対応: 入れ子のモデル・リストの欄、インスタンスを引数・戻り値で扱う形。
**English**:
- `fastapi2mojo.py`: body strings now read every JSON escape (`\" \\ \/ \b \f \n \r \t \uXXXX`); `\uXXXX` joins surrogate pairs into one character (`😀` → 😀). Invalid escapes (`\x41`, `\u12G4`, too few digits) and raw control characters inside a string (such as a tab) are malformed JSON and give 422, as Python's strict `json` does. A lone surrogate raises on the Mojo side (FastAPI cannot encode the response as UTF-8 either, so the sample avoids it).
- JSON writing (`_js`) now follows Python's `json.dumps`: `\b`, `\f`, and `\u00XX` (lowercase hex) for other control characters; DEL (0x7f) is left as is.
- Generated code: the unused variable `qs` is no longer emitted when no route has query parameters (it caused a Mojo warning, which `verify.sh` reported as a DIFF while the sample was being written).
- RMojo itself: added the builtin `chr` (code point → one-character string) in `src/lib.rs`.
- **Measured**: the new sample `api_escapes` (12 requests: `café`, `日本語`, an emoji from a surrogate pair, `\/`, `\b \f \u0000 \u001b`, DEL, three invalid escapes, a raw tab) **matches the real FastAPI 0.166.0 on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 12 samples MATCH on both. Regressions: `tests/run.py` 0 differences, `cargo test` passed (12 + 4), `test_py2mojo.py` all 9 under WSL 3.12 and 8 under Windows 3.14 (one golden test skipped).
- Not done: nested models and list fields, instances as arguments and return values.

## 2026-12-11 追記(11): 入れ子のモデルと pydantic lax モードの数値 / Nested models and pydantic lax-mode numbers
**日本語**:
- `fastapi2mojo.py`: 本文モデルの欄に別の `BaseModel` を書ける(何段でも)。欄は `<引数>__<欄>__<子の欄>` に平らにし、処理本体の `user.home.geo.lat` もそれに読み替える。JSON は段ごとに `_jfield` で取り出し、子のモデルが欠落・`null`・オブジェクト以外・壊れた JSON なら 422。子のモデルを丸ごと使う(`b.g` を返す等)・子のモデルの既定値・`__` を含む欄名は**拒否**。
- **調査と実測で見つけた食い違いを修正**: pydantic の変換表(出典 https://pydantic.dev/docs/validation/latest/concepts/conversion_table/ )を読み、WSL の pydantic で実際に確かめたところ、lax モードの int 欄は `3.0`・`"3.0"`・`1e2`・`" 4 "`・`"1_0"`・`true` を受け、float 欄は `true`・`" 2.5 "`・`"1_0.5"` を受ける(`2.5` の int・`"1__0"` は拒否)。これまでの変換はこれらを 422 にしていたため、補助関数 `_lax_num` で同じ規則にした(前後の空白、数字の間だけの `_`、int は整数値の float、true/false は 1/0)。採否: 変換表の規則のうち、実測で確かめた形だけを採用。
- **実測**: 新しい見本 `api_nested`(3段の入れ子、13要求)と、lax の10要求を足した `api_float` が本物の FastAPI 0.166.0 と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全13見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(ゴールデン1件を飛ばす。入れ子の拒否の試験を追加)。RMojo 本体は変更なし。
- 未対応: 引用符つきの `"inf"`・`"nan"`(pydantic は受ける)、2^53 を超える整数値の float を int 欄へ(境界は未確認のため 422)、リストの欄、インスタンスを引数・戻り値で扱う形。
**English**:
- `fastapi2mojo.py`: a body model field may be another `BaseModel`, at any depth. Fields are flattened into `<param>__<field>__<subfield>`, and `user.home.geo.lat` in the handler is read as that argument. The JSON is taken level by level with `_jfield`; a nested model that is missing, `null`, not an object or malformed gives 422. Using a nested model as a whole (returning `b.g`, ...), defaults for nested models and field names containing `__` are **refused**.
- **A mismatch found by research and measurement, now fixed**: reading pydantic's conversion table (source https://pydantic.dev/docs/validation/latest/concepts/conversion_table/ ) and checking pydantic in WSL showed that, in lax mode, an int field accepts `3.0`, `"3.0"`, `1e2`, `" 4 "`, `"1_0"` and `true`, and a float field accepts `true`, `" 2.5 "` and `"1_0.5"` (`2.5` for an int and `"1__0"` are rejected). The converter used to answer 422 for these; the helper `_lax_num` now follows the same rules (surrounding spaces, `_` only between digits, whole-valued floats for int, true/false as 1/0). Decision: only the forms of the table that were measured are adopted.
- **Measured**: the new sample `api_nested` (three levels of nesting, 13 requests) and `api_float` with 10 more lax requests **match the real FastAPI 0.166.0 on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 13 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12 and 8 under Windows 3.14 (one golden test skipped; refusal tests for nesting added). RMojo itself is unchanged.
- Not done: quoted `"inf"`/`"nan"` (pydantic accepts them), whole-valued floats above 2^53 for an int field (the exact limit is unverified, so 422), list fields, instances as arguments and return values.

## 2026-12-11 追記(12): インスタンスを関数の引数・戻り値に / Instances as function arguments and return values
**日本語**:
- 調査(出典 https://mojolang.org/docs/manual/values/ownership/ 、https://docs.modular.com/mojo/manual/values/ownership ): Mojo の引数は既定で読み取り専用の参照、`mut` は呼び出し元の値そのものへの書き込み可能な参照(変更が呼び出し元に見える)、`var` は所有権の受け取り。同じ値を `mut` と読み取りに同時に渡すのは排他性の規則で拒否される。→ 採否: Python の「参照渡し」は、**callee が変える引数を `mut`、変えない引数を既定(読み取り参照)**にすれば意味が一致すると判断して採用。`var`(コピー/移動)は Python の意味と違うので使わない。
- py2mojo: クラスを型注釈に使えるようにした(`def f(s: Stack)`、`-> Stack`)。callee が欄への代入・欄の `.append`・`mut` メソッド・別の関数の `mut` 引数への受け渡しで引数を変えるなら `mut s: Stack`(関数をまたいで不動点で判定)。新しいインスタンスやローカル変数を返すのは可(`return st^` / `return Point(...)`)。
- **拒否(意味が変わる/Mojo が受け付けない)**: 引数をそのまま返す(呼び出し元の物の別名になる)、引数への再代入、同じ物を1回の呼び出しで2つの引数に渡す、一時オブジェクトを `mut` 引数へ渡す、メソッドの引数にインスタンスを取る、別名・比較・print・コレクションへの格納(従来どおり)。
- **実測**: 新しい見本 `objects`(Stack/Point、`mut` の連鎖、読み取り専用の借用、関数で作って返す、再代入、例外)が **実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で Python と一致**(RMojo 本体は変更なし)。全14見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(ゴールデン1件を飛ばす。生成形と拒否の試験を追加)。
- 未対応: メソッドの引数のインスタンス、インスタンスを欄・リスト・辞書に持つこと、継承・特殊メソッド。
**English**:
- Research (sources https://mojolang.org/docs/manual/values/ownership/ , https://docs.modular.com/mojo/manual/values/ownership ): Mojo arguments default to an immutable reference; `mut` is a writable reference to the caller's own value (changes are visible to the caller); `var` takes ownership. Passing one value both as `mut` and read-only is rejected by the exclusivity rule. → Decision: Python's pass-by-reference keeps its meaning when **arguments the callee changes become `mut` and the others stay default (read-only references)**; `var` (copy/move) differs from Python and is not used.
- py2mojo: classes may now be used in annotations (`def f(s: Stack)`, `-> Stack`). If the callee changes the argument (field assignment, `.append` on a field, a `mut` method, or passing it on to another function's `mut` parameter, resolved as a fixpoint across functions), it becomes `mut s: Stack`. Returning a new instance or a local variable is allowed (`return st^` / `return Point(...)`).
- **Refused (meaning would change, or Mojo rejects it)**: returning a parameter (it would alias the caller's object), rebinding a parameter, passing one object to two arguments of one call, passing a temporary to a `mut` parameter, instances as method arguments, and, as before, aliasing, comparing, printing and storing instances in collections.
- **Measured**: the new sample `objects` (Stack/Point, chained `mut`, read-only borrows, build-and-return, rebinding a variable to a new result, exceptions) **matches Python on both real Mojo (WSL, Mojo 1.2.0) and RMojo** (RMojo itself unchanged). All 14 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12 and 8 under Windows 3.14 (one golden test skipped; tests for the generated shape and the refusals added).
- Not done: instances as method arguments, instances held in fields, lists or dicts, inheritance and special methods.

## 2026-12-11 追記(13): 本文モデルのリストの欄 / List fields in body models
**日本語**:
- `fastapi2mojo.py`: 本文モデルの欄に `list[int]`・`list[str]` を使える。JSON の配列だけを受け(`null`・数値・文字列・オブジェクト・末尾のカンマ・欠落は 422)、各要素は単独の欄と同じ規則(int は lax モードの `1.0`・`"2"`・`" 3 "`・`true`・`"1_0"` を受け `1.5` は拒否、str は JSON 文字列だけで `\uXXXX` も読む)。新しい補助関数 `_jitems` が配列の要素を取り出す。処理本体ではループ・`len`・JSON での返却に使え、`ys = b.nums` のような別名は拒否(Python は共有、Mojo はコピーになるため)。リストの欄の既定値、`list[float]` は未対応(拒否)。
- **実測**: 新しい見本 `api_lists`(14要求)が本物の FastAPI 0.166.0 と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全15見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(ゴールデン1件を飛ばす)。RMojo 本体は変更なし。
- 未対応: `list[float]`・リストの欄の既定値・リストの欄の書き換え、引用符つきの `"inf"`/`"nan"`、インスタンスを欄・リストに持つ形。
**English**:
- `fastapi2mojo.py`: body model fields may be `list[int]` or `list[str]`. Only a JSON array is accepted (`null`, a number, a string, an object, a trailing comma or a missing field give 422), and every item follows the rules of a single field (int takes the lax-mode `1.0`, `"2"`, `" 3 "`, `true` and `"1_0"` and rejects `1.5`; str takes only JSON strings, `\uXXXX` included). The new helper `_jitems` splits the array. Handlers may loop over the field, take `len` and return it as JSON; aliasing such as `ys = b.nums` is refused (Python shares the list, Mojo would copy it). Defaults for list fields and `list[float]` are not supported (refused).
- **Measured**: the new sample `api_lists` (14 requests) **matches the real FastAPI 0.166.0 on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 15 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12 and 8 under Windows 3.14 (one golden test skipped). RMojo itself is unchanged.
- Not done: `list[float]`, defaults for list fields and changing a list field, quoted `"inf"`/`"nan"`, instances held in fields or lists.

## 2026-12-11 追記(14): `list[float]` の欄と返却 / `list[float]` fields and responses
**日本語**:
- `fastapi2mojo.py`: 本文モデルに `list[float]` の欄を追加(要素は float の欄と同じ lax 規則: 整数・`"3.25"`・`" 4 "`・`true`・`"1_0.5"` を受け、`"x"`・`null` は 422)。戻り値の辞書で `list[float]`(欄そのもの、処理本体で作ったリスト)を返せる(補助関数 `_jlf`、Float64 の表記は Python の repr = `json.dumps` と同じ)。
- **実測**: 新しい見本 `api_weights`(7要求: `[1.5, 2, 0.1, 0.2]` の合計 `3.8000000000000003`、`1e20`・`-0.0`・`2.5E-5`、lax の各形、422)が本物の FastAPI 0.166.0 と**実 Mojo(WSL Mojo 1.2.0)・RMojo の両方で一致**。全16見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功。RMojo 本体は変更なし。
- 調べて見送ったもの: 引用符つきの `"inf"`/`"nan"` は pydantic が受けるが、FastAPI の応答で返すと JSON にできず失敗する(標準の JSON に無限大が無いため)。受けて返さない場合だけ意味が保てるので、範囲が狭く今回は対応しない(422 のまま)。
- 未対応: `list[bool]`、リストの欄の既定値・書き換え、`"inf"`/`"nan"`、インスタンスを欄・リストに持つ形。
**English**:
- `fastapi2mojo.py`: body models may now have `list[float]` fields (items follow the lax rules of float fields: integers, `"3.25"`, `" 4 "`, `true` and `"1_0.5"` are accepted; `"x"` and `null` give 422). A returned dict may contain a `list[float]` (the field itself or a list built in the handler), written by the helper `_jlf`; Float64 prints like Python's repr, which is what `json.dumps` writes.
- **Measured**: the new sample `api_weights` (7 requests: the sum of `[1.5, 2, 0.1, 0.2]` is `3.8000000000000003`, `1e20`, `-0.0`, `2.5E-5`, the lax forms, 422s) **matches the real FastAPI 0.166.0 on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. All 16 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12, 8 under Windows 3.14. RMojo itself is unchanged.
- Looked at and deferred: pydantic accepts quoted `"inf"`/`"nan"`, but FastAPI fails when such a value is returned (standard JSON has no infinity). The meaning would only hold when the value is accepted and never returned, which is narrow, so it stays 422 for now.
- Not done: `list[bool]`, defaults for list fields and changing them, `"inf"`/`"nan"`, instances held in fields or lists.

## 2026-12-11 追記(15): インスタンスを欄に持つクラス(合成) / Classes holding instances in fields (composition)
**日本語**:
- py2mojo: クラスの欄に別のクラスのインスタンスを持てる(`self.engine = Engine(power)`)。条件は **`__init__` でその場で新しく作ること**(その欄だけが参照するので、Mojo の struct の値の欄と Python の参照で意味が同じ)。欄は `var engine: Engine` になり、`self.engine.start()`・`car.engine.power += 10`・`c.tank.fill(..)` のような連鎖が使える。`self.engine` の `mut` メソッドを呼ぶ・`self.tank.level` に代入する・`self.tank.log.append` するメソッドは `mut self` に、そうした変更をする関数の引数は `mut` になる(欄をたどって判定)。
- **拒否**: 欄に引数や既存の変数を入れる(`self.p = p`: 呼び出し元と共有になる)、自分と同じクラスの欄(無限の大きさ)、欄の取り出し(`e = car.engine`: Python は共有、Mojo はコピー)。
- **実測**: 新しい見本 `composed`(Car が Engine と Tank を持つ。欄の連鎖、`mut` の伝播、関数の `mut` 引数経由の変更、例外)が**実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で Python と一致**(RMojo 本体は変更なし)。全17見本が両方で MATCH。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(生成形と拒否の試験を追加)。
- 未対応: インスタンスのリスト・辞書、欄に既存のインスタンスを入れること、継承・特殊メソッド。
**English**:
- py2mojo: a class field may hold an instance of another class (`self.engine = Engine(power)`), provided it is **created right there in `__init__`**: only that field refers to it, so a Mojo struct value field means the same as the Python reference. The field becomes `var engine: Engine`, and chains such as `self.engine.start()`, `car.engine.power += 10` and `c.tank.fill(..)` work. A method that calls a `mut` method of `self.engine`, assigns `self.tank.level` or does `self.tank.log.append` takes `mut self`, and a function argument changed that way becomes `mut` (resolved through the fields).
- **Refused**: putting a parameter or an existing variable into a field (`self.p = p`: it would be shared with the caller), a field of the class's own type (infinite size), and taking a field out (`e = car.engine`: Python shares it, Mojo would copy it).
- **Measured**: the new sample `composed` (a Car holding an Engine and a Tank: field chains, `mut` propagation, changes through a function's `mut` parameter, exceptions) **matches Python on both real Mojo (WSL, Mojo 1.2.0) and RMojo** (RMojo itself unchanged). All 17 samples MATCH on both. `test_py2mojo.py`: all 9 under WSL 3.12 and 8 under Windows 3.14 (tests for the generated shape and the refusals added).
- Not done: lists/dicts of instances, putting an existing instance into a field, inheritance and special methods.

## 2026-12-11 追記(16): インスタンスのリスト、`KeyError` の文言 / Lists of instances, the `KeyError` message
**日本語**:
- py2mojo: `list[Player]` のようなインスタンスのリストに対応(ローカル変数とクラスの欄)。入れられるのは**その場で作った新しいインスタンスだけ**(`ps.append(Player(..))`)。`ps[i].win(5)`・`ps[i].score -= 3`・`for p in ps:` での読み取り・`len` が使える。要素のクラスは Mojo の `List` の要件に合わせて `struct Player(Copyable, Movable)` になる(生成コードが暗黙にコピーする所は作らない)。`self.players[i].win(..)` を呼ぶメソッドは `mut self` になる(欄と添字をたどって判定)。
- **拒否**: 既存の変数を入れる(`ps.append(p)`: Python は共有)、要素の取り出し(`q = ps[0]`: Python は共有、Mojo はコピー。**試験を書く途中で、これが黙ってコピーに変換されていたのを見つけて修正**)、インスタンスのリストを関数の引数・戻り値にすること、print。
- **既存の不具合の修正**: Python の `str(KeyError("m"))` は `'m'`(repr、引用符つき)になるが、これまでの変換は引用符なしだった(新しい見本で実測して発見)。`KeyError` の文言は補助関数 `_repr_s`(Python の repr と同じ引用符の選び方とエスケープ)を通すようにした。
- **実測**: 新しい見本 `roster`(リストの要素の変更、League が Player のリストを持つ、`mut` の伝播、`KeyError`)を含む**全18見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(拒否の試験を追加)。
- 未対応: `for p in ps:` の中での要素の変更(Mojo の読み取り参照のためコンパイルエラーで止まる。黙って誤変換はしない)、インスタンスの辞書、継承・特殊メソッド。
**English**:
- py2mojo: lists of instances such as `list[Player]` are supported, as local variables and as class fields. Only **a new instance made right there** may be put in (`ps.append(Player(..))`). `ps[i].win(5)`, `ps[i].score -= 3`, reading in `for p in ps:` and `len` work. The element class becomes `struct Player(Copyable, Movable)` to meet Mojo's `List` requirements (the generated code never makes an implicit copy). A method calling `self.players[i].win(..)` takes `mut self` (resolved through fields and indexes).
- **Refused**: putting an existing variable in (`ps.append(p)`: Python would share it), taking an element out (`q = ps[0]`: Python shares, Mojo would copy; **while writing the tests I found this was silently converted to a copy, and fixed it**), lists of instances as function arguments or return values, and printing.
- **Fix of an existing bug**: Python's `str(KeyError("m"))` is `'m'` (the repr, with quotes), but the converter dropped the quotes (found by measuring the new sample). The `KeyError` message now goes through the helper `_repr_s`, which picks quotes and escapes like Python's repr.
- **Measured**: **all 18 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `roster` (changing list elements, a League holding a list of Players, `mut` propagation, `KeyError`). RMojo itself is unchanged. `test_py2mojo.py`: all 9 under WSL 3.12 and 8 under Windows 3.14 (refusal tests added).
- Not done: changing an element inside `for p in ps:` (Mojo's read-only reference stops it with a compile error; nothing is silently mis-converted), dicts of instances, inheritance and special methods.

## 2026-12-11 追記(17): ループの中でリストの要素を変える / Changing list elements inside a loop
**日本語**:
- py2mojo: `for p in ps:` の本体で要素を変える(`p.score += 1`・`p.win()`・`p.name = …`)とき、Python のループ名は要素そのものなので、Mojo では `for ref p in ps:`(書き換えできる参照)にする。読むだけのループは従来どおり既定の読み取り参照(`for p in ps:`)。`self.players` を回して要素を変えるメソッドは `mut self`、引数の `lg.players` を回して変える関数は `mut lg` になる。
- RMojo 本体: `src/mojo_syntax.rs` で `for ref x in xs:` を `for x in xs:` に読み替える(RMojo のループ名は元から要素そのもの)。試験 `py2mojo_spellings` に追加。
- **実測**: 見本 `roster` に、ループでの変更(ローカルのリスト・メソッド内・関数の引数経由)を足し、**全18見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**。回帰: `tests/run.py` 差分0、`cargo test` 成功(12件+4件)、`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功(`for ref` の生成形の試験を追加)。
- 未対応: インスタンスの辞書、継承・特殊メソッド。
**English**:
- py2mojo: when the body of `for p in ps:` changes the element (`p.score += 1`, `p.win()`, `p.name = …`), the Python loop name is the element itself, so Mojo gets `for ref p in ps:` (a writable reference). Loops that only read keep Mojo's default read-only reference (`for p in ps:`). A method that changes elements while looping over `self.players` takes `mut self`, and a function looping over a parameter's `lg.players` takes `mut lg`.
- RMojo itself: `src/mojo_syntax.rs` reads `for ref x in xs:` as `for x in xs:` (RMojo's loop names already are the elements). Added to the `py2mojo_spellings` test.
- **Measured**: the `roster` sample gained changes inside loops (a local list, inside a method, through a function parameter), and **all 18 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. Regressions: `tests/run.py` 0 differences, `cargo test` passed (12 + 4), `test_py2mojo.py` all 9 under WSL 3.12 and 8 under Windows 3.14 (a test for the generated `for ref` added).
- Not done: dicts of instances, inheritance and special methods.

## 2026-12-11 追記(18): インスタンスの辞書 / Dicts of instances
**日本語**:
- py2mojo: `dict[str, Account]` のようなインスタンスの辞書に対応(ローカル変数とクラスの欄)。入れられるのはその場で作った新しいインスタンスだけ。`d[k].balance *= 2`・`for k in d:` と `d[k]` での読み取り・`in`・`len` が使える。`d[k].deposit(..)` のような `mut` メソッドの呼び出しは、Mojo では `d[k]` がコピーを要求するため `ref _r1 = d[k]` で参照を束ねてから呼ぶ(実 Mojo で動作を確かめてから採用)。
- **拒否**: 要素の取り出し(`a = d[k]`)、`get`・`items()`、式の中での `mut` メソッド呼び出し、関数の引数・戻り値にすること。
- RMojo 本体: `ref r = x` を、Mojo モードの代入コピーをしない組み込み `__ref` に読み替える(`src/mojo_syntax.rs`・`src/lib.rs`)。
- **実測**: 新しい見本 `registry`(Bank が Account の辞書を持つ、`KeyError`、例外)を含む**全19見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**。回帰: `tests/run.py` 差分0、`cargo test` 成功(12件+4件)、`test_py2mojo.py` は WSL 3.12 で全9件・Windows 3.14 で8件成功。
- 未対応: 継承・特殊メソッド、`list[bool]`。
**English**:
- py2mojo: dicts of instances such as `dict[str, Account]` (local variables and class fields). Only new instances go in. `d[k].balance *= 2`, reading via `for k in d:` and `d[k]`, `in` and `len` work. Calling a `mut` method such as `d[k].deposit(..)` binds a reference first with `ref _r1 = d[k]`, because Mojo's `d[k]` would otherwise need a copy (adopted after checking it on real Mojo).
- **Refused**: taking a value out (`a = d[k]`), `get` and `items()`, `mut` method calls inside expressions, and passing or returning such dicts.
- RMojo itself: `ref r = x` is read as the builtin `__ref`, which skips the Mojo-mode copy on assignment (`src/mojo_syntax.rs`, `src/lib.rs`).
- **Measured**: **all 19 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `registry` (a Bank holding a dict of Accounts, `KeyError`, exceptions). Regressions: `tests/run.py` 0 differences, `cargo test` passed (12 + 4), `test_py2mojo.py` all 9 under WSL 3.12 and 8 under Windows 3.14.
- Not done: inheritance and special methods, `list[bool]`.

## 2026-12-11 追記(19): bool 欄の lax モードと `list[bool]` / Lax-mode bool fields and `list[bool]`
**日本語**:
- **実測で見つけた既存の食い違いを修正**: WSL の pydantic で確かめたところ、lax モードの bool 欄は `true`/`false` のほか、数値の `1`・`0`(`1.0`・`1e0`・`-0` も)と、文字列の `0/1/off/on/f/t/false/true/n/y/no/yes`(大文字小文字は問わない)を受ける。`2`・`0.5`・`" true "`・`"01"`・`""`・`null` は 422。これまでの変換は `true`/`false` しか受けていなかったため、補助関数 `_lax_bool` で同じ規則にした。
- `fastapi2mojo.py`: 本文モデルの `list[bool]` 欄(要素は同じ lax 規則)と、`list[bool]` の返却(`_jlb`)に対応。
- **実測**: 新しい見本 `api_flags`(12要求)を含む**全20見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**。API の見本は本物の FastAPI 0.166.0 の出力と比べた。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
- 未対応: 継承・特殊メソッド。
**English**:
- **An existing mismatch found by measurement, now fixed**: checked against pydantic in WSL, a lax-mode bool field accepts `true`/`false`, the numbers `1` and `0` (also `1.0`, `1e0`, `-0`), and the strings `0/1/off/on/f/t/false/true/n/y/no/yes` in any case. `2`, `0.5`, `" true "`, `"01"`, `""` and `null` give 422. The converter only took `true`/`false`; the helper `_lax_bool` now follows the same rules.
- `fastapi2mojo.py`: body models may have `list[bool]` fields (items follow the same lax rules), and handlers may return a `list[bool]` (`_jlb`).
- **Measured**: **all 20 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_flags` (12 requests). The API samples are compared with the real FastAPI 0.166.0 output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.
- Not done: inheritance and special methods.

## 2026-12-11 追記(20): 特殊メソッド `__str__` / The special method `__str__`
**日本語**:
- py2mojo: クラスの `__str__(self) -> str` に対応。`print(obj)`・`str(obj)`・f-string の `{obj}` は、Python と同じくそのクラスの `__str__` を呼ぶ(`obj.__str__()` に変換)。欄の連鎖(`str(self.price)`)やリストの要素(`print(x)`・`str(items[1].price)`)でも使える。`__str__` を持たないクラスの print は従来どおり拒否、`__eq__` など他の特殊メソッドも拒否。
- **見本で見つけた既存の不具合を修正**: リストに入るクラス(`Copyable`)の欄に別のクラスがあると、Mojo が「欄がコピーできない」でコンパイルを止めた。`Copyable, Movable` を付ける対象を、欄をたどって閉じるようにした。
- **実測**: 新しい見本 `strs`(Money/Item の `__str__`、負の金額、入れ子の `str`、f-string、リストの要素)を含む**全21見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。
- 未対応: 継承、`__eq__`・`__len__` などの他の特殊メソッド。
**English**:
- py2mojo: classes may define `__str__(self) -> str`. `print(obj)`, `str(obj)` and `{obj}` in an f-string call the class's own `__str__`, as Python does (converted to `obj.__str__()`). It also works through field chains (`str(self.price)`) and list elements (`print(x)`, `str(items[1].price)`). Printing a class without `__str__` is still refused, and so are other special methods such as `__eq__`.
- **An existing bug found through the sample, now fixed**: when a class stored in a list (`Copyable`) had a field of another class, Mojo stopped with "field cannot be copied". The set of classes that get `Copyable, Movable` is now closed over their fields.
- **Measured**: **all 21 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `strs` (`__str__` on Money/Item, negative amounts, nested `str`, f-strings, list elements). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped.
- Not done: inheritance, other special methods such as `__eq__` and `__len__`.

## 2026-12-11 追記(21): 特殊メソッド `__eq__` と `__len__` / The special methods `__eq__` and `__len__`
**日本語**:
- py2mojo: `__eq__(self, other: "Vec") -> bool` に対応。同じクラスどうしの `a == b` は `a.__eq__(b)`、`a != b` は `not a.__eq__(b)`(Python 3 は `__ne__` が無ければ `__eq__` の否定)。`other` は読み取り専用の参照で渡す(Mojo の既定)。`__eq__` の無いクラスの比較・`<` などは従来どおり拒否(同一性か値かが決まらないため)。注釈は Python 3.12 でクラス本体の中から自分の名前を参照できないので、文字列の前方参照 `"Vec"` を読むようにした。
- `__len__(self) -> int` に対応: `len(obj)` は `obj.__len__()`。`__len__` の無いクラスの `len()` は拒否。
- **実測**: 新しい見本 `specials`(`==`/`!=`、変更後の比較、リストの要素との比較、`__len__`)を含む**全22見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(生成形と拒否の試験を追加)。
- 未対応: 継承、`__lt__`・`__hash__`・`__add__` などの他の特殊メソッド。
**English**:
- py2mojo: classes may define `__eq__(self, other: "Vec") -> bool`. `a == b` between instances of that class becomes `a.__eq__(b)` and `a != b` becomes `not a.__eq__(b)` (in Python 3, a missing `__ne__` negates `__eq__`). `other` is passed as a read-only reference (Mojo's default). Comparing a class without `__eq__`, and `<` and the like, are still refused (identity versus value would be undecided). Python 3.12 cannot name a class inside its own body in an annotation, so the quoted forward reference `"Vec"` is now read.
- `__len__(self) -> int` is supported: `len(obj)` becomes `obj.__len__()`. `len()` of a class without `__len__` is refused.
- **Measured**: **all 22 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `specials` (`==`/`!=`, comparing after a change, comparing with list elements, `__len__`). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests for the generated shape and the refusals added).
- Not done: inheritance, other special methods such as `__lt__`, `__hash__` and `__add__`.

## 2026-12-11 追記(22): 継承(平らにして変換) / Inheritance (flattened)
**日本語**:
- Mojo の struct には継承が無い。py2mojo は単一継承のクラスを**独立した struct に平らにする**: 親のメソッドを写し(子の定義が優先)、`__init__` 先頭の `super().__init__(a, b)` は親の `__init__` の本体を引数で置き換えて展開する(何段でも)。メソッド呼び出しは静的に決まる。
- **意味を守るための拒否**: 親クラス型の名前に子のインスタンスを入れる形(`a: Shape = Rect(..)`、`def g(a: Shape)` に `Rect` を渡す、`list[Shape]` に `Rect` を入れる)は、Python では子のメソッドが呼ばれる(動的な振り分け)ため拒否。`__init__` 以外の `super()`、多重継承、後で定義されるクラスを親にすること、`super().__init__` に名前・定数以外の引数を渡すことも拒否。
- **実測**: 新しい見本 `shapes`(Shape → Rect → Square の3段、メソッドの上書き、親メソッドから上書きされた `area()` を呼ぶ形、子だけのメソッド、子のリスト)を含む**全23見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(拒否の試験4件を追加)。
- 未対応: 動的な振り分け(親クラス型を通した呼び出し)、`isinstance`、`__lt__`・`__hash__`・`__add__` などの他の特殊メソッド。
**English**:
- Mojo structs have no inheritance. py2mojo **flattens a single-inheritance class into a standalone struct**: the parent's methods are copied in (the subclass's own definitions win), and a leading `super().__init__(a, b)` in `__init__` is expanded into the parent's `__init__` body with the arguments substituted (at any depth). Method calls are resolved statically.
- **Refused to keep the meaning**: putting a subclass instance under a base-class name (`a: Shape = Rect(..)`, passing a `Rect` to `def g(a: Shape)`, adding a `Rect` to a `list[Shape]`), because Python would call the subclass's methods (dynamic dispatch). Also refused: `super()` outside `__init__`, multiple inheritance, a base class defined later in the file, and `super().__init__` arguments other than names or constants.
- **Measured**: **all 23 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `shapes` (three levels Shape → Rect → Square, overridden methods, a parent method calling the overridden `area()`, subclass-only methods, a list of the subclass). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (four refusal tests added).
- Not done: dynamic dispatch (calls through a base-class type), `isinstance`, other special methods such as `__lt__`, `__hash__` and `__add__`.

## 2026-12-11 追記(23): 比較と算術の特殊メソッド / Comparison and arithmetic special methods
**日本語**:
- py2mojo: `__lt__`・`__gt__`・`__le__`・`__ge__`・`__ne__`(いずれも `(self, other: "同じクラス") -> bool`)に対応。Python と同じ順で解決する: `a < b` はまず `a.__lt__(b)`、無ければ反射の `b.__gt__(a)`(`<=` と `>=` も同様)、`!=` は `__ne__` が無ければ `not a.__eq__(b)`。どれも無い比較は従来どおり拒否。
- `__add__`・`__sub__`・`__mul__`(`(self, other: "同じクラス") -> "同じクラス"`)に対応: `a + b` は `a.__add__(b)`。**新しいインスタンス `Cls(...)` を返すことを必須**にした(`return self` などは Python では同じ物を共有するため拒否)。`total = total + Money(p)` のような再代入も可。
- **実測**: 新しい見本 `operators`(Money: `+`・`-`・連鎖・`<`/`<=`・反射の `>`/`>=`・`==`/`!=`、Vec: float の `+`・`*`・`__gt__` と反射の `<`)を含む**全24見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(生成形と拒否の試験を追加)。
- 未対応: `+=`(`__iadd__`)、`__radd__` など型の違う相手との演算、`__hash__`、`isinstance`、動的な振り分け。
**English**:
- py2mojo: `__lt__`, `__gt__`, `__le__`, `__ge__` and `__ne__` (each `(self, other: "SameClass") -> bool`) are supported and resolved in Python's order: `a < b` tries `a.__lt__(b)`, then the reflected `b.__gt__(a)` (likewise for `<=` and `>=`); `!=` without `__ne__` becomes `not a.__eq__(b)`. A comparison with none of these is still refused.
- `__add__`, `__sub__` and `__mul__` (`(self, other: "SameClass") -> "SameClass"`) are supported: `a + b` becomes `a.__add__(b)`. **The method must return a new instance `Cls(...)`** (`return self` and the like are refused, since Python would share the object). Rebinding such as `total = total + Money(p)` works.
- **Measured**: **all 24 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `operators` (Money: `+`, `-`, chains, `<`/`<=`, reflected `>`/`>=`, `==`/`!=`; Vec: float `+` and `*`, `__gt__` and the reflected `<`). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests for the generated shape and the refusals added).
- Not done: `+=` (`__iadd__`), mixed-type operands such as `__radd__`, `__hash__`, `isinstance`, dynamic dispatch.

## 2026-12-11 追記(24): `isinstance` と、動的な振り分けの検討 / `isinstance`, and a study of dynamic dispatch
**日本語**:
- py2mojo: `isinstance(x, C)`・`isinstance(x, (A, B))` に対応。親クラス型の名前に子のインスタンスを入れる形を拒否しているため、各名前の型は変換時に1つに決まる。そこで結果を**変換時に決める**(クラスは自分か祖先なら真、`bool` は Python と同じく `int` でもある、`list`・`dict`・`str`・`float` も可)。生成形は `_known(x, True)` で、`x` を読むことで Mojo の「未使用の変数」「常に真の条件」の警告を避ける。引数が式(呼び出しなど副作用がありうるもの)の場合は拒否。
- **動的な振り分けの検討(実装は見送り)**: 親クラス型の名前・引数・リストに子を入れる Python の形を Mojo へ写すには、実行時に型を持つ仕組みが要る。調べた選択肢:
  - 標準の `Variant`(出典 https://docs.modular.com/mojo/std/utils/variant/Variant 、https://mojolang.org/docs/std/utils/variant/Variant/ ): 決まった型の集合の実行時の和で、`isa` で型を調べる。要素は `Copyable` が必要で、現行の文書では読み取りにも `mut` の変数が要る。→ 親クラス型を「そのクラスと全子孫の `Variant`」にし、メソッド呼び出しを `isa` の分岐に展開すれば写せる見込み。ただし Python の参照(共有)と `Variant` の値(コピー)の違いがリスト・引数で再び問題になる。
  - トレイト(出典 https://docs.modular.com/mojo/manual/traits ): 静的な多相(ジェネリクス)で、異なる型を1つのリストに入れる用途には単独では足りない。
  - 共同体の試み(vtable による型消去、出典 https://forum.modular.com/t/implementing-runtime-polymorphism-in-mojo/2486 、https://github.com/liuzhishan/mojo-dynamic-dispatch ): 参照のみ、コードは写していない。時期が古く現行の Mojo で動くかは未確認。
  - **採否**: 誤変換を避ける今の方針(親クラス型への子の代入は拒否)を維持。`Variant` による展開は、共有の意味を守る設計(リストの要素を参照で持つ形)が決まってから着手する。
- **実測**: 新しい見本 `kinds`(3段の継承の `isinstance`、タプル、`bool`/`int`、`list`、関数内・ループ内)を含む**全25見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。
**English**:
- py2mojo: `isinstance(x, C)` and `isinstance(x, (A, B))` are supported. Because a base-class name never holds a subclass instance (refused), every name has exactly one type at conversion time, so the result is **decided when converting** (a class matches itself and its ancestors; `bool` also counts as `int`, as in Python; `list`, `dict`, `str` and `float` work too). The generated form is `_known(x, True)`; reading `x` avoids Mojo's "unused variable" and "condition always true" warnings. An argument that is an expression with possible side effects (such as a call) is refused.
- **Dynamic dispatch study (implementation deferred)**: Python code that puts subclass objects behind base-class names, parameters or lists needs runtime type information in Mojo. Options looked at:
  - The standard `Variant` (sources https://docs.modular.com/mojo/std/utils/variant/Variant , https://mojolang.org/docs/std/utils/variant/Variant/ ): a runtime union over a fixed set of types, checked with `isa`; elements must be `Copyable`, and current docs say even reads need a `mut` variable. → A base-class type could become a `Variant` of the class and all its subclasses, with method calls expanded into `isa` branches. However, the gap between Python references (sharing) and `Variant` values (copies) comes back for lists and arguments.
  - Traits (source https://docs.modular.com/mojo/manual/traits ): static polymorphism (generics); not enough on their own for putting different types in one list.
  - Community attempts (type erasure with vtables; sources https://forum.modular.com/t/implementing-runtime-polymorphism-in-mojo/2486 , https://github.com/liuzhishan/mojo-dynamic-dispatch ): read only, no code copied; they are older and were not checked against current Mojo.
  - **Decision**: keep the current rule that avoids mis-conversion (assigning a subclass to a base-class name is refused). A `Variant`-based expansion waits for a design that keeps Python's sharing (list elements held by reference).
- **Measured**: **all 25 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `kinds` (`isinstance` over three levels of inheritance, tuples, `bool`/`int`, `list`, inside a function and a loop). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped.

## 2026-12-11 追記(25): オブジェクトの `+=` と、メソッドのオブジェクト引数 / `+=` on objects, and object arguments of methods
**日本語**:
- py2mojo: `__iadd__` の無いクラスでの `a += b`・`a -= b`・`a *= b` は、Python と同じく `a = a.__add__(b)`(新しいオブジェクトへの付け替え)に変換する。ローカル変数・欄(`self.total += m`)の両方で使える。`__iadd__` などの定義は従来どおり拒否。
- メソッドの引数にインスタンスを取れるようにした(これまでは一律に拒否)。Mojo の既定(読み取り専用の参照)で渡すので、**引数を変える・欄やリストにしまう・別名にする・そのまま返す形は拒否**(Python では呼び出し元と同じ物を共有するため)。読むだけなら可(`self.y = p.x`、`self.total += m`)。
- **実測**: 見本 `operators` に Wallet(`take(self, m: Money)` と `self.total += m`)と、ローカルの `+=`・`-=`・`*=` を足し、**全25見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(メソッドの引数の可否の試験を追加)。
- 未対応: 型の違う相手との演算(`__radd__`、`Money * 3` など)、`__hash__`、動的な振り分け。
**English**:
- py2mojo: for a class without `__iadd__`, `a += b`, `a -= b` and `a *= b` become `a = a.__add__(b)` (rebinding to the new object), as in Python. This works for local variables and fields (`self.total += m`). Defining `__iadd__` and the like is still refused.
- Methods may now take instance arguments (previously always refused). They are passed as Mojo's default read-only reference, so **changing the argument, storing it in a field or list, aliasing it or returning it is refused** (in Python it is the caller's own object). Reading it is fine (`self.y = p.x`, `self.total += m`).
- **Measured**: the `operators` sample gained a Wallet (`take(self, m: Money)` with `self.total += m`) and local `+=`, `-=`, `*=`; **all 25 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests for allowed and refused method arguments added).
- Not done: mixed-type operands (`__radd__`, `Money * 3` ...), `__hash__`, dynamic dispatch.

## 2026-12-11 追記(26): 数値との演算と反射の特殊メソッド / Operations with numbers and reflected special methods
**日本語**:
- py2mojo: `__add__`・`__sub__`・`__mul__` の相手を、同じクラスのほか `int`・`float` にもできる(`def __mul__(self, k: int) -> "Money"`)。反射の `__radd__`・`__rsub__`・`__rmul__`(相手は `int`・`float`)にも対応。Python と同じ順で解決する: `m * 3` は `m.__mul__(3)`、`3 * m` は数値側にオブジェクト用の処理が無いので `m.__rmul__(3)`。`fee *= 10` も `fee = fee.__mul__(10)`。
- **拒否**: 相手の型が注釈と違う形(`int` と注釈した `__mul__` に `2.5`、反射の無いクラスで `3 * m` など)。Python では注釈が型を変えないため、Mojo の型変換で黙って意味が変わるのを避ける。
- **実測**: 見本 `operators` に `fee * 3`・`4 * fee`・`2 * fee + fee * 2`・`fee *= 10`・float の `0.5 * pos` を足し、**全25見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(生成形と拒否の試験を追加)。
- 未対応: `__hash__`(辞書のキーにオブジェクト)、`__truediv__` などの他の演算子、動的な振り分け。
**English**:
- py2mojo: `__add__`, `__sub__` and `__mul__` may now take `int` or `float` operands as well as the same class (`def __mul__(self, k: int) -> "Money"`), and the reflected `__radd__`, `__rsub__` and `__rmul__` (operand `int` or `float`) are supported. Resolution follows Python: `m * 3` is `m.__mul__(3)`, while `3 * m` becomes `m.__rmul__(3)` because the number has no method for the object. `fee *= 10` becomes `fee = fee.__mul__(10)`.
- **Refused**: an operand whose type differs from the annotation (`2.5` for an `int`-annotated `__mul__`, `3 * m` for a class without the reflected method, ...). Python annotations convert nothing, so a silent Mojo conversion would change the meaning.
- **Measured**: the `operators` sample gained `fee * 3`, `4 * fee`, `2 * fee + fee * 2`, `fee *= 10` and the float `0.5 * pos`; **all 25 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests for the generated shape and the refusals added).
- Not done: `__hash__` (objects as dict keys), other operators such as `__truediv__`, dynamic dispatch.

## 2026-12-11 追記(27): 割り算・剰余・符号反転の特殊メソッド / Division, modulo and negation special methods
**日本語**:
- py2mojo: `__truediv__`(`/`)・`__floordiv__`(`//`)・`__mod__`(`%`)と反射の `__rtruediv__`・`__rfloordiv__`・`__rmod__`、`/=`・`//=`・`%=`、単項の `__neg__`(`-obj`、新しいインスタンスを返すこと)に対応。メソッド内の数値の 0 除算は従来どおり Python と同じ文言の例外になる(見本で `bill // 0` を確認)。
- **拒否**: `not obj` など、オブジェクトの真偽値(`__bool__`/`__len__` が要る)と、`__neg__` の無いクラスの `-obj`。
- **実測**: 見本 `operators` に `//`・`%`・`-`・`-(bill // 4) + bill`・`/=`・float の `/`・0 除算の例外を足し、**全25見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(生成形と拒否の試験を追加)。
- 未対応: `__bool__`・`__hash__`(オブジェクトを辞書のキーに)、動的な振り分け。
**English**:
- py2mojo: `__truediv__` (`/`), `__floordiv__` (`//`), `__mod__` (`%`) with the reflected `__rtruediv__`, `__rfloordiv__` and `__rmod__`, the forms `/=`, `//=` and `%=`, and unary `__neg__` (`-obj`, which must return a new instance) are supported. Division by zero inside such methods still raises with Python's text (checked with `bill // 0` in the sample).
- **Refused**: the truth value of an object such as `not obj` (it would need `__bool__`/`__len__`), and `-obj` for a class without `__neg__`.
- **Measured**: the `operators` sample gained `//`, `%`, `-`, `-(bill // 4) + bill`, `/=`, float `/` and the division-by-zero error; **all 25 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**. RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests for the generated shape and the refusals added).
- Not done: `__bool__`, `__hash__` (objects as dict keys), dynamic dispatch.

## 2026-12-11 追記(28): オブジェクトの真偽値(`__bool__`・`__len__`) / Truth value of objects (`__bool__`, `__len__`)
**日本語**:
- py2mojo: `if obj:`・`while obj:`・`not obj`・`x if obj else y` を、Python の規則どおりに変換する: `__bool__(self) -> bool` があればそれ、無ければ `__len__() != 0`、どちらも無ければ常に真(生成形 `_known(obj, True)`)。`__bool__` の戻り値が `bool` でない定義は拒否。
- **実測**: 新しい見本 `truthy`(`__bool__` の Account、`__len__` だけの Queue を `while q:` で空にする、どちらも無い Plain)を含む**全26見本が実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(RMojo 本体は変更なし)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。
- 見送り: `__hash__`(オブジェクトを辞書のキーに): Mojo の `Dict` のキーは `KeyElement`(ハッシュ・等価・コピー可)を満たす必要があり、Python の既定(同一性によるハッシュ)とも意味が違うため、設計が要る。動的な振り分けも引き続き見送り。
**English**:
- py2mojo: `if obj:`, `while obj:`, `not obj` and `x if obj else y` follow Python's rule: `__bool__(self) -> bool` if defined, else `__len__() != 0`, else always true (generated as `_known(obj, True)`). A `__bool__` whose return type is not `bool` is refused.
- **Measured**: **all 26 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `truthy` (an Account with `__bool__`, a Queue with only `__len__` emptied by `while q:`, and a Plain class with neither). RMojo itself is unchanged. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped.
- Deferred: `__hash__` (objects as dict keys): Mojo's `Dict` keys must satisfy `KeyElement` (hashable, equality-comparable, copyable), and Python's default (identity hashing) means something else, so it needs a design. Dynamic dispatch also remains deferred.

## 2026-12-11 追記(29): パス・クエリ引数の型変換(float・bool、pydantic の文字列規則) / Typed path and query parameters (float, bool, pydantic string rules)
**日本語**:
- `fastapi2mojo.py`: パス・クエリ引数に `float`・`bool` を追加し、`int` も含めて pydantic の lax モードの「文字列から」の規則に合わせた(本物の FastAPI 0.166.0 で実測): 前後の空白、数字の間の `_`、`+7`・`.5`・`1.`(Python の `float()` の書き方)、int は整数値の float(`7.0`)も受ける。bool は `1/0/on/off/t/f/true/false/y/n/yes/no`(大文字小文字は問わない)。URL の `%XX` と、クエリの `+`(空白)を Starlette と同じく復号する。同じクエリ名が複数あれば最後が勝つ(Starlette の `QueryParams` と同じ。これまで最初が勝っていたのを修正)。
- **既存の食い違いの修正**: これまで int の引数は符号つきの整数しか受けず、`7.0`・`" 3 "`・`1_0` を 422 にしていた(FastAPI は受ける)。
- 未対応(明示的に止める): `%XX` で表した ASCII 以外の文字(例外になる)。`inf`/`nan` は FastAPI が応答を JSON にできず失敗するため見本から外した。
- **実測**: 新しい見本 `api_params`(29要求)を含む**全27見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(API の見本は本物の FastAPI の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
- 次: `Depends`、例外ハンドラー。
**English**:
- `fastapi2mojo.py`: path and query parameters may now be `float` or `bool`, and all of them, `int` included, follow pydantic's lax rules for strings (measured against the real FastAPI 0.166.0): surrounding spaces, `_` between digits, `+7`, `.5` and `1.` (Python `float()` spellings); an int also takes a whole float such as `7.0`. bool takes `1/0/on/off/t/f/true/false/y/n/yes/no` in any case. URL `%XX` escapes and `+` (space) in queries are decoded as Starlette does. When a query name repeats, the last one wins (as in Starlette's `QueryParams`; the converter used the first one).
- **Fix of an existing mismatch**: int parameters used to accept only signed integers and answered 422 for `7.0`, `" 3 "` and `1_0`, which FastAPI accepts.
- Not supported (stopped explicitly): non-ASCII characters written as `%XX` (raises). `inf`/`nan` were left out of the sample because FastAPI fails to render them as JSON.
- **Measured**: **all 27 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_params` (29 requests); API samples are compared with the real FastAPI output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.
- Next: `Depends`, exception handlers.

## 2026-12-11 追記(30): `Depends`(依存性) / `Depends` (dependencies)
**日本語**:
- `fastapi2mojo.py`: `x: T = Depends(fn)` に対応。`fn` は素の関数で、引数はクエリ・パス引数(int/float/bool/str、既定値可)、戻り値は int/float/bool/str。`raise HTTPException(...)` で要求を止められる(生成コードでは目印つきの `Error` にし、経路側で応答に戻す)。
- **FastAPI と同じ順序**(本物の FastAPI 0.166.0 で実測): 依存性を引数の順に先に解決し、各依存性は自分の引数を検証して、正しければ実行する(その HTTPException がそのまま応答)。検証の誤りはためておき、すべての依存性の後で 422。経路自身の引数はその後に検証する。そのため `/users/x/report`(経路の int が不正、token なし)は 422 ではなく依存性の 401、`token=bad&limit=x` は 403 になる。同じ依存性を2回使っても1回だけ呼ぶ(FastAPI の既定のキャッシュ)。
- **拒否**: 依存性の戻り値の型と引数の注釈が違う、依存性の引数が int/float/bool/str 以外、同じ名前が経路と依存性の両方の引数にある、未定義の関数、依存性の入れ子、`yield` を使う依存性・クラスの依存性。
- **実測**: 新しい見本 `api_deps`(21要求: 既定値、lax の `2.0`、400/401/403/404、複数の依存性、依存性と経路の引数の誤りの順序)を含む**全28見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(API の見本は本物の FastAPI の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(依存性の拒否の試験を追加)。RMojo 本体は変更なし。
- 次: 例外ハンドラー(`@app.exception_handler`)。
**English**:
- `fastapi2mojo.py`: `x: T = Depends(fn)` is supported. `fn` is a plain function whose parameters are query/path parameters (int/float/bool/str, defaults allowed) and which returns int/float/bool/str. It may stop the request with `raise HTTPException(...)` (the generated code raises a marked `Error`, and the router turns it back into the response).
- **Same order as FastAPI** (measured against the real FastAPI 0.166.0): dependencies are solved first, in parameter order; each validates its own parameters and runs if they are valid (its HTTPException is the response). Validation errors are collected and answered with 422 after all dependencies; the route's own parameters are validated afterwards. So `/users/x/report` (bad route int, no token) gives the dependency's 401 rather than 422, and `token=bad&limit=x` gives 403. A dependency used twice runs once (FastAPI's default cache).
- **Refused**: a parameter annotation that differs from the dependency's return type, dependency parameters other than int/float/bool/str, a name used by both the route and a dependency, unknown functions, nested dependencies, `yield` dependencies and class dependencies.
- **Measured**: **all 28 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_deps` (21 requests: defaults, the lax `2.0`, 400/401/403/404, several dependencies, the ordering of dependency and route parameter errors); API samples are compared with the real FastAPI output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (refusal tests for dependencies added). RMojo itself is unchanged.
- Next: exception handlers (`@app.exception_handler`).

## 2026-12-11 追記(31): 例外ハンドラー(`@app.exception_handler`) / Exception handlers (`@app.exception_handler`)
**日本語**:
- `fastapi2mojo.py`: 自前の例外クラス(`class OutOfStock(ShopError): pass` のように `Exception` か自前の例外を親に持ち、本体は `pass`/docstring だけ)と、`@app.exception_handler(Cls)` の `def h(request: Request, exc: Cls): return JSONResponse(status_code=N, content={...})` に対応。経路・依存性・補助関数のどこで `raise Cls("…")` しても、Starlette と同じく**例外の MRO をたどって最も近いハンドラー**の応答になる(例: `Closed` は `ShopError` のハンドラー)。ハンドラーの中で使えるのは `str(exc)` と f-string の `{exc}`(どちらもメッセージ)だけ。
- 生成コード: 例外は目印つきの `Error`(`!exc Cls メッセージ`)になり、経路関数の呼び出しを `try` で包み、`_route_err` がハンドラーへ振り分ける(依存性の HTTPException も同じ関数で扱う)。
- **拒否(意味を守るため)**: 本体を持つ例外クラス、`exc.args` などの `str(exc)` 以外の使い方・`request` の使用、`JSONResponse(status_code=…, content=…)` 以外の戻り値、同じクラスへの2つのハンドラー、メッセージが str でない raise、依存性や例外ハンドラーのあるアプリでの `try`(`except Exception` が目印も捕まえてしまうため)。ハンドラーの無い自前の例外は、FastAPI と同じく処理されずに伝わる。
- **実測**: 新しい見本 `api_handlers`(10要求: 親クラスへの振り分け、418・409・403、補助関数と依存性からの raise、HTTPException との併用、依存性の例外が経路の 422 より先、空メッセージ)を含む**全29見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(API の見本は本物の FastAPI 0.166.0 の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(拒否の試験を追加)。RMojo 本体は変更なし。
- 未対応: `HTTPException`・`RequestValidationError` のハンドラーの上書き、欄を持つ例外クラス、`Header()`・`Cookie()`、`yield` の依存性。
**English**:
- `fastapi2mojo.py`: custom exception classes (a parent that is `Exception` or another custom exception, and a body of only `pass`/docstring, such as `class OutOfStock(ShopError): pass`) and `@app.exception_handler(Cls)` with `def h(request: Request, exc: Cls): return JSONResponse(status_code=N, content={...})` are supported. Wherever `raise Cls("…")` happens (route, dependency or helper function), the response comes from **the nearest handler along the exception's MRO**, as in Starlette (for example `Closed` is answered by the `ShopError` handler). Inside a handler only `str(exc)` and `{exc}` in an f-string (both the message) may be used.
- Generated code: the exception becomes a marked `Error` (`!exc Cls message`); the call of the route function is wrapped in `try`, and `_route_err` dispatches to the handler (it also handles HTTPException from dependencies).
- **Refused (to keep the meaning)**: exception classes with a body, uses of `exc` other than `str(exc)` (such as `exc.args`) and any use of `request`, return values other than `JSONResponse(status_code=…, content=…)`, two handlers for one class, raising with a non-str message, and `try` in an app with dependencies or exception handlers (`except Exception` would also catch the markers). A custom exception without a handler propagates unhandled, as in FastAPI.
- **Measured**: **all 29 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_handlers` (10 requests: dispatch to a parent class, 418/409/403, raising from a helper and a dependency, mixing with HTTPException, a dependency's exception winning over the route's 422, an empty message); API samples are compared with the real FastAPI 0.166.0 output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (refusal tests added). RMojo itself is unchanged.
- Not done: overriding the handlers of `HTTPException` or `RequestValidationError`, exception classes with fields, `Header()`/`Cookie()`, `yield` dependencies.

## 2026-12-11 追記(32): `Header()` と `Cookie()` / `Header()` and `Cookie()`
**日本語**:
- `fastapi2mojo.py`: 経路と依存性の引数で `x: T = Header()`・`Header("既定")`・`Cookie()`・`Cookie(default=…)` に対応(T は int/float/bool/str、値はクエリと同じ pydantic の文字列規則)。ヘッダー名は FastAPI と同じく `x_api_key` → `x-api-key`(大文字小文字は問わない)。Cookie は Starlette の `cookie_parser` と同じく `;` で区切り、前後の空白を除き、同じ名前は最後が勝つ。必須の欠落・型違いは 422。依存性で API キーを調べる形(401)も使える。
- 見本の書き方: `REQUESTS` の4つ目にヘッダーの辞書 `("GET", "/secret", "", {"X-API-Key": "k-123"})`。`handle` はヘッダーを使うアプリでだけ `headers` 引数を持つ。`ref_fastapi.py` も4つ目を TestClient に渡す。
- **拒否**: `alias`・`convert_underscores` などの `Header()`/`Cookie()` の他の引数、`None` の既定値(Optional)。
- **実測**: 新しい見本 `api_headers`(14要求: 既定値、bool の `yes`、空白つきの int、Cookie の複数・空白・重複、必須欠落、依存性の 401)を含む**全30見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(API の見本は本物の FastAPI 0.166.0 の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
- 次: `%XX` の ASCII 以外、HTTPException ハンドラーの上書き、`yield` の依存性。
**English**:
- `fastapi2mojo.py`: route and dependency parameters may use `x: T = Header()`, `Header("default")`, `Cookie()` and `Cookie(default=…)` (T is int/float/bool/str; values follow the same pydantic string rules as queries). Header names map as in FastAPI, `x_api_key` → `x-api-key`, in any case. Cookies follow Starlette's `cookie_parser`: split on `;`, stripped, last duplicate wins. A missing required value or a wrong type gives 422. Checking an API key in a dependency (401) works.
- Sample format: the fourth item of a `REQUESTS` entry is a header dict, `("GET", "/secret", "", {"X-API-Key": "k-123"})`. `handle` takes a `headers` argument only in apps that use headers. `ref_fastapi.py` passes the fourth item to TestClient.
- **Refused**: other `Header()`/`Cookie()` arguments such as `alias` and `convert_underscores`, and `None` defaults (Optional).
- **Measured**: **all 30 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_headers` (14 requests: defaults, bool `yes`, an int with spaces, several/spaced/duplicate cookies, missing required values, a dependency's 401); API samples are compared with the real FastAPI 0.166.0 output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.
- Next: non-ASCII `%XX`, overriding the HTTPException handler, `yield` dependencies.

## 2026-12-11 追記(33): `%XX` で書いた ASCII 以外の文字 / Non-ASCII characters written as `%XX`
**日本語**:
- `fastapi2mojo.py`: パス・クエリの `%XX` を UTF-8 のバイト列として復号するようにした(`J%C3%BCrgen` → `Jürgen`、`%E6%9D%B1%E4%BA%AC` → `東京`、4バイトの絵文字も)。Mojo と RMojo の両方で動くよう、バイト列を手で UTF-8 として読み、コードポイントごとに `chr` で文字にする。パスの `+` は `+` のまま、クエリの `+` は空白(Starlette と同じ)。
- 不正な UTF-8(Starlette は U+FFFD に置き換える)は未対応で、変換後のコードが例外で止まる(黙って違う文字にはしない)。
- 実装の注意(実測で発見): 値を入れずに `var n: Int` と宣言する形は RMojo が読めず、全 API 見本が DIFF になった。補助関数 `_u8more` で先頭バイトから長さを返す形にした。
- **実測**: 見本 `api_params` に5要求(ウムラウト、漢字、絵文字、`%41%42`・`%25`、パスの `+`)を足し、**全30見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(本物の FastAPI 0.166.0 の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
**English**:
- `fastapi2mojo.py`: `%XX` escapes in paths and queries are now decoded as UTF-8 bytes (`J%C3%BCrgen` → `Jürgen`, `%E6%9D%B1%E4%BA%AC` → `東京`, four-byte emoji too). So that it runs on both Mojo and RMojo, the bytes are read as UTF-8 by hand and each code point becomes a character with `chr`. `+` stays `+` in a path and is a space in a query, as in Starlette.
- Invalid UTF-8 (Starlette replaces it with U+FFFD) is not supported: the generated code raises instead of producing different text.
- Implementation note (found by measurement): RMojo cannot read a declaration without a value such as `var n: Int`, which made every API sample DIFF there; the helper `_u8more` now returns the length from the lead byte.
- **Measured**: the `api_params` sample gained 5 requests (umlaut, kanji, emoji, `%41%42` and `%25`, `+` in a path); **all 30 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo** (compared with the real FastAPI 0.166.0 output). `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.

## 2026-12-11 追記(34): HTTPException ハンドラーの上書き / Overriding the HTTPException handler
**日本語**:
- `fastapi2mojo.py`: `@app.exception_handler(HTTPException)`(FastAPI の)と `@app.exception_handler(StarletteHTTPException)`(`from starlette.exceptions import HTTPException as StarletteHTTPException`)に対応。ハンドラーは `exc.status_code`(int、式の中で自由に使える)と `exc.detail`(応答の `content` の辞書の値としてだけ。str・int などの JSON をそのまま写す)を使い、`JSONResponse(status_code=式, content={...})` を返す。
- **FastAPI と同じ範囲**(実測): FastAPI の `HTTPException` へのハンドラーは、経路と依存性の `raise HTTPException` だけを受ける。経路が見つからない 404・メソッド違いの 405 は Starlette の HTTPException なので、Starlette の側に登録したハンドラーだけが受ける(`api_httpexc2` で FastAPI 側の登録だけなら 404/405 は既定の `{"detail":…}` のまま、`api_httpexc` で Starlette 側なら上書きされることを確認)。422(検証エラー)は別の例外なので変わらない。
- **既存の不具合を修正**: 依存性だけがクエリ引数を使う経路で、生成コードがクエリ文字列の変数 `qs` を宣言せず、Mojo がコンパイルエラーになっていた(新しい見本で発見)。
- **拒否**: `exc.detail` を辞書の値以外で使う(比較・連結など。中身は JSON の文字列なので意味が変わる)、`str(exc)`、`request` の使用。
- **実測**: 新しい見本 `api_httpexc`(8要求)・`api_httpexc2`(4要求)を含む**全32見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(本物の FastAPI 0.166.0 の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(拒否の試験を追加)。RMojo 本体は変更なし。
- 次: `yield` の依存性。
**English**:
- `fastapi2mojo.py`: `@app.exception_handler(HTTPException)` (FastAPI's) and `@app.exception_handler(StarletteHTTPException)` (`from starlette.exceptions import HTTPException as StarletteHTTPException`) are supported. The handler may use `exc.status_code` (an int, usable in any expression) and `exc.detail` (only as a value in the response's `content` dict; its JSON, str or int, is copied as is), and returns `JSONResponse(status_code=expr, content={...})`.
- **Same scope as FastAPI** (measured): a handler for FastAPI's `HTTPException` only receives `raise HTTPException` from routes and dependencies. Routing's 404 (no route) and 405 (wrong method) are Starlette's HTTPException, so only a handler registered for Starlette's class receives them (`api_httpexc2`, registered for FastAPI's class, keeps the default `{"detail":…}` for 404/405; `api_httpexc`, registered for Starlette's, overrides them). 422 (validation) is a different exception and stays unchanged.
- **Fix of an existing bug**: when only a dependency used query parameters, the generated code did not declare the query string variable `qs`, and Mojo failed to compile (found with the new sample).
- **Refused**: using `exc.detail` other than as a dict value (comparing, concatenating, ...; it holds JSON text, so the meaning would change), `str(exc)`, and any use of `request`.
- **Measured**: **all 32 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_httpexc` (8 requests) and `api_httpexc2` (4 requests), compared with the real FastAPI 0.166.0 output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (refusal tests added). RMojo itself is unchanged.
- Next: `yield` dependencies.

## 2026-12-11 追記(35): `yield` の依存性 / `yield` dependencies
**日本語**:
- `fastapi2mojo.py`: `def d(...) -> Iterator[T]`(`collections.abc`/`typing`)または `-> Generator[T, None, None]` で、**最後の文が `yield 値` 1つ**の依存性に対応。`yield` の値が依存性の値になり、その前の `raise HTTPException` も通常の依存性と同じく応答になる。
- **拒否(正直な限界)**: `yield` の後の処理(`try/finally` での後片付けを含む)。FastAPI は後片付けを応答の後に実行し、ここで比べている応答には現れないため、その意味(資源の解放など)を Mojo 側で守る形がまだ無い。`yield` が2つ以上、`Iterator`/`Generator` 以外の注釈も拒否。
- **実測**: 見本 `api_deps` に `yield` の依存性2つ(`Iterator[str]` で 423 を返す形、`Generator[int, None, None]`)と4要求を足し、**全32見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(本物の FastAPI 0.166.0 の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(拒否の試験を追加)。RMojo 本体は変更なし。
- これで依頼の4項目(Header/Cookie、`%XX` の ASCII 以外、HTTPException ハンドラーの上書き、`yield` の依存性)を終えた。残り: `yield` の後片付け、不正な UTF-8 の `%XX`(U+FFFD)、`RequestValidationError` のハンドラー、欄を持つ例外クラス。
**English**:
- `fastapi2mojo.py`: dependencies declared `-> Iterator[T]` (`collections.abc`/`typing`) or `-> Generator[T, None, None]` whose **last statement is a single `yield value`** are supported. The yielded value is the dependency's value, and a `raise HTTPException` before it becomes the response, as with ordinary dependencies.
- **Refused (an honest limit)**: anything after the `yield`, including `try/finally` cleanup. FastAPI runs cleanup after the response, so it never shows in the responses compared here, and there is no Mojo-side form yet that keeps its meaning (releasing resources and so on). Several `yield`s and annotations other than `Iterator`/`Generator` are refused too.
- **Measured**: the `api_deps` sample gained two `yield` dependencies (an `Iterator[str]` that can answer 423, and a `Generator[int, None, None]`) and 4 requests; **all 32 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo** (compared with the real FastAPI 0.166.0 output). `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (refusal tests added). RMojo itself is unchanged.
- This completes the four requested items (Header/Cookie, non-ASCII `%XX`, overriding the HTTPException handler, `yield` dependencies). Remaining: cleanup after `yield`, invalid UTF-8 in `%XX` (U+FFFD), a `RequestValidationError` handler, exception classes with fields.

## 2026-12-11 追記(36): 不正な UTF-8 の U+FFFD、`RequestValidationError` ハンドラー、`yield` の後片付け / U+FFFD for invalid UTF-8, a `RequestValidationError` handler, cleanup after `yield`
**日本語**:
- **不正な UTF-8**: `%XX` の復号で、不正なバイト列を CPython の `errors="replace"` と同じ規則(最大の正しい前置部分ごとに U+FFFD 1つ、始まりにならないバイトは1バイトごと、2バイト目の範囲は先頭バイトで変わる)で U+FFFD にする(これまでは例外で止めていた)。見本 `api_params` に `a%FFb%C3`・途中で切れた漢字・サロゲート(`%ED%A0%80`)・冗長な表現(`%C0%AF`・`%E0%80%AF`)・U+10FFFF 超(`%F4%90…`)・パスの `%C3%28` を足し、本物の FastAPI と一致。
- **`RequestValidationError` ハンドラー**: `@app.exception_handler(RequestValidationError)` で 422 の代わりの応答(`JSONResponse(status_code=…, content=…)`)を返せる。経路・クエリ・ヘッダー・本文・依存性の引数の検証エラーと壊れた JSON のすべてが対象(FastAPI と同じ)。`exc.errors()` の中身は再現しないため、ハンドラーで `exc`・`request` を使う形は拒否。
- **`yield` の後片付け**: `…; yield v; 後の処理` と `…; try: yield v / finally: 後片付け; 後の処理` に対応。**FastAPI と同じ規則で実行**(本物の FastAPI 0.166.0 で実測): 成功時は依存性の新しい順に `finally` → 後の処理、経路の `HTTPException`・後の依存性の例外・検証エラー(422)のときは `finally` だけ。どれも応答がクライアントに届く前に動く。生成コードは依存性ごとに `d__finally`・`d__after` 関数を作り、経路の各 `return` の前で「始まった依存性」だけを呼ぶ。後片付けで使えるのは依存性の引数と `yield` した名前だけ(他のローカル変数・`raise`・`return`・`try` は拒否)。
- **実測**: 新しい見本 `api_invalid`(8要求)・`api_cleanup`(7要求、`print` の順序まで比較)を含む**全34見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(API の見本は本物の FastAPI の出力と比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功(試験を更新)。RMojo 本体は変更なし。
- 残り: 欄を持つ例外クラス、`exc.errors()` の再現、後片付けでのローカル変数。
**English**:
- **Invalid UTF-8**: `%XX` decoding now turns invalid bytes into U+FFFD by CPython's `errors="replace"` rule (one U+FFFD per maximal valid prefix, one per byte that cannot start a character, second-byte ranges depending on the lead byte) instead of raising. The `api_params` sample gained `a%FFb%C3`, a truncated kanji, a surrogate (`%ED%A0%80`), overlong forms (`%C0%AF`, `%E0%80%AF`), a code point above U+10FFFF (`%F4%90…`) and `%C3%28` in a path, all matching the real FastAPI.
- **`RequestValidationError` handler**: `@app.exception_handler(RequestValidationError)` can answer instead of 422 (`JSONResponse(status_code=…, content=…)`). It covers every validation error of path, query, header, body and dependency parameters, and malformed JSON, as FastAPI does. `exc.errors()` is not reproduced, so a handler using `exc` or `request` is refused.
- **Cleanup after `yield`**: `…; yield v; AFTER` and `…; try: yield v / finally: FIN; AFTER` are supported and **run by FastAPI's rules** (measured against the real FastAPI 0.166.0): on success, `FIN` then `AFTER`, newest dependency first; on a route `HTTPException`, a later dependency's exception or a validation error (422), only `FIN`. All of it runs before the response reaches the client. The generated code builds `d__finally` and `d__after` functions per dependency and calls them, for the dependencies that started, before every `return` of the route. Cleanup may use only the dependency's parameters and the yielded name (other locals, `raise`, `return` and `try` are refused).
- **Measured**: **all 34 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_invalid` (8 requests) and `api_cleanup` (7 requests, `print` order compared too); API samples are compared with the real FastAPI output. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped (tests updated). RMojo itself is unchanged.
- Remaining: exception classes with fields, reproducing `exc.errors()`, other locals in cleanup.

## 2026-12-11 追記(37): 欄つき例外、`exc.errors()`・422 本文の再現、後片付けでのローカル変数 / Exceptions with fields, reproducing `exc.errors()` and 422 bodies, locals in cleanup
**日本語**:
- **欄つき例外**: `class LowStock(ShopError): def __init__(self, item: str, left: int, price: float): super().__init__(f"…"); self.item = item …` に対応(引数は int/float/str/bool、`super().__init__(メッセージ)` で始まり、その後は `self.欄 = 引数` だけ)。`raise LowStock(name, qty - 1, price=2.5)` は位置・名前つきの引数を Python と同じく書いた順に評価する。ハンドラーでは `exc.item` などの欄と `str(exc)` を使える。生成コードはメッセージと欄の値を `chr(31)` で区切って目印つきの `Error` に入れ、ハンドラー側で `_xpart` で取り出す。欄つき例外を親にする例外は拒否。
- **`exc.errors()` と 422 本文**: 本文モデルの無いアプリでは、パス・クエリ・ヘッダー・Cookie・依存性の引数の検証エラーを、FastAPI と同じ `{"detail":[{"type","loc","msg","input"}…]}` で返す(`int_parsing`・`float_parsing`・`bool_parsing`・`missing`)。並びも実測どおり(依存性ごとに、その後に経路の引数。どちらも パス→クエリ→ヘッダー→Cookie の順)。`RequestValidationError` ハンドラーは `content` の辞書の値として `exc.errors()` を使える。本文モデルのあるアプリでの `exc.errors()` は拒否(本文の誤りの詳細は未再現。そのため本文モデルのあるアプリの 422 は従来どおり状態だけ比べる)。
- **後片付けのローカル変数**: `yield` の前に最上位で代入した int/float/str/bool のローカル変数を、後片付けで使える(依存性が `List[String]` の出力引数で値を渡す。RMojo は `mut` のスカラー引数を書き戻さないことを実測で見つけたため、この形にした)。リストなど他の型は拒否。
- **実測**: 新しい見本 `api_errors`(4要求、`exc.errors()`)と、欄つき例外2つを足した `api_handlers`、ローカル変数を使う `api_cleanup` を含む**全35見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(本物の FastAPI 0.166.0 と比較。本文モデルの無い API 見本は 422 の本文まで比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
- 未対応: 本文の検証エラーの詳細、`float` の `inf`/`nan`、ASCII 以外のヘッダー値。
**English**:
- **Exceptions with fields**: `class LowStock(ShopError): def __init__(self, item: str, left: int, price: float): super().__init__(f"…"); self.item = item …` is supported (int/float/str/bool parameters; it must start with `super().__init__(message)` followed only by `self.field = parameter`). `raise LowStock(name, qty - 1, price=2.5)` evaluates positional and keyword arguments in source order, as Python does. Handlers may use the fields (`exc.item` …) and `str(exc)`. The generated code packs the message and the field values, separated by `chr(31)`, into the marked `Error`, and the handler reads them back with `_xpart`. Deriving from an exception with fields is refused.
- **`exc.errors()` and 422 bodies**: in apps without body models, validation errors of path, query, header, cookie and dependency parameters are answered as FastAPI does, `{"detail":[{"type","loc","msg","input"}…]}` (`int_parsing`, `float_parsing`, `bool_parsing`, `missing`), in the measured order (per dependency, then the route's parameters, each path → query → header → cookie). A `RequestValidationError` handler may use `exc.errors()` as a value of its `content` dict. `exc.errors()` in an app with body models is refused (body error details are not reproduced, so 422 bodies of such apps are still compared by status only).
- **Locals in cleanup**: int/float/str/bool locals assigned at the top level before `yield` may be used in cleanup; the dependency hands them out through a `List[String]` output argument (measurement showed RMojo does not write back `mut` scalar arguments, hence this form). Other types such as lists are refused.
- **Measured**: **all 35 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_errors` (4 requests, `exc.errors()`), `api_handlers` with two exceptions with fields, and `api_cleanup` using locals; compared with the real FastAPI 0.166.0, with 422 bodies compared in full for API samples without body models. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.
- Not done: details of body validation errors, `inf`/`nan` floats, non-ASCII header values.

## 2026-12-11 追記(38): 本文の検証エラーの詳細、float の inf/nan、ASCII 以外のヘッダー / Body validation error details, inf/nan floats, non-ASCII headers
**日本語**:
- **本文の検証エラー**: 本文モデルのあるアプリでも、422 の本文を FastAPI と同じ `detail` の一覧で返す(パス・クエリ・ヘッダー・Cookie・依存性の誤りの後に本文の誤り)。実測した種類: `missing`(入力は欄を含むオブジェクト全体)、`int_parsing`・`int_from_float`・`int_type`、`float_parsing`・`float_type`、`string_type`、`bool_parsing`・`bool_type`(小数部のある数は `bool_type`)、`list_type` とリスト要素(`loc` に添字)、入れ子のモデルの `missing`・`model_attributes_type`、本文が無い(`["body"]` の `missing`)・オブジェクト以外。`input` は Python の `json.dumps` と同じ形に書き直す(空白を詰め、`1e2` → `100.0`、`-0` → `0`、ASCII 以外はそのまま)。`exc.errors()` も本文モデルのあるアプリで使える。
- **未対応(正直な限界)**: 壊れた JSON(`json_invalid`)は Python の `json` のエラー文と位置を再現しないため、両側とも `422 !json_invalid` という種類だけで比べる。重複したキー、2^53 を超える整数の欄も未対応。
- **float の inf/nan**: パス・クエリ・ヘッダーと本文の文字列で `inf`・`-Infinity`・`nan`・`" INF "`・`in_f` などを pydantic と同じく受け、本文の生の `Infinity`・`-Infinity`・`NaN`・`1e400` も受ける。応答に inf/nan が入ると FastAPI は JSON にできず `500 Internal Server Error` になるので、生成コードも同じ応答を返す(422 の `input` に inf が入る場合も 500。実測どおり)。比較側は TestClient の `raise_server_exceptions=False` で 500 も応答として記録する。
- **ASCII 以外のヘッダー**: Starlette はヘッダーのバイト列を latin-1 として読む(`café` は `cafÃ©`)。生成コードも同じに読む(`_latin1`)。比較側は値を UTF-8 のバイト列で送る(httpx は ASCII 以外の文字列を送れないため)。実 Mojo が文字の途中で切って異常終了していた原因(`_find` が1バイトずつ文字列を切っていた)も、バイトで比べる形に直した。
- **実測**: 新しい見本 `api_bodyerr`(20要求)・`api_inf`(19要求)・`api_hdr`(3要求)を含む**全38見本が、実 Mojo(WSL Mojo 1.2.0)と RMojo の両方で MATCH**(本物の FastAPI 0.166.0 と比較。422 の本文もすべて比較)。`test_py2mojo.py` は WSL 3.12 で全件成功、Windows 3.14 ではゴールデン1件を飛ばして成功。RMojo 本体は変更なし。
**English**:
- **Body validation errors**: apps with body models now answer 422 with FastAPI's `detail` list too (body errors after path, query, header, cookie and dependency errors). Measured kinds: `missing` (input is the whole enclosing object), `int_parsing`, `int_from_float`, `int_type`, `float_parsing`, `float_type`, `string_type`, `bool_parsing`, `bool_type` (numbers with a fraction give `bool_type`), `list_type` and list items (index in `loc`), `missing` and `model_attributes_type` for nested models, a missing body (`missing` at `["body"]`) and non-object bodies. `input` is rewritten as Python's `json.dumps` would write it (compact, `1e2` → `100.0`, `-0` → `0`, non-ASCII kept). `exc.errors()` works in apps with body models as well.
- **Not done (honest limits)**: malformed JSON (`json_invalid`): Python's `json` error text and position are not reproduced, so both sides compare only the kind, `422 !json_invalid`. Duplicate keys and int fields above 2^53 are not handled.
- **inf/nan floats**: path, query, header and quoted body values accept `inf`, `-Infinity`, `nan`, `" INF "`, `in_f` and so on, as pydantic does, and raw body `Infinity`, `-Infinity`, `NaN` and `1e400` are accepted too. FastAPI cannot render inf/nan as JSON and answers `500 Internal Server Error`; the generated code does the same (also when a 422 `input` would contain inf, as measured). The reference uses TestClient's `raise_server_exceptions=False` so a 500 is recorded as a response.
- **Non-ASCII headers**: Starlette reads header bytes as latin-1 (`café` becomes `cafÃ©`), and so does the generated code (`_latin1`). The reference sends values as UTF-8 bytes (httpx refuses non-ASCII str). The real-Mojo crash (a text slice ending inside a character) came from `_find` slicing one byte at a time; it now compares bytes.
- **Measured**: **all 38 samples MATCH on both real Mojo (WSL, Mojo 1.2.0) and RMojo**, including the new `api_bodyerr` (20 requests), `api_inf` (19) and `api_hdr` (3); compared with the real FastAPI 0.166.0, 422 bodies included everywhere. `test_py2mojo.py` passes fully under WSL 3.12, and under Windows 3.14 with one golden test skipped. RMojo itself is unchanged.

## 2026-12-11 追記: 重複キーと \u 表記キー / Duplicate and escaped JSON keys
日本語: fastapi2mojo で、\u 表記のキーを認識し、重複キーは最初の位置・最後の値にした(本物の FastAPI と同じ)。見本 api_dupkey を追加。実測: 全39本が実 Mojo と RMojo(release を作り直し)の両方で一致、変換器テスト13件成功。次: json_invalid の文言、2^53 を超える整数。
English: fastapi2mojo matches escaped keys and keeps duplicate keys at their first position with the last value, like FastAPI (api_dupkey). Measured: all 39 samples match on both real Mojo and a rebuilt RMojo; 13 converter tests pass. Next: json_invalid wording, ints above 2^53.
再開 / Resume: aon-co-jp/RMojo の PORTING.md 末尾の「次」を確認なしで進める。実測してから完了、秘密は書かない、新RESTなし、返答は日本語のみ。 / Continue the next items at the end of RMojo PORTING.md; verify before done.

## 2026-12-12 追記: json_invalid の詳細(エラー文と文字位置) / json_invalid detail
日本語: fastapi2mojo が、壊れた JSON の 422 を本物の FastAPI と同じ詳細(Python json のエラー文と文字位置、BOM 付きも)で返す。見本 api_badjson(25件)を追加。実測: 実 Mojo で全40本一致、RMojo(rmojo run)も40本一致、単体13件成功。未確認: 2^53 超の整数。
English: fastapi2mojo now answers malformed JSON with FastAPI's exact 422 detail (Python json message and character position, BOM handled); sample api_badjson (25 requests) added. Measured: 40/40 match on real Mojo and on RMojo, 13 unit tests pass. Unverified: integers above 2^53.
再開 / Resume: aon-co-jp/RMojo の PORTING.md 末尾を読み、2^53 超の整数や他言語変換を確認なしで進める。実測してから完了、秘密なし、新RESTなし、日本語のみ。

## 2026-12-12 追記: 64ビットを超える整数の調査 / Integers beyond 64 bits (measured limit)
日本語: 実 FastAPI は Python の多倍長整数で答える(例 /n/4611686018427387904 の twice=9223372036854775808、20桁超の値も可)。Mojo の Int は64ビットで、2倍の桁あふれは -9223372036854775808 に回り、9223372036854775808 の解析は例外になる(実測)。再現には多倍長整数の実装が要るため未対応=既知の制限(見本は追加せず)。次は多倍長整数の最小実装(加減乗・文字列変換)か、範囲外の入力を 422/明示エラーで拒否する案。
English: Real FastAPI answers with Python big integers (e.g. twice=9223372036854775808, even 30-digit values). Mojo's Int is 64-bit: doubling wraps to -9223372036854775808 and parsing 9223372036854775808 raises (measured). Matching needs a big-integer implementation, so this is a known limit (no sample added). Next: a minimal big-int (add/sub/mul/to-string) or explicit rejection of out-of-range input.
再開 / Resume: RMojo の PORTING.md 末尾を読み、多倍長整数か他言語変換を確認なしで進める。実測してから完了、秘密なし、新RESTなし、日本語のみ。

## 2026-12-16 追記: 2^53 を超える整数の欄(64ビットの範囲内) / Int fields above 2^53 (within 64 bits)
日本語: fastapi2mojo の int 欄を pydantic の実測に合わせた。(1) 文字列は符号と数字(桁の間の `_` は1つずつ)と `.000…` だけを受け、桁をそのまま使う(`"9007199254740993.0"` は丸めない。`"1e2"`・`"1."`・`".0"`・`"1.0_0"` は `int_parsing`)。(2) JSON の小数は整数値で |f| < 2^63 なら受ける(`1e17` は 200)。2^63 以上は `int_parsing_size`、`NaN`・`Infinity` は `finite_number`。(3) RMojo 本体の `int()` が 9.2e18 以上の小数を拒否していたのを、64ビット整数の全範囲に直した。実測: 見本 `api_jsonerr` を追加し、実 Mojo と RMojo で全41見本が本物の FastAPI と一致、変換器テスト13件と `cargo test -p rmojo` は成功(ワークスペース全体の `cargo test` は兄弟クレート `open-cpu` のリンクエラー 1104 で未確認)。64ビットを超える整数は引き続き未対応。
English: int fields in fastapi2mojo now follow measured pydantic behavior. (1) Strings accept only a sign, digits (single `_` between digits) and a `.000…` tail, and keep the exact digits (`"9007199254740993.0"` is not rounded; `"1e2"`, `"1."`, `".0"`, `"1.0_0"` give `int_parsing`). (2) JSON floats with an integral value are accepted when |f| < 2^63 (`1e17` is 200); 2^63 and above give `int_parsing_size`, and `NaN`/`Infinity` give `finite_number`. (3) RMojo's `int()` rejected floats of 9.2e18 and above; it now covers the whole 64-bit range. Measured: sample `api_jsonerr` added; all 41 samples match real FastAPI on real Mojo and RMojo; 13 converter tests and `cargo test -p rmojo` pass (a workspace-wide `cargo test` is unverified: link error 1104 in the sibling crate `open-cpu`). Integers beyond 64 bits are still unsupported.

## 2026-12-16 / Compatibility checks / 互換性検証

The native interpreter links RFaRea from a pinned Git commit. Five tests pass on Windows, covering RFastAPI and RFaRea including aliases, text escaping and grid bounds.

ネイティブインタープリターから固定した Git コミットの RFaRea を利用します。Windows で RFastAPI と RFaRea の別名、文字列のエスケープ、グリッドの境界値など5件が合格しました。

~~~sh
cargo test --locked --test native_module
~~~

## 2026-12-16 / Work paused / 作業停止時点の記録

At `e7a52fb`, all five native module tests passed with the Git dependency on RFaRea `970e19e`, including RFastAPI calls, escaped text and invalid grid coordinates.

`e7a52fb` で RFaRea `970e19e` を Git から参照し、RFastAPI 呼び出し、文字列のエスケープ、グリッドの範囲外入力を含むネイティブモジュールのテスト5件が合格しました。

Verify `../open-cpu` after relocation and rerun the locked native module tests.

移行後は `../open-cpu` の参照先を確認し、ロックファイルを固定してネイティブモジュールを再検証します。

## 2026-12-16 / Verification on drive F / F ドライブでの再検証

All five native module tests passed on F with the locked dependencies, including the sibling open-cpu checkout.

F ドライブで隣接する open-cpu と固定済み依存を使い、ネイティブモジュールのテスト5件が合格しました。

Keep the relative path to open-cpu when moving the checkout.

作業ツリー移行時も open-cpu の相対位置を維持します。

~~~sh
cargo test --locked --test native_module
~~~

## 2026-12-17 / Android device check

The Android ARM64 interpreter was built with the NDK and launched on Android 15 (API 35). The device printed RMojo 0.4.4.

NDK で Android ARM64 インタープリターをビルドし、Android 15（API 35）実機で起動しました。端末上で RMojo 0.4.4 のバージョン表示を確認しました。

~~~sh
cargo build --locked --target aarch64-linux-android
~~~

## RMojo — migration checklist / 移行時の確認

Android 15 on ARM64 displayed RMojo 0.4.4. Run a small program on the device before relying on interpreter behavior.

Android 15 の ARM64 実機で RMojo 0.4.4 の表示を確認済みです。処理系の動作確認には実機で短いプログラムも実行します。

Record the revision, environment, expected and actual results. / 対象コミット、環境、期待値、実測値を記録します。

## RMojo — proposed migration trial / 移行試験案

Compare a Python-style RMojo caller with a Mojo caller using the same typed request fixture. Keep browser rendering outside the native binding.

Record the Windows ABI and compare byte lengths, error codes and ownership on both sides.

Python 風の RMojo と Mojo から同じ型付きリクエスト例を渡して比較します。ブラウザー描画はネイティブ連携から分離します。

Windows の ABI を記録し、双方のバイト長、エラーコード、所有権を照合します。

[Reaxt](https://github.com/aon-co-jp/Reaxt/blob/main/HYBRID.md) · [Rnpm](https://github.com/aon-co-jp/Rnpm) · [RStd](https://github.com/aon-co-jp/RStd/blob/main/MEMORY.md)

## Open choice / 未決の選択肢

An interpreter can shorten edit cycles but diverge from native behavior. Native rebuilds give target fidelity at a time cost.

インタープリターは編集サイクルを短縮できる一方、ネイティブ版と挙動がずれる可能性があります。再ビルドは実機に近い分、時間がかかります。

**Trial proposal / 試行案**

Trial interpreted previews only when outputs match native fixtures. Measure save-to-preview time and repeat release checks natively.

ネイティブ版と出力が一致する場合だけ解釈実行のプレビューを試します。保存から表示までを測り、配布前はネイティブ版で再検証します。

Record the baseline, identical input, observed difference and reversal condition. / 基準構成、共通入力、実測差、元に戻す条件を記録します。

## VersionLessAPI migration / 移行手順

### 日本語
1. 変更対象と現行利用者を調査し、追加項目の互換性を検査します。
2. 任意フィールド・別名・新しい操作を先に追加し、既存の呼び出しを保ちます。
3. テストとスキーマ互換性検査を実施し、非推奨項目の利用状況を計測します。
4. 利用ゼロと移行手順を確認した後に限り、削除を別変更として提案します。

### English
1. Identify affected contracts and consumers, then check compatibility for proposed additions.
2. Add optional fields, aliases or operations first while preserving existing callers.
3. Run tests and schema compatibility checks, and measure use of deprecated contracts.
4. Propose removal separately, only after confirming zero usage and a documented migration path.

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

実行前に `--read-file PATH` で渡したファイルだけを読み込みます。複数指定できます。`read_utf8_or_ascii(path)` には同じ表記のパスを渡してください。未指定なら `PermissionError`、指定したファイルを読めなければ空文字列です。UTF-8 が不正な場合はファイル全体で非 ASCII バイトを1つずつ `?` に置換します。内容は起動時点のものです。全体をメモリに読み込むため、信頼できる小さな通常ファイルを指定してください。

Repeat `--read-file PATH` to supply file snapshots before execution. Pass the exact same path spelling to `read_utf8_or_ascii(path)`. An unlisted path raises `PermissionError`. An unreadable listed file yields an empty string. Invalid UTF-8 replaces every non-ASCII byte in the entire file with `?`. Use small, trusted regular files because the CLI loads each snapshot into memory at startup.

```mojo
# example.mojo
def main() raises:
    print(read_utf8_or_ascii("sample.txt"))
```

```bash
rmojo run --read-file sample.txt example.mojo
```

## pl2pl / write_text_file

実行時に `--write-file PATH` を出力ファイルごとに指定します。`write_text_file(base, rel, text)` は結合後のパスと指定が一致するときだけ親フォルダーを作り、UTF-8 で上書きします。信頼できる出力先を選んでください。シンボリックリンクは通常の OS の規則に従います。`--read-file` は起動時の内容を維持します。

Pass `--write-file PATH` for each output file. When the joined path matches a listed path, `write_text_file(base, rel, text)` creates parent directories and overwrites the file in UTF-8. Choose trusted destinations. Normal OS symlink rules apply. Inputs supplied with `--read-file` retain their startup contents.

```mojo
# save.mojo
def main() raises:
    write_text_file("out", "message.txt", "Hello")
```

```bash
rmojo run --write-file out/message.txt save.mojo
```

## 2026-12-25 auto-repair の修正

- 原因: 対象の実行がまだ進行中のまま `gh run rerun --failed` を呼び、"already running" で失敗 (run 51704134463)。
- 修正: 対象ごとの `concurrency`、完了を待ってから再実行、再実行が拒否されても他で再実行済みなら続行。
- 確認: ステップのスクリプトを偽の `gh` で 3 通り実行して成功。GitHub Actions 上での実走は未確認。

## 2026-12-25 auto-repair fix

- Cause: `gh run rerun --failed` was called while the target run was still in progress and failed with "already running" (run 51704134463).
- Fix: per-target `concurrency`, wait for completion before re-running, and carry on if a refused re-run was already started elsewhere.
- Checked: the step script passed 3 scenarios against a fake `gh`. Not yet exercised on GitHub Actions.

### 2026-12-25 実機確認 (4338569)

- build (run 51728196462)、FreeBSD (51728725153、テスト24件成功)、updater-e2e (51728728932、0.0.1 → 0.4.4) は成功。
- auto-repair: 成功した実行が対象なら "Nothing to repair." (51728732586)。進行中の build が対象なら完了まで待ってから同じ結果 (51728840796)。
- 未確認: 再実行・issue 作成の分岐は実機では起こせず、偽の `gh` での確認のみ。

### 2026-12-25 verification on GitHub Actions (4338569)

- build (run 51728196462), FreeBSD (51728725153, 24 tests passed) and updater-e2e (51728728932, 0.0.1 → 0.4.4) succeeded.
- auto-repair: reports "Nothing to repair." for a successful run (51728732586). For a build still in progress it waited for completion and reported the same (51728840796).
- Not verified: the re-run and issue-creation branches cannot be forced on real Actions; they are covered only by the fake-`gh` tests.

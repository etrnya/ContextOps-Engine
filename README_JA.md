# ContextOps Engine: AI-Nativeなコンテキスト運用と意思決定ガバナンスフレームワーク 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **AIエージェントがチームの主要な開発者になるとき、最大の課題は「プロンプトをどう書くか」ではなく、「AIの動作とメモリをいかに管理し、コンテキストの汚染を防ぐか」になります。**

`ContextOps Engine`は、AI協調開発のためのオープンソースの**コンテキスト運用（Context Operations）＆ガバナンスフレームワーク**です。CursorやClaude CodeなどのAIツールにローカルな「コンテキストフィルタリング」、「メモリ管理」、「実行ガードレール」を提供し、AI開発で頻出する**トークンの急増、コンテキストの切断、知識の汚染（古いドキュメントによる誤導）、コマンド実行の無限ループ**といった問題を解決します。

---

## 🏗️ 1. 4層のコンテキスト運用アーキテクチャ (4-Layer ContextOps)

知識管理が過度に複雑になるのを防ぐため、本フレームワークはコンテキストフローのガバナンスを4つのコアレイヤーに集約しています。

* **1. Reasoning Layer (推論層)**: スマートなモデルルーティング。タスクの難易度に基づいてモデルを分流し（例：簡単なタスクは低コストのGemini Flashへ、複雑なリファクタリングはClaude Sonnetへ）、APIコストを根本から制御します。
* **2. Retrieval Layer (検索層)**: **RAG**と**CodeGraph**ローカルデータベースを統合し、不要なファイルの読み込みを回避します。無関係なファイルを99%削減することは、コマンド出力を80%圧縮することよりもはるかに価値があります。
* **3. Knowledge Layer (知識層)**: **Project Memory**（シングルエントリーポイント）と**Decision Graph**（意思決定グラフ）を導入し、AIに長期的な決定背景を与えることで、同じ意思決定を何度も分析し直すことを防ぎます。
* **4. Execution Layer (実行層)**: 無限ループを防止する安全回路（**Token Shield**）と、**RTK**によるターミナル出力ログのセマンティック圧縮を提供します。

---

## 🛠️ 2. ツールチェーンの統合とワークフロー

ContextOps Engineは、複数のツールをシームレスに連携させて自動化された防衛線を構築します。

```mermaid
graph TD
    Request[人間/エージェントの開発リクエスト] --> Shield[Execution: shield.py]
    Shield -- 1. サーキットブレーカーとタイムアウトの確認 --> Run[コマンドの実行]
    Run -- 2. rtk.exeによるログの圧縮 --> Output[圧縮されたクリーンな出力]
    Shield -- 3. --raw による圧縮バイパスのサポート --> Output
    
    Commit[Commit / Submit Gate] --> Gate[pre_commit_gate.py]
    Gate -- 1. codegraph affected の呼び出し --> Test[影響のあるテストのみ実行]
    Gate -- 2. check_ddd_rules.py の呼び出し --> DDD[レイヤー依存関係の検査]
    DDD -- codegraph.db (SQLite) のクエリ --> Graph[依存関係グラフ]
```

### コアスクリプトの説明：
* **`shield/shield.py` (実行期安全弁)**: コマンド実行をインターセプトし、タイムアウト保護、ログ切り詰め、および繰り返し失敗するコマンドのサーキットブレーカーを提供します。同時に、`rtk.exe`を介してログ出力を自動的にセマンティック圧縮します。`shield --raw`による無損失の生ログ出力にも対応しています。
* **`core/check_ddd_rules.py` (DDDアーキテクチャ監査)**: CodeGraphが構築したSQLiteデータベースを使用して、インポート関係を静的に分析します。Presentation層がInfrastructure層（例：Server Actionsをバイパスして直接Supabaseを呼び出すなど）を直接インポートした場合、違反を検出します。
* **`core/pre_commit_gate.py` (コミットゲート)**: Gitコミット前にトリガーされ、CodeGraphを使用して変更ファイルの依存関係を分析し、影響を受けるテストのみを実行します。

---

## 🧠 3. 意思決定グラフと客観的信頼度レベル

### 3.1 意思決定グラフ (Decision Graph)
`templates/adr_template.md`では、意思決定に`supersedes`、`replaces`、`trade_offs`といったメタデータを付与します。プロジェクトの要求が「コスト効率」から「推論品質」にシフトした際、AIは意思決定グラフを遡って影響を受ける決定を自動的に再評価できます。

### 3.2 客観的な信頼度レベル (Discrete Confidence Levels)
主観的に膨張しがちな数値スコア（例：`0.99`）を廃止し、客観的なファクトに基づく離散的な検証レベルを採用しています：
* **`PRODUCTION`**: 本番環境で稼働実績あり（客観的事実）。
* **`VALIDATED`**: 自動化されたテストまたは手動テストによって検証済み。
* **`EXPERIMENTAL`**: まだ十分に検証されていない実験的なアイデア。

---

## 📥 4. インストールと設定

### 1. サードパーティ製バイナリのインストール
本プロジェクトは、以下の外部ツールに依存しています：
* **CodeGraph**: ローカルコード依存関係解析用。
  - リポジトリ：[colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)
  - インストール：`npm install -g codegraph`
* **RTK (Rust Token Killer)**: ログ出力トークン圧縮用。
  - リポジトリ：[rtk-ai/rtk](https://github.com/rtk-ai/rtk)
  - インストール：GitHubのReleasesページからシステムに対応するバイナリをダウンロードし（Windowsの場合は`rtk-x86_64-pc-windows-msvc.zip`）、解凍して`rtk.exe`を`ContextOps-Engine/shield/`に配置するか、PATHに追加します。

### 2. デプロイ
1. `core/`、`shield/`、`templates/` ディレクトリをプロジェクトのルートにコピーします。
2. `shield/shield.bat`のあるパスをシステム環境変数に追加することで、任意のターミナルから`shield`コマンドを使用できます。
3. `core/pre_commit_gate.py`をGitフックまたはCIパイプラインに設定します。

---

## 👥 5. ライセンスと著作権表示 (Credits)

本プロジェクトは **MIT License** でライセンスされています。サードパーティ製ツールの著作権詳細およびライセンス情報については、[CREDITS.md](CREDITS.md) を参照してください。

*ContextOpsを支える素晴らしいオープンソースプロジェクトに感謝します：*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

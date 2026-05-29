# ContextOps Engine: AI-Nativeなコンテキスト運用と意思決定ガバナンスフレームワーク 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **AIエージェントがチーム의 주요 개발자가 될 때, 가장 큰 과제는 "프롬프트를 어떻게 작성할 것인가"가 아니라, "AI의 동작과 메모리를 어떻게 관리하여 컨텍스트 오염을 방지할 것인가"입니다.**

`ContextOps Engine`は、AI協調開発のためのオープンソースの**コンテキスト運用（Context Operations）＆ガバナンスフレームワーク**です。CursorやClaude CodeなどのAIツールにローカルな「コンテキストフィルタリング」、「メモリ管理」、「実行ガードレール」を提供し、AI開発で頻出する**トークンの急増、コンテキストの切断、知識の汚染（古いドキュメントによる誤導）、コマンド実行の無限ループ**といった問題を解決します。

本フレームワークは、作者が以前に開発した2つのコアモジュールである**[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS コア)**と**`Agent-Token-Shield` (コマンド実行ガードレール)**を統合および拡張し、高スループットかつ安全なコンテキスト運用システムへとシームレスに進化させたものです。

---

## 🏗️ 1. 4層のコンテキスト運用アーキテクチャ (4-Layer ContextOps)

知識管理が過度に複雑になるのを防ぐため、本フレームワークはコンテキストフローのガバナンスを4つのコアレイヤーに集約しています。

* **1. Reasoning Layer (推論層)**: スマートなモデルルーティング。**[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS)** コアをベースに、タスクの難易度に基づいてモデルを分流し（例：簡単なタスクは低コストのGemini Flashへ、複雑なリファクタリングはClaude Sonnetへ）、APIコストを根本から制御します。
* **2. Retrieval Layer (検索層)**: **RAG**と**CodeGraph**ローカルデータベースを統合し、不要なファイルの読み込みを回避します。無関係なファイルを99%削減することは、コマンド出力を80%圧縮することよりもはるかに価値があります。
* **3. Knowledge Layer (知識層)**: **Project Memory**（シングルエントリーポイント）と**Decision Graph**（意思決定グラフ）を導入し、AIに長期的な決定背景を与えることで、同じ意思決定を何度も分析し直すことを防ぎます。
* **4. Execution Layer (実行層)**: **Agent-Token-Shield**をベースに無限ループ防止安全回路を実装し、**RTK**によるログ出力のセマンティック圧縮をShieldの基礎部分に組み込みました。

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
* **`shield/shield.py` (実行期安全弁)**: `Agent-Token-Shield`から統合。コマンド実行をインターセプトし、タイムアウト保護、ログ切り詰め、および繰り返し失敗するコマンドのサーキットブレーカーを提供します。同時に、`rtk.exe`を介してログ出力を自動的にセマンティック圧縮します。`shield --raw`による無損失の生ログ出力にも対応しています。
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

## 📥 4. インストールおよびセットアップ詳細ガイド

以下のステップに従って、プロジェクト環境に ContextOps エンジンおよびベースとなるモジュールをデプロイしてください。

### ステップ 1: 外部バイナリのダウンロードとインストール
ローカル解析およびトークン圧縮のための外部ツールを事前にインストールします：
1. **CodeGraph** (セマンティックグラフインデクサー)：
   * システムに [Node.js](https://nodejs.org/) がインストールされていることを確認してください（v18以上推奨）。
   * ターミナルでグローバルインストールを実行します：
     ```bash
     npm install -g codegraph
     ```
2. **RTK (Rust Token Killer)** (コマンドライン圧縮器)：
   * [RTK Releases ページ](https://github.com/rtk-ai/rtk/releases) から最新バージョンをダウンロードします。
   * **Windows ユーザー**：`rtk-x86_64-pc-windows-msvc.zip` をダウンロードし、`rtk.exe` を解凍します。
   * **macOS / Linux ユーザー**：対応する tarball をダウンロードし、`rtk` 実行ファイルを解凍します。

### ステップ 2: model-hub-agent (Agent OS コア) のデプロイ
[model-hub-agent](https://github.com/etrnya/model-hub-agent) は **Reasoning Layer (推論層)** のスマートルーティングと流量監視を担当します：
1. プロジェクトのリポジトリをクローンします：
   ```bash
   git clone https://github.com/etrnya/model-hub-agent.git
   ```
2. ディレクトリに移動し、Python依存関係をインストールします：
   ```bash
   cd model-hub-agent
   pip install -r requirements.txt
   ```
3. ローカルのディスパッチデーモンを起動します：
   ```bash
   python main.py
   ```
   *(デフォルトでは、`http://localhost:8000` でOpenAI互換のAPIゲートウェイがローカルにホストされます)*
4. **IDE (Cursorなど) との統合**：IDEのAPIベースURL設定を `http://localhost:8000/v1` に変更することで、Agent OS経由でモデルのリクエストをルーティングし、アクティブなトークンコストをリアルタイムで監視できます。

### ステップ 3: Agent-Token-Shield (コマンドガードレール) のデプロイ
`Agent-Token-Shield` は、このリポジトリの `shield/` フォルダにプリパッケージされています：
1. このリポジトリから `core/`、`shield/`、および `templates/` ディレクトリを対象プロジェクトのルートフォルダにコピーします。
2. ダウンロードした `rtk.exe` (または `rtk`) バイナリを、プロジェクト内の `shield/` フォルダに直接配置します。
3. `shield/shield_config.json` を編集して、セキュリティ制限（タイムアウト設定、ループ判定しきい値、類似度制限など）をカスタマイズします。

### ステップ 4: 環境変数 PATH およびコマンドエイリアスの設定 (Shield)
人間または AI エージェントが任意のディレクトリから `shield` プロキシコマンドを実行できるように設定します：

* **Windows の場合**：
  1. `Win + R` を押し、`sysdm.cpl` と入力して「システムプロパティ」を開きます。
  2. **詳細設定** タブを選択し、**環境変数** をクリックします。
  3. ユーザー変数またはシステム変数の `Path` を選択し、**編集** をクリックします。
  4. **新規** をクリックし、プロジェクト内の `shield\` ディレクトリの **絶対パス** を追加します（例: `D:\projects\my-app\shield\`）。
  5. 保存してターミナル（CMD または PowerShell）を再起動します。
* **macOS / Linux の場合**：
  1. スクリプトを実行可能にします：
     ```bash
     chmod +x shield/shield.py
     ```
  2. `~/.bashrc` または `~/.zshrc` にエイリアスを追加します：
     ```bash
     alias shield="python $(pwd)/shield/shield.py"
     ```
  3. `source ~/.zshrc` を実行して変更を適用します。

### ステップ 5: 対象プロジェクトでの CodeGraph の初期化
1. 対象プロジェクトのルートディレクトリで、SQLiteインデックスデータベースを初期化します：
   ```bash
   codegraph init
   ```
   これにより、プロジェクトルートに `.codegraph/` フォルダが作成されます。
2. 初回のインデックス同期を実行します：
   ```bash
   codegraph sync
   ```

### ステップ 6: pre-commit フックの構成
Git コミット前に DDD ルールを適用し、テストを実行するように構成します：
1. プロジェクトルート内の非表示フォルダ `.git/hooks/` に移動します。
2. `pre-commit` という名前のファイルを作成または編集します（拡張子なし）。
3. OS に応じて以下のコマンドを書き込みます：
   * **macOS / Linux の場合**：
     ```bash
     #!/bin/sh
     python core/pre_commit_gate.py
     ```
     `chmod +x .git/hooks/pre-commit` を実行して実行権限を付与します。
   * **Windows の場合**：
     ```bat
     @echo off
     python core/pre_commit_gate.py
     ```

---

## ⚖️ 5. コンテキスト運用の制限境界

1. **唯一の入り口 (Single Entry Point) vs 唯一の真実のソース**: `project_memory.yaml` **は真実のソースではありません**。AIが「現在何を信じているか」を理解するための単一の入り口にすぎません。実際のソースコード、Git履歴、DBスキーマが絶対的な真実のソースです。
2. **メタデータ予算**: 「新しい知識項目に対するメンテナンスオーバーヘッドは60秒以内」という厳格なルール。軽量さを保つため、`status` と `last_verified` のみが必要です。
3. **楽観的コンテキスト管理**: 悲観的ロックをバージョン比較に置き換えます。提出時にバージョンの不一致をチェックし、複数エージェント開発の妨げを防ぎます。

---

## 👥 6. ライセンスと著作権表示 (Credits)

本プロジェクトは **MIT License** でライセンスされています。サードパーティ製ツールの著作権詳細およびライセンス情報については、[CREDITS.md](CREDITS.md) を参照してください。

*ContextOpsを支える素晴らしいオープンソースプロジェクトに感謝します：*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

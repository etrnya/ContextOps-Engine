# ContextOps Engine: AI-Native 脈絡運維與決策治理系統 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **當 AI 代理人成為團隊的主要開發戰力時，研發面臨的最大挑戰不再是「怎麼寫 Prompt」，而是「如何治理 AI 的行為與記憶，防範脈絡污染」。**

`ContextOps Engine` 是一套開源的 **AI 協同開發脈絡運維與治理架構**。它為 Cursor、Claude Code 等 AI 協同工具提供本機端的「脈絡過濾」、「記憶管理」與「指令防禦」功能，解決 AI 開發中常見的 **Token 暴花、脈絡不連續、知識污染（過期文檔誤導）與無效死循環**問題。

本框架整合並擴充了作者先前開發的兩大核心底座：**[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS 核心)** 與 **`Agent-Token-Shield` (指令安全閥)**，使其無縫演進為高吞吐、高安全性的脈絡運維體系。

---

## 🏗️ 1. 四層脈絡收斂架構 (4-Layer ContextOps Architecture)

為了防止知識系統過度複雜，本框架將整個協作脈絡流動治理收斂為四個核心分層：

* **1. Reasoning Layer (推理層)**: 智慧模型路由。整合並基於 **[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS)** 核心，依據任務難度分流（如簡單任務分流給低成本 Flash，複雜重構才調用進階 Sonnet），其動態 TokenMonitor 能即時監控對話流量與費率，從源頭控制 API 成本。
* **2. Retrieval Layer (檢索層)**: 整合 **RAG** 與 **CodeGraph** 本地圖譜，避免載入無關檔案。少載入 99% 的無關文件，遠比壓縮 80% 的執行輸出更有價值。
* **3. Knowledge Layer (知識層)**: 導入 **Project Memory**（單一入口點）與 **Decision Graph**（決策圖譜），賦予 AI 長期決策背景，拒絕反覆挑戰歷史選型。
* **4. Execution Layer (執行層)**: 整合並升級 **`Agent-Token-Shield`** 實現安全熔斷與防無限死循環，並將終端日誌智慧壓縮器 **`RTK`** 透明整合進 Shield 底層，實現命令輸出的自動化語意壓縮。

---

## 🛠️ 2. 工具鏈整合與運作機制 (Toolchain Integration)

ContextOps Engine 將多個工具無縫串聯成一條自動化防線：

```mermaid
graph TD
    Request[人類/代理人開發請求] --> Shield[Execution: shield.py]
    Shield -- 1. 檢查 Circuit Breaker & Timeout --> Run[執行指令]
    Run -- 2. 透過 rtk.exe 進行語意壓縮 --> Output[無損/精簡輸出]
    Shield -- 3. 支援 --raw 繞過壓縮 --> Output
    
    Commit[Commit / Submit Gate] --> Gate[pre_commit_gate.py]
    Gate -- 1. 呼召 codegraph affected --> Test[僅跑受影響的測試]
    Gate -- 2. 呼召 check_ddd_rules.py --> DDD[檢查層級依賴]
    DDD -- 查詢 codegraph.db (SQLite) --> Graph[依賴關係圖譜]
```

### 核心腳本說明：
* **`shield/shield.py` (執行期安全閥)**: 整合自 `Agent-Token-Shield`。攔截所有指令，提供超時中斷、最大字數頭尾截斷與重複失敗命令熔斷功能，同時在底層自動將指令代理給 `rtk.exe` 進行日誌壓縮。支援 `shield --raw` 輸出無損日誌。
* **`core/check_ddd_rules.py` (DDD 架構稽核)**: 使用 CodeGraph 產生的 SQLite 資料庫，靜態查詢模組間的匯入關係。一旦 Presentation 層直接 import 了 Infrastructure 層（例如繞過 Actions 直接調用 Supabase），即判定違規。
* **`core/pre_commit_gate.py` (測試門禁)**: 在 Git commit 前觸發，利用 CodeGraph 分析變更檔案影響的範圍，執行增量精準測試，防止整個測試套件耗費多餘 Token。

---

## 🧠 3. 決策圖譜與證據化信心機制

### 3.1 決策圖譜 (Decision Graph)
在 `templates/adr_template.md` 中，決策附帶 `supersedes`、`replaces` 與 `trade_offs` 權衡標記。當未來專案的目標與權重轉變（如成本導向轉為品質導向）時，AI 能主動追溯並重新評估關聯決策，避免 AI 在對話中重新分析歷史決策。

### 3.2 離散驗證信心等級 (Discrete Confidence Levels)
採用基於客觀事實的離散等級，防範數值信心（如 `0.95`）惡性膨脹：
* **`PRODUCTION`**：已部署至正式環境運作良好（客觀事實）。
* **`VALIDATED`**：已通過自動化集成測試或手動測試。
* **`EXPERIMENTAL`**：尚未全面驗證的實驗設想。

---

## 📥 4. 詳細安裝與設定指南 (Step-by-Step Installation)

請按照以下步驟，在您的開發環境中部署整套 ContextOps 引擎與底座組件。

### 步驟 1: 下載與安裝外部二進位工具
本專案高度依賴本地語意解析與 Token 壓縮工具，請先安裝：
1. **CodeGraph** (語意圖譜索引器)：
   * 請確保您的電腦已安裝 [Node.js](https://nodejs.org/) (建議 v18 以上)。
   * 在終端機執行全域安裝命令：
     ```bash
     npm install -g codegraph
     ```
2. **RTK (Rust Token Killer)** (命令列壓縮器)：
   * 前往 [RTK Releases 頁面](https://github.com/rtk-ai/rtk/releases) 下載最新版本。
   * **Windows 用戶**：下載 `rtk-x86_64-pc-windows-msvc.zip`，解壓縮得到 `rtk.exe`。
   * **macOS/Linux 用戶**：下載對應平台的壓縮包，解壓縮得到 `rtk` 可執行檔。

### 步驟 2: 安裝與部署 model-hub-agent (Agent OS 核心)
[model-hub-agent](https://github.com/etrnya/model-hub-agent) 負責 **Reasoning Layer (推理層)** 的智慧路由與流量監控：
1. 下載並複製專案代碼：
   ```bash
   git clone https://github.com/etrnya/model-hub-agent.git
   ```
2. 進入該目錄並安裝 Python 依賴包：
   ```bash
   cd model-hub-agent
   pip install -r requirements.txt
   ```
3. 啟動多模型路由服務伺服器：
   ```bash
   python main.py
   ```
   *(預設會在本地啟動一個 OpenAI 格式相容的 API 代理服務端，例如 `http://localhost:8000`)*
4. **與您的 IDE (如 Cursor) 整合**：在 IDE 的 OpenAI API Base 網址欄中改填寫 `http://localhost:8000/v1`，即可透過 Agent OS 進行智慧模型調度並實時監控 Token 花費。

### 步驟 3: 安裝與部署 Agent-Token-Shield (指令安全閥)
本專案的 `shield/` 目錄中已內建預裝好 `Agent-Token-Shield`：
1. 將本專案中的 `core/`、`shield/` 及 `templates/` 目錄複製到您要開發的目標專案根目錄下。
2. 將剛才下載的 `rtk.exe` (或 `rtk`) 檔案，直接放入專案的 `shield/` 目錄中。
3. 調整配置檔 `shield/shield_config.json` 來客製化安全參數（如超時限制、相似指令死循環偵測次數、最大輸出長度等）。

### 步驟 4: 設定系統環境變數與指令代理 (Shield)
為了讓您或 AI Agent 在任何終端機視窗中直接執行 `shield` 代理指令，請進行 PATH 設定：

* **Windows 設定方法**：
  1. 按下 `Win + R` 鍵，輸入 `sysdm.cpl` 開啟「系統屬性」視窗。
  2. 切換至「進階」分頁，點選下方的「環境變數」。
  3. 在「使用者變數」或「系統變數」中找到 `Path`，點選「編輯」。
  4. 點選「新增」，將您的專案根目錄下的 `shield\` 目錄的 **絕對路徑** 加入（例如：`D:\projects\my-app\shield\`）。
  5. 點選「確定」儲存。重新開啟終端機（CMD 或 PowerShell）即可使用 `shield` 指令。
* **macOS / Linux 設定方法**：
  1. 賦予腳本執行權限：
     ```bash
     chmod +x shield/shield.py
     ```
  2. 在您的 `~/.bashrc` 或 `~/.zshrc` 設定檔中加入別名（Alias）：
     ```bash
     alias shield="python $(pwd)/shield/shield.py"
     ```
  3. 執行 `source ~/.zshrc` 使設定生效。

### 步驟 5: 在目標專案中初始化 CodeGraph
1. 在目標專案根目錄下，執行初始化指令以建立語意資料庫：
   ```bash
   codegraph init
   ```
   這會在您的專案中生成 `.codegraph/` 目錄。
2. 進行首次語意索引同步：
   ```bash
   codegraph sync
   ```

### 步驟 6: 配置 Git 提交防禦門禁 (Git Hooks)
為了在 Commit 前強制執行 DDD 依賴稽核與增量測試：
1. 進入您專案根目錄下的隱藏目錄 `.git/hooks/`。
2. 建立一個名為 `pre-commit` 的無副檔名檔案（若已存在則直接編輯）。
3. 寫入以下執行指令：
   * **macOS / Linux 內容**：
     ```bash
     #!/bin/sh
     python core/pre_commit_gate.py
     ```
     寫入後，請執行 `chmod +x .git/hooks/pre-commit` 賦予執行權限。
   * **Windows 內容**：
     ```bat
     @echo off
     python core/pre_commit_gate.py
     ```

---

## ⚖️ 5. 脈絡治理的三大限制邊界 (Governance Boundaries)

1. **唯一入口點 (Single Entry Point) vs 唯一真相來源**: `project_memory.yaml` **絕非唯一真相來源**，它僅是 AI 的單一入口點，用以宣告「目前我們相信什麼」。真實的原始碼與 Git 歷史紀錄才是唯一的真相來源。
2. **Metadata 預算约束 (Metadata Budget)**: 規範**「每新增一個知識條目，不得花費超過 60 秒的維護成本」**。僅有 `status` 與 `last_verified` 為必填，避免脈絡官僚化。
3. **樂觀脈絡控制 (Optimistic Context Control)**: 捨棄悲觀鎖，採用版本號比對（Version Check）。僅在提交時檢查版本是否發生分歧，防範多代理人寫作時形成開發瓶頸。

---

## 👥 6. 著作權與致謝 (Credits)

本框架之核心思想由多人與 AI 協同設計而成。本專案採 **MIT License** 授權開源。
對於第三方工具的詳細引用的版權聲明，請參閱 [CREDITS.md](CREDITS.md)。

*特別感謝以下專案為 ContextOps 提供核心動力：*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

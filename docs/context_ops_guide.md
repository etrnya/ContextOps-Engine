# ContextOps 實踐指南：AI 與多人協同之脈絡運營與治理架構 (context_knowledge_engineering_guide.md)

本指南介紹了本工作空間（Antigravity OS）中部署的 **ContextOps (Context Operations, 脈絡運維與治理)** 體系。

在 AI 與人類開發者（Multi-Human + Multi-Agent）的高度協同環境中，脈絡管理的終極目標是：**「如何治理 AI 的行為與記憶，而非單純使用 AI。」**

為防止治理機制過度膨脹、淪為**「脈絡官僚化 (Context Bureaucracy)」**，本框架確立了「Metadata 預算約束」、「樂觀脈絡控制」、「脈絡可觀測性」與「退場機制（Exit Strategy）」，避免系統自我增殖為冗餘的開發包袱。

---

## 🏗️ 1. ContextOps 治理架構 (4-Layer ContextOps Framework)

我們將整個協作脈絡流動治理收斂為四個核心分層：

```mermaid
graph TD
    Request[人類/代理人開發請求] --> Reasoning[1. Reasoning Layer: Model Router]
    Reasoning --> Retrieval[2. Retrieval Layer: RAG & CodeGraph]
    Retrieval --> Knowledge[3. Knowledge Layer: Entry Point & Decision Graph]
    Knowledge --> Execution[4. Execution Layer: Shield & RTK]
    
    subgraph 知識治理與可觀測性 (ContextOps Governance)
        Curator[Knowledge Curator 知識策展] -. 清理/合併/折疊 .-> Knowledge
        Obs[Observability 脈絡可觀測性] -. 監控引用率與偏離度 .-> Knowledge
    end
    
    Execution --> Response[精確、無損且高效的回應]
```

### 1.1 推理層 (Reasoning Layer)
* **核心組件**：`Model Router` (模型調度器)。
* **職責**：依據任務難度分流。簡單任務交給速度快、Token 極便宜的輕量模型（如 Gemini Flash / Mini）；複雜重構與邏輯除錯才啟用高級推理模型（如 Claude 3.5 Sonnet），從源頭控制經費與 Token 預算。

### 1.2 檢索層 (Retrieval Layer)
* **核心組件**：`RAG / Vector Search` (語意檢索)、`CodeGraph` (圖譜導航)。
* **職責**：精準控制進入 Context 的程式碼與文檔範圍。
  - **RAG** 負責從上千份文檔中**少載入 99% 的無關文件**。
  - **CodeGraph** 負責提供依賴拓撲關係，替代盲目 `grep`。
  - **⚠️ 檢索邊界**：CodeGraph 僅能回答「依賴結構」，**無法回答邏輯內部之業務規則**。AI 定位完入口後，**仍必須親自閱讀該關鍵源碼**。

### 1.3 知識層 (Knowledge Layer)
* **核心組件**：`Context Memory` (單一入口點)、`ADRs` (決策圖譜)、`Decision Graph`。
* **職責**：治理「決策脈絡」。解決 AI 的「脈絡不連續」痛點，確保時間跨度長、模型切換時，決策背景得以無縫傳承。

### 1.4 執行層 (Execution Layer)
* **核心組件**：`Token Shield` (熔斷防禦)、`RTK` (無損壓縮)。
* **職責**：在執行期防止無效 Token 浪費，提供 `--raw` Verbose 模式，保障 Debug 時日誌的 100% 完整性。

---

## 🧠 2. 決策圖譜與證據化信心機制

### 2.1 決策圖譜 (Decision Graph) 與影響分析 (Decision Impact)
為防止 AI 反覆挑戰已定案的歷史決策，我們在 ADR 中引入 **Decision Impact (決策權衡特徵)**：
- **決策權衡標記**：
  ```yaml
  decision: "use_gemini_flash"
  trade_offs:
    cost: "+++"      # 極低成本
    latency: "+++"   # 極低延遲
    reasoning: "-"   # 推理能力一般
  supersedes: "ADR-012"
  ```
- **觸發重估機制**：當專案指標從「成本導向」轉變為「推理品質導向」時，AI 可以自動回溯決策圖譜，鎖定所有 `trade_offs.reasoning: "-"` 的 ACTIVE 決策，主動提示開發者重新評估該技術選型。

### 2.2 離散驗證信心機制 (Discrete Confidence Levels)
為避免數值信心分數（如 `0.95`）流於主觀與惡性膨脹，信心度採用基於客觀事實的**離散等級 (Discrete Levels)**：
```yaml
status: ACTIVE
last_verified: 2026-05-29
verified_with: "Supabase SDK v2.43.0"
confidence: PRODUCTION | VALIDATED | EXPERIMENTAL
evidence:
  - production_verified
  - integration_test
```
* **信心等級定義**：
  - **`PRODUCTION`**：已部署至正式環境運作良好（客觀事實）。
  - **`VALIDATED`**：已通過自動化集成測試或人工手動測試驗證。
  - **`EXPERIMENTAL`**：尚未全面測試之實驗性設想，僅代表目前猜測。

---

## 🧹 3. 知識策展人與垃圾回收 (Knowledge Curator)

為解決長期開發中產生的**知識污染 (Knowledge Pollution)**，系統導入了 **Knowledge Curator (知識策展)** 概念：

### 3.1 垃圾回收機制 (Garbage Collection)
- 當 `OBSOLETE` (已廢棄) 或 `DEPRECATED` (已過期) 檔案堆積過多時，檢索系統（RAG）會產生大量噪音。
- **定期歸檔 (Archiving)**：每隔一定週期，系統會將所有 `OBSOLETE` 與超過 180 天未被引用的 `DEPRECATED` 檔案移出活躍 RAG 索引庫，轉入 `archive/` 目錄，將檢索噪音降到最低。

### 3.2 知識折疊與合併 (Knowledge Aggregation)
- 當多個 ADR 或 Troubleshooting 都指向同一個主題（例如模型選型或連接超時）時，Curator 任務會啟動：
- **大師文檔 (Master Document)**：將散落的 `ADR-021`、`ADR-035`、`ADR-047` 等零散決策自動合併為單一的 `MODEL_SELECTION_MASTER.md`，並將原 ADR 標記為 `OBSOLETE` 歸檔，保持主知識庫的精煉與高密度。

---

## ⚖️ 4. 脈絡治理的三大限制邊界 (Governance Boundaries)

### 4.1 唯一入口點 (Single Entry Point) vs 唯一真相來源
- **⚠️ 核心邊界**：`Context Memory` (即 `project_memory.yaml`) **絕對不是唯一的真相來源**，它僅僅是 AI 的 **單一入口點 (Single Entry Point)**，用來宣告「目前我們相信什麼（與當前的目標）」。
- **真相本體**：**真實的原始碼 (Source Code)、Git 歷史紀錄與資料庫 Schema 才是唯一的真實真相來源**。這能防止因 Memory 更新落後導致的「記憶 vs 程式碼漂移」Bug。

### 4.2 Metadata 預算约束 (Metadata Budget)
- **⚠️ 核心邊界**：為避免開發者被大量繁瑣的文件欄位綁架，本系統規定**「每新增一個知識條目，不得花費超過 60 秒的維護成本」**。
- **欄位預算制**：
  - **必填欄位 (Required)**：僅 `status`、`last_verified` 兩項。
  - **選填欄位 (Optional)**：`confidence`、`evidence`、`trade_offs`。其餘一律不需強行填寫。

### 4.3 樂觀脈絡控制 (Optimistic Context Control)
- **⚠️ 核心邊界**：為避免多人在線/多 Agent 同時修改時，因「悲觀鎖 (Pessimistic Lock)」導致所有模組被頻繁鎖定而形成開發瓶頸，系統採用**樂觀脈絡控制 (Optimistic Control)**：
- **版本比對**：
  ```yaml
  module: "air_conditioner"
  version: 15
  modified_by: "agent_a"
  ```
  Agent B 修改此模組時，僅在提交時檢查版本是否發生分歧（Divergence），若分歧則觸發 Context 合併，而不是在開發前全面加鎖。

---

## 📊 5. 脈絡可觀測性與 ROI 指標 (Context Observability & ROI)

### 5.1 脈絡可觀測性 (Context Observability)
透過本機腳本定期審計並回報脈絡系統的健康度與運作指標：
* **引用率監控 (Citation Index)**：監控哪些 ADR 與 Troubleshooting 被引用頻率最高（例如：*`ADR-021` 本月被引用 48 次*）。
* **偏離率監控 (Deviation Index)**：監控 AI 代理人在執行時偏離 ADR 設計規範的次數（例如：*`Agent B` 違反 ADR 規範 12 次*）。
* **錯誤率監控 (Failure Index)**：統計引用某些特定知識後，導致後續編譯或測試失敗的次數，自動將其標記為 `DEPRECATED` 候選者。

### 5.2 知識投資報酬率 (Knowledge ROI)

$$\text{Knowledge ROI} = \frac{\text{知識被引用次數} \times \text{估計省下之 Debug 時間 (hrs)} - \text{維護人工時間 (hrs)}}{\text{總開發耗時}}$$

* **自動淘汰**：若某個 Troubleshooting 方案在過去 90 天內**引用次數為 0**，該條目將被降級並轉入靜態存檔區，停止在日常對話中載入。

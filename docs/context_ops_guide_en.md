# ContextOps Practice Guide: Context Operations & Decision Governance Framework for Multi-Human & Multi-Agent Collaboration (context_ops_guide_en.md)

This guide introduces the **ContextOps (Context Operations & Governance)** architecture deployed in this workspace.

In a highly collaborative environment involving human developers and AI agents (Multi-Human + Multi-Agent), the ultimate goal of context management is: **"How to govern the behaviors and memories of AI, rather than just using AI."**

To prevent the governance system from inflating and turning into **"Context Bureaucracy"**, this framework establishes a "Metadata Budget Constraint", "Optimistic Context Control", "Context Observability", and an "Exit Strategy" to prevent the system from self-replicating into redundant developer overhead.

---

## 🏗️ 1. The 4-Layer ContextOps Architecture

To avoid context bureaucracy, this framework collapses the coordination of context flow into four core layers:

```mermaid
graph TD
    Request[Human / Agent Developer Request] --> Reasoning[1. Reasoning Layer: Model Router]
    Reasoning --> Retrieval[2. Retrieval Layer: RAG & CodeGraph]
    Retrieval --> Knowledge[3. Knowledge Layer: Entry Point & Decision Graph]
    Knowledge --> Execution[4. Execution Layer: Shield & RTK]
    
    subgraph ContextOps Governance
        Curator[Knowledge Curator] -. Archive/Aggregate .-> Knowledge
        Obs[Observability] -. Monitor Citations & Deviation .-> Knowledge
    end
    
    Execution --> Response[Precise, Lossless, and Efficient Response]
```

### 1.1 Reasoning Layer
* **Core Component**: `Model Router` (Model Hub Dispatcher).
* **Responsibility**: Routes tasks based on complexity. Routes lightweight tasks to low-cost Flash, and heavy refactoring to advanced Sonnet, controlling API costs from the source.

### 1.2 Retrieval Layer
* **Core Components**: `RAG / Vector Search` (Semantic Retrieval) and `CodeGraph` (Graph Navigation).
* **Responsibility**: Restricts the scope of source files and documentation entering the context window.
  - **RAG** loads 99% fewer documents, which is far more valuable than compressing 80% of command outputs.
  - **CodeGraph** provides structural relationships, replacing blind file grepping.
  - **⚠️ Retrieval Boundary**: CodeGraph only answers structural relationships, **not business logic details** (e.g., `if user.role == "admin"`). After locating the entry point, the AI **must read the actual source code**.

### 1.3 Knowledge Layer
* **Core Components**: `Context Memory` (Single Entry Point), `ADRs` (Architecture Decision Records), and `Decision Graph`.
* **Responsibility**: Governs "decision context" and resolves context disconnection, ensuring that decisions are passed seamlessly across time boundaries and model switches.

### 1.4 Execution Layer
* **Core Components**: `Token Shield` (Execution Guardrail) and `RTK` (Terminal Log Compressor).
* **Responsibility**: Prevents token waste during execution, providing `--raw` Verbose mode to guarantee 100% log completeness when debugging.

---

## 🧠 2. Decision Graph & Discrete Confidence Levels

### 2.1 Decision Graph & Decision Impact
To prevent AI from repeatedly questioning historical decisions, we introduce **Decision Impact** in ADRs:
- **Decision Trade-offs Metadata**:
  ```yaml
  decision: "use_gemini_flash"
  trade_offs:
    cost: "+++"      # Extremely low cost
    latency: "+++"   # Extremely low latency
    reasoning: "-"   # Moderate reasoning quality
  supersedes: "ADR-012"
  ```
- **Re-evaluation Trigger**: When project requirements shift (e.g. from cost-efficiency to reasoning quality), the AI can automatically trace the Decision Graph, locate all active decisions with `trade_offs.reasoning: "-"`, and prompt the developer for re-evaluation.

### 2.2 Evidence-Based Confidence Levels
Replaces continuous numeric scores (which tend to inflate, e.g. `0.99`) with objective, discrete validation levels:
```yaml
status: ACTIVE
last_verified: 2026-05-29
verified_with: "Supabase SDK v2.43.0"
confidence: PRODUCTION | VALIDATED | EXPERIMENTAL
evidence:
  - production_verified
  - integration_test
```
* **Confidence Level Definitions**:
  - **`PRODUCTION`**: Deployed and running well in production (objective fact).
  - **`VALIDATED`**: Verified by automated integration tests or manual tests.
  - **`EXPERIMENTAL`**: Experimental ideas, not fully validated yet.

---

## 🧹 3. Knowledge Curator & Garbage Collection

To combat **Knowledge Pollution** and retrieval noise in long-running projects, we introduce the **Knowledge Curator**:

### 3.1 Garbage Collection (GC)
- When `OBSOLETE` or `DEPRECATED` files stack up, they generate noise for RAG.
- **Regular Archiving**: At regular intervals, the system automatically moves `OBSOLETE` files and `DEPRECATED` files that have not been cited for 180 days out of the active RAG indexing pool into the `archive/` folder, reducing retrieval noise.

### 3.2 Knowledge Aggregation
- When multiple ADRs or Troubleshooting logs point to the same topic (e.g. model selection), the Curator aggregates them:
- **Master Document**: Consolidates separate files like `ADR-021`, `ADR-035`, and `ADR-047` into a single `MODEL_SELECTION_MASTER.md`. The original files are marked as `OBSOLETE` and archived, keeping the active knowledge base concise.

---

## ⚖️ 4. The Three Governance Boundaries

### 4.1 Single Entry Point vs. Single Source of Truth
- **⚠️ Boundary**: `Context Memory` (`project_memory.yaml`) **is NOT the source of truth**. It is merely a **Single Entry Point** declaring "what we currently believe."
- **The Ground Truth**: **The actual source code, Git history, and Database Schemas remain the absolute source of truth**. This prevents bugs caused by memory-reality drift.

### 4.2 Metadata Budget
- **⚠️ Boundary**: To avoid overhead, we establish the rule: **"No more than 60 seconds of maintenance overhead for any new knowledge item."**
- **Fields Budget**:
  - **Required**: Only `status` and `last_verified`.
  - **Optional**: `confidence`, `evidence`, and `trade_offs`. All other fields are optional.

### 4.3 Optimistic Context Control
- **⚠️ Boundary**: To avoid bottlenecks caused by Pessimistic Locking when multiple humans or agents edit files, we use **Optimistic Context Control**:
- **Version Check**:
  ```yaml
  module: "air_conditioner"
  version: 15
  modified_by: "agent_a"
  ```
  The system only checks for version divergence at commit/submission time, rather than locking modules beforehand.

---

## 📊 5. Context Observability & ROI

### 5.1 Context Observability
Local scripts audit and report system health indicators:
* **Citation Index**: Monitors which ADRs/Troubleshooting docs are cited most (e.g. *`ADR-021` cited 48 times this month*).
* **Deviation Index**: Counts how many times an AI agent deviates from established ADR designs.
* **Failure Index**: Tracks which documents lead to compilation or testing failures when cited, automatically marking them as `DEPRECATED` candidates.

### 5.2 Knowledge ROI

$$\text{Knowledge ROI} = \frac{\text{Citations} \times \text{Estimated Time Saved (hrs)} - \text{Maintenance Overhead (hrs)}}{\text{Total Development Time}}$$

* **Auto-Retirement**: Items with zero citations in 90 days are automatically archived.

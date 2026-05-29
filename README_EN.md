# ContextOps Engine: AI-Native Context Operations & Decision Governance Framework 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **When AI agents become the primary developers in your team, the biggest challenge is no longer "how to write prompts", but "how to govern the behaviors and memories of AI to prevent context pollution."**

`ContextOps Engine` is an open-source **Context Operations & Governance framework** for AI-assisted development. It provides local context filtering, memory management, and execution guardrails for AI tools like Cursor and Claude Code, resolving common AI development pain points such as **Token bleeding, context disconnection, knowledge pollution (stale document mismatch), and infinite command execution loops**.

This framework integrates and extends two core building blocks previously developed by the author: **`model-hub-agent` (Agent OS core)** and **`Agent-Token-Shield` (command execution guardrail)**, seamlessly evolving them into a high-throughput, highly secure context operations system.

---

## 🏗️ 1. The 4-Layer ContextOps Architecture

To avoid context bureaucracy, this framework collapses the coordination of context flow into four core layers:

* **1. Reasoning Layer**: Smart model routing. Integrated and based on the **`model-hub-agent` (Agent OS)** core, it routes tasks based on complexity (e.g. lightweight tasks to low-cost Flash, heavy refactoring to advanced Sonnet). Its dynamic TokenMonitor tracks prompt traffic and rates in real-time, controlling API costs from the source.
* **2. Retrieval Layer**: Integrates **RAG** and **CodeGraph** local databases to avoid loading irrelevant files. Loading 99% fewer documents is far more valuable than compressing 80% of command outputs.
* **3. Knowledge Layer**: Introduces **Project Memory** (Single Entry Point) and **Decision Graph** (linking ADR nodes) to provide long-term decision context to AI, avoiding repeated analysis.
* **4. Execution Layer**: Integrates and upgrades **`Agent-Token-Shield`** to implement safety circuit breakers and prevent infinite execution loops, while transparently integrating the **`RTK`** semantic compressor into Shield's base for automated log compression.

---

## 🛠️ 2. Toolchain Integration & Workflows

ContextOps Engine connects multiple tools seamlessly into an automated defense line:

```mermaid
graph TD
    Request[Human / Agent Developer Request] --> Shield[Execution: shield.py]
    Shield -- 1. Check Circuit Breaker & Timeout --> Run[Run Command]
    Run -- 2. Semantic Compression via rtk.exe --> Output[Compressed / Clean Output]
    Shield -- 3. Support --raw to Bypass Compression --> Output
    
    Commit[Commit / Submit Gate] --> Gate[pre_commit_gate.py]
    Gate -- 1. Call codegraph affected --> Test[Run Affected Tests Only]
    Gate -- 2. Call check_ddd_rules.py --> DDD[Check Layer Dependencies]
    DDD -- Query codegraph.db (SQLite) --> Graph[Dependency Graph]
```

### Core Script Explanations:
* **`shield/shield.py` (Execution Guardrail)**: Refactored and upgraded from `Agent-Token-Shield`. Intercepts all terminal commands, providing timeout protection, output length limits, and loop circuit breakers. It automatically proxies commands to `rtk.exe` for log compression. Supports `shield --raw` to output raw, uncompressed logs.
* **`core/check_ddd_rules.py` (DDD Architecture Guard)**: Uses the SQLite database built by CodeGraph to statically query import paths. It flags a violation if the Presentation layer directly imports from the Infrastructure layer (e.g., bypasses Server Actions to call Supabase directly).
* **`core/pre_commit_gate.py` (Commit Gate)**: Triggered before Git commits, it uses CodeGraph to analyze changed files, performing precision testing only on affected files to avoid wasting tokens on the full suite.

---

## 🧠 3. Decision Graph & Discrete Confidence Levels

### 3.1 Decision Graph
In `templates/adr_template.md`, decisions contain `supersedes`, `replaces`, and `trade_offs` metadata. When project requirements shift (e.g. from cost-efficiency to reasoning quality), the AI can automatically trace the Decision Graph to re-evaluate affected decisions rather than starting analyses from scratch.

### 3.2 Discrete Confidence Levels
Replaces numeric confidence scores (which tend to inflate, e.g. `0.99`) with objective, discrete validation levels:
* **`PRODUCTION`**: Verified and running well in production environment (objective fact).
* **`VALIDATED`**: Verified by automated integration tests or manual tests.
* **`EXPERIMENTAL`**: Experimental ideas, not fully validated yet.

---

## 📥 4. Installation & Setup

### 1. Install Third-Party Binary Dependencies
This project relies on two external open-source tools:
* **CodeGraph**: For local code dependency parsing.
  - Source Repository: [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)
  - Install Command: `npm install -g codegraph`
* **RTK (Rust Token Killer)**: For terminal log output compression.
  - Source Repository: [rtk-ai/rtk](https://github.com/rtk-ai/rtk)
  - Installation: Go to its GitHub Releases page and download the pre-built binary for your system (e.g. `rtk-x86_64-pc-windows-msvc.zip` for Windows). Extract and place `rtk.exe` in `ContextOps-Engine/shield/` or add it to your system's PATH.

### 2. Deployment
1. Copy the `core/`, `shield/`, and `templates/` directories into your project root.
2. Add the path to `shield/shield.bat` to your system environment variables so you can run the `shield` command in any terminal.
3. Configure `core/pre_commit_gate.py` to your Git hook or CI pipeline.

---

## ⚖️ 5. Governance Boundaries (Anti-Bureaucracy Rules)

1. **Single Entry Point vs. Single Source of Truth**: `project_memory.yaml` **is not the source of truth**; it is a Single Entry Point for the AI to understand "what we currently believe." Real source code, Git history, and DB schemas are the absolute source of truth.
2. **Metadata Budget**: Strict rule: **"No more than 60 seconds of maintenance overhead for any new knowledge item."** Only `status` and `last_verified` are required to keep it lightweight.
3. **Optimistic Context Control**: Replaces pessimistic locks with version comparison. Checks for version divergence during submission to prevent blocking multi-agent development.

---

## 👥 6. License & Credits

This project is licensed under the **MIT License**.
For copyright attributions and license details of integrated third-party tools, please refer to [CREDITS.md](CREDITS.md).

*Special thanks to the following projects for powering ContextOps:*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

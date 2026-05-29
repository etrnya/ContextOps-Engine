# ContextOps Engine: AI-Native Context Operations & Decision Governance Framework 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **When AI agents become the primary developers in your team, the biggest challenge is no longer "how to write prompts", but "how to govern the behaviors and memories of AI to prevent context pollution."**

`ContextOps Engine` is an open-source **Context Operations & Governance framework** for AI-assisted development. It provides local context filtering, memory management, and execution guardrails for AI tools like Cursor and Claude Code, resolving common AI development pain points such as **Token bleeding, context disconnection, knowledge pollution (stale document mismatch), and infinite command execution loops**.

This framework integrates and extends two core building blocks previously developed by the author: **[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS core)** and **`Agent-Token-Shield` (command execution guardrail)**, seamlessly evolving them into a high-throughput, highly secure context operations system.

---

## 🏗️ 1. The 4-Layer ContextOps Architecture

To avoid context bureaucracy, this framework collapses the coordination of context flow into four core layers:

* **1. Reasoning Layer**: Smart model routing. Integrated and based on the **[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS)** core, it routes tasks based on complexity (e.g. lightweight tasks to low-cost Flash, heavy refactoring to advanced Sonnet). Its dynamic TokenMonitor tracks prompt traffic and rates in real-time, controlling API costs from the source.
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

## 📥 4. Step-by-Step Installation & Setup Guide

Follow these steps to deploy the ContextOps engine along with its foundational components in your project environment.

### Step 1: Download & Install Binary Dependencies
This project relies on local parsing and token compression binaries. Install them first:
1. **CodeGraph** (Semantic Graph Indexer):
   * Ensure your system has [Node.js](https://nodejs.org/) installed (v18+ recommended).
   * Install it globally in your terminal:
     ```bash
     npm install -g codegraph
     ```
2. **RTK (Rust Token Killer)** (Command Line Compressor):
   * Visit the [RTK Releases Page](https://github.com/rtk-ai/rtk/releases) and download the latest version.
   * **Windows Users**: Download `rtk-x86_64-pc-windows-msvc.zip` and extract `rtk.exe`.
   * **macOS / Linux Users**: Download the appropriate tarball and extract the `rtk` executable.

### Step 2: Deploy model-hub-agent (Agent OS Core)
[model-hub-agent](https://github.com/etrnya/model-hub-agent) manages smart routing and traffic monitoring at the **Reasoning Layer**:
1. Download the repository:
   ```bash
   git clone https://github.com/etrnya/model-hub-agent.git
   ```
2. Navigate into the folder and install Python dependencies:
   ```bash
   cd model-hub-agent
   pip install -r requirements.txt
   ```
3. Start the local dispatching daemon:
   ```bash
   python main.py
   ```
   *(By default, this hosts an OpenAI-compatible API gateway locally at `http://localhost:8000`)*
4. **Integrate with IDEs (e.g., Cursor)**: In your IDE API base settings, change the OpenAI base URL to `http://localhost:8000/v1` to route model requests through Agent OS and monitor active token costs in real-time.

### Step 3: Deploy Agent-Token-Shield (Command Guardrail)
`Agent-Token-Shield` is pre-packaged inside the `shield/` folder of this repository:
1. Copy the `core/`, `shield/`, and `templates/` folders from this repository into your target project's root folder.
2. Place the downloaded `rtk.exe` (or `rtk`) binary directly into the `shield/` folder inside your target project.
3. Edit `shield/shield_config.json` to customize security limits (e.g. timeout settings, loop threshold, similarity limits).

### Step 4: Configure Environment PATH & Command Aliases (Shield)
To allow you or your AI Agent to run the `shield` proxy command from any directory:

* **On Windows**:
  1. Press `Win + R`, type `sysdm.cpl`, and press Enter to open System Properties.
  2. Go to the **Advanced** tab and click **Environment Variables**.
  3. Find the `Path` variable under User or System variables, and click **Edit**.
  4. Click **New** and add the **absolute path** to the `shield\` directory in your project (e.g. `D:\projects\my-app\shield\`).
  5. Save and restart your terminal (CMD or PowerShell).
* **On macOS / Linux**:
  1. Make the script executable:
     ```bash
     chmod +x shield/shield.py
     ```
  2. Add an alias to your `~/.bashrc` or `~/.zshrc`:
     ```bash
     alias shield="python $(pwd)/shield/shield.py"
     ```
  3. Run `source ~/.zshrc` (or equivalent) to apply the changes.

### Step 5: Initialize CodeGraph in the Target Project
1. In the root directory of your target project, initialize the SQLite index database:
   ```bash
   codegraph init
   ```
   This creates a `.codegraph/` folder in your project root.
2. Perform the initial index sync:
   ```bash
   codegraph sync
   ```

### Step 6: Configure pre-commit Hooks
To enforce DDD rules and run incremental tests before Git commits:
1. Navigate to the hidden `.git/hooks/` folder in your project root.
2. Create or edit a file named `pre-commit` (no extension).
3. Write the following commands based on your OS:
   * **For macOS / Linux**:
     ```bash
     #!/bin/sh
     python core/pre_commit_gate.py
     ```
     Run `chmod +x .git/hooks/pre-commit` to grant execution permissions.
   * **For Windows**:
     ```bat
     @echo off
     python core/pre_commit_gate.py
     ```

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

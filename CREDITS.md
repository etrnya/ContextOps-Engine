# Credits & Third-Party Attributions (CREDITS.md)

ContextOps Framework integrates and extends several excellent third-party open-source tools. We would like to express our gratitude and document our integration details below:

---

## 1. CodeGraph
* **Author / Repository**: Colby McHenry ([colbymchenry/codegraph](https://github.com/colbymchenry/codegraph))
* **License**: MIT / Apache 2.0 (Dual License)
* **Purpose in ContextOps**:
  - Provides a high-performance local SQLite database index of code symbols, files, and dependencies via tree-sitter.
  - Used in `core/pre_commit_gate.py` through the `codegraph affected` command to perform precision testing on changed files.
  - Query database mappings (imports relationships) inside `core/check_ddd_rules.py` to enforce layered DDD boundaries at static analysis time.

---

## 2. RTK (Rust Token Killer)
* **Organization / Repository**: rtk-ai ([rtk-ai/rtk](https://github.com/rtk-ai/rtk))
* **License**: MIT
* **Purpose in ContextOps**:
  - Provides semantic compression of terminal command logs (such as `git status`, `git diff`, `npm install`, testing logs, and linting reports).
  - Integrates inside `shield/shield.py` as a transparent wrapper. Command outputs are automatically routed through `rtk` to filter redundant boilerplate before they reach the AI Agent, reducing token consumption by 60% - 90%.

---

## 3. Reveal.js (Optional Reference)
* **Author / Repository**: Hakim El Hattab ([hakimel/reveal.js](https://github.com/hakimel/reveal.js))
* **License**: MIT
* **Purpose in ContextOps**:
  - Used to build interactive visual slides (`UserManual` dashboards) for human developers to browse the visual layout of our ContextOps framework.

# ContextOps Engine: AI-Native 컨텍스트 운영 및 의사결정 거버넌스 프레임워크 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **AI 에이전트가 팀의 주요 개발자로 참여할 때, 가장 큰 과제는 "프롬프트를 어떻게 작성할 것인가"가 아니라, "AI의 행동과 기억을 어떻게 관리하여 컨텍스트 오염을 방지할 것인가"입니다.**

`ContextOps Engine`은 AI 협업 개발을 위한 오픈소스 **컨텍스트 운영(Context Operations) 및 거버넌스 프레임워크**입니다. Cursor 및 Claude Code와 같은 AI 개발 도구에 로컬 "컨텍스트 필터링", "메모리 관리", "실행 가드레일"을 제공하여 AI 개발 중에 자주 발생하는 **토큰의 급격한 증가, 컨텍스트 연결 끊김, 지식 오염(오래된 문서로 인한 오도), 명령 실행 무한 루프** 등의 문제를 해결합니다.

---

## 🏗️ 1. 4계층 컨텍스트 운영 아키텍처 (4-Layer ContextOps)

지식 관리가 과도하게 복잡해지는 것을 방지하기 위해, 본 프레임워크는 컨텍스트 흐름 거버넌스를 네 가지 핵심 계층으로 집약했습니다.

* **1. Reasoning Layer (추론 계층)**: 스마트 모델 라우팅. 작업 난이도에 따라 모델을 분류하여(예: 간단한 작업은 저비용 Flash 모델로, 복잡한 리팩토링은 Claude Sonnet 모델로), API 비용을 근본부터 제어합니다.
* **2. Retrieval Layer (검색 계층)**: **RAG** 및 **CodeGraph** 로컬 데이터베이스를 통합하여 불필요한 파일 로드를 방지합니다. 무관한 파일을 99% 적게 로드하는 것이, 명령 출력을 80% 압축하는 것보다 훨씬 가치가 있습니다.
* **3. Knowledge Layer (지식 계층)**: **Project Memory** (단일 진입점)와 **Decision Graph** (의사결정 그래프)를 도입하여 AI에게 장기적인 결정 배경을 제공함으로써, 동일한 결정을 몇 번이고 다시 분석하는 것을 방지합니다.
* **4. Execution Layer (실행 계층)**: 무한 루프를 방지하는 안전 회로(**Token Shield**)와 **RTK**를 통한 터미널 출력 로그의 의미론적 압축을 제공합니다.

---

## 🛠️ 2. 툴체인 통합 및 워크플로우

ContextOps Engine은 여러 도구를 원활하게 연계하여 자동화된 방어선을 구축합니다.

```mermaid
graph TD
    Request[인간/에이전트 개발 요청] --> Shield[Execution: shield.py]
    Shield -- 1. 서킷 브레이커 및 타임아웃 확인 --> Run[명령 실행]
    Run -- 2. rtk.exe를 통한 로그 압축 --> Output[압축된 클린 출력]
    Shield -- 3. --raw 를 통한 압축 바이패스 지원 --> Output
    
    Commit[Commit / Submit Gate] --> Gate[pre_commit_gate.py]
    Gate -- 1. codegraph affected 호출 --> Test[영향을 받는 테스트만 실행]
    Gate -- 2. check_ddd_rules.py 호출 --> DDD[레이어 의존성 검사]
    DDD -- codegraph.db (SQLite) 쿼리 --> Graph[의존성 그래프]
```

### 핵심 스크립트 설명:
* **`shield/shield.py` (실행기 안전 밸브)**: 명령 실행을 가로채서 타임아웃 보호, 로그 잘라내기, 반복 실패 명령 서킷 브레이커를 제공합니다. 또한, `rtk.exe`를 통해 로그 출력을 자동 압축합니다. `shield --raw`를 통한 무손실 생로그 출력도 지원합니다.
* **`core/check_ddd_rules.py` (DDD 아키텍처 감사)**: CodeGraph가 구축한 SQLite 데이터베이스를 사용하여 가져오기 관계를 정적 분석합니다. Presentation 레이어가 Infrastructure 레이어(예: Server Actions를 우회하여 직접 Supabase를 호출하는 등)를 직접 가져올 경우 위반을 탐지합니다.
* **`core/pre_commit_gate.py` (커밋 게이트)**: Git 커밋 전에 실행되며, CodeGraph를 사용해 변경 파일의 종속성을 분석하고 영향을 받는 테스트만 검증합니다.

---

## 🧠 3. 의사결정 그래프와 객관적 신뢰도 등급

### 3.1 의사결정 그래프 (Decision Graph)
`templates/adr_template.md`에서는 의사결정에 `supersedes`, `replaces`, `trade_offs`와 같은 메타데이터를 추가합니다. 프로젝트의 요구사항이 "비용 효율성"에서 "추론 품질"로 전환될 때, AI는 의사결정 그래프를 역추적하여 영향을 받는 결정을 자동으로 재평가할 수 있습니다.

### 3.2 객관적 신뢰도 등급 (Discrete Confidence Levels)
주관적으로 팽창하기 쉬운 수치 점수(예: `0.99`)를 폐지하고, 객관적인 팩트에 기반한 이산적인 검증 등급을 채택했습니다:
* **`PRODUCTION`**: 운영 환경에서 검증 완료 (객관적 사실).
* **`VALIDATED`**: 자동화된 테스트 또는 수동 테스트를 통해 검증 완료.
* **`EXPERIMENTAL`**: 아직 충분히 검증되지 않은 실험적인 아이디어.

---

## 📥 4. 설치 및 설정

### 1. 서드파티 바이너리 설치
본 프로젝트는 다음 외부 도구에 의존합니다:
* **CodeGraph**: 로컬 코드 종속성 분석용.
  - 리포지토리: [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)
  - 설치: `npm install -g codegraph`
* **RTK (Rust Token Killer)**: 로그 출력 토큰 압축용.
  - 리포지토리: [rtk-ai/rtk](https://github.com/rtk-ai/rtk)
  - 설치: GitHub Releases 페이지에서 시스템에 맞는 바이너리를 다운로드하여 (Windows의 경우 `rtk-x86_64-pc-windows-msvc.zip`), 압축을 풀고 `rtk.exe`를 `ContextOps-Engine/shield/`에 배치하거나 PATH에 추가합니다.

### 2. 프로젝트 배포
1. `core/`, `shield/`, `templates/` 디렉토리를 프로젝트 루트로 복사합니다.
2. `shield/shield.bat`가 있는 경로를 시스템 환경 변수에 추가하여 모든 터미널에서 `shield` 명령을 사용할 수 있습니다.
3. `core/pre_commit_gate.py`를 Git 훅 또는 CI 파이프라인에 구성합니다.

---

## 👥 5. 라이선스 및 저작권 표시 (Credits)

본 프로젝트는 **MIT License**로 배포됩니다. 서드파티 도구의 저작권 및 라이선스 정보에 대해서는 [CREDITS.md](CREDITS.md)를 참조하십시오.

*ContextOps를 지원하는 훌륭한 오픈소스 프로젝트에 감사드립니다:*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

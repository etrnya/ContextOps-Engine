# ContextOps Engine: AI-Native 컨텍스트 운영 및 의사결정 거버넌스 프레임워크 🚀

[繁體中文](README.md) | [English](README_EN.md) | [日本語](README_JA.md) | [한국어](README_KO.md)

> **AI 에이전트가 팀의 주요 개발자로 참여할 때, 가장 큰 과제는 "프롬프트를 어떻게 작성할 것인가"가 아니라, "AI의 행동과 기억을 어떻게 관리하여 컨텍스트 오염을 방지할 것인가"입니다.**

`ContextOps Engine`은 AI 협업 개발을 위한 오픈소스 **컨텍스트 운영(Context Operations) 및 거버넌스 프레임워크**입니다. Cursor 및 Claude Code와 같은 AI 개발 도구에 로컬 "컨텍스트 필터링", "메모리 관리", "실행 가드레일"을 제공하여 AI 개발 중에 자주 발생하는 **토큰의 급격한 증가, 컨텍스트 연결 끊김, 지식 오염(오래된 문서로 인한 오도), 명령 실행 무한 루프** 등의 문제를 해결합니다.

본 프레임워크는 작성자가 이전에 개발한 두 개의 핵심 빌딩 블록인 **[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS 코어)** 및 **`Agent-Token-Shield` (명령 실행 가드레일)**을 통합 및 확장하여 처리량이 높고 안전한 컨텍스트 운영 시스템으로 원활하게 발전시킨 것입니다.

---

## 🏗️ 1. 4계층 컨텍스트 운영 아키텍처 (4-Layer ContextOps)

지식 관리가 과도하게 복잡해지는 것을 방지하기 위해, 본 프레임워크는 컨텍스트 흐름 거버넌스를 네 가지 핵심 계층으로 집약했습니다.

* **1. Reasoning Layer (추론 계층)**: 스마트 모델 라우팅. **[model-hub-agent](https://github.com/etrnya/model-hub-agent) (Agent OS)** 코어를 기반으로 작업 난이도에 따라 모델을 분류하여(예: 간단한 작업은 저비용 Flash 모델로, 복잡한 리팩토링은 Claude Sonnet 모델로), API 비용을 근본부터 제어합니다.
* **2. Retrieval Layer (검색 계층)**: **RAG** 및 **CodeGraph** 로컬 데이터베이스를 통합하여 불필요한 파일 로드를 방지합니다. 무관한 파일을 99% 적게 로드하는 것이, 명령 출력을 80% 압축하는 것보다 훨씬 가치가 있습니다.
* **3. Knowledge Layer (지식 계층)**: **Project Memory** (단일 진입점)와 **Decision Graph** (의사결정 그래프)를 도입하여 AI에게 장기적인 결정 배경을 제공함으로써, 동일한 결정을 몇 번이고 다시 분석하는 것을 방지합니다.
* **4. Execution Layer (실행 계층)**: **Agent-Token-Shield**를 기반으로 무한 루프 방지 안전 회로를 구현하고, **RTK**를 통한 터미널 출력 로그의 의미론적 압축을 Shield의 기초 부분에 통합했습니다.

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
* **`shield/shield.py` (실행기 안전 밸브)**: `Agent-Token-Shield`에서 통합. 명령 실행을 가로채서 타임아웃 보호, 로그 잘라내기, 반복 실패 명령 서킷 브레이커를 제공합니다. 또한, `rtk.exe`를 통해 로그 출력을 자동 압축합니다. `shield --raw`를 통한 무손실 생로그 출력도 지원합니다.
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

## 📥 4. 단계별 설치 및 설정 가이드

개발 환경에 ContextOps 엔진과 기본 모듈을 배포하려면 다음 단계를 수행하십시오.

### 1단계: 외부 바이너리 종속성 설치
로컬 파싱 및 토큰 압축 바이너리를 먼저 설치합니다:
1. **CodeGraph** (의사결정 그래프 인덱서):
   * 시스템에 [Node.js](https://nodejs.org/)가 설치되어 있는지 확인하십시오 (v18 이상 권장).
   * 터미널에서 전역 설치를 진행합니다:
     ```bash
     npm install -g codegraph
     ```
2. **RTK (Rust Token Killer)** (명령행 압축기):
   * [RTK Releases 페이지](https://github.com/rtk-ai/rtk/releases)에서 최신 버전을 다운로드합니다.
   * **Windows 사용자**: `rtk-x86_64-pc-windows-msvc.zip`을 다운로드하고 `rtk.exe`를 압축 해제합니다.
   * **macOS / Linux 사용자**: 시스템에 맞는 압축 파일을 다운로드하고 `rtk` 실행 파일을 압축 해제합니다.

### 2단계: model-hub-agent (Agent OS 코어) 설치 및 배포
[model-hub-agent](https://github.com/etrnya/model-hub-agent)는 **Reasoning Layer (추론 계층)**의 스마트 라우팅 및 트래픽 모니터링을 담당합니다:
1. 리포지토리를 클론합니다:
   ```bash
   git clone https://github.com/etrnya/model-hub-agent.git
   ```
2. 해당 디렉토리로 이동한 후 Python 종속성을 설치합니다:
   ```bash
   cd model-hub-agent
   pip install -r requirements.txt
   ```
3. 로컬 디스패치 데몬을 시작합니다:
   ```bash
   python main.py
   ```
   *(기본적으로 `http://localhost:8000`에서 OpenAI 호환 API 게이트웨이가 로컬로 호스트됩니다)*
4. **IDE (Cursor 등)와 통합**: IDE의 API 베이스 URL 설정을 `http://localhost:8000/v1`로 변경하여 Agent OS를 통해 모델 요청을 라우팅하고 활성 토큰 비용을 실시간으로 모니터링합니다.

### 3단계: Agent-Token-Shield (명령행 가드레일) 설치 및 배포
`Agent-Token-Shield`는 이 리포지토리의 `shield/` 폴더에 기본 내장되어 있습니다:
1. 이 리포지토리의 `core/`, `shield/`, `templates/` 디렉토리를 대상 프로젝트 루트 폴더에 복사합니다.
2. 다운로드한 `rtk.exe` (또는 `rtk`) 바이너리를 대상 프로젝트 내부의 `shield/` 폴더에 직접 넣습니다.
3. `shield/shield_config.json`을 편집하여 보안 한계(예: 타임아웃 설정, 루프 탐지 임계값, 유사도 제한)를 사용자 지정합니다.

### 4단계: 환경 변수 PATH 및 명령 별칭 설정 (Shield)
사람 또는 AI 에이전트가 어떤 디렉토리에서든 `shield` 프록시 명령을 실행할 수 있도록 구성합니다:

* **Windows의 경우**:
  1. `Win + R`을 누르고 `sysdm.cpl`을 입력하여 시스템 속성을 엽니다.
  2. **고급** 탭으로 이동하여 **환경 변수**를 클릭합니다.
  3. 사용자 변수 또는 시스템 변수의 `Path`를 찾아 **편집**을 클릭합니다.
  4. **새로 만들기**를 클릭하고 프로젝트 내 `shield\` 디렉토리의 **절대 경로**를 추가합니다 (예: `D:\projects\my-app\shield\`).
  5. 저장하고 터미널 (CMD 또는 PowerShell)을 재시작합니다.
* **macOS / Linux의 경우**:
  1. 스크립트에 실행 권한을 부여합니다:
     ```bash
     chmod +x shield/shield.py
     ```
  2. `~/.bashrc` 또는 `~/.zshrc`에 에일리어스를 추가합니다:
     ```bash
     alias shield="python $(pwd)/shield/shield.py"
     ```
  3. `source ~/.zshrc`를 실행하여 변경 사항을 적용합니다.

### 5단계: 대상 프로젝트에서 CodeGraph 초기화
1. 대상 프로젝트의 루트 디렉토리에서 SQLite 인덱스 데이터베이스를 초기화합니다:
   ```bash
   codegraph init
   ```
   이 명령은 프로젝트 루트에 `.codegraph/` 폴더를 만듭니다.
2. 첫 번째 인덱스 동기화를 실행합니다:
   ```bash
   codegraph sync
   ```

### 6단계: pre-commit 훅 구성
Git 커밋 전에 DDD 규칙을 강제하고 증분 테스트를 실행하려면:
1. 프로젝트 루트의 숨겨진 `.git/hooks/` 폴더로 이동합니다.
2. `pre-commit`이라는 이름의 파일을 생성하거나 편집합니다 (확장자 없음).
3. OS에 따라 다음 명령을 입력합니다:
   * **macOS / Linux의 경우**:
     ```bash
     #!/bin/sh
     python core/pre_commit_gate.py
     ```
     `chmod +x .git/hooks/pre-commit`을 실행하여 실행 권한을 부여합니다.
   * **Windows의 경우**:
     ```bat
     @echo off
     python core/pre_commit_gate.py
     ```

---

## ⚖️ 5. 컨텍스트 거버넌스의 제한 경계

1. **단일 진입점 vs. 유일한 사실 소스**: `project_memory.yaml`은 **사실 소스가 아닙니다**. AI가 "현재 무엇을 믿고 있는지" 이해하기 위한 단일 진입점일 뿐입니다. 실제 소스 코드, Git 히스토리, DB 스키마가 절대적인 사실 소스입니다.
2. **메타데이터 예산**: "새로운 지식 항목에 대한 유지 관리 오버헤드는 60초 이내"라는 엄격한 규칙. 가벼움을 유지하기 위해 `status`와 `last_verified`만 필수입니다.
3. **낙관적 컨텍스트 제어**: 비관적 잠금을 버전 비교로 대체합니다. 제출 시 버전 불일치를 확인하여 다중 에이전트 개발이 차단되는 것을 방지합니다.

---

## 👥 6. 라이선스 및 저작권 표시 (Credits)

본 프로젝트는 **MIT License**로 배포됩니다. 서드파티 도구의 저작권 및 라이선스 정보에 대해서는 [CREDITS.md](CREDITS.md)를 참조하십시오.

*ContextOps를 지원하는 훌륭한 오픈소스 프로젝트에 감사드립니다:*
* **[CodeGraph](https://github.com/colbymchenry/codegraph)** (Colby McHenry)
* **[RTK (Rust Token Killer)](https://github.com/rtk-ai/rtk)** (rtk-ai)

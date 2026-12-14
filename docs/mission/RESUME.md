# RESUME — B5-1 Mini Redis / M1.1 핵심 자료구조

- Updated: 2026-12-14
- Repo / Branch / Base SHA / HEAD: `hyun02063185-AX-beginner/Codyssey_B5-1` / `feat/m1-core` / `417f06f` (M0, Owner 승인·push 완료) / M1.1 커밋 (`git log -1`로 확인)
- Notion mission card / standard version: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 / v1.4 (2026-12-12)
- Phase / Gate: **M1.1 완료 — Owner 검토 대기** · START_GATE = PASS · FEATURE_GATE = **PARTIAL** (F-01~F-10 PASS, F-11~F-40 미구현) · STORY 이후 = 미진행
- Environment (2026-12-14 확인): Windows 11 Pro 10.0.26300 · PowerShell 7.7.0 + Git Bash · Python 3.14.6 (3.8 미설치) · Git 2.54.0 · Herdr TUI 0.9.5 · Claude Code 2.1.346 `claude-opus-5-5` (Lead) · Codex CLI 0.177.4 `gpt-6.2-sol` reasoning high, `-s workspace-write -a on-request --no-daemon`, pane PATH에서 WindowsApps 제외(Store판 pwsh 회피) · Codex rollout에 Full Access 전환 기록 없음 · Codex 폴더 신뢰 프롬프트는 Owner가 직접 승인
- Changed files: `mini_redis/{__init__,dlinkedlist,hashmap,minheap}.py`, `tests/{__init__,test_dlinkedlist,test_hashmap,test_minheap,test_constraints}.py`, `docs/design/{requirements,architecture,test-plan}.md`, `docs/mission/{RESUME,evidence}.md`, `README.md`
- Protected / untouched: `AGENTS.md`, `docs/mission/START.md`, `.gitignore`, `.gitattributes`
- Owner-verified facts: M0 커밋 417f06f push·승인. M1.1 설계 보완 지시(D-01·D-07·D-08·D-11·D-13·D-18 반영)

## QA

| 항목 | 명령 / 방법 | 결과 |
| --- | --- | --- |
| 단위 테스트 | `python -m unittest discover -s tests -v` (Python 3.14.6) | 39 / 39 PASS (Codex 1회, Lead 독립 1회) |
| 검사기 변형 확인 | 임시 사본에 위반 5종 주입 (`dict()`, `import heapq`, `append`, 순회 루프, `>=` 확장) | 5종 모두 실패로 검출 |
| 공백 검사 | `git diff --cached --check` | 커밋 직전 실행 |
| Python 3.8 | `ast.parse(feature_version=(3, 8))` + 주석 검사 | 문법 PASS · **실행 미검증** |

## 독립 검토 (Lead: Claude, 구현: Codex)

| 관점 | 판정 | 메모 |
| --- | --- | --- |
| F-01~F-10 대응 | PASS | 필수 메서드·필드·`(expire_at, key)` 모두 존재·테스트됨 |
| 직접 구현 원칙 | PASS | 핵심 모듈 import는 `typing`·`.dlinkedlist`뿐. 배열은 `[None] * n` + 인덱스. `list.pop/remove` 호출 없음(수동 확인) |
| DLL O(1) | PASS | 센티넬, 필수 6개 메서드에 반복문 없음, 분리·센티넬 노드 `ValueError` |
| 충돌·확장 | PASS | 강제 충돌 100키·실제 FNV 충돌 쌍, 6→8 유지·7→16, 재해싱 후 1,000키 보존, 축소 없음 |
| 힙 조건·배열 관리 | PASS | 매 단계 힙 조건·빈 칸 `None` 검사, 2→4 확장 경계 |
| 예외 테스트 누락 | 없음 (이번 범위) | Store 수준 엣지 케이스는 M1.2 |
| 구조·가독성 | PASS | 메서드마다 복잡도 docstring. `assert`는 타입 좁히기 용도뿐이며 동작에 영향 없음 |

Codex 보고 설계 이탈: hashmap이 `.dlinkedlist`를 import(체인 재사용 — 설계대로), capacity 검증에서 `bool` 거부(추가 방어, 문제없음). 수정 요청 없음.

## Herdr agents + boundaries

- Lead: Claude Opus 5.5 — 문서·검토·커밋. Codex: 구현·테스트 작성 (docs 수정 금지, commit 금지). Push·병합은 Owner.
- Codex 세션 `b51codex`(pane `w1:pJ`, session 01a274c7…)는 idle 상태로 유지 — M1.2에서 재사용하거나 Owner가 종료.

## Next responsible agent / step

1. **Owner:** `git push -u origin feat/m1-core` → 검토 → PR/병합 판단 (main 직접 병합 없음)
2. **M1.2 (제안):** `store.py` — Entry·LRU·TTL·used_memory 결합, 불변식 검사, T-ST/T-MEM/T-LRU/T-TTL. 이어서 M1.3 parser·commands·resp·cli + T-E2E.

## Pending Owner decisions

| ID | 질문 | 권고 |
| --- | --- | --- |
| Q2 | Python 3.8 실제 실행 확인 방법 (`py install 3.8` 사용자 범위 설치 / 교육장 Mac / 정적 검사만) | FEATURE_GATE 전 1회 실행 |
| Q3 | 보너스(B-1~B-5) 착수 여부·순서 | 필수 FEATURE_GATE 이후 |

## Push / merge / publish

- Push: **OWNER_PENDING** — `git push -u origin feat/m1-core`
- Merge: Owner 판단 (main 직접 병합 금지)

## Rebuild on a fresh Mac

`git clone https://github.com/hyun02063185-AX-beginner/Codyssey_B5-1.git` → `git switch feat/m1-core` → `python3 --version`(3.8+) → `python3 -m unittest discover -s tests -v` (39 PASS 기대)

## v1.1 기록

- WORK_LEVEL: L2
- LEAD_AGENT: Claude Opus 5.5 (설계 보완·독립 검토·문서·커밋)
- REVIEW_AGENT: Claude (Codex 구현물 독립 검토)
- REUSED_BASELINE: 417f06f 설계 문서
- QA_RUN: unittest 39/39 PASS ×2 (구현자·검토자), 변형 검출 5/5
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none (테스트 전체 재실행은 독립 검증 1회만)

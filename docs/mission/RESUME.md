# RESUME — B5-1 Mini Redis / M1.2 Store

- Updated: 2026-12-14
- Repo / Branch / Base SHA / HEAD: `hyun02063185-AX-beginner/Codyssey_B5-1` / `feat/m1-core` / `052d670` (M1.1, Owner push 완료) / M1.2 커밋 (`git log -1`로 확인)
- Notion mission card / standard version: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 / v1.4 (2026-12-12)
- Phase / Gate: **M1.2 완료 — Owner 검토 대기** · START_GATE = PASS · FEATURE_GATE = **PARTIAL** (자료구조 F-01~F-10 PASS, Store 도메인 동작 PASS, 출력·파싱·CLI M1.3) · STORY 이후 = 미진행
- Environment (2026-12-14 확인): Windows 11 Pro 10.0.26300 · PowerShell 7.7.0 + Git Bash · Python 3.14.6 (3.8 미설치) · Git 2.54.0 · Herdr TUI 0.9.5 · Claude Code 2.1.346 `claude-opus-5-5` (Lead) · Codex CLI 0.177.4 `gpt-6.2-sol` reasoning high, `-s workspace-write -a on-request --no-daemon`, pane PATH에서 WindowsApps 제외 · M1.1 세션 재사용, rollout에 Full Access 전환 0건
- Changed files (M1.2): `mini_redis/store.py`(신규), `tests/{fakeclock,test_store_string,test_memory_lru,test_ttl}.py`(신규), `tests/test_constraints.py`(store.py import 허용 목록·`time`·`math` 추가, 기존 금지 조건 유지), `docs/design/{requirements,architecture,test-plan}.md`, `docs/mission/{RESUME,evidence}.md`, `README.md`
- Unchanged / protected: `mini_redis/{dlinkedlist,hashmap,minheap}.py`(M1.1 그대로), `AGENTS.md`, `docs/mission/START.md`
- Owner-verified facts: M0 `417f06f`, M1.1 `052d670` push·승인. M1.2 지시의 설계 기준(D-07·D-08·D-11·D-13, lazy deletion, FakeClock)

## QA

| 항목 | 명령 / 방법 | 결과 |
| --- | --- | --- |
| 단위 테스트 | `python -m unittest discover -s tests -v` (Python 3.14.6) | **87 / 87 PASS** (기준 39 + 신규 48), Codex 1회·Lead 독립 1회 |
| 변형 검출 | 임시 사본에 Store 결함 8종 주입 | 8 / 8 검출 |
| 공백 검사 | `git diff --cached --check` | 커밋 직전 실행 |
| Python 3.8 | `ast.parse(feature_version=(3, 8))` + 주석 검사 | 문법 PASS · **실행 미검증** |

## 독립 검토 (Lead: Claude, 구현: Codex)

| 관점 | 판정 | 근거 |
| --- | --- | --- |
| 세 자료구조의 목적별 사용 | PASS | HashMap = 키→Entry, DLL = MRU/LRU 순서(node.data = key), MinHeap = `(expire_at, key)` 최소 만료 |
| LRU 이동에 전체 탐색 없음 | PASS | `entry.lru_node`로 `move_to_front`/`remove_node`, 제거 대상은 `peek_back()` |
| TTL 만료가 힙 기반 | PASS | `_purge_expired`는 힙 top이 `now` 이하인 동안만 pop. 키 전체 순회 없음 |
| 모든 삭제 경로의 used_memory | PASS | DEL·만료·LRU 제거·EXPIRE ≤ 0 모두 `_remove_entry` 한 곳을 거침. 변형 검출로 확인 |
| 실패 명령의 상태 보존 | PASS | OOM은 변경 전에 발생, 살아 있는 키의 값·TTL·LRU·카운터 보존(T-LRU-08). 이미 만료된 키 정리는 별개(D-07) |
| 공식 요구 vs 설계 선택 구분 | PASS | D-11·D-20~D-23을 설계 선택으로 기록, 요구 상태표에 PASS/PARTIAL 분리 |
| 테스트의 핵심 경계 누락 | 없음 | 만료 경계 `now == expire_at`, 한도 동일 엔트리, 연쇄 제거, 만료 후 한도 판정, stale 항목 3경로(재EXPIRE·DEL 재삽입·LRU 제거 재삽입) |

Codex 보고 설계 이탈: `set_maxmemory`의 음수는 `ValueError`, 비정수·`bool`은 `TypeError` — 브리프 의도와 같음(문서 반영). 핵심 모듈 변경 없음. 중대한 문제 없음 → 수정 없음.

## Backlog (비필수)

| ID | 내용 |
| --- | --- |
| BL-1 | stale 힙 항목 압축 (D-23) — `heap.size() > 2 × TTL 보유 키 수`일 때 재구성 |
| BL-2 | `_check_invariants`가 `assert`문 기반이라 `python -O`에서 무력화됨 → 명시적 예외로 바꾸면 최적화 모드에서도 동작 (테스트는 `-O` 없이 실행하므로 현재 영향 없음) |
| BL-3 | 시드 고정 무작위 연산 vs 참조 모델 비교 테스트를 저장소에 추가 (Codex가 일회성으로 5,000회 비교했다고 보고했으나 미보존) |
| BL-4 | 매우 큰 `seconds`(부동소수점 정밀도) 동작 확인 — M1.3에서 파싱 범위와 함께 결정 |

## Herdr agents + boundaries

- Lead: Claude Opus 5.5 — 설계 문서·독립 검토·커밋. Codex: 구현·테스트 (docs·핵심 모듈 수정 금지, commit 금지). Push·병합은 Owner.
- Codex 세션 `b51codex`(pane `w1:pJ`) idle 유지 — M1.3에서 재사용 가능.

## Next responsible agent / step

1. **Owner:** `git push origin feat/m1-core` → 검토
2. **M1.3 (제안):** `parser.py`(공백·큰따옴표·이스케이프), `resp.py`(Redis 스타일 출력), `commands.py`(명령 분기·인자 개수·정수 파싱 → 에러 문자열, OOMError → OOM 문자열), `cli.py`·`__main__.py`(REPL, exit/quit, UTF-8) + T-PAR/T-ERR/T-CLI/T-E2E, 원문 예시 E2E. 이후 FEATURE_GATE 판정.

## Pending Owner decisions

| ID | 질문 | 권고 |
| --- | --- | --- |
| Q2 | Python 3.8 실제 실행 확인 방법 (`py install 3.8` 사용자 범위 / 교육장 Mac / 정적 검사만) | FEATURE_GATE 전 1회 실행 |
| Q3 | 보너스(B-1~B-5) 착수 여부·순서 | 필수 FEATURE_GATE 이후 |

## Push / merge / publish

- Push: **OWNER_PENDING** — `git push origin feat/m1-core`
- Merge: Owner 판단 (main 직접 병합 금지)

## Rebuild on a fresh Mac

`git clone https://github.com/hyun02063185-AX-beginner/Codyssey_B5-1.git` → `git switch feat/m1-core` → `python3 --version`(3.8+) → `python3 -m unittest discover -s tests -v` (87 PASS 기대)

## v1.1 기록

- WORK_LEVEL: L3
- LEAD_AGENT: Claude Opus 5.5 (설계 보완·독립 검토·문서·커밋)
- REVIEW_AGENT: Claude (Codex 구현물 독립 검토)
- REUSED_BASELINE: `052d670` 39 tests PASS (핵심 모듈 무변경)
- QA_RUN: unittest 87/87 PASS ×2 (구현자·검토자), 변형 검출 8/8
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none (Codex 세션 재사용, 전체 테스트 독립 재실행 1회)

# RESUME — B5-1 Mini Redis / M1.3 CLI 통합

- Updated: 2026-12-14
- Repo / Branch / Base SHA / HEAD: `hyun02063185-AX-beginner/Codyssey_B5-1` / `feat/m1-core` / `59882f0` (M1.2, Owner push 완료) / M1.3 커밋 (`git log -1`로 확인)
- Notion mission card / standard version: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 (M1.3 착수 지시 확인) / v1.4 (2026-12-12)
- Phase / Gate: **M1.3 완료 — Owner 검토 대기** · START_GATE = PASS · FEATURE_GATE = **PARTIAL** — 필수 기능 F-01~F-40 PASS(3.14.6 자동 테스트 + Windows 콘솔 실측), 남은 조건은 C-01 Python 3.8 실제 실행뿐 · 학습 완료·제출·STORY 이후 = 미진행
- Environment (2026-12-14 확인): Windows 11 Pro 10.0.26300 · PowerShell 7.7.0 + Git Bash · Python 3.14.6 (3.8 미설치) · Git 2.54.0 · Herdr TUI 0.9.5 · Claude Code 2.1.346 `claude-opus-5-5` (Lead) · Codex CLI 0.177.4 `gpt-6.2-sol` reasoning high, `-s workspace-write -a on-request --no-daemon`, pane PATH에서 WindowsApps 제외 · M1.1~M1.3 같은 세션 재사용, rollout에 Full Access 전환 0건
- Changed files (M1.3): `mini_redis/{parser,resp,commands,cli,__main__}.py`(신규), `tests/{test_parser,test_resp,test_commands_errors,test_cli}.py`(신규), `tests/test_constraints.py`(모듈별 import 허용 목록, `io` 추가 — 금지 규칙 유지), `docs/evidence/m1.3-windows-console.txt`(신규), `docs/design/{requirements,architecture,test-plan}.md`, `docs/mission/{RESUME,evidence}.md`, `README.md`
- Unchanged / protected: `mini_redis/{dlinkedlist,hashmap,minheap,store}.py`, `AGENTS.md`, `docs/mission/START.md`
- Owner-verified facts: `417f06f`·`052d670`·`59882f0` push. GPT가 `59882f0`을 Python 3.12.16에서 87/87 재실행(Notion 기록)

## QA

| 항목 | 명령 / 방법 | 결과 |
| --- | --- | --- |
| 단위·통합 테스트 | `python -m unittest discover -s tests -v` (Python 3.14.6) | **121 / 121 PASS** (기준 87 + 신규 34), Codex 1회·Lead 독립 1회 |
| subprocess E2E | `python -m mini_redis`에 UTF-8 바이트 파이프 (테스트 내) | PASS |
| 변형 검출 | 임시 사본에 CLI 계층 결함 10종 주입 | 10 / 10 검출 |
| Windows 대화형 콘솔 (M-01·M-02) | Herdr pane PowerShell에서 실행, 실제 3.5초 대기 | PASS — [기록](../evidence/m1.3-windows-console.txt) |
| Python 3.8 | 제품·테스트 `ast.parse(feature_version=(3, 8))` + 3.9+ API 문자열 점검 | 문법 PASS · **실행 미검증** |
| 공백 검사 | `git diff --cached --check` | 커밋 직전 실행 |

## 독립 검토 (Lead: Claude, 구현: Codex)

| 관점 | 판정 | 근거 |
| --- | --- | --- |
| 계층 책임 분리 | PASS | parser = 토큰, commands = 검증·호출·에러 매핑, resp = 문자열, cli = 루프·인코딩, Store 무변경 |
| 필수 명령 10개 정상·오류 출력 | PASS | 원문 형식 그대로, 원문 에러 예시 3종 일치 |
| 정수 경계·오버플로 (D-24) | PASS | ASCII 10진만, 20자리 가드, maxmemory 0~2^63−1, seconds ±2^31 경계, 1만 자리 즉시 거부 |
| 실패 후 계속·상태 보존 | PASS | 검증 실패는 Store 미호출. 모든 에러 종류 뒤 정상 명령 확인 |
| UTF-8 | PASS | subprocess 파이프(`PYTHONUTF8=0`)·Windows 콘솔 모두 한글·이모지 정상, used_memory 정확 |
| 금지 제약 | PASS | 새 모듈도 `append`·`dict`·`set` 없음 — 예외 0건 |
| 공식 vs 설계 선택 구분 | PASS | D-24~D-26 설계 선택 표기, F-40 참고 예시 지위 명시 |

중대한 문제 없음 → 수정 없음.

## Backlog (비필수)

| ID | 내용 |
| --- | --- |
| BL-1 | stale 힙 항목 압축 (D-23) |
| BL-2 | `_check_invariants`의 `assert` → 명시적 예외 (`python -O` 대비) |
| BL-3 | 시드 고정 무작위 연산 vs 참조 모델 테스트 저장소화 |
| BL-4 | ~~큰 seconds~~ → M1.3 D-24로 해결 |
| BL-5 | `cli.py`가 `commands`의 내부 함수(`_arity_error`, `_ascii_upper`)를 import — 공개 이름으로 정리 |
| BL-6 | 제약 테스트: `mini_redis/`에 새 파일이 생기면 import 허용 목록이 없어도 통과 → 목록 없는 모듈은 실패하도록 |

## Herdr agents + boundaries

- Lead: Claude Opus 5.5 — 설계 문서·독립 검토·콘솔 실측·커밋. Codex: 구현·테스트 (docs·핵심 모듈·Store 수정 금지, commit 금지). Push·병합은 Owner.
- Codex 세션 `b51codex`(pane `w1:pJ`) idle 유지. Lead가 만든 콘솔 실측 pane은 종료함.

## Next responsible agent / step

1. **Owner:** `git push origin feat/m1-core` → 검토 → Python 3.8 확인 방법 결정(Q2) → FEATURE_GATE 판정 → PR·main 병합 판단
2. **Owner 실습(M2 학습):** 직접 `python -m mini_redis`를 타이핑해 원문 예시·한글 입력 확인 (이번 실측은 에이전트 입력)
3. 이후: 백로그 정리 여부, 보너스(Q3), M2 요구사항 수행 내역서

## Pending Owner decisions

| ID | 질문 | 권고 |
| --- | --- | --- |
| Q2 | Python 3.8 실제 실행 확인 방법 (`py install 3.8` 사용자 범위 / 교육장 Mac / 정적 검사만) | FEATURE_GATE 판정 전 1회 실행 |
| Q3 | 보너스(B-1~B-5) 착수 여부·순서 | FEATURE_GATE 이후 |

## Push / merge / publish

- Push: **OWNER_PENDING** — `git push origin feat/m1-core`
- Merge: Owner 판단 (main 직접 병합 금지)

## Rebuild on a fresh Mac

`git clone https://github.com/hyun02063185-AX-beginner/Codyssey_B5-1.git` → `git switch feat/m1-core` → `python3 --version`(3.8+) → `python3 -m unittest discover -s tests -v` (121 PASS 기대) → `python3 -m mini_redis`

## v1.1 기록

- WORK_LEVEL: L3
- LEAD_AGENT: Claude Opus 5.5 (설계 문서·독립 검토·콘솔 실측·커밋)
- REVIEW_AGENT: Claude (Codex 구현물 독립 검토)
- REUSED_BASELINE: `59882f0` 87 tests PASS (Store·핵심 모듈 무변경)
- QA_RUN: unittest 121/121 PASS ×2, 변형 검출 10/10, Windows 콘솔 실측 1회
- USAGE: Codex 세션 누적(M1.1~M1.3, rollout `token_count`): 입력 3,457,545 토큰(캐시 3,368,064), 출력 49,434(추론 9,373), 합계 3,506,979. Claude: 미측정
- TOKEN_WASTE_OBSERVED: none (세션 재사용, 전체 테스트 독립 재실행 1회)

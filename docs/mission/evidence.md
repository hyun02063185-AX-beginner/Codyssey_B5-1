# 실행 증거 색인 — B5-1

제출·동료평가·학습 콘텐츠에서 인용할 수 있는 **실제 실행 근거**만 기록한다. 추정·계획은 여기에 쓰지 않는다.

| 날짜 | 구분 | 내용 | 근거 (커밋 / 파일) | 결과 |
| --- | --- | --- | --- | --- |
| 2026-12-14 | 환경 | Windows 11 Pro 10.0.26300 · PowerShell 7.7.0 · Python 3.14.6 · Git 2.54.0 · Herdr 0.9.5 · Claude Code 2.1.346 · Codex CLI 0.177.4(미사용) | [RESUME.md](RESUME.md) Environment | 확인 |
| 2026-12-14 | 저장소 | 원격 `Codyssey_B5-1` 빈 저장소(PUBLIC) 확인 → clone → M0 초기 문서 커밋 | M0 초기 커밋 | 확인 |
| 2026-12-14 | 설계 검증 | FNV-1a 64 시험 벡터(`""`, `"a"`)와 한글 UTF-8 바이트 수(`이름`=6, `김철수`=9)를 Python 3.14.6에서 계산해 test-plan 기대값과 일치 확인 | [test-plan.md](../design/test-plan.md) T-HM-07, T-MEM-06 | 일치 |
| 2026-12-14 | M1.1 구현 | 이중 연결 리스트·FNV-1a 체이닝 해시맵·배열 기반 최소 힙 구현 (Codex), Lead 독립 검토 | `feat/m1-core` M1.1 커밋, `mini_redis/` | 완료 |
| 2026-12-14 | M1.1 테스트 | `python -m unittest discover -s tests -v` on Python 3.14.6 → 39 tests OK (구현자·검토자 각 1회) | [test-plan.md §6](../design/test-plan.md#6-실행-결과) | 39/39 PASS |
| 2026-12-14 | 검사기 검증 | 제약·O(1)·확장 테스트에 위반 5종을 임시 사본으로 주입 → 모두 실패 검출 | [RESUME.md](RESUME.md) QA | 5/5 검출 |
| 2026-12-14 | M1.2 구현 | Store: HashMap·LRU 리스트·만료 힙 결합, used_memory·maxmemory·evicted_keys, lazy deletion (Codex), Lead 독립 검토 | `feat/m1-core` M1.2 커밋, `mini_redis/store.py` | 완료 |
| 2026-12-14 | M1.2 테스트 | `python -m unittest discover -s tests -v` on Python 3.14.6 → 87 tests OK (구현자·검토자 각 1회). 원문 예시 도메인 재현: user:1 제거, used_memory 22, evicted_keys 1 | [test-plan.md §6](../design/test-plan.md#6-실행-결과) | 87/87 PASS |
| 2026-12-14 | 검사기 검증 | Store 결함 8종을 임시 사본에 주입 → 모두 실패 검출 | [RESUME.md](RESUME.md) QA | 8/8 검출 |
| 2026-12-14 | M1.3 구현 | parser·resp·commands·cli·`__main__` — 필수 명령 10개, 표준 에러, 정수 경계, UTF-8 REPL (Codex), Lead 독립 검토 | `feat/m1-core` M1.3 커밋 | 완료 |
| 2026-12-14 | M1.3 테스트 | `python -m unittest discover -s tests -v` on Python 3.14.6 → 121 tests OK (구현자·검토자 각 1회), subprocess UTF-8 E2E 포함 | [test-plan.md §6](../design/test-plan.md#6-실행-결과) | 121/121 PASS |
| 2026-12-14 | 검사기 검증 | CLI 계층 결함 10종 임시 사본 주입 → 모두 검출 | [RESUME.md](RESUME.md) QA | 10/10 검출 |
| 2026-12-14 | M-01 실측 | Windows 대화형 콘솔에서 원문 참고 예시 전체 재현, 실제 3.5초 대기 후 만료 확인, 원문 에러 3종 | [m1.3-windows-console.txt](../evidence/m1.3-windows-console.txt) | 일치 |
| 2026-12-14 | M-02 실측 | 같은 콘솔에서 `SET 이름 "김철수"`·이모지 값 SET/GET, `used_memory:41` | 같은 기록 | 일치 |

## 예정 (미실시)

- Python 3.8 실행 (M-03), 교육장 Mac 재개 (M-04)
- Owner 직접 타이핑 실습 (위 M-01·M-02는 에이전트가 pane에 입력을 전달한 실측)
- FEATURE_GATE Owner 판정

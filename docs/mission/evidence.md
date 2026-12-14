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

## 예정 (M1~M2, 미실시)

- 파서·출력·CLI 자동 테스트와 원문 예시 E2E (M1.3)
- 원문 실행 예시 재현 로그 (M-01), Windows 한글 입력 (M-02), Python 3.8 실행 (M-03), Mac 재개 (M-04)
- 기능 완료 판정(FEATURE_GATE): 요구 ID별 PASS / 미검증 / 예외

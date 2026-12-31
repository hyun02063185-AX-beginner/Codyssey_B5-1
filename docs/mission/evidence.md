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
| 2026-12-22 | M2 자료 준비 기준 | Notion 운영 표준 v1.4·미션 카드·비공개 Owner 제공 원문 및 Git START/RESUME 확인. 문서 브랜치가 승인된 구현 SHA에서 분기됐고 원격 feat/m1-core와 내용 차이 없음 | `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c` | 확인 |
| 2026-12-22 | Windows 자동 테스트 재검증 | Windows 11 (빌드 26300) · PowerShell 7.7.1 · Python 3.14.6에서 `python -m unittest discover -s tests -v` 2회 (0.448초, 0.372초) | [m2-windows-learning-cli.txt](../evidence/m2-windows-learning-cli.txt) | 121/121 PASS ×2 |
| 2026-12-22 | 해시 함수 실측 | 초기 버킷 8개에서 user:1=3, user:2=6, user:3=1, 이름=1. 학습 가이드의 충돌 예시 확인 | 같은 기록 | 일치 |
| 2026-12-22 | 실습 및 평가 시연 검증 | `python -m mini_redis` 실제 자식 프로세스 UTF-8 파이프, 세션별 초기화, 실습 6개·평가 시연 6개 세션. 162개 응답 비교(종료 제외), 모든 세션 종료 코드 0 | 같은 기록 | 12/12 PASS |
| 2026-12-22 | LRU·메모리·OOM | 30바이트 한도: GET 없이 user:1 제거·22바이트, GET 후 user:2 제거·24바이트. 한도 13 축소 시 13바이트·evicted 2, oversized overwrite OOM 및 기존 값 유지, 0 무제한에서 14바이트 성공 | 같은 기록 | 일치 |
| 2026-12-22 | UTF-8·TTL·오류 | 한글 15바이트, 이모지 엔트리 추가 후 24바이트, 삭제 후 0. EXPIRE 5 직후 TTL 4·5.5초 후 nil/-2, 3.5초 대기 후 덮어쓴 값·재삽입 키 유지, TTL 재설정 26 관찰, 오류 후 정상 명령·빈 세션 복원 확인 | 같은 기록 | 일치 |
| 2026-12-25 | AI 사전평가 기준 확인 | `git fetch origin` 및 main·학습자료 브랜치 별도 fetch, `git rev-parse`, `git diff --exit-code ed230c5 -- mini_redis tests` | 구현 `ed230c5`, 학습자료 `5b1b968` (원격 동일, Owner 승인), 원격 main `417f06f` | 구현·테스트 동일 |
| 2026-12-25 | 자동 테스트 재실행 | Windows Python 3.14.6 `python -m unittest discover -s tests -v` → Ran 121 tests in 0.389s, OK, 종료 코드 0. T-CON-01~05 포함 | [사전평가 근거 색인](pre-assessment.md) | 121/121 PASS |
| 2026-12-25 | 내부 자료구조 시연 명령 검증 | `python -m unittest -v tests.test_hashmap tests.test_dlinkedlist tests.test_minheap` → Ran 34 tests in 0.140s, OK | [시연 가이드](../peer-review.md#내부-자료구조-확인) | 34/34 PASS (전체 121개의 일부) |
| 2026-12-25 | Python 3.8 환경·문법 | `python --version` → 3.14.6, `py -0p` → 3.14 계열 2개, `Get-Command python3.8,python38 -All` → 표시 없음. `ast.parse(..., feature_version=(3,8))`로 제품·테스트 23개 파일 확인 | T-CON-02 및 추가 문법 파싱 | 문법 PASS, 3.8 실제 실행 미검증 |
| 2026-12-25 | CLI 문서 대조 | M1.3 콘솔 및 M2 로그 12세션(162응답)과 실습·시연 표 비교. KEYS 순서·TTL 경과 조건 반영. 기존 실행 예시 유지 | [M1.3 실측](../evidence/m1.3-windows-console.txt), [M2 실측](../evidence/m2-windows-learning-cli.txt) | 기존 증거와 일치 |
| 2026-12-25 | main 병합 가능성 | `git rev-list --left-right --count origin/main...HEAD` → 0 / 5 (기준 5b1b968), `git merge-base --is-ancestor origin/main HEAD` → 0 | [RESUME](RESUME.md) | fast-forward 가능 (실제 병합 미실시) |
| 2026-12-25 | 문서 링크 검사 | README·AGENTS·docs Markdown 12개 파일의 상대 경로 및 절 앵커 180개 확인 | 사전평가 문서 변경 | PASS (누락 0) |
| 2026-12-25 | AI 사전평가 1차 (Owner 전달) | 네이토 AI 평가 22:50:48, 14/17 PASS, #15~17 FAIL, 남은 기회 2회. 항목별 주제·개선 의견은 Owner 요약으로 기록, 질문 전문은 없음 | [1차 기록](ai-assessment-r1.md) | 82% |
| 2026-12-25 | M2.2 성능·메모리 측정 | `python docs/evidence/m2.2/bench_store.py` (Python 3.14.6). 키 1천·1만·10만 개. 10만 개에서 GET 평균 4.92us, 확장한 SET 최대 655.51ms, 10만 개 만료 정리 1251.75ms, 키당 Python 할당 530.8바이트(TTL 없음) | [bench-results.txt](../evidence/m2.2/bench-results.txt) | 측정 완료. 시간은 실행마다 달라짐 |
| 2026-12-25 | M2.2 정책·메모리 모델 비교 | `python docs/evidence/m2.2/policy_compare.py`. LFU 예시 구현을 무작위 명령 12,000개로 검산, TTL 동작 확인, LRU/LFU 제거 대상·적중률, 오버헤드 모델, 샤드 분포 | [policy-results.txt](../evidence/m2.2/policy-results.txt) | 검산 일치 |
| 2026-12-25 | M2.2 심화 시연 명령 | 시연 가이드 §9.2·9.4 표의 명령 23개를 실제 CLI 자식 프로세스에 입력하여 표와 비교 | [cli-demo.txt](../evidence/m2.2/cli-demo.txt) | 23/23 일치 |
| 2026-12-25 | M2.2 회귀 | `python -m unittest discover -s tests -v` → Ran 121 tests in 0.709s, OK. `git diff --exit-code ed230c5 -- mini_redis tests` → 0 | 작업 브랜치 `docs/b51-ai-review-improvements` | 121/121 PASS, 제품·테스트 변경 없음 |
| 2026-12-25 | AI 사전평가 2차 (Owner 전달) | 네이토 AI 평가 23:24:12, 17/17 PASS, #15~17 FAIL → PASS, 남은 기회 1회. 개선 의견은 Owner 요약으로 기록 | [2차 기록](ai-assessment-r2.md) | 100% |
| 2026-12-25 | M2.3 TTL 계산 예시 확인 | Store에 고정 시계를 넣어 EXPIRE 5 이후 100.3초 → 4, 104.5초 → 0, 105.0초 → -2 확인 (시작 100.0초) | [학습 5.2](../learning-guide.md#52-이-프로그램에서-ttl을-저장하는-방법) | 일치 |
| 2026-12-25 | M2.3 회귀 | `python -B -m unittest discover -s tests` → 121개 OK. `git diff --exit-code 68b8e8a -- mini_redis tests docs/evidence docs/advanced-topics.md docs/design docs/mission/ai-assessment-r1.md` → 0 | 작업 브랜치 `docs/b51-learning-ready` | 121/121 PASS, 보호 대상 변경 없음 |
| 2026-12-28 | M2.4 시연 프로그램 테스트 | `python -m unittest discover -s scripts` (Windows, Python 3.14.6) → Ran 19 tests in 4.178s, OK. 실제 3초 TTL 대기, 관찰 전후 상태 동일, 메뉴 복귀·종료·오류·화면 폭 48·80·120칸 포함 | [test_demo.py](../../scripts/test_demo.py) | 19/19 PASS |
| 2026-12-28 | M2.4 자동 점검 화면 | `python scripts/demo.py --auto` → 5개 중 5개 메뉴 완료. **TTL은 가상 시계** | [demo-auto-windows.txt](../evidence/m2.4/demo-auto-windows.txt) | 완료 |
| 2026-12-28 | M2.4 실제 콘솔 확인 | 에이전트가 숨은 Windows 콘솔과 ConPTY에 키를 입력. 한글 입출력, 메뉴 4 실제 시간 전체 진행, 프롬프트·만료 대기 중 Ctrl-C → 메뉴, 메뉴에서 Ctrl-C → 종료 코드 0. Ctrl-C 흐름 5회 반복. 처음에는 종료 때 Traceback이 나와 `read_line`에서 수정함 | 임시 스크립트로 실행, 로그는 저장소에 없음 | 일치 |
| 2026-12-28 | M2.4 회귀 | `python -m unittest discover -s tests -v` → 121개 OK. `git diff --exit-code ed230c5 -- mini_redis tests` → 0 | 작업 브랜치 `feature/b51-peer-demo` | 121/121 PASS, 제품·기존 테스트 변경 없음 |
| 2026-12-28 | M2.4 시연 테스트 수정 | Owner가 Windows 콘솔에서 `test_ttl_virtual_time_is_labelled` 실패를 발견. 앞의 19/19는 stdin이 콘솔이 아닌 실행이라 `read_line()`의 EOF 대기를 거치지 않았다. ConPTY에서 실패를 재현한 뒤 테스트 헬퍼 `menu()`가 `6`으로 종료하게 수정. `demo.py`는 변경 없음 | [test_demo.py](../../scripts/test_demo.py) | 콘솔·파이프 모두 시연 19/19, 제품 121/121, `--auto` 5/5 |
| 2026-12-31 | **학습자 직접 실습** (Owner 전달) | 교육장 Mac 터미널에서 Owner가 직접 입력. 기본 명령, LRU A/B, OOM, UTF-8, TTL 만료·재설정·덮어쓰기, 자동 테스트 `Ran 121 tests in 0.426s`, `OK` | [실습 가이드 §7](../hands-on-guide.md#7-학습자-기록). 원본 출력 파일은 저장소에 없음 | 전달받은 값이 모두 예상과 일치 |
| 2026-12-31 | Mac 환경 확인 (에이전트) | 같은 Mac에서 `python3 --version` → 3.9.6. 저장소 `e7492be`, 변경 없음. 별도로 `python3 -m unittest discover -s tests -t .` 실행 | [학습자 기록](../hands-on-guide.md#7-학습자-기록) | 121/121 PASS. Python 3.8 실행 환경은 없음 |

2026-12-14~28의 실행은 모두 에이전트 검증이다. 2026-12-31의 직접 실습은 Owner가 교육장 Mac에서 실행하고 결과를 전달했다. AI 사전평가 1·2차 결과는 Owner가 전달했고, 3차 평가는 하지 않았다.

## 예정 (미실시)

- Python 3.8 실행 (M-03). 자동 시연 프로그램의 Mac·3.8 실행도 포함
- Owner의 자기 설명·동료평가·제출 (M-01·M-02 및 2026-12-22 시연 검증은 에이전트 실행)
- FEATURE_GATE Owner 판정

# AI 사전평가 대비 근거 색인 — B5-1

> 이 문서는 **1차 평가 전에 에이전트가 한 자체 점검 기록**이다. 아래의 PASS는 AI 평가 문항의 판정이 아니며, main·평가 대기 등의 상태는 작성 당시의 것이다. 공식 AI 평가 결과(14/17)와 이후 보완은 [1차 평가 기록](ai-assessment-r1.md)에, 최종 결과(17/17)는 [2차 평가 기록](ai-assessment-r2.md)에 있다.

2026-12-25 · 구현 기준 `ed230c5` · 학습자료 기준 `5b1b968` (Owner 승인). Owner 제공 공식 원문(비공개 Notion)과 [요구사항 대응표](../design/requirements.md)를 대조하였다. 공식 평가 문항과 평가 대상 브랜치는 미확인이다. 아래는 원문의 학습 목표와 기능·제약별 근거 색인이다.

## 1. 공식 학습 목표 4개

| 학습 목표 (요약) | 실제 소스·설명할 지점 | 자동 테스트 근거 (재실행 PASS) | 실행 증거 및 학습·시연 위치 |
| --- | --- | --- | --- |
| 해시 함수와 체이닝 충돌 해결 | [hashmap.py](../../mini_redis/hashmap.py) `fnv1a_64`, `_bucket_index`, `_find_node`, `put`, `_resize`. UTF-8 해싱, 키 비교, 0.75 초과 시 확장 | [test_hashmap.py](../../tests/test_hashmap.py) T-HM-07~10: FNV 벡터, 자연·강제 충돌(100개), 6/8 유지·7번째 16칸, 1,000개 재해싱 후 보존 | [M2 로그](../evidence/m2-windows-learning-cli.txt)의 버킷 실측(user:3·이름=1). 학습 §2, 실습 §2, 시연 §2·6. CLI 저장·조회 결과와 내부 충돌·확장 단위 테스트를 함께 설명 |
| 해시맵 + 이중 연결 리스트의 O(1) LRU 추적 | [store.py](../../mini_redis/store.py) `Entry.lru_node`, `set/get`; [dlinkedlist.py](../../mini_redis/dlinkedlist.py) `_unlink`, `_link_after`, `move_to_front`. 해시 검색 평균 O(1)(키 길이·분포 가정), 노드 이동 O(1) | [test_dlinkedlist.py](../../tests/test_dlinkedlist.py) T-DL-07~09: 노드 동일성·양방향 연결·순회 차단 상태의 1만 노드 연산. [test_memory_lru.py](../../tests/test_memory_lru.py) T-LRU-01~04: 성공한 SET/GET과 순서 | M2 LRU A/B: GET 여부에 따라 제거 키 변경, 22/24바이트. 학습 §3·4.1, 실습 §3.1~3.2, 시연 §3.1·6. 전체 명령에는 충돌, 만료 정리, 확장 등 비용 추가 가능 |
| 최소 힙 기반 TTL 만료 | [minheap.py](../../mini_redis/minheap.py) `peek/push/pop`, `_heapify_up/down`; [store.py](../../mini_redis/store.py) `expire/ttl`, `_purge_expired`, `_expire_if_needed`. 가장 이른 후보 O(1) 조회, 현재 기한 비교·stale 폐기 | [test_minheap.py](../../tests/test_minheap.py) T-HP-01~08: 순서·튜플·2배 확장. [test_ttl.py](../../tests/test_ttl.py) T-TTL-01~14: FakeClock 경계, 덮어쓰기·재삽입·재설정·동시각 | M1.3 실제 3.5초 및 M2 실제 5.5초/3.5초 대기: nil/-2, 덮어쓴 값·재삽입 키·새 기한 보존. 학습 §5·6, 실습 §5, 시연 §5·6. 힙 순서·중복 조건은 단위 테스트로 확인 |
| 메모리 제한과 used_memory 갱신·LRU 제거 | [store.py](../../mini_redis/store.py) `_entry_nbytes`, `set`, `_remove_entry`, `_evict_until_fit`, `set_maxmemory/info_memory`. 만료 선행 정리 → OOM 판단 → 크기 증감 → 뒤 노드 반복 제거·evicted 누적 | [test_memory_lru.py](../../tests/test_memory_lru.py) T-MEM-01~07, T-LRU-05~09 및 [test_ttl.py](../../tests/test_ttl.py) T-TTL-07: 만료 우선, 여러 키 제거, OOM 보존, UTF-8 | M2 LRU A/B·한도 축소·OOM·UTF-8: 22/24, 13/14, 15/24/9/0바이트. 학습 §4·6, 실습 §3~4, 시연 §3~4·6. 한도 축소 즉시 제거는 D-11 |

4개 목표를 설명할 구현·테스트·자료가 확인되었다. 학습자의 직접 실습은 2026-12-31에 완료했고([실습 기록](../hands-on-guide.md#7-학습자-기록)) 자기 설명은 기록이 없다. [학습 가이드 §8](../learning-guide.md#8-자기-설명-확인)과 [동료평가 기록](../peer-review.md#8-동료평가-기록)에 실제 학습 결과를 기록한다.

## 2. 필수 기능과 개발 제약

세부 요구별 테스트 ID는 [요구사항 대응표 §1~2](../design/requirements.md), 테스트 내용은 [테스트 계획](../design/test-plan.md)을 참조한다. 학습·실습·시연은 각각 [학습 가이드](../learning-guide.md), [직접 실습 가이드](../hands-on-guide.md), [동료평가 시연 가이드](../peer-review.md)의 절 번호이다. PASS는 2026-12-25 전체 121개 테스트 재실행 및 소스 확인 결과이다. CLI 증빙은 [M1.3 콘솔](../evidence/m1.3-windows-console.txt)과 [M2 로그](../evidence/m2-windows-learning-cli.txt)의 기존 실측을 재사용하였다.

| 범위 | 구현·테스트 | 실측 / 교육 자료 위치 | 판정·미검증 |
| --- | --- | --- | --- |
| F-01~03 이중 연결 리스트 | §1 LRU 목표 (T-DL-01~09) | 학습 §3, 실습 §3, 시연 §3.1 | PASS. 내부 노드 연산은 단위 테스트 증거 |
| F-04~07 해시맵 | §1 해시 목표 (T-HM-01~10) | 학습 §2, 실습 §2, 시연 §2 | PASS. FNV-1a 채택·직접 구현(D-02) |
| F-08~10 최소 힙 | §1 TTL 목표 (T-HP-01~08) | 학습 §5, 실습 §5, 시연 §5 | PASS. 내부 힙 순서는 단위 테스트 증거 |
| F-11~21 기본 명령·만료·응답 | [store.py](../../mini_redis/store.py) 공개 키/목록 메서드 및 만료 정리, [commands.py](../../mini_redis/commands.py), [resp.py](../../mini_redis/resp.py). [test_store_string.py](../../tests/test_store_string.py), [test_ttl.py](../../tests/test_ttl.py), [test_memory_lru.py](../../tests/test_memory_lru.py), [test_resp.py](../../tests/test_resp.py), [test_cli.py](../../tests/test_cli.py) | M2 basic·TTL 로그의 SET/GET/DEL/EXISTS/DBSIZE/KEYS, 빈 값, 없는 키, 덮어쓰기. 학습 §1·4~6, 실습 §2·5, 시연 §2·5 | PASS |
| F-22~28 메모리 설정·회계·OOM | §1 메모리 목표, [commands.py](../../mini_redis/commands.py), [resp.py](../../mini_redis/resp.py), [test_commands_errors.py](../../tests/test_commands_errors.py), [test_cli.py](../../tests/test_cli.py) | M2 LRU/UTF-8/OOM, 정수 오류. 학습 §4·6, 실습 §3~4·6, 시연 §3~4 | PASS |
| F-29~32 TTL·만료 엣지 케이스 | §1 TTL 목표, [commands.py](../../mini_redis/commands.py), [test_cli.py](../../tests/test_cli.py) | M2 TTL, 없는 키/즉시 만료/옛 기한 이후 생존. 학습 §5~6, 실습 §5~6, 시연 §5 | PASS |
| F-33~39 REPL·오류·파싱 | [cli.py](../../mini_redis/cli.py), [parser.py](../../mini_redis/parser.py), [commands.py](../../mini_redis/commands.py), [resp.py](../../mini_redis/resp.py). [test_cli.py](../../tests/test_cli.py), [test_parser.py](../../tests/test_parser.py), [test_commands_errors.py](../../tests/test_commands_errors.py), [test_resp.py](../../tests/test_resp.py) | M1.3·M2 프롬프트, 오류 후 정상 실행, 공백/빈 값, exit/quit. 학습 §1·7, 실습 §2·6, 시연 §2·7 | PASS |
| F-40 참고 실행 예시 | [test_cli.py](../../tests/test_cli.py) T-E2E-01 | M1.3 콘솔, M2 LRU A·TTL·오류. 학습 §4~5, 실습 §3.1·5.1·6, 시연 §3.1·5.1 | 재현 PASS (참고 시나리오) |
| C-01 Python 3.8 이상 | [test_constraints.py](../../tests/test_constraints.py) T-CON-02/05, 제품·테스트 23개 파일 문법 파싱 | 이번 Python 3.14.6 전체 테스트, 학습 §7, 실습 §1, 시연 §1·6 | PARTIAL. 3.8 설치 확인되지 않아 실제 실행 미검증 |
| C-02~03 금지 자료형·직접 구현, 배열 허용 | 세 자료구조 모듈, Store·CLI 소스, [test_constraints.py](../../tests/test_constraints.py) T-CON-01/05. 고정 배열·인덱스 복사와 모듈별 import 확인 | 이번 제약 검사·소스 리뷰, M2 버킷 실측, 학습 §1~3·5·7, 실습 §1, 시연 §2·6 | PASS. 테스트 코드의 비교용 컬렉션은 D-01 허용 |
| C-04~05 모듈 분리·docstring | 세 자료구조 모듈, [test_constraints.py](../../tests/test_constraints.py) T-CON-03/04 | 이번 제약 검사, 학습 §7, 실습 §1, 시연 §1·6 | PASS |
| C-06 기능 범위 | [아키텍처](../design/architecture.md), `mini_redis/` 전체 모듈 | M2 세션 종료·재실행 시 빈 저장소. README 구현 결과, 학습 §1, 실습 §1·6, 시연 §7 | PASS (소스 리뷰·CLI 동작 확인) |

## 3. 평가 전 확인 사항

- F-01~39 충족, F-40 참고 실행 재현, C-02~06 충족 확인. 보너스 B-1~5는 별도 범위이며 D-01~26 설계 선택은 기존 대응표를 따른다.
- Python 3.8 실제 실행(M-03), 교육장 Mac 재개(M-04)는 미검증이다. FEATURE_GATE는 PARTIAL이다.
- 공식 평가 문항·평가 플랫폼의 대상 브랜치를 확인해야 한다. 현재 원격 main은 초기 문서 커밋 `417f06f`이고 구현과 학습자료는 작업 브랜치에 있다. [RESUME](RESUME.md)에 Git 비교·병합 준비 상태를 기록하였다.
- Owner 자기 설명·직접 실행·동료평가·제출은 미진행이다. 에이전트 검증은 [evidence](evidence.md)에 기록하였다. AI 사전평가는 Owner 검토 및 승인 대기 상태이다.

# AI 사전평가 2차 결과 기록 (2026-12-25)

| 항목 | 내용 |
| --- | --- |
| 평가 | 네이토 AI 사전평가 2차 |
| 평가 시각 | 2026-12-25 23:24:12 |
| 결과 | **17/17 PASS (100%)** |
| 1차와 비교 | 14/17 (82%) → 17/17 (100%). #15 LFU, #16 대규모 병목, #17 메모리 모델 변경이 FAIL에서 PASS로 바뀜 |
| 남은 평가 기회 | 1회 (3차 평가는 실행하지 않음) |
| 출처 | Owner의 작업 지시 "B5-1 M2.3 — AI 2차 평가 결과 기록 및 학습 준비 마감" |
| 당시 저장소 상태 | main `68b8e8a` (2026-12-25 23:23:05 병합). 평가기가 읽은 커밋·브랜치는 확인하지 못했다 |

## 1. 이 기록의 범위

이 문서는 **Owner가 전달한 평가 결과의 요약**을 옮긴 것이다. 평가 질문의 전문이 아니며, 전문은 받지 못했다. 1차 결과는 [1차 기록](ai-assessment-r1.md)에 그대로 보존한다.

종합 평가(요약): 문자열 명령, LRU/TTL, 자료구조, 에러 형식, REPL 구현과 문서가 일관된다. 일부 항목은 문서 근거 중심이므로 실행 로그를 함께 확인하면 더 명확하다. 이 의견에 따라 3절에서 항목마다 실행 로그를 연결했다.

**AI 평가 통과는 학습 완료를 뜻하지 않는다.** 평가 대상은 저장소의 코드와 문서이다. Owner의 직접 실습, 자기 설명, 동료평가, 제출은 아직 진행하지 않았다.

## 2. 항목별 결과와 설명 위치

| # | 2차 결과 | 개선 의견 (요약) | 의견에 답하는 자료 |
| ---: | --- | --- | --- |
| 1 | PASS | SET/GET의 순서 갱신 예시 | [학습 4.1](../learning-guide.md#41-가장-오래-사용되지-않은-키를-선택하는-방법)의 순서 변화 |
| 2 | PASS | 메모리 초과 제거 기준과 우선순위 | [학습 4.2](../learning-guide.md#42-바이트-단위-메모리-계산)의 처리 순서 |
| 3 | PASS | INFO memory 출력 예시 | [시연 3.1](../peer-review.md#31-조회-여부에-따른-제거-차이) |
| 4 | PASS | 만료 시각과 남은 초 계산 예시 | [학습 5.2](../learning-guide.md#52-이-프로그램에서-ttl을-저장하는-방법). 숫자 예시가 없어 이번에 한 문단 추가 |
| 5 | PASS | 오류 유형별 출력 예시 | [시연 2](../peer-review.md#2-시연-1--기본-저장조회삭제와-cli), OOM은 [시연 3.2](../peer-review.md#32-oom과-설정-변경) |
| 6 | PASS | 연결 리스트 삽입·삭제의 상수시간 근거 | [학습 3.2](../learning-guide.md#32-노드의-위치를-이미-안다면-o1) |
| 7 | PASS | 한글 키 해싱과 인덱스 산출 예시 | [학습 2.2](../learning-guide.md#22-이-프로그램의-해시-함수) 표의 `이름` 행 |
| 8 | PASS | 충돌 시 동일 버킷의 체이닝 과정 | [학습 2.3](../learning-guide.md#23-충돌과-재해싱)의 3단계 |
| 9 | PASS | 확장 전후 버킷 수와 재배치 | [학습 2.3](../learning-guide.md#23-충돌과-재해싱), 옮겨지는 번호는 2.2의 표 |
| 10 | PASS | 해시맵의 조회와 연결 리스트의 순서 유지 책임 | [학습 6](../learning-guide.md#6-세-자료구조의-통합-동작)의 구조도와 상황별 표 |
| 11 | PASS | GET 성공 시 LRU 노드 이동 경로 | [학습 4.1](../learning-guide.md#41-가장-오래-사용되지-않은-키를-선택하는-방법) |
| 12 | PASS | 최소 힙의 최솟값 우선 검색 장점 | [학습 5.3](../learning-guide.md#53-힙-연산), [시연 6](../peer-review.md#6-예상-질문과-답변)의 힙 질문 |
| 13 | PASS | 만료 제거와 LRU 제거의 처리 흐름 차이 | [학습 4.2](../learning-guide.md#42-바이트-단위-메모리-계산), [학습 6](../learning-guide.md#6-세-자료구조의-통합-동작) 표의 "DEL·만료"와 "한도 초과" 행 |
| 14 | PASS | GET의 조회·만료 삭제·순서 갱신 흐름 | [학습 6](../learning-guide.md#6-세-자료구조의-통합-동작)의 GET 표 |
| 15 | PASS (1차 FAIL) | LFU 빈도 버킷과 정책 변경점 | [심화 Side 1](../advanced-topics.md#side-1--lru와-lfu), [시연 9.2](../peer-review.md#92-15-lru를-lfu로-바꾼다면) |
| 16 | PASS (1차 FAIL) | 병목별 개선 방향, 샤딩과 I/O 제한 | [심화 Side 2](../advanced-topics.md#side-2--10만-개-데이터의-성능과-병목), [시연 9.3](../peer-review.md#93-16-키가-10만-개가-된다면) |
| 17 | PASS (1차 FAIL) | 실제 메모리와 채점 기준의 차이 및 보정 전후 비교 | [심화 Side 3](../advanced-topics.md#side-3--메모리-모델과-오버헤드), [시연 9.4](../peer-review.md#94-17-메모리-계산식을-바꾼다면) |

## 3. 요구사항별 실행 로그와 코드 근거

모두 이전에 저장한 로그이며 이번에 새로 측정하지 않았다. 로그 번호(L)는 GitHub에서 열면 해당 줄로 이동한다. 전체 요구사항의 구현·테스트 대응은 [요구사항 대응표](../design/requirements.md)와 [자체 점검 색인](pre-assessment.md)에 있다.

| # | 요구사항 | 실행 로그에서 볼 것 | 코드 | 테스트 |
| ---: | --- | --- | --- | --- |
| 1 | F-13, F-15~17, F-19~21 | [기본 명령](../evidence/m2-windows-learning-cli.txt#L260-L286), [GET 뒤 제거 대상이 바뀜](../evidence/m2-windows-learning-cli.txt#L325-L344) | [store](../../mini_redis/store.py) `set`, `get` | T-ST-01~07, T-LRU-02~03 |
| 2 | F-22, F-26~28 | [GET 없이 user:1 제거](../evidence/m2-windows-learning-cli.txt#L304-L321), [한도 13으로 축소](../evidence/m2-windows-learning-cli.txt#L345-L350) (D-11) | [store](../../mini_redis/store.py) `set_maxmemory`, `_evict_until_fit` | T-MEM-01~03, T-LRU-05~06 |
| 3 | F-24, F-25 | [INFO memory 세 줄](../evidence/m2-windows-learning-cli.txt#L338-L341) | [resp](../../mini_redis/resp.py) `info_memory` | T-MEM-04~06 |
| 4 | F-11, F-29~32 | [EXPIRE 5 → TTL 4 → 만료 후 nil, -2](../evidence/m2-windows-learning-cli.txt#L402-L419) | [store](../../mini_redis/store.py) `expire`, `ttl` | T-TTL-01~08 |
| 5 | F-28, F-35~38 | [명령·인자·정수·따옴표 오류](../evidence/m2-windows-learning-cli.txt#L287-L296), [OOM](../evidence/m2-windows-learning-cli.txt#L353-L354) | [commands](../../mini_redis/commands.py) `execute`, `parse_int` | T-ERR-01~03, T-LRU-08 |
| 6 | F-01~03 | CLI에 보이지 않는 내부 동작. [단위 테스트 34/34 기록](evidence.md) | [dlinkedlist](../../mini_redis/dlinkedlist.py) `_link_after`, `_unlink` | T-DL-05~09 |
| 7 | F-05 | [키 4개의 실제 버킷 번호](../evidence/m2-windows-learning-cli.txt#L15-L20) | [hashmap](../../mini_redis/hashmap.py) `fnv1a_64`, `_bucket_index` | T-HM-07 |
| 8 | F-06 | [user:3과 이름이 모두 1번](../evidence/m2-windows-learning-cli.txt#L18-L19). 체인 연결은 단위 테스트로 확인 | [hashmap](../../mini_redis/hashmap.py) `put`, `_find_node` | T-HM-08 |
| 9 | F-07 | [10만 개 삽입 중 버킷이 2배씩 늘어난 기록](../evidence/m2.2/bench-results.txt#L13-L19). 8 → 16칸은 단위 테스트로 확인 | [hashmap](../../mini_redis/hashmap.py) `_resize` | T-HM-09~10 |
| 10 | F-13, F-16, F-18 | [조회 결과와 제거 결과가 함께 나타남](../evidence/m2-windows-learning-cli.txt#L332-L344) | [store](../../mini_redis/store.py) `Entry`, `_remove_entry` | T-ST-05, T-LRU-01~03 |
| 11 | F-03, F-16 | [GET user:1 뒤 user:2가 제거됨](../evidence/m2-windows-learning-cli.txt#L332-L337) | [store](../../mini_redis/store.py) `get`, [dlinkedlist](../../mini_redis/dlinkedlist.py) `move_to_front` | T-LRU-03, T-DL-07 |
| 12 | F-08~10, F-32 | [만료 결과](../evidence/m2-windows-learning-cli.txt#L411-L415). 꺼내는 순서는 단위 테스트로 확인 | [minheap](../../mini_redis/minheap.py) `peek`, `pop` | T-HP-05~06, T-TTL-13 |
| 13 | F-11, F-25~27 | [LRU 제거: evicted 1 → 2](../evidence/m2-windows-learning-cli.txt#L338-L350), [만료: used 0, evicted 0](../evidence/m2-windows-learning-cli.txt#L411-L419) | [store](../../mini_redis/store.py) `_purge_expired`, `_evict_until_fit` | T-LRU-07, T-TTL-07 |
| 14 | F-11, F-15~16 | [성공](../evidence/m2-windows-learning-cli.txt#L332-L333), [없는 키](../evidence/m2-windows-learning-cli.txt#L281-L284), [만료된 키](../evidence/m2-windows-learning-cli.txt#L411-L413) | [store](../../mini_redis/store.py) `get`, `_expire_if_needed` | T-LRU-03~04, T-TTL-05 |
| 15 | 공식 요구 아님 (심화) | [LRU가 자주 쓴 a를 제거](../evidence/m2.2/cli-demo.txt#L4-L33), [LFU와 비교](../evidence/m2.2/policy-results.txt#L5-L31) | [policy_compare.py](../evidence/m2.2/policy_compare.py) (학습용 예시, 제품 아님) | 스크립트의 자체 검산 |
| 16 | 공식 요구 아님 (심화) | [확장](../evidence/m2.2/bench-results.txt#L11-L21), [만료](../evidence/m2.2/bench-results.txt#L43-L51), [스레드·프로세스](../evidence/m2.2/bench-results.txt#L53-L57), [계층별 비용](../evidence/m2.2/bench-results.txt#L59-L64) | [bench_store.py](../evidence/m2.2/bench_store.py) | 측정 기록 |
| 17 | F-25와 비교하는 심화 | [실제 메모리](../evidence/m2.2/bench-results.txt#L66-L82), [보정 전후 비교](../evidence/m2.2/policy-results.txt#L44-L47), [EXPIRE 뒤에도 used 8](../evidence/m2.2/cli-demo.txt#L42-L57) | [store](../../mini_redis/store.py) `_entry_nbytes`, [policy_compare.py](../evidence/m2.2/policy_compare.py) | T-MEM-05~06 (공식 계산식) |

로그는 모두 에이전트가 실행한 것이다. Owner가 직접 입력한 기록이 아니므로 학습 증빙으로 쓰지 않는다.

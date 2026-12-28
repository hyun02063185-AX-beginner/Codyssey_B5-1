# Mini Redis 동료평가 시연 가이드

> 메뉴를 따라 자동으로 시연하려면 [동료평가 시연 안내서](peer-demo.md)를 본다(`python scripts/demo.py`). 이 문서는 명령을 직접 입력하는 상세 시연과 질의응답, AI 평가 항목의 근거이다.

이 문서는 [학습 가이드](learning-guide.md)의 원리를 [직접 실습 가이드](hands-on-guide.md)에서 확인한 뒤 동료평가에서 순차적으로 설명하기 위한 시연 자료이다. 실제 프로그램 실행 결과를 관찰하며 핵심 코드와 연결하여 설명한다.

시연 절차는 M1.3 구현 커밋 `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`과 2026-12-22 Windows 검증 결과를 기준으로 한다. 평가자가 요구하는 공식 평가 방식이 별도로 있다면 그 절차를 따른다. 학습자 직접 평가 상태는 미진행이다.

## 1. 실행 준비

저장소 루트에서 PowerShell을 열고 아래를 실행한다.

```powershell
python --version
python -m unittest discover -s tests -v
python -m mini_redis
```

2026-12-25 검증 환경은 Python 3.14.6이며 자동 테스트 121개 통과가 재확인되었다. Python 3.8 문법 검사는 통과했지만 3.8에서의 실제 실행은 미검증이다.

처음에는 `mini-redis>`에서 아래 첫 실습을 시작한다. 각 시연 묶음이 끝날 때 `quit`으로 종료하고 PowerShell에서 `python -m mini_redis`를 다시 실행하여 빈 저장소로 돌아온다. 표의 명령은 Mini Redis 프롬프트 뒤에 직접 입력한다.

### 내부 자료구조 확인

CLI에서 보이는 저장·조회·제거 결과와 함께 내부 동작의 근거를 제시한다. REPL을 열기 전이나 `quit` 후 PowerShell로 다음 단위 테스트를 실행할 수 있다(2026-12-25 에이전트 실행 34/34 PASS).

```powershell
python -m unittest -v tests.test_hashmap tests.test_dlinkedlist tests.test_minheap
```

- [해시맵 테스트](../tests/test_hashmap.py) T-HM-07~10에서 FNV-1a 벡터, 동일 버킷 충돌, 6개 유지·7번째 삽입 시 확장 및 재해싱 보존을 확인한다.
- [연결 리스트 테스트](../tests/test_dlinkedlist.py) T-DL-07~09에서 노드 동일성·양방향 연결과 1만 노드에서 순회를 막은 상태에서도 삽입·삭제·이동 성공을 확인한다.
- [최소 힙 테스트](../tests/test_minheap.py) T-HP-01~08에서 루트 최소값, pop 순서, 기한 튜플 비교, 배열 확장과 힙 조건을 확인한다.

공식 학습 목표별 소스·테스트·시연의 연결은 [사전평가 근거 색인](mission/pre-assessment.md)을 참조한다. §6과 §9의 질문은 학습용이다. AI 평가 17개 항목(2차 17/17 PASS)의 시연·설명 위치는 [§9](#9-심화-질문과-ai-평가-항목-연결)에 있다. 평가 질문의 전문은 확보하지 못했다.

## 2. 시연 1 — 기본 저장·조회·삭제와 CLI

| 입력 명령 | 확인 결과 |
| --- | --- |
| `DBSIZE` | `(integer) 0` |
| `KEYS` | `(empty array)` |
| `SET item "hello world"` | `OK` |
| `GET item` | `"hello world"` |
| `EXISTS item` | `(integer) 1` |
| `DBSIZE` | `(integer) 1` |
| `KEYS` | `1. "item"` |
| `TTL item` | `(integer) -1` |
| `SET item ""` | `OK` |
| `GET item` | `""` |
| `DEL item` | `(integer) 1` |
| `GET item` | `(nil)` |
| `DBSIZE` | `(integer) 0` |

오류가 발생해도 프로그램이 계속 실행됨을 확인한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `HELLO` | `(error) ERR unknown command 'HELLO'` |
| `GET` | `(error) ERR wrong number of arguments for 'GET' command` |
| `CONFIG SET maxmemory abc` | `(error) ERR value is not an integer or out of range` |
| `SET broken "oops` | `(error) ERR unbalanced quotes in request` |
| `KEYS *` | `(error) ERR wrong number of arguments for 'KEYS' command` |
| `set ok yes` | `OK` |
| `get ok` | `"yes"` |

설명할 코드와 동작

- [cli.py](../mini_redis/cli.py) `repl` → [parser.py](../mini_redis/parser.py) `tokenize` → [commands.py](../mini_redis/commands.py) `execute` → [store.py](../mini_redis/store.py) `Store.set/get` → [resp.py](../mini_redis/resp.py) 출력의 순서를 설명한다.
- [hashmap.py](../mini_redis/hashmap.py)에서 `fnv1a_64`, `_bucket_index`, `_find_node`를 보여 주며 키 문자열이 해시값과 버킷 인덱스로 변환되고 체인에서 문자열 비교로 찾는 과정을 설명한다.
- 서로 다른 키가 같은 버킷에 들어가도 별도 노드가 유지된다. 적재율 0.75를 초과할 경우 `_resize`가 재해싱한다. 이는 CLI의 키 결과로 관찰할 수 있는 동일 데이터 보존과 관련된 내부 동작이다. 내부 충돌 및 확장 조건은 소스와 [test_hashmap.py](../tests/test_hashmap.py)의 테스트를 근거로 설명한다.

`quit` 후 다음 세션으로 이동한다.

## 3. 시연 2 — 메모리 제한과 LRU

### 3.1 조회 여부에 따른 제거 차이

먼저 A를 실행한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `CONFIG SET maxmemory 30` | `OK` |
| `SET user:1 Alice` | `OK` |
| `SET user:2 Bob` | `OK` |
| `SET user:3 Charlie` | `OK` |
| `GET user:1` | `(nil)` |
| `INFO memory` | 아래 출력 |
| `KEYS` | user:2 및 user:3 |

```text
used_memory:22
maxmemory:30
evicted_keys:1
```

`quit` 후 다시 실행하여 B를 시연한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `CONFIG SET maxmemory 30` | `OK` |
| `SET user:1 Alice` | `OK` |
| `SET user:2 Bob` | `OK` |
| `GET user:1` | `"Alice"` |
| `SET user:3 Charlie` | `OK` |
| `GET user:2` | `(nil)` |
| `INFO memory` | 아래 출력 |
| `KEYS` | user:1 및 user:3 |

```text
used_memory:24
maxmemory:30
evicted_keys:1
```

두 시연에서 KEYS 목록 번호나 순서는 달라도 된다. 11+9+13=33바이트로 한도 30을 넘어간다. A는 user:1(11바이트)을 제거하여 22, B는 GET에 의해 user:2(9바이트)를 제거하여 24바이트가 된다. 두 경우 모두 한 키가 LRU로 제거되어 eviction 횟수는 1이다.

설명할 코드와 동작

- [store.py](../mini_redis/store.py)의 Entry는 `lru_node` 참조를 가진다. 해시맵에서 Entry를 찾으면 LRU 리스트 내 노드의 위치를 바로 알 수 있다.
- [dlinkedlist.py](../mini_redis/dlinkedlist.py)의 `move_to_front`는 `_unlink`와 `_link_after`로 노드를 MRU 위치에 옮긴다. 앞과 뒤 노드 참조만 처리하므로 이동 비용은 O(1)이다.
- `Store.set`은 크기와 사용량을 갱신하고 `_evict_until_fit`에서 가장 뒤에 있는 키를 해시맵에서 찾아 제거한다. 여러 키를 제거해야 하면 반복 실행한다.
- 해시맵 조회는 평균 O(1)이지만 키 길이·체인 길이와 만료 정리 등은 전체 명령의 비용에 영향을 준다.

### 3.2 OOM과 설정 변경

B의 상태에서 계속 입력한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `CONFIG SET maxmemory 13` | `OK` |
| `INFO memory` | used_memory:13, maxmemory:13, evicted_keys:2 |
| `GET user:3` | `"Charlie"` |
| `SET user:3 12345678` | 아래 OOM 오류 |
| `GET user:3` | `"Charlie"` |
| `INFO memory` | used_memory:13, maxmemory:13, evicted_keys:2 |
| `CONFIG SET maxmemory 0` | `OK` |
| `SET user:3 12345678` | `OK` |
| `INFO memory` | used_memory:14, maxmemory:0, evicted_keys:2 |

```text
(error) OOM command not allowed when used_memory > 'maxmemory'
```

한도를 축소하면 사용량이 한도 이하가 될 때까지 LRU 키를 즉시 제거하는 규칙은 D-11이다. 크기가 14바이트인 엔트리 자체가 한도 13을 초과하여 SET 실패한 것을 보여 준다. 살아 있는 기존 값이 보존되고, 0으로 한도를 해제하면 SET이 성공한다.

종료 후 새 세션을 준비한다.

## 4. 시연 3 — UTF-8 메모리 계산

| 입력 명령 | 확인 결과 |
| --- | --- |
| `SET 이름 "김철수"` | `OK` |
| `INFO memory` | used_memory:15, maxmemory:0, evicted_keys:0 |
| `GET 이름` | `"김철수"` |
| `SET emoji "😀"` | `OK` |
| `INFO memory` | used_memory:24, maxmemory:0, evicted_keys:0 |
| `DEL 이름` | `(integer) 1` |
| `INFO memory` | used_memory:9, maxmemory:0, evicted_keys:0 |
| `DEL emoji` | `(integer) 1` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

한글 음절은 각 3바이트이므로 (2+3)×3=15바이트이다. 영어 키 emoji는 5바이트이고 이모지 😀는 4바이트이므로 9바이트를 추가한다. [store.py](../mini_redis/store.py)의 `_entry_nbytes`가 두 문자열의 UTF-8 인코딩 길이를 더한다. DEL은 이 크기를 사용량에서 차감하지만 LRU 제거 카운터는 증가하지 않는다. 공식 메모리 산식의 범위는 키·값 데이터 크기이다.

종료 후 새 세션을 준비한다.

## 5. 시연 4 — TTL과 Lazy Deletion

### 5.1 정상 만료 확인

| 입력 명령 | 확인 결과 |
| --- | --- |
| `SET temp x` | `OK` |
| `TTL temp` | `(integer) -1` |
| `EXPIRE temp 5` | `(integer) 1` |
| `TTL temp` (즉시) | `(integer) 4` (실측, 살아 있는 동안 0~5) |
| 5초 이상 대기 후 `GET temp` | `(nil)` |
| `TTL temp` | `(integer) -2` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

시연에서는 약 6초 기다린다(실측은 5.5초). TTL은 정수 초이며 입력 사이의 시간이 지나므로 결과가 달라질 수 있다. 즉시 조회할 시간을 놓쳤다면 이 묶음을 다시 실행한다.

### 5.2 덮어쓰기와 옛 만료 후보

동일 세션에서 EXPIRE 후 SET을 3초 이내에 연속으로 실행한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `SET temp old` | `OK` |
| `EXPIRE temp 3` | `(integer) 1` |
| `SET temp new` | `OK` |
| `TTL temp` | `(integer) -1` |
| 3초 이상 대기 후 `GET temp` | `"new"` |
| `TTL temp` | `(integer) -1` |
| `EXPIRE temp 0` | `(integer) 1` |
| `EXISTS temp` | `(integer) 0` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

실제 프로그램 검증에서 3.5초를 기다렸다. SET 덮어쓰기 전에 이미 만료되면 덮어쓰기의 TTL 초기화를 제대로 관찰하지 못하므로 짧은 명령을 미리 준비한다.

설명할 코드와 동작

- [minheap.py](../mini_redis/minheap.py) `push`, `peek`, `pop`, `_heapify_up`·`_heapify_down`을 보여 주며 완전 이진 트리의 가장 이른 후보가 루트에 있는 이유를 설명한다.
- [store.py](../mini_redis/store.py) `expire`는 힙에 (만료 시각, 키)를 넣고 Entry에도 시각을 기록한다. `_purge_expired`는 기한이 지난 힙 레코드를 꺼내 현재 Entry의 만료 시각과 비교한다.
- SET으로 TTL이 초기화된 후 힙에 남아 있는 오래된 레코드는 시각이 맞지 않으므로 폐기된다. 실제 값이 유지되는 시연 결과로 지연 삭제 원리를 설명한다.
- 키를 삭제할 때 `_remove_entry`가 해시맵, LRU 노드, 메모리 사용량을 함께 정리한다.

추가 질문이 있으면 [실습 가이드 5.3절](hands-on-guide.md#53-삭제재삽입과-ttl-재설정)의 삭제 후 재삽입과 TTL 재설정을 시연한다. 만료 시간 정리의 정확성은 [test_ttl.py](../tests/test_ttl.py)의 FakeClock 테스트와 실제 시연으로 확인한다.

## 6. 예상 질문과 답변

아래 답변은 코드와 관찰 결과를 설명하기 위한 예시이다. 학습자는 직접 실습한 후 자기 말로 바꾸어 설명한다.

| 질문 | 답변 예시 |
| --- | --- |
| 해시맵은 키를 어떻게 찾는가? | FNV-1a로 UTF-8 바이트를 해싱한 뒤 버킷 인덱스를 계산한다. 해당 버킷의 체인 안에서 키가 일치하는 노드를 찾는다. |
| 두 키가 같은 버킷을 가리키면 데이터가 덮어써지는가? | 문자열 키가 같을 때 해당 항목을 갱신한다. 다른 키가 충돌하면 연결 리스트의 별도 노드로 유지한다. |
| 재해싱은 언제 하고 왜 필요한가? | 새로운 키가 추가되어 적재율이 0.75를 초과하면 버킷 수를 2배로 늘린다. 새 버킷 수에 맞게 각 기존 키의 인덱스를 다시 계산한다. |
| LRU에서 이중 연결 리스트를 쓰는 이유는 무엇인가? | 양방향 참조를 가진 노드는 해당 노드를 알면 앞뒤 연결을 바꾸어 삭제하거나 이동할 수 있다. 해시맵의 Entry가 LRU 노드를 참조하므로 전체 리스트를 검색할 필요가 없다. |
| GET 한 번으로 제거되는 키가 바뀌는 이유는 무엇인가? | 성공한 GET은 노드를 MRU로 이동한다. 한도가 초과되면 리스트 꼬리의 가장 오래 사용되지 않은 키를 제거한다. |
| 모든 GET이 O(1)인가? | 키 길이가 일정하고 해시 분포가 좋을 때 해시 검색은 평균 O(1)이고 직접 노드 이동은 O(1)이다. 해시 충돌이 심하면 검색은 O(n)이고 만료 정리 비용도 추가될 수 있다. |
| 실제 Python 프로세스의 메모리 사용량인가? | 공식 메모리 계산은 키와 값의 UTF-8 바이트 합이다. Python 객체와 자료구조 오버헤드는 제외되어 있다. |
| 한 엔트리가 제한보다 크면 어떻게 되는가? | OOM을 반환하며 살아 있는 기존 데이터를 보존한다. 이미 만료된 데이터의 선행 정리는 이루어질 수 있다. |
| EXPIRE와 TTL의 반환 정수는 무엇을 뜻하는가? | EXPIRE의 1/0은 설정·즉시 만료 성공/키 없음이다. TTL의 -2는 키 없음, -1은 만료 없음, 0 이상은 남은 초를 내림한 값이다. |
| 최소 힙이 TTL에 적합한 이유는 무엇인가? | 루트에서 가장 이른 만료 후보를 O(1)에 확인하고 꺼낸 뒤 힙 조건을 O(log H)에 복원할 수 있다. H는 힙 레코드 수이다. |
| 왜 DEL이나 SET 덮어쓰기 후 힙에서 옛 항목이 남는가? | 임의 항목 탐색 비용을 피하기 위해 지연 삭제를 선택했다. 만료 시각이 지난 레코드를 꺼낼 때 현재 Entry와 비교하여 유효할 경우만 키를 삭제한다. |
| 프로그램에서 대기만 해도 데이터가 즉시 물리적으로 삭제되는가? | 시간은 흐르지만 정리는 Store 명령이 호출될 때 실행된다. 그때 만료 여부를 반영한 결과를 볼 수 있다. |
| evicted_keys는 모든 삭제 횟수인가? | 메모리 한도에 따른 LRU 제거 횟수를 누적한다. DEL과 TTL 만료는 이 카운터를 증가시키지 않는다. |
| 요구사항과 구현 선택을 어떻게 구분했는가? | [요구사항 대응표](design/requirements.md)에서 공식 F/C와 설계 선택 D를 확인한다. TTL 내림, stale 레코드 무효 처리, CONFIG 한도 축소 시 즉시 제거와 CLI 정수 범위 등이 구현 선택이다. |
| 직접 구현했음을 어떻게 확인하는가? | 해시맵·이중 연결 리스트·최소 힙은 별도 모듈에서 직접 연산한다. 고정 길이 배열로 쓴 list와 인덱스 복사, 금지 컬렉션의 정적 검사, 단위 테스트를 확인한다. |
| 테스트의 TTL은 어떻게 검증하는가? | FakeClock 주입으로 시간을 결정적으로 진행하며 시간 경계를 검사한다. 실제 프로그램으로도 시간을 기다려 만료를 확인했다. |
| Python 3.8에서도 실행했는가? | 3.8 문법 호환 검사는 통과했고 Windows Python 3.14.6에서 121개 자동 테스트를 통과했다. 3.8 인터프리터 실실행은 미검증이다. |

## 7. 시연 종료와 초기 상태 복원

마지막에 `quit` 또는 `exit`를 입력하여 세션을 종료한다. PowerShell로 돌아오면 다시 `python -m mini_redis`를 실행한다. 다음 초기 상태를 확인하고 다시 종료하면 시연을 마칠 수 있다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `DBSIZE` | `(integer) 0` |
| `KEYS` | `(empty array)` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |
| `exit` | 종료 |

데이터는 프로세스 메모리에만 저장되므로 종료 후 별도 데이터 파일 삭제 작업이 필요 없다.

## 8. 동료평가 기록

| 확인할 내용 | 결과 |
| --- | --- |
| 프로그램 실행 및 명령 시연 | 미진행 |
| 해시 함수, 충돌, 재해싱 설명 | 미진행 |
| 이중 연결 리스트와 해시맵의 O(1) LRU 추적 원리 설명 | 미진행 |
| 최소 힙 및 TTL·지연 삭제 설명 | 미진행 |
| 메모리 한도·UTF-8 사용량 및 LRU 제거 결과 설명 | 미진행 |
| LFU 전환 설명 (#15) | 미진행 |
| 10만 개 병목과 샤딩·병렬·I/O 설명 (#16) | 미진행 |
| 메모리 오버헤드와 공정 비교·채점 영향 설명 (#17) | 미진행 |
| 오류 처리·세션 초기화 확인 | 미진행 |
| 동료평가 피드백 및 제출 | 미진행 |

자동 테스트 및 실측은 [실행 증거](mission/evidence.md)에 기록한다. 학습 및 동료평가의 완료 여부와 피드백은 실제 수행 후 기록한다.

## 9. 심화 질문과 AI 평가 항목 연결

AI 사전평가는 1차 14/17에서 2차 **17/17 PASS**가 되었다([1차 기록](mission/ai-assessment-r1.md), [2차 기록](mission/ai-assessment-r2.md)). 이 결과는 저장소의 코드와 문서에 대한 평가이며, 동료평가에서는 학습자가 직접 실행하고 자기 말로 설명해야 한다.

| 항목 | 시연·설명 위치 | 저장된 실행 로그 |
| --- | --- | --- |
| #1~14 기본 구현 | [§9.1](#91-이미-통과한-14개-항목)의 번호별 표 | [2차 기록 3절](mission/ai-assessment-r2.md#3-요구사항별-실행-로그와-코드-근거) 1~14번 |
| #15 LFU 전환 | [§9.2](#92-15-lru를-lfu로-바꾼다면) | 같은 표 15번 |
| #16 대규모 병목 | [§9.3](#93-16-키가-10만-개가-된다면) | 같은 표 16번 |
| #17 메모리 모델 변경 | [§9.4](#94-17-메모리-계산식을-바꾼다면) | 같은 표 17번 |

설명만으로 부족하다는 질문을 받으면 해당 번호의 실행 로그를 열어 실제 출력을 보여 준다. 세 심화 주제의 원리는 [심화 학습 자료](advanced-topics.md)에서 먼저 공부한다.

LFU·샤딩·다른 메모리 모델은 **이 프로그램에 구현하지 않았다.** 설명을 시작할 때 "구현한 것은 LRU와 공식 계산식이고, 지금부터는 바꾼다면 어떻게 될지 설명하겠습니다"라고 먼저 밝힌다.

### 9.0 실행으로 보여 줄 것과 말로 설명할 것

| 주제 | 실행하여 보여 준다 | 저장된 결과를 보여 준다 | 말로 설명한다 (이론·가상 확장) |
| --- | --- | --- | --- |
| #15 LFU | CLI에서 LRU가 `a`를 지우는 과정. 비교 스크립트의 1·2절(약 4초) | — | 빈도 버킷 구조, 코드에서 바뀌는 곳, 감쇠 |
| #16 10만 개 | 필요하면 해시맵 확장 테스트(§1의 단위 테스트) | [성능 측정 결과](evidence/m2.2/bench-results.txt). 전체 실행은 약 1분 30초라 평가 중에는 실행하지 않는다 | 점진적 재해싱, 샤딩의 문제, 네트워크 I/O |
| #17 메모리 | CLI의 `INFO memory`, 비교 스크립트의 3~5절 | [메모리 측정 결과](evidence/m2.2/bench-results.txt) 9절 | 채점에 미치는 영향, 실제 Redis와의 차이 |

비교 스크립트는 `quit`으로 REPL을 종료한 뒤 PowerShell의 저장소 루트에서 실행한다. 결과는 매번 같다.

```powershell
python docs/evidence/m2.2/policy_compare.py
```

### 9.1 이미 통과한 14개 항목

기존 시연을 그대로 사용한다. 아래 번호와 주제는 Owner가 전달한 평가 항목 요약이며 평가 질문의 전문은 아니다. "짚어 줄 근거"는 평가의 개선 의견에 답하는 핵심이다.

| 번호 | 평가 주제 | 짚어 줄 근거 | 보여 줄 곳 | 개념 | 코드 |
| ---: | --- | --- | --- | --- | --- |
| 1 | 기본 문자열 명령 | GET은 성공했을 때만 키를 MRU로 옮긴다 | [§2](#2-시연-1--기본-저장조회삭제와-cli), [§3.1](#31-조회-여부에-따른-제거-차이) B | [학습 4.1](learning-guide.md#41-가장-오래-사용되지-않은-키를-선택하는-방법) | [store](../mini_redis/store.py) `get` |
| 2 | 메모리 한도 초과와 LRU 제거 | 한도를 13으로 낮추면 바로 제거된다(설계 선택 D-11). 만료 정리 → 한도 저장 → LRU 제거 순서 | [§3.1](#31-조회-여부에-따른-제거-차이), [§3.2](#32-oom과-설정-변경) | [학습 4.2](learning-guide.md#42-바이트-단위-메모리-계산) | [store](../mini_redis/store.py) `set_maxmemory`, `_evict_until_fit` |
| 3 | 메모리 정보 3항목 | `INFO memory`의 세 줄 출력 | [§3.1](#31-조회-여부에-따른-제거-차이)의 출력 상자 | [학습 4.2](learning-guide.md#42-바이트-단위-메모리-계산) | [resp](../mini_redis/resp.py) `info_memory` |
| 4 | EXPIRE·TTL | 만료 뒤 `(nil)`과 -2, 덮어쓴 값은 옛 기한이 지나도 유지 | [§5.1](#51-정상-만료-확인), [§5.2](#52-덮어쓰기와-옛-만료-후보) | [학습 5.4](learning-guide.md#54-지연-삭제lazy-deletion) | [store](../mini_redis/store.py) `expire`, `ttl`, `_purge_expired` |
| 5 | 에러 처리 | 명령·인자·정수·따옴표 오류는 §2의 두 번째 표, OOM은 §3.2 | [§2](#2-시연-1--기본-저장조회삭제와-cli), [§3.2](#32-oom과-설정-변경) | [학습 1.2](learning-guide.md#12-명령-입력부터-결과-출력까지) | [commands](../mini_redis/commands.py) `execute`, `parse_int` |
| 6 | 이중 연결 리스트 직접 구현 | 노드를 알고 있으면 이웃 연결만 바꾸므로 순회가 없다 | [§1 단위 테스트](#내부-자료구조-확인) T-DL-07~09 | [학습 3.2](learning-guide.md#32-노드의-위치를-이미-안다면-o1) | [dlinkedlist](../mini_redis/dlinkedlist.py) `_link_after`, `_unlink` |
| 7 | FNV-1a 해시 함수 | 바이트마다 XOR → 곱셈, 마지막에 `& (버킷 수 - 1)` | [§1 단위 테스트](#내부-자료구조-확인) T-HM-07 | [학습 2.2](learning-guide.md#22-이-프로그램의-해시-함수) | [hashmap](../mini_redis/hashmap.py) `fnv1a_64`, `_bucket_index` |
| 8 | 체이닝 충돌 해결 | `user:3`과 `이름`이 버킷 1에 함께 연결되는 과정 | [§1 단위 테스트](#내부-자료구조-확인) T-HM-08(모든 키를 한 버킷에 강제로 충돌시킨 100개) | [학습 2.3](learning-guide.md#23-충돌과-재해싱) | [hashmap](../mini_redis/hashmap.py) `put`, `_find_node` |
| 9 | 로드 팩터와 확장 | 6개는 8칸 유지, 7개째에 16칸. 새 배열 → 인덱스 다시 계산 → 옮기기 | [§1 단위 테스트](#내부-자료구조-확인) T-HM-09~10 | [학습 2.3](learning-guide.md#23-충돌과-재해싱) | [hashmap](../mini_redis/hashmap.py) `put`, `_resize` |
| 10 | 해시맵과 이중 연결 리스트 결합 | 해시맵은 찾기, 리스트는 사용 순서. Entry의 `lru_node`가 둘을 잇는다 | [§3.1](#31-조회-여부에-따른-제거-차이)의 설명 | [학습 6](learning-guide.md#6-세-자료구조의-통합-동작) | [store](../mini_redis/store.py) `Entry` |
| 11 | O(1) LRU 추적 | 해시맵에서 Entry 찾기 → `lru_node` 얻기 → 맨 앞으로 이동 | [§3.1](#31-조회-여부에-따른-제거-차이) B | [학습 4.1](learning-guide.md#41-가장-오래-사용되지-않은-키를-선택하는-방법) | [store](../mini_redis/store.py) `get`, [dlinkedlist](../mini_redis/dlinkedlist.py) `move_to_front` |
| 12 | 최소 힙 기반 TTL | 가장 이른 기한부터 꺼내고, 루트가 기한 전이면 멈춘다 | [§1 단위 테스트](#내부-자료구조-확인) T-HP-05~06, [§5.1](#51-정상-만료-확인) | [학습 5.3](learning-guide.md#53-힙-연산) | [minheap](../mini_redis/minheap.py) `peek`, `pop` |
| 13 | LRU 제거와 메모리 갱신 | 33 → 22바이트, evicted 0 → 1. 한도 13에서 evicted 2 | [§3.1](#31-조회-여부에-따른-제거-차이), [§3.2](#32-oom과-설정-변경) | [학습 4.2](learning-guide.md#42-바이트-단위-메모리-계산) | [store](../mini_redis/store.py) `_remove_entry`, `_evict_until_fit` |
| 14 | GET의 TTL·LRU 처리 | 성공·만료·없는 키의 세 갈래 | [§3.1](#31-조회-여부에-따른-제거-차이) B, [§5.1](#51-정상-만료-확인) | [학습 6](learning-guide.md#6-세-자료구조의-통합-동작)의 GET 표 | [store](../mini_redis/store.py) `get`, `_expire_if_needed` |

### 9.2 #15 LRU를 LFU로 바꾼다면

**보여 주기.** 새 세션에서 입력한다. 엔트리는 모두 2바이트이고 한도 6에는 키가 3개까지 들어간다([실행 기록](evidence/m2.2/cli-demo.txt)).

| 입력 명령 | 확인 결과 |
| --- | --- |
| `CONFIG SET maxmemory 6` | `OK` |
| `SET a 1`, `SET b 1`, `SET c 1` | 각각 `OK` |
| `GET a`를 세 번, `GET b`, `GET c` | 모두 `"1"` |
| `SET d 1` | `OK` |
| `GET a` | `(nil)` |
| `KEYS` | b, c, d (순서는 달라도 된다) |
| `INFO memory` | used_memory:6, maxmemory:6, evicted_keys:1 |

"가장 많이 쓴 `a`가 지워졌습니다. LRU는 횟수가 아니라 마지막에 쓴 순서를 보기 때문입니다. LFU라면 어떻게 될까요?" 하고 비교 스크립트의 이력 1을 보여 준다. LFU는 `b`를 지우고 `a`를 남긴다.

| 예상 질문 | 답변 예시 |
| --- | --- |
| LFU로 바꾸려면 무엇을 더 저장해야 하나? | 사용 횟수와, 횟수가 같은 키를 묶은 빈도 버킷이다. 횟수만 저장하면 지울 키를 찾을 때 전체를 훑어 O(n)이 된다. |
| GET하면 무엇이 달라지나? | LRU는 노드를 맨 앞으로 옮긴다. LFU는 빈도 f 버킷에서 f+1 버킷으로 옮긴다. 둘 다 노드 위치를 알고 있으므로 O(1)이다. |
| 횟수가 같으면 무엇을 지우나? | 같은 버킷에서 더 오래 쓰지 않은 키를 지운다. 버킷 안을 LRU 순서로 유지한다. |
| SET은 그대로 써도 되나? | 순서를 바꿔야 한다. 새 키의 횟수는 1이라 먼저 넣으면 바로 지워질 수 있다. 자리를 먼저 비우고 넣는다. |
| DEL과 TTL은? | 빈도 버킷에서도 키를 빼고 빈 버킷을 없앤다. TTL 힙은 만료 시각만 다루므로 그대로 쓴다. |
| 그러면 LFU가 더 좋은가? | 상황에 따라 다르다. 인기 키가 고정된 요청에서는 67% 대 61%로 LFU가, 인기 키가 바뀌는 요청에서는 60% 대 41%로 LRU가 좋았다. LFU는 예전 횟수를 줄이는 감쇠도 필요하다. |

### 9.3 #16 키가 10만 개가 된다면

**보여 주기.** [성능 측정 결과](evidence/m2.2/bench-results.txt)의 1절(평균), 2절(확장), 6절(만료), 7절(스레드와 프로세스)을 순서대로 연다. 숫자는 2026-12-25 Windows PC 한 대에서 에이전트가 잰 값이라고 밝힌다.

| 예상 질문 | 답변 예시 |
| --- | --- |
| 10만 개면 GET이 느려지나? | 평균은 거의 같았다. 1천 개에서 3.9µs, 10만 개에서 4.9µs였다. 버킷을 늘리므로 체인이 짧게 유지된다. |
| 그러면 병목은 어디인가? | 한 명령이 많은 일을 맡는 순간이다. 버킷을 확장한 SET 하나가 656ms, 10만 개가 한꺼번에 만료된 뒤의 명령 하나가 약 1.25초 걸렸다. |
| 지연 삭제의 단점은? | 오래된 레코드가 힙에 남는다. 키 하나에 EXPIRE를 10만 번 하면 레코드도 10만 개가 된다. 결과는 맞지만 메모리와 정리 시간이 늘어난다. |
| 스레드로 나누면 빨라지나? | 이 측정에서는 빨라지지 않았다. GIL 때문에 Python 코드는 한 번에 한 스레드만 실행된다. 프로세스 4개로 나누면 전체 시간이 약 2.2배 줄었다. |
| 샤딩을 하면 문제가 없나? | 샤드마다 LRU가 따로라서 전체에서 가장 오래된 키를 지우지 못할 수 있다. DBSIZE와 KEYS는 모든 샤드의 결과를 합쳐야 하고, 인기 키 하나에 몰린 요청은 나눌 수 없다. |
| I/O는 어떤 영향을 주나? | CLI까지 포함한 시간에서 Store는 약 60%였다. Store만 아무리 빠르게 해도 전체는 약 2.5배가 한계이다. 네트워크가 있으면 I/O 비중이 더 커질 수 있다. |

### 9.4 #17 메모리 계산식을 바꾼다면

**보여 주기.** 9.2의 세션에 이어서 입력한다.

| 입력 명령 | 확인 결과 |
| --- | --- |
| `CONFIG SET maxmemory 0` | `OK` |
| `DEL b`, `DEL c`, `DEL d` | 각각 `(integer) 1` |
| `SET session x` | `OK` |
| `INFO memory` | used_memory:8, maxmemory:0, evicted_keys:1 |
| `EXPIRE session 3600`을 세 번 | 모두 `(integer) 1` |
| `INFO memory` | used_memory:**8**, maxmemory:0, evicted_keys:1 |

"힙에는 레코드가 세 개 생겼지만 `used_memory`는 8 그대로입니다. 공식 계산은 키와 값의 바이트만 세기 때문입니다." 이어서 비교 스크립트의 3~5절을 보여 준다.

| 예상 질문 | 답변 예시 |
| --- | --- |
| 실제 메모리와 얼마나 다른가? | 31바이트 엔트리 10만 개에서 공식 값은 3.1MB, Python 객체는 53.1MB였다(TTL 없음). 키마다 약 500바이트가 더 든 셈이다. |
| 왜 그렇게 큰가? | Python 문자열 객체의 머리 정보, Entry, LRU 노드, 해시맵 노드와 버킷별 리스트가 키마다 필요하다. TTL이 있으면 힙 레코드도 더해진다. |
| 오버헤드를 넣어 계산하면 LRU가 달라지나? | 지우는 순서는 같고 지우는 개수가 달라진다. 작은 엔트리일수록 차이가 크다. 20바이트 엔트리는 5,000개 대 192개가 남았다. |
| OOM은? | 더 일찍 난다. 한도 30에 오버헤드를 100으로 두면 11바이트 엔트리도 111바이트가 되어 거부된다. |
| 두 모델을 공정하게 비교하려면? | 같은 요청을 쓰고 한도에 `키 수 × 오버헤드`를 더해 준다. 보정 전에는 적중률이 71.1% 대 26.5%였지만 보정하면 둘 다 71.1%였다. |
| 채점에는 어떤 영향이 있나? | 공식 예시의 `used_memory:22`가 달라지고, 한도 30의 SET이 OOM이 된다. 요구사항이 오버헤드를 제외하라고 정했으므로 프로그램은 공식 계산식을 지키고 실제 메모리는 따로 설명한다. |

숫자를 모두 외울 필요는 없다. "왜 그런 결과가 나왔는지"를 말하고, 숫자는 결과 파일을 열어 보여 준다.

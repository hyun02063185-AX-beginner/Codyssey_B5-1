# Mini Redis 동료평가 시연 가이드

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

공식 학습 목표별 소스·테스트·시연의 연결은 [사전평가 근거 색인](mission/pre-assessment.md)을 참조한다. §6의 예상 질문은 학습용이며 공식 평가 문항은 아직 확보되지 않았다.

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
| 오류 처리·세션 초기화 확인 | 미진행 |
| 동료평가 피드백 및 제출 | 미진행 |

자동 테스트 및 실측은 [실행 증거](mission/evidence.md)에 기록한다. 학습 및 동료평가의 완료 여부와 피드백은 실제 수행 후 기록한다.

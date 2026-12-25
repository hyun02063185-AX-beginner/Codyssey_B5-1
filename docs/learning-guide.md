# Mini Redis 학습 가이드

## 1. 이 미션에서 배우는 것

Mini Redis는 메모리 안에 문자열 데이터를 저장하고, 이름에 해당하는 **키(key)** 로 값을 찾아오는 프로그램이다. 저장할 수 있는 바이트 수를 제한하고 각 키에 만료 시간을 지정할 수 있다. 사용자는 터미널의 명령줄 인터페이스(CLI, Command-Line Interface)로 기능을 사용한다.

예를 들어 `SET item "hello world"`를 입력하면 키 `item`과 값 `hello world`가 저장된다. 이후 `GET item`을 입력하면 같은 키로 값에 접근한다. 데이터가 많아져도 키를 효율적으로 찾고, 메모리 한도 및 만료 시간을 관리하려면 각 목적에 알맞은 자료구조가 필요하다.

이 가이드는 구현 완료 기준 커밋 `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`의 프로그램을 설명한다. 미션 원문에서 요구하는 학습 목표와 구현 대응은 [요구사항 대응표](design/requirements.md), [아키텍처](design/architecture.md), [테스트 계획](design/test-plan.md)에서 확인할 수 있다. 공식 요구사항은 F/C, 구현 과정의 설계 선택은 D로 표시한다. 일반 자료구조 이론과 이 프로그램이 선택한 구현 방법을 각 절에서 구분한다.

### 1.1 구현 기술과 자료구조·알고리즘

| 종류 | 사용 요소 | 역할 |
| --- | --- | --- |
| 구현 기술 | Python, CLI, REPL, UTF-8 | 프로그램을 실행하고 명령과 문자열을 처리한다. |
| 자료구조 | 해시맵, 이중 연결 리스트, 최소 힙 | 데이터, 최근 사용 순서, 만료 후보를 효율적으로 보관한다. |
| 알고리즘 | FNV-1a 해싱, 체이닝 탐색, 재해싱, LRU, 힙 연산, Lazy Deletion | 키 검색, 충돌 해결, 제거 대상 선정, 만료 처리 방법을 결정한다. |

**자료구조**는 데이터를 보관하고 연결하는 방식이며, **알고리즘**은 문제를 해결하기 위해 순서대로 수행하는 절차이다. Python에서는 자료구조를 클래스와 메서드로 구현한다. 이 미션에서는 내부 배열의 인덱스 접근은 제한적으로 사용하고, 해시맵과 연결 리스트·힙의 연산은 직접 작성한다(C-02~05, D-01).

### 1.2 명령 입력부터 결과 출력까지

REPL(Read-Eval-Print Loop)은 사용자의 입력을 읽고(Read), 명령을 실행하고(Eval), 결과를 출력한 뒤(Print), 이 과정을 반복하는(Loop) 방식이다.

```text
사용자 입력  SET item "hello world"
                 |
                 v
cli.repl         한 줄 읽기
                 |
                 v
parser.tokenize  ["SET", "item", "hello world"]  (토큰)
                 |
                 v
commands.execute 명령 이름·인자 개수 검사
                 |
                 v
Store.set        저장·메모리·LRU·TTL 관리
                 |
                 v
resp.ok          "OK" 문자열 생성
                 |
                 v
cli.repl         OK 출력 → 다음 명령 입력 대기
```

토큰은 명령을 구성하는 각각의 단위이다. 큰따옴표로 감싼 문자열은 공백을 포함해도 한 토큰이 된다. 파서(입력의 구조를 분석하는 코드)는 입력에 포함된 큰따옴표를 제거한다. 명령 계층은 토큰 수와 명령 형식, 필요한 경우 정수 범위를 검사한다. 검증된 명령이 Store의 공개 메서드를 호출하면 실제 저장 동작이 수행된다. Store의 반환값은 Python 값이며, `resp.py`가 사용자에게 보이는 문자열로 바꾼다. 따라서 없는 키를 조회한 결과인 Python의 `None`은 화면에서 `(nil)`로 표시된다.

잘못된 명령이나 인자는 파서 또는 명령 계층에서 처리한다. 에러 메시지를 출력하고 다시 입력을 받을 수 있다. 명령 계층에서 거절된 입력은 Store를 호출하지 않는다(D-09, D-10, D-20, D-24~26).

코드 확인 위치는 [__main__.py](../mini_redis/__main__.py), [cli.py](../mini_redis/cli.py)의 `main`·`repl`, [parser.py](../mini_redis/parser.py)의 `tokenize`, [commands.py](../mini_redis/commands.py)의 `execute`, [resp.py](../mini_redis/resp.py)이다.

## 2. 해시맵으로 키를 빠르게 찾기

### 2.1 자료구조 원리

해시맵(Hash Map)은 키와 값을 쌍으로 저장하는 자료구조이다. 키를 해시 함수에 넣으면 일정 범위의 정수인 해시값을 얻는다. 해시값을 배열의 인덱스로 변환하면 값을 찾기 위해 어떤 칸을 살펴볼지 알 수 있다. 각 칸을 버킷(bucket)이라고 한다.

서로 다른 두 키가 같은 버킷을 가리키는 상황을 충돌(collision)이라고 한다. 같은 버킷에 여러 키가 저장될 수 있으므로 해시값 또는 인덱스가 같더라도 실제 문자열 키가 같은지 비교해야 한다. **체이닝(chaining)** 은 충돌한 항목을 버킷 내부의 연결 리스트에 이어 붙여 보관하는 방법이다.

```text
버킷 배열 (예시, 8칸)
0 [비어 있음]
1 [user:3 → Entry C] <-> [이름 → Entry N]
2 [비어 있음]
3 [user:1 → Entry A]
...
6 [user:2 → Entry B]
7 [비어 있음]
```

예시는 실제 FNV-1a 함수의 초기 용량 8에서의 버킷 인덱스를 바탕으로 한 개념도이다. `user:3`과 `이름`은 버킷 1을 공유한다. `GET 이름`에 필요한 키를 찾을 때에는 해당 버킷 내부에서 문자열 키를 비교한다.

### 2.2 이 프로그램의 해시 함수

[hashmap.py](../mini_redis/hashmap.py)의 `fnv1a_64(key)`는 기존 해시 알고리즘인 FNV-1a 64-bit를 채택하여 직접 구현한 함수이다(D-02). 문자열을 UTF-8로 인코딩하고 바이트마다 다음 연산을 반복한다.

```python
data = key.encode("utf-8")
h = 0xCBF29CE484222325
for byte in data:
    h ^= byte
    h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
return h
```

`^`는 비트 XOR(두 비트가 다르면 1), `&`는 비트 AND(두 비트가 모두 1일 때 1) 연산이다. 매 바이트를 반영한 후 정해진 상수를 곱하고 하위 64비트만 남긴다. 64비트 해시값이 얻어지면 `_bucket_index`에서 `hash & (capacity - 1)`로 버킷 인덱스를 계산한다. 용량이 2의 거듭제곱이므로 하위 비트만으로 0부터 capacity-1까지의 인덱스를 얻을 수 있다.

예를 들어 키의 해시값이 무엇이든 용량이 8이면 `& 7`을 적용하여 0~7의 버킷을 선택한다. 용량이 16으로 늘어나면 `& 15`를 적용한다. 문자열의 길이에 따라 해시 계산 시간도 달라진다.

### 2.3 충돌과 재해싱

버킷 배열 자체는 고정 길이 Python `list`이다. 버킷마다 필요할 때 `DoublyLinkedList`를 만들어 `_Pair(key, value)`를 담는다. 여기에서 value는 Store가 넘긴 Entry 객체이다. `_find_node`는 해당 체인에서 키가 일치하는 노드를 찾는다.

로드 팩터(load factor, 적재율)는 저장 항목 수를 버킷 수로 나눈 값이다.

```text
load factor = 저장 항목 수 / 버킷 수
```

이 프로그램은 처음 버킷 8개로 시작하며 새로운 키가 추가되어 적재율이 0.75를 **초과**하면 버킷을 2배 확장한다(F-07, D-03). 예를 들어 6개를 넣으면 6/8=0.75이므로 그대로 유지하고, 7개를 넣으면 7/8=0.875가 되어 16개로 늘린다. 확장 후 적재율은 7/16=0.4375이다.

재해싱(rehashing)은 새 버킷 수에 맞게 기존 키의 위치를 다시 계산하는 과정이다. `HashMap._resize`는 새 배열을 만들고 기존 Entry를 담은 Pair를 새로운 버킷의 체인으로 옮긴다. Entry 객체와 LRU 노드 참조는 그대로 유지된다. 기존 키의 값을 덮어쓸 때에는 항목 수가 증가하지 않아 확장 조건에 영향을 주지 않는다.

### 2.4 시간 복잡도

시간 복잡도는 입력 크기가 증가할 때 필요한 연산량이 어떻게 늘어나는지 나타낸다. Big-O의 O(1)은 입력 크기와 관계없이 일정한 수의 연산, O(n)은 n에 비례하는 연산, O(log n)은 입력 크기를 단계마다 절반씩 줄이는 수준의 연산을 뜻한다.

| 연산 | 평균 또는 일반적인 비용 | 최악 상황 |
| --- | --- | --- |
| get, contains, remove | O(1) | 한 버킷에 n개가 몰리면 O(n) |
| put | 분할 상환 평균 O(1) | 확장 또는 긴 체인 탐색 시 O(n) |
| keys | O(capacity+n) | 전체 버킷과 그 항목을 순회 |
| size | O(1) | 개수 필드 반환 |

위의 키 검색·갱신 비용은 키의 길이가 일정하고 해시값이 비교적 고르게 분포한다는 가정 아래의 설명이다. 실제로 해시 함수는 키의 UTF-8 바이트 수 b에 대해 O(b)이며 문자열 비교 비용도 존재한다. 버킷 확장은 한 번에 전체 항목을 재배치하지만 2배씩 용량을 키우므로 여러 삽입에 걸쳐 비용을 나누어 생각할 수 있다(분할 상환 분석).

핵심 코드 위치는 [hashmap.py](../mini_redis/hashmap.py)의 `HashMap.put/get/remove/contains/keys/size`, `_bucket_index`, `_find_node`, `_resize`이다. [test_hashmap.py](../tests/test_hashmap.py)에서 강제 충돌, 확장 경계, 재해싱 이후 조회를 확인한다(T-HM-01~10).

## 3. 이중 연결 리스트와 노드 참조

### 3.1 자료구조 원리

연결 리스트는 노드들이 서로의 위치를 가리키며 연결된 자료구조이다. 이중 연결 리스트(Doubly Linked List)의 노드는 앞 노드와 뒤 노드의 참조를 모두 갖는다. 참조는 다른 객체에 접근할 수 있는 연결 정보이다. 노드 구조는 `prev`(이전 노드), `next`(다음 노드), `data`(저장 데이터)로 구성한다(F-01).

이 프로그램의 리스트는 첫 위치와 끝 위치에 센티넬(sentinel, 경계 표시용 노드)인 head와 tail을 사용한다. 데이터가 비어 있을 때에도 head와 tail이 연결되어 있어 일반적인 삽입·삭제와 경계 위치의 연산을 같은 방식으로 처리할 수 있다.

```text
[head] <-> [A] <-> [B] <-> [C] <-> [tail]

B를 앞쪽으로 이동
1. A와 C를 서로 연결하고 B를 분리한다.
2. head와 A 사이에 B를 연결한다.

[head] <-> [B] <-> [A] <-> [C] <-> [tail]
```

### 3.2 노드의 위치를 이미 안다면 O(1)

B를 이동할 때 B의 `prev`와 `next`를 알고 있으므로 리스트 전체를 훑을 필요가 없다. 앞뒤 연결을 복원하고 분리한 노드를 새 위치에 연결하면 된다. 이미 첫 데이터 노드라면 이동을 생략한다. 노드 참조를 모른다면 원하는 데이터를 찾기 위해 순회해야 하므로 O(n)이 될 수 있다.

이 프로그램은 삽입 시 생성된 노드 자체를 반환하고, 삭제·이동할 때 그 노드를 직접 전달한다. `_unlink`는 양쪽 연결을 복원하고 노드의 연결을 해제하며, `_link_after`는 대상 노드를 지정된 위치에 연결한다. `remove_node`는 크기를 감소시키고 `move_to_front`는 크기를 바꾸지 않는다. 다른 리스트의 노드를 넘기는 경우를 검사하지 않는 설계(D-19)이므로 Store는 올바른 리스트에 속하는 노드만 넘긴다.

코드 위치는 [dlinkedlist.py](../mini_redis/dlinkedlist.py)의 `Node`, `DoublyLinkedList.insert_front/insert_back/remove_front/remove_back/remove_node/move_to_front`이다. [test_dlinkedlist.py](../tests/test_dlinkedlist.py)는 연결 관계 및 직접 노드 연산에 순회가 없는지 검증한다(T-DL-01~09).

## 4. LRU와 메모리 한도

### 4.1 가장 오래 사용되지 않은 키를 선택하는 방법

LRU(Least Recently Used)는 마지막 사용 시점이 가장 오래된 항목을 제거하는 정책이다. 사용량의 횟수보다 최근 사용 순서를 기준으로 한다. 이 프로그램은 LRU용 이중 연결 리스트의 앞쪽을 MRU(Most Recently Used, 가장 최근 사용), 뒤쪽을 LRU로 유지한다.

성공한 SET과 GET은 해당 키를 MRU 위치로 옮긴다. 새로운 키를 SET하면 앞쪽에 삽입한다. EXISTS, EXPIRE, TTL, 실패한 GET은 사용 순서를 갱신하지 않는다(D-13). 삭제와 만료는 해당 노드의 제거를 일으킬 수 있다.

```text
SET user:1 Alice  → MRU [user:1] LRU
SET user:2 Bob    → MRU [user:2, user:1] LRU
GET user:1       → MRU [user:1, user:2] LRU
SET user:3 Charlie → MRU [user:3, user:1, user:2] LRU
한도 초과        → 뒤의 user:2 제거
최종             → MRU [user:3, user:1] LRU
```

해시맵에는 키별 Entry가 저장된다. Entry의 `lru_node` 필드가 LRU용 리스트에서 해당 키의 노드를 직접 참조하므로 GET은 해시맵으로 Entry를 찾은 뒤 일정한 수의 연산으로 노드를 이동시킬 수 있다. 즉 해시맵의 평균 O(1) 검색(키 길이·분포 가정)과 연결 리스트의 O(1) 노드 연산이 결합된다. 해시 충돌이나 만료 정리, 여러 키 제거, SET 재해싱·문자열 인코딩이 발생하면 명령 전체의 비용은 증가한다.

### 4.2 바이트 단위 메모리 계산

이 미션은 키와 값이 UTF-8로 인코딩되었을 때의 길이 합으로 저장소 사용량을 계산한다(F-25).

```text
엔트리 크기 = len(key.encode("utf-8")) + len(value.encode("utf-8"))
used_memory = 저장된 엔트리 크기의 합
```

| 키 | 값 | 키 바이트 | 값 바이트 |  합계 |
| --- | --- | ---: | ---: | ---: |
| user:1 | Alice | 6 | 5 | 11 |
| user:2 | Bob | 6 | 3 | 9 |
| user:3 | Charlie | 6 | 7 | 13 |
| 이름 | 김철수 | 6 | 9 | 15 |
| emoji | 😀 | 5 | 4 | 9 |

영문 ASCII 문자는 1바이트, 표의 한글 음절은 각각 3바이트, 표의 이모지는 4바이트이다. 문자열 문자 수와 UTF-8 바이트 수의 차이를 관찰할 수 있다. 자료구조의 버킷과 노드, Python 객체의 실제 메모리 오버헤드는 공식 사용량 계산에서 제외한다. 입력용 큰따옴표는 파싱 과정에서 제거되므로 바이트 수에 포함되지 않는다.

`maxmemory`가 30인 빈 저장소에 처음 세 행을 차례로 SET하면 총 33바이트가 된다. 중간에 GET이 없다면 user:1이 가장 오래 사용되지 않은 키이고, 이를 제거하면 33-11=22바이트이다. 위 그림처럼 user:1을 GET했다면 user:2가 제거되어 33-9=24바이트이다.

단일 엔트리의 크기가 한도보다 큰 경우에는 저장을 시도하기 전에 OOM(Out Of Memory) 오류를 반환한다(F-28). 기존 값의 덮어쓰기가 실패해도 살아 있는 값·TTL·LRU 위치·사용량은 보존한다(D-07). 명령 시작 시 이미 만료된 키의 정리는 함께 수행될 수 있다.

`maxmemory=0`은 무제한이다. `CONFIG SET maxmemory`로 한도를 낮출 때 즉시 초과분을 제거하는 규칙은 이 구현의 설계 선택 D-11이다. LRU로 실제 제거된 키만 `evicted_keys`에 누적하며 TTL 만료·DEL은 계수하지 않는다(D-08). SET 및 CONFIG는 필요하면 여러 키를 제거한다.

코드 위치는 [store.py](../mini_redis/store.py)의 `Entry`, `Store.set/get`, `_entry_nbytes`, `_evict_until_fit`, `set_maxmemory`, `info_memory`이다. [test_memory_lru.py](../tests/test_memory_lru.py)에서 30바이트 예시의 22바이트 결과, GET에 따른 제거 대상 변화, UTF-8, OOM, 덮어쓰기, 한도 축소와 여러 키 제거를 검증한다(T-MEM, T-LRU). 22/24바이트 비교는 [실습 가이드 3절](hands-on-guide.md#3-메모리-한도와-lru)의 실제 CLI 시나리오에서도 확인한다.

## 5. 최소 힙과 TTL

### 5.1 자료구조 원리

TTL(Time To Live)은 데이터를 얼마 동안 유효하게 유지할지 정하는 시간이다. 여러 키에 만료 시간이 정해져 있다면 가장 먼저 만료될 후보를 빠르게 찾을 필요가 있다.

힙(Heap)은 부모와 자식 사이의 순서 조건을 유지하는 완전 이진 트리이다. 완전 이진 트리는 위에서부터 각 층을 채우고 마지막 층을 왼쪽부터 채운다. 최소 힙은 각 부모 값이 자식 값 이하이므로 루트에 가장 작은 값이 있다. 전체 요소가 정렬된 배열일 필요는 없다.

```text
              (10, A)          배열 index 0
             /       \
        (30, B)     (20, C)    index 1, 2
         /
     (40, D)                  index 3

배열 [(10,A), (30,B), (20,C), (40,D)]
```

예시의 숫자는 교육용 만료 시각이다. 실제 프로그램은 단조 시계 기준 시각을 사용한다. 자식 인덱스는 `2*i+1`, `2*i+2`, 부모 인덱스는 `(i-1)//2`로 계산한다. 이 규칙 덕분에 별도의 자식 포인터 없이 배열 인덱스로 트리 관계를 찾을 수 있다.

### 5.2 이 프로그램에서 TTL을 저장하는 방법

[store.py](../mini_redis/store.py)의 `Store.expire`는 현재 시간 `now`와 지정 초를 더해 `expire_at`(만료 시각)을 계산하고, 최소 힙에 `(expire_at, key)` 형태의 튜플을 넣는다. Entry의 `expire_at`에도 최신 만료 시각을 기록한다. 두 시각이 같으면 튜플의 키를 비교하여 순서가 정해진다.

시간은 `time.monotonic()`으로 측정한다(D-16). 이 시계는 시스템 시각의 변경과 독립적인 경과 시간 기준이다. 각 Store 명령은 한 번 읽은 `now`를 만료 정리, 해당 키 검사와 TTL 계산에 공통으로 사용한다(D-21).

- `EXPIRE key seconds`는 존재하는 키의 만료를 설정하고 1을 반환한다. 없는 키는 0이다. 0 이하의 초는 즉시 삭제한다.
- `TTL key`는 키가 없으면 -2, 키에는 값이 있으나 만료가 없으면 -1을 반환한다.
- 만료가 설정된 살아 있는 키는 남은 초를 버림하여 정수로 표시한다(D-05). 0도 아직 유효한 키일 수 있다. `now >= expire_at`이면 만료이다.

### 5.3 힙 연산

[minheap.py](../mini_redis/minheap.py)의 `MinHeap.peek`는 배열의 0번 위치에 있는 가장 이른 만료 후보를 확인한다. `push`는 배열 끝에 항목을 추가하고 `_heapify_up`으로 부모와 비교하며 올라간다. `pop`은 루트 항목을 꺼내고 마지막 요소를 루트로 옮겨 `_heapify_down`으로 더 작은 자식과 비교하며 내려간다. 이 과정을 통해 힙 조건을 복원한다. 내부 배열은 가득 차면 2배 용량으로 복사한다(D-18).

| 연산 | 시간 복잡도(항목 수 H, 비교 비용 일정 가정) |
| --- | --- |
| peek | O(1) |
| push | 분할 상환 O(log(H+1)), 배열 확장 시 최악 O(H) |
| pop | O(log(H+1)) |
| size | O(1) |

### 5.4 지연 삭제(Lazy Deletion)

키에 TTL을 다시 설정하거나 SET으로 덮어쓰거나 DEL로 삭제하면 기존 힙 레코드가 더 이상 유효하지 않을 수 있다. 힙에서 임의의 키를 탐색하여 즉시 제거하면 전체 힙을 조사할 수 있다. 이 구현은 오래된 레코드의 제거를 나중으로 미루는 Lazy Deletion을 사용한다(D-06).

```text
예시(시간은 이해를 위한 가상의 시각)

EXPIRE temp 설정 → Entry.expire_at=10, 힙에 (10,temp)
SET temp new    → Entry.expire_at=None, 힙에는 (10,temp) 남음

시간 10 이후 Store 명령 호출
힙에서 (10,temp) 꺼냄
Entry를 조회 → expire_at=None (10과 다름)
오래된 힙 레코드만 버림 → 새 값 new 유지
```

Store의 `_purge_expired(now)`는 힙 루트의 만료 시각이 현재 이하인 동안 항목을 꺼낸다. 해시맵에서 현재 Entry의 존재 여부와 `entry.expire_at == expire_at`을 검사하여 일치하는 경우에만 키를 삭제한다. 키가 없거나 최신 만료 시각이 다르면 힙의 오래된 항목(stale record)만 버린다. 동일한 시각의 레코드가 중복되어도 첫 삭제 이후 키가 없으면 다음 레코드는 버려진다.

또한 키 기반 명령은 `_expire_if_needed`로 해당 키가 살아 있는지 검사한다. `DBSIZE`, `KEYS`, `INFO memory`처럼 키를 직접 받지 않는 명령도 Store 호출 시 힙 정리를 수행한다(D-04). 백그라운드 만료 스레드는 없으며, 명령을 실행할 때 만료된 데이터를 정리한다.

힙의 루트 확인은 O(1)이고, 만료 예정 시각이 지난 레코드 k개(유효한 것과 stale 모두)를 처리하면 평균적인 해시 검색과 비교 비용 일정 가정에서 대략 O(k log(H+1))의 정리 비용이 발생한다. k가 0이면 루트 검사만 한다. 오래된 레코드는 만료 시각에 도달할 때까지 남을 수 있고 이 구현에는 별도 압축 기능이 없다(D-23). 힙 크기 H는 현재 TTL이 설정된 키 수보다 클 수 있다.

코드 위치는 [minheap.py](../mini_redis/minheap.py)의 `push/pop/peek/size`, `_heapify_up/down`, `_grow`와 [store.py](../mini_redis/store.py)의 `expire/ttl`, `_purge_expired`, `_expire_if_needed`이다. [test_minheap.py](../tests/test_minheap.py)와 [test_ttl.py](../tests/test_ttl.py)에서 순서 조건, 시간 경계, 재설정 및 삭제 후 재삽입을 검증한다.

## 6. 세 자료구조의 통합 동작

다음은 Store의 구성 요소 관계를 나타낸 개념도이다. 해시맵의 버킷 체인과 LRU 리스트는 같은 DoublyLinkedList 클래스를 사용하지만 별개의 리스트 객체이다.

```text
Store
 ├─ HashMap                        키로 찾는 데이터
 │    key ──> Entry(key, value, nbytes, expire_at, lru_node)
 │              |                   |      |
 │              |                   |      └─ 참조 ──────────┐
 │              |                   |                        v
 ├─ MinHeap     (expire_at, key) <──┘       ┌─ [head] <-> [키 노드] ... <-> [tail]
 │    (가장 이른 만료 후보부터)             └─ DoublyLinkedList (MRU→LRU 순서)
 └─ used_memory / maxmemory / evicted_keys
```

| 상황 | 해시맵/Entry | LRU 리스트 | 최소 힙 및 TTL | 메모리 |
| --- | --- | --- | --- | --- |
| 새 SET 성공 | Entry 추가 | 앞에 노드 추가 | TTL 없음 | 엔트리 크기 증가 |
| SET 덮어쓰기 성공 | 값·크기 갱신 | 앞에 이동 | Entry의 만료 초기화, 기존 힙 항목 stale | 크기 차이 반영 |
| GET 성공 | 값 조회 | 앞에 이동 | 현재 TTL 유지 | 유지 |
| EXPIRE 양수 | Entry 만료 시각 설정 | 순서 유지 | 후보 추가 | 유지 |
| DEL·만료 | Entry 제거 | 노드 제거 | 이전 힙 항목은 이후 무효 처리 | 엔트리 크기 차감 |
| 한도 초과 LRU 제거 | 뒷 키의 Entry 제거 | 뒤 노드 제거 | 이전 힙 항목은 이후 무효 처리 | 차감, evicted_keys 증가 |

SET 명령의 처리 순서를 따라가 본다.

1. Store는 시계를 읽고 이미 만료된 엔트리를 먼저 정리한다(D-21, D-22).
2. 해당 키를 해시맵에서 조회하고 살아 있는 엔트리인지 확인한다.
3. 새 키·값 크기를 UTF-8로 계산하여 단일 엔트리가 한도를 초과하는지 확인한다. 초과하면 OOM으로 거부한다.
4. 새 키라면 Entry와 LRU 노드를 추가하고, 기존 키라면 값·크기·TTL·LRU 위치를 갱신한다. 사용량을 증감한다.
5. 한도가 양수이고 사용량이 한도를 초과하면 LRU 리스트의 뒤쪽 키부터 반복 제거한다.
6. 성공하면 명령 계층이 OK를 출력한다.

`Store._remove_entry`는 해시맵 제거, LRU 노드 제거 및 사용량 차감을 한곳에서 처리한다. 이렇게 하면 만료·DEL·LRU 제거 후 데이터와 사용 순서, 사용량이 서로 일치하도록 유지할 수 있다. `_check_invariants`는 테스트에서 만료된 키의 남은 여부, 해시맵과 LRU 크기, 참조 및 메모리 합계, 유효 TTL의 힙 레코드 등을 검사한다.

## 7. 코드와 요구사항을 연결하여 읽기

| 공식 요구/교육 목표 | 핵심 코드 | 검증 근거 |
| --- | --- | --- |
| F-01~03 노드 삽입·삭제·이동 | [dlinkedlist.py](../mini_redis/dlinkedlist.py) | T-DL |
| F-04~07 해시 함수·체이닝·재해싱 | [hashmap.py](../mini_redis/hashmap.py) | T-HM |
| F-08~10, F-29~32 힙과 TTL | [minheap.py](../mini_redis/minheap.py), [store.py](../mini_redis/store.py) | T-HP, T-TTL |
| F-11~21 문자열 명령·만료·목록 | [store.py](../mini_redis/store.py), [commands.py](../mini_redis/commands.py) | T-ST, T-TTL |
| F-22~28 메모리 회계·LRU·OOM | [store.py](../mini_redis/store.py) | T-MEM, T-LRU |
| F-33~39 명령 해석·출력·오류 | [parser.py](../mini_redis/parser.py), [commands.py](../mini_redis/commands.py), [resp.py](../mini_redis/resp.py), [cli.py](../mini_redis/cli.py) | T-PAR, T-ERR, T-CLI |
| F-40 원문 참고 실행 예시 | [test_cli.py](../tests/test_cli.py) | T-E2E |
| C-01~06 환경·직접 구현·구조 제약 | [test_constraints.py](../tests/test_constraints.py), 자료구조 모듈 | T-CON |

2026-12-22 및 2026-12-25 Windows Python 3.14.6에서 121개 자동 테스트를 통과했다. 공식 학습 목표별 코드·단위 테스트·실측과 실습·시연 위치는 [사전평가 근거 색인](mission/pre-assessment.md)에서 확인한다. TTL 단위 테스트는 FakeClock으로 시계를 조절하기 때문에 빠르고 일정한 결과를 확인할 수 있다. 실제 시간 경과와 UTF-8 입출력도 프로그램을 실행하여 확인하였다([실행 증거](mission/evidence.md)). Python 3.8 문법 검사는 통과했으며 해당 인터프리터에서의 실제 실행은 미검증이다.

## 8. 자기 설명 확인

아래 질문에 자신의 말로 답해 보고 [실습 가이드](hands-on-guide.md)에서 직접 확인한다.

- SET과 GET은 Store에 도달하기 전 어떤 절차를 거치는가?
- 충돌로 같은 버킷에 두 키가 있어도 해시맵에서 값을 찾을 수 있는 이유는 무엇인가?
- 적재율이 0.75를 초과했을 때 기존 키들을 새 위치로 옮기는 이유는 무엇인가?
- 해시맵에서 얻는 Entry의 어떤 필드 때문에 LRU 노드의 이동이 O(1)인가?
- 30바이트 한도에서 GET 한 번이 제거 대상과 사용량을 어떻게 바꾸는가?
- 최소 힙에 남은 이전 만료 레코드가 새로 저장한 값을 삭제하지 않는 이유는 무엇인가?
- 삭제·만료·LRU 제거가 Entry, LRU, TTL, 메모리 회계에 미치는 영향은 무엇인가?

직접 학습과 자기 설명 결과는 학습자가 작성한다. 현재 학습자 실습·평가는 미진행이다. 이후 [심화 학습 자료](advanced-topics.md)에서 LFU와의 비교, 10만 개 데이터의 병목, 실제 메모리 오버헤드를 공부하고 [동료평가 시연 가이드](peer-review.md)로 이어진다.

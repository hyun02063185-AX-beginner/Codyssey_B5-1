# 구현 설계 — B5-1 Mini Redis (M1.3 구현 완료)

> 상태: M0 설계 승인(417f06f) 후 **M1.1에서 §2 자료구조 3종 구현**, **M1.2에서 §3~§5 Store 구현**, **M1.3에서 parser·resp·commands·cli·`__main__` 구현** (`feat/m1-core`). §1 모듈 구성 전체가 구현되었다. 공식 요구(F/C)와 설계 선택(D)의 구분은 [requirements.md](requirements.md)를 따른다.

## 1. 모듈 구성 (Python 3.8, 표준 라이브러리만)

```text
mini_redis/
  __init__.py
  __main__.py       # python -m mini_redis → cli.main()
  dlinkedlist.py    # Node, DoublyLinkedList           (F-01~03)
  hashmap.py        # fnv1a_64(), HashMap (체이닝)      (F-04~07)
  minheap.py        # MinHeap                          (F-08~10)
  store.py          # Entry, Store: 데이터·LRU·TTL·메모리 결합 (F-11~32)
  parser.py         # tokenize(line) → List[str]       (F-39, D-09)
  commands.py       # execute(store, tokens) → str     (명령 분기·인자 검사·에러)
  resp.py           # Redis 스타일 문자열 포맷 (F-12)
  cli.py            # repl(store, stdin, stdout), main()       (F-33~34, D-17)
tests/
  test_dlinkedlist.py  test_hashmap.py  test_minheap.py
  test_store_string.py test_memory_lru.py test_ttl.py
  test_parser.py       test_commands_errors.py test_cli.py test_resp.py
  test_constraints.py  # dict/set/collections 금지·모듈 분리·docstring 정적 검사
```

계층 의존은 한 방향이다: `cli → parser, commands → store → (hashmap, dlinkedlist, minheap)`. `hashmap`은 `dlinkedlist`를 체인으로 재사용한다. `store`는 출력 문자열을 모르고, 값·정수·None 등 결과만 돌려준다.

테스트 러너는 **`unittest`(표준 라이브러리)** 를 쓴다. pytest 설치 없이 Windows·교육장 Mac 어디서나 `python -m unittest discover -s tests`로 실행한다.

## 2. 자료구조 책임

### 2-1. 이중 연결 리스트 (`dlinkedlist.py`)

- `Node(data)`: `prev`, `next`, `data` 세 필드만. `__slots__` 사용(메모리·오타 방지, `__dict__` 미생성).
- `DoublyLinkedList`: 센티넬 `head`/`tail` 노드를 두어 경계 분기 없이 O(1) 연결·해제.
  - `insert_front(data) → Node`, `insert_back(data) → Node` — **새 노드 참조를 반환**해 호출자가 O(1) 삭제·이동에 쓰게 한다.
  - `remove_front() → data | None`, `remove_back() → data | None` (빈 리스트는 `None`).
  - `remove_node(node) → data` — 이미 분리된 노드 재제거는 `ValueError`(분리 시 `prev/next = None`으로 표시).
  - `move_to_front(node)` = 분리 + 앞 연결, O(1).
  - `__len__`(카운터 유지), `__iter__`(data 앞→뒤), `iter_nodes()`(노드 앞→뒤, 해시맵 체인 탐색용), `peek_front()`/`peek_back()` — 순회 도구는 O(n)이며 필수 6개 메서드 안에서는 쓰지 않는다(반복문 없음, T-DL-09).
  - 다른 리스트의 노드를 넘기는 오용은 검출하지 않는다(D-19). 노드 필드는 원문대로 `prev`·`next`·`data` 셋뿐이다.
- LRU에서의 의미: **front = 가장 최근 사용(MRU), back = 가장 오래 사용 안 함(LRU)**.

### 2-2. 체이닝 해시맵 (`hashmap.py`)

- `fnv1a_64(key: str) → int` — 기존 FNV-1a 알고리즘을 **직접 구현**한다. 내장 `hash()`는 쓰지 않는다(문자열 해시가 실행마다 달라지는 salt 적용, 직접 설계 요구 불충족). str 이외는 `TypeError`: `key.encode("utf-8")` 바이트마다 `h ^= b; h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF`, 초기값 `14695981039346656037` (D-02).
- 버킷: 길이 `capacity`인 `list`, 각 칸은 `None` 또는 `DoublyLinkedList`(필요 시 생성). 노드 `data`는 `(key, value)` 쌍을 담는 작은 `_Pair` 객체(`__slots__`).
- `put(key, value)`: 체인에서 키 탐색 → 있으면 값 교체(크기 불변, 확장 없음) / 없으면 `insert_back`, `size += 1`, 이후 `size / capacity > 0.75`면 `_resize(capacity * 2)` (D-03).
- `get(key, default=None)`, `contains(key)`, `remove(key) → bool`, `keys() → list`, `size()`, (테스트·설명용) `capacity()`, `load_factor()`.
- `keys()`는 `[None] * size` 배열을 만들어 인덱스로 채운다. 이 결과는 출력용 단순 시퀀스이며 핵심 저장 구조가 아니다(D-01).
- `_resize`: 새 버킷 배열을 만들고 모든 쌍을 새 인덱스로 재삽입(rehashing). 축소는 하지 않는다(요구 없음).
- 복잡도: 평균 O(1), 최악 O(n)(모든 키 충돌). 테스트에서 해시 함수를 주입해 강제 충돌을 만든다(`HashMap(hash_fn=...)`, 기본 FNV-1a).

### 2-3. 최소 힙 (`minheap.py`)

- 배열 기반 완전 이진 트리: 부모 `(i-1)//2`, 자식 `2i+1`, `2i+2`.
- 저장소(D-18): `_items = [None] * capacity`(초기 8)와 논리 크기 `_size`를 직접 관리한다. `_size == capacity`에서 push하면 `_grow()`가 2배 크기 새 배열을 만들어 인덱스로 복사한다(O(n), 분할 상환 O(1)). 축소는 하지 않는다. pop 후 비운 칸은 `None`으로 되돌린다. `list.append`·`heapq`·정렬로 대체하지 않는다. 보너스 B-1(범용 동적 배열)과는 구분한다.
- `push(item)` → 끝에 추가 후 `_heapify_up`, `pop()` → 루트와 마지막 교환·제거 후 `_heapify_down`, `peek()`, `size()`. 빈 힙의 `pop/peek`은 `None`.
- 요소 비교는 `<` 연산만 사용 → `(expire_at, key)` 튜플이 시간 우선, 동률이면 키 문자열 순으로 정렬된다(F-10).

## 3. 결합 구조 (`store.py`)

```text
           HashMap  key ──► Entry{ key, value, nbytes, expire_at|None, lru_node }
                                                   │                    │
  LRU  DoublyLinkedList  [MRU] node ◄──────────────┼────────────────────┘ ... node [LRU]
                                (node.data = key)  │
  TTL  MinHeap  (expire_at, key) ...  ◄── expire_at 비교로 유효성 판정(lazy deletion)
  카운터: used_memory, maxmemory, evicted_keys
```

- **Entry가 연결점**이다. 키 길이와 해시 분포가 적절할 때 해시맵으로 키→Entry를 평균 O(1)에 찾고, Entry가 가진 `lru_node`로 LRU 리스트 위치를 O(1)에 옮기거나 지운다. 이것이 "해시맵 + 이중 연결 리스트 = O(1) LRU"의 이유다(학습 목표 2).
- 힙에서는 임의 항목을 지우지 않는다. 대신 Entry의 현재 `expire_at`이 **진실의 원천**이며, 힙 항목은 "이 시각에 이 키를 확인하라"는 알림이다(D-06).

### Store 공개 API (M1.2, 도메인 값만 반환 — D-20)

| 메서드 | 반환 | 대응 명령 |
| --- | --- | --- |
| `set(key, value)` | `None`, 단일 엔트리 초과 시 `OOMError` | SET |
| `get(key)` | `str` 또는 `None` | GET |
| `delete(key)` / `exists(key)` | `1` / `0` | DEL / EXISTS |
| `dbsize()` / `keys()` | `int` / `List[str]`(순서 무관) | DBSIZE / KEYS |
| `expire(key, seconds)` / `ttl(key)` | `1`·`0` / `-2`·`-1`·남은 초 | EXPIRE / TTL |
| `set_maxmemory(n)` | `None`, 음수 `ValueError`, 비정수 `TypeError` | CONFIG SET maxmemory |
| `info_memory()` | `MemoryInfo(used_memory, maxmemory, evicted_keys)` | INFO memory |

- `Store(clock=time.monotonic, maxmemory=0)` — 시계 주입(D-16). 공개 메서드마다 **시계를 한 번만 읽고** 그 `now`를 내부 연산 전체에 쓴다(D-21).
- 키·값은 `str`, `seconds`·`maxmemory`는 `int`만 받는다. 문자열 → 정수 파싱과 Redis 스타일 문자열은 M1.3 명령 계층의 책임이다.

### 불변식 (Store 명령 처리 시점)

1. 해시맵의 키 집합 = LRU 리스트의 키 집합, `HashMap.size() == len(lru)`.
2. `used_memory == Σ entry.nbytes`, `entry.nbytes == len(key.encode("utf-8")) + len(value.encode("utf-8"))`.
3. `maxmemory > 0`이면 `used_memory ≤ maxmemory` (D-11 채택 시 CONFIG 이후에도 성립).
4. `expire_at`이 있는 모든 Entry에 대해 힙에 `(entry.expire_at, key)` 항목이 적어도 하나 존재한다.
5. 해당 Store 명령의 기준 시각 `now`에 만료된 키는 결과에 나타나지 않는다 (D-04).
6. 삭제·만료·제거된 엔트리는 해시맵에서 조회되지 않고 LRU에도 남지 않는다 (`entry.lru_node = None`).
7. stale 힙 항목은 살아 있는 데이터를 삭제하지 않는다 — `(t, k)`는 현재 Entry의 `expire_at == t`일 때만 유효.

테스트는 각 시나리오 후 `Store._check_invariants()`(테스트 전용 전체 검사)를 호출해 1~5를 확인하고, 6·7은 DEL·재삽입·재EXPIRE·LRU 제거 시나리오로 확인한다. 정상 실행 경로는 이 검사를 호출하지 않는다 — 명령마다 전체를 순회하면 O(1) LRU의 의미가 사라진다.

### 내부 공통 연산

| 연산 | 동작 | 사용처 |
| --- | --- | --- |
| `_remove_entry(entry)` | 해시맵 제거 → `lru.remove_node(entry.lru_node)` → `used_memory -= nbytes`. 힙은 건드리지 않음(stale) | DEL, 만료, LRU 제거, EXPIRE ≤ 0 |
| `_expire_if_needed(key, now)` | Entry가 있고 `expire_at ≤ now`면 `_remove_entry`. 살아 있는 Entry 또는 `None` 반환 | 모든 키 기반 명령 첫 단계 |
| `_purge_expired(now)` | `while heap.peek() and peek.expire_at ≤ now: pop` → 현재 Entry의 `expire_at`과 같으면 제거, 다르면 버림 | 유효한 Store 명령의 처리 초기에 실행 (D-04) |
| `_evict_until_fit()` | `while maxmemory > 0 and used_memory > maxmemory:` LRU back 키를 `_remove_entry`, `evicted_keys += 1` | SET 성공 후, CONFIG SET 후(D-11) — 둘 다 **만료 정리 뒤**에 실행하므로 이미 만료된 키는 `evicted_keys`에 계수되지 않는다(D-22) |

## 4. 명령별 흐름

| 명령 | 흐름 |
| --- | --- |
| `SET k v` | ⓪ 명령 전 만료 정리(`_purge_expired`, `_expire_if_needed(k)`) — OOM 여부와 무관 ① `nbytes` 계산 ② `maxmemory > 0 and nbytes > maxmemory` → OOM, **살아 있는 기존 엔트리 무변경**(D-07) ③ 기존 Entry면 `used_memory += nbytes - old`, 값 교체, `expire_at = None`(F-14), `move_to_front` / 없으면 Entry 생성·`put`·`insert_front`, `used_memory += nbytes` ④ `_evict_until_fit()` — 방금 쓴 키는 front에 있고 단독으로 한도 이하이므로 제거 대상이 되기 전에 루프가 끝난다 ⑤ `OK` |
| `GET k` | `_expire_if_needed(k)` → 없으면 `None`(nil). 실패한 GET은 LRU 순서를 바꾸지 않지만 만료된 엔트리는 이 단계에서 삭제된다 / 있으면 `move_to_front` 후 값 (F-16, D-13) |
| `DEL k` | `_expire_if_needed(k)` → 있으면 `_remove_entry` → 1, 없으면 0 |
| `EXISTS k` | `_expire_if_needed(k)` → 1/0, LRU 무변경 (D-13) |
| `DBSIZE` / `KEYS` | (`_purge_expired` 이후) `size()` / `keys()` |
| `EXPIRE k s` | `s` 정수 파싱(실패 → 정수 에러) → `_expire_if_needed(k)` → 없으면 0 → `s ≤ 0`이면 `_remove_entry`, 1 (F-30) → 아니면 `expire_at = now + s`, `heap.push((expire_at, k))`, 1 |
| `TTL k` | `_expire_if_needed(k)` → 없으면 -2 → `expire_at is None`이면 -1 → `max(0, floor(expire_at - now))` (D-05) |
| `CONFIG SET maxmemory n` | 0 이상 정수 검사 → 설정 → 필요하면 즉시 `_evict_until_fit()` (D-11, Owner 승인 설계 선택 · 공식 요구 아님) → OK |
| `INFO [memory]` | `used_memory:N`, `maxmemory:N`, `evicted_keys:N` 세 줄 |

### 원문 실행 예시 대조 (설계상 계산)

| 단계 | used_memory | LRU (MRU → LRU) |
| --- | --- | --- |
| `CONFIG SET maxmemory 30` | 0 | — |
| `SET user:1 "Alice"` (6+5) | 11 | user:1 |
| `SET user:2 "Bob"` (6+3) | 20 | user:2, user:1 |
| `SET user:3 "Charlie"` (6+7) | 33 > 30 → user:1 제거 → **22**, evicted 1 | user:3, user:2 |

원문 예시의 `used_memory:22`, `evicted_keys:1`과 일치한다 — 값의 따옴표를 저장하지 않는다는 D-09의 근거.

## 5. 예외 상황 설계

| 상황 | 처리 | 근거 |
| --- | --- | --- |
| 한글 등 멀티바이트 | 메모리·해시 모두 `encode("utf-8")` 바이트 기준. `SET 이름 "김철수"` → 6 + 9 = 15 | F-25, D-02 |
| 해시 충돌 | 같은 버킷 체인에 공존, 체인 내 키 문자열 비교로 구분. 강제 충돌 해시로 put/get/remove/덮어쓰기 검증 | F-06 |
| 로드 팩터 경계 | cap 8: 6개(0.75) 유지 → 7개째 삽입 후 16. 덮어쓰기는 확장 유발 없음. 확장 후 모든 키 조회 가능 | F-07, D-03 |
| SET 덮어쓰기 | 차액만 `used_memory`에 반영, TTL 삭제, LRU front 이동, 그 후 초과 시 제거 | F-14, F-25 |
| OOM | 단일 엔트리 > maxmemory면 거부. 덮어쓰기여도 살아 있는 기존 상태 보존(D-07). `maxmemory = 0`이면 검사 생략 | F-28, D-07 |
| GET 성공/실패 | 성공만 MRU 이동. 없는 키는 순서 유지, 만료 키는 노드를 제거하고 다른 키의 상대 순서를 유지 | F-16 |
| TTL 재설정 | 새 힙 항목 추가, 이전 항목은 `expire_at` 불일치로 stale | D-06 |
| 삭제 후 같은 키 재삽입 | 새 Entry의 `expire_at = None` → 이전 힙 항목은 pop 시 불일치로 버려져 새 키를 지우지 않음 | D-06 |
| 같은 시각으로 재EXPIRE | 같은 `(t, k)` 항목이 중복될 수 있음 → 첫 항목이 키를 제거하면 둘째는 키 없음으로 버림 | D-06 |
| 만료 데이터 정리 | `_remove_entry`가 해시맵·LRU·used_memory를 함께 정리. `evicted_keys`는 증가하지 않음 | F-18, D-08 |
| 힙 비대화 | stale 항목이 누적될 수 있다(재EXPIRE, TTL 키의 덮어쓰기·DEL·LRU 제거). 해당 시각이 지나 pop될 때 버려지므로 **정확성 문제는 없고** 메모리·pop 비용만 늘어난다. M1.2에서는 압축하지 않는다(D-23). 후보: `heap.size() > 2 × TTL 보유 키 수`이면 유효 항목만으로 재구성 | 한계 기록 · 백로그 |
| 잘못된 명령 | 첫 토큰이 미지원 → unknown command | F-35 |
| 인자 개수 | 명령별 고정 개수 표(`SET 3, GET 2, ... DBSIZE 1, KEYS 1`) 불일치 → wrong number | F-36 |
| CONFIG 형식 | `CONFIG SET maxmemory n` 외 형식: 인자 부족 → wrong number(`'CONFIG'`), 다른 파라미터 → D-14 | D-14 |
| 따옴표 오류 | 닫히지 않은 따옴표 → 파싱 에러, 명령 실행 안 함 | D-09 |
| 빈 입력·EOF | 빈 줄은 재프롬프트, EOF(Ctrl+Z/Ctrl+D)는 정상 종료 | F-33 |

## 5-A. CLI 계층 (M1.3)

| 모듈 | 책임 | 공개 함수 |
| --- | --- | --- |
| `parser.py` | 한 줄 → 토큰 (D-09). 토큰 배열은 `[None] * len(line)` + 개수 + 슬라이스, `append` 없음 | `tokenize(line)`, `ParseError` |
| `commands.py` | 명령명(ASCII 대소문자 무시)·인자 개수(D-25)·정수(D-24) 검증 → Store 호출 → `resp` 형식. 검증 실패는 Store를 호출하지 않음 | `execute(store, tokens) -> str`, `parse_int` |
| `resp.py` | Redis 스타일 문자열만 생성 (D-26) | `ok`, `nil`, `integer`, `bulk`, `array`, `error`, `info_memory`, `empty` |
| `cli.py` | 프롬프트·읽기·출력 반복, exit/quit/EOF/Ctrl+C, UTF-8 재설정 | `repl(store, stdin, stdout)`, `main()` |
| `__main__.py` | `python -m mini_redis` 진입 | — |

제약 검사는 모듈마다 import 허용 목록을 따로 둔다(T-CON-01). `dict`·`set`·`collections`·`append` 등 금지 규칙은 제품 전체에 그대로 적용되며 예외가 없다.

## 6. Python 3.8 호환 규칙

- `from typing import List, Optional, Tuple` 사용. `list[int]`, `X | None`, `match`, `str.removeprefix`, `zip(strict=)` 금지.
- 정적 검사(T-CON-02): `ast.parse(source, feature_version=(3, 8))`로 3.8 문법만 쓰는지 확인. 단 이는 문법 검사일 뿐이며 표준 라이브러리 API 차이는 잡지 못한다 → 3.8 실제 실행은 별도 확인 항목(미검증).

## 7. M1 구현 순서 제안

1. `dlinkedlist` + 테스트 → 2. `hashmap` (체인 재사용) + 테스트 → 3. `minheap` + 테스트 → 4. `store` (불변식 검사 포함) → 5. `parser`·`resp`·`commands` → 6. `cli` + 원문 예시 E2E → 7. 정적 제약 테스트 → 8. Windows 콘솔 한글 실측·evidence 기록.

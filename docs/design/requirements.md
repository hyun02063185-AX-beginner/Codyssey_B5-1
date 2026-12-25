# 요구사항 대응표 — B5-1 Mini Redis

- 기준: Owner 제공 공식 미션 원문(Notion 비공개 페이지, 2026-12-14 확인). 공식 플랫폼과의 직접 대조는 하지 않았다.
- 이 문서는 **요약·대응표**다. 원문 전문은 복제하지 않으며, 출력 형식처럼 구현에 그대로 필요한 짧은 문자열만 인용한다.
- 구분: **F** = 공식 필수 요구 · **C** = 공식 제약 · **B** = 공식 보너스(필수 아님) · **D** = 원문에 없는 세부 규칙에 대한 **구현자 설계 선택**(공식 요구 아님).
- 테스트 ID는 [test-plan.md](test-plan.md)를 따른다. 구현 상태는 [§5 진행 상태](#5-진행-상태)에 기록한다.

## 1. 공식 필수 요구 (F)

### 자료구조

| ID | 요구 (요약) | 설계 대응 | 테스트 |
| --- | --- | --- | --- |
| F-01 | 이중 연결 리스트: 노드 `prev`·`next`·`data` | `dlinkedlist.Node` | T-DL-01 |
| F-02 | 메서드 `insert_front`, `insert_back`, `remove_front`, `remove_back`, `remove_node`, `move_to_front` | `dlinkedlist.DoublyLinkedList` (센티넬 head/tail) | T-DL-02~08 |
| F-03 | 모든 삽입·삭제·이동 O(1) | 노드 참조로만 조작, 순회 없음 | T-DL-09 (구조 검사) |
| F-04 | 해시맵 메서드 `put`, `get`, `remove`, `contains`, `keys`, `size` | `hashmap.HashMap` | T-HM-01~06 |
| F-05 | 해시 함수 직접 설계 | 기존 알고리즘 FNV-1a 64-bit를 채택해 **직접 구현** (UTF-8 바이트 단위). 내장 `hash()`로 대체하지 않음 | T-HM-07 |
| F-06 | 충돌 해결은 체이닝 (권장: 이중 연결 리스트 재사용) | 버킷마다 `DoublyLinkedList` 재사용 | T-HM-08 |
| F-07 | 로드 팩터 0.75 **초과** 시 버킷 2배 확장 | 삽입 후 `size / capacity > 0.75`이면 2배 + 재해싱 | T-HM-09~10 |
| F-08 | 최소 힙 메서드 `push`, `pop`, `peek`, `size` | `minheap.MinHeap` | T-HP-01~04 |
| F-09 | `_heapify_up`, `_heapify_down` 구현 | 고정 길이 `list`를 배열로 쓰는 완전 이진 트리, 논리 크기·용량 직접 관리 (D-18) | T-HP-05, T-HP-07~08 |
| F-10 | `(expire_at, key)` 요소 처리 | 튜플 비교(시간 → 키) | T-HP-06 |

### 공통 규칙 · String 명령

| ID | 요구 (요약) | 설계 대응 | 테스트 |
| --- | --- | --- | --- |
| F-11 | 키 기반 명령 실행 전 만료 확인, 만료 키는 삭제 후 없는 키로 처리 | `Store._purge_expired(now)` 및 `_expire_if_needed(key, now)` (D-04) | T-TTL-05~08 |
| F-12 | 출력 형식 `OK` / `(nil)` / `(integer) N` / `(error) ...` | `resp.py` 포매터 | T-CLI-01 |
| F-13 | `SET key value` → `OK`, 성공 시 LRU 갱신 | `Store.set` | T-ST-01, T-LRU-02 |
| F-14 | SET 덮어쓰기 시 기존 TTL 삭제 | `entry.expire_at = None` (힙 항목은 stale) | T-TTL-09 |
| F-15 | `GET key` → 없거나 만료면 `(nil)`, 있으면 `"value"` | `Store.get` | T-ST-02~03 |
| F-16 | GET은 반환 성공 시에만 LRU 갱신 (만료 삭제 시 갱신 없음) | 성공 경로에서만 `move_to_front` | T-LRU-03~04 |
| F-17 | `DEL key` → `(integer) 1` / `(integer) 0` | `Store.delete` | T-ST-04 |
| F-18 | DEL 시 데이터·LRU·TTL 구조에서 함께 제거 | 해시맵·LRU 노드 제거 + 힙 항목 stale 처리 | T-ST-05, T-TTL-10 |
| F-19 | `EXISTS key` → `(integer) 1/0` | `Store.exists` | T-ST-06 |
| F-20 | `DBSIZE` → `(integer) N` | `HashMap.size()` | T-ST-07 |
| F-21 | `KEYS` → 전체 키 배열 (순서 무관, 패턴 매칭 없음), 비면 `(empty array)` 허용 | `1. "k"` 번호 형식 (원문 예시) | T-ST-08~09 |

### 메모리 · LRU

| ID | 요구 (요약) | 설계 대응 | 테스트 |
| --- | --- | --- | --- |
| F-22 | `CONFIG SET maxmemory bytes`: 0 이상 정수, 0 = 무제한, 성공 `OK` | `Store.set_maxmemory` | T-MEM-01~03 |
| F-23 | 정수 파싱 실패 → 정수 에러 표준 | `parse_int` 공통 함수 | T-ERR-03 |
| F-24 | `INFO memory`에 `used_memory`, `maxmemory`, `evicted_keys` 최소 포함 | `key:value` 줄 3개 | T-MEM-04 |
| F-25 | `used_memory = Σ(len(utf8(key)) + len(utf8(value)))`, 자료구조 오버헤드 제외 | 엔트리별 `nbytes` 저장, 증감 갱신 | T-MEM-05~07 |
| F-26 | maxmemory > 0이고 SET 후 초과하면 이하가 될 때까지 LRU부터 제거 | `Store._evict_until_fit()` (LRU 리스트 tail부터) | T-LRU-05~06 |
| F-27 | 제거된 키는 `evicted_keys` 누적 | LRU 제거에서만 +1 (만료·DEL은 제외, D-08) | T-LRU-07 |
| F-28 | 단일 엔트리(키+값)가 maxmemory 초과 → 저장 거부, OOM 에러 | SET에서 만료 선행 정리 후 크기 검사, 살아 있는 기존 상태 보존 (D-07) | T-LRU-08, T-TTL-07 |

### TTL

| ID | 요구 (요약) | 설계 대응 | 테스트 |
| --- | --- | --- | --- |
| F-29 | `EXPIRE key seconds`: 없는 키 `(integer) 0`, 설정 시 `(integer) 1` | `Store.expire` | T-TTL-01~02 |
| F-30 | seconds ≤ 0이면 즉시 만료 처리 허용 (존재하면 삭제 후 `(integer) 1`) | 즉시 삭제 채택 | T-TTL-03 |
| F-31 | `TTL key`: 없음 `-2`, 만료 없음 `-1`, 있으면 남은 초 | `Store.ttl` (반올림 D-05) | T-TTL-04 |
| F-32 | 힙으로 가장 빠른 만료를 빠르게 찾는다 (lazy deletion 등은 구현 선택) | 힙 + stale 항목 lazy 폐기 (D-06) | T-TTL-11~13 |

### CLI · 에러 · 파싱

| ID | 요구 (요약) | 설계 대응 | 테스트 |
| --- | --- | --- | --- |
| F-33 | `mini-redis> ` 프롬프트 REPL, 파싱·실행·출력 반복 | `cli.repl(store, stdin, stdout)` | T-CLI-02 |
| F-34 | `exit` / `quit` 종료 | 대소문자 무시 | T-CLI-03 |
| F-35 | 알 수 없는 명령: `(error) ERR unknown command '<cmd>'` | 입력 그대로 표시 (D-10) | T-ERR-01 |
| F-36 | 인자 개수 오류: `(error) ERR wrong number of arguments for '<cmd>' command` | 명령명 대문자 표기 (D-10) | T-ERR-02 |
| F-37 | 정수 파싱 실패: `(error) ERR value is not an integer or out of range` | 공통 | T-ERR-03 |
| F-38 | OOM: `(error) OOM command not allowed when used_memory > 'maxmemory'` | 공통 | T-LRU-08 |
| F-39 | 값 파싱: 공백 없는 값 / 큰따옴표 값 중 최소 하나 지원 | **둘 다 지원** (D-09) | T-PAR-01~06 |
| F-40 | 원문 §8 실행 예시 재현 — **참고 예시이며 별도 공식 요구가 아니다**(원문: 정답 아님). 필수 명령 F-13~F-38을 한 흐름으로 확인하는 검증 시나리오로 쓴다 | 시나리오 테스트 | T-E2E-01 |

## 2. 공식 제약 (C)

| ID | 제약 (요약) | 대응 | 테스트 |
| --- | --- | --- | --- |
| C-01 | Python 3.8 이상 | 3.8 호환 문법만 사용, 표준 라이브러리만 | T-CON-02 (+ 3.8 실행 확인, 미검증) |
| C-02 | `dict`, `set`, `collections` 사용 금지; 내장 컬렉션으로 해시맵·캐시 대체 금지 | AST 정적 검사 테스트 | T-CON-01 |
| C-03 | 고정 길이 배열·인덱스 접근 수준은 제한적 허용 | 버킷 배열·힙 배열에 `list` 사용 (D-01) | — |
| C-04 | 자료구조별 독립 모듈/파일 | `dlinkedlist.py` · `hashmap.py` · `minheap.py` | T-CON-03 |
| C-05 | 핵심 클래스·함수 주석/docstring | 공개 클래스·메서드 docstring 검사 | T-CON-04 |
| C-06 | 네트워크·영속성·복합 자료형(List/Set/Sorted Set)·동시성 범위 밖 | 구현하지 않음 | — |

## 3. 보너스 (B) — 필수 아님, M1 범위 밖 (Owner 별도 결정)

| ID | 과제 | 비고 |
| --- | --- | --- |
| B-1 | 동적 배열 직접 구현 (append/get/set/remove, capacity 2배) | 버킷 테이블·힙 저장소에 적용 가능. 적용 시 C-03 의존 감소 |
| B-2 | 스택/큐/덱 조사 → `STACK_QUEUE_DEQUE.md` | 문서 과제 |
| B-3 | 이진 트리 + 전위/중위/후위/레벨 순회 | 힙 = 배열로 표현한 완전 이진 트리 관점 |
| B-4 | BST 삽입/탐색/삭제 + 중위 순회 정렬 | |
| B-5 | `PUBLISH` / `SUBSCRIBE` 채널 메시징 | 연결 리스트를 구독자 버퍼로 재사용. 단일 프로세스 REPL에서의 구독 표현 방식은 별도 설계 필요 |

## 4. 설계 선택 (D) — 원문에 규정 없음, 구현자 결정 · Owner 검토 대상

| ID | 쟁점 | 선택 | 이유 |
| --- | --- | --- | --- |
| D-01 | C-02의 허용 범위 해석 (M1.1 Owner 보완) | **핵심 자료구조**(해시맵·연결 리스트·힙)는 `[None] * n` 고정 길이 `list`만 배열로 쓰고 `append/extend/insert/sort` 등 내장 증감·정렬 기능을 쓰지 않는다. `dict`·`set`·`frozenset`·`collections`·`heapq`·`bisect`·`shlex`·`functools`·`hash()`·`sorted()`로 핵심 기능을 대체하지 않는다(핵심 3개 모듈의 표준 라이브러리 import는 `typing`, 해시맵은 자체 `dlinkedlist`도 재사용). **출력·파싱용 단순 시퀀스**(예: `keys()` 결과 배열, 향후 토큰 목록)는 핵심 기능이 아니므로 `list` 사용을 허용한다. 테스트 코드는 비교 도구로 `sorted`·`set`·`random` 등을 쓸 수 있다. 명령 분기는 `if/elif` | 원문의 "내장 컬렉션으로 해시맵/캐시 대체 금지" 취지. 언어 내부(`__dict__`, kwargs)는 대상 아님 |
| D-02 | 해시 함수 | FNV-1a 64-bit, 키를 UTF-8 바이트로 인코딩 후 계산, `& (capacity-1)`로 인덱스 (capacity는 2의 거듭제곱, 초기 8) | 직접 설계·설명 가능, 한글 키도 바이트 단위로 균일 처리, Python `hash()`의 실행마다 바뀌는 salt 회피 |
| D-03 | 로드 팩터 경계 | 삽입으로 크기가 늘어난 **직후** `size/capacity > 0.75`이면 확장. 정확히 0.75는 확장하지 않음 (8칸에 6개 유지, 7개째에 16칸) | 원문 "초과" 문구 그대로 |
| D-04 | 만료 정리 시점 | 유효한 Store 명령에서 ① 힙 top부터 기한이 지난 레코드를 정리 ② 키 기반 명령이면 해당 키의 만료도 검사. CLI에서 거부된 입력은 Store를 호출하지 않는다 | DBSIZE/KEYS/INFO에도 만료 정리를 반영한다. 비용은 기한이 지난 힙 레코드 수와 힙 연산 비용에 따라 달라진다 |
| D-05 | TTL 남은 초 반올림 | `floor(expire_at - now)`, 최소 0 | 원문 예시(`EXPIRE 3` 직후 `TTL` → 2)와 일치 |
| D-06 | 오래된 힙 항목 | 힙은 `(expire_at, key)`만 저장. pop한 항목은 해시맵의 현재 엔트리 `expire_at`과 **같을 때만** 유효, 아니면 버림(lazy deletion). 재EXPIRE·SET 덮어쓰기·DEL·재삽입 모두 같은 규칙으로 처리 | 원문 허용 전략. 힙 임의 삭제(O(n)) 불필요 |
| D-07 | OOM 거부된 덮어쓰기 (M1.1 Owner 보완) | **살아 있는** 기존 엔트리의 값·TTL·LRU 위치·used_memory를 모두 보존한다. 명령 실행 전 이미 만료된 엔트리를 정리하는 것(D-04)은 별개로, OOM 여부와 관계없이 수행된다 | 실패한 명령은 살아 있는 상태를 바꾸지 않는 원칙 |
| D-08 | `evicted_keys` 대상 (M1.1 Owner 승인) | LRU 제거만 계수. TTL 만료·DEL은 미포함 | 원문 "제거된 키"를 LRU 제거 문맥으로 해석. 실제 Redis도 만료는 `expired_keys`로 별도 집계 |
| D-09 | 값·키 파싱 (M1.3 확정) | 공백·탭 구분 토큰 + 큰따옴표 토큰(공백 포함 가능). 따옴표 안의 이스케이프는 `\"`·`\\` 두 가지뿐이고 다른 역슬래시는 그대로 둔다. 따옴표는 저장 값에 포함하지 않으며 `""`는 빈 문자열. **혼합 규칙:** 큰따옴표는 토큰 시작에서만 열 수 있고, 닫는 따옴표 뒤에는 공백이나 줄 끝이 와야 한다 — `ab"c`, `"a"b` → `(error) ERR invalid quoted argument`. 닫히지 않은 따옴표 → `(error) ERR unbalanced quotes in request`. 작은따옴표는 일반 문자. 빈 줄은 무출력 | 원문 예시 `SET user:1 "Alice"` → used_memory 계산이 따옴표 제외일 때만 예시(22)와 일치. 규칙이 하나뿐이도록 혼합 형태를 거부 |
| D-10 | 명령명 표기 | 명령명은 대소문자 무시. unknown 에러는 입력 그대로, 인자 개수 에러는 대문자 명령명(`'GET'`) | 원문 에러 예시와 일치 |
| D-11 | `CONFIG SET maxmemory`로 한도를 낮춘 경우 (M1.1 Owner 승인 · **공식 요구 아님**) | 필요한 경우 **즉시 LRU 제거**하여 `used_memory ≤ maxmemory` 유지. 원문은 "SET 이후" 제거만 규정하므로 이 규칙은 설계 선택이다 | 불변식을 항상 유지해 설명·테스트가 단순 |
| D-12 | 음수 maxmemory, 범위 | 음수·비정수 → 정수 에러 | 원문 "0 이상의 정수" |
| D-13 | EXISTS·EXPIRE·TTL·실패한 GET의 LRU 갱신 | 갱신하지 않음 (SET·GET 성공만). 실패한 GET은 LRU 순서를 바꾸지 않지만, 대상이 만료된 엔트리면 삭제는 수행한다(F-11·F-16) | 원문이 SET/GET만 명시 |
| D-14 | 지원 외 CONFIG 파라미터·하위 명령, INFO 다른 섹션 (M1.3 보완) | `CONFIG SET <other>` → `(error) ERR unsupported CONFIG parameter '<p>'`; `CONFIG GET` 등 SET 외 하위 명령 → `(error) ERR unknown subcommand '<sub>'`; `CONFIG`·`CONFIG SET` 인자 개수 오류 → `'CONFIG'` 인자 개수 에러; `INFO`(인자 없음)·`INFO memory` → 메모리 섹션; 그 외 섹션 → 빈 출력 | 범위 밖 기능을 명확히 거부 |
| D-15 | 값 출력 | `"value"` 형태, 값 안의 `"`·`\`는 이스케이프해 표시 | 입력 규칙(D-09)과 대칭 |
| D-16 | 시간 소스 | `Store(clock=time.monotonic)` 주입 | TTL 테스트를 sleep 없이 결정적으로 수행, 시스템 시계 변경 영향 제거 |
| D-17 | 콘솔 인코딩 (Windows) | REPL 시작 시 stdin/stdout을 UTF-8로 재설정(`reconfigure`, 3.7+) — M1에서 실제 콘솔·파이프 입력 모두 확인 | 한글 키/값의 used_memory가 콘솔 코드페이지에 좌우되지 않도록 |
| D-18 | 최소 힙 내부 저장소 (M1.1 Owner 보완) | `[None] * capacity` 고정 길이 배열 + `_size`(논리 크기) 직접 관리. 초기 용량 8, 가득 차면 2배 새 배열을 만들어 인덱스 복사. 축소 없음. pop 후 비운 칸은 `None`으로 되돌려 참조 해제 | 배열 확장 원리를 직접 다룸. 보너스 B-1의 **범용 동적 배열**(append/get/set/remove API)과는 별개이며 B-1을 구현한 것으로 보지 않는다 |
| D-19 | 이중 연결 리스트 노드 소속 검사 | 분리된 노드·센티넬은 `ValueError`로 거부. **다른 리스트에 속한 노드는 검출하지 않는다** | 원문이 노드 필드를 `prev`·`next`·`data`로 정하므로 소속 필드를 추가하지 않음. Store가 Entry의 노드만 넘기도록 보장 |
| D-20 | Store 반환 형식 (M1.2) | Store는 도메인 값(`str`/`None`/`int`/`list`/`MemoryInfo`)과 도메인 예외(`OOMError`, `ValueError`, `TypeError`)만 돌려준다. `OK`·`(nil)`·`(integer) N`·`(error) ...` 문자열은 M1.3 명령 계층이 만든다 | 자료구조 로직과 출력 형식을 분리해 각각 독립 테스트 |
| D-21 | 명령 하나의 시간 기준 (M1.2) | 공개 메서드마다 시계를 한 번만 읽고 만료 정리·판정·TTL 계산에 같은 `now`를 쓴다 | 한 명령 안에서 "정리 시점엔 살아 있고 판정 시점엔 만료" 같은 불일치 제거 |
| D-22 | 만료 정리와 LRU 제거 순서 (M1.2) | 만료 정리를 먼저 하고 그 다음 한도 초과 여부를 판단한다 (SET, CONFIG SET 모두) | 이미 만료된 키가 LRU 제거로 계수되어 `evicted_keys`가 부풀지 않도록 (D-08과 정합) |
| D-23 | stale 힙 항목 누적 (M1.2) | 압축하지 않는다. 한계로 기록하고 백로그로 둔다 | 정확성은 D-06 규칙으로 보장. 과도한 최적화 지양 (Owner 지시) |
| D-24 | CLI 정수 토큰 (M1.3 · Notion M1.3 지시 권고 · **공식 요구 아님**) | ASCII 10진수만: 부호(`+`/`-`) 1개 선택 + 숫자 1개 이상, 선행 0 허용. `1.5`·`1e3`·`0x10`·전각/기타 문자 숫자 거부. 선행 0을 뺀 유효 자릿수 20 초과는 변환 전에 거부. 범위: `maxmemory` 0~2^63−1, `EXPIRE seconds` −2^31~2^31−1. 범위 밖·비정수 → `(error) ERR value is not an integer or out of range`. 검증 실패는 Store를 호출하지 않으므로 상태 불변, REPL 계속 | 2^63−1은 Redis의 64비트 부호 정수 한도, ±2^31은 TTL 초 단위로 약 68년 — `time.monotonic()`(배정밀도 실수)에 더해도 1µs 미만 정밀도 유지. 긴 숫자 문자열의 변환 비용·Python 자릿수 한도 회피 |
| D-25 | 명령 인자 개수 규칙 (M1.3) | 토큰 수(명령 포함): SET 3, GET 2, DEL 2(키 1개만), EXISTS 2, DBSIZE 1, KEYS 1(패턴 없음 — `KEYS *`도 인자 개수 에러), EXPIRE 3, TTL 2, INFO 1~2, CONFIG SET 4. `exit`/`quit`는 토큰 1개일 때만 종료, 인자가 붙으면 인자 개수 에러 | 원문 명령 형식을 그대로 따른다. 다중 키 DEL·KEYS 패턴은 원문이 요구하지 않음 |
| D-26 | 출력 표시 (M1.3) | `"value"` 표시는 `\\`·`\"`와 줄바꿈·CR·탭(`\n`·`\r`·`\t`)을 이스케이프해 한 줄로 보인다(저장 값은 그대로). KEYS는 원문 예시처럼 `1. "k"` 번호 목록, 비면 `(empty array)`. CLI는 stdin/stdout을 UTF-8로 재설정(`errors="replace"` 입력) | D-15 구체화, D-17 실행 |

## 5. 진행 상태

판정 기준: **PASS** = 구현 + 자동 테스트로 확인 · **PARTIAL** = 일부만 확인 · **미검증** = 실행 근거 없음. 기준: `feat/m1-core` M1.3 커밋, Windows 11 · Python 3.14.6, **121 tests PASS**, Windows 대화형 콘솔 실측([m1.3-windows-console.txt](../evidence/m1.3-windows-console.txt)). 필수 기능 판정은 실행 환경(3.8)·학습 완료·제출 판정과 분리한다.

| 범위 | 상태 | 근거 |
| --- | --- | --- |
| F-01~F-03 이중 연결 리스트 | **PASS** | `dlinkedlist.py`, T-DL-01~09 |
| F-04~F-07 체이닝 해시맵 | **PASS** | `hashmap.py`, T-HM-01~10 |
| F-08~F-10 최소 힙 | **PASS** | `minheap.py`, T-HP-01~08 |
| F-11 명령 전 만료 확인 | **PASS** | `store.py`, T-TTL-05~08 |
| F-12 Redis 스타일 출력 | **PASS** | `resp.py`, `test_resp`, T-CLI-01 |
| F-13~F-21 String 명령 6개 | **PASS** | Store T-ST·T-LRU·T-TTL-09 + 출력 `test_commands_errors`·`test_cli` |
| F-22~F-24 CONFIG SET maxmemory · 정수 에러 · INFO memory | **PASS** | T-MEM-01~04, T-ERR-03, D-24 경계 |
| F-25~F-27 used_memory · LRU 제거 · evicted_keys | **PASS** | T-MEM-05~07, T-LRU-05~09 |
| F-28 OOM 거부 + 에러 문자열 | **PASS** | T-LRU-08, `test_commands_errors` |
| F-29~F-32 EXPIRE · TTL · 힙 기반 만료 | **PASS** | T-TTL-01~14 (T-TTL-14 정수 파싱은 M1.3 완료) |
| F-33~F-34 REPL · exit/quit | **PASS** | T-CLI-02~03, subprocess T-E2E-02, Windows 콘솔 실측 |
| F-35~F-38 표준 에러 4종 | **PASS** | T-ERR-01~03, OOM 문자열 |
| F-39 값 파싱(공백 없는 값 + 큰따옴표 값) | **PASS** | `parser.py`, T-PAR-01~06 (+ D-09 혼합 규칙) |
| F-40 원문 참고 예시 (공식 요구 아님, 검증 시나리오) | **재현 PASS** | T-E2E-01(FakeClock) + Windows 콘솔 실측(실제 3초) |
| C-02~C-05 | **PASS** | T-CON-01, T-CON-03~05 (모듈별 import 허용 목록) |
| C-06 범위 밖 기능 미구현 | **PASS** | 네트워크·영속성·복합 자료형·동시성 코드 없음 |
| C-01 Python 3.8 이상 | **PARTIAL** — 제품·테스트 3.8 문법 검사 PASS, **3.8 인터프리터 실행 미검증** | T-CON-02, Lead의 tests/ 3.8 문법 확인 |
| D-11 CONFIG 한도 축소 즉시 제거 (Owner 승인 설계 선택) | 구현·테스트 PASS — 공식 요구 아님 | T-MEM-03 |
| B-1~B-5 보너스 | 범위 밖 | Owner 별도 결정 |

실행 로그 요약은 [test-plan.md §6](test-plan.md#6-실행-결과).

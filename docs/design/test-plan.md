# 테스트 계획 — B5-1 Mini Redis (M1.3: 전체 필수 범위 실행 완료)

- 러너: `python -m unittest discover -s tests -v` (표준 라이브러리, 외부 설치 없음)
- 시간: `Store(clock=FakeClock())` 주입으로 TTL을 sleep 없이 검증 (D-16). 실제 시간 경과 확인은 수동 실측 1회로 evidence에 기록.
- 모든 Store 시나리오 끝에 `_check_invariants()` 호출 ([architecture.md §3](architecture.md#불변식-store-명령-처리-시점)).
- 요구 ID는 [requirements.md](requirements.md). **F/C = 필수 대응**, D = 설계 선택 고정용. 보너스(B)는 범위 밖.

## 1. 자료구조 단위 테스트

| 테스트 | 내용 | 요구 |
| --- | --- | --- |
| T-DL-01 | Node에 `prev`·`next`·`data` 존재, 생성 시 `prev/next = None` | F-01 |
| T-DL-02 | `insert_front` 순서·반환 노드 | F-02 |
| T-DL-03 | `insert_back` 순서·반환 노드 | F-02 |
| T-DL-04 | `remove_front`/`remove_back` 값 반환, 빈 리스트 `None` | F-02 |
| T-DL-05 | `remove_node` 중간·첫·끝·유일 노드, 길이 갱신 | F-02 |
| T-DL-06 | 분리된 노드 재제거 → `ValueError` | F-02 |
| T-DL-07 | `move_to_front` 중간·끝·이미 front | F-02 |
| T-DL-08 | 역방향 연결(prev) 무결성: 앞→뒤 / 뒤→앞 순회가 서로 역순 | F-01 |
| T-DL-09 | O(1) 구조 확인 (시간 측정 대신 결정적 검사로 변경): ① 필수 6개 메서드의 AST에 `for`/`while` 없음, 순회 도구 호출 없음 ② 1만 노드 리스트에서 `iter_nodes`·`__iter__`를 예외로 막은 상태로 6개 연산 성공 | F-03 |
| T-HM-01~06 | `put/get/remove/contains/keys/size` 정상·없는 키·덮어쓰기(크기 불변) | F-04 |
| T-HM-07 | `fnv1a_64` 알려진 벡터: `""` → `0xcbf29ce484222325`, `"a"` → `0xaf63dc4c8601ec8c`; 한글 키가 UTF-8 바이트로 계산됨; 실행 간 결정적 | F-05, D-02 |
| T-HM-08 | 강제 충돌 해시(항상 0)로 100개 키 put/get/remove/덮어쓰기 | F-06 |
| T-HM-09 | cap 8에서 6개 → cap 8 유지, 7개째 → cap 16; 덮어쓰기는 확장 없음 | F-07, D-03 |
| T-HM-10 | 확장 후 모든 키 조회·삭제 가능, 1,000개 삽입 시 cap이 2의 거듭제곱이며 `size/cap ≤ 0.75` | F-07 |
| T-HP-01~04 | `push/pop/peek/size`, 빈 힙 `None` | F-08 |
| T-HP-05 | 무작위 1,000개 push 후 pop 순서가 정렬 결과와 같음 (비교용 `sorted`는 테스트에서만) | F-09 |
| T-HP-06 | `(expire_at, key)` 튜플: 시간 우선, 동시각은 키 순, 완전 중복 허용; `<`만 지원하는 객체로도 동작 | F-10 |
| T-HP-07 | 용량 경계: cap 2에서 3번째 push → cap 4, 요소 보존, pop 후 축소 없음; 잘못된 capacity → `ValueError` | F-09, D-18 |
| T-HP-08 | 시드 고정 무작위 push/pop 반복 후 매 단계 힙 조건(`items[parent] ≤ items[child]`)과 `_size` 이후 칸 `None` 확인 | F-09, D-18 |

## 2. Store · 명령 테스트

> M1.2는 이 표를 **Store 도메인 값**(`None`/`str`/`int`/`list`/`MemoryInfo`/`OOMError`)으로 검증했다. 표의 출력 문자열(`OK`, `(nil)`, `"value"`, `1. "k"`, `(empty array)`, OOM 에러 문자열) 확인은 M1.3 T-CLI·T-E2E에서 한다. T-TTL-14(문자열 정수 파싱)는 M1.3, Store 수준 `TypeError`만 M1.2에서 확인.

| 테스트 | 내용 | 요구 |
| --- | --- | --- |
| T-ST-01 | SET → OK, GET → 값 | F-13 |
| T-ST-02 | 없는 키 GET → nil | F-15 |
| T-ST-03 | GET 출력 `"value"` 형식, 따옴표·역슬래시 포함 값의 이스케이프 | F-15, D-15 |
| T-ST-04 | DEL 1 / 0 | F-17 |
| T-ST-05 | DEL 후 LRU 길이·used_memory 감소, 불변식 | F-18 |
| T-ST-06 | EXISTS 1/0, LRU 순서 불변 | F-19, D-13 |
| T-ST-07 | DBSIZE 증감 (덮어쓰기는 불변) | F-20 |
| T-ST-08 | KEYS 번호 형식 `1. "k"`, 순서 무관 비교 | F-21 |
| T-ST-09 | 빈 DB KEYS → `(empty array)` | F-21 |
| T-MEM-01 | `CONFIG SET maxmemory 30` → OK, INFO에 반영 | F-22 |
| T-MEM-02 | `maxmemory 0` → 무제한 (큰 값 SET 허용, 제거 없음) | F-22 |
| T-MEM-03 | 한도 낮춤 → 즉시 제거·불변식 3 | D-11 (**Owner 승인 설계 선택**, 공식 요구 아님) |
| T-MEM-04 | INFO 출력에 3개 항목 | F-24 |
| T-MEM-05 | ASCII used_memory 계산 | F-25 |
| T-MEM-06 | 한글 키/값: `SET 이름 "김철수"` → 15, 이모지 4바이트 | F-25 |
| T-MEM-07 | 덮어쓰기 차액 반영 (긴 값 → 짧은 값 → 긴 값), DEL 후 0 복귀 | F-25 |
| T-LRU-01 | 삽입 순서대로 LRU 리스트 구성 | F-26 |
| T-LRU-02 | SET 덮어쓰기 → MRU 이동 | F-13 |
| T-LRU-03 | GET 성공 → MRU 이동, 이후 제거 대상이 바뀜 | F-16 |
| T-LRU-04 | 실패한 GET(없는 키)은 LRU를 바꾸지 않는다. 만료된 키의 GET은 그 엔트리를 **삭제**하지만(F-11) 살아 있는 다른 키들의 순서는 바꾸지 않는다 | F-16, D-13 |
| T-LRU-05 | 원문 예시 maxmemory 30 시나리오 → user:1 제거, used 22 | F-26 |
| T-LRU-06 | 한 번의 SET으로 여러 키 제거 (이하가 될 때까지 반복) | F-26 |
| T-LRU-07 | evicted_keys 누적; 만료·DEL은 미증가 | F-27, D-08 |
| T-LRU-08 | 단일 엔트리 > maxmemory → OOM 문자열, 새 키 없음, 기존 키 덮어쓰기 시 값·TTL·LRU 위치·used 보존 | F-28, F-38, D-07 |
| T-LRU-09 | 엔트리 크기 == maxmemory → 허용 (다른 키 모두 제거) | F-26, F-28 경계 |
| T-TTL-01 | 없는 키 EXPIRE → 0 | F-29 |
| T-TTL-02 | EXPIRE → 1, TTL → 남은 초 | F-29, F-31 |
| T-TTL-03 | EXPIRE 0 / 음수 → 키 삭제 후 1; 없는 키면 0 | F-30 |
| T-TTL-04 | TTL -2 / -1 / N, 2.9초 남음 → 2 (floor) | F-31, D-05 |
| T-TTL-05 | 만료 후 GET → nil, 키 삭제됨 | F-11 |
| T-TTL-06 | 만료 후 EXISTS 0, TTL -2, DEL 0 | F-11 |
| T-TTL-07 | 만료 후 DBSIZE·KEYS·INFO에서 제외, used_memory 감소 | F-11, D-04 |
| T-TTL-08 | 만료 경계: `now == expire_at`이면 만료 | D-04 |
| T-TTL-09 | TTL 있는 키 SET 덮어쓰기 → TTL -1, 옛 만료 시각이 지나도 살아 있음 | F-14, D-06 |
| T-TTL-10 | TTL 있는 키 DEL → 같은 키 재SET → 옛 만료 시각이 지나도 살아 있음 | F-18, D-06 |
| T-TTL-11 | EXPIRE 재설정(짧게→길게, 길게→짧게) 후 새 시각 기준으로만 만료 | D-06 |
| T-TTL-12 | 같은 시각 중복 EXPIRE 항목 → 오작동 없음 | D-06 |
| T-TTL-13 | 다수 키 만료 시 힙 순서대로 정리, 불변식 4 | F-32 |
| T-TTL-14 | EXPIRE 비정수 → 정수 에러 | F-37 |

## 3. 파서 · 에러 · CLI

| 테스트 | 내용 | 요구 |
| --- | --- | --- |
| T-PAR-01 | 공백 구분 토큰, 연속 공백·탭 무시 | F-39 |
| T-PAR-02 | `"Alice"` → `Alice` | F-39, D-09 |
| T-PAR-03 | `"hello world"` 공백 포함 값 | F-39 |
| T-PAR-04 | `"a\"b"`, `"a\\b"` 이스케이프 | D-09 |
| T-PAR-05 | 닫히지 않은 따옴표 → 에러, 실행 안 됨 | D-09 |
| T-PAR-06 | 빈 문자열 값 `""` 허용 | D-09 |
| T-ERR-01 | `HELLO` → unknown command `'HELLO'` (입력 그대로) | F-35, D-10 |
| T-ERR-02 | 명령별 인자 부족·초과 → wrong number `'GET'` 등 (전 명령) | F-36 |
| T-ERR-03 | `CONFIG SET maxmemory abc`, 음수, 소수 → 정수 에러 | F-23, F-37, D-12 |
| T-ERR-04 | `CONFIG SET timeout 1` → unsupported parameter | D-14 |
| T-ERR-05 | 소문자 명령(`set`, `get`) 동작 | D-10 |
| T-CLI-01 | 반환 종류별 포맷: OK / (nil) / (integer) N / (error) … / 배열 / INFO | F-12 |
| T-CLI-02 | `repl(StringIO 입력, StringIO 출력)`: 각 입력 전 `mini-redis> ` 출력 | F-33 |
| T-CLI-03 | `exit`, `quit`, `QUIT`, EOF로 종료 | F-34 |
| T-E2E-01 | 원문 §8 **참고** 실행 예시(공식 필수 요구 아님) 전체를 FakeClock으로 재현(3초 경과 포함), 출력 비교 + 원문 에러 예시 3종 | F-40 |
| T-E2E-02 | `python -m mini_redis`를 subprocess로 실행해 파이프 입력(UTF-8 한글 포함) 처리 | F-33, D-17 |

## 4. 제약 정적 검사

| 테스트 | 내용 | 요구 |
| --- | --- | --- |
| T-CON-01 | `mini_redis/*.py` AST에서 `dict`/`set`/`frozenset`/`hash`/`sorted` 호출, dict·set 리터럴·컴프리헨션, `append/extend/insert/sort` 메서드 호출, `collections`·`heapq`·`bisect`·`shlex`·`functools`·`queue`·`array` import 없음. 핵심 3개 모듈은 `typing`(+ hashmap의 `.dlinkedlist`)만 import. `list.pop/remove` 호출은 자체 메서드명과 겹쳐 자동 검사에서 제외하고 리뷰로 확인 | C-02, D-01 |
| T-CON-02 | `ast.parse(src, feature_version=(3, 8))` 통과 (문법 수준) | C-01 |
| T-CON-03 | `dlinkedlist.py`·`hashmap.py`·`minheap.py`가 각각 해당 클래스를 정의 | C-04 |
| T-CON-04 | 모듈·공개 클래스·공개 메서드와 `_heapify_up`·`_heapify_down`·`_grow`·`_resize` docstring 존재 | C-05 |
| T-CON-05 | `mini_redis/`·`tests/`의 import가 표준 라이브러리 허용 목록 또는 로컬 패키지뿐 (3.8에는 `sys.stdlib_module_names`가 없어 명시 목록 사용) | C-01 |

## 5. 수동 실측 (evidence 기록 대상)

| ID | 내용 | 비고 |
| --- | --- | --- |
| M-01 | Windows PowerShell 대화형 REPL에서 원문 예시 입력·실제 3초 대기 | 화면 캡처 또는 로그 |
| M-02 | Windows 콘솔 한글 키/값 SET → INFO used_memory | D-17 확인 |
| M-03 | Python 3.8 실제 인터프리터로 전체 테스트 | 현재 PC에 3.8 미설치 — 방법은 RESUME 결정 사항 |
| M-04 | 교육장 Mac에서 clone → 테스트 실행 | 환경 독립 재개 확인 |

## 6. 실행 결과

### M1.1 (2026-12-14, `feat/m1-core`)

- 명령: `python -m unittest discover -s tests -v` · Python **3.14.6** · Windows 11
- 결과: **39 tests, 39 passed, 0 failed** (Codex 구현 후 1회, Lead 독립 검증 1회 — 같은 결과)
- 대상: T-DL-01~09, T-HM-01~10, T-HP-01~08, T-CON-01~05 → **PASS**
- 검사기 신뢰도 확인(Lead, 임시 사본): `dict()` 삽입, `import heapq`, `list.append` 사용, `move_to_front` 안 순회, 확장 조건 `>=` — 5개 변형 모두 해당 테스트가 **실패로 검출**
- **미실시:** §2 Store·명령(T-ST, T-MEM, T-LRU, T-TTL), §3 파서·에러·CLI(T-PAR, T-ERR, T-CLI, T-E2E) — 구현 범위 밖. §5 수동 실측 M-01~M-04 미실시
- **미검증:** Python 3.8 인터프리터 실행 (T-CON-02는 3.8 문법 파싱·주석 검사만 수행)

### M1.2 (2026-12-14, `feat/m1-core`)

- 명령: `python -m unittest discover -s tests -v` · Python **3.14.6** · Windows 11
- 결과: **87 tests, 87 passed, 0 failed** = M1.1 기준 39 + 신규 48 (`test_store_string` 11, `test_memory_lru` 18, `test_ttl` 19). Codex 1회, Lead 독립 1회 — 같은 결과
- 대상: T-ST-01~09, T-MEM-01~07, T-LRU-01~09, T-TTL-01~13 (도메인 수준) → **PASS**. 추가 복합: 원문 예시(user:1 제거·22바이트·evicted 1), 한글·이모지 바이트, TTL 키 덮어쓰기, TTL 키의 LRU 제거 후 재삽입, 만료 정리 후 한도 판정(만료는 evicted 미계수), 연쇄 제거, OOM 후 정합성, 공개 호출당 시계 1회
- TTL 테스트는 `tests/fakeclock.py`로 시간을 진행하며 `sleep`을 쓰지 않는다. 시나리오마다 `Store._check_invariants()` 호출
- 변형 검출(Lead, 임시 사본): 덮어쓰기 TTL 유지 · stale 힙이 살아 있는 키 삭제 · CONFIG에서 정리 전 제거 · OOM `>=` · 제거 시 used_memory 미갱신 · GET 성공 MRU 미이동 · 만료를 eviction으로 계수 · TTL ceil — **8종 모두 실패로 검출**
- 참고(증거 아님): Codex가 5,000회 무작위 연산을 참조 모델과 비교했다고 보고했으나 저장소에 테스트로 남지 않아 근거로 계수하지 않음 → 백로그
- **미실시:** §3 파서·에러·CLI(T-PAR, T-ERR, T-CLI, T-E2E), T-TTL-14 파싱 부분, §5 수동 실측. **미검증:** Python 3.8 실행

### M1.3 (2026-12-14, `feat/m1-core`)

- 명령: `python -m unittest discover -s tests -v` · Python **3.14.6** · Windows 11
- 결과: **121 tests, 121 passed, 0 failed** = 기준 87 + 신규 34 (`test_parser` 8, `test_resp` 4, `test_commands_errors` 11, `test_cli` 11). Codex 1회, Lead 독립 1회 — 같은 결과
- 대상: T-PAR-01~06, T-ERR-01~05, T-CLI-01~03, T-E2E-01~02, T-TTL-14 → **PASS**. 추가: 모든 명령의 인자 부족·초과, 정수 경계(2^63−1 / 2^63, ±2^31 경계, 1만 자리 숫자, 전각 숫자, `1e3`, `+5`, `007`, `-0`), 실패 명령 뒤 상태·LRU·TTL·카운터 보존과 정상 명령 계속, 한글·이모지 바이트, subprocess UTF-8 파이프(`PYTHONIOENCODING` 제거, `PYTHONUTF8=0`)
- 변형 검출(Lead, 임시 사본) 10종 모두 실패로 검출: 비ASCII 숫자 허용 · EXPIRE 상한 제거 · 음수 maxmemory 허용 · 자릿수 가드 제거 · 파싱 에러 후 REPL 종료 · 따옴표 이스케이프 누락 · `"a"b` 허용 · stdin UTF-8 재설정 제거 · OOM 문자열 변경 · `KEYS *` 허용
- **수동 실측 M-01·M-02 PASS** (Lead, Windows 대화형 콘솔): Herdr pane 안 PowerShell에서 `python -m mini_redis` 실행, 원문 예시 전체를 실제 3.5초 대기와 함께 재현 — `used_memory:22`·`evicted_keys:1`·만료 후 `(nil)`·`(integer) -2`·원문 에러 3종 일치, 한글·이모지 SET/GET과 `used_memory:41`(13 + 15 + 13) 확인. 기록: [m1.3-windows-console.txt](../evidence/m1.3-windows-console.txt). 입력은 사람이 아닌 `herdr pane run`으로 전달 → Owner 직접 타이핑 실습은 별도
- **미실시:** M-03 Python 3.8 실행(인터프리터 없음, 설치 금지), M-04 교육장 Mac 재개

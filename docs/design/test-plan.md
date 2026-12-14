# 테스트 계획 — B5-1 Mini Redis (M0, 구현 전)

- 러너: `python -m unittest discover -s tests -v` (표준 라이브러리, 외부 설치 없음)
- 시간: `Store(clock=FakeClock())` 주입으로 TTL을 sleep 없이 검증 (D-16). 실제 시간 경과 확인은 수동 실측 1회로 evidence에 기록.
- 모든 Store 시나리오 끝에 `_check_invariants()` 호출 ([architecture.md §3](architecture.md#불변식-모든-명령-종료-시점)).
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
| T-DL-09 | O(1) 구조 확인: 연산이 리스트 길이와 무관한 고정 포인터 조작임을 코드 리뷰 + 10만 노드에서 `move_to_front` 반복 시간이 길이에 비례하지 않음(참고 측정) | F-03 |
| T-HM-01~06 | `put/get/remove/contains/keys/size` 정상·없는 키·덮어쓰기(크기 불변) | F-04 |
| T-HM-07 | `fnv1a_64` 알려진 벡터: `""` → `0xcbf29ce484222325`, `"a"` → `0xaf63dc4c8601ec8c`; 한글 키가 UTF-8 바이트로 계산됨; 실행 간 결정적 | F-05, D-02 |
| T-HM-08 | 강제 충돌 해시(항상 0)로 100개 키 put/get/remove/덮어쓰기 | F-06 |
| T-HM-09 | cap 8에서 6개 → cap 8 유지, 7개째 → cap 16; 덮어쓰기는 확장 없음 | F-07, D-03 |
| T-HM-10 | 확장 후 모든 키 조회·삭제 가능, 1,000개 삽입 시 cap이 2의 거듭제곱이며 `size/cap ≤ 0.75` | F-07 |
| T-HP-01~04 | `push/pop/peek/size`, 빈 힙 `None` | F-08 |
| T-HP-05 | 무작위 1,000개 push 후 pop 순서가 정렬 결과와 같음 (비교용 `sorted`는 테스트에서만) | F-09 |
| T-HP-06 | `(expire_at, key)` 튜플: 시간 우선, 동시각은 키 순 | F-10 |

## 2. Store · 명령 테스트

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
| T-MEM-03 | 한도 낮춤 → 즉시 제거·불변식 3 | D-11 (Owner 확인 대기) |
| T-MEM-04 | INFO 출력에 3개 항목 | F-24 |
| T-MEM-05 | ASCII used_memory 계산 | F-25 |
| T-MEM-06 | 한글 키/값: `SET 이름 "김철수"` → 15, 이모지 4바이트 | F-25 |
| T-MEM-07 | 덮어쓰기 차액 반영 (긴 값 → 짧은 값 → 긴 값), DEL 후 0 복귀 | F-25 |
| T-LRU-01 | 삽입 순서대로 LRU 리스트 구성 | F-26 |
| T-LRU-02 | SET 덮어쓰기 → MRU 이동 | F-13 |
| T-LRU-03 | GET 성공 → MRU 이동, 이후 제거 대상이 바뀜 | F-16 |
| T-LRU-04 | GET 실패·만료 GET → LRU 불변 | F-16 |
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
| T-E2E-01 | 원문 §8 실행 예시 전체를 FakeClock으로 재현(3초 경과 포함), 출력 비교 | F-40 |
| T-E2E-02 | `python -m mini_redis`를 subprocess로 실행해 파이프 입력(UTF-8 한글 포함) 처리 | F-33, D-17 |

## 4. 제약 정적 검사

| 테스트 | 내용 | 요구 |
| --- | --- | --- |
| T-CON-01 | `mini_redis/*.py` AST에서 `dict`/`set` 호출·리터럴·컴프리헨션, `collections`·`shlex`·`heapq`·`functools.lru_cache` import 없음 | C-02, D-01 |
| T-CON-02 | `ast.parse(src, feature_version=(3, 8))` 통과 (문법 수준) | C-01 |
| T-CON-03 | `dlinkedlist.py`·`hashmap.py`·`minheap.py`가 각각 해당 클래스를 정의 | C-04 |
| T-CON-04 | 공개 클래스·공개 메서드 docstring 존재 | C-05 |

## 5. 수동 실측 (evidence 기록 대상)

| ID | 내용 | 비고 |
| --- | --- | --- |
| M-01 | Windows PowerShell 대화형 REPL에서 원문 예시 입력·실제 3초 대기 | 화면 캡처 또는 로그 |
| M-02 | Windows 콘솔 한글 키/값 SET → INFO used_memory | D-17 확인 |
| M-03 | Python 3.8 실제 인터프리터로 전체 테스트 | 현재 PC에 3.8 미설치 — 방법은 RESUME 결정 사항 |
| M-04 | 교육장 Mac에서 clone → 테스트 실행 | 환경 독립 재개 확인 |

# Mini Redis 직접 실습 가이드

이 문서는 [학습 가이드](learning-guide.md)에서 설명한 개념을 실제 CLI에서 확인하기 위한 실습 순서이다. 구현 기준은 M1.3 커밋 `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`이며, 아래 시나리오는 2026-12-22 Windows · Python 3.14.6에서 실제 프로그램에 명령을 전달하여 확인하였다. [실행 증거](mission/evidence.md)에서 관찰값을 볼 수 있다.

학습자는 명령을 직접 입력하고 예상 결과와 비교한다. 학습자의 직접 실습 결과는 [§7](#7-학습자-기록)에 기록한다.

## 1. 환경 확인과 실행

저장소 루트 디렉터리를 PowerShell로 열고 다음을 실행한다. Python 모듈과 테스트 디렉터리가 현재 작업 위치에 있어야 한다.

```powershell
Get-Location
Get-ChildItem
python --version
python -m unittest discover -s tests -v
```

`mini_redis`와 `tests` 폴더를 확인한다. Python 3.8 이상이 요구되며, 이 작업의 실제 검증 환경은 Python 3.14.6이다. 테스트가 끝날 때 `Ran 121 tests`와 `OK`가 표시되면 통과한 것이다. 소요 시간은 PC에 따라 달라진다. 교육장 Mac에서는 2026-12-31에 학습자가 직접 실행해 통과했다([§7](#7-학습자-기록)). Mac에서 `python` 명령이 없으면 `python3`를 쓴다. Python 3.8에서의 실제 실행은 미검증이다. 별도 패키지나 Redis 서버를 설치할 필요는 없다.

```powershell
python -m mini_redis
```

`mini-redis>` 프롬프트가 나타나면 명령을 입력할 수 있다. 이제부터 표의 **입력** 열만 Mini Redis 안에 입력한다. `python -m mini_redis`와 PowerShell 명령은 프로그램 밖에서 실행한다.

### 매 실습의 시작과 끝

아래 2~6절의 각 실습은 빈 저장소에서 시작한다. 직전 실습이 끝나면 `quit`을 입력하여 프로그램을 종료하고 PowerShell에서 `python -m mini_redis`를 다시 실행한다. 종료하면 프로그램의 메모리 데이터와 카운터가 사라진다.

## 2. 기본 명령어와 문자열 파싱

### 2.1 저장·조회·목록

| 순서 | 입력 | 예상 출력 |
| --- | --- | --- |
| 1 | `DBSIZE` | `(integer) 0` |
| 2 | `KEYS` | `(empty array)` |
| 3 | `INFO memory` | 아래 초기 사용량 |
| 4 | `SET item "hello world"` | `OK` |
| 5 | `GET item` | `"hello world"` |
| 6 | `EXISTS item` | `(integer) 1` |
| 7 | `DBSIZE` | `(integer) 1` |
| 8 | `KEYS` | `1. "item"` |
| 9 | `TTL item` | `(integer) -1` |

초기 INFO memory 출력은 다음과 같다.

```text
used_memory:0
maxmemory:0
evicted_keys:0
```

`SET`으로 저장한 항목은 키를 통해 조회할 수 있고, `EXISTS`는 존재 여부, `DBSIZE`는 항목 수, `KEYS`는 전체 키 목록을 보여 준다. 공백이 있는 값은 큰따옴표로 감싸면 한 문자열로 처리된다. `KEYS`의 출력 순서는 보장되지 않으며 목록 번호와 순서를 제외하고 키 집합이 일치하는지 확인한다.

### 2.2 덮어쓰기, 빈 문자열과 삭제

같은 세션에서 이어서 실행한다.

| 입력 | 예상 출력 |
| --- | --- |
| `SET item ""` | `OK` |
| `GET item` | `""` |
| `INFO memory` | 아래 사용량 |
| `DEL item` | `(integer) 1` |
| `DEL item` | `(integer) 0` |
| `GET item` | `(nil)` |
| `EXISTS item` | `(integer) 0` |
| `DBSIZE` | `(integer) 0` |
| `KEYS` | `(empty array)` |

값을 빈 문자열로 덮어쓰면 키 `item`만 4바이트를 차지한다.

```text
used_memory:4
maxmemory:0
evicted_keys:0
```

빈 문자열은 저장된 값이며 `(nil)`은 해당 키를 찾지 못했다는 뜻이다. DEL의 1과 0은 각각 삭제 성공과 삭제할 키 없음이다.

## 3. 메모리 한도와 LRU

LRU는 최근 사용 순서에서 가장 오래 사용되지 않은 키를 제거하는 방식이다. 이 절에서 같은 데이터를 저장하되 GET이 제거 대상에 어떤 영향을 주는지 비교한다.

### 3.1 실험 A — 조회 없이 세 개 저장

새 세션을 시작하고 입력한다.

| 입력 | 예상 출력 |
| --- | --- |
| `CONFIG SET maxmemory 30` | `OK` |
| `SET user:1 Alice` | `OK` |
| `SET user:2 Bob` | `OK` |
| `SET user:3 Charlie` | `OK` |
| `GET user:1` | `(nil)` |
| `INFO memory` | 아래 사용량 |
| `KEYS` | 아래 목록 |

```text
used_memory:22
maxmemory:30
evicted_keys:1
```

실제 실행에서 나온 KEYS 목록은 다음과 같다. `user:2`와 `user:3`가 각각 한 번씩 나타나면 된다.

```text
1. "user:3"
2. "user:2"
```

계산은 `11 + 9 + 13 = 33`바이트이고, 첫 번째 키 11바이트를 제거하면 22바이트이다.

### 3.2 실험 B — 중간에 조회

`quit` 후 다시 실행한다. 반드시 새 세션에서 시작하여 A에서 저장된 값과 누적 제거 횟수를 초기화한다.

| 입력 | 예상 출력 |
| --- | --- |
| `CONFIG SET maxmemory 30` | `OK` |
| `SET user:1 Alice` | `OK` |
| `SET user:2 Bob` | `OK` |
| `GET user:1` | `"Alice"` |
| `SET user:3 Charlie` | `OK` |
| `GET user:2` | `(nil)` |
| `INFO memory` | 아래 사용량 |
| `KEYS` | 아래 목록 |

```text
used_memory:24
maxmemory:30
evicted_keys:1
```

```text
1. "user:3"
2. "user:1"
```

이번에는 GET user:1이 성공하면서 user:1이 MRU로 이동한다. 세 번째 키를 넣으면 가장 오래 사용되지 않은 user:2가 제거된다. 33-9=24바이트이다. 실험 A와 B에서 각각 사라진 키와 사용량, evicted_keys를 비교한다.

### 3.3 한도 축소와 단일 엔트리 OOM

실험 B의 세션을 유지한다. 한도를 13바이트로 낮추면 기존 user:1이 즉시 제거된다. 이것은 설계 선택 D-11이다.

| 입력 | 예상 출력 |
| --- | --- |
| `CONFIG SET maxmemory 13` | `OK` |
| `INFO memory` | used_memory:13, maxmemory:13, evicted_keys:2 |
| `GET user:1` | `(nil)` |
| `GET user:3` | `"Charlie"` |
| `SET user:3 12345678` | 아래 OOM 오류 |
| `GET user:3` | `"Charlie"` |
| `INFO memory` | used_memory:13, maxmemory:13, evicted_keys:2 |
| `CONFIG SET maxmemory 0` | `OK` |
| `SET user:3 12345678` | `OK` |
| `INFO memory` | used_memory:14, maxmemory:0, evicted_keys:2 |

INFO memory의 위 표는 세 줄을 한 셀에 요약한 것이다. OOM 출력은 다음과 같다.

```text
(error) OOM command not allowed when used_memory > 'maxmemory'
```

13바이트인 user:3(키 6 + 값 7)은 저장 가능하다. 8바이트 값으로 덮어쓰면 엔트리 자체가 14바이트가 되므로 OOM으로 거부된다. 기존 Charlie 및 사용량·누적 제거 수가 유지된다. 한도를 0으로 설정하면 무제한이 되어 같은 덮어쓰기가 성공한다.

## 4. UTF-8 바이트와 메모리 회계

새 세션에서 실행한다.

| 입력 | 예상 출력 |
| --- | --- |
| `SET 이름 "김철수"` | `OK` |
| `GET 이름` | `"김철수"` |
| `INFO memory` | used_memory:15, maxmemory:0, evicted_keys:0 |
| `SET emoji "😀"` | `OK` |
| `GET emoji` | `"😀"` |
| `INFO memory` | used_memory:24, maxmemory:0, evicted_keys:0 |
| `DEL 이름` | `(integer) 1` |
| `INFO memory` | used_memory:9, maxmemory:0, evicted_keys:0 |
| `DEL emoji` | `(integer) 1` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

`이름`은 두 음절로 6바이트, `김철수`는 세 음절로 9바이트이므로 15바이트이다. 키 emoji의 5바이트와 😀의 4바이트가 더해지면 총 24바이트이다. DEL 후 저장 데이터 수와 사용량이 줄어들지만 evicted_keys는 0으로 유지된다. 공식 메모리 계산에는 연결 리스트·힙·해시맵의 Python 객체 메모리 크기가 들어가지 않는다.

## 5. TTL 및 지연 삭제

TTL은 남은 유효 시간을 초 단위로 나타낸다. TTL 출력은 실제로 명령을 입력하는 속도에 따라 달라진다. 만료 전이는 기다린 뒤 입력하는 다음 Store 명령에서 확인한다.

### 5.1 만료 시간 설정·경과

새 세션에서 실행한다.

| 입력 | 예상 출력 |
| --- | --- |
| `SET temp x` | `OK` |
| `TTL temp` | `(integer) -1` |
| `EXPIRE temp 5` | `(integer) 1` |
| `TTL temp` (즉시) | `(integer) 4` (실측, 입력 시점에 따라 0~5) |
| 5초 이상 기다린 후 `GET temp` | `(nil)` |
| `TTL temp` | `(integer) -2` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

EXPIRE가 완료된 직후 TTL을 입력한다. 남은 시간을 정수로 내림하여 표시하므로 5초 지정 직후 4가 나올 수 있다. 입력이 늦어 이미 만료되면 -2를 받는다. 실제 실행에서 5.5초 대기 후 만료를 확인했으며, 손 실습에서는 6초 정도 기다린다. TTL 만료는 LRU 제거 횟수에 포함되지 않는다.

### 5.2 SET 덮어쓰기 후 이전 TTL 무효화

같은 세션에서 진행한다. EXPIRE와 다음 SET은 3초 안에 실행할 수 있도록 두 명령을 미리 준비하고 연속 입력한다. 중간에 만료됐거나 시간을 놓쳤다면 새 세션에서 이 실습을 반복한다.

| 입력 | 예상 출력 |
| --- | --- |
| `SET temp old` | `OK` |
| `EXPIRE temp 3` | `(integer) 1` |
| `SET temp new` | `OK` |
| `TTL temp` | `(integer) -1` |
| 3초 이상 기다린 후 `GET temp` | `"new"` |
| `TTL temp` | `(integer) -1` |
| `EXPIRE temp 0` | `(integer) 1` |
| `EXISTS temp` | `(integer) 0` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

SET 덮어쓰기는 TTL을 초기화한다. 힙에 남은 옛 만료 후보가 원래 시각을 지나 꺼내져도 현재 Entry의 expire_at과 일치하지 않아 버려진다. EXPIRE 0은 즉시 만료이므로 키가 없어진다. 실제 대기는 3.5초였다.

### 5.3 삭제·재삽입과 TTL 재설정

이 절에서 연속 실행이 필요한 EXPIRE 직후의 DEL, EXPIRE 직후의 EXPIRE는 3초 이내에 입력한다.

| 입력 | 예상 출력 |
| --- | --- |
| `SET reuse a` | `OK` |
| `EXPIRE reuse 3` | `(integer) 1` |
| `DEL reuse` | `(integer) 1` |
| `SET reuse b` | `OK` |
| 3초 이상 기다린 후 `GET reuse` | `"b"` |
| `TTL reuse` | `(integer) -1` |
| `EXPIRE reuse 3` | `(integer) 1` |
| `EXPIRE reuse 30` | `(integer) 1` |
| 3.5초 정도 기다린 후 `GET reuse` | `"b"` |
| `TTL reuse` | `(integer) 26` (실측, 새 기한 내 0~30) |
| `DEL reuse` | `(integer) 1` |
| `INFO memory` | used_memory:0, maxmemory:0, evicted_keys:0 |

이전 힙 레코드는 현재 Entry의 만료 시각과 비교한다. 현재 키가 없거나 시각이 다르면 레코드만 폐기하므로 새 값과 새 TTL은 보호된다. 실제 실측은 각 기다림에서 3.5초를 사용했다. 새 TTL은 30초 이내에 확인한다.

## 6. 예외 처리와 반복 실습

새 세션에서 오류 입력을 하나씩 테스트한다. 오류 뒤에도 프롬프트가 다시 나타나는지 확인한다.

| 입력 | 예상 출력 |
| --- | --- |
| `GET` | `(error) ERR wrong number of arguments for 'GET' command` |
| `HELLO` | `(error) ERR unknown command 'HELLO'` |
| `CONFIG SET maxmemory abc` | `(error) ERR value is not an integer or out of range` |
| `SET broken "oops` | `(error) ERR unbalanced quotes in request` |
| `KEYS *` | `(error) ERR wrong number of arguments for 'KEYS' command` |
| `EXPIRE missing 5` | `(integer) 0` |
| `TTL missing` | `(integer) -2` |
| `set ok yes` | `OK` |
| `get ok` | `"yes"` |

명령 이름은 ASCII 대소문자를 구분하지 않는다. KEYS는 인자 없이 사용하며 정수 명령의 입력 범위 및 따옴표 처리 세부 규칙은 설계 선택 D-09, D-24~26을 따른다. 마지막 정상 입력이 성공하면 오류 이후에도 REPL이 계속 실행되는 것을 확인할 수 있다.

다시 실습하려면 `quit` 또는 `exit`를 입력하여 PowerShell로 돌아간 뒤 `python -m mini_redis`를 실행한다. 같은 입력을 처음부터 반복하면 초기 상태에서 결과를 비교할 수 있다. 자동 테스트 전체도 다시 실행할 수 있다.

```powershell
python -m unittest discover -s tests -v
```

Python 모듈을 찾을 수 없다는 메시지가 나온 경우에는 루트 디렉터리인지 확인한다. Python 실행 명령이 인식되지 않는 경우 실제 설치된 Python 버전과 실행 경로를 확인한다. 한글이 예상과 다르게 표시된다면 입력이 정확한지 확인하고 4절을 재실행한다. TTL이 예상과 다르면 대기 시간을 확인하고 빈 세션에서 반복한다.

내부 자료구조는 CLI 결과와 함께 실제 소스 및 단위 테스트로 확인한다. [동료평가 시연 가이드의 내부 자료구조 확인](peer-review.md#내부-자료구조-확인)에서 해시 충돌·확장, 노드 연결·이동, 힙 순서 조건의 테스트 실행 방법을 확인할 수 있다.

## 7. 학습자 기록

학습자가 교육장 Mac의 터미널에서 직접 실행하고 전달한 결과이다(2026-12-31 기록). 실행과 설명은 나누어 적는다.

| 확인 항목 | 직접 실행 | 학습자가 확인한 값 | 자기 설명 |
| --- | --- | --- | --- |
| 환경과 자동 테스트 직접 실행 | 완료 | `Ran 121 tests in 0.426s`, `OK` | 해당 없음 |
| 기본 명령 및 오류 처리 | 완료(일부 오류) | `SET`, `GET`, `EXISTS`, `DBSIZE`, `KEYS`, `DEL` 정상. `HELLO` → unknown command 오류 | 기록 없음 |
| LRU A/B와 OOM 설명 | 완료 | 실험 A: `user:1` 제거, 22B. 실험 B: `user:2` 제거, 24B. 두 실험 모두 `evicted_keys:1`. 한도 30B에 31B 엔트리 → OOM, 기존 `Charlie`와 22B 유지 | 기록 없음 |
| UTF-8 계산 설명 | 완료 | `이름` + `김철수` = 15B | 기록 없음 |
| 실제 TTL 만료 및 덮어쓰기·재설정 설명 | 완료 | 만료 뒤 `GET` `(nil)`, `TTL` -2. 재설정 뒤 `GET` `"hello"`, `TTL` 16. `SET` 덮어쓰기 뒤 `GET` `"new"`, `TTL` -1 | 기록 없음 |
| 동료평가 준비·실행 | 미진행 | – | – |

- **환경:** 에이전트가 같은 Mac에서 따로 확인했다. `python3`는 3.9.6이고, 테스트 실행이 남긴 캐시도 3.9용이다. 저장소는 `e7492be`이며 `mini_redis/`와 `tests/`에 변경이 없다. 실행 당시의 버전 출력을 학습자가 전달한 것은 아니다.
- **이 가이드와 다른 점:** OOM은 §3.3의 한도 13B가 아니라 한도 30B와 31B 엔트리로 확인했다. TTL 재설정도 §5.3과 다른 값으로 실습했다.
- **전달받지 않은 것:** 한도 축소에 따른 제거(§3.3), 이모지(§4), 삭제 후 재삽입(§5.3), `HELLO` 이외의 오류(§6)는 결과를 받지 않아 완료로 적지 않는다.
- 자기 설명은 [학습 가이드 §8](learning-guide.md#8-자기-설명-확인)의 질문에 학습자가 답한 뒤에 적는다.

직접 실습 후 확인한 값과 이해한 내용을 기록한다. 구현·에이전트 실측 결과와 학습자가 이해한 내용은 각각 별도로 확인한다. 준비가 되면 [동료평가 시연 가이드](peer-review.md)의 순서로 실행 결과를 설명한다.

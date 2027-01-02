# B5-1 동료평가 시연 안내서

명령 하나로 Mini Redis의 동작과 내부 구조를 차례로 보여 주고 설명하기 위한 안내서이다. 명령을 직접 입력하는 시연, 예상 질문과 답변, AI 평가 17개 항목의 근거는 [상세 시연 가이드](peer-review.md)에 있다.

## A. 미션 소개

자주 쓰는 데이터를 매번 느린 저장 장치에서 찾으면 오래 걸린다. Mini Redis는 데이터를 메모리에 두고 **키**로 바로 찾아오는 작은 저장소이다. 메모리는 한정되어 있으므로 두 가지를 더 관리한다.

- **메모리 한도** — 가득 차면 가장 오래 사용하지 않은 데이터부터 제거한다(LRU).
- **만료 시간** — 정해 둔 시간이 지난 데이터를 없앤다(TTL).

이 미션의 핵심은 여기에 필요한 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현하고 하나로 연결하는 것이다.

## B. 시연 환경과 프로그램의 역할

```mermaid
flowchart LR
    Demo["자동 시연 프로그램<br/>scripts/demo.py"] -->|명령 전달| CLI
    subgraph Product["Mini Redis (제품)"]
        CLI["cli.py<br/>입력 반복"] --> Parser["parser.py<br/>단어 나누기"] --> Commands["commands.py<br/>검사·실행"] --> Store["store.py<br/>저장소"]
        Store --> Map["해시맵<br/>키로 값 찾기"]
        Store --> List["이중 연결 리스트<br/>사용 순서"]
        Store --> Heap["최소 힙<br/>가장 이른 만료"]
        Commands --> Resp["resp.py<br/>응답 형식"]
    end
    Demo -.->|읽기만 함| Store
```

Python 3.8 이상과 표준 라이브러리만 필요하다. 별도 Redis 서버나 패키지는 설치하지 않는다. 시연 프로그램에는 저장소 기능이 없으며, 결과는 모두 제품이 만든다.

| 화면 표시 | 뜻 |
| --- | --- |
| `[실제 REPL · python -m mini_redis 새 프로세스]` | 제품을 새로 실행하여 명령을 입력한 결과 |
| `[실제 REPL · 이 화면의 저장소]` | 제품의 `repl()`에 명령을 한 줄씩 넣은 결과. 같은 저장소의 내부를 이어서 관찰한다 |
| `[내부 관찰 · 읽기 전용]` | 버킷, LRU 순서, 힙을 읽은 그림. GET을 쓰지 않으므로 순서가 바뀌지 않는다 |
| `[학습 실험]` | 제품의 자료구조 하나만 따로 실행한 결과 |
| `[저장된 기록]` | 2026-12-25에 측정한 결과. 지금 측정하지 않는다 |

## C. 시연 진행

저장소 루트에서 실행한다.

```powershell
python scripts/demo.py
```

Mac에서 `python` 명령이 없으면 `python3 scripts/demo.py`를 사용한다.

시연은 한 화면씩 진행한다. 화면 위에는 `화면 3 / 11`처럼 현재 위치와 소제목이, 아래에는 쓸 수 있는 키가 나온다. 키를 누른 뒤 Enter를 누른다. 한글 입력 상태에서 같은 자판을 눌러도 된다.

| 입력 | 동작 |
| --- | --- |
| Enter | 다음 화면. 안내가 `[Enter] 명령 실행`이면 화면에 적힌 명령을 실행한다. 마지막 화면에서는 메뉴로 돌아간다 |
| `B` (`ㅠ`) | 이전 화면. 첫 화면에서는 그대로 머문다 |
| `M` (`ㅡ`) 또는 Ctrl-C | 시연을 그만두고 메뉴로 이동 |
| `Q` (`ㅂ`), 메뉴의 `6` 또는 메뉴에서 Ctrl-C | 종료 |

**이전 화면은 기록이다.** 명령은 가장 최근 화면에서 Enter를 누를 때 한 번만 실행된다. 이전 화면으로 돌아가면 그때 나온 결과를 그대로 다시 보여 주며, 안내에 `(지난 화면)`이 표시된다. 명령을 다시 실행하지 않으므로 LRU 순서, 만료 시간, `evicted_keys`가 바뀌지 않는다. 질문을 받으면 해당 화면으로 돌아가 설명한 뒤 Enter로 다시 앞으로 온다. 메뉴로 나가면 그 메뉴의 기록은 지워지고, 다시 고르면 새 저장소에서 처음부터 시작한다.

화면은 80칸 × 24줄 창에 맞추었다. 창이 더 작으면 긴 화면의 윗부분은 위로 스크롤하여 본다. 창 크기는 메뉴를 고르기 전에 정한다. 이미 지나온 화면은 처음 나온 폭으로 다시 표시된다.

각 메뉴는 목적 → 실행할 명령 → 실행 결과 → 상태 변화 → 핵심 결과 → 스토리 장면 순서이다. 메뉴를 고를 때마다 새 저장소에서 시작하므로 순서를 바꾸거나 반복해도 된다.

### 메뉴별 관찰 지점

| 메뉴 | 화면에서 볼 것 | 말할 것 | 스토리 장면 | 상세 가이드 |
| --- | --- | --- | --- | --- |
| 1. 기본 동작·오류 | `DBSIZE`의 변화, 오류 4종 뒤의 정상 응답, 재실행 뒤 `(nil)` | 키로 값을 저장하고 찾는다. 잘못된 입력을 알리고 계속 동작한다. 데이터는 메모리에만 있다. | S01, S02, S12 · 배경 I0, I1 | [§2](peer-review.md#2-시연-1--기본-저장조회삭제와-cli) |
| 2. 해시맵 | 저장과 조회의 같은 해시값, 버킷 1의 `user:3 <-> 이름`, 버킷 8 → 16개 | 위치를 계산하므로 전체를 뒤지지 않는다. 충돌한 키는 체인에 함께 둔다. 적재율이 0.75를 넘으면 늘리고 위치를 다시 계산한다. | S03, S04, S05 · 더 알아보기 SQ2 | [§9.1](peer-review.md#91-이미-통과한-14개-항목) 7~9번 |
| 3. 메모리·LRU | GET 유무에 따라 제거된 키와 22B / 24B, 한도 축소, OOM | 조회한 키는 맨 앞으로 옮겨진다. 넘치면 맨 뒤부터 제거한다. 하나가 한도보다 크면 거부하고 기존 값을 지킨다. | N3, S06, S07, S08 · 더 알아보기 SQ3 | [§3](peer-review.md#3-시연-2--메모리-제한과-lru) |
| 4. TTL·최소 힙 | 힙의 루트, `오래된 레코드`, 명령 전후의 해시맵, `evicted_keys` 0과 1 | 가장 이른 기한이 루트에 있다. 기한이 지나도 다음 명령 때 정리한다. 만료와 LRU 제거는 이유가 다르다. | S09, S10, S11 · 더 알아보기 SQ4 | [§5](peer-review.md#5-시연-4--ttl과-lazy-deletion) |
| 5. 심화 | 많이 쓴 `a`의 제거, 10만 개 기록, 힙 레코드 3개와 8B | 구현한 것은 LRU와 공식 계산식이다. LFU, 샤딩, 다른 메모리 모델은 바꾼다면 어떻게 될지 설명한다. | 직접 다루는 장면 없음. 출발점은 S07, S08, S14 · 더 알아보기 SQ1, SQ3 | [§9.2~9.4](peer-review.md#92-15-lru를-lfu로-바꾼다면) |

메뉴 4는 **실제 시간**(약 3초 대기)과 **가상 시계**(대기 없음) 중에서 고른다. 동료평가에서는 실제 시간을 권한다. 설명하는 동안 기한이 먼저 지나도 다음 명령을 실행하기 전까지 내부 상태는 그대로이므로 이어서 관찰할 수 있다.

키의 버킷 번호와 LRU 결과는 매번 같다. TTL의 남은 시간은 실행할 때마다 조금 다르다.

### 시작 전 점검

입력 없이 모든 메뉴를 가상 시계로 실행한다. 마지막에 `5개 중 5개 메뉴 완료`가 나오면 준비된 것이다.

```powershell
python scripts/demo.py --auto
```

시연할 수 없는 상황에서는 [저장된 자동 점검 화면](evidence/m2.4/demo-auto-windows.txt)을 보여 줄 수 있다. 화면을 나누기 전(M2.4)의 기록이므로 화면 번호는 없지만 명령과 결과는 같다. 이 화면의 TTL은 가상 시계 결과이다.

## D. 미션 스토리 장면 대응표

장면 번호와 제목은 기술용어사전의 [B5-1 미션 스토리](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story)를 따른다. 본편 18장면과 사이드 퀘스트 4종이다. 스토리에서 장면이 바뀌면 이 표와 `scripts/demo.py`의 `SCENES`를 함께 고친다.

> 이 표는 2027-01-02의 개선안을 따른다. 개선안이 게시되기 전의 공개 화면은 19장면이며 `I0`이 아직 없다. `S01`~`S14`의 번호와 제목은 두 구성이 같다.

| 장면 | 제목 | 메뉴 |
| --- | --- | --- |
| [I0](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=I0) | Redis의 탄생과 자료구조의 선택 | 1 (배경) |
| [I1](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=I1) | Redis와 캐시 | 1 (배경) |
| [S01](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S01) | 키와 값의 저장 | 1 |
| [S02](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S02) | 입력 한 줄의 처리 과정 | 1 |
| [S03](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S03) | 키와 버킷 번호 | 2 |
| [S04](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S04) | 두 가지 충돌과 체이닝 | 2 |
| [S05](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S05) | 버킷 배열의 확장 조건 | 2 |
| [N1](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=N1) | 삭제 뒤의 버킷 배열 | 직접 실행하지 않음. 메뉴 2의 확장과 비교해 설명 |
| [N3](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=N3) | 사용 순서와 이중 연결 리스트 | 3 |
| [S06](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S06) | 조회와 사용 순서 | 3 |
| [S07](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S07) | 저장 용량과 메모리 한도 | 3, 5 |
| [S08](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S08) | 한도 초과와 LRU 제거 | 3, 5 |
| [S09](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S09) | 값의 유효 기간 | 4 |
| [S10](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S10) | 최소 힙의 트리와 배열 | 4 |
| [S11](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S11) | 오래된 알림과 실제 만료 | 4 |
| [S12](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S12) | 삭제 전후의 상태 확인 | 1 |
| [S13](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S13) | 실행 기록과 나의 실습 | 시연 전 [직접 실습](hands-on-guide.md) |
| [S14](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=S14) | 세 자료구조의 협력 | 5, 전체 마무리 |

사이드 퀘스트는 시연하지 않는다. 시연 중에 더 깊은 질문이 나오면 아래 화면을 열어 그림으로 설명한다.

| 사이드 퀘스트 | 제목 | 함께 볼 메뉴 | 이런 질문에 |
| --- | --- | --- | --- |
| [SQ1](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=SQ1) | 시간 복잡도와 알고리즘 비용 | 5 | O(1)과 O(log n)은 무엇이 다른가? 확장이 일어나도 왜 O(1)이라고 하는가? |
| [SQ2](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=SQ2) | 해시 함수와 해시맵 | 2 | 해시값은 어떻게 만드는가? 충돌은 왜 생기는가? 비밀번호의 해시와 같은가? |
| [SQ3](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=SQ3) | 배열과 연결 리스트 | 3, 5 | 왜 배열이 아니라 이중 연결 리스트인가? 메모리는 얼마나 더 쓰는가? |
| [SQ4](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story?screen=SQ4) | 트리와 최소 힙 | 4 | 전부 정렬하지 않고 가장 이른 만료를 어떻게 아는가? |

스토리의 예시 값은 시연과 일부 다르다. 스토리 S04의 충돌 예시는 `user:9`, S09~S11의 만료 예시는 `user:2`와 `user:3`이다. 원리는 같다.

## E. 질문과 기록

- [예상 질문과 답변](peer-review.md#6-예상-질문과-답변) · [심화 질문과 AI 평가 17개 항목](peer-review.md#9-심화-질문과-ai-평가-항목-연결)
- [동료평가 기록란](peer-review.md#8-동료평가-기록) — 실제로 평가를 진행한 뒤 학습자가 작성한다. 현재 미진행이다.

시연 프로그램은 2026-12-29에 Windows 11, Python 3.14.6에서 에이전트가 검증했다. **Mac과 Python 3.8에서의 실제 실행은 아직 확인하지 않았다.** 교육장 Mac에서는 시연 전에 위의 점검 명령을 먼저 실행한다.

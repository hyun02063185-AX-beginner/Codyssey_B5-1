# Codyssey B5-1 — Mini Redis

> 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 (AI/SW 기초 · 자료구조와 알고리즘)

Mini Redis는 문자열 데이터를 메모리에 저장하고 키로 찾아오는 CLI(명령줄 인터페이스) 프로그램이다. Redis의 핵심 동작을 학습할 수 있도록 해시맵, 이중 연결 리스트, 최소 힙을 Python으로 직접 구현하고 하나의 저장소로 결합하였다.

## 구현 결과

| 구성 | 구현 기능 |
| --- | --- |
| 문자열 저장소 | SET, GET, DEL, EXISTS, DBSIZE, KEYS |
| 메모리 관리 | CONFIG SET maxmemory, INFO memory, UTF-8 바이트 단위 사용량 계산, LRU 자동 제거, 단일 엔트리 OOM 거부 |
| 만료 관리 | EXPIRE, TTL, 최소 힙을 이용한 만료 정리와 지연 삭제 |
| 사용자 인터페이스 | 명령 입력·실행·응답을 반복하는 REPL, 따옴표 입력, Redis 스타일 출력·오류 처리 |

프로그램은 Python 표준 라이브러리로 실행하며, 자료구조별 독립 모듈과 핵심 코드의 docstring을 갖춘다. 실습 대상은 단일 프로세스에서 동작하는 문자열 저장소이다. 네트워크 통신, 영속성, 복합 자료형, 동시성, 보너스 과제는 이번 구현 범위에서 제외되어 있다.

## 실행 방법

Python 3.8 이상을 요구한다. Windows에서 Python 3.14.6으로 실제 검증하였다. 별도 Redis 서버·외부 Python 패키지·WSL·Docker 설치가 필요 없다.

저장소의 루트 디렉터리(`mini_redis/` 및 `tests/`가 있는 위치)에서 PowerShell을 열고 다음을 실행한다.

```powershell
python --version
python -m mini_redis
```

`mini-redis>` 뒤에 명령어를 입력한다. 예를 들어 다음은 기본 저장과 조회 결과이다.

```text
mini-redis> SET item "hello world"
OK
mini-redis> GET item
"hello world"
mini-redis> quit
```

`quit` 또는 `exit`로 종료하면 메모리에 저장된 데이터가 사라진다. 다시 실행하면 빈 저장소에서 시작한다.

자동 테스트 실행 명령은 다음과 같다.

```powershell
python -m unittest discover -s tests -v
```

## 학습 순서

| 순서 | 문서 | 학습할 내용 |
| --- | --- | --- |
| 1 | [학습 가이드](docs/learning-guide.md) | 실제 명령이 세 자료구조를 연결하여 실행되는 원리와 관련 코드 이해 |
| 2 | [직접 실습 가이드](docs/hands-on-guide.md) | CLI 명령을 직접 입력하고 예상 결과와 비교, 메모리·LRU·TTL 검증 |
| 3 | [동료평가 시연 가이드](docs/peer-review.md) | 실행 결과와 핵심 코드로 구현 원리를 설명, 질문에 답변 |

각 단계는 앞 단계에서 이해한 개념을 실제 동작으로 확인하고 자신의 말로 설명하는 과정이다.

## 검증 및 진행 상태

| 항목 | 상태 |
| --- | --- |
| M1.3 필수 기능 | 구현 완료. F-01~F-39 PASS, F-40 참고 예시 재현 PASS |
| Windows 재검증 | 2026-12-25, Python 3.14.6에서 자동 테스트 121/121 PASS. 기존 2026-12-22 실제 CLI 12개 시나리오와 문서 대조 완료 |
| START_GATE | PASS ([착수 근거](docs/mission/START.md)) |
| FEATURE_GATE | PARTIAL — Python 3.8 인터프리터 실제 실행 미검증(3.8 문법 검사 PASS) |
| Owner 직접 실습·학습·동료평가·제출 | 미진행 |
| AI 사전평가 준비 | [요구사항·학습 목표 점검 결과](docs/mission/pre-assessment.md), Owner 검토 대기. 평가 대상 브랜치·공식 평가 문항 미확인 |

## 설계 및 실행 근거

| 문서 | 내용 |
| --- | --- |
| [AI 사전평가 근거 색인](docs/mission/pre-assessment.md) | 공식 학습 목표 4개 및 필수 기능·제약별 소스, 테스트, 실행 증거, 학습·시연 위치 |
| [요구사항 대응표](docs/design/requirements.md) | 공식 요구사항(F), 제약(C), 보너스(B), 구현 설계 선택(D) |
| [아키텍처](docs/design/architecture.md) | 모듈 구성과 세 자료구조의 책임·상태 동기화 |
| [테스트 계획](docs/design/test-plan.md) | 요구사항별 테스트와 기존 실행 결과 |
| [실행 증거](docs/mission/evidence.md) | 자동 테스트 및 CLI 실측 기록 |
| [RESUME](docs/mission/RESUME.md) | 현재 작업 상태, 기준 커밋, 미검증 사항, 다음 작업 |
| [AGENTS.md](AGENTS.md) | 에이전트 작업 규칙 |

운영 결정과 미션 상태의 정본은 Notion 미션 카드·운영 표준 v1.4이며, 소스와 테스트·실행 증거의 정본은 이 Git 저장소이다. 공식 원문은 Owner가 제공해 비공개 Notion에 보관한 자료를 근거로 하며, 공개 저장소에서는 요구사항 대응표와 학습에 필요한 내용을 요약한다.

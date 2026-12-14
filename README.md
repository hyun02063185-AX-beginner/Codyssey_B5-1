# Codyssey B5-1 — Mini Redis

> 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 (AI/SW 기초 · 자료구조와 알고리즘)

해시맵(체이닝), 이중 연결 리스트, 최소 힙을 **직접 구현**하고, 이를 조합해
LRU 제거·TTL 만료·메모리 제한을 갖춘 **CLI 기반 Mini Redis**를 만드는 미션 저장소다.

## 현재 단계

| 항목 | 상태 |
| --- | --- |
| 단계 | **M1.3 CLI 통합 완료** — 필수 명령 10개·REPL 동작, Owner 검토 대기 |
| START_GATE | PASS (근거·미확인 사항은 [START](docs/mission/START.md)) |
| FEATURE_GATE | PARTIAL — 필수 기능 F-01~F-40 PASS, Python 3.8 실제 실행만 미검증 ([상태표](docs/design/requirements.md#5-진행-상태)) |
| 다음 단계 | Owner 검토·실습 → Python 3.8 확인 → FEATURE_GATE 판정 |

## 실행 환경

- Python **3.8 이상** (표준 라이브러리만 사용, 외부 패키지 없음)
- Redis 서버·WSL·Docker 불필요
- 실행: `python -m mini_redis` → `mini-redis>` 프롬프트, `exit`/`quit`/EOF로 종료
- 테스트: `python -m unittest discover -s tests -v` (Python 3.14.6에서 121 PASS, 3.8 실행은 미검증)

```text
mini-redis> CONFIG SET maxmemory 30
OK
mini-redis> SET user:1 "Alice"
OK
mini-redis> INFO memory
used_memory:11
maxmemory:30
evicted_keys:0
```

## 문서

| 문서 | 내용 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | 에이전트 진입 규칙 |
| [docs/mission/START.md](docs/mission/START.md) | 미션 정본 링크·완료 조건·제약·START_GATE |
| [docs/mission/RESUME.md](docs/mission/RESUME.md) | 최근 상태·검증·다음 작업 (환경 독립 재개) |
| [docs/mission/evidence.md](docs/mission/evidence.md) | 실행 증거 색인 |
| [docs/design/requirements.md](docs/design/requirements.md) | 공식 요구사항 대응표 (공식 / 보너스 / 설계 선택 구분) |
| [docs/design/architecture.md](docs/design/architecture.md) | 모듈 구성·자료구조 책임·상태 동기화 설계 |
| [docs/design/test-plan.md](docs/design/test-plan.md) | 필수 요구 대응 테스트 계획 |

## 정본 경계

- **Notion** — 운영 결정·미션 상태의 정본 (미션 카드, 운영 표준 v1.4)
- **GitHub (이 저장소)** — 소스·테스트·실행 증거의 정본
- 공식 미션 원문 전문은 Owner 비공개 Notion 페이지에만 보관한다. 이 저장소에는 요구사항 대응표(요약)만 둔다.

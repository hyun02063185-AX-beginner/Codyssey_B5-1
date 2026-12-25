# B5-1 실행 시작 정보

- 미션: **B5-1 — 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기** (AI/SW 기초 · 자료구조와 알고리즘 · 필수 · 80시간)
- Notion 미션 카드 (운영 결정·상태 정본): https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0
- 운영 표준: https://app.notion.com/p/42962d4e03808166a75fd2f5383b0d9e — **v1.4 (2026-12-12)**
- Git 실행 계약: [mission-start-gate.md](https://github.com/hyun02063185-AX-beginner/codyssey-mission-tech-glossary/blob/main/docs/mission-guides/mission-start-gate.md)
- 공식 원문: Owner 제공 전문을 **Notion 비공개 페이지**에 보관 (2026-12-14 Owner 제공, 공식 플랫폼 직접 대조 없음). 공개 저장소에는 복제하지 않는다. 대응표: [requirements.md](../design/requirements.md)

## 완료 조건

- **필수:** CLI 기반 Mini Redis 1개 — String 명령 6개(SET/GET/DEL/EXISTS/DBSIZE/KEYS), 메모리 명령 2개(CONFIG SET maxmemory / INFO memory), TTL 명령 2개(EXPIRE/TTL), `mini-redis>` REPL. 이중 연결 리스트·체이닝 해시맵·최소 힙 직접 구현(자료구조별 독립 모듈, docstring). 세부 F-01~F-40, C-01~C-06.
- **보너스(별도, 필수 아님):** 동적 배열, 스택/큐/덱 문서, 이진 트리 순회, BST, Pub/Sub (B-1~B-5).
- **검증:** [test-plan.md](../design/test-plan.md)의 자동 테스트 + 수동 실측(M-01~M-04) → [evidence.md](evidence.md).
- 기능 완료 ≠ 학습 완료 ≠ 제출·평가 완료. 각각 따로 기록한다.

## 개발 환경 · 복구

- Python 3.8 이상, 표준 라이브러리만 (외부 패키지·Redis 서버·WSL·Docker 불필요)
- 재개: `git clone https://github.com/hyun02063185-AX-beginner/Codyssey_B5-1.git` → `python --version` 확인 → (M1 이후) `python -m unittest discover -s tests -v`
- 작업 환경: 집 Windows에서 착수, 교육장 Mac과 Git으로 교차 재개. 로컬 미push 커밋은 Mac 초기화 시 사라지므로 Owner push 후 이동한다.

## 보호 · 제약

- 공식 원문 전문·개인 정보·비밀값 커밋 금지
- `dict`/`set`/`collections` 금지 등 미션 제약은 [AGENTS.md](../../AGENTS.md) 요약 및 requirements C-xx·D-01
- 에이전트는 로컬 커밋까지, push·병합은 Owner. Full Access·모델 자동 변경 금지

## 현재 단계 · Owner 결정

- 착수 당시 단계: **M0 시작·사전 확인 완료** (2026-12-14). 현재 단계와 승인 SHA는 [RESUME.md](RESUME.md)에서 확인한다.
- Owner 결정(Notion 카드): 지정 저장소에서 소스·실행 증빙 관리, 기존 운영 표준 적용, Main Story는 Mini Redis 동작·구현 흐름 중심, 자료구조·복잡도·해싱·캐시 교체 정책은 Side Quest 후보 — 학습 콘텐츠는 실제 구현과 Owner 직접 학습 이후 별도 단계
- 이어서 읽을 문서: [RESUME.md](RESUME.md)

## START_GATE: **PASS** (2026-12-14)

| 조건 | 상태 | 근거 |
| --- | --- | --- |
| 미션 ID | 확인 | B5-1 (Notion 카드·원문) |
| 공식 원문/확인 가능한 요구 | 확인 | Owner 제공 전문(Notion 비공개), 텍스트 확인. 공식 플랫폼 직접 대조는 **미실시** — 착수에 충분한 출처로 판단(시작 게이트 §6) |
| Notion 미션 페이지 | 확인 | 미션 카드 재사용 |
| GitHub 저장소 | 확인 | 지정 저장소가 비어 있음을 확인 후 clone, 초기 문서 커밋 |
| 현행 정책 | 확인 | Notion 운영 표준 v1.4, Git 시작 게이트(glossary main) |
| Owner 목표 | 확인 | Notion 카드 Owner 결정 |

**착수 당시 미확인 · 조건 (최신 상태는 RESUME 참조)**

1. Python 3.8 실제 인터프리터 실행 미검증 (현재 PC는 3.14.6만 설치) — RESUME 결정 사항 Q2.
2. 설계 선택 D-01~D-17은 Owner 검토 전이다. 특히 D-01(허용 범위 해석)·D-08(evicted_keys 대상)·D-11(한도 축소 시 즉시 제거)은 M1 착수 전에 확인을 권장한다.
3. 교육장 Mac 환경은 미확인 (M-04).
4. M1 구현 범위는 Owner가 이 커밋을 push·검토한 뒤 확정한다.

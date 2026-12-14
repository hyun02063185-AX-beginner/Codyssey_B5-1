# Agent Entry — Codyssey B5-1 (Mini Redis)

1. 먼저 [Notion 운영 표준 v1.4](https://app.notion.com/p/42962d4e03808166a75fd2f5383b0d9e) → [Notion 미션 카드](https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0) → [docs/mission/START.md](docs/mission/START.md) → [docs/mission/RESUME.md](docs/mission/RESUME.md) 순서로 읽는다.
2. `git fetch` 후 branch·HEAD·working tree와 마지막 Owner 승인 커밋을 확인한다. RESUME·Notion·Git 실측이 다르면 **STOP / 확인 필요**로 보고한다.
3. 공식 원문에 없는 요구를 공식 요구처럼 만들지 않는다. 원문에 없는 세부 규칙은 [requirements.md](docs/design/requirements.md)의 **설계 선택(D-xx)** 으로 기록하고 테스트로 고정한다.
4. 공식 원문 전문을 이 공개 저장소에 복제하지 않는다. 비밀값·개인 계정 정보를 커밋하지 않는다.
5. 작업 전 영향 범위를 정한다. 완료 시 실제 검증 명령·결과·commit SHA·미검증·다음 작업을 RESUME에 남긴다.
6. 구현 / 검증 / 학습 / 스토리 / 공개 단계를 구분한다. 미션 스토리·웹 콘텐츠는 실제 구현과 Owner 학습 이후 별도 단계(S0~)에서 기술용어사전 저장소에서 진행한다.

## 미션 고유 제약 (요약)

- 핵심 자료구조(해시맵·이중 연결 리스트·최소 힙)는 직접 구현한다. `dict`, `set`, `collections`(및 이를 내부에서 쓰는 `shlex` 등 편의 모듈로의 우회) 사용 금지. 고정 길이 `list`를 배열처럼 쓰는 것은 허용 범위로 본다(D-01).
- 자료구조별 독립 모듈, 핵심 클래스·함수 docstring.
- Python 3.8 호환 문법만 사용한다 (`list[int]` 같은 내장 제네릭, `X | Y` 타입, `match`, `str.removeprefix` 금지).
- 네트워크·파일 영속성·복합 자료형·동시성은 범위 밖.

## 권한 경계

- 에이전트는 **로컬 커밋까지만** 한다. Push·병합은 Owner가 수행한다. 보고에 정확한 `git push origin <branch>` 명령을 포함한다.
- Full Access·모델 자동 변경 금지. Herdr Worker 실행 절차는 [시작 게이트 §7-A](https://github.com/hyun02063185-AX-beginner/codyssey-mission-tech-glossary/blob/main/docs/mission-guides/mission-start-gate.md)를 따른다.
- 별도 Redis·WSL·Docker 설치, 관리자 권한·시스템 설정 변경 금지.

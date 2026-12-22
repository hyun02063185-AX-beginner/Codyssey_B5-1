# RESUME — B5-1 Mini Redis / M2 학습·동료평가 자료 준비

- Updated: 2026-12-22 (KST)
- Repo / Branch: `hyun02063185-AX-beginner/Codyssey_B5-1` / `docs/b51-learning-materials`
- 승인 구현 기준 / 실측 SHA: `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c` (M1.3, `feat/m1-core`, Owner push 및 GPT 검토 완료)
- 학습자료·실행 증거 커밋: `06ff9d4a24f8e9ad541fb9e2ec8db1585f94a185` (로컬). 이 재개 기록을 포함하는 최종 HEAD는 `git log -1 --format=%H`로 확인한다.
- Notion 미션 카드 / 운영 표준: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 / v1.4 https://app.notion.com/p/42962d4e03808166a75fd2f5383b0d9e
- Phase / Gate: **M1.3 필수 구현 완료, M2 학습·실습·동료평가 자료 준비 및 에이전트 검증 완료 — Owner 검토 대기**. START_GATE = PASS. FEATURE_GATE = PARTIAL (F-01~F-39 PASS, F-40 참고 예시 PASS, C-01 Python 3.8 실제 실행 미검증). Owner 직접 학습·실습·동료평가·제출 미진행. STORY_GATE PARTIAL, CONTENT/VISUAL_DESIGN_GATE 미승인, VISUAL_QA_GATE 미진행(기존 Notion 상태).
- Environment: Windows 11 (커널 버전 10.0.26300) · PowerShell 7.7.1 · Python 3.14.6 · Git 2.54.0.windows.1. `py -0p`에는 Python 3.14 계열만 표시됨. 기존 세션 모델·권한 설정 유지.

## 1. 시작 기준 및 작업 범위

- Notion 운영 표준, 미션 카드, [START.md](START.md), 기존 RESUME 순으로 확인했다. Owner 제공 공식 미션 원문은 Notion 비공개 보관본을 대조했으며 공식 플랫폼 직접 대조는 미실시이다.
- `git fetch origin` 후 `git status --short --branch`와 `git rev-parse origin/feat/m1-core`로 승인 구현 SHA 및 깨끗한 작업 트리를 확인했다. 기존 RESUME·Notion은 구현 브랜치 `feat/m1-core`, 현재 브랜치는 `docs/b51-learning-materials`여서 STOP/확인 필요로 보고했다. 이후 `git reflog show -2 --date=iso docs/b51-learning-materials` 및 `git diff --stat feat/m1-core..HEAD`로 2026-12-22에 승인 SHA에서 새로 만든 문서 브랜치이며 구현 내용의 차이가 없음을 확인했다. 현재 브랜치에서 작업을 이어갔다. 기존 clone의 fetch refspec은 feat/m1-core만 포함한다.
- 변경 대상은 아래 7개 파일이다. 원문 전문을 복제하지 않았고 공식 F/C, 구현 D, 참고 시나리오 F-40 및 보너스 범위를 구분하였다.
  - [README.md](../../README.md)
  - [학습 가이드](../learning-guide.md)
  - [직접 실습 가이드](../hands-on-guide.md)
  - [동료평가 시연 가이드](../peer-review.md)
  - [실행 증거 색인](evidence.md)
  - [Windows 학습·시연 실행 기록](../evidence/m2-windows-learning-cli.txt)
  - 이 RESUME.md
- 보호 대상은 `mini_redis/`, `tests/`, `docs/design/`, `AGENTS.md`, `docs/mission/START.md` 및 별도 `../story-work` 저장소이다. 제품·테스트·설계 파일은 검증 기준 SHA와 동일하다. 스토리 저장소는 시작과 검증 후 브랜치 master, HEAD `62ee59de74aba4097c734e3edb67f3296e88fb42`, 깨끗한 트리로 확인하였다.

## 2. 요구사항 대조 및 QA

| 항목 | 검증 방법 | 결과 |
| --- | --- | --- |
| F-01~10 자료구조 | 학습 가이드 2·3·5절과 `hashmap.py`, `dlinkedlist.py`, `minheap.py` 및 T-HM/T-DL/T-HP 대응 대조 | 설명 일치 |
| F-11~21 기본 명령 | 학습 가이드 1·6절, 실습 2절, 시연 2절 및 Store/CLI 응답 | 일치 |
| F-22~28 메모리/ OOM/LRU | 학습 가이드 4절, 실습 3·4절, 시연 3·4절. UTF-8 산식, GET 유무, OOM 및 D-11 구분 | 일치 |
| F-29~32 TTL | 학습 가이드 5절, 실습 5절, 시연 5절. 실제 시간 경과·덮어쓰기·재삽입·재설정·즉시 만료 | 일치 |
| F-33~39 CLI/오류, F-40 참고 예시 | 실습 2·6절, 시연 2·7절. Redis 스타일 응답과 재실행 초기화·오류 후 입력, 참고 시나리오 자동 테스트 | 일치 |
| C-01~06 및 D | [요구사항 대응표](../design/requirements.md) 및 [테스트 계획](../design/test-plan.md) 대조. Python 3.8 실제 실행 미검증을 명시 | 3.8 실실행 외 설명·제약 일치 |
| 기존 자동 테스트 | `python -m unittest discover -s tests -v` (Windows Python 3.14.6) | **121/121 PASS ×2** (0.448초, 0.372초), 종료 코드 0 |
| 문서의 실제 CLI 명령 | `python -m mini_redis` 자식 프로세스 UTF-8 입출력. 실습 6개 및 평가 시연 6개 세션, 162개 명령 응답 비교 및 종료 코드 확인 | **12/12 PASS**, [실행 로그](../evidence/m2-windows-learning-cli.txt) |
| 해시 인덱스 예시 | `HashMap()._bucket_index` 실측 (초기 용량 8) | user:1=3, user:2=6, user:3=1, 이름=1 |
| 문서 링크 및 공백 | 상대 파일 링크 존재·코드 펜스 균형 확인, `git diff --cached --check` | PASS |

실제 CLI 실측의 핵심 결과

- 메모리 30바이트, A의 사용량 22·evicted 1(user:1 제거), B의 사용량 24·evicted 1(user:2 제거). 13바이트 축소 시 13·evicted 2, 14바이트 단일 엔트리 덮어쓰기 OOM에서 기존 값 유지. 무제한 설정 후 14바이트 저장 성공.
- 이름/김철수 15바이트, emoji/😀 추가 24바이트, 삭제 후 9·0바이트, evicted 0.
- EXPIRE 5초 직후 TTL 4 관찰, 실제 5.5초 후 GET nil·TTL -2. 기존 TTL을 지운 SET과 삭제·재삽입 뒤 실제 3.5초 후 새 값 유지. TTL 30초로 재설정한 키는 이전 기한 경과 후 살아 있으며 TTL 26을 관찰했다.
- 잘못된 명령·인자 개수·정수·따옴표·KEYS 패턴 오류 이후 정상 명령 성공. exit/quit 후 빈 저장소의 DBSIZE 0, KEYS empty array, 메모리 세 카운터 모두 0 확인. KEYS 순서와 TTL 남은 정수 초는 입력 시점에 따라 달라질 수 있으므로 문서에 조건을 표시했다.

이번 실측은 에이전트가 실제 프로그램을 UTF-8 파이프로 구동한 검증이다. 사람이 직접 키보드로 실습하거나 동료평가한 기록은 아직 없다. 기존 2026-12-14 Windows 대화형 콘솔 증거는 [m1.3-windows-console.txt](../evidence/m1.3-windows-console.txt)에 보존한다.

## 3. 미검증·다음 작업

| 항목 | 상태 / 다음 작업 |
| --- | --- |
| Python 3.8 (C-01, M-03, Q2) | 문법 검사 PASS, 실제 인터프리터 실행 미검증. Owner가 검증 환경과 방법 결정 |
| 교육장 Mac(M-04) | 재개·실행 미검증 |
| Owner 직접 학습(M2) | [학습 가이드](../learning-guide.md) → [직접 실습](../hands-on-guide.md) → [동료평가 시연](../peer-review.md) 순으로 진행, 실습 결과 및 자기 설명 기록 |
| 동료평가·제출 | 미진행 |
| 보너스(B-1~B-5, Q3) | Owner의 별도 결정 대기 |
| Story/Map | 별도 단계, Owner 학습 이후 기존 참고 초안 재검토 및 정식 STORY_GATE |

기존 비필수 백로그 BL-1(힙 stale 압축), BL-2(불변식 assert), BL-3(무작위 참조 모델 테스트), BL-5(CLI private helper import), BL-6(제약 테스트 확장)은 유지한다. BL-4 큰 TTL 정수는 M1.3 D-24로 해결되었다. 이전 M1.3의 QA·Herdr 협업·Owner 결정 기록은 구현 기준 커밋의 RESUME(`git show ed230c5:docs/mission/RESUME.md`), [테스트 계획](../design/test-plan.md) 및 [증거 색인](evidence.md)에 있다.

## 4. Push / merge / publish

- Push: **OWNER_PENDING** — `git push origin docs/b51-learning-materials`
- main 병합·공개: Owner 검토 이후 판단. 에이전트는 로컬 커밋까지 수행한다.

## 5. 작업 기록 (운영 표준 §5-A)

- WORK_LEVEL: L2 (학습 문서 작성과 실제 CLI·요구사항 일치 검증)
- LEAD_AGENT: Codex (문서 작성 및 검증). 현재 세션 모델 유지, Claude 미사용.
- REVIEW_AGENT: pending (Owner 검토; 에이전트 자체 요구사항·코드·명령 결과 대조 완료)
- SCOPE: 위 7개 문서·실행 기록, 소스/테스트/설계와 별도 스토리 저장소 보호
- REUSED_BASELINE: `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`, 기존 121 tests PASS 및 Windows 대화형 콘솔 증거
- QA_RUN: 121/121 PASS ×2, 실제 CLI 12/12 세션·162 응답 PASS, 링크·공백 확인
- CONTEXT_HANDOFF: 이 RESUME 및 자료 커밋 `06ff9d4a24f8e9ad541fb9e2ec8db1585f94a185`
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none (테스트 재실행 두 번째는 실제 시연 증거와 한 로그에 결과 기록)

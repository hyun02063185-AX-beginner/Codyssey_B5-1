# RESUME — B5-1 Mini Redis / M0 착수·설계 준비

- Updated: 2026-12-14
- Repo / Branch / Base SHA / HEAD: `hyun02063185-AX-beginner/Codyssey_B5-1` / `main` / 없음(빈 저장소의 최초 커밋) / 이 문서를 포함한 M0 초기 커밋 (`git log -1`로 확인)
- Notion mission card / standard version: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 / v1.4 (2026-12-12)
- Phase / Gate: **M0 완료 대기(Owner 검토)** · START_GATE = **PASS** (조건·미확인은 [START.md](START.md)) · FEATURE/STORY/VISUAL_DESIGN/CONTENT/VISUAL_QA/RELEASE = 미진행
- Environment (2026-12-14 확인): Windows 11 Pro 10.0.26300 · shell PowerShell 7.7.0 (pwsh) + Git Bash · Python 3.14.6 (`py` 런처: 3.14만, 3.8 미설치) · Git 2.54.0.windows.1 (core.autocrlf=true → 저장소 `.gitattributes`로 LF 고정) · Herdr 0.9.5 standalone (이번 단계 Worker 미사용) · Claude Code 2.1.346, model `claude-opus-5-5` (Owner 지정 Medium; 추론 수준은 세션 설정값으로 에이전트 내부에서 별도 확인 불가) · Codex CLI 0.177.4 설치 확인, **미사용** · 권한: Claude Code auto 모드(Full Access·권한 우회 아님), 모델 변경 없음 · gh 2.99.0
- Changed files: `README.md`, `AGENTS.md`, `.gitignore`, `.gitattributes`, `docs/mission/{START,RESUME,evidence}.md`, `docs/design/{requirements,architecture,test-plan}.md`
- Protected: 공식 원문 전문(Notion 비공개 유지, 복제 금지). 제품 소스 없음 — 구현 미착수.
- Owner-verified facts: Notion 미션 카드·원문 페이지의 Owner 결정. 저장소 내용은 아직 Owner 미검토.
- QA command / result: `git diff --cached --check` (공백 오류 없음), Markdown 상대 링크 존재 확인, 원문 장문 비복제 점검 — 결과는 커밋 보고 참조. 테스트 코드 없음(M0).
- Herdr agents + boundaries: Lead = Claude Opus 5.5 단독(L2). Codex 미사용. Claude는 로컬 커밋까지, push는 Owner.

## Next responsible agent / step

1. **Owner:** `git push -u origin main` → 설계 문서 검토 → 아래 결정 사항 응답 → M1 범위 확정.
2. **M1 (Claude Opus 5.5 Medium 설계·통합 + Codex GPT-6.2 Sol High 구현/기술 검토 — 역할 분리는 M1 지시에서 확정):** [architecture.md §7](../design/architecture.md#7-m1-구현-순서-제안) 순서로 자료구조 → Store → CLI 구현, 테스트 동시 작성. 작업 브랜치 `feat/m1-core` 권장.

## Pending Owner decisions

| ID | 질문 | 권고 |
| --- | --- | --- |
| Q1 | 설계 선택 D-01~D-17 승인 (특히 D-01 허용 범위, D-08 evicted_keys 대상, D-11 한도 축소 시 즉시 제거) | 문서안대로 승인 |
| Q2 | Python 3.8 실제 실행 확인 방법: ① `py install 3.8`(사용자 범위 설치, 관리자 권한 불필요 — 설치 전 Owner 승인) ② 교육장 Mac에서 확인 ③ 문법 정적 검사만 | ① 또는 ②, M2 전 1회 |
| Q3 | 보너스(B-1~B-5) 착수 여부·순서 | 필수 FEATURE_GATE 이후 별도 결정 |

## Learning content (범위 밖 · 기록만)

- Main Story 후보: Mini Redis 동작·구현 흐름 (SET → 해시 → LRU → 메모리 초과 제거 → TTL 만료)
- Side Quest 후보: 시간복잡도·Big-O / 자료구조 비교 / 해싱·충돌·Rehashing / 캐시 교체 정책
- S0는 실제 구현과 Owner 직접 학습 이후. 이번 단계에서 스토리·웹 콘텐츠 미작성.

## Push / merge / publish

- Push: **OWNER_PENDING** (`git push -u origin main`)
- Merge / publish: 해당 없음

## Rebuild on a fresh Mac

`git clone https://github.com/hyun02063185-AX-beginner/Codyssey_B5-1.git` → `python3 --version`(3.8+) → 문서 읽기 순서는 [AGENTS.md](../../AGENTS.md) → (M1 이후) `python3 -m unittest discover -s tests -v`

## v1.1 기록

- WORK_LEVEL: L2
- LEAD_AGENT: Claude Opus 5.5 (Claude Code)
- REVIEW_AGENT: pending (Owner 검토; 독립 AI 검토는 M1 설계 확정 시 필요하면 1회)
- REUSED_BASELINE: none (신규 저장소)
- QA_RUN: `git diff --cached --check`, 링크 확인
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none

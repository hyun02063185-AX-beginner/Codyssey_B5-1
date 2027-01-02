# RESUME — B5-1 Mini Redis

## 2027-01-02 (KST) · 시연 안내를 미션 스토리 개선안에 맞춤 (최신)

- Repo / Branch / Base: `hyun02063185-AX-beginner/Codyssey_B5-1` / `docs/b51-demo-story-alignment` / `main` `6baa50b`
- **바꾼 것:** `scripts/demo.py`의 `SCENES`, 메뉴별 관련 장면, 장면 안내 문구. `docs/peer-demo.md`의 메뉴별 장면과 §D 대응표(공개 주소 연결, 사이드 퀘스트 표 추가). README의 스토리 상태.
- **바꾸지 않은 것:** 시연 메뉴 5개, 실행하는 명령과 결과, 화면 이동. `mini_redis/`, `tests/`, 설계, AI 평가 기록, `docs/evidence/`의 과거 기록.
- **확인:** 제품 121/121, 시연 31/31, `--auto` 5/5(Mac, 시스템 Python 3). 변경 전후의 `--auto` 출력은 메뉴 끝의 장면 안내만 다르다.
- **AI 사전평가:** 2차 17/17 PASS 유지. 다시 실행하지 않음.
- **병합 순서:** 스토리 개선안(기술용어사전 `content/b51-story-learning-refinement`)이 게시된 다음 이 브랜치를 병합한다. 먼저 병합하면 안내서의 `I0` 링크가 공개 화면의 강의 소개로 열린다.
- **미검증:** Python 3.8 실제 실행, 시연 프로그램의 Mac 화면 조작.
- **다음:** ① Owner 최종 구현 검토 ② 승인 뒤 Owner push `git push origin docs/b51-demo-story-alignment`와 PR 병합 ③ 자기 설명 답변 기록, 동료평가와 제출.
- WORK_LEVEL: L1 · Claude Opus 5.6

## 2026-12-31 (KST) · 미션 제작 종료, 동료평가 대기

- Repo / Branch / Base: `hyun02063185-AX-beginner/Codyssey_B5-1` / `docs/b51-closeout` / `main` `e0eccbe58d7c0928767321bb13cb9c90dadc3c74` (PR #6 병합)
- **단계:** 제품, 시연 프로그램, 학습 자료, 학습자 직접 실습 기록이 모두 main에 있다. [정식 미션 스토리](https://hyun02063185-ax-beginner.github.io/codyssey-mission-tech-glossary/#/missions/main-M09/story)도 공개되었다(기술용어사전 PR #80, `d268dae`). 스토리의 게이트와 공개 확인은 [기술용어사전 RESUME](https://github.com/hyun02063185-AX-beginner/codyssey-mission-tech-glossary/blob/main/reports/b51-story-learning-refine/RESUME.md)에 기록한다.

| 항목 | 상태 |
| --- | --- |
| START_GATE | PASS |
| FEATURE_GATE | **PARTIAL** — 남은 것은 Python 3.8 실제 실행(C-01, M-03)뿐이다 |
| 학습자 직접 실습 | 완료(2026-12-31, 교육장 Mac). [실습 가이드 §7](../hands-on-guide.md#7-학습자-기록) |
| 자기 설명 답변 기록 | **미완료** — [학습 가이드 §8](../learning-guide.md#8-자기-설명-확인) |
| 동료평가·제출 | **미완료** — [기록란](../peer-review.md#8-동료평가-기록)은 평가 뒤 학습자가 작성한다 |
| AI 사전평가 | 2차 17/17 PASS 유지. 다시 실행하지 않음(남은 기회 1회) |

- **Python 3.8 확인 (Windows 11):** `py -0p`에는 3.14 계열 2개만 나온다. 실행 경로, 표준 설치 폴더, 레지스트리에도 3.8은 없다(3.13과 3.14만 있음). 강제로 설치하지 않았고 **미검증을 유지**한다. 3.8이 없으므로 제품 테스트, 시연 테스트, 자동 시연도 이번에 실행하지 않았다.
- **재사용한 검증:** Windows Python 3.14.6에서 제품 121/121, 시연 31/31, `--auto` 5/5(2026-12-29). `mini_redis/`와 `tests/`는 `ed230c5`, `scripts/`는 `5bc4fdd`와 차이가 없음을 `git diff`로 확인했다.
- **바꾼 것:** README의 진행 상태와 이 문서만. 제품 코드, 테스트, 시연 프로그램, 시연 안내서는 변경 없음.
- **미검증:** Python 3.8 실제 실행, 시연 프로그램의 Mac 화면 조작.
- **다음:** ① Owner push `git push origin docs/b51-closeout` → PR 병합 ② 자기 설명 답변 기록 ③ 동료평가와 제출. 평가에서 나온 의견은 **별도의 유지보수 작업**으로 영향 범위만 고친다. Python 3.8을 쓸 수 있는 환경이 생기면 `python -m unittest discover -s tests`, `python -m unittest discover -s scripts`, `python scripts/demo.py --auto`를 실행하고 FEATURE_GATE를 다시 판정한다.
- WORK_LEVEL: L1 · Claude Opus 5.6 단독

## 2026-12-31 (KST) · 학습자 직접 실습 기록

> 작성 당시 기준이다. 이후 PR #6으로 main에 병합되었다.

- Repo / Branch / Base: `hyun02063185-AX-beginner/Codyssey_B5-1` / `docs/b51-learner-practice` / `main` `e7492be938d9c83fa8f1149cc2336fe599488c18` (PR #5 병합)
- Owner가 교육장 Mac에서 직접 실습한 결과를 [실습 가이드 §7](../hands-on-guide.md#7-학습자-기록)에 기록했다. 전달받은 값은 모두 가이드의 원리와 일치한다.
- **바꾼 것:** 문서만(실습 가이드, 학습 가이드 §8, README 상태, 실행 증거, 자체 점검 색인, 이 문서). `mini_redis/`, `tests/`, `scripts/`는 변경 없음.
- **Gate:** START_GATE = PASS. FEATURE_GATE = PARTIAL — 남은 것은 Python 3.8 실제 실행(C-01)이다. 교육장 Mac에는 시스템 Python 3.9.6만 확인했고 3.8은 설치하지 않았다. 스토리 게이트는 기술용어사전 저장소의 `reports/b51-story-learning-refine/RESUME.md`에서 판정한다.
- **미완료:** 자기 설명 일곱 질문의 답변 기록, 동료평가, 제출, 시연 프로그램의 Mac 검증 기록.
- **다음:** Owner push → PR 병합. `git push origin docs/b51-learner-practice`

## 이전 기록 — M2.5 시연 프로그램 화면 진행 개선

> 작성 당시 기준이다. 이후 PR #5(`e7492be`)로 main에 병합되었으므로 아래의 Push 대기는 끝난 상태이다.

- Updated: 2026-12-29 (KST)
- Repo / Branch / Base: `hyun02063185-AX-beginner/Codyssey_B5-1` / `feature/b51-demo-ux` / `main` `ce8ed0859d4991e814b1a1a75e03e0475a76cefb` (PR #4 병합). 최종 HEAD는 `git log -1 --format=%H`로 확인한다.
- 구현 기준: `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c` (M1.3). `mini_redis/`와 `tests/`는 이 커밋과 같다.
- Notion 미션 카드 / 운영 표준: https://app.notion.com/p/3d462d4e038081219a0fc3358bbdf9f0 / v1.4 https://app.notion.com/p/42962d4e03808166a75fd2f5383b0d9e
- Phase / Gate: **M2.5 로컬 커밋 완료 — Owner 검수·Push 대기**. M2.4는 PR #4로 main에 병합되었다. AI 사전평가 2차 17/17 PASS 유지(재평가하지 않음, 남은 기회 1회). START_GATE = PASS. FEATURE_GATE = PARTIAL (C-01 Python 3.8 실제 실행 미검증). 스토리 게이트는 기존 상태 유지.
- Environment: Windows 11 (10.0.26300) · Python 3.14.6

## M2.5 작업 기록 (2026-12-29)

### 기준과 커밋

| 항목 | 값 |
| --- | --- |
| M2.4 | PR #4 병합 완료 (2026-12-28 15:09 UTC) |
| 새 main 기준 | `ce8ed0859d4991e814b1a1a75e03e0475a76cefb` |
| 작업 브랜치 | `feature/b51-demo-ux` (main에서 새로 생성, M2.4 브랜치는 재사용하지 않음) |
| 구현 커밋 | `fa54543d30fd81295d2ddfc91b7664c5cd77e65c` — 화면 진행, 테스트, 안내서 |
| 검토 반영 커밋 | `023613b818f9112056f7f5772d269d3daa42b749` — 테스트 보강, 중단·오류 뒤 화면 비우기 |
| 문서 커밋 | 이 RESUME 갱신. SHA는 `git log -1 --format=%H`로 확인한다 |
| Push | **OWNER_PENDING** — `git push origin feature/b51-demo-ux` |

### 수정 파일

- [scripts/demo.py](../../scripts/demo.py), [scripts/test_demo.py](../../scripts/test_demo.py), [시연 안내서](../peer-demo.md)(조작 방법), 이 문서
- README는 실행 방법이 그대로여서 수정하지 않았다. `mini_redis/`, `tests/`, `docs/design/`, AI 평가 기록, 학습 가이드, 스토리 파일럿, My Tech Story 스킬도 변경 없음

### 구현 판단

| 항목 | 선택과 이유 |
| --- | --- |
| 결과 보존 | 출력을 화면 단위 글자로 기록(`pages`)하고, B와 Enter로 오갈 때는 기록만 다시 출력한다. 시연 함수는 앞으로만 진행하므로 탐색이 명령, 저장소, 시계에 닿지 않는다 |
| 화면 경계 | 기존 Enter 위치를 그대로 쓰고 긴 화면만 더 나누었다. 80칸에서 안내를 포함해 24줄 이내이다. 메뉴별 8·10·11·10·11개 |
| 전체 화면 수 | `menus`에 적어 두고 실제 개수와 같은지 테스트로 고정했다 |
| 메뉴 4 | 읽는 시간이 TTL에 영향을 주지 않도록 두 명령 묶음을 이어서 실행하고, 그때 관찰한 값을 두 화면에 나누어 보여 준다 |
| 콘솔 출력 | 콘솔에서는 화면마다 비우고 위에서부터 그린다. `--auto`와 파이프 출력은 이어서 쓴다 |
| 교육 내용 | 명령, 결과, 설명 문장을 유지했다. 소제목의 `1/3` 같은 번호는 화면 번호와 겹쳐 뺐다 |

### 검증 (Windows 11, Python 3.14.6)

| 확인 | 결과 |
| --- | --- |
| `python -m unittest discover -s tests` | 121/121 PASS (이전과 동일). `git diff ed230c5 -- mini_redis tests` 차이 없음 |
| `python -m unittest discover -s scripts` | 31/31 PASS (기존 19 + 추가 12). 기존 테스트 3개는 바뀐 안내 문구와 화면 수에 맞춰 입력만 조정. 파이프와 콘솔에서 모두 통과 |
| `python scripts/demo.py --auto` | 5/5 메뉴 완료 |
| 결과 보존 | 다섯 메뉴의 모든 화면에서 첫 화면까지 되돌아갔다가 와도 명령 횟수, LRU, 힙, 메모리, `evicted_keys`, 가상 시계, 화면 내용이 같음 |
| 테스트의 검출력 | 복사본에 결함 13종(재실행, 시계 진행, 미리 실행 등)을 넣어 모두 실패하는 것을 확인 |
| 실제 Windows 콘솔 (ConPTY 80x24, 에이전트 입력) | 31/31 — 다음·이전, 위치 표시, 메뉴, 종료, `ㅠ`·`ㅡ`·`ㅂ`, LRU·실제 시간 TTL 결과 보존, Ctrl-C(입력 중·만료 대기 중·메뉴) |

### 독립 검토 (Codex GPT-6.2 Sol high, read-only)

- 1차(`fa54543`): 상태 보존, 중복 실행, TTL, Python 3.8 호환 PASS. 지적 5건 중 3건 반영 — 명령 실행 시점·횟수 테스트, 시연 중 예외가 정상으로 보이는 테스트, 중단·오류 뒤 화면 비우기.
- 재확인(`023613b`): **PASS**. 나머지 2건을 반영하지 않은 판단도 타당하다고 확인했다.
- 미반영 1 (**알려진 제한**): 제품 `repl()`이 응답을 낸 직후 다음 줄을 읽는 극히 짧은 순간의 Ctrl-C는 사라질 수 있다. M2.4부터 있던 동작이며, 고치려면 보호 영역인 `mini_redis/`를 바꿔야 한다. 다시 누르면 된다.
- 미반영 2: 메뉴로 나간 뒤 기록이 메모리에 남지만 볼 방법이 없고, 다음 메뉴를 시작할 때 비워진다.

### 미검증

- **Mac 실행**, Python 3.8 실제 실행 (문법 검사만 통과)
- 사람이 직접 진행한 시연, 한글 입력기 조합 중의 키 입력(콘솔에 `ㅠ`, `ㅡ`, `ㅂ` 글자를 보내는 것까지만 확인), 큰 글씨·프로젝터 화면

### 다음 Owner 작업

1. `python scripts/demo.py`를 직접 실행하여 화면 진행과 이전 이동 검수
2. Push — `git push origin feature/b51-demo-ux` (**OWNER_PENDING**), 이후 PR·병합 결정
3. 교육장 Mac에서 `python3 scripts/demo.py --auto`와 화면 이동 확인
4. [학습 가이드](../learning-guide.md) → [직접 실습](../hands-on-guide.md) → 자기 설명 → 동료평가 후 [기록란](../peer-review.md#8-동료평가-기록) 작성
5. Python 3.8 실제 실행 별도 검증
6. Notion 미션 카드에 M2.5 상태 반영 (에이전트는 수정하지 않음)

- WORK_LEVEL: L2 · LEAD_AGENT: Claude Opus 5.6 · REVIEW_AGENT: Codex GPT-6.2 Sol high · REUSED_BASELINE: `ce8ed08`, 구현 `ed230c5` · USAGE: Codex 세션 기록 합계 971,798 토큰(입력 962,402 중 캐시 906,216, 출력 9,396), Claude 미측정 · TOKEN_WASTE_OBSERVED: none

---

아래는 이전 단계의 기록이며 상태 문구는 작성 당시 기준이다. M2.4 브랜치는 이후 PR #4로 main에 병합되었다.

## 0. M2.4 작업 기록 (2026-12-28)

### 원격 상태 (2026-12-28 실측, `9417f7c` 기준)

| 항목 | 값 |
| --- | --- |
| 원격 `feature/b51-peer-demo` | `9417f7c7c9544032da319d39e3c69a1842d52957` |
| 원격 `main` | `9ec73222f2daab6c7179f5f21260e53493d50ad6` |
| main 대비 | ahead 3 / behind 0 |
| Push | 완료 — M2.4 구현·테스트 커밋 2개(`cdd56d4`, `702a9f0`)와 RESUME 정비 커밋 `9417f7c` |
| PR | 미생성 — Owner 검수 및 PR 결정 대기 |

이후 커밋의 Push 여부는 `git fetch origin` 뒤 `git status -sb`와 `git rev-parse HEAD origin/feature/b51-peer-demo`로 확인한다.

### 결과

- 실행: `python scripts/demo.py` (메뉴 6개), 시작 전 점검: `python scripts/demo.py --auto` (가상 시계)
- 신규: [scripts/demo.py](../../scripts/demo.py), [scripts/test_demo.py](../../scripts/test_demo.py), [시연 안내서](../peer-demo.md), [자동 점검 화면](../evidence/m2.4/demo-auto-windows.txt)
- 수정: README(실행 방법·학습 순서·상태), [상세 가이드](../peer-review.md)(맨 위 안내 한 문단), evidence, 이 문서
- 보호 확인: `mini_redis/`, `tests/`, 설계, M2.2 측정 결과, AI 평가 1·2차 기록, 심화 자료 변경 없음. 스토리 파일럿, 기술용어사전, My Tech Story 스킬, B4-2 저장소도 수정하지 않았다.

### 구현 판단

| 항목 | 선택과 이유 |
| --- | --- |
| 안내서 위치 | B4-2처럼 `peer-review.md`를 바꾸지 않고 `peer-demo.md`를 새로 만들었다. AI 평가 기록이 기존 절 앵커를 근거로 연결하기 때문이다 |
| 테스트 위치 | `scripts/`에 두어 기존 `discover -s tests` = 121개 기록을 유지했다 |
| 명령 실행 | 메뉴 1은 `python -m mini_redis` 새 프로세스. 메뉴 2~5는 제품 `repl()`에 한 줄씩 넣어 같은 저장소의 내부를 관찰한다 |
| 내부 관찰 | 비공개 속성(`_map`, `_lru`, `_heap`)을 읽기만 한다. 제품 내부 이름이 바뀌면 시연도 함께 고쳐야 한다 |
| 시간 | 메뉴 4의 기본은 실제 시간(약 3초). 가상 시계는 선택 또는 `--auto`에서만 쓰고 화면에 표시한다 |

### 검증

| 확인 | 결과 |
| --- | --- |
| `python -m unittest discover -s tests -v` | 121/121 PASS |
| `python -m unittest discover -s scripts -v` | 19/19 PASS (실제 3초 대기 포함, 약 4~5초). 콘솔에서만 나던 테스트 실패 1건을 Owner가 발견하여 `menu()` 헬퍼를 수정했고, 콘솔과 파이프에서 모두 재확인 |
| 실제 Windows 콘솔 (에이전트 입력) | 한글, 실제 시간 TTL, Ctrl-C 복귀·종료 확인. 이 과정에서 찾은 Ctrl-C 결함 1건 수정 |
| 문서 상대 링크·절 앵커 | Markdown 16개, 링크 414개, 누락 0 |

### 미검증

- **Mac 실행**, Python 3.8 실제 실행 (문법 검사만 통과)
- 사람이 직접 진행한 시연, 전체 소요 시간, 강의용 큰 글씨·프로젝터 화면
- 한글 입력기 조합 중의 키 입력 (`ㅡ`, `ㅂ`을 `m`, `q`로 받는 처리는 자동 테스트만 확인)

### 다음 작업

1. **Owner:** M2.4 시연 프로그램 직접 실행·검수
2. **Owner:** PR 생성 및 병합 여부 결정
3. 교육장 Mac에서 `python3 scripts/demo.py --auto` 실행 확인
4. **Owner:** [학습 가이드](../learning-guide.md)와 [직접 실습](../hands-on-guide.md) 진행
5. **Owner:** 자기 설명과 실제 동료평가 수행 후 [기록란](../peer-review.md#8-동료평가-기록) 작성
6. Python 3.8 실제 실행 별도 검증
7. **M2.5 — 시연 프로그램 UX 개선**(화면 진행 및 조작 방식) 시작. 현재 **미착수**

- WORK_LEVEL: L2 · LEAD_AGENT: Claude Opus 5.6 단독 · REVIEW_AGENT: pending (Owner) · REUSED_BASELINE: `9ec7322`, 구현 `ed230c5` · USAGE: 미측정 · TOKEN_WASTE_OBSERVED: none

---

아래는 이전 단계의 기록이며 상태 문구는 작성 당시 기준이다. M2.3 브랜치는 이후 PR #3으로 main에 병합되었다.

## 0-0. M2.3 작업 기록 (2026-12-25)

### 준비 완료와 직접 수행의 구분

| 구분 | 상태 | 근거 |
| --- | --- | --- |
| 필수 기능 구현 | 완료 | F-01~39 PASS, 자동 테스트 121/121 |
| AI 사전평가 | 완료 | [2차 기록](ai-assessment-r2.md) 17/17 PASS |
| 학습 준비 (자료·시연·로그 연결) | 완료 | [학습](../learning-guide.md), [실습](../hands-on-guide.md), [심화](../advanced-topics.md), [시연](../peer-review.md) |
| Owner 직접 CLI 실습 | **미진행** | 저장된 로그는 모두 에이전트 실행이다 |
| Owner 자기 설명 확인 | **미진행** | [학습 가이드 §8](../learning-guide.md#8-자기-설명-확인) |
| 동료평가·제출 | **미진행** | [시연 가이드 §8](../peer-review.md#8-동료평가-기록)의 기록란이 비어 있다 |

### 작업과 검증

- 시작 확인: `git fetch` 뒤 `origin/main` = `68b8e8a`가 지시의 기준과 일치했다. **기록 불일치(보고 사항):** Notion 미션 카드는 2026-12-14 상태(M1.3, main 병합 미실시)이다. 에이전트는 수정하지 않았고 아래에 갱신용 내용을 정리했다.
- 신규: [ai-assessment-r2.md](ai-assessment-r2.md). 수정: README, 학습 가이드(5.2 TTL 계산 예시 한 문단), 시연 가이드(§1·§9 안내), pre-assessment(안내 문장), evidence, 이 문서.
- 2차 개선 의견 17개를 기존 자료와 대조했다. #4의 숫자 예시만 없어 추가했고 나머지는 연결만 했다.
- 회귀 121/121 PASS. 제품 코드·테스트·설계·측정 결과·심화 자료·1차 기록은 `68b8e8a`와 같다. 상대 링크·절 앵커 392개 누락 0, 로그 줄 번호 링크 확인.
- 하지 않은 것: 새 성능 실험, AI 3차 평가, 미션 스토리·스킬 수정, push·병합.

### 다음 작업

1. **Owner:** 이 브랜치 검토 후 push·병합 — `git push origin docs/b51-learning-ready` (**OWNER_PENDING**)
2. **Owner:** 학습 → 직접 실습 → 자기 설명 → 심화 → 동료평가. 결과는 시연 가이드 §8에 직접 기록
3. Notion 미션 카드 갱신 (아래 내용 사용)
4. Python 3.8 실제 실행, 교육장 Mac 재개는 계속 미검증
5. 정식 STORY_GATE는 Owner 직접 학습 이후 별도 단계에서 진행

### Notion 미션 카드 인수인계

카드의 같은 이름 필드에 옮겨 적는다. 병합 SHA는 이 브랜치를 병합한 뒤 채운다.

| 카드 필드 | 갱신할 내용 |
| --- | --- |
| 단계 | M2.3 학습 준비 완료·AI 사전평가 완료(17/17) — Owner 직접 학습·실습 대기 |
| 실제 수행 | 필수 기능 구현, 학습·실습·심화·시연 자료 작성, AI 사전평가 2회 완료. **Owner 직접 실습·자기 설명·동료평가·제출 미진행** |
| GitHub | main `68b8e8a` (PR #1 학습 자료, PR #2 심화 자료 병합). M2.3 브랜치 `docs/b51-learning-ready` 병합 여부: (병합 후 SHA 기입) |
| 현재 게이트 | START_GATE PASS. FEATURE_GATE PARTIAL (Python 3.8 실제 실행 미검증). STORY_GATE PARTIAL 유지 (Owner 직접 학습 전) |
| 마지막 검증 | 2026-12-25 Windows Python 3.14.6에서 121/121 PASS (에이전트 실행). 제품·테스트는 `ed230c5`와 동일 |
| AI 사전평가 (새 항목) | 1차 22:50:48 14/17 (82%) → 2차 23:24:12 17/17 (100%). #15 LFU, #16 대규모 병목, #17 메모리 모델 전환. 남은 기회 1회, 3차 미실행 |
| 다음 액션 | Owner 직접 CLI 실습 → 자기 설명 → 동료평가·제출. Python 3.8 실제 실행 확인. 이후 정식 STORY_GATE |
| 현재 상태 | M2.3 학습 준비 완료 — Owner 직접 학습 대기 |

### 기록

- WORK_LEVEL: L1 (문서 한정) · LEAD_AGENT: Claude Opus 5.6 단독 · REVIEW_AGENT: pending (Owner) · USAGE: 미측정

---

아래는 이전 단계의 기록이며 상태 문구는 작성 당시 기준이다. M2.2 브랜치는 이후 PR #2로 main에 병합되었고 2차 평가도 완료되었다.

## 0-1. M2.2 작업 기록 (2026-12-25)

### 시작 확인

- `git fetch` 뒤 `origin/main` = `f238fbe`가 작업 지시의 기준과 일치하여 새 브랜치를 만들었다.
- **기록 불일치(보고 사항):** Notion 미션 카드는 2026-12-14 상태이다(main 병합 미실시, M2 대기). 이전 RESUME도 병합 전 상태였다. 작업 지시와 Git 실측이 일치하므로 그 기준으로 진행했다. Notion 카드는 수정하지 않았다.

### 변경 파일

- 신규: [advanced-topics.md](../advanced-topics.md), [ai-assessment-r1.md](ai-assessment-r1.md), `docs/evidence/m2.2/`(측정·비교 스크립트 2개와 결과 3개)
- 수정: [peer-review.md](../peer-review.md)(§9 추가, §8 기록란), [README.md](../../README.md), [learning-guide.md](../learning-guide.md)(연결 문장), [pre-assessment.md](pre-assessment.md)(자체 점검임을 표시), [evidence.md](evidence.md), 이 문서
- 보호: `mini_redis/`, `tests/`, `docs/design/`, `AGENTS.md`, `START.md`, 미션 스토리, My Tech Story 스킬

### 검증

| 확인 | 결과 |
| --- | --- |
| `python -m unittest discover -s tests -v` | 121/121 PASS (0.709초) |
| `git diff --exit-code ed230c5 -- mini_redis tests` | 0 (변경 없음) |
| `python docs/evidence/m2.2/policy_compare.py` | LFU 예시와 참조 구현 12,000회 비교 일치 |
| `python docs/evidence/m2.2/bench_store.py` | 측정 완료, 약 84초. 시간은 실행마다 많게는 약 2배 달라짐 |
| 시연 가이드 §9.2·9.4 명령 | 실제 CLI와 23/23 일치 |
| 문서 상대 링크·절 앵커 | Markdown 14개, 링크 245개, 누락 0 (`e0ea4b6` 기준) |

### 남은 일

1. **평가 질문 전문:** 항목별 주제와 개선 의견은 Owner 요약으로 받아 반영했다(아래 추가 보완). 질문 전문은 없으며, 받으면 표현이 맞는지만 확인한다.
2. **Owner:** 자료 검토 → 직접 학습·자기 설명 → push·병합·재평가 여부 결정
3. Notion 미션 카드 상태 갱신 여부 결정
4. Python 3.8 실행, 교육장 Mac 재개는 계속 미검증

### 추가 보완 — 평가 항목별 연결 (기준 `e0ea4b6`)

- Owner가 전달한 17개 항목의 주제·개선 의견을 [1차 기록](ai-assessment-r1.md) 2·4절에 반영하고, #1~14를 [시연 가이드 §9.1](../peer-review.md#91-이미-통과한-14개-항목)에서 학습 자료·코드·시연 위치와 연결했다.
- 기존 근거로 연결만 한 항목: #1, 3, 4, 5, 9, 10, 11, 13. [학습 가이드](../learning-guide.md)에 짧게 보강한 항목: #2(4.2), #6(3.2), #7(2.2), #8(2.3), #12(5.3), #14(6).
- 보강한 해시값·버킷 번호, 체인 순서, 힙에서 꺼내는 순서, GET 분기, 한도 축소 순서는 실제 `mini_redis` 코드를 실행하여 확인했다.
- 회귀 121/121 PASS, 상대 링크·앵커 301개 누락 0. 제품 코드·테스트·M2.2 측정 결과·심화 자료·미션 스토리는 변경하지 않았다.

### Push / merge / 기록

- Push: **OWNER_PENDING** — `git push origin docs/b51-ai-review-improvements`. main 병합과 AI 재평가도 하지 않았다.
- WORK_LEVEL: L2 · LEAD_AGENT: Claude Opus 5.6 단독 · REVIEW_AGENT: pending (Owner)
- REUSED_BASELINE: 구현 `ed230c5`, main `f238fbe` · USAGE: 미측정 · TOKEN_WASTE_OBSERVED: 측정 스크립트를 시간 단축과 원인 확인을 위해 3회 실행

---

아래 1~6절은 M2 준비 단계(`docs/b51-learning-materials`)의 이전 기록이다. 상태 문구는 작성 당시 기준이다.

## 1. 시작 기준 및 작업 범위 (2026-12-22 기록)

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

## 2. 요구사항 대조 및 QA (2026-12-22 기록)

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

- Push: 2026-12-25 `origin/docs/b51-learning-materials` = `5b1b9683fea2ab11abec41e6a9819a4236533ca7` 반영 확인 및 Owner 승인. 이번 사전점검 로컬 커밋의 push는 **OWNER_PENDING** — `git push origin docs/b51-learning-materials`
- main 병합·공개: Owner 검토 이후 판단. 에이전트는 로컬 커밋까지 수행한다.

## 5. 작업 기록 (2026-12-22 · 운영 표준 §5-A)

- WORK_LEVEL: L2 (학습 문서 작성과 실제 CLI·요구사항 일치 검증)
- LEAD_AGENT: Codex (문서 작성 및 검증). 현재 세션 모델 유지, Claude 미사용.
- REVIEW_AGENT: pending (Owner 검토; 에이전트 자체 요구사항·코드·명령 결과 대조 완료)
- SCOPE: 위 7개 문서·실행 기록, 소스/테스트/설계와 별도 스토리 저장소 보호
- REUSED_BASELINE: `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`, 기존 121 tests PASS 및 Windows 대화형 콘솔 증거
- QA_RUN: 121/121 PASS ×2, 실제 CLI 12/12 세션·162 응답 PASS, 링크·공백 확인
- CONTEXT_HANDOFF: 이 RESUME 및 자료 커밋 `06ff9d4a24f8e9ad541fb9e2ec8db1585f94a185`
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none (테스트 재실행 두 번째는 실제 시연 증거와 한 로그에 결과 기록)

## 6. AI 사전평가 대비 점검 (2026-12-25)

### 기준 및 범위

- START_GATE PASS. Notion 운영 표준 v1.4 → 미션 카드 → START/RESUME 확인 후 `git fetch origin`. 기존 RESUME의 Push 대기 표기와 실제 원격 학습자료 SHA가 달라 STOP 보고하였고, Owner가 원격 `5b1b968` 반영 및 두 기준 SHA의 구분을 승인하였다. Notion 카드의 M1.3 승인 구현 `ed230c5`는 그대로이다.
- 비공개 Notion의 Owner 제공 원문을 직접 대조하였다. 공식 플랫폼 직접 대조·평가 문항·평가 대상 브랜치는 미확인이다. [사전평가 근거 색인](pre-assessment.md)에 4개 학습 목표와 F-01~39, 참고 F-40, C-01~06의 구현/테스트/실측/학습/시연 위치와 판정을 연결하였다.
- 변경 범위: README, 학습·실습·동료평가 문서, 요구사항/아키텍처/테스트 계획의 부정확한 설명 및 링크, START의 과거 상태 표기, 새 근거 색인, evidence, RESUME. 기존 제품·테스트·CLI 증거 재사용. `mini_redis/`와 `tests/`의 구현은 승인 기준과 동일하다. 미션 스토리와 My Tech Story 스킬은 작업 범위 밖이다.

### 검증 결과

| 확인 | 실제 명령 및 결과 |
| --- | --- |
| 전체 회귀 | `python -m unittest discover -s tests -v` → Python 3.14.6, 121/121 PASS (0.389초, 종료 코드 0) |
| 내부 구조 시연 | `python -m unittest -v tests.test_hashmap tests.test_dlinkedlist tests.test_minheap` → 34/34 PASS (0.140초, 전체의 일부) |
| 제약 | T-CON-01~05 모두 PASS. 핵심 세 모듈의 배열·체인·노드·heapify와 제품 import 소스 확인. 금지 자료형·대체 라이브러리 사용 없음, 별도 모듈/docstring 확인 |
| 3.8 확인 | `python --version` → 3.14.6, `py -0p` → 3.14 계열 2개, `Get-Command python3.8,python38 -All` 표시 없음. `ast.parse(..., feature_version=(3,8))` 제품·테스트 23파일 PASS. 실제 3.8 인터프리터 미검증 |
| CLI 증거 대조 | 2026-12-14 콘솔 및 2026-12-22 M2 12세션·162응답을 현재 실습·시연 표와 대조하여 일치 확인. 기존 CLI 입력 예시는 변경하지 않음 |
| 문서 링크 | README·AGENTS·docs Markdown 12개, 상대 파일 및 절 앵커 180개 확인, 누락 0 |
| 소스 및 테스트 동일성 | `git diff --exit-code ed230c5 -- mini_redis tests` → 종료 코드 0 |

판정은 F-01~39 PASS, F-40 참고 예시 재현 PASS, C-02~06 PASS, C-01 PARTIAL이다. FEATURE_GATE PARTIAL. 4개 공식 학습 목표의 설명 근거를 확보했으며 Owner 직접 실습·이해도 및 동료평가는 아직 미진행이다.

### 원격 main 병합 준비

- `git fetch origin refs/heads/main:refs/remotes/origin/main refs/heads/docs/b51-learning-materials:refs/remotes/origin/docs/b51-learning-materials` 후 `git rev-parse`로 확인한 값은 원격 main `417f06f1518bcdfec845c35910dfe56c7a49cda7`, 학습자료 `5b1b9683fea2ab11abec41e6a9819a4236533ca7`, 구현 `ed230c5072812ebf4dd8eb1bcaa95ed4bbd6cf6c`이다.
- 점검 시작 시 `git rev-list --left-right --count origin/main...HEAD` → `0 5`, `git merge-base origin/main HEAD` → `417f06f`, `git merge-base --is-ancestor origin/main HEAD` → 종료 코드 0. 원격 main의 독자 커밋이 없어서 fast-forward 가능하며 이 시점의 병합 충돌 위험은 없다. `git diff --stat origin/main..HEAD` → 34파일(구현·테스트 23파일과 문서·실행 증거 포함). main에는 아직 구현과 자료가 미포함되어 있다.
- Owner가 평가 대상 브랜치를 확인하고 결정해야 한다. 현재 로컬 문서 점검 커밋의 push 및 main 병합·AI 평가 실행은 Owner 승인 대기.

### 남은 사항 / 다음 작업

1. Owner가 [사전평가 근거 색인](pre-assessment.md)·수정된 문서와 로컬 커밋 검토.
2. 평가 대상 브랜치·공식 평가 절차 확인 후 필요한 경우 Owner가 push 및 main 병합 여부 결정. 정확한 push 명령은 `git push origin docs/b51-learning-materials`.
3. Python 3.8 실실행 검증 방법과 교육장 Mac 재개 일정 결정. Owner 직접 학습·실습·동료평가 후 실제 결과 기록.
4. AI 사전평가는 별도 승인 이후 진행(총 3회 기회 중 이번 작업에서 사용한 횟수 0).

- WORK_LEVEL: L2 (요구사항 및 자료 교차 대조·실행 검증)
- LEAD_AGENT: Codex 단독, 현재 세션 모델 및 권한 설정 유지. Claude 미사용.
- REVIEW_AGENT: Owner 검토 대기
- SCOPE: 위 문서·증거, 제품/테스트·스토리/스킬 보호
- REUSED_BASELINE: 구현 `ed230c5`, 학습자료 `5b1b968`, M1.3/M2 CLI 증빙
- QA_RUN: 121/121, 시연용 34/34, 23파일 3.8 문법 검사 PASS, 기존 로그 대조, 상대 링크·절 앵커 180개 PASS, Git 비교
- CONTEXT_HANDOFF: 이 RESUME.md 및 `git log -1 --format=%H`로 확인하는 최종 로컬 커밋
- USAGE: 미측정
- TOKEN_WASTE_OBSERVED: none

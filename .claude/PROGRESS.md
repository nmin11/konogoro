# PROGRESS

- 단계 단위 상태만 기록
- 순서와 원칙은 `BLUEPRINT.md`

## 다음 할 일

- [ ] W7 월간 리포트

## 진행 중

- W6을 마치고 W7 시작 전

## 완료 기록

| 단계 | 기간 | 결과 |
| --- | --- | --- |
| 첫 목표 | ~ 12-04 | HRMOS 수집기, 일일 수집, 추출과 번역, 검수 출력. 21개 기업의 공고 443건 |
| 정의서 v5 | 12-02 ~ 12-04 | 직군 20종, 적성 검사, 모집 법인 정리. 본문 누락 파서 수정과 누락 검출 |
| W1 | 12-05 | `publish` 명령. 공개용 목록과 상세 428건, `not_engineering` 15건 제외 |
| W2 | 12-06 | `web/` 정적 내보내기. 시안의 공고 리스트와 상세를 구현. 목록 15쪽(30건씩)과 상세 428쪽 |
| 품질 합의 | 12-07 | 일·영 중복 17쌍을 `publish`에서 합침(공개 411건). 원문 언어(`language`) 공개와 "일본어 공고 · 수준 미기재" 표시. 복리후생 태그 4종 추가 |
| W3 | 12-07 | 직군(7종), 원격 근무, 필수 언어 필터와 최근 게시순·연봉 상한순 정렬. 상태는 주소 쿼리에 두고 `/jobs/page/<n>/`은 없앰. 보류 항목은 `BLUEPRINT.md` |
| 스키마 6 | 12-07 | 인재상 번역(`persona_ko`)과 상세 화면의 "인재상" 절. 기술 사전 `docs/stack.csv`(452종)를 추출 프롬프트에 포함 |
| W4 | 12-08 | Cloudflare Pages에 konogoro.com 배포. `infra/`의 Pulumi로 프로젝트와 도메인 관리. 일일 작업(`daily.yml`)이 수집 뒤에 `publish`, 빌드, 업로드를 이어서 실행 |
| 스키마 7 | 12-09 | 직급(`level`) 항목. 추출 뒤 표기 통일을 수집기의 `tidy` 명령으로 옮기고 `extract` 끝에 자동 실행 |
| W5 | 12-09 | 주간 리포트. `publish`가 끝난 주마다 `published/reports/weekly/<월요일>.json`을 쓰고, 홈(`/`)이 최신 호, `/weekly/<월요일>/`이 지난 호, `/feed.xml`이 RSS. 첫 호는 11-30 ~ 12-06 (신규 8건, 마감 9건) |
| W6 | 12-09 | 변경 이력. `extract`가 연봉·일본어 요건의 변경을 `changes.csv`에 기록하고, `publish`가 재게시와 함께 공개. 리스트와 상세에 배지(30일), 상세에 변경 이력. 실제 기록은 아직 0건이라 화면은 가짜 데이터로 확인 |
| 출처 확대 1 | 12-10 | Greenhouse와 Lever 수집기. `extract`, `review`, `publish`가 모든 출처를 읽음. 대상 21곳 → 28곳 (CyberAgent, LINE WORKS, PayPay, Datadog, Stripe, Coupang, Woven by Toyota). 새 기업의 공고 약 250건은 아직 수집·추출 전 |

## 열린 질문

- 변경 이력을 주간 리포트의 "눈에 띄는 변화"에 넣을지
  - `changes.csv`에 실제 기록이 쌓인 뒤 오탐 비율을 보고 결정

- 스키마 7로 전체 재추출이 필요 (12-10 예정, 품질 세션)
  - 그 전까지 공개 데이터에는 직급이 없고, `level`의 값별 판정 기준도 품질 세션이 정함
- HRMOS 밖의 기업 수집 (12-09 결정: 진행)
  - 수집하지 않는 71곳의 채용 시스템 조사 (12-10), 결과는 `docs/companies.csv`의 채용 페이지와 비고
    - Talentio 13곳, HERP 10곳, HRMOS 10곳, Greenhouse 4곳, Workable 3곳, 그 밖의 시스템 14곳, 자체 사이트 8곳
    - 미확인 10곳: Akatsuki, NHN Techorus, Indeed, Bloomberg, Salesforce, NTT Data, NTT Communications, SoftBank, Sony, NEC
    - 공고 수는 직군을 가리지 않은 전체 수만 일부 확인
  - HRMOS에서 지금 수집하는 21곳 밖에 CyberAgent(`cyberagent-group`)와 LINE WORKS(`line-works`)가 있음
    - 회사 이름과 슬러그가 달라 12-09 확인에서 빠짐
    - kubell, GREE, Nikkei는 엔지니어 경력 공고가 0~1건이고, Panasonic은 520건 대부분이 하드웨어·영업
    - DMM은 목록에 1건만 보이고, NTT docomo와 Gunosy는 0건, Classi는 목록 페이지가 404
  - HRMOS 밖은 채용 시스템마다 수집기가 필요
    - Greenhouse와 Lever는 12-10에 추가 (공개 API)
    - 다음 후보: Talentio 13곳, HERP 10곳, Workable 3곳
  - 구인 사이트(Green, Wantedly 등)를 넣을지는 미정 (12-10 논의 중)
  - Woven by Toyota는 같은 공고를 일·영 두 판으로 올리는 것으로 보임
    - 둘 다 수집하므로 `duplicates.csv`에 짝을 넣기 전에는 중복 공개됨
  - 남은 결정: 다음 수집기를 W7 앞에 둘지 뒤에 둘지
- `companies.csv`의 원격 근무 열은 비워 둠 (12-09 결정)
  - 화면이 "회사 기준"으로 쓰는 값이라 열은 유지
  - 검색으로는 회사 전체 제도를 밝힌 공식 페이지를 찾지 못함 (구인 사이트와 공고별 기재뿐)
  - 공고의 `remote`가 `unknown`인 열린 공고 150건 중 145건이 Cygames, Medley, Capcom, Aiming, SEGA, Nexon, Colopl
- 한국에서 졸업한 신입도 독자로 봄 (12-09 결정)
  - 지금 수집하는 공고는 경력 3~5년 요구가 대부분이고, 제목 필터가 新卒과 インターン을 제외함
  - 재추출 뒤 `level: junior`이면서 해외 거주자 지원이 가능한 공고 수부터 확인
  - 해외 신입 채용 창구가 있는 기업을 따로 수집해야 함
  - 남은 결정: SES 기업을 넣을지
  - 일본 대학 졸업자 대상의 新卒 공채와 인턴은 대상에서 제외하는 쪽

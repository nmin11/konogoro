# PROGRESS

- 단계 단위 상태만 기록
- 순서와 원칙은 `BLUEPRINT.md`

## 다음 할 일

- [ ] 출처 확대 3a: Wantedly (`facts`)
  - 부정 접근으로 12-13부터 전 서비스 정지, 웹 복구 예정(12-20 ~ 12-22) 뒤로 미룸
  - 목록 건수를 먼저 세고 시작 월을 결정
- [ ] 출처 확대 4의 보류분: LayerX, CADDi
  - LayerX는 목록을 스크립트로 나눠 불러옴. CADDi는 일본 공고의 위치 미확인
- [ ] LINE Yahoo·KDDI·Recruit·GREE·Nikkei 추출 (126건)
- [ ] 출처 확대 5의 나머지: jposting(IIJ, NRI, Fast Retailing), e2R(Nintendo, Hitachi), 그 밖의 자사 사이트, 채용 페이지 미확인 10곳
  - 보류: Rakuten(Workday가 요청을 막음), Panasonic(제조 직무가 섞임), Denso(주소 미확인)
- [ ] W7 월간 리포트
- [ ] 블로그 수집: 트렌드를 볼 주간 대표 블로그 글 (12-17 요청, W7 다음)
  - `CLAUDE.md`의 "지금은 만들지 않는 것"에서 블로그 수집을 뺄 때 함께 정리

## 진행 중

- 출처 확대. W7보다 먼저 진행 (12-10 결정)
  - 출처별 근거와 조사 결과는 `docs/sources.md`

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
| 출처 조사와 공개 수준 | 12-10 | 수집하지 않는 71곳의 채용 시스템 조사(`docs/companies.csv`), 구인 사이트 13곳의 약관 확인. `publish`에 번역 없이 값만 공개하는 `facts` 수준 추가, 상세 화면에 번역 미제공 고지 |
| 출처 확대 2 | 12-10 | Green 수집기 (`facts`). 2026-07-01 이후에 올라온 엔지니어 공고, 약 2,700건으로 추정. 공고가 회사 이름을 직접 갖고, 범위 밖 공고는 기억해 두고 다시 열지 않으며, 수집한 공고는 7일에 한 번만 다시 받음. 시험 40쪽만 확인했고 전체 수집은 아직 |
| Green 첫 수집 | 12-10 ~ 12-11 | 목록 8,216건 중 3,960건 수집, 4,256건 제외, 실패 없음. 회사 1,053곳. `facts` 출처는 번역 없이 값만 추출하고 `translation`을 null로 저장. `extract`는 최근 게시 공고부터 처리 |
| 기술 사전 보강 | 12-11 | `docs/stack.csv`에 이름과 다른 표기 800행 추가 (452행 → 1,252행), `embedded` 계열 신설. 사전의 기술이 하나만 남은 택일 묶음은 `extract`가 `stack_required`로 옮김 |
| 직군 추가와 모델 비교 | 12-11 ~ 12-12 | 직군 `embedded`, `erp` 추가 (22종). Green 50건으로 Opus와 대조해 Sonnet은 직군 46건 일치, Haiku는 43건 일치. 로컬 qwen은 이 장비에서 실행 불가. 추출은 Sonnet 이상만 사용. 수치는 `konogoro-data/QUALITY.md` |
| Green 공개와 파일 수 줄이기 | 12-12 | Green 추출 결과를 공개. `pnpm build`가 공고 상세의 쓰이지 않는 prefetch 파일 2개를 지워 건당 4개 → 2개 (Cloudflare Pages 한도 20,000개, 약 9,900건까지) |
| Green 추출 | 12-10 ~ 12-12 | 4,014건 전부 추출 (Opus 1,488건, Sonnet 2,526건). 검증 오류 없음. 스택이 빈 공고 24%, `not_engineering` 361건. `extract --limit`으로 나눠 실행 |
| 새 기업 추출 | 12-13 | 이미 수집한 HRMOS 140건, Greenhouse 54건, Lever 65건을 번역까지 추출. Sonnet으로 뽑고, 번역에 한자가 남은 41건만 Opus로 다시 추출. HRMOS의 `other` 3건은 다시 뽑아도 `other`. 수치는 `konogoro-data/QUALITY.md` |
| 스키마 8 | 12-13 | 사업 형태(`engagement`) 항목: 자사 서비스, 수탁, 고객사 상주(SES·파견), 미상. 새 항목만 묻는 `backfill` 명령 추가 (전체 추출의 약 1/8 비용). 4,708건을 Sonnet으로 채움. 수치는 `konogoro-data/QUALITY.md` |
| 사업 형태 표시 | 12-14 | 목록·상세·주간 리포트의 기업 줄에 사업 형태, 상세의 한눈에 보기와 근거 문장, "자사 서비스만" 필터(`?inhouse=1`), 주간 리포트의 새 공고를 사업 형태별로 집계 |
| 화면 정리 | 12-14 | 기업 이름의 株式会社를 표시에서 제외. 동시 게시는 기업 목록의 기업 3건, 그 밖의 기업 10건부터. 공고 목록의 스택 줄은 언어와 프레임워크만(`docs/stack.csv`의 계열), 주간 리포트의 새 공고 표는 필수 스택 칸 제거. "일본어 수준 미기재"로 문구 변경 |
| 출처 확대 3b | 12-15 | Forkwell(2026-07 이후 게시, 362건)과 Japan Dev(2026년 게시, 264건) 수집기 (`full`). 마감 공고가 목록에 남는 출처라, 페이지에서 수집 대상이 아니라고 판정된 공고는 목록에 없는 것으로 보고 마감 처리. TokyoDev는 Cloudflare가 403으로 막아 보류. 실제 수집은 일일 작업에서 시작 |
| Forkwell·Japan Dev 추출 | 12-16 | Forkwell 378건, Japan Dev 264건을 로컬에서 수집하고 Sonnet으로 추출. 번역에 한자·가나가 남은 62건은 Opus로 다시 추출. 스키마의 출처 목록에 두 출처가 빠져 첫 추출이 전부 버려졌고, 수집기와 스키마의 출처가 어긋나면 실패하는 테스트를 추가 |
| 출처 확대 4 | 12-16 | Workable(2곳), HERP(10곳), Talentio(8곳) 수집기. 기간 제한 없이 엔지니어 관련 제목만 수집, 시험 수집에서 약 330건. 제목 거르기에 マネジャー 표기와 テクニカルリード 추가. Talentio 5곳과 CADDi는 보류 |
| Workable·HERP·Talentio 추출 | 12-16 | Workable 52건, HERP 128건, Talentio 152건을 로컬에서 수집하고 Opus로 추출. Workable과 HERP의 공고 번호에 대문자가 있어 ID를 소문자 규칙에 맞춤 |
| Talentio 보류분 | 12-16 | SmartHR, GMO Pepabo, Hatena를 자사 채용 사이트의 목록으로 수집 대상에 추가 (시험 수집 56건). 목록이 여러 장일 때 일부가 비어도 실패로 보지 않게 수정 |
| Sakura Internet | 12-16 | 자사 채용 사이트 수집기. 84건 중 엔지니어 관련 제목 52건 |
| 새 출처 추출과 재추출 | 12-17 | SmartHR·GMO Pepabo·Hatena 56건과 Sakura Internet 52건을 Opus로 추출. Forkwell·Japan Dev의 Sonnet 추출분 580건을 Opus로 다시 추출. 번역에 한자가 남은 공고는 Green을 뺀 전 출처에서 0건 |
| 출처 확대 5 (1) | 12-17 | LINE Yahoo(엔지니어링 69건)와 Recruit(기술직 5건)의 자사 사이트 수집기, axol 수집기로 KDDI(50건). HRMOS에 GREE, Nikkei 추가. 남은 기업의 조사 결과는 `docs/sources.md` |

## 열린 질문

- 변경 이력을 주간 리포트의 "눈에 띄는 변화"에 넣을지
  - `changes.csv`에 실제 기록이 쌓인 뒤 오탐 비율을 보고 결정
- 리포트에 출처별 구성을 밝힐지
  - Green이 들어오면 공고 수가 많은 출처가 집계를 좌우함
- TokyoDev 운영자에게 수집 허락을 구할지
  - Japan Dev에 없는 기업은 10곳, 공고 22건
- SES 기업을 넣을지
  - 한국에서 졸업한 신입 독자를 위한 해외 신입 창구 수집과 함께 판단

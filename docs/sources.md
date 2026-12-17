# 수집 출처와 근거

- 어디서 무엇을 수집하고, 왜 그렇게 공개하는지를 적는 문서
- 방향은 `.claude/BLUEPRINT.md`, 기업별 채용 페이지는 `docs/companies.csv`

## 기업의 채용 페이지

- 채용 시스템별 수집기로 읽고 전문을 번역
- 수집기가 있는 시스템: HRMOS, Greenhouse, Lever, Workable, HERP, Talentio
  - axol과 Recruit 자사 사이트는 수집기만 있고 대상은 없음(보류)
- 자사 사이트에 직접 쓰는 기업은 기업별 수집기: Sakura Internet, LINE Yahoo
- 기업별 채용 시스템은 `docs/companies.csv`의 채용 페이지와 비고
- HRMOS는 회사 이름과 슬러그가 다른 곳이 있음 (CyberAgent는 `cyberagent-group`)
- 기간으로 자르지 않고 열린 공고를 전부 수집
  - 오래 열어 두는 상시 채용 공고가 많아, 날짜로 자르면 그 기업의 현황이 빔
- 엔지니어 관련 공고만 제목으로 거름 (`title_filter`)

### Workable

- robots.txt (12-16): 전부 허용. `Content-Signal`은 검색과 AI 입력을 허용하고 AI 학습을 금지
- 기업 페이지가 읽는 공개 목록 한 번에 본문과 게시일(`published_on`)까지 받음
- 수집 대상: Mercari(140건 중 45건), SmartNews(31건 중 7건)
  - Mercari는 신입·인턴 부서(`New Graduates`)를 제외
- CADDi는 보류: Workable의 28건이 전부 베트남·미국·태국 공고

### HERP

- robots.txt (12-16): `/ref/`, `?viaCareers=`, `/apply`만 금지. 목록과 공고 페이지는 허용
- 기업 페이지 한 장에 열린 공고가 전부 있고, 공고 페이지의 JobPosting에 본문 전체와 `datePosted`
  - `datePosted`가 처음 게시일인지 수정일인지는 미확인
- 수집 대상 10곳, 331건 중 128건
  - DeNA 32, MIXI 21, enechain 19, Ubie 17, Luup 11, UPSIDER 9, atama plus 9, LegalOn 4, Nstock 3, 10X 3

### Talentio

- robots.txt (12-16): 전부 허용
- 모든 기업이 쓰는 목록이 없음
  - Talentio의 목록 페이지(`homes/<번호>`)를 두는 기업과, 자사 채용 사이트에서 공고마다 링크하는 기업으로 나뉨
  - 수집기는 주어진 페이지(`list_urls`)에서 그 기업의 공고 주소를 찾음
  - 여러 장 중 일부는 비어도 되지만, 전부 비면 실패로 처리
- 목록에서 제목을 믿을 수 없어 제목 거르기는 공고 페이지를 연 뒤에 적용
  - 걸러진 공고는 기억해 두고 다시 열지 않음. 거르는 기준을 넓혀도 이미 걸러진 공고는 돌아오지 않음
- 게시일은 JobPosting의 `datePosted`
  - JobPosting을 싣지 않는 기업이 있어(Future, Preferred Networks의 대부분) 그 공고는 게시일 없음
- 수집 대상 11곳, 약 210건
  - Preferred Networks 48, SmartHR 42, Sansan 27, Future 23, Drecom 18, M3 15, Hatena 12, BASE 10, Cookpad 6, Kakao Piccoma 5, GMO Pepabo 2
  - 자사 사이트가 목록인 곳: Sansan(`/recruit/midcareer/jobs/`), Cookpad(`/careers/engineer/`), SmartHR(`/career/`), GMO Pepabo(`/info/career/`), Hatena(직군별 페이지 6장)
  - Hatena는 직군 페이지가 늘면 `list_urls`에 추가해야 함
- Talentio 수집기로 받지 못하는 2곳
  - LayerX: 자사 사이트가 114건을 10건씩 스크립트로 불러오고, 한 장으로 된 목록이나 사이트맵이 없음
  - Sakura Internet: 공고 본문이 자사 사이트에만 있고 Talentio 페이지는 지원 양식뿐. 아래 자사 사이트 수집기로 수집

### 자사 사이트 (Sakura Internet)

- robots.txt (12-16): `/search`만 금지
- 목록은 `/recruit/midcareer/` 한 장, 공고는 `/recruit/midcareer/<번호>/`
- 84건 중 엔지니어 관련 제목 52건
- 게시일은 JobPosting의 `datePosted`
  - 52건이 전부 2026년이라 처음 게시일이 아니라 수정일일 가능성이 있음

### 자사 사이트 (LINE Yahoo)

- robots.txt (12-17): 요청에 403. 금지 규칙을 읽을 수 없어 제한 없음으로 처리하고, 목록과 공고 페이지는 정상 응답
- 목록은 `/ja/recruit/career/job-categories/` 한 장에 118건, 분류와 태그가 함께 있음
- 분류가 `エンジニアリング`인 69건만 수집
- 페이지에 날짜가 없어 게시일 없음

### 자사 사이트 (Recruit) - 보류

- 보류 (12-17): GitHub Actions에서의 목록 요청에 403. 로컬에서는 정상
  - 일일 작업이 읽지 못하는 곳은 수집하지 않음. 주소를 바꾸거나 브라우저인 척하는 것은 차단 우회
  - 5건뿐이라 손으로 수집할 가치가 낮음. 수집했던 5건은 삭제

- robots.txt (12-17): `/wp-*`만 금지
- 목록은 직종별(`/position/job-<번호>/`)이고 20건씩 나뉨. 전체 26건
- テクノロジー職(`job-200`) 5건만 수집
  - 한 공고가 여러 자리를 묶은 모집
- 페이지에 날짜가 없어 게시일 없음

### axol - 보류

- 보류 (12-17): KDDI의 목록 요청이 GitHub Actions에서 403. 사유와 기준은 Recruit와 같음
  - 수집했던 50건은 삭제

- robots.txt (12-17): 없음(404)
- 기업의 목록 한 장(`job.axol.jp/<경로>/job/list`)에 열린 공고가 분류별로 전부 있음
- 공고 페이지는 항목 이름과 값의 나열. 날짜가 없어 게시일 없음
- 조사한 기업: KDDI(`hy/c/kddi`). 115건 중 기술 관련 분류 11개의 50건
- Denso는 같은 경로 규칙으로는 없음(404). 주소 미확인

### 남은 기업 (12-17 조사)

- HRMOS: GREE와 Nikkei는 추가(엔지니어 공고 각 1건)
  - kubell, DMM, Gunosy, Classi, NTT docomo는 HRMOS에 공고가 없거나 신입뿐
  - Panasonic은 527건 중 제목 조건 통과가 179건이지만 대부분 가전 설계·제조 직무. 제조사용 제목 조건이 필요해 보류
- Rakuten(Workday): robots.txt 요청에 429와 차단 화면. 더 요청하지 않고 보류
- CADDi: Workable의 28건이 전부 해외 공고. 일본 공고의 위치 미확인

## 구인 사이트

- robots.txt가 허용하는 범위를 최대한 읽고, 약관에 따라 공개 수준을 나눔
  - 약관은 12-10에 확인
- 금지 조항 없음 (`full`, 번역 공개): Forkwell, TokyoDev, Japan Dev
  - TokyoDev와 Japan Dev는 이용약관 자체가 없음
- 복제·번역 금지 (`facts`): Green, Wantedly, paiza, doda, マイナビ転職, type
  - 공개하는 것: 원문 제목, 추출한 값, 원문 링크
  - 공개하지 않는 것: 번역문, 원문 인용 문장
  - 추출한 값은 필터와 리포트 집계에 그대로 사용
  - Wantedly는 크롤을 robots.txt 범위에서만 조건부로 허용하고 스크레이핑은 금지
- 제외: Findy(스크레이핑 명시 금지), BizReach(수집형 사이트를 robots.txt로 차단), LinkedIn(robots.txt 전체 금지)
- 출처의 공개 수준은 `collector/konogoro_collector/sources/disclosure.py`에 등록
- 구인 사이트의 공고는 `companies.csv`에 없는 회사도 회사 이름만으로 공개

### Green

- 규모 (12-10): 사이트맵에 공고 27,184건. 사이트의 엔지니어 분류로는 14,694건, 2,806개 기업
- 수집 범위: 직종 분류 190(エンジニア・技術職（システム/ネットワーク）)이면서 2026-07-01 이후에 올라온 공고
  - 사이트맵에 제목과 날짜가 없어 공고 페이지를 열어야 판정됨
  - 범위 밖으로 판정된 공고는 기억해 두고 다시 열지 않음
  - 공고 번호가 시간순이라 322500번 이상만 확인 (8,185건)
- 게시일은 Green의 갱신일(`renewedAtTimestamp`)
  - 처음 올린 날이 아니라 마지막으로 다시 올린 날
- 수집한 공고는 7일에 한 번만 다시 받음. 마감은 매일 사이트맵으로 판정

### Forkwell

- 규모 (12-15): 사이트맵에 공고 14,586건, 1,651개 기업. 마감 공고가 그대로 남아 있어 대부분이 마감
- 수집 범위: 2026-07-01 이후에 처음 게시된 열린 공고 (362건). Green과 같은 기간
  - 공고 번호가 시간순이라 35900번 이상만 확인. 7월 1일의 첫 번호는 35932번
  - 2026-01 이후로는 열린 공고 613건, 2026-09 이후로는 214건
  - 새 공고는 한 달에 60 ~ 140건
- 공고 내용은 화면이 읽는 JSON(`/api/v1/jobs/<번호>`)에서 얻음
  - 페이지 HTML에는 소개 본문만 있고 응모 자격과 기술 태그가 없음
  - robots.txt가 막지 않고 로그인이 필요 없음
- 게시일은 `published_at`. 고쳐도 바뀌지 않는 처음 게시일
- 마감은 JSON의 `state`로 판정
  - 마감이거나 범위 밖인 공고는 기억해 두고 다시 열지 않으며, 목록에 없는 것으로 보고 마감 처리
- 사이트맵은 gzip 파일이라 HTTP 클라이언트가 풀어서 읽음

### Japan Dev

- 규모 (12-15): 사이트맵에 공고 278건, 71개 기업. 열린 공고 276건
- 수집 범위: 2026-01-01 이후에 게시된 열린 공고 (264건)
  - 수가 적어 다른 새 출처처럼 2026-09로 자르지 않음. 2026-09 이후 게시분은 138건
- 게시일은 JobPosting의 `datePosted`
  - 화면에 보이는 날짜는 마지막으로 고친 날
- 마감 공고는 사이트맵에 남고 페이지에만 마감 고지가 붙음
  - 고지가 있는 공고는 목록에 없는 것으로 보고 마감 처리

### TokyoDev (보류)

- 규모 (12-15): 사이트맵에 공고 139건, 43개 기업
- robots.txt는 공고 페이지를 허용하지만 Cloudflare의 봇 확인이 403으로 막음
  - 우회하지 않음. 운영자의 허락을 받기 전에는 수집하지 않음
- Japan Dev와 겹침: 기업 43곳 중 33곳, 그 기업들의 공고가 139건 중 117건

## 관련 법

- 일본 직업안정법: 수집형 구인 사이트는 `募集情報等提供`에 해당
  - 구직자 정보(메일 주소, 열람 이력)를 모아 구인 정보 제공에 쓰면 신고 대상
  - 메일 구독 기능을 넣으면 해당할 수 있음. RSS는 해당 없음
  - 정보의 주기적 갱신, 시점 표시, 정정·삭제 요청 대응이 의무

## 그 밖의 방침

- 출처가 겹쳐 생기는 중복은 `tidy` 단계에서 처리
- 주간 신규 집계가 구인 사이트의 재게시로 흐려지는지는 실제로 생기면 대응
- 에이전트를 통한 비공개 구인은 수집 대상이 아님
- `companies.csv`의 원격 근무 열은 비워 두되 유지 (화면이 "회사 기준"으로 쓰는 값)
- 한국에서 졸업한 신입도 독자로 봄
  - 일본 대학 졸업자 대상의 新卒 공채와 인턴은 제외

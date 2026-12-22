# このごろ (konogoro)

- 일본 취업을 준비하는 한국 개발자 대상의 채용 트렌드 리포트 서비스
- 일본 기업의 채용 공고를 수집해 한국어로 정리하고, 주간·월간·분기 리포트로 흐름을 보여줌
- 도메인은 konogoro.com이고 전면 무료 서비스

## 저장소

| 저장소 | 공개 | 내용 |
| --- | --- | --- |
| `konogoro` (이 저장소) | Public | 수집기, 웹, 인프라 코드 |
| `konogoro-data` | Private | 공고 원문, 추출 결과, 공개용 JSON |

이 저장소는 공개이므로, 아래는 절대 커밋하지 말 것

- 공고 원문과 추출 결과. 전부 `konogoro-data`에 위치
- API 키와 토큰, GitHub Actions의 비밀 값이나 로컬 `.env`에만 위치

## 구조

```
schema/      공고 항목 정의 (JSON Schema). 수집기와 웹이 활용
collector/   수집, 추출, 번역 (Python)
web/         사이트 (Next.js 정적 내보내기)
infra/       Pulumi
docs/        정의서와 기업 목록
```

`konogoro-data`의 구조는 다음과 같다.

```
raw/<source>/<source_id>.txt      수집한 원문
jobs/<job_id>.json                추출 결과와 번역
articles/<월>.json                많이 읽힌 글의 주소, 제목, 북마크 수
article_titles.json               리포트에 실릴 글의 제목 번역 (원문 제목이 바뀌면 다시 번역)
published/jobs.json               공개용 목록 (필터와 집계에 쓰는 항목)
published/jobs/<job_id>.json      공개용 상세 (원문 없음, 마감 공고는 번역 본문 없음)
published/reports/weekly/<월요일>.json   주간 리포트의 집계 (끝난 주마다 하나)
published/reports/monthly/<월>.json      월간 리포트의 집계와 글 (글이 있는 끝난 달마다 하나)
reports/monthly/<월>.json                월간 리포트의 글 (초안을 사람이 검수)
duplicates.csv                    같은 공고의 다른 언어판 (사람이 확인한 짝)
aliases.csv                       표기 통일표 (공고에 적힌 표기 → 저장하는 이름)
changes.csv                       연봉·일본어 요건의 변경 기록 (추출이 덧붙이고, 오탐은 사람이 삭제)
```

SQLite는 사용하지 않고, 집계가 필요하면 JSON에서 만들어 사용

## 참고 문서

- `docs/schema.md`: 추출 항목 정의서 - 필드, 허용 값, 분류 기준, 번역 규칙이 담김
- `docs/companies.csv`: 수집 대상 기업 후보 92곳
- `docs/sources.md`: 수집 출처와 근거 - 출처별 약관, 공개 수준, 관련 법
- `docs/excluded_sites.csv`: 많이 읽힌 글에서 빼는 사이트 - 뉴스 매체와 글이 아닌 페이지
- `docs/stack.csv`: 기술 사전 - 계열, 표기, 같은 기술의 다른 표기이며 추출 프롬프트에 포함

## 수집 원칙

- robots.txt를 따름
- 요청 사이에 간격을 둬서, 한 출처에 초당 한 번을 넘기지 않도록
  - robots.txt의 `Crawl-delay`가 더 길면 그 간격을 따름
- User-Agent에 서비스 이름과 연락처 기입
- 로그인이 필요한 페이지는 수집하지 않음
- 공고 목록은 기업 페이지나 사이트맵에서 얻고 검색 결과는 사용하지 않음
- 원문은 저장만 하고 비공개, 사이트에는 항목별 번역과 원문 링크만 삽입
- 많이 읽힌 글은 하테나 북마크의 인기 글 목록에서만 읽고, 글의 본문은 받지 않음
  - 리포트에는 제목과 링크만 싣고 북마크 수는 공개하지 않음

## 추출 원칙

- 값을 알 수 없으면 추측하지 않고 `unknown`으로 둠
- 일본어 요건, 비자 관련 문장은 원문을 그대로 함께 저장
- 기술 이름은 기술 사전의 표기로 통일
  - 사전에 없으면 `new_requirements`에 원문을 남김
- 원문과 추출 결과를 분리해 저장
  - 분류 기준이 바뀌면 원문에서 다시 뽑을 수 있어야 함

## 리포트 원칙

- 신규 공고는 공고의 게시일(`posted_at`)로 집계
  - 게시일이 없으면 수집기가 처음 본 날(`first_seen_at`)로 집계
  - 수집 범위가 바뀐 뒤 처음 잡힌 공고(`baseline`)는 `first_seen_at`으로 세지 않음
  - 본문이 그대로인 채 게시일만 새로 바뀐 공고는 처음 게시일을 유지
    - 기업이 공고를 그대로 다시 저장하면 게시일이 오늘로 바뀌어, 따르면 오래된 공고가 신규로 집계됨
- 열려 있는 공고 전체의 현황과 최근 게시 공고의 흐름을 구분해 표시
  - 몇 년째 열려 있는 공고가 많아, 섞으면 최신 경향이 흐려짐
- 주간 리포트는 일본 시간 월요일부터 일요일까지이고, `publish`가 끝난 주를 매번 다시 집계
- 월간 리포트는 숫자와 글로 나뉨
  - 숫자는 `publish`가 끝난 달을 매번 다시 집계
  - 글은 `draft-monthly`가 숫자를 보고 초안을 쓰고, 사람이 검수해 `konogoro-data`에 저장
  - 초안에는 그 달에 많이 읽힌 글의 후보 10건(`articles`)이 함께 들어가고, 검수 때 5건 안팎만 남김
  - 글이 없는 달은 발행하지 않음
- 목록에서 사라진 공고는 마감으로 기록
  - 공고가 열려 있던 기간과 열린 공고 수의 추이에 활용

## 진행

- 방향과 단계 순서는 `.claude/BLUEPRINT.md`, 현재 상태는 `.claude/PROGRESS.md`
- 한 번에 한 단계만 진행하고, 끝나면 `PROGRESS.md`를 갱신
- 품질 검수는 별도 세션에서 진행
  - 개발 중 발견한 오분류는 고치지 않고 `konogoro-data/QUALITY.md`에 기록

## 지금은 만들지 않는 것

- 중복의 자동 판정 (출처가 하나일 때는 필요 없음)
  - 일·영 두 판으로 올라온 공고는 사람이 확인한 짝(`konogoro-data/duplicates.csv`)만 `publish`가 하나로 공개

## 기술 선택

- Python은 `uv`로 관리
- 웹은 `pnpm`으로 관리하고, `web/`에서 `pnpm dev`와 `pnpm build` 실행
  - 빌드 시점에 `konogoro-data/published`를 읽고, 위치는 `KONOGORO_DATA_DIR`로 변경
  - `app/`의 페이지는 조립만 하고, 화면 조각은 `components/<페이지>/`에 위치
  - Next.js 16은 이전 판과 규칙이 다르므로, 코드를 쓰기 전에 `web/node_modules/next/dist/docs/`의 해당 문서 확인
- 수집과 배포는 GitHub Actions에서 매일 실행 (`.github/workflows/daily.yml`)
  - 일본 시간 6시 30분에 Cloudflare Worker(`infra/wake.js`)가 시작시킴. GitHub의 예약은 몇 시간씩 늦어 쓰지 않음
  - `collect` 작업이 많이 읽힌 글(`collect-articles`)과 원문을 수집하고, 이어서 `deploy` 작업이 `publish`, 빌드, 업로드를 처리
  - 모델을 쓰지 않으므로 API 키가 필요 없음
  - 수집 코드는 Actions 전용 기능에 의존하지 않는 일반 스크립트로 구성
- 추출과 번역은 로컬에서 Claude Code CLI로 실행하고, 구조화 출력으로 받음
  - Anthropic API는 쓰지 않고 구독으로 처리
  - 모델은 Opus가 기본이고, 바꿀 때는 `--model`로 지정
  - Sonnet 이상만 사용. Haiku와 로컬 모델은 직군 분류가 흔들려 쓰지 않음
  - 실패한 공고는 건너뛰고, 다시 실행하면 그 공고만 재시도
  - 추출이 끝나면 뒷손질(`tidy`)이 이어서 실행되어 `aliases.csv`의 표기 통일을 적용
  - 이어서 `translate-titles`가 주간 리포트에 실릴 글의 제목을 번역 (주마다 상위 5건)
  - 주 1회는 반드시 실행하고, 처리 안 된 공고가 쌓이면 수시로 실행
  - 스키마에 항목만 늘었을 때는 `backfill`이 새 항목만 물어 기존 추출 결과에 채움
    - 기본 모델은 Sonnet이고, 번역과 나머지 값은 그대로 유지
- 호스팅은 Cloudflare Pages이고, 프로젝트와 도메인 연결은 `infra/`의 Pulumi로 관리
  - `pulumi up`은 로컬에서 직접 실행하고 Actions에 넣지 않음

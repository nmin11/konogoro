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
published/                        웹이 읽는 공개용 JSON (원문 없음)
```

SQLite는 사용하지 않고, 집계가 필요하면 JSON에서 만들어 사용

## 참고 문서

- `docs/schema.md`: 추출 항목 정의서 - 필드, 허용 값, 분류 기준, 번역 규칙이 담김
- `docs/companies.csv`: 수집 대상 기업 후보 92곳

## 수집 원칙

- robots.txt를 따름
- 요청 사이에 간격을 둬서, 한 출처에 초당 한 번을 넘기지 않도록
- User-Agent에 서비스 이름과 연락처 기입
- 로그인이 필요한 페이지는 수집하지 않음
- 공고 목록은 기업 페이지나 사이트맵에서 얻고 검색 결과는 사용하지 않음
- 원문은 저장만 하고 비공개, 사이트에는 항목별 번역과 원문 링크만 삽입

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
- 열려 있는 공고 전체의 현황과 최근 게시 공고의 흐름을 구분해 표시
  - 몇 년째 열려 있는 공고가 많아, 섞으면 최신 경향이 흐려짐
- 목록에서 사라진 공고는 마감으로 기록
  - 공고가 열려 있던 기간과 열린 공고 수의 추이에 활용

## 첫 목표

제한된 범위에서 한 줄기를 끝까지 생성

1. `schema/job.schema.json`을 `docs/schema.md`대로 작성
2. HRMOS 수집기 생성, 대상은 ZOZO (`hrmos.co/pages/zozo/jobs`)와 Money Forward (`hrmos.co/pages/moneyforward/jobs`)
3. 개발 직군 공고의 원문을 `konogoro-data/raw/`에 저장
4. 공고 20건을 추출하고 번역해 `konogoro-data/jobs/`에 저장
5. 결과를 사람이 원문과 대조할 수 있게, 공고별로 원문과 추출 결과를 나란히 보여주는 검수용 출력 생성

5번까지 끝나면 멈추고 결과를 검토한다. 정의서는 이 검토를 거쳐 한 번 수정될 예정이다.

## 지금은 만들지 않는 것

- Pulumi와 배포
- 웹사이트
- 중복 제거 (출처가 하나일 때는 필요 없음)
- 블로그 수집
- 리포트 생성
- HERP, Greenhouse, Workable, 채용 플랫폼 수집기

## 기술 선택

- Python은 `uv`로 관리
- 수집은 GitHub Actions의 일일 예약으로 실행 (`.github/workflows/collect.yml`)
  - 모델을 쓰지 않으므로 API 키가 필요 없음
  - 수집 코드는 Actions 전용 기능에 의존하지 않는 일반 스크립트로 구성
- 추출과 번역은 로컬에서 Claude Code CLI로 실행하고, 구조화 출력으로 받음
  - Anthropic API는 쓰지 않고 구독으로 처리
  - 모델은 Opus를 사용하고, 바꿀 때는 `--model`로 지정
  - 실패한 공고는 건너뛰고, 다시 실행하면 그 공고만 재시도
  - 주 1회는 반드시 실행하고, 처리 안 된 공고가 쌓이면 수시로 실행

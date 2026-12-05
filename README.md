# VCSC Lab · GitHub Pages

중앙대학교 국제물류학과 Value Creation in Supply Chain Lab의 정적 웹사이트입니다. 원본 Google Sites의 영문·국문 자료를 옮겼으며, People의 Professor / Researcher / Alumni, Seminar/Event의 2026 summer seminar, Projects, Research, References를 제공합니다. Contact와 Media를 별도 메뉴로 추가했습니다. 새 방학 세미나인 **27winter**는 일정과 자료를 입력할 수 있는 페이지로 준비했습니다.

## 로컬 미리보기

Python 3.12 이상을 권장합니다. 외부 패키지는 필요하지 않습니다. 압축을 풀고 이 파일이 있는 폴더에서 실행합니다. Windows에서 `python`이 등록되지 않았다면 설치한 Python의 경로 또는 `py -3.12`를 사용합니다.

```bash
python scripts/build.py
python scripts/check_site.py
python -m unittest discover -s tests
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

브라우저에서 [홈](http://127.0.0.1:8000/) 또는 [27winter](http://127.0.0.1:8000/seminarevent/27winter/)를 엽니다. 생성된 `dist/index.html`은 브라우저에서 파일로 직접 열어도 메뉴를 탐색할 수 있습니다. `--base-url`을 주면 배포 도메인 기준 canonical, Open Graph URL, 사이트맵과 robots.txt를 생성합니다.

## GitHub Pages 배포

1. 업로드 ZIP을 풀고, `README.md`가 보이는 폴더의 **내용 전체**를 저장소의 기본 브랜치인 `main`에 올립니다. GitHub 웹에서 **Add file → Upload files**를 사용할 수 있습니다. 업로드 후 저장소 최상위에 `.github`, `assets`, `data`, `scripts`, `tests`, `README.md`가 있는지 확인합니다. `dist`는 GitHub에서 생성합니다.
2. 저장소의 **Settings → Pages → Build and deployment → Source**에서 **GitHub Actions**를 선택합니다. GitHub Free의 Pages는 공개 저장소를 지원합니다. [GitHub Pages 설정 공식 문서](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
3. **Actions → Build and deploy GitHub Pages → Run workflow**에서 `main`으로 첫 배포를 실행합니다. 이후 `main` 갱신 시 자동 배포됩니다. PR에서는 빌드 및 검증만 실행됩니다.
4. 배포된 주소에서 홈·People·Research·Media·27winter를 확인합니다. 사이트 주소는 **Settings → Pages** 또는 배포 작업의 환경 링크에서 볼 수 있습니다. GitHub가 제공하는 Pages 기본 URL을 워크플로가 빌드에 전달합니다.

웹 업로드에서 숨김 폴더가 빠지는 경우, ZIP을 푼 폴더에서 아래 Git 명령을 사용할 수 있습니다. 새 빈 GitHub 저장소에 최초 업로드하는 경우의 예시이며 `OWNER/REPOSITORY`는 실제 저장소 주소로 바꿉니다. 기존 저장소를 사용한다면 해당 저장소의 로컬 복제본에 ZIP 내용을 넣고 평소 커밋·PR 절차를 따릅니다.

```powershell
git init -b main
git add .
git commit -m "Add VCSC Lab website"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

[GitHub Pages 워크플로 공식 문서](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

## 콘텐츠 편집

| 파일 | 편집 내용 |
| --- | --- |
| `data/content.json` | 원본 페이지의 본문, 연구원 프로필, 기관·학회 링크. 본문은 편집용 HTML 조각입니다. |
| `data/researchers.json` | 현직·졸업 연구원과 교수 식별자. 이 파일은 후보 수집과 공동저자 검증에 사용합니다. |
| `data/publications.json` | 게시할 논문과 원본 인용문, DOI, 출처, 확인된 연구실 공저자. |
| `data/news.json` | 게시할 기사 제목, 출처명과 원문 URL, 날짜, 분류. |
| `data/news-sources.json` | 공식 RSS/Atom 피드, 허용 도메인, 검색어, 활성화 여부. |
| `data/seminars.json` | 학기별 세미나 페이지와 발표 목록. |
| `data/conference-presentations.json` | Seminar/Event에 표시되는 학생 학회 발표와 확인 출처. |
| `data/rejected.json` | 다시 검토할 필요가 없는 후보의 ID 배열. |
| `data/asset-sources.json` | 이관 이미지의 원본 페이지와 파일 크기. |

### 연구원 추가 및 공동저술 확인

`researchers.json`에 고유 키를 만들고 `name`, `role`(`pi`, `current`, `alumni`), `source_url`, `aliases`, `orcid`, `openalex`, `identity_evidence`를 기록합니다. 사이트에도 프로필을 표시하려면 `content.json`의 해당 People 페이지에 프로필 블록을 추가합니다. 졸업 시 역할을 `alumni`로 갱신하고 기존 키를 유지합니다.

식별자는 논문 원문·소속이 맞는 공식 프로필·ORCID 공개 링크 등을 대조한 뒤 추가합니다. 확인 전에는 `null`을 유지합니다. 알려진 한글·영문 저자 표기만 `aliases`에 저장합니다. 동명이인 오탐을 줄이기 위해 이름 일치는 검토 힌트로만 사용합니다. 두 명 이상의 연구실 저자 중 현직 또는 졸업 연구원이 포함되면 공동저술 후보로 표시합니다. 아직 식별자가 확인되지 않은 저자는 출판사·학술지·KCI 등 공개 저자 목록으로 확인하고 승인 근거를 기록합니다.

초기 데이터에는 최동현 교수의 [ORCID](https://orcid.org/0000-0003-1976-6754)와 [OpenAlex](https://openalex.org/A5060400896), [정재휴](https://openalex.org/A5164402399)·[허재원](https://openalex.org/A5137794880)·[김준희](https://openalex.org/A5164439849)의 OpenAlex ID를 수록했습니다. 공동저술 논문과 공개 프로필의 이름·소속을 대조했으며, 개인별 근거는 `researchers.json`에 있습니다. 나머지 연구원의 식별자는 확인되는 대로 추가할 수 있습니다. DOI가 확인되지 않은 논문은 원 인용문과 출처를 유지합니다. 원본의 `Forthcoming` 표기는 출판사에서 정식 게재를 확인할 때까지 유지합니다.

### 방학 세미나

`seminars.json`에 `slug`(예: `27summer`), `title`, `date_label`, `sessions`를 넣고 다시 빌드하면 목록과 독립 페이지가 함께 생성됩니다. **27winter**는 `date_label`이 `일정 미정`이며 `sessions`가 비어 있습니다. 확정 후 다음 구조로 실제 값을 입력합니다.

```json
{
  "slug": "27winter",
  "title": "27winter",
  "date_label": "일정 미정",
  "sessions": []
}
```

발표별로 `sessions` 배열에 `title`을 추가하고, 공개할 정보가 있으면 `date`(YYYY-MM-DD), `speaker`, `location`을 입력합니다. `materials` 배열에는 공개 링크마다 `label`과 HTTPS `url`을 등록할 수 있습니다. 학생 신상 정보나 비공개 파일은 원본과 공개 권한을 확인한 뒤 등록합니다.

외부 학회 발표는 `conference-presentations.json`에 학회명, 발표 제목, 기록에서 확인한 참여자, 발표 날짜, 출처를 추가합니다. 정확한 날짜는 YYYY-MM-DD를, 월까지만 확인되면 YYYY-MM을 사용합니다. 공개 링크가 없는 프로그램북은 `source_label`에 자료명과 쪽수를 기록합니다.

## 월간 후보 수집 및 발행

- **수집**은 매월 1일 오전 9시 한국시간에 예약됩니다. UTC cron은 `0 0 1 * *`입니다. 예약은 저장소 기본 브랜치에서 동작하며 GitHub 처리에 따라 지연될 수 있습니다. **Actions → Monthly candidate collection → Run workflow**에서도 실행할 수 있습니다.
- **논문**은 검증된 식별자로 OpenAlex 및 Crossref 저널 논문 메타데이터를 조회합니다. 기본 최근 120일을 겹쳐 조회하며 필요한 경우 수동 실행에서 시작일을 지정합니다. 정규화 DOI와 제목·연도를 기준으로 중복을 점검하고 출처별 저자 ID 및 소속 근거를 후보에 남깁니다. OpenAlex 제한이 있는 경우 저장소의 Actions secret에 선택적으로 `OPENALEX_API_KEY`를 설정합니다.
- **기사**는 공식 허용 피드에서 제목·링크·날짜를 읽고 제목·요약에서 연구실명이나 연구주제 용어를 찾습니다. GOV.UK의 공개 Freight Atom 피드를 연구주제 후보로 사용할 수 있습니다. 원본 References에 연결된 국토교통부는 공식 RSS 안내를 확인했으나 현재 테스트에서 리디렉션이 반복되어 비활성화했습니다. KOCHAM은 확인된 기존 링크를 보존했고 자동 수집용 공식 피드는 확인하지 못했습니다. 기존 Google 뉴스 검색 링크는 References에 보존했습니다.
- **검토** 후 발행합니다. 수집 작업의 `monthly-content-candidates` 아티팩트는 검토용이며 저장소 데이터나 Pages에 자동 반영되지 않습니다. API 또는 활성 피드 하나라도 실패하면 수집 작업이 실패하고 기존 발행 데이터와 기존 후보 파일을 그대로 둡니다. 실행 로그에서 출처 상태를 확인할 수 있습니다.

### 후보를 실제 페이지에 싣는 절차

1. Actions 실행에서 `monthly-content-candidates`를 내려받아 `candidates.json`을 확인합니다. 새 브랜치에서 작업합니다.
2. 논문은 원문 저자 목록과 연구실 소속 이력을 대조합니다. 기사도 원문에서 날짜와 관련성을 확인합니다. Atom의 `date_basis: "updated"`인 경우 실제 발행일을 확인해 승인 파일에 입력합니다. 외부 주제 기사는 `topic`, 연구실 직접 보도는 `lab`을 선택합니다.
3. 후보 ID를 키로 하는 승인 JSON을 만듭니다. 논문 결정에 `members`(확인된 연구실 저자 키 배열), `evidence_url`을 기록합니다. 미검증 식별자의 저자를 포함하면 `coauthor_note`에 저자·소속의 확인 경위를 적습니다. 기사 결정에는 `category`, `evidence_url`, 필요 시 `date`를 기록합니다. 승인 파일은 후보 목록에서 실제 확인한 레코드만 포함합니다.
4. 아래 명령으로 필요한 데이터셋을 갱신하고, 변경된 `data/publications.json` 또는 `data/news.json`을 포함해 PR을 엽니다. 빌드 검사와 리뷰 후 `main`으로 병합되면 발행됩니다. 정정이나 DOI가 뒤늦게 확인된 경우 기존 레코드를 직접 편집하고 검증합니다.

```bash
python scripts/approve.py publications review/candidates.json review/approve-papers.json
python scripts/approve.py news review/candidates.json review/approve-news.json
python scripts/build.py
python scripts/check_site.py
```

직접 등록하는 논문·기사도 `approval: "reviewed"`와 출처 근거를 입력합니다. 중복 DOI, 중복 기사 링크·제목/날짜, 잘못된 URL·날짜·ID는 빌드를 실패시킵니다. KCI의 국내 논문과 피드에 없는 기사 등은 공개 원문을 확인해 수동으로 추가할 수 있습니다.

[Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [OpenAlex API](https://help.openalex.org/api/) · [국토교통부 RSS 안내](https://www.molit.go.kr/USR/p_etc_rsssvc/m_123/ers.jsp) · [GOV.UK Freight Atom](https://www.gov.uk/search/news-and-communications.atom?keywords=freight)

## 이관 및 운영 상태

- [Google Sites Home](https://sites.google.com/view/scmda/home)의 공개 탐색 경로 9개를 확인했습니다. 공개 페이지 내 이미지 10개를 확보해 WebP로 저장했습니다. 홈의 원본 버튼 이미지는 동일한 라벨의 텍스트 링크로 구현했습니다. 기존 프로젝트의 공급망 네트워크 그림을 홈에 함께 배치했습니다. 일부 연구원 프로필의 빈 필드, 원문에 가려진 자료나 비공개 파일은 추가하지 않았습니다.
- References의 2016년 물류의 날 링크는 외부 사이트에서 리디렉션이 반복되어 발행일을 확인하지 못했습니다. 원본 라벨과 링크, 연도를 보존했습니다. KOCHAM의 2017년 링크는 원문 게시일을 확인했습니다.
- 이 패키지에는 GitHub Pages 배포 및 월간 수집 워크플로가 포함되어 있습니다. 아직 GitHub 저장소 생성·푸시·공개, Pages 활성화 또는 예약 실행 등록은 수행하지 않았습니다.

# 로고스 데일리 (LOGOS DAILY) — 평생 월별 아카이브 & 35개 글로벌 신학·세계교회 자동화 패키지

## 평생 사용 가능한 설계 핵심
1. **월별 자동 분할 저장 (`data/YYYY-MM.json` + `data/manifest.json`)**:
   - 매일 수집되는 기사는 해당 월 파일(`data/2026-12.json`, `data/2027-01.json` ...)에 영구 누적됩니다.
   - 웹사이트 접속 시 **항상 최신 달 파일 1개만 먼저 불러오므로**, 10년 뒤 수만 편의 기사가 쌓여도 첫 화면 로딩이 1초 이내로 유지됩니다.
   - 상단의 **월별 아카이브 선택기**에서 과거 달을 선택하거나 전체 아카이브를 필요할 때만 불러올 수 있습니다.
2. **35개 글로벌 신학 · 성서학 · 세계교회 · 정치신학 · 한국 · 중국 매체 연동**:
   - **조직·현대신학(8):** First Things, The Gospel Coalition, Mere Orthodoxy, Desiring God, Ligonier, 9Marks, Theology Matters, Mockingbird
   - **성서학(6):** Themelios, BibleProject, Biblical Archaeology Society, Working Preacher, Bible Gateway, Ancient Jew Review
   - **세계교회 뉴스(10):** WCC(세계교회협의회), Christianity Today, Christian Daily International, RNS, Vatican News, Anglican Communion News, ICC, NCR, America Magazine, The Christian Century
   - **정치신학(4):** Political Theology Network, The Revealer(NYU), Comment Magazine, Plough Quarterly
   - **중국 교회(4):** ChinaSource, China Partnership, Bitter Winter, UCA News
   - **한국 교회·신학(3):** 기독일보, 크리스천투데이, 뉴스앤조이

## 5분 설치 방법
1. GitHub에서 새 저장소(`logos-daily`)를 만들고 이 압축 파일 안의 모든 파일(`index.html`, `data/`, `scripts/`, `.github/`)을 올립니다.
2. GitHub 저장소의 **Actions** 탭 → **Daily Theology & World Church Monthly Archive Update** → **Run workflow**를 눌러 첫 수집을 실행합니다. (이후 매일 아침 6시 자동 실행)
3. Netlify(`leelibrar`)의 **Project configuration → Build & deploy → Link repository**에서 GitHub 저장소를 연결합니다.

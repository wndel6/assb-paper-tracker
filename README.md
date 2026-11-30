# ASSB Paper Tracker

황화물계 전고체 배터리(ASSB) 중심의 논문 모니터링 웹사이트입니다.

## 주요 기능
- 전체 ASSB, 황화물계, 양극·복합체, 계면·저항, 전극 제조·바인더, 음극·리튬 금속 카테고리
- 최근 5년 논문 메타데이터 수집(OpenAlex)
- 제목·저널·저자·초록 검색, 기간 필터, 브라우저별 저장 논문
- GitHub Actions를 통한 매일 자동 수집(한국시간 오전 7시 예정)

## 최초 배포 방법
1. 저장소 **Settings → Pages**로 이동합니다.
2. **Build and deployment**에서 **Deploy from a branch**를 선택합니다.
3. Branch는 **main**, Folder는 **/(root)**로 설정하고 **Save**를 누릅니다.
4. **Actions** 탭에서 **Daily ASSB paper harvest** 워크플로를 선택합니다.
5. **Run workflow**를 눌러 최초 논문 수집을 실행합니다.
6. 실행이 완료되면 아래 주소에서 사이트를 확인합니다.

https://wndel6.github.io/assb-paper-tracker/

## 자동 수집
- 워크플로 파일: `.github/workflows/daily-harvest.yml`
- 실행 시각: 매일 22:00 UTC (한국시간 07:00)
- 데이터 파일: `data/papers.json`
- 수집 스크립트: `scripts/fetch_papers.py`
- 데이터 출처: OpenAlex API

워크플로가 데이터를 커밋하려면 저장소의 **Settings → Actions → General → Workflow permissions**에서 **Read and write permissions**를 허용해야 할 수 있습니다.

## 유의사항
OpenAlex 색인과 검색어에 따라 수집 결과가 달라질 수 있으며 모든 신규 논문을 보장하지 않습니다. 표시되는 논문 메타데이터와 초록은 OpenAlex 제공 정보이며, 원문 접근 가능 여부는 각 출판사의 정책을 따릅니다. 저장 논문은 해당 브라우저의 localStorage에 저장됩니다.

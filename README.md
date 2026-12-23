# 대한민국 여행지도

다녀온 시군구를 색칠하고, 여행을 계획하고 기록하는 개인용 웹앱이에요.

- 떠나기 전: 날짜별 일정, 준비물, 예산과 쓴 돈, 날씨, 그 기간의 축제
- 다녀온 뒤: 사진, 일정, 소감, 경비 기록과 앨범, 공유 이미지
- 한눈에: 올해 열두 달, 지역별로 다녀온 곳

- 기록과 사진은 이 앱을 연 휴대폰(브라우저) 안에만 저장돼요. 저장소에는 개인 기록이 들어가지 않아요.
- 홈 화면에 추가하면 앱처럼 열리고, 인터넷 없이도 열려요.
- "백업 파일 내보내기 / 가져오기"로 claude.ai 지도와 기록을 주고받을 수 있어요.

시군구 경계: [southkorea-maps](https://github.com/southkorea/southkorea-maps) (통계청 2013) 자료를 기초자치단체 229곳으로 합쳐 사용.

## 날씨

출발 보름 전부터 여행 일정에 [Open-Meteo](https://open-meteo.com/) 예보(CC BY 4.0)를 보여줘요. 여행할 시군구의 가운데 좌표만 보내요. 무료 이용은 비상업용에 한해요.

## 지역 축제

지도 화면의 "축제" 탭과 지도 위 주황 마름모 핀은 한국관광공사 TourAPI(공공데이터포털) 행사 정보예요.
`.github/workflows/festivals.yml`이 매일 새벽 5시(한국 시간)에 `scripts/fetch_festivals.py`로 앞으로 120일 안의 축제를 받아 `festivals.json`을 새로 저장해요.
API 키는 저장소 Settings > Secrets and variables > Actions 의 `TOUR_API_KEY` 비밀값에 넣어요. 키는 페이지나 저장소에 드러나지 않아요.

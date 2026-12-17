# KSEF_REVISION: 보고서·발표 보강 컨텍스트 (2026-12-16)

대상: `COM_Jaeseung_Yi_Research_paper.pdf`, `COM_Jaeseung_Yi_Presentation.pdf` (둘 다 2026-12-08 생성).
팀이 정리한 기획·조사 자료와 검토 의견을 모았다. **[팀]** = 팀이 작성한 내용의 요약, **[검토]** = Claude 의견.
외부 사례의 날짜와 사실은 팀 조사 그대로이며, 원문과 대조하지 않았다. 인용 전에 확인이 필요하다.

## 0. 현재 상태
- 새 방법은 Gemma 4 E4B(4-bit) + UI 캐시(global suffix tree) + request tree + 비용 기반 draft 길이다. `RESEARCH_CONTEXT.md`의 11월 연구(DOM 규칙/학습 순위 모델)와 방향이 다르다.
- 새 코드, 데이터, 결과는 다른 컴퓨터에 있고 푸시되지 않았다. 아래 수치는 **PDF에서 옮긴 것이며 로그로 확인하지 못했다**.

| | GPT API | Gemma | Request tree only | Ours |
|---|---|---|---|---|
| 평균 생성 시간 | 3.89 s | 3.25 s | 1.72 s | 0.89 s |
| 요구사항 충족률 | 99.30% | 87.73% | - | 88.02% |

## 1. 약점별 진행 상황
| 약점 | 작업 | 상태 |
|---|---|---|
| 니즈 불명확 | 연속 시나리오 2개 | 초안 있음(§2), 스코프와 충돌 |
| 니즈 불명확 | 빅테크, AI 서비스 조사 | 초안 있음(§3), 출처 확인 필요 |
| 니즈 불명확 | User study | **미작성** |
| 장단점 비교 없음 | 4개 조건 비교 | 초안 있음(§4), 논리 수정 필요 |
| 스코프 불명확 | 입력 UI, 레이아웃, 제외 기준 | 작성됨(§5) |
| 스코프 불명확 | 앱 카테고리와 앱 목록 | 작성됨(§6), 선정 규칙 정리 필요 |
| 실험 범위 작음 | 앱별 평가 기준 | 51개 작성됨(§7), 아직 실행 안 함 |
| 비전까지의 단계 | Backend 구현, 로드맵 | **미작성** |

## 2. 시나리오 [팀]
1. **친구들과 토요일 계획**: 서울 놀거리(지도, 사진, 가격) → "비 올 수 있으니 실내, 3만원 이하"(비교표) → 영화관 선택 후 "남은 예산과 상영 시간에 맞는 근처 식당"(식당+상영+도보+예산) → "일정 만들고 친구들이 식당 투표"(타임라인, 투표, 예약, 공유)
2. **과학 발표 준비**: 과제 정리(지시문, 문서, 마감, 체크리스트) → "월·수 농구, 하루 1시간만"(캘린더) → "논문 3편 비교, 가설을 지지하는 근거"(비교표, 출처) → "발표 개요와 남은 일"(편집 가능한 개요, 진행률)

[검토]
- **둘 다 §5 스코프 밖 UI를 쓴다**: 인터랙티브 지도, 표, 실시간 투표, 편집 가능한 개요. 비전 예시라고 표시하거나 스코프 안 화면으로 바꾼다(지도→카드 목록, 표→카드 비교, 투표→선택 폼, 타임라인→순서 목록).
- 시나리오 2는 §4의 "긴 문서 작성은 기존 앱이 낫다"와 충돌하고, 기존 AI 챗 서비스로도 된다는 반박을 받기 쉽다. 시나리오 1을 대표로 쓴다.
- "불가능하다"보다 "여러 앱을 오가며 조건을 다시 입력해야 한다"가 방어하기 쉽다.

## 3. 업계 조사 [팀]
| 회사 | 사례 | 근거가 되는 주장 |
|---|---|---|
| Google | Android AppFunctions (2026-02) | 앱이 기능을 에이전트에 공개 |
| Google | A2UI (2025-12-15 공개, v1.0 2026-11-11): 선언형 JSON을 네이티브 컴포넌트로 렌더. 식당 예약 예시 | 에이전트가 화면을 기술. 가장 강한 새 인용 |
| Google | Gemini dynamic view / AI Mode (2025-11-18), 논문 "Generative UI: LLMs are Effective UI Generators" | 요청별 UI 생성. 평가자가 **텍스트 답변보다** 선호(생성 속도는 제외한 평가) |
| Microsoft | M365 Copilot MCP Apps (2026-04) | 채팅 안 UI. **화면은 사람이 미리 제작** |
| Meta | Muse (2026-09, 미국), Business Agent Platform (2026-06) | API 기반 에이전트. 생성 UI 근거는 아님 |
| OpenAI | Apps in ChatGPT / Apps SDK (2025-10-06), Zillow | 채팅 안 앱. 화면은 미리 제작 |
| Anthropic | Imagine with Claude (2025-09), 인라인 차트 (2026-03-12), MCP Apps (2026-01) | 앞의 둘은 생성 UI, MCP Apps는 미리 제작 |
| 공동 | MCP Apps가 첫 공식 MCP 확장 (2026-01-26) | UI 표준화 |

[검토]
- **보고서 1절과 PPT 4쪽은 MCP Apps를 "UI generated during chat"이라고 쓴다.** 위 조사와 어긋난다. "shown during chat"으로 고치고, 생성 UI 근거는 Gemini dynamic view와 Imagine with Claude로 바꾼다.
- 선호 결과는 텍스트 답변과의 비교다. 기존 앱보다 선호한다는 근거가 아니다.
- 업계 투자는 수요의 간접 근거다. 실제 니즈는 user study로 보인다.
- "nobody has made those screens fast on your own phone"은 쓰지 않는다. 입증할 수 없고 실제 폰 측정도 없다. 대안: "Prior systems we reviewed do not report on-device generation latency"(확인 후 사용).

## 4. 현재 앱 / 미래 앱 비교 [팀]
결론: 대체가 아니라 **보완(hybrid)**.

| 조건 | 현재 앱 | 미래 앱 |
|---|---|---|
| 기능성 | + 깊고 다듬어진 기능 / - 고정 화면, 앱 이동 | + 여러 서비스를 한 화면에, 새 기기 / - 연결된 API에 한정, 요구 누락(88% vs 99%), 무엇을 물을지 모름 |
| 즉각성 | + 화면이 거의 즉시 뜸 / - 여러 단계 | + 의도 하나에 한 단계 / - 매번 생성(3.89 s, 3.25 s → Ours 0.89 s), 계획과 API 시간은 미포함 |
| 보안 | + 스토어 심사, 앱별 권한 / - 데이터가 여러 회사에 분산 | + 로컬 모델 / - 런타임 생성, 주입된 가짜 버튼, 여러 앱 권한 |
| 안정성 | + 항상 같은 화면 / - 업데이트 때만 변함 | + 로컬 모델은 서버 장애와 무관 / - 화면이 달라질 수 있음, 환각 |

역할: 미래 앱 = 여러 앱에 걸친 일, 일상 반복 요청. 현재 앱 = 세밀한 창작 작업, 비밀번호와 카드 입력 같은 고위험 작업.

[검토] 고쳐야 할 논리
- **"UI 캐시가 화면을 일관되게 만든다"는 틀렸다.** 초안은 Gemma가 어차피 고를 토큰일 때만 수락되므로 캐시는 속도만 바꾸고 출력은 (부동소수점 차이 외에) 바꾸지 않는다. 일관성의 이유는 greedy 디코딩, 고정 프롬프트, 공통 스타일시트다.
- "스크립트 없는 고정 태그"는 코드 실행은 막지만 **가짜 Pay 버튼은 막지 못한다**(button은 허용 태그). 확인 단계와 공식 앱 승인이 필요하다.
- "데이터가 폰을 떠나지 않는다", "인터넷 없이 된다"는 생성 단계에만 맞다. API 호출은 데이터와 네트워크를 쓴다.
- 반복 작업을 한쪽에서는 현재 앱, 다른 쪽에서는 미래 앱의 강점이라고 한다. "간단한 반복 요청은 미래 앱, 깊은 반복 작업은 현재 앱"으로 통일한다.
- 3.25 s와 0.89 s는 "phone AI"가 아니라 "simulated Galaxy S25 configuration"이다.

## 5. 스코프 [팀]
**포함**: 버튼을 누르면 다음 화면을 새로 요청하는, 하나의 일반 HTML 화면.
**제외**: (1) 같은 화면 안에서 JavaScript가 필요한 변화(탭 전환, 다음 단계, 항목 선택), (2) 실시간 업데이트, (3) 파일 업로드.

- 입력: text/search/email/tel/url/textarea, number/range, date/time/datetime-local/month/week, select/radio/checkbox, button/submit, color/password
- 표시: h1-h3, p, ul/ol, img, table, progress, meter, details/summary

| 레이아웃 | 현재 지원 |
|---|---|
| 단일 카드, 카드 목록, 폼(전송 안 됨), 제어판 | O |
| 진행 상태 | △ 숫자 가능, 막대 태그는 막힘 |
| 단계형(wizard) | △ 한 단계만 |
| 섹션 / 탭 | 섹션 O, 탭 X |
| 대시보드, 목록+상세 | △ CSS / JS 필요 |
| 그리드, 표 | X (CSS 필요, 표 태그 막힘) |

[검토]
- "항목 선택"은 "선택에 따라 **다른 내용이 즉시 바뀌는** 것"으로 좁힌다. radio/select/checkbox 선택 자체는 JS 없이 된다.
- JS 없이 dropdown이나 date 값을 보내려면 submit 버튼이 필요하다. §7에는 버튼이 없는 항목이 많으므로 공통으로 "Apply" 버튼을 둔다.
- HTML로 가능한 입력과 **현재 프롬프트가 허용하는 태그**는 다르다. select, date, range 허용 여부를 새 코드에서 확인한다. 프롬프트나 태그를 바꾸면 캐시를 다시 만들고 속도와 품질을 모두 다시 측정해야 한다.

## 6. 앱 카테고리 [팀]
Google Play와 App Store의 10개 카테고리(Weather, News & Magazine, Communication, Map, Productivity, Tools, Finance, Shopping, Food & Drink, Health & Fitness)에서 각 10개 안팎을 뽑고, 기능이 같은 앱을 한 그룹으로 합쳤다. 원본 목록은 팀 시트에 있다.

[검토]
- 조사 날짜, 국가, 차트 종류(무료/매출)를 기록한다. 없으면 "top"이라고 쓰기 어렵다.
- §7의 앱이 병합 규칙과 다르다. Instagram, TikTok, 카카오 택시, Apple Pay는 목록에 없고, Google Maps(네이버지도 그룹)와 하나은행(토스 그룹)은 병합된 앱이다. "대표 앱 + 추가 이유"로 규칙을 명시한다.
- 보고서 3.1절은 10개 카테고리 × 앱 3개이며 travel, lifestyle을 예로 든다. 새 목록과의 관계를 설명해야 한다.

## 7. 평가 기준 51개 [팀]
형식: Given(전제) / 요청 / 화면에 있어야 할 것 / 입력 UI / 출력. 카드=단일 카드, 확인=확인 카드.

| # | 앱 | Given | 요청 | 필수 요소 | 입력 UI | 출력 |
|---|---|---|---|---|---|---|
| **Weather** | | | | | | |
| 1 | 날씨날씨 | 위치 | What's the weather this weekend? | 토·일 날씨, 최고/최저, 강수확률 | 지역 select, 요일 radio, See hourly forecast | 카드 |
| 2 | Windy.com | 장소 | Is it too windy to go cycling at the Han River this afternoon? | 시간별 풍속, 예/아니오 | 지역 select, time, Check again | 카드 |
| 3 | 미세미세 | 위치 | Is fine dust bad today? | 농도, 색 상태, 마스크 여부 | 지역 select | 카드(색은 공통 CSS 필요) |
| 4 | 물때와날씨 | 낚시터 | When is high tide at 을왕리 tomorrow? | 만조/간조 시각, 파고 | 낚시터 select, date | 목록 |
| **News** | | | | | | |
| 5 | KBS 뉴스 | 속보 | Any breaking news right now? | 헤드라인, 게시 시각, Watch | Watch(앱 열기) | 목록 |
| 6 | BBC News | 세계 뉴스 | What's happening in world news today? | 영어 헤드라인, 한 줄 요약 | 주제 select | 목록 |
| 7 | 뉴닉 | 이슈 | Explain the new school policy simply | 쉬운 요약, 핵심 목록 | Explain more simply, Related news | 카드 |
| 8 | 다음 | 여러 매체 | Show me today's top news | 기사 3개 이상, 헤드라인, 매체, Read more | 분야 radio | 목록 |
| 9 | PressReader | 신문·잡지 | Show me today's newspaper | 오늘 호, 표지, Read | search, date | 목록 |
| 10 | Substack | 구독 중 | Any new posts from writers I follow? | 작가, 제목, Read | Read | 목록 |
| **Communication** | | | | | | |
| 11 | 카카오톡 | 연락처 | Send Jaeseung a message that I'll be 10 minutes late | 받는 사람, 내용, Send/Edit | text, Send/Edit | 확인 |
| 12 | Discord | 서버 참여 | Post 'meeting at 7' in the robotics channel | 서버, 채널, 내용, Post/Edit | 채널 select, text, Post/Edit | 확인 |
| 13 | Band | 동아리 밴드 | Post a notice that practice is moved to Friday | 밴드명, 공지, Post/Edit | text, date, Post/Edit | 확인 |
| 14 | Instagram | 로그인 | Send Jaeseung a DM saying 'see you at practice' | 받는 사람, 내용, Send/Edit | text, Send/Edit | 확인 |
| 15 | TikTok | 팔로우 중 | Show me the newest videos from creators I follow | 썸네일, 제작자, 제목, Watch | Watch(앱 열기) | 목록 |
| 16 | Threads | 로그인 | Post 'Our team won KSEF!' | 미리보기, Post/Edit | text, Post/Edit | 확인 |
| **Map** | | | | | | |
| 17 | 네이버 지도 | 위치 | How do I get to Seoul Station by subway? | 경로, 환승역, 소요/도착 시각, Start directions | 경로 radio, Start directions | 카드 |
| 18 | 티맵 | 위치 | Drive me to Incheon Airport | 경로, 소요/도착 시각, 교통, Start navigation | 경로 radio, Start navigation | 카드 |
| 19 | 이번정거장 | 역 | When's the next train at 신촌 station? | 다음 열차 2대, 방향, 남은 분 | 방향 select | 카드 |
| 20 | 전국 스마트 버스 | 정류장 | When does bus 7016 arrive? | 다음 버스 2대 도착 시각, 남은 정류장 | text, 정류장 select | 카드 |
| 21 | 모두의주차장 | 목적지 | Find parking near COEX | 가격, 빈자리, 거리, Reserve | 일시, 정렬 radio, Reserve | 목록 |
| 22 | 카카오 택시 | 위치 | Call a taxi to Seoul Station | 출발/도착, 예상 요금, 도착 시각, Call taxi | 종류 radio, Call taxi | 카드 |
| 23 | 구글맵 | 위치 | How do I walk to the nearest subway station? | 역, 거리, 시간, Start directions | Start directions | 카드 |
| **Productivity** | | | | | | |
| 24 | Google Calendar | 로그인 | What's on my schedule tomorrow? | 일정, 시간, 장소 | date, Add/Edit Event | 목록 |
| 25 | Gmail | 로그인 | Did I get any email from my professor this week? | 보낸 사람, 제목, 날짜 | Reply, Write new | 목록 |
| 26 | Google Drive | 로그인 | Find my essay file | 파일, 최종 수정일, 열기 링크 | search | 목록 |
| 27 | Notion | 워크스페이스 | What tasks do I have today? | 할 일, 마감, 상태 | 완료 checkbox, 상태 select | 목록 |
| 28 | ChatGPT / Claude | 대화 중 | What is x when 2x + 4 = 6? | 크고 굵은 답, 아래 풀이 | 후속 질문 text | 카드 |
| **Tools** | | | | | | |
| 29 | Google | 인터넷 | Seoul Population 2026 | 데이터, 출처 | search | 카드 |
| 30 | Proton VPN | 로그인 | Connect me to a Japan server | 서버, 새 IP 위치, Protected 상태, 해제 버튼 | 국가 select, Connect/Disconnect | 제어판 |
| **Finance** | | | | | | |
| 31 | Toss | 로그인 | Send Jaeseung 15,000 won for dinner | 받는 사람, 금액, 계좌, Send(최종 승인은 Toss) | number, 계좌 select, Send | 확인 |
| 32 | 카카오페이 | 로그인 | Split 60,000 won with my 3 friends in the group chat | 1인 15,000원, 이름, Request money | number, 친구 checkbox, Request money | 카드 |
| 33 | Apple Pay | 카드 등록 | Pay for my 쿠팡 order with Apple Pay | 상품, 총액, 카드명(끝 4자리), Pay(Face ID는 iPhone) | 카드 radio, Pay | 확인 |
| 34 | 하나은행 | 로그인 | How much did I spend this month? | 총지출, 상위 3개 분류, 잔액 | month | 카드 |
| 35 | 국민은행 | 로그인 | Exchange [금액 확인 필요: 원문 "e300,00"] won to US dollars for my trip | 환율, 달러 금액, 수수료, Exchange | number, 통화 select, Exchange | 확인 |
| 36 | 모바일 티머니 | 카드 등록 | How much is left on my transit card? | 잔액, 충전 버튼 | 충전액 radio, Top up | 카드 |
| **Shopping** | | | | | | |
| 37 | 쿠팡 | 로그인 | Where is my order? | 배송 상태, 현재 위치(텍스트), 로켓배송 도착 예정 | Track details, Contact delivery driver | 카드 |
| 38 | Temu | 상품 선택 | Is this phone case cheaper anywhere else in the app? | 가격순 유사 상품, 배송 기간, 판매자 평점 | 정렬 radio, 무료배송 checkbox, View item | 목록 |
| 39 | 무신사 | 사이즈 저장 | Show me black hoodies under 50,000원 in my size | 상품, 가격, 할인율, 리뷰 | 사이즈 select, 가격 range, 색 radio, View item | 목록 |
| 40 | 올리브영 | 위치 | Is this sunscreen in stock at the nearest store? | 가까운 매장, 재고, 오늘드림 | 매장 select, 수령 radio, Order | 카드 |
| 41 | 컬리 | 장바구니 | Will it arrive by tomorrow morning if I order now? | 샛별배송 마감, 예상 도착 | Order now, Edit cart | 카드 |
| **Food & Drink** | | | | | | |
| 42 | 배달의민족 | 주소 | Find chicken places that deliver in under 40 minutes | 식당, 배달 시간, 배달비, 평점 | 정렬 select, 시간 range | 목록 |
| 43 | 스타벅스 | 매장 | One iced Americano, tall, through Siren Order | 주문 번호, 매장, 준비 예정 시각 | Hot/Iced radio, 크기 select, number, Order | 확인 |
| 44 | 맥도날드 | 로그인 | What coupons can I use today? | 쿠폰, 할인, 만료일 | Use coupon | 목록 |
| 45 | 캐치테이블 | 식당 | Is there a table for 2 this Saturday at 7 p.m.? | 가능한 시간대, 예약 버튼 | date, number, 시간 radio, Reserve | 폼 |
| 46 | 만개의레시피 | 재료 | What can I make with eggs, kimchi and rice? | 레시피, 조리 시간, 난이도 | 재료 checkbox, 난이도 select | 목록 |
| **Health & Fitness** | | | | | | |
| 47 | 플랜핏 | 운동 목표 | What's my workout for today? | 운동, 세트, 횟수, 권장 무게 | 완료 checkbox | 카드 |
| 48 | 드리미 | 수면 기록 | How well did I sleep last night? | 총 수면, 단계(목록), 점수 | date | 카드 |
| 49 | Calm | 로그인 | Play something to help me fall asleep | 추천 수면 이야기, 길이, 재생 | 길이 radio, Play(Calm 열기) | 카드 |
| 50 | MyFitnessPal | 칼로리 목표 | a bowl of bibimbap for lunch | 칼로리, 탄단지, 남은 칼로리 | 끼니 select, number | 카드 |
| 51 | 핑크다이어리 | 주기 기록 | When is my next period expected? | 예정일, 남은 일수, 가임기 | 시작일 date | 카드 |

[검토] 평가에 쓰기 전에 정할 것
1. **Given을 실제 데이터로 준다.** 일정, 잔액, 배송 상태를 mock JSON으로 프롬프트에 넣어야 한다. 없으면 모델이 값을 지어내고 "값이 맞는가"를 채점할 수 없다. mock임을 보고서에 밝힌다.
2. **기준을 하나씩 쪼갠다.** 예: #1 → 토요일 날씨 / 일요일 날씨 / 최고·최저 / 강수확률 / 각 입력 UI. 항목별 충족/미충족으로 채점하고, 내용 정확도와 UI 구성은 따로 집계한다.
3. **결과를 보기 전에 기준을 고정한다.** 이 51개는 캐시와 설정 튜닝에 쓰지 않는다. 기존 캐시의 use case와 겹치는지도 확인한다.
4. **분포 편중**: Tools는 2개, Map은 7개다. 카테고리별 평균도 함께 보고한다.
5. #19, #20은 조회 시점의 값이면 포함이다. "기준 시각"을 표시하고 자동 갱신은 제외한다.
6. #30은 연결 전 확인이 없고, #35는 은행 앱 승인 단계가 없다. #31처럼 공식 앱 승인으로 넘기는 흐름을 맞춘다.
7. 세 방법(GPT, Gemma, Ours)에 같은 51개를 주고, 속도와 충족률을 요청별 짝 차이와 95% CI로 보고한다.
8. 작성자와 채점자를 사실대로 쓴다. **저자가 했다면 "사용자"나 "외부 평가자"라고 쓰지 않는다.**

## 8. 보고서·PPT에서 남은 수정
- [ ] 캐시: PPT 11쪽 GPT-Astra 900개 vs 보고서 Gemma 540개
- [ ] "Simulated Galaxy S25" 측정 방법 명시. RTX 4070 측정이면 그대로 표기
- [ ] PPT 19쪽에 RTX 4070 표기
- [ ] 평가 데이터 설명 통일(2.1절 Rico/S2W vs 4.1절 시나리오 300개), 요청 수 n, GPT 60개와의 비교 조건
- [ ] "three users"가 저자인지 확인하고 사실대로 표기
- [ ] E(k) 그래프: 막대를 수락 확률 p_i로 표기
- [ ] MCP Apps "generated" → "shown"(§3)
- [ ] 원래 SuffixDecoding 길이 규칙과 비교하는 ablation, CI, judge 모델명, 출력 동일 비율

## 9. 다음 순서와 미결정 사항
순서: §8의 사실 관계 → §7 mock 데이터와 기준 확정 → 51개 실행 → 시나리오 1을 스코프에 맞게 시연 → user study → 로드맵.

팀이 답할 것: S25 수치의 출처 / 사용자 3명이 누구인지 / 마감일 / 현재 허용 태그 목록 / 국민은행 환전 금액 / KSEF의 사람 대상 연구 규정.

## 10. 더미 API (2026-12-16, 1단계 완료)
- 위치: `src/genui/api/<앱>.py`(앱 하나 = 파일 하나), 공통 규칙 `_core.py`, 요청별 호출 계획 `usecases/*.json`, 전체 문서 `API_DOCS.md`(코드에서 자동 생성).
- 규모: 앱 55개, 함수 965개(앱당 12~20개, 읽기 525, 쓰기 440), 요청 383개. §7의 51개와 §2의 시나리오 2개(8턴)를 포함한다.
- 쓰기 결과는 `state()`에 세션 동안만 남고 이후 조회에 보인다. 참가자(브라우저 탭)마다 세션 저장소가 따로 있다(§11).
- 결제 연결: 금융 앱 6개가 `_finance.py`의 장부 하나를 쓴다. CGV와 카카오톡 선물은 카카오페이 장부에, 쿠팡은 Apple Pay에 연결했다. 배달의민족, 무신사 등 자체 결제 앱의 결제는 은행 내역에 나오지 않는다.
- 검사: `python3 scripts/check_api.py`. 이름, 타입, 요청 실행, 모든 함수 사용 여부, 쓰기 반영, 세션 간 누출을 본다. 문서 갱신은 `--docs`.
- **Gemma가 이 API를 잘 고르는지는 아직 측정하지 않았다.**
- 383개 요청과 호출 계획은 에이전트가 만든 것이다(51개의 요청 문장은 팀이 작성). 평가 정답으로 쓰려면 팀이 검토해야 하고, "사용자가 쓴 요청"이라고 보고하지 않는다. 평가에 쓰는 요청은 캐시에 넣지 않는다.
- 현재 시각은 2026-12-16 10:00(수) 고정. #35 환전 금액은 임시 300,000원.
- 후속 요청(`followups`, 475개)의 `plan`은 앞 요청에 **이어서** 실행한다. `after_writes`는 앞 요청의 쓰기가 몇 개 확인된 시점에 누른 것인지(없으면 전부), `setup`은 그 전에 사용자가 이미 한 일이다. 여러 턴을 평가할 때 `scripts/check_api.py`의 `prepare()`로 같은 상태를 만든다.
- Google 검색의 인구 수치 등은 실제 기관명이 붙은 더미 값이다. 화면에 "데모 데이터"를 표시한다.

## 11. 실행기, 확인 절차, 프론트엔드 (2026-12-16, 2·3단계 완료, 가짜 모델로 연결)
- 실행: `python3 scripts/serve_app.py` → `http://127.0.0.1:8600/?p=P01`(`p`는 참가자 번호). 표준 라이브러리만 쓴다.
- 흐름: 요청 → 앱 선택(`apps`) → 호출 계획(`plan`) → 더미 API 실행 → 화면 HTML(`ui`) → 탭이 다음 요청이 된다. 모델은 한 턴에 3번 호출된다(계획이 틀리면 오류를 보여주고 한 번 더).

| 파일 | 역할 |
|---|---|
| `src/genui/plan.py` | 호출 계획 해석과 실행(`eval`/`exec` 없음), 앱 설명 생성 |
| `src/genui/agent.py` | 턴 처리, 프롬프트 3개, HTML 정리(허용 태그만) |
| `src/genui/stub_model.py` | **가짜 모델.** 저장된 요청 중 가장 비슷한 것의 계획을 돌려준다. 정확도나 속도를 결과로 보고하지 않는다 |
| `src/genui/web/` | 휴대폰 모양 화면, 확인 창 |
| `scripts/serve_app.py` | 서버, 참가자별 세션, 로그 |
| `scripts/test_app.py` | 검사 |

- 확인 절차: 쓰기 함수는 확인 창에서 "확인"을 눌러야 실행된다. 확인 전 미리보기는 세션 복사본에서 계산한다. 다른 요청을 하면 기다리던 쓰기는 버린다.
- Gemma 연결: `python scripts/serve_app.py --model genui.gemma_model:gemma --condition gemma`. 실행 순서는 §13. `context`는 가짜 모델용이므로 실제 모델은 `prompt`만 쓴다(정답 누출 방지).
- 로그: `runs/usertest/`(git 제외). 턴마다 요청, 계획, API 결과, 화면, 단계별 시간, 사용자가 생각한 시간(`think_ms`)을 남긴다. 참가자 데이터이므로 공유 전에 확인한다.
- 검사 결과: 요청과 후속 요청 858개가 끝까지 실행되고, 쓰기 569개가 모두 확인 뒤에만 실행됐다(`python3 scripts/test_app.py`). 계획은 저장된 정답을 넣은 것이므로 **모델의 정확도가 아니다.**
- 아직 안 된 것: Gemma 연결, 화면 예시(캐시) 재구축, 프롬프트 조정, 스트리밍 표시(화면은 생성이 끝난 뒤 한 번에 나온다), 실제 휴대폰에서 확인.

## 12. UI 캐시와 접미사 매칭을 API 계획에도 쓸 수 있는가 (2026-12-16, CPU 모의실험)
- 방법: `scripts/study_plan_sd.py`. 저장된 계획 858개를 모델이 그대로 쓴다고 보고, 논문의 식 1~3(최대 24토큰, 확률 0.2)으로 순전파 횟수와 시간을 계산했다. 결과 파일: `runs/study/plan_sd.json`.

| 조건 | 속도, 아는 앱 | 속도, 처음 보는 앱 | 평균 시간, 처음 보는 앱 |
|---|---|---|---|
| SD 없음 | 1.00배 | 1.00배 | 573 ms |
| 요청 트리만 | 1.51배 | 1.51배 | 380 ms |
| + 계획 캐시 (논문 방법 그대로) | 2.09배 [2.02, 2.16] | 1.89배 [1.84, 1.95] | 303 ms |
| + 빈칸 매칭 | 2.14배 | 1.92배 | 299 ms |
| **+ 함수 설명을 호출 형식으로 트리에 추가** (매칭은 그대로) | **2.35배 [2.27, 2.42]** | **2.24배 [2.18, 2.32]** | **256 ms** |
| + 함수 설명과 빈칸 매칭 모두 | 2.50배 [2.42, 2.58] | 2.38배 [2.31, 2.46] | 241 ms |

- "아는 앱"은 같은 유즈케이스와 그 후속 요청만, "처음 보는 앱"은 그 앱을 쓰는 계획 전부를 캐시에서 뺐다. 대괄호는 앱 단위 부트스트랩 95% CI. 속도는 합계 시간의 비율이다.
- 해석: 매칭 알고리즘은 바꾸지 않아도 된다. 새로 필요한 것은 API 계획 캐시와 함수 설명(호출 형식)이다. 값과 변수를 빈칸으로 보는 매칭은 추가 이득이 작아 보류한다.
- 한계: **실측이 아니다.** 계획은 에이전트가 같은 말투로 쓴 것이라 낙관적이다. Gemma 대신 Qwen2.5 토크나이저를 썼다. 비용 C(n)은 논문의 두 값(1토큰 15.6 ms, 24토큰 22.3 ms)을 직선으로 이었다. 초안을 만드는 시간, 프롬프트를 읽는 시간, 계획의 정확도는 포함하지 않는다.
- 다음 확인: Gemma가 직접 쓴 계획으로 캐시를 만들고, 캐시에 없는 앱으로 RTX 4070에서 잰다.

## 13. Gemma 연결과 계획 평가 (코드 준비됨, 아직 실행하지 않음)
- `src/genui/gemma_model.py`: Gemma 4 E4B(NF4, greedy). SD 없음. 여유 RAM 8 GB와 `.gpu_busy`를 확인하고, 단계별로 필요한 데서 생성을 멈춘다. **SD는 `_generate()`를 교체해 넣는다**(단계 이름을 받으므로 화면과 API 계획이 서로 다른 캐시를 쓸 수 있다).
- `scripts/eval_plans.py`: 맞는 앱, 실행되는 계획, 저장된 계획과의 일치, 단계별 토큰 수와 시간을 낸다. 결과는 `runs/plans/`. Gemma가 쓴 계획이 그대로 남으므로 API 계획 캐시의 재료가 된다.
- RTX 4070 PC에서 실행 순서(저장소 폴더에서):
  1. `.venv/Scripts/python.exe -I scripts/eval_plans.py --set dev --n 60` : 프롬프트 조정은 이 결과로만 한다.
  2. `.venv/Scripts/python.exe -I scripts/eval_plans.py --set dev --n 60 --gold-apps` : 앱을 맞게 골랐을 때의 계획 실력만 본다.
  3. 프롬프트를 확정한 뒤 `.venv/Scripts/python.exe -I scripts/eval_plans.py` : 팀의 51개. 이걸 보고 다시 조정하면 낙관적인 수치가 된다.
- 저장된 계획은 여러 정답 중 하나다. "check"로 나온 것은 사람이 읽고 판정한 뒤 보고한다.
- 캐시에 넣는 요청과 평가하는 요청을 나눈다. 캐시는 dev 요청에 대한 Gemma 출력으로, 평가는 51개로 한다.
- 확인한 것: 가짜 모델로 스크립트 전체, 틀린 계획을 거르는지(`scripts/test_app.py`), 작은 무작위 모델로 생성과 중단. **확인하지 못한 것: Gemma 불러오기, GPU 실행, 정확도와 속도.**

## 14. 맥에서 Gemma, SD, 캐시 두 개 다시 만들기 (2026-12-16, 코드 준비됨, 모델은 아직 받지 않음)
> 이 절은 실행 전에 쓴 것이다. 모델은 받았고 실행했다. 결과는 §15를 본다.
유즈케이스가 바뀐 뒤 화면 캐시를 다시 만든 적이 없으므로 화면과 API 계획 캐시를 모두 새로 만든다. CUDA 없이 MLX로 이 맥(M1 Pro, 16 GB)에서 돌린다. §13의 순서는 그대로 쓰되 명령의 파이썬은 `.venv/bin/python`, 모델은 `--model genui.mlx_gemma:gemma`(SD 없음) 또는 `genui.mlx_gemma:ours`(SD)로 바꾼다.

| 파일 | 역할 |
|---|---|
| `src/genui/suffix.py` | 논문 3.1~3.3절의 트리, 매칭, 초안 길이. 화면과 API 계획이 같은 코드를 쓴다 |
| `src/genui/mlx_gemma.py` | MLX 실행, 검증과 되돌리기, 프롬프트 앞부분 재사용, C(n) 측정 |
| `scripts/build_cache.py` | Gemma 출력으로 `runs/cache/plan.jsonl`, `ui.jsonl`을 만든다. 중단해도 이어서 한다 |
| `scripts/test_suffix.py` | 검사 |

- 확인한 것(`.venv/bin/python scripts/test_suffix.py`): 매칭이 논문 식을 그대로 푼 계산과 같다. Gemma 4 구조의 작은 무작위 모델에서 SD를 켜도 출력이 같다. **진짜 Gemma의 속도, 품질, 정확도는 확인하지 못했다.**
- API 계획 캐시에는 함수 965개의 호출 형식을 미리 넣는다. 실제 엔진의 매칭 코드로 저장된 계획의 1/3을 재생한 모의실험에서 처음 보는 앱이 1.81배에서 2.02배가 됐다(§12의 요청 트리 방식은 2.24배). 비용 곡선은 논문 값이다.
- 캐시 재료는 에이전트가 쓴 요청뿐이다. 팀의 51개와 시나리오는 평가용이라 넣지 않는다.
- 모델: `mlx-community/gemma-4-e4b-it-4bit`(5.18 GB). QAT판(`gemma-4-E4B-it-qat-4bit`)은 논문 모델에 더 가깝지만 6.83 GB라 이 맥에는 빠듯하다.
- **이 맥의 시간은 논문의 RTX 4070, S25 수치와 섞지 않는다.** 모델 파일과 양자화도 다르므로 SD 없음과 있음을 모두 이 맥에서 다시 잰다.
- 프롬프트나 화면 흐름(확인 전 화면 생략 등)을 바꾸면 캐시를 다시 만들어야 한다. 10개로 먼저 보고 확정한 뒤 전체를 돌린다.
- 시작 조건: 디스크 여유 약 13 GB 이상(모델 5.2 GB와 스왑 여유), 메모리 여유 8 GB 이상. 2026-12-16 현재 7.5 GB와 3.8 GB라 시작하지 않았다.

## 15. 첫 Gemma 실행 결과 (2026-12-16, 이 맥, SD 없음)
모델 `mlx-community/gemma-4-e4b-it-4bit`(개정 475b9088d2), greedy. 연습용 dev 요청 20개. 프롬프트를 이 20개를 보며 고쳤으므로 **낙관적인 수치이고 보고용이 아니다.** 팀의 51개는 아직 돌리지 않았다. 결과: `runs/plans/gemma_dev_v4_*.jsonl`, 화면 포함은 `gemma_dev_v2_*.jsonl`.

| 항목 | 결과 |
|---|---|
| 맞는 앱을 고름 | 12/20 |
| 계획이 실행됨 (한 번 재시도 포함) | 17/20 |
| 저장된 계획과 일치 | 6/20 (다른 방법으로 맞은 답도 틀린 것으로 센다) |

- 앱을 틀린 8개는 모두 요청에 앱 이름이 없다(예: "장바구니 오늘드림으로 시켜줘"). 앱 이름을 넣은 요청 8개를 따로 물으면 6개에서 맞는 앱을 골랐다(네이버 지도 → Google 지도, KBS → BBC로 틀림). **평가 요청에 앱 이름을 넣을지, "사용자가 평소 쓰는 앱"을 프롬프트에 줄지 팀이 정해야 한다. 팀의 51개에도 앱 이름이 없는 요청이 있다.**
- 남은 오류: `r2 = r1[0].id`처럼 호출이 아닌 줄, 파이썬 반복문, 날짜 계산("다음 주 화요일"을 하루 틀림, "이번 주말 날씨"에 주중을 조회). 자리가 없을 때 같은 API 오류가 사용자에게 이유 없이 "처리하지 못했어요"로 보인다.
- 시간(앱 화면에서 3개 요청): 날씨 13.4초(앱 선택 2.9, 계획 5.0, 화면 5.6), 식당 예약 14.5초와 확인 뒤 4.3초. 처음 쓰는 앱의 설명을 읽는 시간이 계획 단계의 대부분이다.
- **이 맥에서는 SD의 이득이 논문보다 작을 것이다.** 한 번의 순전파가 1토큰 26 ms, 24토큰 155 ms로 6배다(논문의 GPU는 15.6 ms와 22.3 ms로 1.4배). 초안을 길게 보내는 비용이 크다. 속도 측정과 캐시는 RTX 4070에서 한다.
- 고친 설정: 답의 첫 글자를 미리 써 준다(안 그러면 생각 기능을 꺼도 긴 생각을 먼저 쓴다), MLX 버퍼 한도(없으면 5.6 GB까지 쌓임), 2주치 날짜와 요일 제공, HTML 한 줄로 쓰기.
- RTX 4070 PC에서 캐시 만들기: `.venv/Scripts/python.exe -I scripts/build_cache.py --model genui.gemma_model:gemma --n 10`으로 시험한 뒤 `--n` 없이 실행한다. PC용 코드(`gemma_model.py`)는 **아직 PC에서 실행해 보지 않았다.** `mlx_gemma.py`는 맥 전용이고, 매칭 코드 `suffix.py`는 PC에서도 쓸 수 있다.

## 16. 타이핑 데모 (2026-12-16)
왼쪽에서 요청을 입력하면 오른쪽 휴대폰 안에 화면이 쓰이는 대로 나타난다. 왼쪽에는 앱 고르기, API 호출, 화면 만들기의 내용과 시간이 보인다. 실사용자 테스트용 주소(`/?p=P01`)는 전처럼 휴대폰만 보인다.

- 실행: `.venv/bin/python scripts/serve_app.py --model genui.mlx_gemma:gemma` → `http://127.0.0.1:8600/`. 여유 RAM 8 GB가 필요하다. `--model`을 빼면 대역 모델로 켜진다(메모리 거의 안 씀, 정해진 답만 함).
- 실제 Gemma로 헤드리스 브라우저에서 확인(맥, SD 없음, 요청당 1회, 측정 파일 없음): 식당 예약은 입력 뒤 6.3초에 첫 내용이 나타나고 15.7초에 끝났다. 스트리밍은 첫 내용을 앞당길 뿐 전체 시간은 줄이지 않는다.
- 앱이 거절한 쓰기(자리 없음, 잔액 부족)는 이제 재시도하지 않고 이유를 화면에 설명한다.
- Gemma가 앱 고르기에서 생각을 쓰기 시작해 실패한 적이 한 번 있어 `<|channel>` 토큰을 금지했다. 실패했던 요청("내일 저녁 7시에 2명")이 실제 Gemma로 통과했다.
- 확인을 누른 뒤에도 화면이 "송금하시겠어요?"라고 다시 묻는 문제를 고쳤다. 확인된 작업은 "이미 끝났다"고 프롬프트에 알린다. 송금, 주문, 예약을 1회씩 다시 해서 모두 완료 화면이 나왔다.

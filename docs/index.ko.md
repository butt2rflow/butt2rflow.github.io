---
title: Home
---

# butterflow 노트

**변동성을 적이 아닌 연료로 바라보는 개인 투자자를 위한 기록.**

수학과 데이터에 기반한 투자 원칙을 연구하고 정리합니다. AI가 시장을 지배하는 시대에도 변하지 않는 것 — 복리의 수학, 변동성의 구조, 그리고 시간이라는 무기.

!!! tip "새 시리즈 · 보는 AI"
    소리와 움직임을 그림으로 바꿔 보는 AI, 수식 없이 그림으로 풀었어요.
    [**0편부터 읽기 →**](posts/aip-robot-senses.md) · [**6편 실험 참여하기 (녹음 키트) →**](assets/aip/kit/index.html)

<!-- DASHBOARD_START -->
<div class="live-dash" markdown>

## 📊 일일 대시보드

<small>**2026-05-11 기준** · 미국 장 마감 후 매일 자동 갱신</small>

<div class="allocation-master" data-deploy-pct="0" data-main-frac="0.9" data-tactical-frac="0.1">
  <div class="allocation-master__head">
    📊 <strong>오늘의 비중</strong> — 주식 <strong><span data-total-equity>90</span>%</strong> / 현금 <strong><span data-total-cash>10</span>%</strong>
  </div>
  <div class="allocation-master__split">
    <span class="allocation-master__split-label">분할:</span>
    <button class="kelly-pill" data-split-set="80-20">80 / 20</button>
    <button class="kelly-pill is-active" data-split-set="90-10">90 / 10</button>
    <button class="kelly-pill" data-split-set="95-5">95 / 5</button>
    <a class="allocation-master__split-info" href="posts/cash-allocation/#choosing-the-split" title="어떤 비율을 골라야 하나?">ⓘ</a>
  </div>
  <div class="allocation-master__bar" aria-hidden="true">
    <div class="allocation-master__equity" data-master-equity-fill style="width: 90%"></div>
  </div>
  <div class="allocation-master__formula">
    <span>메인 <span data-main-pct>90</span>% × <span data-kelly-equity-mini>100</span>% 주식</span>
    <span class="allocation-master__plus">+</span>
    <span>공격 <span data-tactical-pct>10</span>% × <span data-deploy-mini>0</span>% 투입</span>
    <span class="allocation-master__plus">=</span>
    <strong><span data-total-equity-mini>90</span>% 주식</strong>
  </div>
</div>

### 💰 메인 자본 — 권장 주식/현금 비중

<div class="kelly-card"
     data-vix="18.4"
     data-base-quarter="37"
     data-base-half="74"
     data-base-threequarter="100"
     data-base-full="100"
     data-state-corskew="ok"
     data-state-vixts="ok"
     data-state-volvol="ok">
  <div class="kelly-controls">
    <span class="kelly-label">Kelly:</span>
    <button class="kelly-pill" data-kelly-set="quarter">¼</button>
    <button class="kelly-pill" data-kelly-set="half">½</button>
    <button class="kelly-pill is-active" data-kelly-set="threequarter">¾</button>
    <button class="kelly-pill" data-kelly-set="full">Full</button>
    <span class="kelly-divider">·</span>
    <span class="kelly-label">위험 민감도:</span>
    <button class="kelly-pill" data-discount-set="loose">느슨</button>
    <button class="kelly-pill is-active" data-discount-set="standard">기본</button>
    <button class="kelly-pill" data-discount-set="tight">빡빡</button>
  </div>
  <div class="kelly-controls">
    <span class="kelly-label">기대 프리미엄 μ−r:</span>
    <button class="kelly-pill" data-premium-set="conservative">5%</button>
    <button class="kelly-pill is-active" data-premium-set="standard">7%</button>
    <button class="kelly-pill" data-premium-set="aggressive">9%</button>
    <span class="kelly-help" title="μ−r은 주식 기대 수익률에서 무위험 금리를 뺀 값. 5%(보수)·7%(역사적 평균)·9%(공격적). VIX는 vol risk premium으로 실제 σ보다 3~5pt 높게 표시되므로, 7~9%가 사실상 realized vol Kelly에 더 가까움.">ⓘ</span>
  </div>
  <table class="kelly-table">
    <thead><tr><th>단계</th><th>값</th></tr></thead>
    <tbody>
      <tr><td>① Kelly × VIX 베이스 (VIX 18.4)</td><td><strong><span data-kelly-base>100</span>%</strong></td></tr>
      <tr><td>② COR/SKEW 🟢 정상</td><td>× <span data-kelly-d="corskew">1.00</span></td></tr>
      <tr><td>③ VIX TS 🟢 콘탱고 (정상)</td><td>× <span data-kelly-d="vixts">1.00</span></td></tr>
      <tr><td>④ VolVol 🟢 안도</td><td>× <span data-kelly-d="volvol">1.00</span></td></tr>
      <tr class="kelly-final"><td><strong>권장 비중</strong></td><td><strong>주식 <span data-kelly-equity>100</span>% / 현금 <span data-kelly-cash>0</span>%</strong></td></tr>
    </tbody>
  </table>
</div>

<img class="kelly-curve-img" src="assets/diagrams/kelly_curve_standard.png" alt="Kelly × VIX 곡선" data-kelly-curve-prefix="assets/diagrams/kelly_curve_">

<small>*위 비중은 **메인 자본 내부 기준** — 공격 자본은 다음 카드, 전체 자산 환산과 분할 비율(80/20·90/10·95/5)은 페이지 상단 마스터 바에서 선택. 공식: f* = μ−r ÷ (VIX/100)² (최대 100% cap). Kelly 분수(¼·½·¾·Full) × 프리미엄(5·7·9%) × 위험 민감도(loose 0.95/0.85 · standard 0.90/0.75 · tight 0.85/0.65) 조합으로 최종 비중 산출. 곡선 그림과 카드 숫자 모두 선택한 μ−r에 동기화됨. **교육 목적 · 투자 권유 아님** · [자세히 →](posts/cash-allocation.md)*</small>

---

### ⚡ 공격 자본 — 위기 발동 신호

<div class="tactical-card" markdown>
<div class="dash-tight" markdown>

| 트리거 | 현재 | 단계 / 충족 |
|:---|---:|:---:|
| VIX 5일 지속 — 40+ ×½ / 50+ ×1 / 60+ ×1½ | 18.4 (5일 최저 17.1) | 🟢 미발동 (0) |
| COR90D > 55 + SKEW > 150 | 33.0 / 140.2 | ❌ (0) |
| 30일 SPX 누적 −20% | +0.0% | ❌ (0) |
| **공격 자본 투입 비중** | **🟢 0% (대기)** | — |

</div>
</div>

<small>*공격 자본은 *시간 우위를 행사하는 위기 매수 현금*으로 별도 운용. T1(VIX 지속)은 40/50/60 단계별 가중치, T2·T3는 0/1 이진. 총 가중치를 3으로 나눠 투입 % 산출, 100% 초과는 cap. 위 카드의 투입 %는 **공격 자본 내부 기준** — 전체 자산 환산과 분할 비율은 페이지 상단 마스터 바 참조 · [자세히 →](posts/cash-allocation.md)*</small>

---

### VIX Futures Term Structure

<div class="dash-tight" markdown>

| 항목 | 값 | 상태 |
|:-----|---:|:-----|
| VIX 현물 | 18.38 | — |
| Front (M1, 2026-05-19) | 19.47 | — |
| **M2 − M1** (단기) | +1.52 | 🟢 콘탱고 (정상) |
| **M7 − M4** (중기, VXZ 영역) | +0.75 | 🟢 콘탱고 (정상) |

</div>

<div id="vix-history-player"></div>

<small>*Cboe 결제 데이터(CFE) 기준. Vixcentral 대안으로 활용 가능 · 지난 1년 곡선을 슬라이더/▶로 재생 가능 · [해석 가이드 →](posts/vix-term-structure.md)*</small>

---

### COR + SKEW 대시보드

<div class="dash-tight" markdown>

| 신호 | 값 | 상태 |
|:-----|---:|:-----|
| **Term Structure** (COR1Y − COR1M) | 5.3 | 🟢 정상 |
| **COR90D** (동조화 수준) | 33.0 | 🟢 정상 |
| **SKEW** (꼬리 위험) | 140.2 | 🟢 정상 |

</div>

![변동성 대시보드 (S&P 500 페어)](assets/diagrams/vol_dashboard.png)

<small>*Cboe COR + SKEW 지수로 본 시장 분산 효과와 꼬리 위험 · [자세히 →](posts/volatility-dashboard.md)*</small>

---

### VolVol — VVIX / VIX 비율 지표

<div class="dash-tight" markdown>

| 신호 | 값 | 상태 |
|:-----|---:|:-----|
| **VolVol = VVIX / VIX** (5DMA) | 5.463 | 🟢 안도 (5DMA > 중간선) |
| BB 중간선 (20일 이평) | 5.330 | — |

</div>

![VolVol 시계열](assets/diagrams/volvol.png)

<small>*5일 이평선이 20일 볼린저밴드 중간선 위에 있으면 변동성이 줄어드는 안도 국면, 아래면 긴장 국면. 중간선을 가르는 크로스가 시장 심리 전환 신호. **공식 지표가 아닌 '심리적' 보조 신호** — 단독 매매 판단보다는 VIX TS·COR/SKEW와 함께 시장 분위기를 읽는 용도 · [자세히 →](posts/cash-allocation.md)*</small>

</div>

---
<!-- DASHBOARD_END -->

## 무료 콘텐츠

### 수익률 기초

- [**수익률, 복리, 그리고 로그차트**](posts/log-return.md) — 산술수익률 vs 로그수익률, 복리, 로그차트가 한 묶음인 이유
- [**내 포트폴리오의 수익률은?**](posts/portfolio-return.md) — TWR vs MWR, 같은 거래 두 가지 답
- [**수익률의 기댓값**](posts/expected-return.md) — 확률 모델로 본 QQQ vs TQQQ
- [**파생상품의 레버리지 사용료**](posts/derivatives-leverage-cost.md) — 같은 3배라도 비용은 70배 차이
- [**네마녀의 날이 돌아왔다**](posts/ssf-relaunch.md) — 6년 만에 부활한 개별주식선물(SSF), 실적 방향성 베팅에 왜 최적인가

### 옵션 분석

- [**옵션의 기초**](posts/options-basics.md) — 자동차 보험 비유로 풀어 보는 콜·풋·행사가·델타 (옵션 처음이라면 *여기부터*)
- [**변동성 Skew**](posts/skew.md) — S&P500 지수 옵션의 "썩소"와 Implied Correlation, CBOE SKEW Index
- [**Hedging the Wings**](posts/hedging-wings.md) — 저비용 테일 리스크 헷지 (1:2 Put Ratio, SPY 구체 예시)

### 시장 데이터 도구

- [**COT 리포트**](posts/cot.md) — 선물시장에서 기관의 의중 읽기
- [**FedWatch Tool**](posts/fedwatch.md) — Fed Fund 선물로 금리 예측하기
- [**신용 스프레드를 지표로 읽기**](posts/credit-spreads.md) — 지수 스프레드는 낮은데 CCC−B 격차는 확대, CDS 못 사도 FRED로 읽는 후기 사이클 신호
- [**채권시장의 VIX — MOVE 지수**](posts/move-index.md) — 미 국채 금리의 공포 게이지, %가 아닌 bp, VIX와 갈라질 때가 신호
- [**시장 심리 변동성 지수**](posts/implied-correlation.md) — COR3M, IV Surface, Delta Skew + TradingView Pine Script

### 도구

- [**몬테카를로 시뮬레이션**](posts/monte-carlo.md) — 구글시트 + Python으로 투자 백테스팅
- [**Almanac Trader**](posts/almanac.md) — 월별 Seasonality 분석 (구글시트 + Python)
- [**GEX 직접 계산하기**](posts/gex-calculator.md) — Google Sheets + Python으로 감마 노출 계산
- [**0DTE 감마 패턴**](posts/gex-0dte-patterns.md) — 장중 GEX는 어떻게 변하는가
- [**감마 너머 — 바나 랠리, 핀닝**](posts/vanna-charm.md) — Vanna·Charm와 딜러 포지셔닝, 어디까지가 사실인가
- [**변동성 대시보드**](posts/volatility-dashboard.md) — Correlation + Skew 추적 (Google Sheets + Python)
- [**VIX Futures Term Structure**](posts/vix-term-structure.md) — 콘탱고/백워데이션 해석 (vixcentral 대안)

### Physical AI

**시작하기**

- [**Physical AI를 고르는 법**](posts/choosing-physical-ai.md) — 결정론적 자동화에서 학습된 행동까지, 세 가지 설계

**1장 · 보는 법**

- [**스테레오 비전에서 목표물 잡기까지**](posts/stereo-to-grasp.md) — 로봇은 처음 보는 부품을 어떻게 찾나
- [**좌표계와 변환**](posts/frames-transforms.md) — 로봇은 어디를 잡을지 어떻게 아는가
- [**카메라는 몇 대, 어디에**](posts/camera-placement.md) — 손목 하나로 충분할 때와 오버헤드가 필요할 때
- [**어떤 3D 카메라를**](posts/depth-camera-selection.md) — 장착 위치에서 거리로, 거리에서 카메라로

**2장 · 움직이는 법**

- [**협동로봇(cobot)이란**](posts/cobot-basics.md) — 사람 옆에서 일하는 로봇의 기초
- [**UR vs 화낙: 개방성**](posts/cobot-ur-vs-fanuc.md) — 두 진영의 개방성과 생태계 비교
- [**1부 · ROS 2 노드와 그래프**](posts/ros2-for-robot-programmers.md) — 펜던트 프로그래머를 위한 ROS 2 · [2부 URDF·TF2](posts/ros2-robot-description.md) · [3부 MoveIt 2](posts/moveit2-goals-not-points.md) · [4부 Isaac ROS](posts/isaac-ros-gpu.md)

**3장 · 현장 노트**

- [**1부 · Jetson과 ROS 2**](posts/jetson-ros2-setup.md) — Jetson Orin NX 셋업
- [**2부 · Isaac ROS와 파운데이션 모델**](posts/jetson-isaac-foundation-models.md) — 엣지에서 실행해 보다
- [**정정편**](posts/jetson-foundationpose-16gb.md) — 16GB로도 스택 전체가 동작한다
- [**튜닝편**](posts/jetson-tuning-licensing.md) — 11초를 4초로, 상업용으로 쓸 수 있는 조합
- [**스캔편**](posts/jetson-scan-no-cad.md) — CAD 없는 물체를 보드 한 장으로 스캔
- [**모션편**](posts/jetson-pose-to-motion.md) — 경로 계획 186 ms, 장애물 지도를 피해 가는 경로까지
- [**실물편**](posts/jetson-real-robot-first-move.md) — 엣지 컴퓨터가 실제 UR20을 처음 움직이다, 보정 3.95→0.06 mm, 목표에서 0.1 mm
- [**시뮬레이터편**](posts/jetson-ursim-planners.md) — URSim 두 대로 본 cuMotion·Pilz·OMPL, 10 cm에 손목 510°
- [**Isaac Sim편**](posts/isaac-sim-pc-and-cloud.md) — RTX 3090 PC와 클라우드 L4에 가상 작업 셀, 합성 데이터 메모리 누수, 클라우드는 더 빠르지 않았다
- [**메모리편**](posts/jetson-memory-budget.md) — 인식과 모션을 16 GB Jetson 한 대에: 계속 추적은 한 시간 남짓, 메모리를 채운 건 cuMotion이 아니라 인식

**4장 · 보여 주며 가르치기**

- [**학습 정책**](posts/learned-policy-track-b.md) — 보여 준 대로 따라 하는 로봇과 그 한계
- [**0부 · 실물 산업용 로봇 없이 배우기**](posts/learn-without-industrial-robot.md) — SO-101과 URSim으로 연습장 고르기
- [**1부 · 스텝과 에폭**](posts/hands-on-imitation.md) — 가상 SO-101에게 시범을 보여 주고 튜브 꽂기 가르치기
- [**2부 · 강화 학습과 증류**](posts/hands-on-rl-distillation.md) — 가상 팔을 강화 학습으로 훈련하고 두 모델로 시범 만들기

**심화 · 모델 안쪽**

- [**세 모델의 안쪽**](posts/inside-the-models.md) — FoundationStereo · SAM 2 · FoundationPose를 뜯어보다 (심화)
- [**모델 해부**](posts/model-anatomy.md) — 세 네트워크의 설계도를 펼치다 (심화)
- [**로봇은 왜 '가짜 세계'에서 먼저 배우나**](posts/robot-simulation.md) — 시뮬레이션과 sim-to-real

**Physical AI 투자**

- [**1부 · 가치는 이동한다**](posts/cobot-investing.md) — 순수 플레이는 없고, 가치는 어디로 이동하는가
- [**2부 · 관절 하나로 보는 가치 이동**](posts/physical-ai-investing-actuators.md) — 감속기·모터·ETF
- [**3부 · 휴머노이드의 전력 문제**](posts/physical-ai-investing-power.md) — 배터리·가동률·원자로

### 보는 AI

수학이 싫어도 괜찮은, 그림으로 보는 소리·움직임 AI 시리즈예요. 수식 없이 그림으로 풀고, 실험 숫자는 모두 직접 실행한 결과예요.

- [**0편 · 로봇은 무엇으로 세상을 느낄까**](posts/aip-robot-senses.md) — 위치·힘·기울기는 숫자 하나로, '방금 무슨 일이?'는 떨림의 모양으로
- [**1편 · 소리를 보다**](posts/aip-seeing-sound.md) — 소리를 그림(스펙트로그램)으로 바꾸는 법
- [**2편 · 소리를 알아듣는 AI**](posts/aip-teaching-sound.md) — 소리 그림 2,000장으로 AI를 직접 가르쳐 보니
- [**3편 · 움직임을 보다**](posts/aip-seeing-motion.md) — 골프 센서 장갑으로 보는 IMU와 진동 그림
- [**4편 · 움직임을 알아보는 AI**](posts/aip-teaching-motion.md) — 폰 센서로 여섯 동작을 알아보게 가르치기
- [**5편 · 레퍼런스만 주면 알아보는 AI**](posts/aip-learning-from-reference.md) — 학습 없이 레퍼런스 몇 개나 글 한 줄로
- [**6편 · 시뮬레이션으로 배운 ‘눈’**](posts/aip-eye-from-simulation.md) — 가짜 소리와 진동으로만 배운 눈이 진짜 탁자에서도 통할까
- [**7편 · 혼자서 끝까지, 손결**](posts/aip-songyul-glove.md) — 센서 장갑 하나를 이름 짓고 광고까지 혼자 만들어 볼 수 있을까
- [**6편 실험에 참여하기 (녹음 키트)**](assets/aip/kit/index.html) — 폰을 탁자에 놓고 노크·컵·손뼉 소리와 진동을 녹음해 보내 주세요. 15분, phyphox 앱 하나면 돼요

### AI 작업실

AI 도구를 직접 설치하고, 재 보고, 일에 붙여 쓴 기록이에요.

- [**1,069쪽 책을 로컬 AI에 읽혀 Claude 토큰 아끼기**](posts/local-llm-reading.md) — RTX 3090의 Qwen3.8에게 글 131편, 책 한 권, 3분 영상을 읽히고, 같은 Claude Code 화면에서 두뇌만 바꿔 쓴 하루
- [**Claude 토큰 아끼기: 공짜 토큰 많은 Muse에게 쇼핑·조사·영상 맡기기**](posts/muse-mcp-shopping.md) — 카메라를 찾으려고 만든 접수 창구에 이제 공식 문서 조사와 짧은 영상도 맡겨요. 같은 번호로 결과를 받아요.
- [**새 식구 Qwen4 입양기: 3090 한 장에 모델 하나로**](posts/qwen4-adoption.md) — Ollama 업데이트 하나로 쓰던 모델이 두 배 빨라지고, 36 GB 모델이 24 GB에 들어간 이야기
- [**Claude는 감독, Codex는 일꾼: 사용량 아끼려고 만든 작업 브리지**](posts/ai-workbench-routing.md) — Codex에 일을 맡기고 번호표로 결과를 받아요. 첫 두 건은 모델을 부르기 전에 멈췄어요.
- [**로봇 팔은 LTX로, 교실은 H3로 만든 이유**](posts/ltx-vs-h3.md) — RTX 3090 한 장으로 홍보 영상을 만들며 로봇 팔 받침과 교실 스크린 가장자리를 비교했어요.
- [**프롬프트에서 그래프까지: AI 엔지니어링 다섯 단계**](posts/ai-engineering-layers.md) — 단계마다 푸는 문제와 만드는 것, 막혔을 때 어느 단계를 고칠지 정리했어요.
- [**움직임은 3D로 잡고, 모습은 참고 이미지로 입히기**](posts/ai-video-previs.md) — Isaac Sim과 Blender로 동선을 잡고, H3와 LTX에 참고 이미지로 겉모습을 입혔어요.

---

## 시리즈 (유료 전자책)

**변동성을 연료로 쓰는 법 — 수학과 데이터로 풀어 쓴 개인 투자자용 완결 시리즈.**

- 총 **13편 / 179페이지**, 다이어그램 **90장+**
- 공식은 **사칙연산 수준**, 나머지는 비유와 그림
- **한국 구매자**는 크몽, **해외**는 Gumroad에서 구매

| 시리즈 | 내용 | 편수 | 크몽 | Gumroad |
|:-------|:-----|:-----|:-----|:--------|
| [**원칙편 (65p)**](series/s1-shannons-demon.md) | 섀넌의 도깨비부터 캘리 기준까지 | 4편 (1편 무료) | [구매](https://kmong.com/gig/762026) | [Buy](https://butt2rflow.gumroad.com/l/aejfrj) |
| [**실행편 (37p)**](series/s2-preview.md) | VIX를 읽고 ETF+현금으로 비중 조절 | 3편 | [구매](https://kmong.com/gig/762058) | [Buy](https://butt2rflow.gumroad.com/l/ozijat) |
| [**확장편 (35p)**](series/s3-preview.md) | LEAP, Protective Put, Covered Call | 2편 | [구매](https://kmong.com/gig/762059) | [Buy](https://butt2rflow.gumroad.com/l/ozuyjb) |
| [**심화편 (42p)**](series/s4-preview.md) | 감마, 동적 헷지, GEX, 0DTE | 4편 | [구매](https://kmong.com/gig/762062) | [Buy](https://butt2rflow.gumroad.com/l/cwwzss) |
| **전 13편 번들 (179p)** | 원칙편 + 실행편 + 확장편 + 심화편 | 13편 | [**구매**](https://kmong.com/gig/762066) | [**Buy**](https://butt2rflow.gumroad.com/l/dbkyt) |

<small>번들은 네 시리즈를 한 번에 묶은 구성입니다.</small>

---

*모든 콘텐츠는 교육 목적으로만 제공됩니다. 특정 금융상품에 대한 투자 권유나 매수·매도 추천이 아니며, 모든 투자에는 원금 손실의 위험이 있습니다.*

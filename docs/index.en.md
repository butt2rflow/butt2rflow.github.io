---
title: Home
---

# butterflow Notes

**Notes for the retail investor who treats volatility as fuel, not as enemy.**

Math- and data-driven investment principles. In an age where AI dominates markets in milliseconds, some things don't change — the math of compounding, the structure of volatility, and time as a weapon.

!!! tip "New series · AI in Pictures"
    AI that turns sound and motion into pictures, explained with pictures and no formulas.
    [**Start from part 0 →**](posts/aip-robot-senses.md) · [**Join the part 6 experiment (recording kit, Korean) →**](assets/aip/kit/index.html)

<!-- DASHBOARD_START -->
<div class="live-dash" markdown>

## 📊 Daily Dashboard

<small>**As of 2026-05-11** · Auto-updates daily after the US close · [Framework details →](posts/cash-allocation.md)</small>

<div class="allocation-master" data-deploy-pct="0" data-main-frac="0.9" data-tactical-frac="0.1">
  <div class="allocation-master__head">
    📊 <strong>Today's mix</strong> — Equity <strong><span data-total-equity>90</span>%</strong> / Cash <strong><span data-total-cash>10</span>%</strong>
  </div>
  <div class="allocation-master__split">
    <span class="allocation-master__split-label">Split:</span>
    <button class="kelly-pill" data-split-set="80-20">80 / 20</button>
    <button class="kelly-pill is-active" data-split-set="90-10">90 / 10</button>
    <button class="kelly-pill" data-split-set="95-5">95 / 5</button>
    <a class="allocation-master__split-info" href="posts/cash-allocation/#choosing-the-split" title="Which split should I pick?">ⓘ</a>
  </div>
  <div class="allocation-master__bar" aria-hidden="true">
    <div class="allocation-master__equity" data-master-equity-fill style="width: 90%"></div>
  </div>
  <div class="allocation-master__formula">
    <span>Main <span data-main-pct>90</span>% × <span data-kelly-equity-mini>100</span>% equity</span>
    <span class="allocation-master__plus">+</span>
    <span>Tactical <span data-tactical-pct>10</span>% × <span data-deploy-mini>0</span>% deploy</span>
    <span class="allocation-master__plus">=</span>
    <strong><span data-total-equity-mini>90</span>% equity</strong>
  </div>
</div>

### 💰 Main Bucket — Suggested Equity / Cash Mix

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
    <span class="kelly-label">Risk sensitivity:</span>
    <button class="kelly-pill" data-discount-set="loose">Loose</button>
    <button class="kelly-pill is-active" data-discount-set="standard">Standard</button>
    <button class="kelly-pill" data-discount-set="tight">Tight</button>
  </div>
  <div class="kelly-controls">
    <span class="kelly-label">Equity premium μ−r:</span>
    <button class="kelly-pill" data-premium-set="conservative">5%</button>
    <button class="kelly-pill is-active" data-premium-set="standard">7%</button>
    <button class="kelly-pill" data-premium-set="aggressive">9%</button>
    <span class="kelly-help" title="μ−r is the equity-risk premium: 5% (conservative, accounts for VIX vol-risk premium drag), 7% (historical SPX average), 9% (post-1990 / bullish). Because VIX runs 3-5 pts above realized vol, 7-9% is roughly equivalent to Kelly applied to realized rather than implied vol.">ⓘ</span>
  </div>
  <table class="kelly-table">
    <thead><tr><th>Step</th><th>Value</th></tr></thead>
    <tbody>
      <tr><td>① Kelly × VIX base (VIX 18.4)</td><td><strong><span data-kelly-base>100</span>%</strong></td></tr>
      <tr><td>② COR/SKEW 🟢 Normal</td><td>× <span data-kelly-d="corskew">1.00</span></td></tr>
      <tr><td>③ VIX TS 🟢 Contango (normal)</td><td>× <span data-kelly-d="vixts">1.00</span></td></tr>
      <tr><td>④ VolVol 🟢 Calm</td><td>× <span data-kelly-d="volvol">1.00</span></td></tr>
      <tr class="kelly-final"><td><strong>Suggested mix</strong></td><td><strong>Equity <span data-kelly-equity>100</span>% / Cash <span data-kelly-cash>0</span>%</strong></td></tr>
    </tbody>
  </table>
</div>

<img class="kelly-curve-img" src="../assets/diagrams_en/kelly_curve_standard.png" alt="Kelly × VIX curve" data-kelly-curve-prefix="../assets/diagrams_en/kelly_curve_">

<small>*This mix is **internal to the main bucket** — the tactical bucket is sized in the next card, and the whole-portfolio composite plus the split (80/20·90/10·95/5) live in the master bar at the top. Formula: f* = (μ−r) ÷ (VIX/100)², capped at 100%. Kelly fraction (¼·½·¾·Full) × premium (5·7·9%) × risk sensitivity (loose 0.95/0.85 · standard 0.90/0.75 · tight 0.85/0.65) compose the final weight. Both the curve chart and the card numbers update with the selected μ−r. **Educational — not investment advice.** [Read more →](posts/cash-allocation.md)*</small>

---

### ⚡ Tactical Bucket — Offensive Deploy Signal

<div class="tactical-card" markdown>
<div class="dash-tight" markdown>

| Trigger | Now | Tier / Fired |
|:---|---:|:---:|
| VIX sustained 5d — 40+ ×½ / 50+ ×1 / 60+ ×1½ | 18.4 (5d min 17.1) | 🟢 Inactive (0) |
| COR90D > 55 AND SKEW > 150 | 33.0 / 140.2 | ❌ (0) |
| 30-day SPX drawdown ≥ 20% | +0.0% | ❌ (0) |
| **Tactical bucket deploy** | **🟢 0% (Inactive)** | — |

</div>
</div>

<small>*Tactical bucket holds *offensive cash to monetise the time edge*. T1 (VIX sustained) is laddered 40/50/60 with weights ½/1/1½; T2 and T3 are binary 0/1. Total weight ÷ 3 → deploy %, capped at 100. Deploy % shown above is **internal to the tactical bucket** — see the master bar at the top for the whole-portfolio composite and the split selector · [Read more →](posts/cash-allocation.md)*</small>

---

### VIX Futures Term Structure

<div class="dash-tight" markdown>

| Field | Value | State |
|:------|------:|:------|
| VIX spot | 18.38 | — |
| Front (M1, 2026-05-19) | 19.47 | — |
| **M2 − M1** (short-term) | +1.52 | 🟢 Contango (normal) |
| **M7 − M4** (mid-term, VXZ zone) | +0.75 | 🟢 Contango (normal) |

</div>

<div id="vix-history-player"></div>

<small>*Source: Cboe CFE settlement — a reliable alternative to vixcentral · Use the slider/▶ to scrub through up to 1 year of past curves · [Reading guide →](posts/vix-term-structure.md)*</small>

---

### COR + SKEW Dashboard

<div class="dash-tight" markdown>

| Signal | Value | State |
|:-------|------:|:------|
| **Term Structure** (COR1Y − COR1M) | 5.3 | 🟢 Normal |
| **COR90D** (synchronization) | 33.0 | 🟢 Normal |
| **SKEW** (tail risk) | 140.2 | 🟢 Normal |

</div>

![Volatility dashboard (paired with S&P 500)](assets/diagrams_en/vol_dashboard.png)

<small>*Cboe COR + SKEW indices — market diversification and tail-risk view · [Full guide →](posts/volatility-dashboard.md)*</small>

---

### VolVol — VVIX / VIX ratio

<div class="dash-tight" markdown>

| Signal | Value | State |
|:-------|------:|:------|
| **VolVol = VVIX / VIX** (5DMA) | 5.463 | 🟢 Calm (5DMA > middle) |
| BB middle (20-day MA) | 5.330 | — |

</div>

![VolVol history](assets/diagrams_en/volvol.png)

<small>*5-day MA above the 20-day BB middle = vol is decompressing (calm regime); below = vol is building (stressed). A cross through the middle band marks a sentiment shift. **Not an official index — a 'psychological' confirmation signal**, best read alongside VIX TS and COR/SKEW rather than as a standalone trading trigger · [Read more →](posts/cash-allocation.md)*</small>

</div>

---
<!-- DASHBOARD_END -->

## Free articles

### Returns 101

- [**Returns, Compounding, and Log Charts**](posts/log-return.md) — Why arithmetic and log returns are different and why log charts exist
- [**How is my portfolio actually doing?**](posts/portfolio-return.md) — TWR vs MWR, same trade two answers
- [**Expected Return — QQQ vs TQQQ**](posts/expected-return.md) — A probability view of leverage and vol drag
- [**Cost of Leverage in Derivatives**](posts/derivatives-leverage-cost.md) — Same 3×, wildly different bills
- [**Quadruple Witching Is Whole Again**](posts/ssf-relaunch.md) — Single stock futures are back after 6 years, and why they fit a directional earnings bet

### Options analysis

- [**Options Basics**](posts/options-basics.md) — Calls, puts, strike, expiration, delta — explained via car insurance (start *here* if options are new)
- [**Volatility Skew**](posts/skew.md) — The "smirk" in S&P 500 index options, Implied Correlation, the CBOE SKEW Index
- [**Hedging the Wings**](posts/hedging-wings.md) — Low-cost tail-risk hedging (1:2 put ratio, with a concrete SPY example)

### Market data tools

- [**The COT Report**](posts/cot.md) — Reading institutional intent in the futures market
- [**The FedWatch Tool**](posts/fedwatch.md) — Pricing rate moves with Fed Funds futures
- [**Reading Credit Spreads as an Indicator**](posts/credit-spreads.md) — The index spread is low while the CCC−B gap widens; a late-cycle signal you can read on FRED without trading CDS
- [**The Bond Market's VIX — MOVE Index**](posts/move-index.md) — the fear gauge for Treasury yields; in bp not %, and the divergence from VIX is the signal
- [**Market-Sentiment Volatility Indices**](posts/implied-correlation.md) — COR3M, the IV Surface, Delta Skew + a TradingView Pine Script

### Tools

- [**Monte Carlo Simulation**](posts/monte-carlo.md) — Backtesting investments with Google Sheets + Python
- [**The Almanac Trader**](posts/almanac.md) — Monthly seasonality analysis (Google Sheets + Python)
- [**Calculating GEX Yourself**](posts/gex-calculator.md) — Gamma exposure with Google Sheets + Python
- [**0DTE Gamma Patterns**](posts/gex-0dte-patterns.md) — How GEX shifts intraday
- [**Beyond Gamma — The Vanna Rally, Pinning**](posts/vanna-charm.md) — Vanna, Charm, and dealer positioning — how much is actually true
- [**Volatility Dashboard**](posts/volatility-dashboard.md) — Tracking Correlation + Skew (Google Sheets + Python)
- [**VIX Futures Term Structure**](posts/vix-term-structure.md) — Reading contango/backwardation (vixcentral alternative)

### Physical AI

**Start here**

- [**Choosing a Physical AI Approach**](posts/choosing-physical-ai.md) — from deterministic automation to learned behavior, three designs

**1 · How robots see**

- [**From Stereo to Grasp**](posts/stereo-to-grasp.md) — How a robot learns to see a part
- [**Frames & Transforms**](posts/frames-transforms.md) — How a robot knows where to grab
- [**How Many Cameras, and Where**](posts/camera-placement.md) — when one wrist camera is enough and when you need an overhead
- [**Which Depth Camera**](posts/depth-camera-selection.md) — from mounting position to distance, from distance to camera

**2 · How robots move**

- [**What Is a Collaborative Robot?**](posts/cobot-basics.md) — The basics of robots that work beside people
- [**UR vs FANUC: Openness**](posts/cobot-ur-vs-fanuc.md) — Comparing the two camps' openness and ecosystems
- [**Part 1 · ROS 2 nodes and the graph**](posts/ros2-for-robot-programmers.md) — ROS 2 for pendant programmers · [Part 2 URDF, TF2](posts/ros2-robot-description.md) · [Part 3 MoveIt 2](posts/moveit2-goals-not-points.md) · [Part 4 Isaac ROS](posts/isaac-ros-gpu.md)

**3 · Field Notes**

- [**Part 1 · Jetson & ROS 2**](posts/jetson-ros2-setup.md) — setting up a Jetson Orin NX
- [**Part 2 · Isaac ROS & Foundation Models**](posts/jetson-isaac-foundation-models.md) — running it on the edge
- [**A Correction**](posts/jetson-foundationpose-16gb.md) — the whole stack runs on 16 GB after all
- [**Tuning**](posts/jetson-tuning-licensing.md) — 11 s to 4 s, and a chain you can ship
- [**Scanning**](posts/jetson-scan-no-cad.md) — scanning an object with no CAD on one printed board
- [**Motion**](posts/jetson-pose-to-motion.md) — 186 ms motion plans, and planning around a live obstacle map
- [**The Real Robot**](posts/jetson-real-robot-first-move.md) — an edge computer moves a real UR20 for the first time; calibration 3.95→0.06 mm, 0.1 mm from goal
- [**The Simulators**](posts/jetson-ursim-planners.md) — cuMotion, Pilz and OMPL on two URSims; a 510° wrist turn for 10 cm
- [**Isaac Sim**](posts/isaac-sim-pc-and-cloud.md) — a virtual work cell on an RTX 3090 PC and a cloud L4; a synthetic-data memory leak; the cloud wasn't faster
- [**The Memory Budget**](posts/jetson-memory-budget.md) — perception and motion on one 16 GB Jetson: continuous tracking lasts about an hour, and perception, not cuMotion, fills the memory

**4 · Teaching by showing**

- [**Learned Policies**](posts/learned-policy-track-b.md) — robots that copy what you show them, and where that breaks
- [**Part 0 · Learning Without a Real Industrial Robot**](posts/learn-without-industrial-robot.md) — choosing practice grounds with SO-101 and URSim
- [**Part 1 · Steps and epochs**](posts/hands-on-imitation.md) — teaching a simulated SO-101 to insert a tube by showing it how
- [**Part 2 · Reinforcement learning and distillation**](posts/hands-on-rl-distillation.md) — training a simulated arm with rewards and making demonstrations with two models

**Deep dives**

- [**Inside the Three Models**](posts/inside-the-models.md) — FoundationStereo · SAM 2 · FoundationPose, opened up (deep dive)
- [**Model Anatomy**](posts/model-anatomy.md) — Unfolding three networks' blueprints (deep dive)
- [**Why Robots Learn in a 'Fake World' First**](posts/robot-simulation.md) — Simulation and sim-to-real

**Physical AI Investing**

- [**Part 1 · Value Migrates**](posts/cobot-investing.md) — no pure plays, and where the value moves
- [**Part 2 · Value Shifts Through One Joint**](posts/physical-ai-investing-actuators.md) — reducers, motors and ETFs
- [**Part 3 · The Humanoid Power Problem**](posts/physical-ai-investing-power.md) — batteries, uptime and reactors

### AI in Pictures

A picture-first series on sound and motion AI for readers who dislike math. No formulas, one picture per idea, and every experiment number comes from a run we actually did.

- [**Part 0 · How Robots Feel**](posts/aip-robot-senses.md) — position, force and tilt are one number; "what just happened?" is the shape of the shaking
- [**Part 1 · Seeing Sound**](posts/aip-seeing-sound.md) — turning sound into a picture (a spectrogram)
- [**Part 2 · Teaching Sound**](posts/aip-teaching-sound.md) — teaching an AI with 2,000 sound pictures
- [**Part 3 · Seeing Motion**](posts/aip-seeing-motion.md) — IMUs and vibration pictures, through a golf sensor glove
- [**Part 4 · Teaching Motion**](posts/aip-teaching-motion.md) — teaching an AI six activities from phone sensors
- [**Part 5 · Learning from a Reference**](posts/aip-learning-from-reference.md) — no training, just a few references or one sentence
- [**Part 6 · An Eye Taught in Simulation**](posts/aip-eye-from-simulation.md) — can an eye taught only on fake sounds and vibrations work on a real table?
- [**Part 7 · End to End, Songyul**](posts/aip-songyul-glove.md) — can one person build a sensor glove all the way to a name and an ad?
- [**Join the part 6 experiment (recording kit, in Korean)**](assets/aip/kit/index.html) — record table taps, a cup and claps with your phone and send them in. About 15 minutes with the free phyphox app

### AI Workbench

Hands-on notes from installing AI tools, measuring them and putting them to work.

- [**Saving Claude Tokens by Having Local AI Read a 1,069-Page Book**](posts/local-llm-reading.md) — having Qwen3.8 on an RTX 3090 read 131 posts, a whole book and a 3-minute video, and swapping only the brain behind the same Claude Code screen
- [**Saving Claude Tokens: Send Muse Shopping, Research, and Video Errands**](posts/muse-mcp-shopping.md) — The queue I built to find a camera now handles research with quotes from official sources and short videos. One ticket per errand.
- [**Adopting Qwen4: One Model on One RTX 3090**](posts/qwen4-adoption.md) — one Ollama update doubled the speed of the model I had, and a 36 GB model fit in 24 GB
- [**Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage**](posts/ai-workbench-routing.md) — I gave Codex a job, kept the claim ticket, and learned why the first two runs never reached a model.
- [**Why I Used LTX for the Robot Arm and H3 for the Classroom**](posts/ltx-vs-h3.md) — While making a promo on one RTX 3090, I watched the robot arm’s base and the edge of the classroom screen.
- [**From Prompt to Graph: The Five Layers of AI Engineering**](posts/ai-engineering-layers.md) — What each layer solves, what you build there, and which one to fix when you get stuck.
- [**Motion from 3D, Looks from References**](posts/ai-video-previs.md) — Isaac Sim and Blender set the motion; reference images gave H3 and LTX the looks.

---

## Series (paid e-books)

**How to use volatility as fuel — a complete curriculum for the retail investor, written with math and data.**

- **13 articles / 167 pages**, with **90+ original diagrams**
- Formulas at arithmetic level only, the rest is analogies and pictures
- Each Gumroad listing includes **both English and Korean PDFs**

| Series | What's inside | Articles | Gumroad |
|:-------|:--------------|:---------|:--------|
| [**Principles (61p)**](series/s1-shannons-demon.md) | Shannon's Demon to Kelly's Criterion | 4 (part 1 free) | [Buy](https://butt2rflow.gumroad.com/l/aejfrj) |
| [**Execution (35p)**](series/s2-preview.md) | Read VIX, size positions with ETFs + cash | 3 | [Buy](https://butt2rflow.gumroad.com/l/ozijat) |
| [**Extension (32p)**](series/s3-preview.md) | LEAP, Protective Put, Covered Call | 2 | [Buy](https://butt2rflow.gumroad.com/l/ozuyjb) |
| [**Depth (39p)**](series/s4-preview.md) | Gamma, dynamic hedging, GEX, 0DTE | 4 | [Buy](https://butt2rflow.gumroad.com/l/cwwzss) |
| **Complete bundle (167p)** | Principles + Execution + Extension + Depth | 13 | [**Buy**](https://butt2rflow.gumroad.com/l/dbkyt) |

<small>The bundle collects all four series in one.</small>

---

*All content is for educational purposes only. This is not investment advice or a recommendation to buy or sell any specific security. All investments carry the risk of capital loss.*

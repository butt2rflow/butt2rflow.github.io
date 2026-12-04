#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daily daily-dashboard updater.

Pulls fresh end-of-day data from yfinance (Cboe COR + SKEW indices) and
the Cboe VIX-futures settlement CSV, regenerates two charts, and patches
the home pages (index.ko.md, index.en.md) with the latest signals.

Charts use English labels so they render on any machine without Korean
fonts; surrounding markdown stays in the page's language.

Run from project root:
    venv/Scripts/python.exe scripts/update_dashboard.py
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT_KO = ROOT / "docs" / "assets" / "diagrams"
OUT_EN = ROOT / "docs" / "assets" / "diagrams_en"
# Last-good GEX snapshot. The deploy never commits to main (rendered artifacts
# live only in the CI run and get published to gh-pages), so the PUBLISHED site
# is the only cross-run store: each good deploy writes this file next to the
# chart, and a deploy that hits Yahoo's empty-chain window reloads it over HTTP.
GEX_CACHE = OUT_KO / "gex_last.json"
GEX_CACHE_URL = "https://butt2rflow.github.io/assets/diagrams/gex_last.json"
# Last LIVE 0DTE read, shown (labelled) outside the session — same gh-pages store as GEX_CACHE.
GEX0_CACHE = OUT_KO / "gex0dte_last.json"
GEX0_CACHE_URL = "https://butt2rflow.github.io/assets/diagrams/gex0dte_last.json"
NY = ZoneInfo("America/New_York")

matplotlib.rcParams["axes.unicode_minus"] = False
plt.rcParams.update({"figure.facecolor": "white"})

LOOKBACK_MONTHS = 6

# Kelly × Vol — f* = (μ−r)/σ² with σ = VIX/100 (annualized forward-looking),
# capped at 100% (no leverage suggestion for retail audience).
# EQUITY_PREMIUM is the per-variant chart basis — three PNGs are emitted
# (kelly_curve_conservative/standard/aggressive.png) and JS swaps between
# them on the μ−r toggle. EQUITY_PREMIUM_DEFAULT picks which one is the
# new-visitor default and the initial card value. Existing visitors'
# localStorage choices override either.
EQUITY_PREMIUM = 0.05
EQUITY_PREMIUM_PROFILES = {
    "conservative": 0.05,  # long-run academic estimate, accounts for VIX vol-risk-premium drag
    "standard":     0.07,  # SPX historical average ex-WWII, roughly matches realized-vol Kelly
    "aggressive":   0.09,  # bullish / post-1990 SPX, treats VIX premium as fully recoverable
}
EQUITY_PREMIUM_DEFAULT = "standard"
KELLY_CAP = 1.00
KELLY_FRACTIONS = [("quarter",      0.25, "Quarter (¼)"),
                   ("half",         0.50, "Half (½)"),
                   ("threequarter", 0.75, "Three-quarter (¾)"),
                   ("full",         1.00, "Full")]
KELLY_DEFAULT = "threequarter"
# Multiplicative discount profiles applied per risk-signal group. The JS
# toggle on the dashboard reads these via data attributes so the user can
# pick a sensitivity level — Python only ships base values + group states.
RISK_DISCOUNT_PROFILES = {
    "loose":    {"ok": 1.00, "caution": 0.95, "danger": 0.85},
    "standard": {"ok": 1.00, "caution": 0.90, "danger": 0.75},
    "tight":    {"ok": 1.00, "caution": 0.85, "danger": 0.65},
}
RISK_DISCOUNT_DEFAULT = "standard"
# Groups whose state actually cuts the equity weight. COR/SKEW and VIX TS were
# taken out 2026-10-27: in a 2013-2026 backtest (scripts/study_discounts.py)
# each discount matched a constant cut of the same average size (no timing),
# and neither group sorted drawdowns within VIX bands. VolVol stays until it
# gets its own test (it alone showed a consistent within-band direction).
# The other groups are still computed and shown as market state.
DISCOUNT_GROUPS = ("volvol",)

# Capital layering — the Cash card's percentages apply to the MAIN portion;
# the Tactical bucket is a separate reserve sized at TACTICAL_FRAC of total.
# JS composes the true total equity = MAIN × kelly_eq + TACTICAL × deploy.
# New-visitor default is 90/10 — a balance between Shannon-style time-edge
# capture (Main heavy) and meaningful crisis firepower (10% tactical can
# move ~10pt of total equity when triggers fire). 80/20 and 95/5 remain
# selectable for readers in withdrawal phase or pure accumulation.
MAIN_FRAC = 0.90
TACTICAL_FRAC = 0.10

# Cboe publishes clean CSVs at this pattern; way more reliable than yfinance
# for these indices (yfinance returns 1-row history for COR* indices).
CBOE_INDEX_URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
TENOR_INDICES = ["COR1M", "COR3M", "COR6M", "COR9M", "COR1Y"]
# COR3M doubles as the ATM baseline on the Delta Skew chart (Cboe doesn't
# publish a COR3MD index — the 50-delta ATM is COR3M itself).
SKEW_INDICES = ["COR10D", "COR30D", "COR3M", "COR70D", "COR90D", "SKEW"]
# COR90D and SKEW states use their trailing 1-year percentile (caution >= p75,
# danger >= p95), changed 2026-10-26 from fixed 50/60 and 150/158. The fixed
# COR90D levels fired caution on 76% of days 2010-2026 and 0-100% by year
# (almost always on before 2020, 5% in the last two years); the percentile
# rule fires 0-47% by year with the same 10-session drawdown rate. Neither
# rule was followed by more drawdowns than all days (scripts/study_corskew.py,
# brief_playbook.md). PCT_WINDOW sessions; the fixed levels remain only as
# the fallback when there is less than a year of history.
PCT_WINDOW = 252
PCT_CAUTION, PCT_DANGER = 0.75, 0.95
SKEW_RENAME = {"COR3M": "COR3MD"}

CBOE_SETTLEMENT_URL = "https://www.cboe.com/us/futures/market_statistics/settlement/csv/"

# ICE BofA OAS by rating, via FRED's public CSV endpoint (no API key needed).
# Values are in percent; x100 -> basis points. Feeds the credit-spread
# dispersion tile. If FRED is unreachable in CI we fall back to the last
# verified snapshot so the tile still renders (marked stale).
FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
# Official FRED API (needs a free key in the FRED_API_KEY env / repo secret).
# Reliable from CI, unlike the public fredgraph.csv download which throttles.
FRED_API_URL = ("https://api.stlouisfed.org/fred/series/observations"
                "?series_id={id}&api_key={key}&file_type=json"
                "&sort_order=desc&limit=400")
CREDIT_IDS = {"hy": "BAMLH0A0HYM2", "b": "BAMLH0A2HYB", "ccc": "BAMLH0A3HYC",
              "bbb": "BAMLC0A4CBBB"}
# Verified 2026-08-28 (see posts/credit-spreads). Seeds the tile when the live
# pull fails, marked stale so the reader knows it's last-known-good.
CREDIT_FALLBACK = {"hy": 260.0, "b": 276.0, "ccc": 1031.0,
                   "gap": 755.0, "gap_ytd": 150.0, "date": "2026-08-28", "live": False,
                   # BBB from FRED for the same date (97bp; 2026-01-02 CCC−BBB was 787bp).
                   "bbb": 97.0, "gap_bbb": 934.0, "gap_bbb_ytd": 147.0, "gap_bbb_pct": None}

# CFTC Commitments of Traders — Traders in Financial Futures (Socrata, no key).
# E-mini S&P 500 Leveraged-Funds net = the modern "large speculator" cohort
# (hedge funds / CTAs). Weekly (Tue positions, Fri release). The legacy
# futures-only report renamed this contract in 2022, so TFF is the live source.
COT_BASE = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"

# CME 30-Day Fed Funds futures (ZQ) via Yahoo's public chart endpoint (no key).
# FedWatch-style: implied month-average EFFR = 100 - price. The multi-month
# curve is the market-implied policy path; with current EFFR + the FOMC date it
# also yields the next-meeting move. See posts/fedwatch.
YF_ZQ = "https://query1.finance.yahoo.com/v8/finance/chart/ZQ{code}{yy:02d}.CBT?interval=1d&range=5d"
_MONTHCODE = "FGHJKMNQUVXZ"  # Jan..Dec futures month codes
# FOMC decision dates (2nd day of each meeting); the new rate is effective the
# next day. Verify/extend annually.
FOMC_DATES = [
    (2026, 1, 28), (2026, 3, 18), (2026, 4, 29), (2026, 6, 17),
    (2026, 7, 29), (2026, 9, 16), (2026, 10, 28), (2026, 12, 16),
    (2027, 1, 27), (2027, 3, 17), (2027, 4, 28), (2027, 6, 16),
]

# ICE BofA MOVE Index (the bond VIX) via Yahoo. Yahoo mislabels the NAME field
# but the VALUES are the real MOVE, so we hardcode the label and range-guard.
YF_MOVE = "https://query1.finance.yahoo.com/v8/finance/chart/%5EMOVE?interval=1d&range=1y"


# ============================================================
# Data fetching
# ============================================================
def _fetch_cboe_index(name: str) -> pd.Series:
    """Pull the full daily Close history for a Cboe index from the CDN CSV."""
    url = CBOE_INDEX_URL.format(name)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            df = pd.read_csv(io.BytesIO(r.read()))
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] {name}: {e}")
        return pd.Series(dtype=float)

    df["DATE"] = pd.to_datetime(df["DATE"])
    if "CLOSE" in df.columns:
        col = "CLOSE"
    else:
        # SKEW.csv has only one numeric column called by the index name
        candidates = [c for c in df.columns if c.upper() not in {"DATE"}]
        col = candidates[-1] if candidates else df.columns[-1]
    s = pd.Series(pd.to_numeric(df[col], errors="coerce").values, index=df["DATE"])
    return s.dropna()


def _trim_to_lookback(df: pd.DataFrame) -> pd.DataFrame:
    cutoff = pd.Timestamp.now() - pd.DateOffset(months=LOOKBACK_MONTHS)
    return df[df["DATE"] >= cutoff].reset_index(drop=True)


def fetch_cor_skew():
    tenor_data = {name: _fetch_cboe_index(name) for name in TENOR_INDICES}
    tenor = pd.DataFrame(tenor_data)
    tenor.index.name = "DATE"
    tenor = tenor.dropna(how="all").reset_index()

    skew_data = {SKEW_RENAME.get(name, name): _fetch_cboe_index(name) for name in SKEW_INDICES}
    # Percentile and moving p75/p95 lines need a year of history, so compute
    # them before the frame is trimmed to the chart lookback.
    for col in ("COR90D", "SKEW"):
        s = skew_data.get(col)
        if s is None or len(s) < PCT_WINDOW:
            continue
        roll = s.rolling(PCT_WINDOW, min_periods=PCT_WINDOW)
        skew_data[f"{col}_PCT"] = roll.apply(lambda w: (w <= w[-1]).mean(), raw=True)
        skew_data[f"{col}_P75"] = roll.quantile(PCT_CAUTION)
        skew_data[f"{col}_P95"] = roll.quantile(PCT_DANGER)
    skew = pd.DataFrame(skew_data)
    skew.index.name = "DATE"
    skew = skew.dropna(how="all").reset_index()

    return _trim_to_lookback(tenor), _trim_to_lookback(skew)


def fetch_vix_futures():
    """Pull today's Cboe settlement CSV and return monthly VX contracts."""
    req = urllib.request.Request(CBOE_SETTLEMENT_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        df = pd.read_csv(io.BytesIO(r.read()))

    monthly_pat = re.compile(r"^VX/[A-Z]\d+$")
    vx = df[(df["Product"] == "VX") & df["Symbol"].astype(str).str.match(monthly_pat)].copy()
    vx["Expiration Date"] = pd.to_datetime(vx["Expiration Date"])
    vx["Price"] = pd.to_numeric(vx["Price"], errors="coerce")
    vx = vx.dropna(subset=["Price"]).sort_values("Expiration Date").reset_index(drop=True)

    today = pd.Timestamp.now(tz="US/Eastern").normalize().tz_localize(None)
    vx["DTE"] = (vx["Expiration Date"] - today).dt.days
    vx = vx[vx["DTE"] >= 0].reset_index(drop=True)
    return vx


def load_latest_archived_vx() -> tuple[pd.DataFrame, float, str] | tuple[None, None, None]:
    """Fall-back when Cboe's settlement CSV is sparse (e.g. mid-day on a VX
    settlement day, the file is rebuilt and temporarily only carries the
    settling row). Read the newest vix_history/*.json snapshot and rebuild
    a DataFrame matching what fetch_vix_futures() would have returned, so
    the home page can render with last-known-good data + a stale badge."""
    archive_dir = OUT_KO / "vix_history"
    if not archive_dir.exists():
        return None, None, None
    snapshots = sorted(p for p in archive_dir.glob("*.json") if p.name != "manifest.json")
    if not snapshots:
        return None, None, None
    data = json.loads(snapshots[-1].read_text(encoding="utf-8"))
    contracts = data.get("contracts") or []
    if len(contracts) < 2:
        return None, None, None
    today = pd.Timestamp.now(tz="US/Eastern").normalize().tz_localize(None)
    vx = pd.DataFrame([
        {
            "Symbol": c["symbol"],
            "Expiration Date": pd.to_datetime(c["expiration"]),
            "Price": float(c["price"]),
        }
        for c in contracts
    ])
    vx["DTE"] = (vx["Expiration Date"] - today).dt.days
    vx = vx[vx["DTE"] >= 0].reset_index(drop=True)
    if len(vx) < 2:
        return None, None, None
    return vx, float(data.get("vix_spot") or float("nan")), data["settlement_date"]


def fetch_vix_history() -> pd.Series:
    return _fetch_cboe_index("VIX")


def fetch_vvix_history() -> pd.Series:
    """Cboe VVIX — implied volatility of VIX itself."""
    return _fetch_cboe_index("VVIX")


def _fetch_fred_series(series_id: str) -> pd.Series:
    """Pull a FRED series. Prefers the official API (FRED_API_KEY env), which
    is reliable from CI; falls back to the public fredgraph CSV otherwise.
    On failure the caller (fetch_credit_oas) drops to the snapshot."""
    key = os.environ.get("FRED_API_KEY")
    if key:
        url = FRED_API_URL.format(id=series_id, key=key)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            obs = json.load(r).get("observations", [])
        idx = pd.to_datetime([o["date"] for o in obs])
        vals = pd.to_numeric([o["value"] for o in obs], errors="coerce")
        return pd.Series(vals, index=idx).dropna().sort_index()

    url = FRED_CSV_URL.format(series_id)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        df = pd.read_csv(io.BytesIO(r.read()))
    date_col = "observation_date" if "observation_date" in df.columns else df.columns[0]
    val_col = series_id if series_id in df.columns else df.columns[-1]
    s = pd.Series(pd.to_numeric(df[val_col], errors="coerce").values,
                  index=pd.to_datetime(df[date_col]))
    return s.dropna()


def _credit_state(hy_bp: float, gap_ytd_bp: float) -> tuple[str, str]:
    """Credit states, colour-consistent with the rest of the dashboard where
    🔴 = active stress. A WIDE HY spread = credit stress (danger); a very TIGHT
    spread is complacency — thin compensation with asymmetric downside, a
    caution, not stress. A widening CCC-B gap is an early stress signal."""
    level_state = ("danger" if hy_bp >= 500       # blowing out = credit stress
                   else "caution" if hy_bp >= 400  # widening toward stress
                   else "ok")                       # low/normal = thin compensation, not safety (the "trap")
    gap_state = "danger" if gap_ytd_bp >= 100 else ("caution" if gap_ytd_bp >= 30 else "ok")
    return level_state, gap_state


def fetch_credit_oas() -> dict:
    """HY / single-B / CCC OAS from FRED (bp) plus the CCC-B gap and its
    YTD change. Falls back to the last verified snapshot if FRED is
    unreachable, so the tile always renders (marked stale when not live)."""
    try:
        hy = _fetch_fred_series(CREDIT_IDS["hy"]) * 100.0
        b = _fetch_fred_series(CREDIT_IDS["b"]) * 100.0
        ccc = _fetch_fred_series(CREDIT_IDS["ccc"]) * 100.0
        if not len(hy) or not len(b) or not len(ccc):
            raise ValueError("empty FRED series")
        hy_bp, b_bp, ccc_bp = float(hy.iloc[-1]), float(b.iloc[-1]), float(ccc.iloc[-1])
        gap = ccc_bp - b_bp
        # YTD widening: latest gap minus the gap at the first observation of the year.
        year = hy.index[-1].year
        ccc_y, b_y = ccc[ccc.index.year == year], b[b.index.year == year]
        gap_start = (float(ccc_y.iloc[0]) - float(b_y.iloc[0])
                     if len(ccc_y) and len(b_y) else gap)
        out = {"hy": hy_bp, "b": b_bp, "ccc": ccc_bp, "gap": gap,
               "gap_ytd": gap - gap_start,
               "date": hy.index[-1].strftime("%Y-%m-%d"), "live": True,
               "series": {"hy": hy, "b": b, "ccc": ccc}}
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] FRED credit OAS fetch failed ({e}); using snapshot fallback")
        return dict(CREDIT_FALLBACK)
    # CCC−BBB: the full quality spread (bottom of HY vs bottom of IG). Optional —
    # a BBB failure leaves the HY/B/CCC tile intact with the BBB fields as None.
    out.update(bbb=None, gap_bbb=None, gap_bbb_ytd=None, gap_bbb_pct=None)
    try:
        bbb = _fetch_fred_series(CREDIT_IDS["bbb"]) * 100.0
        qg = (ccc - bbb).dropna()
        if len(qg):
            qg_y = qg[qg.index.year == qg.index[-1].year]
            out.update(bbb=float(bbb.loc[qg.index[-1]]), gap_bbb=float(qg.iloc[-1]),
                       gap_bbb_ytd=float(qg.iloc[-1] - qg_y.iloc[0]),
                       # 1-year percentile (the FRED API path returns ~400 obs).
                       gap_bbb_pct=float((qg.tail(252) <= qg.iloc[-1]).mean() * 100))
            out["series"]["bbb"] = bbb
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] FRED BBB OAS fetch failed ({e}); CCC−BBB omitted")
    return out


def _cot_state(pct: float) -> str:
    """Asset Manager short-position percentile. High = shorts accumulated
    (institutions hedging for downside per the COT post) = caution; else ok."""
    return "caution" if pct >= 70 else "ok"


def fetch_cot() -> dict | None:
    """E-mini S&P 500 positioning from the CFTC TFF report (Socrata, no key).
    Primary signal (per the COT post) is Asset Manager / Institutional short —
    smart money hedging for downside; we also carry Leveraged-Funds net (fast /
    "dumb" money) for contrast. Returns both plus their weekly series; None on
    failure so the tile is simply omitted."""
    params = {
        "$select": ("report_date_as_yyyy_mm_dd,"
                    "asset_mgr_positions_long,asset_mgr_positions_short,"
                    "lev_money_positions_long,lev_money_positions_short"),
        "$where": "contract_market_name='E-MINI S&P 500'",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": "80",
    }
    url = COT_BASE + "?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            rows = json.load(r)
        if not rows:
            raise ValueError("no COT rows")
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["report_date_as_yyyy_mm_dd"])
        for col in ("asset_mgr_positions_long", "asset_mgr_positions_short",
                    "lev_money_positions_long", "lev_money_positions_short"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.sort_values("date")
        am_short = pd.Series(df["asset_mgr_positions_short"].values, index=df["date"]).dropna()
        lev_net = pd.Series((df["lev_money_positions_long"]
                             - df["lev_money_positions_short"]).values,
                            index=df["date"]).dropna()
        if len(am_short) < 5:
            raise ValueError("too few COT points")
        am_latest = float(am_short.iloc[-1])
        am_chg4 = am_latest - float(am_short.iloc[-5])
        yr = am_short[am_short.index >= (am_short.index.max() - pd.DateOffset(months=12))]
        am_pct = float((yr < am_latest).mean() * 100) if len(yr) else 50.0
        last_dt = am_short.index[-1]     # positions are as of this Tuesday
        return {"am_short": am_latest, "am_short_chg4": am_chg4, "am_short_pct": am_pct,
                "lev_net": float(lev_net.iloc[-1]) if len(lev_net) else float("nan"),
                "date": last_dt.strftime("%Y-%m-%d"),
                "release": (last_dt + pd.Timedelta(days=3)).strftime("%Y-%m-%d"),  # Fri release
                "am_series": am_short, "lev_series": lev_net}
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] COT fetch failed ({e}); COT tile skipped")
        return None


def _zq_implied(year: int, month: int) -> tuple[float | None, str | None]:
    """Implied month-average EFFR (%) from the ZQ contract = 100 - price, plus
    the source trading date of that price (from Yahoo's regularMarketTime)."""
    import datetime as _dt
    url = YF_ZQ.format(code=_MONTHCODE[month - 1], yy=year % 100)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.load(r)
        res = d.get("chart", {}).get("result")
        meta = res[0]["meta"] if res else {}
        p = meta.get("regularMarketPrice")
        t = meta.get("regularMarketTime")
        src_date = (_dt.datetime.fromtimestamp(t, _dt.timezone.utc).date().isoformat()
                    if t else None)
        return (round(100.0 - float(p), 4) if p else None, src_date)
    except Exception:  # noqa: BLE001
        return (None, None)


def fetch_fedwatch() -> dict | None:
    """Market-implied Fed policy path from ZQ futures (robust, directly
    observed) plus the next-FOMC move when current EFFR is available from FRED.
    Returns None on failure so the tile is simply omitted."""
    import datetime as _dt
    import calendar as _cal
    try:
        today = datetime.now(timezone.utc).date()
        path, y, m, zq_date = [], today.year, today.month, None
        for _ in range(7):
            imp, dt = _zq_implied(y, m)
            if imp is not None:
                path.append((y, m, imp))
                if zq_date is None:      # front-month price date = the source "as of"
                    zq_date = dt
            m += 1
            if m > 12:
                m, y = 1, y + 1
        if len(path) < 3:
            raise ValueError("no ZQ path")
        nxt = next((_dt.date(yy, mm, dd) for (yy, mm, dd) in FOMC_DATES
                    if _dt.date(yy, mm, dd) >= today), None)
        effr = None
        try:
            effr = float(_fetch_fred_series("DFF").iloc[-1])
        except Exception:  # noqa: BLE001
            effr = None
        prob = None
        if nxt and effr is not None:
            meet_imp, _ = _zq_implied(nxt.year, nxt.month)
            if meet_imp is not None:
                N = _cal.monthrange(nxt.year, nxt.month)[1]
                n_old = nxt.day            # days at old EFFR; new rate effective day after decision
                n_new = N - n_old
                if n_new >= 1:
                    R = (meet_imp * N - effr * n_old) / n_new
                    prob = {"R": R, "move_bp": (R - effr) * 100.0}
        cur = effr if effr is not None else path[0][2]
        six = path[min(6, len(path) - 1)][2]
        return {"path": path, "next_fomc": nxt, "effr": effr,
                "cur": cur, "six": six, "chg_bp": (six - cur) * 100.0, "prob": prob,
                "date": zq_date or today.strftime("%Y-%m-%d")}
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] FedWatch fetch failed ({e}); tile skipped")
        return None


def _move_state(v: float) -> str:
    return "danger" if v >= 160 else "caution" if v >= 120 else "ok"


def _move_label_ko(v: float) -> str:
    return "평온" if v < 80 else "정상" if v < 120 else "스트레스" if v < 160 else "발작"


def _move_label_en(v: float) -> str:
    return "Calm" if v < 80 else "Normal" if v < 120 else "Stressed" if v < 160 else "Convulsion"


def fetch_move() -> dict | None:
    """ICE BofA MOVE Index (the bond VIX) from Yahoo — current level, 4-week
    change, 1-year percentile and history. Range-guarded against Yahoo ever
    remapping the ticker. None on failure so the tile is simply omitted."""
    try:
        req = urllib.request.Request(YF_MOVE, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.load(r)
        res = d.get("chart", {}).get("result")
        if not res:
            raise ValueError("no MOVE data")
        r0 = res[0]
        s = pd.Series(r0["indicators"]["quote"][0]["close"],
                      index=pd.to_datetime(r0["timestamp"], unit="s")).dropna()
        if len(s) < 20:
            raise ValueError("too few MOVE points")
        v = float(s.iloc[-1])
        if not (30 <= v <= 400):
            raise ValueError(f"MOVE value {v:.1f} out of plausible range")
        chg = v - float(s.iloc[-21]) if len(s) >= 21 else 0.0
        pct = float((s < v).mean() * 100)
        return {"value": v, "chg": chg, "pct": pct,
                "date": s.index[-1].strftime("%Y-%m-%d"), "series": s}
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] MOVE fetch failed ({e}); tile skipped")
        return None


def compute_volvol_df(vvix: pd.Series, vix: pd.Series) -> pd.DataFrame:
    """VolVol indicator from the 2022-08-28 series article:
    ratio = VVIX / VIX, smoothed with 5-day MA, framed by 20-day BB (±2σ).
    Cross of 5DMA above/below the BB middle band is the signal."""
    df = pd.DataFrame({"VVIX": vvix, "VIX": vix}).dropna()
    df["ratio"] = df["VVIX"] / df["VIX"]
    df["ma5"] = df["ratio"].rolling(5).mean()
    df["ma20"] = df["ratio"].rolling(20).mean()
    std20 = df["ratio"].rolling(20).std()
    df["bb_upper"] = df["ma20"] + 2 * std20
    df["bb_lower"] = df["ma20"] - 2 * std20
    return df


# Retention for the VIX TS history archive. None = unlimited (no prune,
# the archive accumulates indefinitely). Set to an integer to enable
# rolling-window retention. Each daily PNG is ~80–150 KB, so ~250 trading
# days/year ≈ 20–40 MB per locale; GitHub repos handle up to ~1 GB
# comfortably, so unlimited is fine for a decade-plus before needing to
# revisit.
VIX_HISTORY_RETENTION_DAYS: int | None = None


def _vix_ts_data_snapshot(vx: pd.DataFrame, vix_spot: float,
                          settlement_date: str) -> dict:
    """Build the structured data record archived alongside each daily PNG.
    Keeping the underlying numbers (not just the chart image) lets readers
    re-plot history, run analytics, or diff curves across days without
    OCR-ing PNGs."""
    contracts = []
    for _, row in vx.iterrows():
        contracts.append({
            "symbol": str(row["Symbol"]),
            "expiration": row["Expiration Date"].strftime("%Y-%m-%d"),
            "dte": int(row["DTE"]),
            "price": float(row["Price"]),
        })
    spread_2_1 = (contracts[1]["price"] - contracts[0]["price"]
                  if len(contracts) >= 2 else None)
    # Curve shape is defined by M2-M1, not spot-vs-M1: near expiry the front
    # converges to spot and tiny wiggles would flip the label even on a
    # clearly upward-sloping curve.
    if spread_2_1 is None:
        shape = None
    elif spread_2_1 > 0:
        shape = "contango"
    elif spread_2_1 < 0:
        shape = "backwardation"
    else:
        shape = "mixed"
    return {
        "settlement_date": settlement_date,
        "vix_spot": None if np.isnan(vix_spot) else float(vix_spot),
        "shape": shape,
        "spread_M2_M1": None if spread_2_1 is None else float(spread_2_1),
        "contracts": contracts,
        "source": "Cboe CFE settlement CSV",
    }


def archive_vix_history(today_chart: Path, data_date: str,
                        vx: pd.DataFrame, vix_spot: float) -> None:
    """Copy the VIX TS chart to docs/assets/diagrams[_en]/vix_history/<data_date>.png
    AND write the underlying numbers to <data_date>.json. Optionally prune
    files older than VIX_HISTORY_RETENTION_DAYS (None = no prune, archive
    accumulates indefinitely). Rebuild manifest.json from whatever remains —
    the homepage's JS player reads that.

    `data_date` should be the Cboe settlement date the chart represents
    (not local wall-clock today). On weekends/holidays the settlement CSV
    still serves Friday's data, so using the wall-clock date would file
    stale data under a misleading name."""
    snapshot = _vix_ts_data_snapshot(vx, vix_spot, data_date)
    for parent in [OUT_KO, OUT_EN]:
        archive_dir = parent / "vix_history"
        archive_dir.mkdir(parents=True, exist_ok=True)
        png_dst = archive_dir / f"{data_date}.png"
        json_dst = archive_dir / f"{data_date}.json"
        try:
            shutil.copy2(today_chart, png_dst)
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] could not archive {png_dst}: {e}")
            continue
        try:
            json_dst.write_text(
                json.dumps(snapshot, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:  # noqa: BLE001
            print(f"  [WARN] could not archive {json_dst}: {e}")

        # Prune files older than retention window — both PNG and JSON.
        # When VIX_HISTORY_RETENTION_DAYS is None the archive accumulates
        # indefinitely (current policy) and we just enumerate existing
        # files for the manifest.
        kept = []
        cutoff = (pd.Timestamp.now() - pd.Timedelta(days=VIX_HISTORY_RETENTION_DAYS)
                  if VIX_HISTORY_RETENTION_DAYS is not None else None)
        for f in sorted(archive_dir.glob("*.png")):
            try:
                file_date = pd.Timestamp(f.stem)
            except ValueError:
                continue  # ignore non-date filenames
            if cutoff is not None and file_date < cutoff:
                f.unlink()
                companion = archive_dir / f"{f.stem}.json"
                if companion.exists():
                    companion.unlink()
                print(f"  Pruned: {f.name} (+ .json)")
            else:
                kept.append(f.stem)

        # Sweep orphan JSON files (e.g. from older runs where only PNG
        # existed, or when a PNG was deleted manually).
        for f in archive_dir.glob("*.json"):
            if f.name == "manifest.json":
                continue
            if f.stem not in kept:
                f.unlink()
                print(f"  Pruned orphan: {f.name}")

        kept = sorted(kept)
        manifest = {
            "dates": kept,
            "latest": kept[-1] if kept else None,
            "retention_days": VIX_HISTORY_RETENTION_DAYS,
            "data_format": "png + json (per-date)",
        }
        (archive_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"  Archive {parent.name}: {len(kept)} days, latest={manifest['latest']}")


# ============================================================
# Charts
# ============================================================
def fetch_spx() -> pd.Series:
    """Pull S&P 500 close history from Cboe (no auth needed)."""
    s = _fetch_cboe_index("SPX")
    return s


def render_cor_skew(tenor: pd.DataFrame, skew: pd.DataFrame, out_path: Path,
                    spx: pd.Series | None = None):
    # 4 panels now (with SPX paired at top), shared x-axis with date labels
    n_panels = 4 if spx is not None and len(spx) else 3
    fig, axes = plt.subplots(
        n_panels, 1, figsize=(14, 12 if n_panels == 4 else 11), sharex=True,
        gridspec_kw={"height_ratios": [0.7, 1, 1, 0.8] if n_panels == 4 else [1, 1, 0.8]},
    )

    panel = 0
    if n_panels == 4:
        # Trim SPX to lookback window
        cutoff = pd.Timestamp.now() - pd.DateOffset(months=LOOKBACK_MONTHS)
        spx_trim = spx[spx.index >= cutoff]
        axes[panel].plot(spx_trim.index, spx_trim.values, color="#1e40af",
                         linewidth=1.8, label="S&P 500")
        axes[panel].fill_between(spx_trim.index, spx_trim.values, spx_trim.min(),
                                 alpha=0.08, color="#1e40af")
        axes[panel].set_ylabel("S&P 500", fontsize=10)
        axes[panel].set_title("S&P 500 — reference price (paired with vol indicators below)", fontsize=11)
        axes[panel].legend(loc="upper left", fontsize=8)
        axes[panel].grid(alpha=0.3)
        panel += 1
    cor_panel_start = panel
    # Re-bind axes index variables for the rest of the function
    cor_ax = axes[panel]
    skew_ax = axes[panel + 1]
    skew_idx_ax = axes[panel + 2]
    for col, color, lw in [
        ("COR1M", "#F44336", 2), ("COR3M", "#FF9800", 1.5),
        ("COR6M", "#FFC107", 1.2), ("COR9M", "#4CAF50", 1.2),
        ("COR1Y", "#2196F3", 2),
    ]:
        if col in tenor.columns:
            cor_ax.plot(tenor["DATE"], tenor[col], label=col, linewidth=lw, color=color)
    if "COR1M" in tenor.columns and "COR1Y" in tenor.columns:
        cor_ax.fill_between(tenor["DATE"], tenor["COR1M"], tenor["COR1Y"],
                            where=tenor["COR1M"] < tenor["COR1Y"], alpha=0.1, color="green", label="_")
        cor_ax.fill_between(tenor["DATE"], tenor["COR1M"], tenor["COR1Y"],
                            where=tenor["COR1M"] >= tenor["COR1Y"], alpha=0.15, color="red", label="Inverted")
    cor_ax.set_ylabel("Implied Correlation (%)", fontsize=10)
    cor_ax.set_title("Term Structure — COR1M to COR1Y (tightening = caution)", fontsize=11)
    cor_ax.legend(loc="upper left", fontsize=8, ncol=3)
    cor_ax.grid(alpha=0.3)

    for col, color, lw in [
        ("COR10D", "#F44336", 1.2), ("COR30D", "#FF9800", 1.2),
        ("COR3MD", "#FFC107", 1.5), ("COR70D", "#4CAF50", 1.2),
        ("COR90D", "#2196F3", 2),
    ]:
        if col in skew.columns:
            skew_ax.plot(skew["DATE"], skew[col], label=col, linewidth=lw, color=color)
    if "COR90D_P75" in skew.columns:
        skew_ax.plot(skew["DATE"], skew["COR90D_P75"], color="orange", ls="--", alpha=0.6,
                     label="COR90D 1y p75 (caution)")
        skew_ax.plot(skew["DATE"], skew["COR90D_P95"], color="red", ls="--", alpha=0.6,
                     label="COR90D 1y p95 (stress)")
    skew_ax.set_ylabel("Implied Correlation (%)", fontsize=10)
    skew_ax.set_title("Delta Skew — COR10D to COR90D (COR90D above its 1-year p95 = stressed)", fontsize=11)
    skew_ax.legend(loc="upper left", fontsize=8, ncol=3)
    skew_ax.grid(alpha=0.3)

    if "SKEW" in skew.columns:
        skew_idx_ax.plot(skew["DATE"], skew["SKEW"], color="#9C27B0", linewidth=2, label="SKEW")
        if "SKEW_P95" in skew.columns:
            skew_idx_ax.fill_between(skew["DATE"], skew["SKEW"], skew["SKEW_P95"],
                                     where=skew["SKEW"] > skew["SKEW_P95"], alpha=0.15, color="red")
            skew_idx_ax.plot(skew["DATE"], skew["SKEW_P75"], color="orange", ls="--", alpha=0.6,
                             label="1y p75 (caution)")
            skew_idx_ax.plot(skew["DATE"], skew["SKEW_P95"], color="red", ls="--", alpha=0.6,
                             label="1y p95 (stress)")
    skew_idx_ax.set_ylabel("SKEW Index", fontsize=10)
    skew_idx_ax.set_title("SKEW — tail-risk indicator", fontsize=11)
    skew_idx_ax.legend(loc="upper left", fontsize=8)
    skew_idx_ax.grid(alpha=0.3)

    # x-axis date labels — bi-weekly + minor weekly grid for readability
    last_ax = axes[-1]
    last_ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    last_ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    last_ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    plt.setp(last_ax.get_xticklabels(), rotation=35, ha="right")
    last_ax.tick_params(axis="x", which="major", labelsize=9)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_vix_term_structure(vx: pd.DataFrame, vix_spot: float, out_path: Path,
                              settlement_date: str | None = None):
    fig, ax = plt.subplots(figsize=(12, 6))

    # Drop near-expiry contracts from the *plotted* curve. By settlement
    # morning a contract's price has effectively converged to VIX cash
    # (the AM auction settles into the SPX opening vol), so plotting it
    # as part of the forward curve creates a misleading line segment
    # between "today's converged price" and "next month's forward price."
    # The VIX spot dot still represents the cash side; the futures curve
    # starts from the first contract with non-trivial time to expiry.
    EXPIRY_BUFFER_DAYS = 2
    plot_vx = vx[vx["DTE"] >= EXPIRY_BUFFER_DAYS].reset_index(drop=True)

    # Plot VIX spot at DTE=0
    if not np.isnan(vix_spot):
        ax.plot([0], [vix_spot], "o", color="#1e40af", markersize=12,
                label=f"VIX spot ({vix_spot:.2f})", zorder=5)

    # Plot futures curve (skipping any contract about to settle)
    ax.plot(plot_vx["DTE"], plot_vx["Price"], "o-", color="#dc2626", linewidth=2,
            markersize=8, label="VIX futures", zorder=4)

    # Annotate each plotted contract
    for _, row in plot_vx.iterrows():
        ax.annotate(
            f"{row['Expiration Date'].strftime('%b')}\n{row['Price']:.2f}",
            xy=(row["DTE"], row["Price"]),
            xytext=(0, 10), textcoords="offset points",
            ha="center", fontsize=8,
        )

    # Shape from M2-M1 of the *active* curve (post-filter) — on settlement
    # days the front has converged to spot, so a spot-vs-front rule would
    # mislabel an upward curve as backwardation.
    if len(plot_vx) >= 2:
        spread_2_1 = float(plot_vx.iloc[1]["Price"]) - float(plot_vx.iloc[0]["Price"])
        if spread_2_1 > 0:
            shape = "Contango"
            shape_color = "#16a34a"
        elif spread_2_1 < 0:
            shape = "Backwardation"
            shape_color = "#dc2626"
        else:
            shape = "Mixed"
            shape_color = "#6b7280"
        ax.text(0.98, 0.05, f"Shape: {shape}", transform=ax.transAxes,
                fontsize=14, ha="right", va="bottom", fontweight="bold",
                bbox=dict(boxstyle="round", facecolor=shape_color, alpha=0.2,
                          edgecolor=shape_color))

    ax.set_xlabel("Days to expiration", fontsize=11)
    ax.set_ylabel("VIX futures price", fontsize=11)
    # The settlement date drives the title; if the caller didn't supply one
    # (e.g. ad-hoc renders), fall back to wall-clock today — but on real
    # runs this is the VIX-cash close date, which matches the futures CSV.
    title_date = settlement_date or pd.Timestamp.now(tz="US/Eastern").strftime("%Y-%m-%d")
    ax.set_title(f"VIX Futures Term Structure — settlement {title_date}",
                 fontsize=13, fontweight="bold")
    ax.legend(loc="upper right", fontsize=10)
    ax.grid(alpha=0.3)
    ax.set_xlim(-15, max(plot_vx["DTE"].max() if len(plot_vx) else 30, 30) + 15)

    # Fixed Y-axis range (17–30) so the visual position of the curve
    # encodes the absolute volatility level day-to-day, not just the
    # shape. Auto-expand only when actual data falls outside.
    Y_MIN_DEFAULT, Y_MAX_DEFAULT = 17.0, 30.0
    all_values = list(plot_vx["Price"].dropna()) if len(plot_vx) else []
    if not np.isnan(vix_spot):
        all_values.append(vix_spot)
    if all_values:
        data_min = min(all_values)
        data_max = max(all_values)
        # Use the wider of (default range) and (data range with margin)
        y_min = min(Y_MIN_DEFAULT, data_min - 1.0)
        y_max = max(Y_MAX_DEFAULT, data_max + 1.0)
    else:
        y_min, y_max = Y_MIN_DEFAULT, Y_MAX_DEFAULT
    ax.set_ylim(y_min, y_max)

    # Annotate "fixed scale" hint at bottom-left, away from legend (top-left)
    # and shape badge (bottom-right)
    ax.text(0.02, 0.04,
            f"Y-axis: fixed at {Y_MIN_DEFAULT:.0f}–{Y_MAX_DEFAULT:.0f}"
            + ("" if (y_min == Y_MIN_DEFAULT and y_max == Y_MAX_DEFAULT)
               else f" (expanded to {y_min:.0f}–{y_max:.0f})"),
            transform=ax.transAxes, fontsize=8, color="#6b7280",
            ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                      edgecolor="#d1d5db", alpha=0.85))

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def kelly_weight_at(vix: float, fraction: float, premium: float = EQUITY_PREMIUM) -> float:
    """Kelly-fraction equity weight at given VIX, capped at KELLY_CAP."""
    if vix is None or np.isnan(vix) or vix <= 0:
        return float("nan")
    sigma2 = (vix / 100.0) ** 2
    f_star = premium / sigma2
    return min(fraction * f_star, KELLY_CAP)


def render_kelly_curve(vix_spot: float, out_path: Path,
                       premium: float = EQUITY_PREMIUM,
                       highlight: str = "half"):
    """Four Kelly fractions vs VIX at the given equity premium. The dashboard
    ships one PNG per (fraction × premium) combination so the chart in the
    card swaps in sync with BOTH the Kelly fraction and the μ−r toggle.
    `highlight` picks which fraction's curve is rendered bold/solid and
    receives the spot annotation; the others are drawn dashed and muted so
    the reader's eye lands on the chosen line."""
    vix_range = np.linspace(5, 60, 220)
    colors = {"quarter":      "#16a34a",
              "half":         "#0ea5e9",
              "threequarter": "#f59e0b",
              "full":         "#7c3aed"}
    label_short = {"quarter": "Quarter", "half": "Half",
                   "threequarter": "¾", "full": "Full"}
    fig, ax = plt.subplots(figsize=(12, 4.6))
    for key, frac, label in KELLY_FRACTIONS:
        weights = np.array([kelly_weight_at(v, frac, premium) for v in vix_range]) * 100
        is_hl = (key == highlight)
        lw = 2.6 if is_hl else 1.2
        ls = "-" if is_hl else "--"
        alpha = 1.0 if is_hl else 0.5
        ax.plot(vix_range, weights, color=colors[key], linewidth=lw, linestyle=ls,
                alpha=alpha, label=f"{label} Kelly")
    if not np.isnan(vix_spot):
        for key, frac, _ in KELLY_FRACTIONS:
            w = kelly_weight_at(vix_spot, frac, premium) * 100
            is_hl = (key == highlight)
            ax.plot([vix_spot], [w], "o", color=colors[key],
                    markersize=10 if is_hl else 6,
                    alpha=1.0 if is_hl else 0.5, zorder=5)
        hl_frac = dict((k, f) for k, f, _ in KELLY_FRACTIONS)[highlight]
        w_hl = kelly_weight_at(vix_spot, hl_frac, premium) * 100
        ax.annotate(f"VIX {vix_spot:.1f}\n{label_short[highlight]} → {w_hl:.0f}%",
                    xy=(vix_spot, w_hl), xytext=(12, 10), textcoords="offset points",
                    fontsize=9, color=colors[highlight],
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              edgecolor=colors[highlight], alpha=0.9))
    for boundary in (14, 20, 28, 40):
        ax.axvline(boundary, color="#9ca3af", ls=":", linewidth=0.9, alpha=0.5)
    ax.set_xlabel("VIX (forward-looking σ × 100)", fontsize=10)
    ax.set_ylabel("Equity weight — cash = 100% − equity (%)", fontsize=10)
    ax.set_title(f"Kelly × VIX — {label_short[highlight]} highlighted "
                 f"(μ−r = {premium*100:.0f}%, σ = VIX/100)",
                 fontsize=11)
    ax.set_xlim(5, 60)
    ax.set_ylim(0, 105)
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_volvol(vv: pd.DataFrame, out_path: Path):
    """VolVol = VVIX/VIX with 5DMA and 20-day Bollinger Bands."""
    cutoff = pd.Timestamp.now() - pd.DateOffset(months=LOOKBACK_MONTHS)
    s = vv[vv.index >= cutoff]

    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.fill_between(s.index, s["bb_lower"], s["bb_upper"],
                    color="#a78bfa", alpha=0.12, label="20-day BB (±2σ)")
    ax.plot(s.index, s["ratio"], color="#9ca3af", linewidth=1, linestyle=":",
            label="VVIX/VIX (raw)", alpha=0.7)
    ax.plot(s.index, s["ma20"], color="#6b7280", linewidth=1, linestyle="--",
            label="BB middle (20-day MA)")
    ax.plot(s.index, s["ma5"], color="#7c3aed", linewidth=2,
            label="VolVol (5-day MA)")
    ax.set_ylabel("VVIX / VIX", fontsize=10)
    ax.set_title("VolVol = VVIX / VIX — 5DMA above middle = calm, below = stressed",
                 fontsize=11)
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    ax.grid(alpha=0.3)

    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    ax.tick_params(axis="x", which="major", labelsize=9)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


# ============================================================
# Signals
# ============================================================
def compute_cor_skew_signals(tenor, skew):
    latest_t = tenor.dropna(subset=["COR1M", "COR1Y"]).iloc[-1]
    latest_s = skew.dropna(subset=["COR90D", "SKEW"]).iloc[-1]
    def pct(col):
        v = latest_s.get(f"{col}_PCT")
        return float(v) if v is not None and pd.notna(v) else None
    cor90d_pct, skew_pct = pct("COR90D"), pct("SKEW")
    spread = latest_t["COR1Y"] - latest_t["COR1M"]
    cor90d = latest_s["COR90D"]
    skew_v = latest_s["SKEW"]

    def state(value, ok_thr, danger_thr, *, reverse=False):
        """Bucket value into ok/caution/danger by two thresholds.

        Forward (default, *higher* = worse):
          value <  ok_thr     → ok
          value <  danger_thr → caution
          value >= danger_thr → danger

        Reverse (*lower* = worse — for inverted-spread style signals):
          value >  ok_thr     → ok
          value >  danger_thr → caution
          value <= danger_thr → danger
        """
        if reverse:
            if value < danger_thr:
                return "danger"
            if value < ok_thr:
                return "caution"
            return "ok"
        if value >= danger_thr:
            return "danger"
        if value >= ok_thr:
            return "caution"
        return "ok"

    # Threshold notes.
    # - COR90D, SKEW: trailing 1-year percentile, caution >= p75, danger >= p95
    #   (see PCT_WINDOW). Fixed levels drift with the regime: COR90D's
    #   2020– median was 50 but 38 since 2024-10, SKEW's 140 then 146. The
    #   old 50/60 and 150/158 are only the fallback below a year of history.
    # - Spread (COR1Y − COR1M): reverse signal (negative = inverted curve).
    #   Post-2020 <0 fires ~19%, <-5 fires ~8%.
    return {
        "date": pd.Timestamp(max(latest_t["DATE"], latest_s["DATE"])).strftime("%Y-%m-%d"),
        "spread": spread,
        "spread_state": state(spread, 0, -5, reverse=True),
        "cor1m": latest_t["COR1M"], "cor1y": latest_t["COR1Y"],
        "cor90d": cor90d,
        "cor90d_state": (state(cor90d_pct, PCT_CAUTION, PCT_DANGER) if cor90d_pct is not None
                         else state(cor90d, 50, 60)),
        "cor90d_pct": cor90d_pct,
        "skew": skew_v,
        "skew_state": (state(skew_pct, PCT_CAUTION, PCT_DANGER) if skew_pct is not None
                       else state(skew_v, 150, 158)),
        "skew_pct": skew_pct,
    }


def _pct_txt(p: float | None, label: str) -> str:
    """' (1년 83%)' after a value whose state is judged by its 1-year percentile."""
    return f" ({label} {p:.0%})" if p is not None else ""


def compute_volvol_signal(vv: pd.DataFrame):
    """5DMA vs 20-day BB middle: above = ok, below = danger.
    Mark as 'caution' if a crossover happened in the last 5 trading days
    (transition state — series flags this as the actionable signal)."""
    if vv is None or not len(vv):
        return None
    df = vv.dropna(subset=["ma5", "ma20"])
    if not len(df):
        return None
    last = df.iloc[-1]
    ma5, ma20 = float(last["ma5"]), float(last["ma20"])
    state = "ok" if ma5 >= ma20 else "danger"
    recent = df.tail(5)
    diffs = (recent["ma5"] - recent["ma20"]).values
    crossed = any(diffs[i] * diffs[i + 1] < 0 for i in range(len(diffs) - 1))
    if crossed:
        state = "caution"
    return {
        "ratio": float(last["ratio"]),
        "ma5": ma5,
        "ma20": ma20,
        "date": pd.Timestamp(last.name).strftime("%Y-%m-%d"),
        "state": state,
        "crossed": crossed,
    }


def _worst(states):
    """Return worst of a list of states (danger > caution > ok)."""
    order = {"ok": 0, "caution": 1, "danger": 2}
    inv = {v: k for k, v in order.items()}
    return inv[max(order[s] for s in states)] if states else "ok"


def compute_kelly_signal(vix_spot: float, cs: dict | None,
                        vs: dict | None, vvs: dict | None) -> dict | None:
    """Base Kelly weights at three fractions + risk-signal group states.

    The dashboard JS computes the final equity weight at runtime from the
    user-selected fraction × user-selected discount profile, so Python only
    ships the building blocks: base[%] per fraction and the worst-sub-signal
    state per group (ok / caution / danger)."""
    if vix_spot is None or np.isnan(vix_spot) or vix_spot <= 0:
        return None

    cor_skew_state = _worst([cs["spread_state"], cs["cor90d_state"],
                             cs["skew_state"]]) if cs else "ok"
    if vs:
        vix_ts_state = {"backwardation": "danger",
                        "mixed": "caution",
                        "contango": "ok"}.get(vs["shape"], "ok")
    else:
        vix_ts_state = "ok"
    volvol_state = vvs["state"] if vvs else "ok"

    fractions = {}
    for key, frac, _ in KELLY_FRACTIONS:
        fractions[key] = round(kelly_weight_at(vix_spot, frac) * 100)
    overall_state = _worst([cor_skew_state, vix_ts_state, volvol_state])
    return {
        "vix": vix_spot,
        "base_pct": fractions,
        "cor_skew_state": cor_skew_state,
        "vix_ts_state": vix_ts_state,
        "volvol_state": volvol_state,
        "vix_ts_shape": vs["shape"] if vs else None,
        "state": overall_state,
    }


def compute_tactical_signal(vix_hist, cs, spx):
    """Tactical-bucket trigger status — laddered T1 + two binary triggers.

    T1: VIX sustained 5 trading days, three tiers
        VIX > 40 (sustained) → weight 0.5  (mild stress, partial entry)
        VIX > 50 (sustained) → weight 1.0  (full standard tranche)
        VIX > 60 (sustained) → weight 1.5  (deep stress, extra-large tranche)
    T2: COR90D > 55 AND SKEW > 150 (cross-asset stress) → weight 1.0
    T3: 30-day SPX cumulative drawdown ≥ 20% (price capitulation) → weight 1.0

    Total weight summed, capped, then mapped to deploy % via /3 × 100."""
    # T1 — laddered
    if vix_hist is not None and len(vix_hist) >= 5:
        recent_vix = vix_hist.tail(5)
        vix_5d_min = float(recent_vix.min())
        vix_now = float(vix_hist.iloc[-1])
        if (recent_vix > 60).all():
            t1_weight, t1_tier_ko, t1_tier_en = 1.5, "60+ 단계 (×1.5)", "60+ tier (×1.5)"
        elif (recent_vix > 50).all():
            t1_weight, t1_tier_ko, t1_tier_en = 1.0, "50+ 단계 (×1.0)", "50+ tier (×1.0)"
        elif (recent_vix > 40).all():
            t1_weight, t1_tier_ko, t1_tier_en = 0.5, "40+ 단계 (×0.5)", "40+ tier (×0.5)"
        else:
            t1_weight, t1_tier_ko, t1_tier_en = 0.0, "미발동 (0)", "Inactive (0)"
    else:
        t1_weight = 0.0
        t1_tier_ko, t1_tier_en = "미발동 (0)", "Inactive (0)"
        vix_5d_min = float("nan")
        vix_now = float("nan")

    # T2 binary
    if cs:
        t2 = bool(cs["cor90d"] > 55 and cs["skew"] > 150)
        cor90d = float(cs["cor90d"])
        skew_v = float(cs["skew"])
    else:
        t2 = False
        cor90d = float("nan")
        skew_v = float("nan")

    # T3 binary
    if spx is not None and len(spx) >= 2:
        window = spx.tail(31)
        peak = float(window.max())
        current = float(window.iloc[-1])
        drawdown_pct = (current - peak) / peak * 100
        t3 = drawdown_pct <= -20
    else:
        drawdown_pct = float("nan")
        t3 = False

    total_weight = t1_weight + (1.0 if t2 else 0.0) + (1.0 if t3 else 0.0)
    deploy_pct = int(round(min(total_weight / 3 * 100, 100)))

    # State buckets — 5 levels by deploy_pct
    if deploy_pct == 0:
        state, label_ko, label_en = "ok", "대기", "Inactive"
    elif deploy_pct < 34:
        state, label_ko, label_en = "caution", "1차 발동", "Tranche 1"
    elif deploy_pct < 67:
        state, label_ko, label_en = "warning", "2차 발동", "Tranche 2"
    elif deploy_pct < 100:
        state, label_ko, label_en = "danger", "3차 발동", "Tranche 3"
    else:
        state, label_ko, label_en = "danger", "Capitulation", "Capitulation"

    return {
        "vix_now": vix_now,
        "vix_5d_min": vix_5d_min,
        "cor90d": cor90d,
        "skew": skew_v,
        "spx_drawdown_30d_pct": drawdown_pct,
        "t1_weight": t1_weight,
        "t1_tier_ko": t1_tier_ko,
        "t1_tier_en": t1_tier_en,
        "t1": t1_weight > 0,
        "t2": t2,
        "t3": t3,
        "total_weight": total_weight,
        "deploy_pct": deploy_pct,
        "state": state,
        "label_ko": label_ko,
        "label_en": label_en,
    }


def compute_vix_signals(vx, vix_spot):
    if len(vx) < 2:
        return None
    front = float(vx.iloc[0]["Price"])
    second = float(vx.iloc[1]["Price"])
    spread_2_1 = second - front
    # Mid-curve spread (V7 - V4) — relevant for VXZ/VIXM mid-term VIX ETFs
    spread_7_4 = None
    if len(vx) >= 7:
        spread_7_4 = float(vx.iloc[6]["Price"]) - float(vx.iloc[3]["Price"])
    # Whole-curve steepness (V7 - V1)
    spread_7_1 = None
    if len(vx) >= 7:
        spread_7_1 = float(vx.iloc[6]["Price"]) - front
    # Curve shape is defined by M2-M1, not spot-vs-M1: near expiry the front
    # converges to spot and tiny wiggles would flip the label even on a
    # clearly upward-sloping curve.
    if spread_2_1 > 0:
        shape = "contango"
    elif spread_2_1 < 0:
        shape = "backwardation"
    else:
        shape = "mixed"
    return {
        "vix_spot": vix_spot,
        "front": front,
        "front_expiry": vx.iloc[0]["Expiration Date"].strftime("%Y-%m-%d"),
        "spread_2_1": spread_2_1,
        "spread_7_4": spread_7_4,
        "spread_7_1": spread_7_1,
        "shape": shape,
        "n_contracts": len(vx),
    }


# ============================================================
# Home-page patching
# ============================================================
EMOJI = {"ok": "🟢", "caution": "🟡", "warning": "🟠", "danger": "🔴"}
START_MARK = "<!-- DASHBOARD_START -->"
END_MARK = "<!-- DASHBOARD_END -->"


def _dash_card(lines: list[str], chart_summary: str = "📈 차트 보기") -> list[str]:
    """Wrap one indicator section into a compact grid card: drop its leading
    horizontal rule and fold the full-width chart image into a <details> so the
    card shows just heading + signal table by default (chart one click away)."""
    out = [ln for ln in lines if ln != "---"]
    for i, ln in enumerate(out):
        if ln.strip().startswith("![") and "](" in ln:
            out[i:i + 1] = [
                '<details class="dash-chart" markdown>',
                f"<summary>{chart_summary}</summary>",
                "",
                ln,
                "",
                "</details>",
            ]
            break
    return ['<div class="dash-card" markdown>', ""] + out + ["", "</div>"]
KO_LABEL = {"ok": "정상", "caution": "경계", "danger": "스트레스"}
EN_LABEL = {"ok": "Normal", "caution": "Caution", "danger": "Stressed"}
# Backwardation is shown as context, not as a stress state: on days VIX/VIX3M
# and VVIX hadn't already flagged stress, an inversion added nothing
# (scripts/study_vxcurve.py, 2026-11-01). The brief's 🔴 no longer uses it either.
SHAPE_KO = {"contango": "콘탱고 (정상)", "backwardation": "백워데이션 (역전 · 맥락)", "mixed": "혼합"}
SHAPE_EN = {"contango": "Contango (normal)", "backwardation": "Backwardation (inverted · context)", "mixed": "Mixed"}
SHAPE_EMOJI = {"contango": "🟢", "backwardation": "⚪", "mixed": "🟡"}


VOLVOL_STATE_KO = {"ok": "안도", "caution": "전환", "danger": "긴장"}
VOLVOL_STATE_EN = {"ok": "Calm", "caution": "Transition", "danger": "Stressed"}


def render_kelly_card_ko(ks: dict, diagrams_path: str) -> list[str]:
    """Cash-allocation card HTML — JS toggles compute final equity weight."""
    vix = ks["vix"]
    bp = ks["base_pct"]
    cs_state = ks["cor_skew_state"]
    vts_state = ks["vix_ts_state"]
    vv_state = ks["volvol_state"]
    shape_ko = SHAPE_KO.get(ks["vix_ts_shape"], "—")
    init_eq = _initial_kelly_equity(ks)  # default fraction × default premium, capped
    return [
        "### 💰 메인 자본 — 권장 주식/현금 비중",
        "",
        f'<div class="kelly-card"\n'
        f'     data-vix="{vix:.1f}"\n'
        f'     data-base-quarter="{bp["quarter"]}"\n'
        f'     data-base-half="{bp["half"]}"\n'
        f'     data-base-threequarter="{bp["threequarter"]}"\n'
        f'     data-base-full="{bp["full"]}"\n'
        f'     data-state-corskew="{cs_state}"\n'
        f'     data-state-vixts="{vts_state}"\n'
        f'     data-state-volvol="{vv_state}"\n'
        f'     data-discount-groups="{" ".join(DISCOUNT_GROUPS)}">\n'
        f'  <div class="kelly-controls">\n'
        f'    <span class="kelly-label">Kelly:</span>\n'
        f'    <button class="kelly-pill" data-kelly-set="quarter">¼</button>\n'
        f'    <button class="kelly-pill" data-kelly-set="half">½</button>\n'
        f'    <button class="kelly-pill is-active" data-kelly-set="threequarter">¾</button>\n'
        f'    <button class="kelly-pill" data-kelly-set="full">Full</button>\n'
        f'    <span class="kelly-divider">·</span>\n'
        f'    <span class="kelly-label">위험 민감도:</span>\n'
        f'    <button class="kelly-pill" data-discount-set="loose">느슨</button>\n'
        f'    <button class="kelly-pill is-active" data-discount-set="standard">기본</button>\n'
        f'    <button class="kelly-pill" data-discount-set="tight">빡빡</button>\n'
        f'  </div>\n'
        f'  <div class="kelly-controls">\n'
        f'    <span class="kelly-label">기대 프리미엄 μ−r:</span>\n'
        f'    <button class="kelly-pill" data-premium-set="conservative">5%</button>\n'
        f'    <button class="kelly-pill is-active" data-premium-set="standard">7%</button>\n'
        f'    <button class="kelly-pill" data-premium-set="aggressive">9%</button>\n'
        f'    <span class="kelly-help" title="μ−r은 주식 기대 수익률에서 무위험 금리를 뺀 값. 5%(보수)·7%(역사적 평균)·9%(공격적). VIX는 vol risk premium으로 실제 σ보다 3~5pt 높게 표시되므로, 7~9%가 사실상 realized vol Kelly에 더 가까움.">ⓘ</span>\n'
        f'  </div>\n'
        f'  <table class="kelly-table">\n'
        f'    <thead><tr><th>단계</th><th>값</th></tr></thead>\n'
        f'    <tbody>\n'
        f'      <tr><td>① Kelly × VIX 베이스 (VIX {vix:.1f})</td>'
        f'<td><strong><span data-kelly-base>{init_eq}</span>%</strong></td></tr>\n'
        f'      <tr><td>② COR/SKEW {EMOJI[cs_state]} {KO_LABEL[cs_state]}</td>'
        f'<td>표시만</td></tr>\n'
        f'      <tr><td>③ VIX TS {SHAPE_EMOJI.get(ks["vix_ts_shape"], "—")} {shape_ko}</td>'
        f'<td>표시만</td></tr>\n'
        f'      <tr><td>④ VolVol {EMOJI[vv_state]} {VOLVOL_STATE_KO[vv_state]}</td>'
        f'<td>× <span data-kelly-d="volvol">1.00</span></td></tr>\n'
        f'      <tr class="kelly-final"><td><strong>권장 비중</strong></td>'
        f'<td><strong>주식 <span data-kelly-equity>{init_eq}</span>% / '
        f'현금 <span data-kelly-cash>{100 - init_eq}</span>%</strong></td></tr>\n'
        f'    </tbody>\n'
        f'  </table>\n'
        f'</div>',
        "",
        f'<img class="kelly-curve-img" '
        f'src="{diagrams_path}/kelly_curve_{KELLY_DEFAULT}_{EQUITY_PREMIUM_DEFAULT}.png" '
        f'alt="Kelly × VIX 곡선" '
        f'data-kelly-curve-prefix="{diagrams_path}/kelly_curve_">',
        "",
        "<small>*위 비중은 **메인 자본 내부 기준** — 공격 자본은 다음 카드, "
        "전체 자산 환산과 분할 비율(80/20·90/10·95/5)은 페이지 상단 마스터 바에서 선택. "
        "공식: f* = μ−r ÷ (VIX/100)² (최대 100% cap). Kelly 분수(¼·½·¾·Full) × 프리미엄(5·7·9%) × "
        "VolVol 위험 민감도(loose 0.95/0.85 · standard 0.90/0.75 · tight 0.85/0.65) 조합으로 최종 비중 산출. "
        "COR/SKEW·VIX TS는 상태만 보여 주고 비중에는 곱하지 않음(2013~2026 검증에서 같은 크기로 비중을 일정하게 줄인 것과 차이가 없었음). "
        "곡선 그림과 카드 숫자 모두 선택한 Kelly 분수·μ−r에 동기화됨 — 선택한 분수의 라인이 굵게 강조됨. "
        "**교육 목적 · 투자 권유 아님** · "
        "[자세히 →](posts/cash-allocation.md)*</small>",
        "",
        "---",
        "",
    ]


def _initial_kelly_equity(ks: dict | None) -> int:
    """Initial Kelly equity % for the default fraction + premium combo.
    JS overrides this within ms of load; the static value just controls
    the pre-JS flash and any non-JS clients (search bots, snapshots)."""
    if not ks:
        return 0
    base_at_5pct = ks["base_pct"][KELLY_DEFAULT]
    premium_ratio = EQUITY_PREMIUM_PROFILES[EQUITY_PREMIUM_DEFAULT] / EQUITY_PREMIUM
    return min(round(base_at_5pct * premium_ratio), 100)


def _initial_composite(ks: dict | None, ts: dict) -> tuple[int, int]:
    """Initial composite total (no signal discount applied — JS recomputes on load)."""
    kelly_eq = _initial_kelly_equity(ks)
    total_eq = min(round(MAIN_FRAC * kelly_eq + TACTICAL_FRAC * ts["deploy_pct"]), 100)
    return total_eq, 100 - total_eq


def render_master_bar_ko(ks: dict, ts: dict) -> list[str]:
    """Composite-total master bar. Sits above Kelly + Tactical cards as the
    anchor answer — the two cards below explain where each contribution comes
    from. JS keeps the bar width and the formula spans in sync with toggles.

    Split selector (80/20 · 90/10 · 95/5) is purely client-side — initial
    render uses MAIN_FRAC/TACTICAL_FRAC defaults; JS overrides on load if
    localStorage has a saved choice and recomputes."""
    kelly_eq = _initial_kelly_equity(ks)
    deploy = ts["deploy_pct"]
    total_eq, total_cash = _initial_composite(ks, ts)
    main_pct = int(round(MAIN_FRAC * 100))
    tac_pct = int(round(TACTICAL_FRAC * 100))
    return [
        '<div class="wizard-banner" data-wizard-banner hidden></div>',
        f'<div class="allocation-master" data-deploy-pct="{deploy}" '
        f'data-main-frac="{MAIN_FRAC}" data-tactical-frac="{TACTICAL_FRAC}">',
        '  <div class="allocation-master__head">',
        '    📊 <strong>오늘의 비중</strong> — '
        f'주식 <strong><span data-total-equity>{total_eq}</span>%</strong> / '
        f'현금 <strong><span data-total-cash>{total_cash}</span>%</strong>'
        '    <button class="wizard-trigger" data-wizard-open type="button"></button>',
        '  </div>',
        '  <div class="allocation-master__split">',
        '    <span class="allocation-master__split-label">분할 (메인자본/공격자본):</span>',
        '    <button class="kelly-pill" data-split-set="80-20">80 / 20</button>',
        '    <button class="kelly-pill is-active" data-split-set="90-10">90 / 10</button>',
        '    <button class="kelly-pill" data-split-set="95-5">95 / 5</button>',
        '    <a class="allocation-master__split-info" '
        'href="posts/cash-allocation/#choosing-the-split" '
        'title="어떤 비율을 골라야 하나?">ⓘ</a>',
        '  </div>',
        '  <div class="allocation-master__bar" aria-hidden="true">',
        f'    <div class="allocation-master__equity" data-master-equity-fill '
        f'style="width: {total_eq}%"></div>',
        '  </div>',
        '  <div class="allocation-master__formula">',
        f'    <span>메인자본 <span data-main-pct>{main_pct}</span>% × '
        f'<span data-kelly-equity-mini>{kelly_eq}</span>% 주식</span>',
        '    <span class="allocation-master__plus">+</span>',
        f'    <span>공격자본 <span data-tactical-pct>{tac_pct}</span>% × '
        f'<span data-deploy-mini>{deploy}</span>% 투입</span>',
        '    <span class="allocation-master__plus">=</span>',
        f'    <strong><span data-total-equity-mini>{total_eq}</span>% 주식</strong>',
        '  </div>',
        '</div>',
        '',
    ]


def render_master_bar_en(ks: dict, ts: dict) -> list[str]:
    kelly_eq = _initial_kelly_equity(ks)
    deploy = ts["deploy_pct"]
    total_eq, total_cash = _initial_composite(ks, ts)
    main_pct = int(round(MAIN_FRAC * 100))
    tac_pct = int(round(TACTICAL_FRAC * 100))
    return [
        '<div class="wizard-banner" data-wizard-banner hidden></div>',
        f'<div class="allocation-master" data-deploy-pct="{deploy}" '
        f'data-main-frac="{MAIN_FRAC}" data-tactical-frac="{TACTICAL_FRAC}">',
        '  <div class="allocation-master__head">',
        '    📊 <strong>Today\'s mix</strong> — '
        f'Equity <strong><span data-total-equity>{total_eq}</span>%</strong> / '
        f'Cash <strong><span data-total-cash>{total_cash}</span>%</strong>'
        '    <button class="wizard-trigger" data-wizard-open type="button"></button>',
        '  </div>',
        '  <div class="allocation-master__split">',
        '    <span class="allocation-master__split-label">Split (Main/Tactical):</span>',
        '    <button class="kelly-pill" data-split-set="80-20">80 / 20</button>',
        '    <button class="kelly-pill is-active" data-split-set="90-10">90 / 10</button>',
        '    <button class="kelly-pill" data-split-set="95-5">95 / 5</button>',
        '    <a class="allocation-master__split-info" '
        'href="posts/cash-allocation/#choosing-the-split" '
        'title="Which split should I pick?">ⓘ</a>',
        '  </div>',
        '  <div class="allocation-master__bar" aria-hidden="true">',
        f'    <div class="allocation-master__equity" data-master-equity-fill '
        f'style="width: {total_eq}%"></div>',
        '  </div>',
        '  <div class="allocation-master__formula">',
        f'    <span>Main <span data-main-pct>{main_pct}</span>% × '
        f'<span data-kelly-equity-mini>{kelly_eq}</span>% equity</span>',
        '    <span class="allocation-master__plus">+</span>',
        f'    <span>Tactical <span data-tactical-pct>{tac_pct}</span>% × '
        f'<span data-deploy-mini>{deploy}</span>% deploy</span>',
        '    <span class="allocation-master__plus">=</span>',
        f'    <strong><span data-total-equity-mini>{total_eq}</span>% equity</strong>',
        '  </div>',
        '</div>',
        '',
    ]


def render_tactical_card_ko(ts: dict, ks: dict | None = None) -> list[str]:
    """Tactical bucket card — offensive deploy signal + composite total.

    T1 (VIX sustained) is laddered: 40+ ×0.5, 50+ ×1.0, 60+ ×1.5.
    T2/T3 are binary ×1.0."""
    mark2 = lambda b: "✅ (×1.0)" if b else "❌ (0)"  # noqa: E731
    drawdown_str = (f"{ts['spx_drawdown_30d_pct']:+.1f}%"
                    if not np.isnan(ts['spx_drawdown_30d_pct']) else "—")
    vix_disp = (f"{ts['vix_now']:.1f} (5일 최저 {ts['vix_5d_min']:.1f})"
                if not np.isnan(ts['vix_now']) else "—")
    cor_skew_disp = (f"{ts['cor90d']:.1f} / {ts['skew']:.1f}"
                     if not np.isnan(ts['cor90d']) else "—")
    t1_mark = ("🟢 " if ts["t1_weight"] == 0 else
               "🟡 " if ts["t1_weight"] == 0.5 else
               "🟠 " if ts["t1_weight"] == 1.0 else "🔴 ") + ts["t1_tier_ko"]
    return [
        "### ⚡ 공격 자본 — 위기 발동 신호",
        "",
        f'<div class="tactical-card" markdown>',
        '<div class="dash-tight" markdown>',
        "",
        "| 트리거 | 현재 | 단계 / 충족 |",
        "|:---|---:|:---:|",
        f"| VIX 5일 지속 — 40+ ×½ / 50+ ×1 / 60+ ×1½ | {vix_disp} | {t1_mark} |",
        f"| COR90D > 55 + SKEW > 150 | {cor_skew_disp} | {mark2(ts['t2'])} |",
        f"| 30일 SPX 누적 −20% | {drawdown_str} | {mark2(ts['t3'])} |",
        f"| **공격 자본 투입 비중** | **{EMOJI[ts['state']]} {ts['deploy_pct']}% ({ts['label_ko']})** | — |",
        "",
        "</div>",
        "</div>",
        "",
        "<small>*공격 자본은 *시간 우위를 행사하는 위기 매수 현금*으로 별도 운용. "
        "T1(VIX 지속)은 40/50/60 단계별 가중치, T2·T3는 0/1 이진. "
        "총 가중치를 3으로 나눠 투입 % 산출, 100% 초과는 cap. "
        "위 카드의 투입 %는 **공격 자본 내부 기준** — 전체 자산 환산과 분할 비율은 페이지 상단 마스터 바 참조 · "
        "[자세히 →](posts/cash-allocation.md)*</small>",
        "",
        "---",
        "",
    ]


def render_tactical_card_en(ts: dict, ks: dict | None = None) -> list[str]:
    mark2 = lambda b: "✅ (×1.0)" if b else "❌ (0)"  # noqa: E731
    drawdown_str = (f"{ts['spx_drawdown_30d_pct']:+.1f}%"
                    if not np.isnan(ts['spx_drawdown_30d_pct']) else "—")
    vix_disp = (f"{ts['vix_now']:.1f} (5d min {ts['vix_5d_min']:.1f})"
                if not np.isnan(ts['vix_now']) else "—")
    cor_skew_disp = (f"{ts['cor90d']:.1f} / {ts['skew']:.1f}"
                     if not np.isnan(ts['cor90d']) else "—")
    t1_mark = ("🟢 " if ts["t1_weight"] == 0 else
               "🟡 " if ts["t1_weight"] == 0.5 else
               "🟠 " if ts["t1_weight"] == 1.0 else "🔴 ") + ts["t1_tier_en"]
    return [
        "### ⚡ Tactical Bucket — Offensive Deploy Signal",
        "",
        f'<div class="tactical-card" markdown>',
        '<div class="dash-tight" markdown>',
        "",
        "| Trigger | Now | Tier / Fired |",
        "|:---|---:|:---:|",
        f"| VIX sustained 5d — 40+ ×½ / 50+ ×1 / 60+ ×1½ | {vix_disp} | {t1_mark} |",
        f"| COR90D > 55 AND SKEW > 150 | {cor_skew_disp} | {mark2(ts['t2'])} |",
        f"| 30-day SPX drawdown ≥ 20% | {drawdown_str} | {mark2(ts['t3'])} |",
        f"| **Tactical bucket deploy** | **{EMOJI[ts['state']]} {ts['deploy_pct']}% ({ts['label_en']})** | — |",
        "",
        "</div>",
        "</div>",
        "",
        "<small>*Tactical bucket holds *offensive cash to monetise the time edge*. "
        "T1 (VIX sustained) is laddered 40/50/60 with weights ½/1/1½; T2 and T3 are binary 0/1. "
        "Total weight ÷ 3 → deploy %, capped at 100. "
        "Deploy % shown above is **internal to the tactical bucket** — see the master bar at the top for the whole-portfolio composite and the split selector · "
        "[Read more →](posts/cash-allocation.md)*</small>",
        "",
        "---",
        "",
    ]


def render_cot_chart(am_short: pd.Series, lev_net: pd.Series, out_path: Path):
    """Asset Manager short (smart money) and Leveraged-Funds net (fast money)
    over the trailing ~12 months, with a zero line. Regenerated live from CFTC."""
    cutoff = am_short.index.max() - pd.DateOffset(months=12)
    am = am_short[am_short.index >= cutoff]
    lv = lev_net[lev_net.index >= cutoff]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.axhline(0, color="#9ca3af", linewidth=0.9, linestyle=":")
    ax.plot(am.index, am.values, color="#0ea5e9", linewidth=2.0,
            label="Asset Mgr short (smart money)")
    ax.plot(lv.index, lv.values, color="#f59e0b", linewidth=2.0,
            label="Leveraged Funds net (fast money)")
    ax.annotate(f"{am.iloc[-1]/1000:,.0f}k", xy=(am.index.max(), float(am.iloc[-1])),
                xytext=(-6, 6), textcoords="offset points", ha="right", fontsize=9,
                color="#0369a1",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                          edgecolor="#0ea5e9", alpha=0.9))
    ax.set_ylabel("Contracts", fontsize=10)
    ax.set_title("COT — E-mini S&P 500: Asset Manager short vs Leveraged Funds net",
                 fontsize=11)
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_cot_card_ko(c: dict) -> list[str]:
    st = _cot_state(c["am_short_pct"])
    lab = ("숏 누적 — 기관 하락 대비" if c["am_short_pct"] >= 70
           else "숏 감소 — 기관 상승 기대" if c["am_short_pct"] <= 30 else "중립")
    return [
        "---",
        "",
        "### COT — S&P 500 기관 포지셔닝",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **Asset Manager 숏** (스마트 머니) | {c['am_short']/1000:,.1f}천 계약 | {EMOJI[st]} {lab} |",
        f"| 숏 4주 변화 (추세) | {c['am_short_chg4']/1000:+,.1f}천 | — |",
        f"| Leveraged Funds 순포지션 (덤 머니) | {c['lev_net']/1000:+,.1f}천 | — |",
        "",
        "</div>",
        "",
        "![기관 포지셔닝 — Asset Manager 숏 vs Leveraged Funds 순](assets/diagrams/cot_sp500.png)",
        "",
        f"<small>*CFTC COT · TFF (화 {c['date']} 포지션 · 금 {c['release']} 발표). **Asset Manager(스마트 머니) 숏이 "
        "누적되면 기관이 하락 보험을 늘리는 중, 줄면 보험을 푸는 중(방향 예측 아님).** Leveraged Funds(덤 머니)는 반대 성향 참고용 · "
        "[자세히 →](posts/cot.md)*</small>",
        "",
    ]


def render_cot_card_en(c: dict) -> list[str]:
    st = _cot_state(c["am_short_pct"])
    lab = ("Shorts building — hedging downside" if c["am_short_pct"] >= 70
           else "Shorts easing — leaning bullish" if c["am_short_pct"] <= 30 else "Neutral")
    return [
        "---",
        "",
        "### COT — S&P 500 institutional positioning",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **Asset Manager short** (smart money) | {c['am_short']/1000:,.1f}k | {EMOJI[st]} {lab} |",
        f"| Short 4-week change (trend) | {c['am_short_chg4']/1000:+,.1f}k | — |",
        f"| Leveraged Funds net (fast money) | {c['lev_net']/1000:+,.1f}k | — |",
        "",
        "</div>",
        "",
        "![Institutional positioning — Asset Mgr short vs Leveraged Funds net](assets/diagrams_en/cot_sp500.png)",
        "",
        f"<small>*CFTC COT · TFF (Tue {c['date']} positions · Fri {c['release']} release). **Asset Managers (smart money) building "
        "shorts = buying more downside insurance; easing shorts = letting it go (not a directional call).** Leveraged Funds (fast money) "
        "shown for contrast · [Read more →](posts/cot.md)*</small>",
        "",
    ]


def render_fedwatch_chart(path: list, out_path: Path):
    """Market-implied policy rate (100 - ZQ price) across the next several
    monthly Fed Funds contracts — the market's expected rate trajectory."""
    import datetime as _dt
    xs = [_dt.date(y, m, 15) for (y, m, _v) in path]
    ys = [v for (_y, _m, v) in path]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.plot(xs, ys, color="#7c3aed", linewidth=2.2, marker="o", markersize=4,
            label="Implied policy rate (100 − ZQ)")
    for x, yv in zip(xs, ys):
        ax.annotate(f"{yv:.2f}", (x, yv), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8, color="#5b21b6")
    ax.set_ylabel("Implied rate (%)", fontsize=10)
    ax.set_title("FedWatch — market-implied Fed policy path (Fed Funds futures)",
                 fontsize=11)
    ax.legend(loc="best", fontsize=9)
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_fedwatch_card_ko(f: dict) -> list[str]:
    fomc = f["next_fomc"]
    fomc_s = f"{fomc.month}/{fomc.day}" if fomc else "—"
    p = f["prob"]
    if p:
        mv = p["move_bp"]
        lean = ("⬇️ 인하 우세" if mv <= -12 else "⬆️ 인상 우세" if mv >= 12 else "➡️ 동결 우세")
        move_cell = f"{mv:+.0f}bp"
    else:
        lean = ("⬆️ 인상 경로" if f["chg_bp"] >= 15 else "⬇️ 인하 경로"
                if f["chg_bp"] <= -15 else "➡️ 횡보")
        move_cell = "—"
    dir6 = ("⬆️ 인상 경로" if f["chg_bp"] >= 15 else "⬇️ 인하 경로"
            if f["chg_bp"] <= -15 else "➡️ 횡보")
    n_moves = abs(f["chg_bp"]) / 25
    return [
        "---",
        "",
        "### FedWatch — 시장의 금리 경로 (Fed Fund 선물)",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **다음 FOMC** ({fomc_s}) | {move_cell} | {lean} |",
        f"| 내재 정책금리 (지금→6개월) | {f['cur']:.2f}% → {f['six']:.2f}% | {dir6} |",
        f"| 6개월 내재 변화 | {f['chg_bp']:+.0f}bp (≈ {n_moves:.1f}회) | — |",
        "",
        "</div>",
        "",
        "![내재 정책금리 경로 (ZQ 선물)](assets/diagrams/fedwatch_path.png)",
        "",
        f"<small>*Fed Fund 선물(ZQ) 내재금리(100−가격), {f['date']} 기준. 회의별 정확한 확률은 "
        "[CME FedWatch](https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html)에서 · "
        "[자세히 →](posts/fedwatch.md)*</small>",
        "",
    ]


def render_fedwatch_card_en(f: dict) -> list[str]:
    fomc = f["next_fomc"]
    fomc_s = f"{fomc.month}/{fomc.day}" if fomc else "—"
    p = f["prob"]
    if p:
        mv = p["move_bp"]
        lean = ("⬇️ Cut leaning" if mv <= -12 else "⬆️ Hike leaning" if mv >= 12
                else "➡️ Hold leaning")
        move_cell = f"{mv:+.0f}bp"
    else:
        lean = ("⬆️ Tightening path" if f["chg_bp"] >= 15 else "⬇️ Easing path"
                if f["chg_bp"] <= -15 else "➡️ Flat")
        move_cell = "—"
    dir6 = ("⬆️ Tightening" if f["chg_bp"] >= 15 else "⬇️ Easing"
            if f["chg_bp"] <= -15 else "➡️ Flat")
    n_moves = abs(f["chg_bp"]) / 25
    return [
        "---",
        "",
        "### FedWatch — market-implied rate path (Fed Funds futures)",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **Next FOMC** ({fomc_s}) | {move_cell} | {lean} |",
        f"| Implied policy rate (now → 6mo) | {f['cur']:.2f}% → {f['six']:.2f}% | {dir6} |",
        f"| 6-month implied change | {f['chg_bp']:+.0f}bp (≈ {n_moves:.1f} moves) | — |",
        "",
        "</div>",
        "",
        "![Market-implied policy rate path (ZQ futures)](assets/diagrams_en/fedwatch_path.png)",
        "",
        f"<small>*From Fed Funds futures (ZQ) implied rate (100 − price), as of {f['date']}. "
        "For exact per-meeting probabilities see [CME FedWatch](https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html) · "
        "[Read more →](posts/fedwatch.md)*</small>",
        "",
    ]


def render_move_chart(s: pd.Series, out_path: Path):
    """MOVE (bond volatility) over the trailing year, with the calm/stressed/
    convulsion reference lines. Regenerated live from Yahoo each build."""
    fig, ax = plt.subplots(figsize=(12, 4.2))
    for lvl, col in [(80, "#1D9E75"), (120, "#C99A2E"), (160, "#D85A30")]:
        ax.axhline(lvl, color=col, linewidth=0.8, linestyle="--", alpha=0.6)
        ax.annotate(str(lvl), xy=(s.index[0], lvl), fontsize=8, color=col, va="bottom", ha="left")
    ax.plot(s.index, s.values, color="#4a2f9e", linewidth=2.0, label="MOVE")
    v = float(s.iloc[-1])
    ax.annotate(f"{v:.0f}", xy=(s.index[-1], v), xytext=(-6, 6), textcoords="offset points",
                ha="right", fontsize=9, color="#4a2f9e",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#7c3aed", alpha=0.9))
    ax.set_ylabel("MOVE (bp)", fontsize=10)
    ax.set_title("MOVE — bond-market volatility (implied Treasury yield vol)", fontsize=11)
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_move_card_ko(m: dict) -> list[str]:
    st = _move_state(m["value"])
    return [
        "---",
        "",
        "### MOVE — 채권시장의 VIX",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **MOVE 지수** | {m['value']:.0f} | {EMOJI[st]} {_move_label_ko(m['value'])} |",
        f"| 4주 변화 | {m['chg']:+.0f} | — |",
        f"| 1년 백분위 | {m['pct']:.0f}% | — |",
        "",
        "</div>",
        "",
        "![MOVE 추이 (채권 변동성)](assets/diagrams/move_index.png)",
        "",
        f"<small>*ICE BofA MOVE — 미 국채 금리의 예상 변동성(단위 bp), {m['date']} 기준. "
        "80 미만 평온 · 160 초과 발작. VIX와 갈라지면 채권 보험료만 따로 오른 상태 · "
        "[자세히 →](posts/move-index.md)*</small>",
        "",
    ]


def render_move_card_en(m: dict) -> list[str]:
    st = _move_state(m["value"])
    return [
        "---",
        "",
        "### MOVE — the bond market's VIX",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **MOVE Index** | {m['value']:.0f} | {EMOJI[st]} {_move_label_en(m['value'])} |",
        f"| 4-week change | {m['chg']:+.0f} | — |",
        f"| 1-year percentile | {m['pct']:.0f}% | — |",
        "",
        "</div>",
        "",
        "![MOVE trend (bond volatility)](assets/diagrams_en/move_index.png)",
        "",
        f"<small>*ICE BofA MOVE — implied volatility of US Treasury yields (in bp), as of {m['date']}. "
        "Below 80 calm · above 160 convulsion. A divergence from VIX means bond insurance has repriced on its own · "
        "[Read more →](posts/move-index.md)*</small>",
        "",
    ]


def render_credit_dispersion(series: dict, out_path: Path):
    """HY / single-B / CCC OAS (bp) over the trailing ~12 months with the
    CCC-B dispersion band shaded. Regenerated live each build from FRED so
    the reader can watch the daily trend, not just today's snapshot."""
    hy, b, ccc = series["hy"], series["b"], series["ccc"]
    cutoff = hy.index.max() - pd.DateOffset(months=12)
    hy, b, ccc = hy[hy.index >= cutoff], b[b.index >= cutoff], ccc[ccc.index >= cutoff]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    common = ccc.index.intersection(b.index)
    if len(common):
        ax.fill_between(common, b.reindex(common).values, ccc.reindex(common).values,
                        color="#D85A30", alpha=0.08, linewidth=0)
    ax.plot(ccc.index, ccc.values, color="#D85A30", linewidth=2.2, label="CCC & lower")
    ax.plot(b.index, b.values, color="#C99A2E", linewidth=2.0, label="Single-B")
    ax.plot(hy.index, hy.values, color="#1D9E75", linewidth=2.0, label="HY index")
    if len(common):
        d = common.max()
        gap = float(ccc.reindex(common).iloc[-1] - b.reindex(common).iloc[-1])
        ax.annotate(f"CCC−B gap ≈ {gap:.0f}bp",
                    xy=(d, float(ccc.reindex(common).iloc[-1])),
                    xytext=(-8, -6), textcoords="offset points", ha="right",
                    fontsize=9, color="#7A2E12",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              edgecolor="#D85A30", alpha=0.9))
    ax.set_ylabel("OAS (bp)", fontsize=10)
    ax.set_title("Credit spreads by rating — the CCC−B gap is the dispersion signal",
                 fontsize=11)
    ax.legend(loc="upper left", fontsize=9, ncol=3)
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()


def render_credit_card_ko(cd: dict) -> list[str]:
    lvl, gap = _credit_state(cd["hy"], cd["gap_ytd"])
    lvl_label = {"ok": "낮음 (보상 얇음)", "caution": "확대 — 경계", "danger": "급확대 — 신용 스트레스"}[lvl]
    gap_label = {"ok": "안정", "caution": "확대 조짐", "danger": "확대 중"}[gap]
    stamp = f" · {cd['date']} 기준" + ("" if cd.get("live") else " (스냅샷)")
    return [
        "---",
        "",
        "### 신용 스프레드 — 분산 신호",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **HY OAS** (지수 레벨) | {cd['hy']:.0f}bp | {'⚪' if lvl == 'ok' else EMOJI[lvl]} {lvl_label} |",  # low HY is not 🟢-safe
        f"| **CCC−B 격차** (분산) | {cd['gap']:.0f}bp | {EMOJI[gap]} {gap_label} |",
        f"| 올해 격차 변화 | {cd['gap_ytd']:+.0f}bp | — |",
        "",
        "</div>",
        "",
        *(["![등급별 스프레드 추이 — HY · 단일B · CCC](assets/diagrams/credit_dispersion.png)", ""]
          if cd.get("series") else []),
        f"<small>*ICE BofA 등급별 OAS (FRED){stamp}. 지수 스프레드가 낮아도 CCC−B 격차가 "
        "벌어지면 바닥 등급의 신용 보험료가 이미 오르는 중(시점 예측 아님) · "
        "[자세히 →](posts/credit-spreads.md)*</small>",
        "",
    ]


def render_credit_card_en(cd: dict) -> list[str]:
    lvl, gap = _credit_state(cd["hy"], cd["gap_ytd"])
    lvl_label = {"ok": "Low (thin compensation)", "caution": "Widening — caution", "danger": "Blowing out — credit stress"}[lvl]
    gap_label = {"ok": "Stable", "caution": "Widening", "danger": "Widening fast"}[gap]
    stamp = f" · as of {cd['date']}" + ("" if cd.get("live") else " (snapshot)")
    return [
        "---",
        "",
        "### Credit spreads — dispersion signal",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **HY OAS** (index level) | {cd['hy']:.0f}bp | {'⚪' if lvl == 'ok' else EMOJI[lvl]} {lvl_label} |",  # low HY is not 🟢-safe
        f"| **CCC−B gap** (dispersion) | {cd['gap']:.0f}bp | {EMOJI[gap]} {gap_label} |",
        f"| Gap change this year | {cd['gap_ytd']:+.0f}bp | — |",
        "",
        "</div>",
        "",
        *(["![Credit spreads by rating — HY · single-B · CCC](assets/diagrams_en/credit_dispersion.png)", ""]
          if cd.get("series") else []),
        f"<small>*ICE BofA OAS by rating (FRED){stamp}. Even with a low index spread, a widening "
        "CCC−B gap means credit insurance on the lowest ratings is already getting pricier (not a timing call) · "
        "[Read more →](posts/credit-spreads.md)*</small>",
        "",
    ]


# Real SPX index options (^SPX, URL-encoded). Yahoo serves this chain now
# (verified: 53 expiries, full OI/IV) — the actual dealer-hedged, European,
# cash-settled book, deeper strike ladder than the old SPY proxy. ^GSPC does
# NOT return options; SPY did but was a 1/10-notional proxy.
YF_OPTIONS = "https://query2.finance.yahoo.com/v7/finance/options/%5ESPX"


def _bs_gamma(S, K, T, sigma, r=0.043):
    """Black–Scholes gamma of one option (per unit of underlying)."""
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return 0.0
    d1 = (np.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * np.sqrt(T))
    pdf = np.exp(-0.5 * d1 * d1) / np.sqrt(2.0 * np.pi)
    return float(pdf / (S * sigma * np.sqrt(T)))


def _yahoo_5m(ticker: str) -> pd.Series:
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           "?interval=5m&range=5d&includePrePost=true")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.load(r)["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(NY)
    return pd.Series(res["indicators"]["quote"][0]["close"], index=idx).dropna()


def fetch_es_implied(spx_close: float, close_date: str) -> dict | None:
    """SPX level implied by ES futures since the last cash close: ES now minus
    the ES−SPX basis at the 16:00 ET close. Globex trades overnight, so this is
    what has already moved before the open. An observation, not a forecast.
    None if ES hasn't printed since the close or the feed fails."""
    try:
        close_t = pd.Timestamp(close_date, tz=NY) + pd.Timedelta(hours=16)
        es = _yahoo_5m("ES%3DF")
        at_close = es[es.index < close_t]       # the 15:55 bar closes at 16:00
        if not len(at_close) or es.index[-1] <= close_t:
            return None
        basis = float(at_close.iloc[-1]) - spx_close
        implied = float(es.iloc[-1]) - basis
        return {
            "es": float(es.iloc[-1]),
            "es_chg": float((es.iloc[-1] / at_close.iloc[-1] - 1) * 100),
            "es_time": es.index[-1].strftime("%m/%d %H:%M ET"),
            "basis": basis,
            "spx_implied": implied,
            "spx_implied_chg": (implied / spx_close - 1) * 100,
        }
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] ES pre-market unavailable ({e})")
        return None


def fetch_gex(r_rate: float = 0.043) -> dict | None:
    """Live dealer-gamma snapshot from Yahoo ^SPX index option chains.
    Aggregates the nearest ~6 expiries, computes net GEX under the naive
    dealer convention (long calls / short puts), the gamma-flip level, the
    long/short-gamma regime, and Max Pain. The GEX *sign* is fragile, so the
    tile is framed as a REGIME read (ripple, not wave) — never a trade signal.
    Returns None on any failure so the tile is simply omitted."""
    import datetime as _dt
    import http.cookiejar
    from collections import defaultdict
    try:
        if not _gex_window_open():
            raise ValueError("outside the 07:00–16:15 ET trading-day window "
                             "(Yahoo's after-close chain is unreliable); keeping the last good read")
        # Yahoo's v7 options endpoint now needs a cookie + crumb (the v8 chart
        # API used elsewhere doesn't). Do the standard handshake once.
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        op.addheaders = [("User-Agent", "Mozilla/5.0")]
        try:
            op.open("https://fc.yahoo.com", timeout=10)
        except Exception:  # noqa: BLE001  (this call is expected to error but sets the cookie)
            pass
        crumb = op.open("https://query2.finance.yahoo.com/v1/test/getcrumb",
                        timeout=10).read().decode()
        _cq = urllib.parse.quote(crumb)
        d0 = json.load(op.open(f"{YF_OPTIONS}?crumb={_cq}", timeout=25))
        oc = d0["optionChain"]["result"][0]
        spot = float(oc["quote"]["regularMarketPrice"])
        if not (1000 <= spot <= 10000):
            raise ValueError(f"SPX spot {spot} out of range")
        now = _dt.datetime.now(_dt.timezone.utc)
        # Yahoo stamps each expiry at 00:00 UTC of its date; the option settles
        # at that day's 16:00 ET cash close. The next expiry still to settle
        # (today's 0DTE in the session, tomorrow's after the close) belongs to
        # the 0DTE tile, so this regime read takes the 5 expiries after it.
        # Seconds-based T: integer .days used to also drop the following expiry
        # whenever this ran before ~20:00 ET (brief at 07:30, intraday deploys).
        closes = []
        for ed in oc.get("expirationDates", []):
            d = _dt.datetime.fromtimestamp(ed, _dt.timezone.utc).date()
            close = _dt.datetime.combine(d, _dt.time(16, 0), tzinfo=NY)
            if close > now:
                closes.append((ed, close))
        expiries = closes[1:6]
        if not expiries:
            raise ValueError("no expiries")
        rows = []                       # (strike, call_oi, put_oi, call_iv, put_iv, T)
        coi_by_k: dict = defaultdict(float)
        poi_by_k: dict = defaultdict(float)
        iv_by_k: dict = defaultdict(list)
        T_by_k: dict = defaultdict(list)
        for ed, close in expiries:
            T = (close - now).total_seconds() / (365 * 24 * 3600)
            dd = json.load(op.open(f"{YF_OPTIONS}?date={ed}&crumb={_cq}", timeout=25))
            opt = dd["optionChain"]["result"][0]["options"][0]
            calls = {float(c["strike"]): c for c in opt.get("calls", [])}
            puts = {float(p["strike"]): p for p in opt.get("puts", [])}
            for k in set(calls) | set(puts):
                c = calls.get(k, {})
                p = puts.get(k, {})
                coi = float(c.get("openInterest") or 0)
                poi = float(p.get("openInterest") or 0)
                civ = float(c.get("impliedVolatility") or 0)
                piv = float(p.get("impliedVolatility") or 0)
                rows.append((k, coi, poi, civ, piv, T))
                coi_by_k[k] += coi
                poi_by_k[k] += poi
                for iv in (civ, piv):
                    if iv > 0:
                        iv_by_k[k].append(iv)
                T_by_k[k].append(T)
        if len(rows) < 20:
            raise ValueError("too few option rows")
        # Data-quality guard. Yahoo's overnight chain-rebuild window (~04:00 ET,
        # which the daily scheduled deploy at 08:03 UTC lands squarely inside)
        # returns the full strike skeleton with null openInterest / implied-
        # Volatility. Without this check GEX computes to a flat ~0 profile and
        # silently overwrites the last good chart with an empty one. Require a
        # minimum of strikes actually carrying OI+IV, else skip the tile so the
        # previous good render is simply left referenced (None -> tile omitted).
        usable = sum(1 for (k, coi, poi, civ, piv, T) in rows
                     if (coi and civ > 0) or (poi and piv > 0))
        if usable < 20:
            raise ValueError(f"chain present but OI/IV empty (usable={usable})")

        def net_gex_at(S):
            g = 0.0
            for (k, coi, poi, civ, piv, T) in rows:
                gc = _bs_gamma(S, k, T, civ, r_rate) if (civ > 0 and coi) else 0.0
                gp = _bs_gamma(S, k, T, piv, r_rate) if (piv > 0 and poi) else 0.0
                g += (gc * coi - gp * poi) * 100 * S * S * 0.01
            return g

        cur = net_gex_at(spot)                       # $ per 1% move
        if cur == 0.0:                               # belt-and-suspenders on empty data
            raise ValueError("net GEX exactly 0 (empty chain)")
        lo, hi, steps = spot * 0.88, spot * 1.12, 40
        prev_s, prev_g, flip = lo, net_gex_at(lo), None
        for i in range(1, steps + 1):
            s = lo + (hi - lo) * i / steps
            g = net_gex_at(s)
            if (prev_g < 0) != (g < 0) and (g - prev_g) != 0:
                flip = prev_s + (hi - lo) / steps * (0 - prev_g) / (g - prev_g)
                break
            prev_s, prev_g = s, g

        ks_all = sorted(set(coi_by_k) | set(poi_by_k))

        def pain(S):
            return sum(coi_by_k[k] * max(0.0, S - k) + poi_by_k[k] * max(0.0, k - S)
                       for k in ks_all)
        max_pain = min(ks_all, key=pain) if ks_all else None

        prof = []
        for k in ks_all:
            if spot * 0.85 <= k <= spot * 1.15:
                Tm = float(np.mean(T_by_k[k])) if T_by_k[k] else 0.05
                ivm = float(np.mean(iv_by_k[k])) if iv_by_k[k] else 0.0
                g_one = _bs_gamma(spot, k, Tm, ivm, r_rate) if ivm > 0 else 0.0
                prof.append((k, (g_one * coi_by_k[k] - g_one * poi_by_k[k])
                             * 100 * spot * spot * 0.01))
        ivs = [iv for (k, coi, poi, civ, piv, T) in rows for iv in (civ, piv) if iv > 0]
        result = {
            "spot": spot,
            "net_bn": cur / 1e9,
            "regime": "long" if cur > 0 else "short",
            "flip": flip,
            "max_pain": max_pain,
            "date": now.strftime("%Y-%m-%d"),
            "asof_et": now.astimezone(NY).strftime("%Y-%m-%d %H:%M"),
            # Diagnostics, so a bad read can be traced to OI or IV.
            "usable": usable,
            "call_oi": float(sum(coi_by_k.values())),
            "put_oi": float(sum(poi_by_k.values())),
            "iv_med": float(np.median(ivs)) if ivs else None,
            "profile": prof,
        }
        if not _gex_plausible(result):
            raise ValueError(
                f"degenerate read (net {cur / 1e9:+.2f}B, flip {flip}, "
                f"max_pain {max_pain}, spot {spot:.0f})")
        return result
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] GEX fetch failed ({e}); tile skipped")
        return None


def _gex_plausible(g: dict) -> bool:
    """Reject a present-but-degenerate read (the failure behind the tile showing
    +0.0B / flip — / an implausible Max Pain). A meaningful dealer-gamma read has
    Max Pain sitting in the open-interest mass near spot, and is not a flat
    net-~0 profile with no gamma flip anywhere in the ±12% window. Such reads
    (sparse or asymmetric OI, near-cancelling IVs from a half-rebuilt Yahoo
    chain) must never be shown OR cached, or they poison the last-good snapshot."""
    try:
        spot = float(g["spot"])
        mp = g.get("max_pain")
        # ±12%: the degraded evening reads of 2026-10-27/28 had max pain 6,700
        # against spot ~7,720 (−13%) and still carried a flip; tighter would
        # risk rejecting real reads after a fast ~10% drop. The evening
        # signature (small positive net, flip just below spot) is caught by the
        # time window, not here.
        if mp is None or not (spot * 0.88 <= float(mp) <= spot * 1.12):
            return False
        if abs(float(g.get("net_bn") or 0.0)) < 0.05:
            return False
        return True
    except Exception:  # noqa: BLE001
        return False


def fetch_gex_0dte(r_rate: float = 0.043) -> dict | None:
    """Intraday 0DTE dealer-gamma read — the NEAREST SPX expiry only, with a
    sub-day time-to-expiry so 0DTE's outsized gamma (~1/sqrt(T)) is captured.
    The multi-expiry regime tile (fetch_gex) SKIPS same-day expiry (integer-day
    T rounds to 0), so this is a separate, complementary read. Live only during
    the SPX session (09:30–16:00 America/New_York, DST-aware); outside it the caller
    falls back to the last live snapshot (_load_gex0_cache), shown labelled as such."""
    import datetime as _dt
    import http.cookiejar
    from collections import defaultdict
    try:
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        op.addheaders = [("User-Agent", "Mozilla/5.0")]
        try:
            op.open("https://fc.yahoo.com", timeout=10)
        except Exception:  # noqa: BLE001  (expected error; sets the cookie)
            pass
        crumb = op.open("https://query2.finance.yahoo.com/v1/test/getcrumb",
                        timeout=10).read().decode()
        _cq = urllib.parse.quote(crumb)
        d0 = json.load(op.open(f"{YF_OPTIONS}?crumb={_cq}", timeout=25))
        oc = d0["optionChain"]["result"][0]
        spot = float(oc["quote"]["regularMarketPrice"])
        if not (1000 <= spot <= 10000):
            raise ValueError(f"SPX spot {spot} out of range")
        expiries = list(oc.get("expirationDates", []))
        if not expiries:
            raise ValueError("no expiries")
        ed = expiries[0]                       # nearest expiry = today's 0DTE on a trading day
        now = _dt.datetime.now(_dt.timezone.utc)
        now_ny = now.astimezone(NY)
        exp_date = _dt.datetime.fromtimestamp(ed, _dt.timezone.utc).date()
        dte = (exp_date - now_ny.date()).days
        if dte != 0:
            raise ValueError(f"nearest expiry is {dte}DTE (no 0DTE session now)")
        # SPX trades 09:30–16:00 America/New_York and settles at the cash close.
        # zoneinfo keeps this right across DST (16:00 ET = 20:00 UTC summer, 21:00 UTC winter).
        sess_open = _dt.datetime.combine(exp_date, _dt.time(9, 30), tzinfo=NY)
        exp_close = _dt.datetime.combine(exp_date, _dt.time(16, 0), tzinfo=NY)
        if now < sess_open:
            raise ValueError("0DTE not live (before the 09:30 ET open)")
        # Seconds to close, floored below so gamma stays finite in the final minutes.
        secs = (exp_close - now).total_seconds()
        if secs <= 600:
            raise ValueError(f"0DTE not live (secs_to_close={secs:.0f})")
        T = secs / (365 * 24 * 3600)
        dd = json.load(op.open(f"{YF_OPTIONS}?date={ed}&crumb={_cq}", timeout=25))
        opt = dd["optionChain"]["result"][0]["options"][0]
        calls = {float(c["strike"]): c for c in opt.get("calls", [])}
        puts = {float(p["strike"]): p for p in opt.get("puts", [])}
        rows = []
        coi_by_k: dict = defaultdict(float)
        poi_by_k: dict = defaultdict(float)
        vol_by_k: dict = defaultdict(float)      # today's 0DTE volume — updates intraday, unlike OI
        for k in set(calls) | set(puts):
            c = calls.get(k, {})
            p = puts.get(k, {})
            coi = float(c.get("openInterest") or 0)
            poi = float(p.get("openInterest") or 0)
            civ = float(c.get("impliedVolatility") or 0)
            piv = float(p.get("impliedVolatility") or 0)
            rows.append((k, coi, poi, civ, piv))
            coi_by_k[k] += coi
            poi_by_k[k] += poi
            vol_by_k[k] += float(c.get("volume") or 0) + float(p.get("volume") or 0)
        usable = sum(1 for (k, coi, poi, civ, piv) in rows
                     if (coi and civ > 0) or (poi and piv > 0))
        if usable < 15:
            raise ValueError(f"0DTE chain present but OI/IV empty (usable={usable})")

        def net_gex_at(S):
            g = 0.0
            for (k, coi, poi, civ, piv) in rows:
                gc = _bs_gamma(S, k, T, civ, r_rate) if (civ > 0 and coi) else 0.0
                gp = _bs_gamma(S, k, T, piv, r_rate) if (piv > 0 and poi) else 0.0
                g += (gc * coi - gp * poi) * 100 * S * S * 0.01
            return g

        cur = net_gex_at(spot)
        if cur == 0.0:
            raise ValueError("0DTE net GEX exactly 0 (empty chain)")
        # 0DTE gamma concentrates near ATM, so search a tight ±3% band for the flip.
        lo, hi, steps = spot * 0.97, spot * 1.03, 40
        prev_s, prev_g, flip = lo, net_gex_at(lo), None
        for i in range(1, steps + 1):
            s = lo + (hi - lo) * i / steps
            g = net_gex_at(s)
            if (prev_g < 0) != (g < 0) and (g - prev_g) != 0:
                flip = prev_s + (hi - lo) / steps * (0 - prev_g) / (g - prev_g)
                break
            prev_s, prev_g = s, g
        near = [k for k in sorted(set(coi_by_k) | set(poi_by_k))
                if spot * 0.9 <= k <= spot * 1.1]

        # OI-based Max Pain (prior-close OI) — sanity-checks the net-GEX read below.
        def pain(S):
            return sum(coi_by_k[k] * max(0.0, S - k) + poi_by_k[k] * max(0.0, k - S)
                       for k in near)
        oi_pin = min(near, key=pain) if near else None
        if oi_pin is None or not (spot * 0.9 <= oi_pin <= spot * 1.1):
            raise ValueError(f"0DTE OI Max Pain {oi_pin} implausible vs spot {spot:.0f}")

        # LIVE volume-based pin: today's most-active near-ATM (±5%) 0DTE strike.
        # Volume (unlike OI) updates intraday, so this reflects TODAY's flow. It is
        # a LOCATION, not a sign — 0DTE flow is roughly balanced, so no long/short
        # claim is drawn from it; needs a floor of activity to be meaningful.
        vnear = [k for k in vol_by_k if spot * 0.95 <= k <= spot * 1.05]
        vol_total = sum(vol_by_k[k] for k in vnear)
        vol_pin = (max(vnear, key=lambda k: vol_by_k[k])
                   if (vnear and vol_total >= 500) else None)
        return {
            "spot": spot,
            "net_bn": cur / 1e9,            # OI-based (prior close) — positioning into expiry
            "regime": "long" if cur > 0 else "short",
            "flip": flip,                   # OI-based
            "vol_pin": vol_pin,             # volume-based (today, live) — location only
            "vol_near": vol_total,
            "dte": dte,
            "hours": secs / 3600.0,
            "date": now_ny.strftime("%Y-%m-%d"),
            "asof_et": now_ny.strftime("%Y-%m-%d %H:%M"),
            "live": True,
        }
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] 0DTE GEX live read unavailable ({e}); using last intraday snapshot")
        return None


def _save_gex0_cache(g: dict) -> None:
    """Publish the last LIVE 0DTE read (gh-pages is the store, like GEX_CACHE)."""
    try:
        GEX0_CACHE.parent.mkdir(parents=True, exist_ok=True)
        GEX0_CACHE.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] could not write 0DTE cache ({e})")


def _load_gex0_cache(max_age_days: int = 7) -> dict | None:
    """Outside the session, reload the last live 0DTE read from the published site,
    mark it not-live, and re-write it locally so the next deploy keeps it on the site."""
    try:
        req = urllib.request.Request(GEX0_CACHE_URL, headers={"User-Agent": "Mozilla/5.0"})
        g = json.load(urllib.request.urlopen(req, timeout=15))
        if not all(k in g for k in ("spot", "net_bn", "regime", "asof_et")):
            print("  [WARN] cached 0DTE snapshot incomplete; tile omitted")
            return None
        asof = datetime.strptime(g["asof_et"], "%Y-%m-%d %H:%M").replace(tzinfo=NY)
        if (datetime.now(NY) - asof).days > max_age_days:
            print(f"  [WARN] cached 0DTE snapshot too old ({g['asof_et']} ET); tile omitted")
            return None
        g["live"] = False
        _save_gex0_cache(g)
        return g
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] 0DTE snapshot reload failed ({e}); tile omitted")
        return None


def _peek_gex0_published() -> dict | None:
    """Read the published 0DTE snapshot as-is (for the intraday series); None if absent."""
    try:
        req = urllib.request.Request(GEX0_CACHE_URL, headers={"User-Agent": "Mozilla/5.0"})
        return json.load(urllib.request.urlopen(req, timeout=15))
    except Exception:  # noqa: BLE001
        return None


def _gex0_add_series(g: dict) -> None:
    """Append this live read to today's intraday series (reset when the date changes)."""
    prev = _peek_gex0_published()
    series = list(prev.get("series") or []) if (prev and prev.get("date") == g["date"]) else []
    hhmm = g["asof_et"][11:16]
    series = [p for p in series if p[0] != hhmm]
    series.append([hhmm, round(g["net_bn"], 2), round(g["spot"], 1),
                   round(g["flip"], 1) if g.get("flip") else None])
    series.sort(key=lambda p: p[0])
    g["series"] = series


def fetch_gex_0dte_next(r_rate: float = 0.043) -> dict | None:
    """Preview of the NEXT regular session's 0DTE gamma, from the current chain of
    that expiry. Open interest here is the prior close (it only refreshes overnight),
    so this is a rough read of how positioning looks going into the open — not a
    forecast. T is taken at that session's 09:30 ET open (6.5 h to the cash close).
    Also returns net GEX if SPX opens -2%..+2% from the current level."""
    import datetime as _dt
    import http.cookiejar
    from collections import defaultdict
    try:
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        op.addheaders = [("User-Agent", "Mozilla/5.0")]
        try:
            op.open("https://fc.yahoo.com", timeout=10)
        except Exception:  # noqa: BLE001  (expected error; sets the cookie)
            pass
        crumb = op.open("https://query2.finance.yahoo.com/v1/test/getcrumb",
                        timeout=10).read().decode()
        _cq = urllib.parse.quote(crumb)
        d0 = json.load(op.open(f"{YF_OPTIONS}?crumb={_cq}", timeout=25))
        oc = d0["optionChain"]["result"][0]
        spot = float(oc["quote"]["regularMarketPrice"])
        if not (1000 <= spot <= 10000):
            raise ValueError(f"SPX spot {spot} out of range")
        now = _dt.datetime.now(_dt.timezone.utc)
        now_ny = now.astimezone(NY)
        ed = exp_date = None
        for e in oc.get("expirationDates", []):
            d = _dt.datetime.fromtimestamp(e, _dt.timezone.utc).date()
            sess_open = _dt.datetime.combine(d, _dt.time(9, 30), tzinfo=NY)
            if sess_open > now:                 # first session that has not opened yet
                ed, exp_date = e, d
                break
        if ed is None:
            raise ValueError("no upcoming expiry")
        if (exp_date - now_ny.date()).days > 4:
            raise ValueError(f"next expiry {exp_date} too far for a next-session read")
        T = 6.5 / (365 * 24)                    # at that session's open
        dd = json.load(op.open(f"{YF_OPTIONS}?date={ed}&crumb={_cq}", timeout=25))
        opt = dd["optionChain"]["result"][0]["options"][0]
        calls = {float(c["strike"]): c for c in opt.get("calls", [])}
        puts = {float(p["strike"]): p for p in opt.get("puts", [])}
        rows = []
        coi_by_k: dict = defaultdict(float)
        poi_by_k: dict = defaultdict(float)
        for k in set(calls) | set(puts):
            c = calls.get(k, {})
            p = puts.get(k, {})
            coi = float(c.get("openInterest") or 0)
            poi = float(p.get("openInterest") or 0)
            civ = float(c.get("impliedVolatility") or 0)
            piv = float(p.get("impliedVolatility") or 0)
            rows.append((k, coi, poi, civ, piv))
            coi_by_k[k] += coi
            poi_by_k[k] += poi
        usable = sum(1 for (k, coi, poi, civ, piv) in rows
                     if (coi and civ > 0) or (poi and piv > 0))
        if usable < 15:
            raise ValueError(f"next-session chain OI/IV too thin (usable={usable})")

        def net_gex_at(S):
            g = 0.0
            for (k, coi, poi, civ, piv) in rows:
                gc = _bs_gamma(S, k, T, civ, r_rate) if (civ > 0 and coi) else 0.0
                gp = _bs_gamma(S, k, T, piv, r_rate) if (piv > 0 and poi) else 0.0
                g += (gc * coi - gp * poi) * 100 * S * S * 0.01
            return g

        cur = net_gex_at(spot)
        if cur == 0.0:
            raise ValueError("next-session net GEX exactly 0")
        lo, hi, steps = spot * 0.97, spot * 1.03, 40
        prev_s, prev_g, flip = lo, net_gex_at(lo), None
        for i in range(1, steps + 1):
            x = lo + (hi - lo) * i / steps
            gx = net_gex_at(x)
            if (prev_g < 0) != (gx < 0) and (gx - prev_g) != 0:
                flip = prev_s + (hi - lo) / steps * (0 - prev_g) / (gx - prev_g)
                break
            prev_s, prev_g = x, gx
        near = [k for k in sorted(set(coi_by_k) | set(poi_by_k)) if spot * 0.95 <= k <= spot * 1.05]
        oi_peak = max(near, key=lambda k: coi_by_k[k] + poi_by_k[k]) if near else None
        scen = [[pct, round(net_gex_at(spot * (1 + pct / 100)) / 1e9, 2)] for pct in (-2, -1, 0, 1, 2)]
        # Before the open `spot` is the last cash close; ES has traded since.
        # Re-read the same open-interest map at the ES-implied level.
        close_date = _dt.datetime.fromtimestamp(
            int(oc["quote"]["regularMarketTime"]), NY).strftime("%Y-%m-%d")
        pre = fetch_es_implied(spot, close_date)
        if pre:
            pre["net_bn"] = net_gex_at(pre["spx_implied"]) / 1e9
            pre["regime"] = "long" if pre["net_bn"] > 0 else "short"
        return {
            "exp_date": exp_date.isoformat(),
            "spot": spot,
            "net_bn": cur / 1e9,
            "regime": "long" if cur > 0 else "short",
            "flip": flip,
            "oi_peak": oi_peak,
            "scen": scen,
            "pre": pre,
        }
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] next-session 0DTE preview unavailable ({e})")
        return None


def render_gex0_trend_chart(series: list, out_path: Path) -> bool:
    """Today's intraday 0DTE net GEX (one point per hourly deploy)."""
    if not series or len(series) < 2:
        return False
    xs = [p[0] for p in series]
    ys = [p[1] for p in series]
    fig, ax = plt.subplots(figsize=(12, 3.2))
    ax.axhline(0, color="#888", linewidth=0.8)
    ax.plot(xs, ys, color="#4a2f9e", linewidth=1.8, marker="o")
    for x, y in zip(xs, ys):
        ax.annotate(f"{y:+.1f}B", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=9, color="#1D9E75" if y >= 0 else "#D85A30")
    ax.set_ylabel("0DTE net GEX ($bn / 1%)")
    ax.set_xlabel("ET")
    ax.set_title("0DTE net GEX through today's session (above 0 = long gamma, below = short)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path, dpi=110)
    plt.close(fig)
    return True


def _gex0_pre_row(n: dict, lang: str) -> list[str]:
    """Table row: the same prior-close OI map read at the ES-implied SPX level."""
    pre = n.get("pre")
    if not pre:
        return []
    flip = n.get("flip")
    above = flip and pre["spx_implied"] >= flip
    if lang == "ko":
        reg = "🟢 롱 감마" if pre["regime"] == "long" else "🔴 숏 감마"
        side = "" if not flip else (" · 플립 위" if above else " · 플립 아래")
        return [f"| 프리마켓 반영 (ES 환산 SPX, {pre['es_time']}) | "
                f"{pre['spx_implied']:,.0f} ({pre['spx_implied_chg']:+.1f}%) · {pre['net_bn']:+.1f}B | {reg}{side} |"]
    reg = "🟢 Long gamma" if pre["regime"] == "long" else "🔴 Short gamma"
    side = "" if not flip else (" · above the flip" if above else " · below the flip")
    return [f"| Pre-market (ES-implied SPX, {pre['es_time']}) | "
            f"{pre['spx_implied']:,.0f} ({pre['spx_implied_chg']:+.1f}%) · {pre['net_bn']:+.1f}B | {reg}{side} |"]


def _gex0_next_rows_ko(n: dict) -> list[str]:
    reg = "🟢 롱 감마" if n["regime"] == "long" else "🔴 숏 감마"
    flip_s = f"{n['flip']:.0f}" if n.get("flip") else "—"
    peak_s = f"{n['oi_peak']:.0f}" if n.get("oi_peak") else "—"
    scen = " · ".join(f"{p:+d}% {v:+.1f}B" if p else f"0% {v:+.1f}B" for p, v in n["scen"])
    d = n["exp_date"][5:].replace("-", "/").lstrip("0")
    return [
        f"#### 다음 정규장({d}) 0DTE 포지션 지형 — 전일 미결제약정 기준",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **개장 시점 국면** (종가 레벨 넷 GEX) | {n['net_bn']:+.1f}B | {reg} |",
        f"| 감마 플립 / 종가 | {flip_s} / {n['spot']:.0f} | "
        f"{'플립 위에서 출발' if (n.get('flip') and n['spot'] >= n['flip']) else '플립 아래에서 출발' if n.get('flip') else '—'} |",
        f"| 미결제약정 최대 집중 행사가 | {peak_s} | 끌림 후보(위치) |",
        *_gex0_pre_row(n, "ko"),
        "",
        "</div>",
        "",
        f"<small>**개장 갭 시나리오**(넷 GEX): {scen}. 미결제약정은 전일 종가 기준이라 밤사이·개장 후 포지션 변화는 반영되지 않습니다. "
        "방향 예측이 아니라 개장 전 포지션 지형을 대략 보는 용도입니다.</small>",
        "",
    ]


def _gex0_next_rows_en(n: dict) -> list[str]:
    reg = "🟢 Long gamma" if n["regime"] == "long" else "🔴 Short gamma"
    flip_s = f"{n['flip']:.0f}" if n.get("flip") else "—"
    peak_s = f"{n['oi_peak']:.0f}" if n.get("oi_peak") else "—"
    scen = " · ".join(f"{p:+d}% {v:+.1f}B" if p else f"0% {v:+.1f}B" for p, v in n["scen"])
    t = datetime.strptime(n["exp_date"], "%Y-%m-%d")
    return [
        f"#### Next session ({t:%b} {t.day}) 0DTE positioning — from prior-close open interest",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **Regime at the open** (net GEX at the close level) | {n['net_bn']:+.1f}B | {reg} |",
        f"| Gamma flip / close | {flip_s} / {n['spot']:.0f} | "
        f"{'starts above the flip' if (n.get('flip') and n['spot'] >= n['flip']) else 'starts below the flip' if n.get('flip') else '—'} |",
        f"| Largest open-interest strike | {peak_s} | pin candidate (location) |",
        *_gex0_pre_row(n, "en"),
        "",
        "</div>",
        "",
        f"<small>**Open-gap scenarios** (net GEX): {scen}. Open interest is from the prior close, so overnight and "
        "post-open position changes are not included. A rough map of positioning into the open, not a direction call.</small>",
        "",
    ]


# Regime GEX is read only on weekdays 07:00–16:15 ET. After the close Yahoo's
# chain changes within the hour (2026-10-19 → 10-30: every evening read jumped
# far more positive than the session reads at the same closing spot, e.g. 10-26
# −22.7B at 17:08 ET → +13.9B at 17:51 ET; late-evening and weekend reads
# degraded to ≈0 with max pain ~6,700), and those reads became the snapshot the
# home tile and the 07:30 brief fell back to. Max pain (OI only) didn't move
# across the jumps, so most likely Yahoo's after-hours IV. Pre-open reads
# (07:57–09:19 ET in the logs) matched the session's sign and size.
GEX_WINDOW_ET = ((7, 0), (16, 15))
# NYSE holidays and 1:00 p.m. early closes (nyse.com/markets/hours-calendars,
# read 2026-11-01). Extend before 2028.
MARKET_HOLIDAYS = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
    "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
    "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
}
EARLY_CLOSES = {"2026-11-27", "2026-12-24", "2027-11-26"}   # options close 13:15 ET


def _gex_window_open(t: datetime | None = None) -> bool:
    t = t or datetime.now(NY)
    day = t.strftime("%Y-%m-%d")
    if t.weekday() >= 5 or day in MARKET_HOLIDAYS:
        return False
    end = (13, 15) if day in EARLY_CLOSES else GEX_WINDOW_ET[1]
    return GEX_WINDOW_ET[0] <= (t.hour, t.minute) < end


def _ny_in_session() -> bool:
    """True during the regular SPX session (Mon–Fri 09:30–16:00 America/New_York; holidays not modelled)."""
    t = datetime.now(NY)
    return t.weekday() < 5 and (9, 30) <= (t.hour, t.minute) < (16, 0)


def _gex0_asof_ko(g: dict) -> str:
    t = datetime.strptime(g["asof_et"], "%Y-%m-%d %H:%M")
    return f"{t.month}/{t.day} {t:%H:%M} ET"


def _gex0_asof_en(g: dict) -> str:
    t = datetime.strptime(g["asof_et"], "%Y-%m-%d %H:%M")
    return f"{t:%b} {t.day}, {t.strftime('%I:%M %p').lstrip('0')} ET"


def _save_gex_cache(g: dict) -> None:
    """Publish the last good GEX next to the chart so a later deploy that hits
    Yahoo's empty-chain window can fall back to it over HTTP. gh-pages (the
    published site) is the store — deploy never commits to main."""
    try:
        GEX_CACHE.parent.mkdir(parents=True, exist_ok=True)
        GEX_CACHE.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] could not write GEX cache ({e})")


def _load_gex_cache() -> dict | None:
    """Reload the last good GEX from the published site (marked stale) when a
    live fetch comes back empty, and re-write it locally so gh-deploy keeps it
    on the site for the next empty run (an empty run writes no fresh file)."""
    try:
        req = urllib.request.Request(GEX_CACHE_URL, headers={"User-Agent": "Mozilla/5.0"})
        g = json.load(urllib.request.urlopen(req, timeout=15))
        if not g.get("asof_et"):
            # Untimed caches predate the 07:00–16:15 ET window and may be
            # after-close reads; show nothing until the first timed read.
            print("  [WARN] cached GEX has no asof_et (pre-window read); tile omitted")
            return None
        if not _gex_plausible(g):
            print("  [WARN] cached GEX implausible; tile omitted (self-heals on next good fetch)")
            return None
        g["live"] = False
        _save_gex_cache(g)
        return g
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] GEX cache reload failed ({e}); tile omitted")
        return None


def render_gex_chart(g: dict, out_path: Path) -> bool:
    prof = g.get("profile") or []
    if not prof:
        return False
    ks = [k for k, _ in prof]
    gv = [v / 1e9 for _, v in prof]                  # $bn per 1%
    fig, ax = plt.subplots(figsize=(12, 4.2))
    width = (max(ks) - min(ks)) / max(len(ks), 1) * 0.9 if len(ks) > 1 else 1.0
    ax.bar(ks, gv, width=width,
           color=["#1D9E75" if v >= 0 else "#D85A30" for v in gv], alpha=0.85)
    ax.axhline(0, color="#888", linewidth=0.8)
    ax.axvline(g["spot"], color="#4a2f9e", linewidth=1.6,
               label=f"SPX spot {g['spot']:.0f}")
    if g.get("flip"):
        ax.axvline(g["flip"], color="#C99A2E", linewidth=1.4, linestyle="--",
                   label=f"Gamma flip {g['flip']:.0f}")
    if g.get("max_pain"):
        ax.axvline(g["max_pain"], color="#6b7280", linewidth=1.0, linestyle=":",
                   label=f"Max Pain {g['max_pain']:.0f}")
    ax.set_ylabel("Net GEX ($bn / 1%)", fontsize=10)
    ax.set_xlabel("SPX strike", fontsize=10)
    ax.set_title("Dealer gamma exposure by strike (SPX, nearest expiries)", fontsize=11)
    ax.legend(loc="best", fontsize=8)
    ax.grid(alpha=0.3)
    # Cache-snapshot watermark. This PNG is shared by both locales and CI
    # matplotlib has no CJK font, so the mark is ASCII ("SNAPSHOT") to match
    # the chart's English labels and the card's "(스냅샷)/(snapshot)" stamp.
    if not g.get("live", True):
        ax.text(0.5, 0.52, "SNAPSHOT", transform=ax.transAxes,
                fontsize=54, color="#9aa0a6", alpha=0.20, rotation=16,
                ha="center", va="center", fontweight="bold", zorder=5)
        d = g.get("asof_et") or g.get("date", "")
        if d:
            ax.text(0.5, 0.40, f"cached · {d}", transform=ax.transAxes,
                    fontsize=13, color="#9aa0a6", alpha=0.45, rotation=16,
                    ha="center", va="center", zorder=5)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    return True


def render_gex_0dte_card_ko(g: dict) -> list[str]:
    reg = ("🟢 롱 감마 — 딜러가 변동성 억제" if g["regime"] == "long"
           else "🔴 숏 감마 — 딜러 헷지가 변동성 증폭")
    flip_s = f"{g['flip']:.0f}" if g.get("flip") else "—"
    vpin_s = f"{g['vol_pin']:.0f}" if g.get("vol_pin") else "—"
    pos = ("플립 위 = 롱 감마" if (g.get("flip") and g["spot"] >= g["flip"])
           else "플립 아래 = 숏 감마" if g.get("flip") else "—")
    dte_lab = "당일 만기(0DTE)" if g.get("dte") == 0 else "익일 만기(1DTE)"
    live = g.get("live", True)
    to_close = f"{g['hours']:.1f}h" if live else "마감"
    note = ([] if live else
            [f"<small>**마지막 장중 값 · {_gex0_asof_ko(g)}** — "
             + ("실시간 조회에 실패해 직전 값을 보여 줍니다. 다음 갱신 때 다시 계산합니다.</small>" if _ny_in_session()
                # The page is static: say when it was built, not "now".
                else f"이 페이지를 만든 {datetime.now(NY):%m/%d %H:%M} ET에는 장중이 아니었습니다. "
                     "정규장(09:30 ET) 중 다음 갱신 때 실시간 값으로 바뀝니다.</small>"), ""])
    return [
        "---",
        "",
        "### 0DTE 감마 — 장중 딜러 포지션 (SPX 당일물)",
        "",
        *note,
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **0DTE 국면** (넷 GEX) | {g['net_bn']:+.1f}B | {reg} |",
        f"| 감마 플립 / 현재가 | {flip_s} / {g['spot']:.0f} | {pos} |",
        f"| 오늘 핀 (거래량 집중) / 만기까지 | {vpin_s} / {to_close} | {dte_lab} |",
        "",
        "</div>",
        "",
        "<small>*Yahoo ^SPX **당일 만기 체인만** 추정. **국면·플립은 미결제약정(전일 종가)** 기준 "
        "= 만기로 넘어온 포지션, **오늘 핀은 당일 거래량** 기준으로 장중 갱신됩니다(부호 아님·위치). "
        "0DTE 감마는 만기 임박할수록 급증(1/√T) · 전체 만기 국면 타일과 별개의 장중 참고용 · "
        f"[0DTE 감마 패턴 →](posts/gex-0dte-patterns.md) · {_gex0_asof_ko(g) if 'asof_et' in g else g['date']} 기준*</small>",
        "",
        *(["![0DTE 넷 GEX 장중 추이](assets/diagrams/gex0_trend.png)", ""] if g.get("has_trend") else []),
        *(_gex0_next_rows_ko(g["next"]) if g.get("next") else []),
    ]


def render_gex_0dte_card_en(g: dict) -> list[str]:
    reg = ("🟢 Long gamma — dealers dampen vol" if g["regime"] == "long"
           else "🔴 Short gamma — dealer hedging amplifies vol")
    flip_s = f"{g['flip']:.0f}" if g.get("flip") else "—"
    vpin_s = f"{g['vol_pin']:.0f}" if g.get("vol_pin") else "—"
    pos = ("above flip = long gamma" if (g.get("flip") and g["spot"] >= g["flip"])
           else "below flip = short gamma" if g.get("flip") else "—")
    dte_lab = "same-day (0DTE)" if g.get("dte") == 0 else "next-day (1DTE)"
    live = g.get("live", True)
    to_close = f"{g['hours']:.1f}h" if live else "closed"
    note = ([] if live else
            [f"<small>**Last intraday read · {_gex0_asof_en(g)}** — "
             + ("the live read failed, so this is the previous value; it retries on the next refresh.</small>" if _ny_in_session()
                else f"the market was not in session when this page was built ({datetime.now(NY):%b} {datetime.now(NY).day}, "
                     f"{datetime.now(NY).strftime('%I:%M %p').lstrip('0')} ET). Live values return with the next refresh during the session (from 09:30 ET).</small>"), ""])
    return [
        "---",
        "",
        "### 0DTE gamma — intraday dealer position (SPX same-day)",
        "",
        *note,
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **0DTE regime** (net GEX) | {g['net_bn']:+.1f}B | {reg} |",
        f"| Gamma flip / spot | {flip_s} / {g['spot']:.0f} | {pos} |",
        f"| Today's pin (volume) / to close | {vpin_s} / {to_close} | {dte_lab} |",
        "",
        "</div>",
        "",
        "<small>*Estimated from the Yahoo ^SPX **same-day chain only.** **Regime & flip use open "
        "interest (prior close)** = positions carried into expiry; **today's pin uses same-day "
        "volume** (updates intraday — a location, not a sign). 0DTE gamma spikes ~1/√T into the "
        f"close · separate from the all-expiry regime tile · [0DTE gamma patterns →](posts/gex-0dte-patterns.md) · as of {_gex0_asof_en(g) if 'asof_et' in g else g['date']}*</small>",
        "",
        *(["![0DTE net GEX through the session](assets/diagrams_en/gex0_trend.png)", ""] if g.get("has_trend") else []),
        *(_gex0_next_rows_en(g["next"]) if g.get("next") else []),
    ]


def render_gex_card_ko(g: dict) -> list[str]:
    reg = ("🟢 롱 감마 — 딜러가 변동성 억제(잔물결)" if g["regime"] == "long"
           else "🔴 숏 감마 — 딜러 헷지가 변동성 증폭")
    flip_s = f"{g['flip']:.0f}" if g.get("flip") else "—"
    mp_s = f"{g['max_pain']:.0f}" if g.get("max_pain") else "—"
    pos = ("플립 위 = 롱 감마" if (g.get("flip") and g["spot"] >= g["flip"])
           else "플립 아래 = 숏 감마" if g.get("flip") else "—")
    stamp = (f" · {_gex0_asof_ko(g) if 'asof_et' in g else g['date']} 기준"
             + ("" if g.get("live", True) else " (스냅샷)"))
    return [
        "---",
        "",
        "### GEX — 딜러 감마 국면 (SPX 지수옵션)",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **국면** (넷 GEX 부호) | {g['net_bn']:+.1f}B | {reg} |",
        f"| 감마 플립 / 현재가 | {flip_s} / {g['spot']:.0f} | {pos} |",
        f"| Max Pain (만기 참고) | {mp_s} | 맹신 금물 |",
        "",
        "</div>",
        "",
        "![딜러 감마 노출 — 행사가별](assets/diagrams/gex_regime.png)",
        "",
        "<small>*Yahoo ^SPX 지수옵션 체인 추정. **감마는 잔물결, 파도는 델타** — "
        "부호는 추정이라 방향 신호가 아니라 국면(증폭/억제) 참고용, Max Pain은 만기일 참고치일 뿐 · "
        f"[GEX 직접 계산 →](posts/gex-calculator.md){stamp}*</small>",
        "",
    ]


def render_gex_card_en(g: dict) -> list[str]:
    reg = ("🟢 Long gamma — dealers dampen vol (ripples)" if g["regime"] == "long"
           else "🔴 Short gamma — dealer hedging amplifies vol")
    flip_s = f"{g['flip']:.0f}" if g.get("flip") else "—"
    mp_s = f"{g['max_pain']:.0f}" if g.get("max_pain") else "—"
    pos = ("above flip = long gamma" if (g.get("flip") and g["spot"] >= g["flip"])
           else "below flip = short gamma" if g.get("flip") else "—")
    stamp = (f" · as of {_gex0_asof_en(g) if 'asof_et' in g else g['date']}"
             + ("" if g.get("live", True) else " (snapshot)"))
    return [
        "---",
        "",
        "### GEX — dealer gamma regime (SPX index options)",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **Regime** (net GEX sign) | {g['net_bn']:+.1f}B | {reg} |",
        f"| Gamma flip / spot | {flip_s} / {g['spot']:.0f} | {pos} |",
        f"| Max Pain (expiry ref) | {mp_s} | don't over-trust |",
        "",
        "</div>",
        "",
        "![Dealer gamma exposure by strike](assets/diagrams_en/gex_regime.png)",
        "",
        "<small>*Estimated from Yahoo ^SPX index option chains. **Gamma is the ripple, "
        "delta is the wave** — the sign is inferred, so read it as a regime (amplify/dampen), "
        "not a directional signal; Max Pain is just an expiry-day reference · "
        f"[Compute GEX yourself →](posts/gex-calculator.md){stamp}*</small>",
        "",
    ]


def render_section_ko(cs, vs, vvs, ks, ts=None, *, update_label: str = "",
                      vix_stale_date: str | None = None, creds: dict | None = None,
                      cot: dict | None = None, fw: dict | None = None,
                      move: dict | None = None, gex: dict | None = None,
                      gex_0dte: dict | None = None):
    spread_label = "역전" if cs["spread_state"] == "danger" else KO_LABEL[cs["spread_state"]]
    # One timestamp next to the H2 title is enough — the per-section
    # H3 suffix was repetitive (all charts share the same build instant).
    title_suffix = (f' <small class="dash-updated">({update_label})</small>'
                    if update_label else "")
    parts = [
        START_MARK,
        '<div class="live-dash" markdown>',
        "",
        f"## 📊 일일 대시보드{title_suffix}",
        "",
        "<small>**다음 움직임을 맞히는 도구가 아닙니다.** 옵션·채권·신용 시장의 보험료와 보험 수요가 "
        "어떻게 변하는지 보고, 그 변화에 맞춰 대응(주식/현금 비중, 공격 자본 투입)을 정하는 도구입니다. "
        "색은 '지금 보험료가 어떤 상태인가'를 뜻합니다.</small>",
        "",
        '??? note "갱신 일정 자세히"',
        "    - **크론**: 매일 03:10 UTC 화–토(장 마감 후 정식 EOD) + **미 장중 매시**"
        "(14~21 UTC 평일) 스냅샷 갱신 — 장중엔 주로 Yahoo 소스(MOVE·FedWatch) 숫자가 "
        "신선해지고, Cboe·FRED·CFTC 타일은 직전 마감/발표 값을 유지",
        "    - **갱신 대상**: VIX TS · COR+SKEW · VolVol · Kelly × VIX · "
        "**MOVE · COT · FedWatch · 신용 스프레드** 차트 + 카드 숫자 — 모두 한 사이클에 함께 갱신",
        "    - **데이터 출처**: Cboe (VIX·COR/SKEW·VVIX) · Yahoo (MOVE·Fed Fund 선물) · "
        "FRED (신용 OAS·EFFR) · CFTC (COT)",
        "    - **원천 주기**: 대부분 매일(EOD) 갱신 — 단 **COT는 주간**(금요일 발표, 그 주 내내 "
        "동일)이고 **신용 스프레드는 약 1영업일 지연**. 스크립트는 매일 모두 다시 그리지만 "
        "이 둘은 원천 주기대로만 값이 바뀜",
        "    - **변동 가능성**: GitHub Actions 크론 ±30분 지터 가능. "
        "드물게 Cboe가 그날 종가를 늦게 올려서 그 사이클이 전일 데이터로 끝나면, "
        "라이브 차트는 다음 영업일 사이클에 자동으로 따라잡고 슬라이더 아카이브는 "
        "매 사이클의 14-day gap-fill 패스로 빠진 날을 채워 넣음 — 결과적으로 데이터 손실은 없음",
        "",
    ]
    parts += ["", '<p class="dash-zone">오늘의 결정</p>', ""]
    if ks and ts:
        parts += render_master_bar_ko(ks, ts)
    if ks:
        parts += render_kelly_card_ko(ks, "assets/diagrams")
    if ts:
        parts += render_tactical_card_ko(ts, ks)
    parts += ["", '<p class="dash-zone">시장 신호 한눈에</p>', "",
              '<div class="dash-grid" markdown>', ""]
    if vs:
        parts += ['<div class="dash-card" markdown>', "",
                  "### VIX Futures Term Structure", ""]
        if vix_stale_date:
            parts += [
                f'!!! warning "데이터 갱신 지연"',
                f"    Cboe 결제 파일이 일시적으로 불완전하여 **{vix_stale_date}** 마감 곡선을 표시 중. "
                "다음 03:00 UTC 사이클에서 자동 갱신.",
                "",
            ]
        parts += [
            '<div class="dash-tight" markdown>',
            "",
            "| 항목 | 값 | 상태 |",
            "|:-----|---:|:-----|",
            f"| VIX 현물 | {vs['vix_spot']:.2f} | — |",
            f"| Front (M1, {vs['front_expiry']}) | {vs['front']:.2f} | — |",
            f"| **M2 − M1** (단기) | {vs['spread_2_1']:+.2f} | "
            f"{SHAPE_EMOJI[vs['shape']]} {SHAPE_KO[vs['shape']]} |",
        ]
        if vs.get("spread_7_4") is not None:
            shape74 = "contango" if vs["spread_7_4"] > 0 else ("backwardation" if vs["spread_7_4"] < 0 else "mixed")
            parts.append(
                f"| **M7 − M4** (중기, VXZ 영역) | {vs['spread_7_4']:+.2f} | "
                f"{SHAPE_EMOJI[shape74]} {SHAPE_KO[shape74]} |"
            )
        parts += [
            "",
            "</div>",
            "",
            '<details class="dash-chart" markdown>',
            "<summary>📈 1년 곡선 재생</summary>",
            "",
            '<div id="vix-history-player"></div>',
            "",
            "</details>",
            "",
            "<small>*Cboe 결제 데이터(CFE) 기준 · 슬라이더/▶로 1년 곡선 재생 · "
            "[해석 가이드 →](posts/vix-term-structure.md)*</small>",
            "",
            "</div>",
            "",
        ]
    parts += [
        '<div class="dash-card" markdown>',
        "",
        "### COR + SKEW 대시보드",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| 신호 | 값 | 상태 |",
        "|:-----|---:|:-----|",
        f"| **Term Structure** (COR1Y − COR1M) | {cs['spread']:.1f} | "
        f"{EMOJI[cs['spread_state']]} {spread_label} |",
        f"| **COR90D** (동조화 수준) | {cs['cor90d']:.1f}{_pct_txt(cs.get('cor90d_pct'), '1년')} | "
        f"{EMOJI[cs['cor90d_state']]} {KO_LABEL[cs['cor90d_state']]} |",
        f"| **SKEW** (꼬리 위험) | {cs['skew']:.1f}{_pct_txt(cs.get('skew_pct'), '1년')} | "
        f"{EMOJI[cs['skew_state']]} {KO_LABEL[cs['skew_state']]} |",
        "",
        "</div>",
        "",
        '<details class="dash-chart" markdown>',
        "<summary>📈 차트 보기</summary>",
        "",
        "![변동성 대시보드 (S&P 500 페어)](assets/diagrams/vol_dashboard.png)",
        "",
        "</details>",
        "",
        "<small>*Cboe COR + SKEW 지수로 본 시장 분산 효과와 꼬리 위험 · "
        "[자세히 →](posts/volatility-dashboard.md)*</small>",
        "",
        "</div>",
    ]
    if vvs:
        cross_note = " · 최근 5일 내 크로스 발생" if vvs.get("crossed") else ""
        ko_state = {"ok": "안도 (5DMA > 중간선)",
                    "caution": "전환",
                    "danger": "긴장 (5DMA < 중간선)"}[vvs["state"]]
        parts += [
            '<div class="dash-card" markdown>',
            "",
            "### VolVol — VVIX / VIX 비율 지표",
            "",
            '<div class="dash-tight" markdown>',
            "",
            "| 신호 | 값 | 상태 |",
            "|:-----|---:|:-----|",
            f"| **VolVol = VVIX / VIX** (5DMA) | {vvs['ma5']:.3f} | "
            f"{EMOJI[vvs['state']]} {ko_state}{cross_note} |",
            f"| BB 중간선 (20일 이평) | {vvs['ma20']:.3f} | — |",
            "",
            "</div>",
            "",
            '<details class="dash-chart" markdown>',
            "<summary>📈 차트 보기</summary>",
            "",
            "![VolVol 시계열](assets/diagrams/volvol.png)",
            "",
            "</details>",
            "",
            "<small>*5일 이평선이 20일 볼린저밴드 중간선 위에 있으면 변동성이 줄어드는 안도 국면, "
            "아래면 긴장 국면. 중간선을 가르는 크로스는 보험료 흐름이 바뀌었다는 확인. "
            "**공식 지표가 아닌 '심리적' 보조 신호** · "
            "[자세히 →](posts/cash-allocation.md)*</small>",
            "",
            "</div>",
        ]
    if move:
        parts += _dash_card(render_move_card_ko(move))
    if cot:
        parts += _dash_card(render_cot_card_ko(cot))
    if fw:
        parts += _dash_card(render_fedwatch_card_ko(fw))
    if creds:
        parts += _dash_card(render_credit_card_ko(creds))
    if gex:
        parts += _dash_card(render_gex_card_ko(gex))
    if gex_0dte:
        parts += _dash_card(render_gex_0dte_card_ko(gex_0dte), "📈 장중 추이 보기")
    parts += [
        "</div>",
        "",
        "</div>",
        "",
        "---",
        END_MARK,
    ]
    return "\n".join(parts)


def render_kelly_card_en(ks: dict, diagrams_path: str) -> list[str]:
    vix = ks["vix"]
    bp = ks["base_pct"]
    cs_state = ks["cor_skew_state"]
    vts_state = ks["vix_ts_state"]
    vv_state = ks["volvol_state"]
    shape_en = SHAPE_EN.get(ks["vix_ts_shape"], "—")
    init_eq = _initial_kelly_equity(ks)
    return [
        "### 💰 Main Bucket — Suggested Equity / Cash Mix",
        "",
        f'<div class="kelly-card"\n'
        f'     data-vix="{vix:.1f}"\n'
        f'     data-base-quarter="{bp["quarter"]}"\n'
        f'     data-base-half="{bp["half"]}"\n'
        f'     data-base-threequarter="{bp["threequarter"]}"\n'
        f'     data-base-full="{bp["full"]}"\n'
        f'     data-state-corskew="{cs_state}"\n'
        f'     data-state-vixts="{vts_state}"\n'
        f'     data-state-volvol="{vv_state}"\n'
        f'     data-discount-groups="{" ".join(DISCOUNT_GROUPS)}">\n'
        f'  <div class="kelly-controls">\n'
        f'    <span class="kelly-label">Kelly:</span>\n'
        f'    <button class="kelly-pill" data-kelly-set="quarter">¼</button>\n'
        f'    <button class="kelly-pill" data-kelly-set="half">½</button>\n'
        f'    <button class="kelly-pill is-active" data-kelly-set="threequarter">¾</button>\n'
        f'    <button class="kelly-pill" data-kelly-set="full">Full</button>\n'
        f'    <span class="kelly-divider">·</span>\n'
        f'    <span class="kelly-label">Risk sensitivity:</span>\n'
        f'    <button class="kelly-pill" data-discount-set="loose">Loose</button>\n'
        f'    <button class="kelly-pill is-active" data-discount-set="standard">Standard</button>\n'
        f'    <button class="kelly-pill" data-discount-set="tight">Tight</button>\n'
        f'  </div>\n'
        f'  <div class="kelly-controls">\n'
        f'    <span class="kelly-label">Equity premium μ−r:</span>\n'
        f'    <button class="kelly-pill" data-premium-set="conservative">5%</button>\n'
        f'    <button class="kelly-pill is-active" data-premium-set="standard">7%</button>\n'
        f'    <button class="kelly-pill" data-premium-set="aggressive">9%</button>\n'
        f'    <span class="kelly-help" title="μ−r is the equity-risk premium: 5% (conservative, accounts for VIX vol-risk premium drag), 7% (historical SPX average), 9% (post-1990 / bullish). Because VIX runs 3-5 pts above realized vol, 7-9% is roughly equivalent to Kelly applied to realized rather than implied vol.">ⓘ</span>\n'
        f'  </div>\n'
        f'  <table class="kelly-table">\n'
        f'    <thead><tr><th>Step</th><th>Value</th></tr></thead>\n'
        f'    <tbody>\n'
        f'      <tr><td>① Kelly × VIX base (VIX {vix:.1f})</td>'
        f'<td><strong><span data-kelly-base>{init_eq}</span>%</strong></td></tr>\n'
        f'      <tr><td>② COR/SKEW {EMOJI[cs_state]} {EN_LABEL[cs_state]}</td>'
        f'<td>shown only</td></tr>\n'
        f'      <tr><td>③ VIX TS {SHAPE_EMOJI.get(ks["vix_ts_shape"], "—")} {shape_en}</td>'
        f'<td>shown only</td></tr>\n'
        f'      <tr><td>④ VolVol {EMOJI[vv_state]} {VOLVOL_STATE_EN[vv_state]}</td>'
        f'<td>× <span data-kelly-d="volvol">1.00</span></td></tr>\n'
        f'      <tr class="kelly-final"><td><strong>Suggested mix</strong></td>'
        f'<td><strong>Equity <span data-kelly-equity>{init_eq}</span>% / '
        f'Cash <span data-kelly-cash>{100 - init_eq}</span>%</strong></td></tr>\n'
        f'    </tbody>\n'
        f'  </table>\n'
        f'</div>',
        "",
        f'<img class="kelly-curve-img" '
        f'src="{diagrams_path}/kelly_curve_{KELLY_DEFAULT}_{EQUITY_PREMIUM_DEFAULT}.png" '
        f'alt="Kelly × VIX curve" '
        f'data-kelly-curve-prefix="{diagrams_path}/kelly_curve_">',
        "",
        "<small>*This mix is **internal to the main bucket** — the tactical bucket is sized in the next card, "
        "and the whole-portfolio composite plus the split (80/20·90/10·95/5) live in the master bar at the top. "
        "Formula: f* = (μ−r) ÷ (VIX/100)², capped at 100%. Kelly fraction (¼·½·¾·Full) × premium (5·7·9%) × "
        "VolVol risk sensitivity (loose 0.95/0.85 · standard 0.90/0.75 · tight 0.85/0.65) compose the final weight. "
        "COR/SKEW and VIX TS are shown but not applied (in a 2013–2026 test they did no better than a constant cut of the same size). "
        "The curve chart and card numbers sync with both the selected Kelly fraction and μ−r — the chosen fraction's line is highlighted. "
        "**Educational — not investment advice.** "
        "[Read more →](posts/cash-allocation.md)*</small>",
        "",
        "---",
        "",
    ]


def render_section_en(cs, vs, vvs, ks, ts=None, *, update_label: str = "",
                      vix_stale_date: str | None = None, creds: dict | None = None,
                      cot: dict | None = None, fw: dict | None = None,
                      move: dict | None = None, gex: dict | None = None,
                      gex_0dte: dict | None = None):
    spread_label = "Inverted" if cs["spread_state"] == "danger" else EN_LABEL[cs["spread_state"]]
    # One timestamp next to the H2 title is enough — the per-section
    # H3 suffix was repetitive (all charts share the same build instant).
    title_suffix = (f' <small class="dash-updated">({update_label})</small>'
                    if update_label else "")
    parts = [
        START_MARK,
        '<div class="live-dash" markdown>',
        "",
        f"## 📊 Daily Dashboard{title_suffix}",
        "",
        "<small>**This is not a tool for calling the next move.** It tracks how insurance premiums and "
        "hedging demand change in the options, bond and credit markets, and sets the response to that change "
        "(equity/cash mix, tactical deploy). Colors mean 'where premiums stand now'.</small>",
        "",
        '??? note "Update schedule"',
        "    - **Cron**: daily 03:10 UTC Tue–Sat (clean post-close EOD) + **hourly during "
        "US market hours** (14–21 UTC, Mon–Fri) for an intraday snapshot refresh — intraday "
        "mainly freshens the Yahoo-sourced numbers (MOVE, FedWatch); Cboe/FRED/CFTC tiles "
        "hold their last EOD/release value",
        "    - **Refreshed**: VIX TS · COR+SKEW · VolVol · Kelly × VIX · "
        "**MOVE · COT · FedWatch · credit spreads** charts + card numbers — all rebuilt "
        "in the same cycle",
        "    - **Source**: Cboe (VIX · COR/SKEW · VVIX) · Yahoo (MOVE · Fed Funds futures) · "
        "FRED (credit OAS · EFFR) · CFTC (COT)",
        "    - **Native cadence**: most tiles refresh daily (EOD) — but **COT is weekly** "
        "(Friday release, unchanged through the week) and **credit spreads lag ~1 business "
        "day**. The script rebuilds all of them daily, but those two only change on their "
        "own schedule",
        "    - **Variance**: GitHub Actions cron has ±30 min jitter. In the rare case "
        "Cboe publishes that day's close late and the cron snaps the previous day's row, "
        "the live chart catches up on the next business-day cycle and the slider archive "
        "back-fills missing days via the 14-day gap-fill pass each run — so no data is "
        "lost",
        "",
    ]
    parts += ["", '<p class="dash-zone">Today\'s decision</p>', ""]
    if ks and ts:
        parts += render_master_bar_en(ks, ts)
    if ks:
        # EN home is served at /en/ so a relative "assets/..." path resolves
        # to /en/assets/... and 404s. mkdocs rewrites markdown ![]() image
        # paths automatically but raw <img> tags pass through untouched, so
        # we hand the path one ".." up to land at /assets/diagrams_en/...
        parts += render_kelly_card_en(ks, "../assets/diagrams_en")
    if ts:
        parts += render_tactical_card_en(ts, ks)
    parts += ["", '<p class="dash-zone">Market signals at a glance</p>', "",
              '<div class="dash-grid" markdown>', ""]
    if vs:
        parts += ['<div class="dash-card" markdown>', "",
                  "### VIX Futures Term Structure", ""]
        if vix_stale_date:
            parts += [
                f'!!! warning "Stale data"',
                f"    Cboe's settlement file is temporarily incomplete; showing the "
                f"**{vix_stale_date}** close. Auto-refreshes on the next 03:00 UTC cycle.",
                "",
            ]
        parts += [
            '<div class="dash-tight" markdown>',
            "",
            "| Field | Value | State |",
            "|:------|------:|:------|",
            f"| VIX spot | {vs['vix_spot']:.2f} | — |",
            f"| Front (M1, {vs['front_expiry']}) | {vs['front']:.2f} | — |",
            f"| **M2 − M1** (short-term) | {vs['spread_2_1']:+.2f} | "
            f"{SHAPE_EMOJI[vs['shape']]} {SHAPE_EN[vs['shape']]} |",
        ]
        if vs.get("spread_7_4") is not None:
            shape74 = "contango" if vs["spread_7_4"] > 0 else ("backwardation" if vs["spread_7_4"] < 0 else "mixed")
            parts.append(
                f"| **M7 − M4** (mid-term, VXZ zone) | {vs['spread_7_4']:+.2f} | "
                f"{SHAPE_EMOJI[shape74]} {SHAPE_EN[shape74]} |"
            )
        parts += [
            "",
            "</div>",
            "",
            '<details class="dash-chart" markdown>',
            "<summary>📈 Play 1-year curves</summary>",
            "",
            '<div id="vix-history-player"></div>',
            "",
            "</details>",
            "",
            "<small>*Source: Cboe CFE settlement · scrub 1 year of past curves with the slider/▶ · "
            "[Reading guide →](posts/vix-term-structure.md)*</small>",
            "",
            "</div>",
            "",
        ]
    parts += [
        '<div class="dash-card" markdown>',
        "",
        "### COR + SKEW Dashboard",
        "",
        '<div class="dash-tight" markdown>',
        "",
        "| Signal | Value | State |",
        "|:-------|------:|:------|",
        f"| **Term Structure** (COR1Y − COR1M) | {cs['spread']:.1f} | "
        f"{EMOJI[cs['spread_state']]} {spread_label} |",
        f"| **COR90D** (synchronization) | {cs['cor90d']:.1f}{_pct_txt(cs.get('cor90d_pct'), '1y')} | "
        f"{EMOJI[cs['cor90d_state']]} {EN_LABEL[cs['cor90d_state']]} |",
        f"| **SKEW** (tail risk) | {cs['skew']:.1f}{_pct_txt(cs.get('skew_pct'), '1y')} | "
        f"{EMOJI[cs['skew_state']]} {EN_LABEL[cs['skew_state']]} |",
        "",
        "</div>",
        "",
        '<details class="dash-chart" markdown>',
        "<summary>📈 Show chart</summary>",
        "",
        "![Volatility dashboard (paired with S&P 500)](assets/diagrams_en/vol_dashboard.png)",
        "",
        "</details>",
        "",
        "<small>*Cboe COR + SKEW indices — market diversification and tail-risk view · "
        "[Full guide →](posts/volatility-dashboard.md)*</small>",
        "",
        "</div>",
    ]
    if vvs:
        cross_note = " · crossed in last 5 days" if vvs.get("crossed") else ""
        en_state = {"ok": "Calm (5DMA > middle)",
                    "caution": "Transition",
                    "danger": "Stressed (5DMA < middle)"}[vvs["state"]]
        parts += [
            '<div class="dash-card" markdown>',
            "",
            "### VolVol — VVIX / VIX ratio",
            "",
            '<div class="dash-tight" markdown>',
            "",
            "| Signal | Value | State |",
            "|:-------|------:|:------|",
            f"| **VolVol = VVIX / VIX** (5DMA) | {vvs['ma5']:.3f} | "
            f"{EMOJI[vvs['state']]} {en_state}{cross_note} |",
            f"| BB middle (20-day MA) | {vvs['ma20']:.3f} | — |",
            "",
            "</div>",
            "",
            '<details class="dash-chart" markdown>',
            "<summary>📈 Show chart</summary>",
            "",
            "![VolVol history](assets/diagrams_en/volvol.png)",
            "",
            "</details>",
            "",
            "<small>*5-day MA above the 20-day BB middle = vol decompressing (calm); "
            "below = building (stressed); a cross confirms the premium trend has turned. "
            "**Not an official index — a 'psychological' confirmation signal** · "
            "[Read more →](posts/cash-allocation.md)*</small>",
            "",
            "</div>",
        ]
    if move:
        parts += _dash_card(render_move_card_en(move), "📈 Show chart")
    if cot:
        parts += _dash_card(render_cot_card_en(cot), "📈 Show chart")
    if fw:
        parts += _dash_card(render_fedwatch_card_en(fw), "📈 Show chart")
    if creds:
        parts += _dash_card(render_credit_card_en(creds), "📈 Show chart")
    if gex:
        parts += _dash_card(render_gex_card_en(gex), "📈 Show chart")
    if gex_0dte:
        parts += _dash_card(render_gex_0dte_card_en(gex_0dte), "📈 Show intraday trend")
    parts += [
        "</div>",
        "",
        "</div>",
        "",
        "---",
        END_MARK,
    ]
    return "\n".join(parts)


def patch_home(path: Path, section: str) -> bool:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START_MARK) + r".*?" + re.escape(END_MARK), re.DOTALL)
    if pattern.search(text):
        new_text = pattern.sub(section, text)
    else:
        fm_match = re.match(r"^---\n.*?\n---\n", text, re.DOTALL)
        offset = fm_match.end() if fm_match else 0
        h1_match = re.search(r"\n# .+?\n", text[offset:])
        insert_at = offset + (h1_match.end() if h1_match else 0)
        new_text = text[:insert_at] + "\n" + section + "\n" + text[insert_at:]
    if new_text != text:
        path.write_text(new_text, encoding="utf-8")
        return True
    return False


# ============================================================
# Main
# ============================================================
def main():
    print("Fetching COR + SKEW data...")
    tenor, skew = fetch_cor_skew()
    print(f"  Tenor: {len(tenor)} rows, Skew: {len(skew)} rows")

    print("Fetching VIX futures settlement...")
    try:
        vx = fetch_vix_futures()
        print(f"  VIX futures: {len(vx)} contracts")
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] Cboe fetch failed: {e}")
        vx = pd.DataFrame()
    # Fall back to the most recent archived snapshot when the live CSV is
    # too sparse to render a curve (Cboe rebuilds the settlement file
    # around settlement events and it briefly carries only the settling
    # row — observed 2026-05-19). Stale-date carries through to the
    # rendered section so the badge marks the displayed numbers as
    # last-known-good rather than today.
    vix_data_stale_date: str | None = None
    if len(vx) < 2:
        fb_vx, fb_spot, fb_date = load_latest_archived_vx()
        if fb_vx is not None:
            print(f"  [WARN] only {len(vx)} live contract(s); "
                  f"falling back to archived snapshot {fb_date}")
            vx = fb_vx
            vix_data_stale_date = fb_date

    print("Fetching VIX + VVIX history...")
    vix_hist = fetch_vix_history()
    vvix_hist = fetch_vvix_history()
    vix_spot = float(vix_hist.iloc[-1]) if len(vix_hist) else float("nan")
    print(f"  VIX history: {len(vix_hist)} rows, spot: {vix_spot:.2f}")
    print(f"  VVIX history: {len(vvix_hist)} rows")
    volvol_df = compute_volvol_df(vvix_hist, vix_hist)
    print(f"  VolVol (ratio rows after align): {len(volvol_df)}")

    print("Fetching S&P 500 reference series...")
    spx = fetch_spx()
    print(f"  SPX history: {len(spx)} rows")

    print("Fetching credit-spread OAS (FRED)...")
    creds = fetch_credit_oas()
    print(f"  Credit: HY {creds['hy']:.0f}bp, CCC-B gap {creds['gap']:.0f}bp "
          f"({'live' if creds['live'] else 'snapshot'})")

    print("Fetching COT (CFTC)...")
    cot = fetch_cot()
    if cot:
        print(f"  COT: AM short {cot['am_short']:+,.0f} (pct {cot['am_short_pct']:.0f}%), "
              f"Lev net {cot['lev_net']:+,.0f} ({cot['date']})")

    print("Fetching FedWatch (ZQ futures)...")
    fw = fetch_fedwatch()
    if fw:
        print(f"  FedWatch: cur {fw['cur']:.2f}% -> 6mo {fw['six']:.2f}% "
              f"({fw['chg_bp']:+.0f}bp), next FOMC {fw['next_fomc']}, "
              f"prob {'yes' if fw['prob'] else 'no-EFFR'}")

    print("Fetching MOVE (bond VIX)...")
    move = fetch_move()
    if move:
        print(f"  MOVE: {move['value']:.0f} (pct {move['pct']:.0f}%, 4wk {move['chg']:+.0f})")

    print("Fetching GEX (^SPX options / dealer gamma)...")
    gex = fetch_gex()
    if gex:
        gex["live"] = True
        _save_gex_cache(gex)
    else:
        gex = _load_gex_cache()          # Yahoo empty-chain window → last good snapshot
    if gex:
        tag = "" if gex.get("live") else f" [cached, as of {gex.get('asof_et') or gex.get('date')}]"
        print(f"  GEX: net {gex['net_bn']:+.1f}B ({gex['regime']}), "
              f"flip {gex['flip']}, max_pain {gex['max_pain']} (spot {gex['spot']:.0f}){tag}")

    print("Fetching 0DTE GEX (intraday same-day SPX gamma)...")
    gex0 = fetch_gex_0dte()
    if gex0:
        _gex0_add_series(gex0)
        _save_gex0_cache(gex0)
        print(f"  0DTE: net {gex0['net_bn']:+.1f}B ({gex0['regime']}), flip {gex0['flip']}, "
              f"pin {gex0['vol_pin']}, {gex0['hours']:.1f}h to close (DTE {gex0['dte']})")
    else:
        gex0 = _load_gex0_cache()
        if gex0:
            print(f"  0DTE: last intraday snapshot {gex0['asof_et']} ET "
                  f"(net {gex0['net_bn']:+.1f}B, {gex0['regime']}) [not live]")
            gex0["next"] = fetch_gex_0dte_next()
            if gex0["next"]:
                n = gex0["next"]
                print(f"  0DTE next session {n['exp_date']}: net {n['net_bn']:+.1f}B ({n['regime']}), "
                      f"flip {n['flip']}, OI peak {n['oi_peak']}, scen {n['scen']}")
    if gex0:
        gex0["has_trend"] = render_gex0_trend_chart(gex0.get("series") or [], OUT_KO / "gex0_trend.png")
        if gex0["has_trend"]:
            shutil.copy2(OUT_KO / "gex0_trend.png", OUT_EN / "gex0_trend.png")

    print("Rendering charts...")
    render_cor_skew(tenor, skew, OUT_KO / "vol_dashboard.png", spx=spx)
    print(f"  Saved: {OUT_KO / 'vol_dashboard.png'}")
    # Same chart (English labels) for both languages
    shutil.copy2(OUT_KO / "vol_dashboard.png", OUT_EN / "vol_dashboard.png")
    print(f"  Copied: {OUT_EN / 'vol_dashboard.png'}")

    if len(volvol_df):
        render_volvol(volvol_df, OUT_KO / "volvol.png")
        print(f"  Saved: {OUT_KO / 'volvol.png'}")
        shutil.copy2(OUT_KO / "volvol.png", OUT_EN / "volvol.png")
        print(f"  Copied: {OUT_EN / 'volvol.png'}")

    if creds.get("series"):
        render_credit_dispersion(creds["series"], OUT_KO / "credit_dispersion.png")
        shutil.copy2(OUT_KO / "credit_dispersion.png", OUT_EN / "credit_dispersion.png")
        print(f"  Saved: {OUT_KO / 'credit_dispersion.png'}")

    if cot:
        render_cot_chart(cot["am_series"], cot["lev_series"], OUT_KO / "cot_sp500.png")
        shutil.copy2(OUT_KO / "cot_sp500.png", OUT_EN / "cot_sp500.png")
        print(f"  Saved: {OUT_KO / 'cot_sp500.png'}")

    if fw:
        render_fedwatch_chart(fw["path"], OUT_KO / "fedwatch_path.png")
        shutil.copy2(OUT_KO / "fedwatch_path.png", OUT_EN / "fedwatch_path.png")
        print(f"  Saved: {OUT_KO / 'fedwatch_path.png'}")

    if gex and gex.get("profile"):
        if render_gex_chart(gex, OUT_KO / "gex_regime.png"):
            shutil.copy2(OUT_KO / "gex_regime.png", OUT_EN / "gex_regime.png")
            print(f"  Saved: {OUT_KO / 'gex_regime.png'}")

    if move:
        render_move_chart(move["series"], OUT_KO / "move_index.png")
        shutil.copy2(OUT_KO / "move_index.png", OUT_EN / "move_index.png")
        print(f"  Saved: {OUT_KO / 'move_index.png'}")

    print("Computing signals...")
    cs = compute_cor_skew_signals(tenor, skew)
    vs = compute_vix_signals(vx, vix_spot) if len(vx) > 0 else None
    vvs = compute_volvol_signal(volvol_df)
    ks = compute_kelly_signal(vix_spot, cs, vs, vvs)
    ts = compute_tactical_signal(vix_hist, cs, spx)

    if len(vx) > 0:
        # On the stale path, the displayed curve is yesterday's snapshot —
        # label the chart with that date and skip the archive write so we
        # don't overwrite the good archive entry with re-derived data.
        if vix_data_stale_date:
            vix_settle_date = vix_data_stale_date
        else:
            # VIX-cash and VIX-futures settle together on the Cboe end-of-day
            # cycle, so the last bar of vix_hist is the authoritative settlement
            # date for the term-structure chart. Using cs["date"] here would
            # mis-file the archive whenever COR/SKEW (yfinance) lags behind Cboe
            # direct, which is most weekdays.
            vix_settle_date = (vix_hist.index[-1].strftime("%Y-%m-%d")
                               if len(vix_hist) else cs["date"])
        render_vix_term_structure(vx, vix_spot, OUT_KO / "vix_term_structure.png",
                                  settlement_date=vix_settle_date)
        print(f"  Saved: {OUT_KO / 'vix_term_structure.png'}")
        shutil.copy2(OUT_KO / "vix_term_structure.png", OUT_EN / "vix_term_structure.png")
        print(f"  Copied: {OUT_EN / 'vix_term_structure.png'}")
        if not vix_data_stale_date:
            archive_vix_history(OUT_KO / "vix_term_structure.png", vix_settle_date,
                                vx=vx, vix_spot=vix_spot)

        # Gap-fill: every cron run also looks back ~14 days for any business
        # days whose archive PNG is missing (e.g. a previous cron caught
        # Cboe before its publish window and ended up overwriting yesterday's
        # entry instead of adding today's). skip_existing=True keeps this
        # cheap on the common path — only genuinely missing dates hit Cboe.
        try:
            import backfill_vix_history
            gap_result = backfill_vix_history.backfill(
                days=14, skip_existing=True, sleep=0.3,
                verbose=False, vix_hist=vix_hist,
            )
            if gap_result["rendered"] > 0:
                print(f"  Gap-filled {gap_result['rendered']} missing day(s) "
                      f"in vix_history archive")
        except Exception as e:  # noqa: BLE001
            # A backfill failure is non-fatal — the day's primary archive is
            # already written. Log and continue so the dashboard still deploys.
            print(f"  [WARN] gap-fill skipped: {e}")

    if ks:
        # One curve PNG per (Kelly fraction × premium profile) combination
        # so the chart in the card swaps in sync with BOTH toggles. Filename
        # convention: kelly_curve_<fraction>_<premium>.png. HTML img src is
        # set to the default combo and JS appends the active fraction+premium
        # keys on toggle. 4 × 3 = 12 variants per locale.
        n_rendered = 0
        for frac_key, _frac_val, _frac_label in KELLY_FRACTIONS:
            for prof_key, prof_val in EQUITY_PREMIUM_PROFILES.items():
                fname = f"kelly_curve_{frac_key}_{prof_key}.png"
                render_kelly_curve(vix_spot, OUT_KO / fname,
                                   premium=prof_val, highlight=frac_key)
                shutil.copy2(OUT_KO / fname, OUT_EN / fname)
                n_rendered += 1
        print(f"  Saved: {n_rendered} kelly_curve variants (4 fractions × 3 premiums)")

    print(f"  COR/SKEW: spread={cs['spread']:.2f}, COR90D={cs['cor90d']:.2f}, SKEW={cs['skew']:.2f}")
    if vs:
        print(f"  VIX TS: spot={vs['vix_spot']:.2f}, front={vs['front']:.2f}, "
              f"M2-M1={vs['spread_2_1']:+.2f}, shape={vs['shape']}")
    if vvs:
        print(f"  VolVol: 5DMA={vvs['ma5']:.3f}, BB-mid={vvs['ma20']:.3f}, "
              f"state={vvs['state']}, crossed={vvs.get('crossed')}")
    if ks:
        print(f"  Kelly: VIX={ks['vix']:.1f}, base Q/H/F = "
              f"{ks['base_pct']['quarter']}/{ks['base_pct']['half']}/{ks['base_pct']['full']}%, "
              f"states corskew={ks['cor_skew_state']}/vixts={ks['vix_ts_state']}/volvol={ks['volvol_state']}")
    if ts:
        print(f"  Tactical: T1 w={ts['t1_weight']} ({ts['t1_tier_en']}), "
              f"T2={int(ts['t2'])}, T3={int(ts['t3'])}, total={ts['total_weight']}, "
              f"deploy={ts['deploy_pct']}% ({ts['label_en']}), "
              f"SPX 30d dd={ts['spx_drawdown_30d_pct']:+.1f}%")

    print("Patching home pages...")
    # Build-time stamps shown next to each section header. Same UTC instant
    # rendered in each locale's home zone — KST for the KO page, ET for EN —
    # so the reader sees "when did this last refresh in MY time zone."
    now_utc = datetime.now(timezone.utc)
    kst = now_utc.astimezone(ZoneInfo("Asia/Seoul"))
    et = now_utc.astimezone(ZoneInfo("America/New_York"))
    update_label_ko = f"{kst.month}월 {kst.day}일 {kst.hour}시 {kst.minute:02d}분 업데이트"
    # %- isn't supported on Windows strftime; build the EN label manually.
    am_pm = "AM" if et.hour < 12 else "PM"
    hour12 = et.hour % 12 or 12
    update_label_en = f"Updated {et.strftime('%b')} {et.day}, {hour12}:{et.minute:02d} {am_pm} ET"
    ko_changed = patch_home(
        ROOT / "docs" / "index.ko.md",
        render_section_ko(cs, vs, vvs, ks, ts, update_label=update_label_ko,
                          vix_stale_date=vix_data_stale_date, creds=creds, cot=cot, fw=fw, move=move, gex=gex, gex_0dte=gex0),
    )
    en_changed = patch_home(
        ROOT / "docs" / "index.en.md",
        render_section_en(cs, vs, vvs, ks, ts, update_label=update_label_en,
                          vix_stale_date=vix_data_stale_date, creds=creds, cot=cot, fw=fw, move=move, gex=gex, gex_0dte=gex0),
    )
    print(f"  index.ko.md: {'updated' if ko_changed else 'unchanged'}")
    print(f"  index.en.md: {'updated' if en_changed else 'unchanged'}")
    print("Done.")


if __name__ == "__main__":
    main()

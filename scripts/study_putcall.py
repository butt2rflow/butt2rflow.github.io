"""
Put/call volume study (2026-12-03, Jae: "거래량 관점에서 추가할 만한 것?").

Cboe's per-session JSON (the brief's put/call source) exists from 2019-10, so
the volume side of insurance can finally be tested. Signals use 5-session
averages ranked over a trailing year (known at the close); volume surges are
today vs the prior 20-session mean. Outcome and statistics follow the playbook:
P(10-session max drawdown ≤ −2%), episodes, block-bootstrap CI, Holm p vs all
days, overlap with 🔴, same-VIX-band rates, holdout from 2024-12. The data
start in 2019-10, so there is no ≤2019 vs 2020– split.

Run from project root (needs brief_log/backfill.csv for the 🔴 overlap):
  python scripts/study_putcall.py            # downloads ~1,800 files once
Cache: brief_log/putcall_daily.csv (gitignored).
"""
import csv
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_briefs as rb  # noqa: E402
import update_dashboard as ud  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "brief_log" / "putcall_daily.csv"
URL = "https://cdn.cboe.com/data/us/options/market_statistics/daily/{}_daily_options"
FIELDS = ["date", "spx_pc", "vix_pc", "eq_pc", "spx_put", "spx_call", "vix_put", "vix_call"]


def _get(d: str):
    try:
        req = urllib.request.Request(URL.format(d), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.load(r)
    except Exception:  # noqa: BLE001 — holidays and pre-2019-10 dates return 403
        return None
    rat = {x["name"]: x["value"] for x in j.get("ratios", [])}

    def ratio(prefix):
        return next((v for k, v in rat.items() if k.startswith(prefix)), None)

    def vol(prefix):
        k = next((k for k in j if k.startswith(prefix)), None)
        return next((x for x in j[k] if x.get("name") == "VOLUME"), {}) if k else {}

    spx, vix = vol("SPX + SPXW"), vol("CBOE VOLATILITY INDEX (VIX)")
    return [d, ratio("SPX + SPXW"), ratio("CBOE VOLATILITY INDEX (VIX) PUT/CALL"), ratio("EQUITY PUT/CALL"),
            spx.get("put"), spx.get("call"), vix.get("put"), vix.get("call")]


def fetch() -> pd.DataFrame:
    have = pd.read_csv(CACHE, parse_dates=["date"]) if CACHE.exists() else pd.DataFrame(columns=FIELDS)
    start = (have.date.max() + pd.Timedelta(days=1)) if len(have) else pd.Timestamp("2019-10-01")
    days = [str(x.date()) for x in pd.bdate_range(start, pd.Timestamp.today().normalize())]
    with ThreadPoolExecutor(8) as ex:
        new = [r for r in ex.map(_get, days) if r]
    if new:
        write_header = not CACHE.exists()
        with open(CACHE, "a", newline="") as f:
            w = csv.writer(f)
            if write_header:
                w.writerow(FIELDS)
            w.writerows(new)
    return pd.read_csv(CACHE, parse_dates=["date"]).set_index("date")


def main():
    pc = fetch()
    px = pd.DataFrame({n: ud._fetch_cboe_index(n) for n in ("SPX", "VIX")}).dropna()
    d = px.join(pc, how="inner")
    fwd = pd.concat([d.SPX.shift(-k) for k in range(1, 11)], axis=1)
    d["h10_maxdd"] = (fwd.min(axis=1) / d.SPX - 1) * 100
    d["h20_ret"] = (d.SPX.shift(-20) / d.SPX - 1) * 100
    d["vix"] = d.VIX
    for c in ("spx_pc", "vix_pc", "eq_pc"):
        d[c + "5"] = d[c].rolling(5).mean()
        d[c + "5_pct"] = d[c + "5"].rolling(252).rank(pct=True)
    d["put_surge"] = d.spx_put / d.spx_put.rolling(20).mean().shift(1)
    d["vixcall_surge"] = d.vix_call / d.vix_call.rolling(20).mean().shift(1)
    bf = pd.read_csv("brief_log/backfill.csv", index_col="date", parse_dates=True)
    d["state"] = bf.state.reindex(d.index)
    d = d.dropna(subset=["h10_maxdd", "spx_pc5_pct", "vix_pc5_pct"]).copy()
    d["pos"] = np.arange(len(d))
    for c in ("h20_rv", "h20_skew_chg"): d[c] = np.nan
    masks = {
      "SPX P/C 5일 1y ≥ 90%": d.spx_pc5_pct >= .9,
      "SPX P/C 5일 1y ≤ 10%": d.spx_pc5_pct <= .1,
      "VIX P/C 5일 1y ≤ 10% (VIX콜 많음)": d.vix_pc5_pct <= .1,
      "VIX P/C 5일 1y ≥ 90%": d.vix_pc5_pct >= .9,
      "Equity P/C 5일 1y ≥ 90%": d.eq_pc5_pct >= .9,
      "SPX 풋 거래량 ≥ 20일평균×1.5": d.put_surge >= 1.5,
      "VIX 콜 거래량 ≥ 20일평균×2": d.vixcall_surge >= 2,
    }
    print(f"{d.index[0].date()} → {d.index[-1].date()}  {len(d)} sessions")
    rows = {"전체": rb._agg(d)}
    for k, m in masks.items(): rows[k] = rb._agg(d[m])
    p = rb.holm(rb.diff_pvalues(d, masks))
    t = pd.DataFrame(rows).T[["n", "에피소드", "P(dd10≤−2%)", "95% CI", "P(dd10≤−5%)", "ret20 중앙"]]
    t["Holm p"] = [""] + [f"{p[k]:.3f}" for k in masks]
    red = d.state == "🔴"
    t["🔴 겹침"] = [f"{red.mean():.0%}"] + [f"{red[m].mean():.0%}" for m in masks.values()]
    hold = d.index >= "2024-12-01"
    t["holdout −2%"] = [f"{(d[hold].h10_maxdd<=-2).mean():.0%}"] + [f"{(d[m & hold].h10_maxdd<=-2).mean():.0%} ({(m&hold).sum()})" for m in masks.values()]
    for c in ("P(dd10≤−2%)", "P(dd10≤−5%)"): t[c] = [f"{v:.0%}" for v in t[c]]
    t["ret20 중앙"] = [f"{v:+.2f}" for v in t["ret20 중앙"]]
    print(t.to_markdown())
    bands = [(0, 16), (16, 20), (20, 25), (25, 35), (35, 99)]
    print("\n같은 VIX대: 신호 vs 밴드 전체 P(dd10≤−2%) (n)")
    for k, m in masks.items():
        parts = []
        for lo, hi in bands:
            b = (d.vix >= lo) & (d.vix < hi)
            if (m & b).sum() >= 15:
                parts.append(f"VIX {lo}-{hi}: {(d[m&b].h10_maxdd<=-2).mean():.0%} vs {(d[b].h10_maxdd<=-2).mean():.0%} ({(m&b).sum()})")
        print(f"- {k}: " + "; ".join(parts))


if __name__ == "__main__":
    main()

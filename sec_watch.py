# -*- coding: utf-8 -*-
"""SEC watch section for the daily stock report (EdgarTools).

Fail-open by design: any error returns "" so the daily report is never
blocked or altered by an EDGAR problem. Only covers US-listed tickers
passed in by the caller (currently INTC).
Identity: SEC fair-access requires a declared User-Agent; override with
env var EDGAR_IDENTITY if needed.
"""
import os
import warnings
from datetime import date, timedelta

warnings.filterwarnings("ignore")

_DEFAULT_IDENTITY = "JIN ZIPENG 13133609520jin@gmail.com"


def _money(v):
    if v is None:
        return "—"
    sign = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1e9:
        return f"{sign}${v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{sign}${v / 1e6:.0f}M"
    return f"{sign}${v:,.0f}"


def sec_section(ticker: str) -> str:
    """Return a markdown block with SEC filing/financial/insider facts
    for `ticker`, or "" on any failure."""
    try:
        from edgar import Company, set_identity

        set_identity(os.environ.get("EDGAR_IDENTITY", _DEFAULT_IDENTITY))
        c = Company(ticker.upper())
        lines = [f"## SEC 动向 · {ticker.upper()}（{c.name}）"]

        try:
            fl = c.get_filings(form=["10-K", "10-Q", "8-K"]).head(5)
            items = [f"{f.filing_date} {f.form}" for f in fl]
            if items:
                lines.append("- 最近申报：" + "；".join(items))
        except Exception:
            pass

        try:
            facts = c.facts
            ttm_rev = facts.get_ttm_revenue().value
            ttm_ni = facts.get_ttm_net_income().value
            lines.append(f"- 近12个月：营收 {_money(ttm_rev)}｜净利润 {_money(ttm_ni)}")
            for label, concept in (
                ("季度营收", "RevenueFromContractWithCustomerExcludingAssessedTax"),
                ("季度净利润", "NetIncomeLoss"),
            ):
                df = facts.time_series(concept)
                rows = [
                    (str(r.period_end)[:10], int(r.duration_days), float(r.numeric_value))
                    for r in df.itertuples()
                    if r.numeric_value is not None
                ]
                q = sorted([p for p in rows if 70 <= p[1] <= 100])[-4:]
                if q:
                    txt = "；".join(f"{d} {_money(v)}" for d, _, v in q)
                    lines.append(f"- {label}（近4季）：{txt}")
        except Exception:
            pass

        try:
            since = str(date.today() - timedelta(days=120))
            f4 = c.get_filings(form="4")
            recent = [f for f in f4 if str(f.filing_date) >= since]
            if recent:
                lines.append(
                    f"- 高管申报（Form 4）：近120天 {len(recent)} 笔，最近一笔 {recent[0].filing_date}"
                )
            else:
                lines.append("- 高管申报（Form 4）：近120天无")
        except Exception:
            pass

        return "\n".join(lines) if len(lines) > 1 else ""
    except Exception:
        return ""

"""Build dashboard.html from results/. One file, no internet needed.

Run after retail.run:  python -m retail.dashboard
"""
import html
import json

import pandas as pd

from .database import ROOT

STEPS = ["#cce3fd", "#9dc8f7", "#6aabf1", "#257de0", "#1757ac"]


def money(v):
    return f"£{v / 1e6:.2f}M" if abs(v) >= 1e6 else f"£{v / 1e3:.0f}K" if abs(v) >= 1e4 else f"£{v:,.0f}"


def monthly_chart(m):
    w, h, left, base = 720, 246, 48, 220
    top = 1.65e6
    step = (w - left) / len(m)
    parts = []
    for t in (0, .5e6, 1e6, 1.5e6):
        y = base - t / top * 200
        parts.append(f'<line x1="{left}" x2="{w}" y1="{y}" y2="{y}" class="grid"/>'
                     f'<text x="{left - 8}" y="{y + 4}" class="tick" text-anchor="end">{t / 1e6:.1f}M</text>')
    for i, r in enumerate(m.itertuples()):
        x, bh = left + i * step + step * .16, r.net_sales / top * 200
        part = i == len(m) - 1
        label = pd.Timestamp(r.month + "-01").strftime("%b") + ("*" if part else "")
        tip = f"{r.month}: {money(r.net_sales)} net, {r.orders:,} orders" + (" (only 9 days)" if part else "")
        parts.append(f'<g data-tip="{tip}" tabindex="0"><rect x="{x - step * .16}" y="10" width="{step}" height="210" fill="transparent"/>'
                     f'<path class="bar{" partial" if part else ""}" d="M{x:.1f},{base}v{-(bh - 4):.1f}q0,-4 4,-4h{step * .68 - 8:.1f}q4,0 4,4v{bh - 4:.1f}z"/></g>'
                     f'<text x="{x + step * .34:.1f}" y="238" class="tick" text-anchor="middle">{label}</text>')
        if r.net_sales == m.net_sales.max():
            parts.append(f'<text x="{x + step * .34:.1f}" y="{base - bh - 6:.1f}" class="value" text-anchor="middle">{money(r.net_sales)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Net sales per month">{"".join(parts)}</svg>'


def retention_table(r):
    """Only full months, so the last nine days do not look like a drop."""
    end = pd.Period("2011-11", "M")
    rows = []
    for cohort, g in r.groupby("cohort"):
        start = pd.Period(cohort, "M")
        if start >= end:
            continue
        cells = [f"<th>{cohort}</th><td>{g.customers.iloc[0]:,}</td>"]
        share = dict(zip(g.months_later, g.share))
        for k in range(1, 12):
            if start + k > end:
                cells.append("<td></td>")
                continue
            v = share.get(k, 0)
            i = min(4, max(0, int((v - .10) / .08)))
            cells.append(f'<td class="cell" style="background:{STEPS[i]};color:{"#fff" if i > 2 else "#191919"}" '
                         f'data-tip="First order {cohort}: {v:.0%} bought again {k} month(s) later">{v:.0%}</td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    head = "".join(f"<th>{k}</th>" for k in range(1, 12))
    return f'<div class="scroll"><table class="heat"><tr><th>First order</th><th>Customers</th>{head}</tr>{"".join(rows)}</table></div>'


def ranking_bars(r):
    out = []
    for x in r.sort_values("share_of_future_sales", ascending=False).itertuples():
        out.append(f'<div class="hrow" tabindex="0" data-tip="{x.ranking}: {x.bought_again:.0%} of the chosen customers bought again">'
                   f'<span>{x.ranking}</span><div class="track"><i style="width:{x.share_of_future_sales * 100:.1f}%"></i></div>'
                   f'<b>{x.share_of_future_sales:.0%}</b></div>')
    return "".join(out)


def table(df, names):
    head = "".join(f"<th>{n}</th>" for n in names)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>" for row in df)
    return f'<div class="scroll"><table><tr>{head}</tr>{body}</table></div>'


CSS = """
:root{--page:#f9f9f9;--card:#fff;--ink:#191919;--muted:#666;--line:#e7e7e7;--blue:#257de0}
@media(prefers-color-scheme:dark){:root{--page:#0b0b0b;--card:#191919;--ink:#efefef;--muted:#9c9c9c;--line:#303030;--blue:#338ced}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:32px 20px;display:grid;gap:20px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}h2{font-size:17px;margin:0 0 4px}
p{margin:0 0 12px;color:var(--muted);max-width:75ch}section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;min-width:0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:20px}.kpis b{display:block;font-size:26px;line-height:1.3}.kpis span{color:var(--muted);font-size:13px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:20px}svg{width:100%;height:auto;display:block}
.grid{stroke:var(--line)}.tick{fill:var(--muted);font-size:12px}.value{fill:var(--ink);font-size:12px;font-weight:600}.bar{fill:var(--blue)}.partial{opacity:.4}
g[data-tip]:hover .bar{opacity:.75}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}th:first-child,td:first-child{text-align:left}th{font-weight:600;color:var(--muted)}
.heat td,.heat th{border:2px solid var(--card);text-align:center;padding:6px}.hrow{display:grid;grid-template-columns:150px 1fr 44px;gap:10px;align-items:center;padding:6px 0;font-size:14px}
.track i{display:block;height:16px;background:var(--blue);border-radius:0 4px 4px 0}.hrow b{text-align:right}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--page);padding:6px 10px;border-radius:6px;font-size:13px;opacity:0;max-width:280px;z-index:2}
"""
JS = """
const tip=document.getElementById('tip');
const show=(e,x,y)=>{const t=e.target.closest('[data-tip]');if(!t){tip.style.opacity=0;return}
tip.textContent=t.dataset.tip;tip.style.opacity=1;const b=tip.getBoundingClientRect();
tip.style.left=Math.max(8,Math.min(x+14,innerWidth-b.width-8))+'px';tip.style.top=Math.max(8,y-b.height-12)+'px'};
addEventListener('pointermove',e=>show(e,e.clientX,e.clientY));
addEventListener('focusin',e=>{const b=e.target.getBoundingClientRect();show(e,b.left,b.top)});
addEventListener('focusout',()=>tip.style.opacity=0);
"""


def build():
    read = lambda n: pd.read_csv(ROOT / "results" / f"{n}.csv")
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    top = read("concentration").iloc[0]
    seg = read("segments_backtest").merge(
        read("segments_today").rename(columns={"customers": "today"})[["segment", "today"]], on="segment")
    pairs = read("bought_together").sort_values("lift", ascending=False).head(6)
    countries = read("countries").head(6)
    plan = s["test_plan"]
    kpis = [(money(s["net_sales"]), "net sales, 1 Dec 2010 to 9 Dec 2011"), (f"{s['orders']:,}", "orders"),
            (f"{s['customers']:,}", "known customers"),
            (f"{s['customers_with_2_or_more_orders']:.0%}", "of customers ordered 2+ times"),
            (f"{top.share:.0%}", "of customer sales from the top 10%")]
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Retail growth dashboard</title><style>{CSS}</style></head><body><main>
<header><h1>Who should a gift shop try to keep?</h1><p>Real sales of a UK online gift shop, 1 Dec 2010 to 9 Dec 2011. Many of its customers are small shops that buy to resell.</p></header>
<section class="kpis">{"".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in kpis)}</section>
<section><h2>Sales grow strongly from September</h2><p>Net sales per month in pounds, after cancellations. *December 2011 has only 9 days.</p>{monthly_chart(read("monthly"))}</section>
<section><h2>In most groups, about 1 in 5 new customers buys again the next month</h2><p>Share of customers who bought again, by months after their first order. The December 2010 group also holds older customers, because the data starts there.</p>{retention_table(read("retention"))}</section>
<div class="two"><section><h2>A simple ranking is as good as machine learning</h2><p>If the shop picks 20% of customers on 1 September 2011, how much of the next three months' sales come from them?</p>{ranking_bars(read("rankings"))}</section>
<section><h2>Customer groups</h2><p>"Bought again" and "later sales" are what really happened from September to November 2011. "People now" is on 9 December 2011.</p>{table([(r.segment, f"{r.customers:,}", f"{r.bought_again:.0%}", money(r.future_sales), f"{r.today:,}") for r in seg.itertuples()], ["Group", "People", "Bought again", "Later sales", "People now"])}</section>
<section><h2>Often bought together</h2><p>Lift 10 means ten times more often than by chance.</p>{table([(f"{r.product_a.title()} + {r.product_b.title()}", f"{r.together:,}", f"{r.lift:.0f}") for r in pairs.itertuples()], ["Products", "Orders", "Lift"]).replace("<table>", '<table class="wrap">')}</section>
<section><h2>Countries</h2><p>The UK is most of the business.</p>{table([(r.country, f"{r.orders:,}", money(r.net_sales), f"{r.share:.1%}") for r in countries.itertuples()], ["Country", "Orders", "Net sales", "Share"])}</section></div>
<section><h2>What I would do</h2><p>1. Protect the best customers first: that group made {seg.loc[seg.segment == "Best", "future_sales"].iloc[0] / seg.future_sales.sum():.0%} of later sales.</p>
<p>2. Test a message to "Good but leaving" customers on a random half, and compare it with the other half. This group has only {plan['customers_today']} people, about {plan['customers_today'] // 2} per half, and seeing a 15-point effect needs {plan['group_size']['+15 points']} per half. So the test can only show a big effect.</p>
<p>3. Do not send to everybody just because the ranking says they will buy. Many of them would buy anyway. Only the test shows what the message changes.</p></section>
<p>Data: Online Retail, UCI Machine Learning Repository, CC BY 4.0. Lines without a customer number are in the sales totals but not in the customer numbers.</p>
</main><div id="tip" role="status"></div><style>.wrap td:first-child{{white-space:normal}}</style><script>{JS}</script></body></html>"""
    (ROOT / "dashboard.html").write_text(doc)


if __name__ == "__main__":
    build()
    print("saved dashboard.html")

"""Build the report figures from the curated (real, sourced) data in data/manual/."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREY, GREY_D = "#2a78d6", "#eb6834", "#b9b8b2", "#7a7974"
INK, INK2 = "#0b0b0b", "#52514e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GREY,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})

kpi = pd.read_csv(ROOT / "data/manual/reit_quarterly_kpis.csv")
peers = pd.read_csv(ROOT / "data/manual/peer_snapshot_2026q3.csv")


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 1. FFO per unit
f = kpi.dropna(subset=["ffo_per_unit_diluted"])
fig, ax = plt.subplots(figsize=(6.5, 3.2))
bars = ax.bar(f["fiscal_quarter"], f["ffo_per_unit_diluted"], color=BLUE, width=0.55)
for b, v in zip(bars, f["ffo_per_unit_diluted"]):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"${v:.2f}", ha="center", color=INK, fontsize=9)
ax.axhline(1.85 / 4, color=ORANGE, lw=1.5, ls="--")
ax.text(0.99, 0.97, "- - Quarterly distribution paid: $0.46/unit", transform=ax.transAxes, color=ORANGE,
        ha="right", va="top", fontsize=8.5)
ax.set_ylabel("FFO per unit, diluted (CAD)")
ax.set_ylim(0, 0.8)
ax.grid(axis="y", color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
save(fig, "fig_ffo_per_unit.png")

# 2. Leverage
l = kpi.dropna(subset=["adj_debt_to_adj_ebitda_x"])
fig, ax = plt.subplots(figsize=(6.5, 3.0))
ax.plot(l["fiscal_quarter"], l["adj_debt_to_adj_ebitda_x"], color=BLUE, lw=2, marker="o", ms=7)
for x, v in zip(l["fiscal_quarter"], l["adj_debt_to_adj_ebitda_x"]):
    ax.text(x, v + 0.04, f"{v:.1f}x", ha="center", color=INK, fontsize=9)
ax.set_ylabel("Adjusted debt / adjusted EBITDA (x)")
ax.set_ylim(9.3, 10.2)
ax.grid(axis="y", color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
save(fig, "fig_leverage.png")

# 3. Peer occupancy
p = peers.sort_values("occupancy_pct")
fig, ax = plt.subplots(figsize=(6.5, 2.8))
cols = [BLUE if t == "SRU.UN" else GREY for t in p["ticker"]]
ax.barh(p["name"], p["occupancy_pct"], color=cols, height=0.55)
for y, v in enumerate(p["occupancy_pct"]):
    ax.text(v + 0.05, y, f"{v:.1f}%", va="center", color=INK, fontsize=9)
ax.set_xlim(95, 100.2)
ax.set_xlabel("Reported occupancy, Q3 2026 (%) - bases differ, see Table 3")
save(fig, "fig_peer_occupancy.png")

# 4. Yield comparison
y = pd.DataFrame({
    "label": ["SmartCentres (SRU.UN)", "RioCan (REI.UN)", "Choice Properties (CHP.UN)",
              "GoC 10-year bond", "BoC policy rate"],
    "value": [6.7, 5.6, 5.1, 3.82, 2.50],
    "color": [BLUE, GREY, GREY, GREY_D, GREY_D],
})[::-1]
fig, ax = plt.subplots(figsize=(6.5, 2.9))
ax.barh(y["label"], y["value"], color=y["color"], height=0.55)
for i, v in enumerate(y["value"]):
    ax.text(v + 0.08, i, f"{v:.2f}%", va="center", color=INK, fontsize=9)
ax.set_xlim(0, 7.8)
ax.set_xlabel("Distribution yield or interest rate (%), Sep-Nov 2026")
save(fig, "fig_yield_vs_rates.png")


# 5. Pipeline architecture
def box(ax, x, y, w, h, text, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.04",
                                fc=fc, ec=GREY_D, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8, color=INK, wrap=True)


fig, ax = plt.subplots(figsize=(7.5, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
srcs = ["Yahoo Finance\n(yfinance)", "Bank of Canada\nValet API", "wowa.ca\n(HTML scrape)",
        "smartcentres.com\n(WP JSON API)", "MD&A / press releases\n(SEDAR+, manual)"]
for i, s in enumerate(srcs):
    box(ax, 0.0, 4.1 - i * 0.95, 2.3, 0.75, s, "#eef4fc")
box(ax, 2.8, 1.2, 1.9, 2.6, "EXTRACT\nsrc/extract\n\nraw snapshots\n(data/raw)", "#f6f5f2")
box(ax, 5.1, 1.2, 1.9, 2.6, "TRANSFORM\n& VALIDATE\nclean, dedupe,\ntype, derive\n+ OpenRefine\n+ DQ report", "#f6f5f2")
box(ax, 7.4, 2.6, 2.4, 1.2, "LOAD\nMySQL star schema\nreit_analytics", "#fdf0ea")
box(ax, 7.4, 1.0, 2.4, 1.2, "SERVE\nSQL views ->\nPower BI / Tableau", "#fdf0ea")
for i in range(5):
    ax.annotate("", xy=(2.8, 2.5), xytext=(2.3, 4.47 - i * 0.95),
                arrowprops=dict(arrowstyle="->", color=GREY_D, lw=0.8))
for a, b in [((4.7, 2.5), (5.1, 2.5)), ((7.0, 2.9), (7.4, 3.2)), ((8.6, 2.6), (8.6, 2.2))]:
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color=GREY_D, lw=1))
save(fig, "fig_pipeline_architecture.png")

# 6. Star schema
fig, ax = plt.subplots(figsize=(7.5, 4.4)); ax.set_xlim(0, 10); ax.set_ylim(0, 6.4); ax.axis("off")
dims = {"dim_security\n(ticker PK)": (0.2, 2.75), "dim_date\n(date_key PK)": (7.6, 4.2),
        "dim_rate_series\n(series_code PK)": (7.6, 1.2)}
fact_names = ["fact_price_daily", "fact_distribution", "fact_monthly_metrics",
              "fact_reit_kpi_quarterly", "fact_peer_snapshot", "fact_rate_daily"]
facts = {n: (3.6, 5.4 - i * 1.0) for i, n in enumerate(fact_names)}
for t, (x, y) in dims.items():
    box(ax, x, y, 2.2, 0.9, t, "#eef4fc")
for t, (x, y) in facts.items():
    box(ax, x, y, 2.6, 0.7, t, "#fdf0ea")
for n in fact_names[:5]:
    fx, fy = facts[n]; ax.plot([fx, 2.4], [fy + 0.35, 3.2], color=GREY, lw=0.8, zorder=0)
for n in ["fact_price_daily", "fact_distribution", "fact_monthly_metrics", "fact_reit_kpi_quarterly", "fact_rate_daily"]:
    fx, fy = facts[n]; ax.plot([fx + 2.6, 7.6], [fy + 0.35, 4.65], color=GREY, lw=0.8, zorder=0)
fx, fy = facts["fact_rate_daily"]; ax.plot([fx + 2.6, 7.6], [fy + 0.35, 1.65], color=GREY, lw=0.8, zorder=0)
ax.text(5.0, 6.25, "Facts (orange) join to conformed dimensions (blue) on ticker, date and series_code",
        ha="center", fontsize=8, color=INK2)
save(fig, "fig_star_schema.png")
print("figures written to", OUT)

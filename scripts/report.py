"""Export the results to results/*.json, draw the chart and fill the numbers into README.md. All maths lives in the SQL models."""
import json
import pathlib

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "bank_health.duckdb"), read_only=True)


def rows(sql):
    cur = con.execute(sql)
    names = [d[0] for d in cur.description]
    return [{k: round(v, 10) if isinstance(v, float) else v for k, v in zip(names, r)} for r in cur.fetchall()]


def save(name, data):
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / name).write_text(json.dumps(data, indent=2, default=float) + "\n")


europe = rows("from europe_by_period order by period")
change = rows("from portfolio_change order by bank_group, portfolio_id")
cells = rows("from country_portfolio_change order by portfolio_id, country")
one_out = rows("""select area, portfolio_id, min(stage_2_change_points) as stage_2_lowest, max(stage_2_change_points) as stage_2_highest,
                  min(npl_change_points) as npl_lowest, max(npl_change_points) as npl_highest from without_one_bank group by all order by all""")
published = rows("""select e.metric, coalesce(p.portfolio, 'All loans') as portfolio, e.period, e.published_percent,
                    case when e.portfolio_id is null then
                         100 * case e.metric when 'npl_ratio' then u.npl_ratio when 'coverage_ratio' then u.coverage_ratio
                                             when 'cet1_ratio' then u.cet1_ratio else u.stage_2_share_amortised end
                         else 100 * b.npl_ratio end as our_percent
                    from eba_published as e join europe_by_period as u on u.period = e.period
                    left join dim_portfolio as p on p.portfolio_id = e.portfolio_id
                    left join portfolio_by_period as b on b.portfolio_id = e.portfolio_id and b.period = e.period and b.bank_group = 'everybody'
                    order by all""")
starts = rows("from start_quarter_check order by country, portfolio, period")
save("start_quarter.json", starts)
save("europe.json", europe)
save("portfolio_change.json", {"by_bank_group": change, "without_one_bank": one_out})
save("country_portfolio.json", cells)
save("check_against_eba.json", published)

everybody = {r["portfolio"]: r for r in change if r["bank_group"] == "everybody"}
same = {r["portfolio"]: r for r in change if r["bank_group"] == "same banks"}
cell = {(r["country"], r["portfolio"]): r for r in cells}
detail = [r for r in cells if r["portfolio_level"] == "Of which"]
worse = [r for r in detail if r["is_worse"]]
solid = [r for r in worse if r["is_worse_without_any_bank"]]
strict = [r for r in solid if min(r["stage_2_change_points"], r["npl_change_points"]) >= 0.2]
spread = {(r["area"], r["portfolio_id"]): r for r in one_out}
headline = [r for r in published if r["portfolio"] == "All loans"]
by_portfolio = [r for r in published if r["portfolio"] != "All loans"]
top = everybody["Commercial property"]
sme, cards, fr_cards, de_cre = (cell[k] for k in [("France", "Small and medium companies"), ("Germany", "Consumer credit"), ("France", "Consumer credit"), ("Germany", "Commercial property")])
# The sentences in the README name these results. Stop if the data ever says something else.
assert top["change_rank"] == 1 and same["Commercial property"]["change_rank"] == 1
assert {(r["country"], r["portfolio"]) for r in solid} == {(r["country"], r["portfolio"]) for r in (sme, cards, fr_cards)}
assert {(r["country"], r["portfolio"]) for r in worse} - {(r["country"], r["portfolio"]) for r in solid} == {("Germany", "Small and medium companies"), ("Austria", "Small and medium companies")}
assert {(r["country"], r["portfolio"]) for r in strict} == {(r["country"], r["portfolio"]) for r in (sme, cards)}
assert all(round(r["our_percent"], 1) == r["published_percent"] for r in headline)

path = {}
for r in starts:
    path.setdefault((r["country"], r["portfolio"]), []).append(r)
sme_path, cards_path, fr_path = (path[r["country"], r["portfolio"]] for r in (sme, cards, fr_cards))
steady = {k for k, v in path.items() if all(r["is_worse_from_here"] for r in v[:-1]) and v[0]["portfolio_level"] == "Of which"}
assert steady == {("France", "Small and medium companies"), ("Germany", "Small and medium companies")}
assert all(a["stage_2_share"] < b["stage_2_share"] and a["npl_ratio"] < b["npl_ratio"] for a, b in zip(sme_path, sme_path[1:]))
assert [r["is_worse_from_here"] for r in fr_path] == [True, True, False, False] and [r["is_worse_from_here"] for r in cards_path] == [True, False, False, False]
assert {k for k, v in path.items() if v[0]["portfolio_level"] == "Main"} == {("Austria", "Companies"), ("Ireland", "Companies")}
# Printed in the country table of the EBA Risk Dashboard Q2 2025, page "Loans: NPL and coverage ratios".
EBA_COUNTRY = {"eba_fr_sme": "4.6% → 4.8% → 5.0%", "eba_de_cre": "5.3% → 5.8% → 6.2%"}

p = lambda x, d=1: f"{100 * x:.{d}f}%"
pts = lambda x, d=2: f"{abs(x):.{d}f}"
signed = lambda x: f"{x:+.2f}".replace("-", "−")
bn = lambda x: f"{x / 1000:,.0f}"
values = EBA_COUNTRY | {
    "sme_path": ", ".join(p(r["stage_2_share"]) for r in sme_path), "cards_s2_dec": p(cards_path[1]["stage_2_share"]),
    "cards_top": f"{100 * cards_path[-1]['largest_bank_share']:.0f}%", "all_cells": str(len(cells)),
    "cre_points": pts(top["stage_2_change_points"]), "cre_first": p(top["stage_2_first"]), "cre_last": p(top["stage_2_last"]),
    "cre_same": pts(same["Commercial property"]["stage_2_change_points"]), "cre_one_out": pts(spread["Europe", 312]["stage_2_highest"]),
    "cb_points": pts(everybody["Central banks (loans)"]["stage_2_change_points"]),
    "cells": str(len(detail)), "worse": str(len(worse)), "solid": str(len(solid)),
    "better": str(sum(r["stage_2_change_points"] <= -0.1 and r["npl_change_points"] <= -0.1 for r in detail)),
    "decre_s2_first": p(de_cre["stage_2_first"]), "decre_s2_last": p(de_cre["stage_2_last"]), "decre_npl_first": p(de_cre["npl_first"]), "decre_npl_last": p(de_cre["npl_last"]),
    "mort_all": signed(everybody["Residential mortgages"]["stage_2_change_points"]), "mort_same": signed(same["Residential mortgages"]["stage_2_change_points"]),
    "npl": p(europe[-1]["npl_ratio"], 2), "stage2": p(europe[-1]["stage_2_share_amortised"]), "coverage": p(europe[-1]["coverage_ratio"]), "cet1": p(europe[-1]["cet1_ratio"]),
    "npl0": p(europe[0]["npl_ratio"], 2), "stage20": p(europe[0]["stage_2_share_amortised"]), "coverage0": p(europe[0]["coverage_ratio"]), "cet10": p(europe[0]["cet1_ratio"]),
    "checks": str(len(headline)), "portfolio_checks": str(len(by_portfolio)),
    "portfolio_gap": f"{max(abs(r['our_percent'] - r['published_percent']) for r in by_portfolio):.2f}",
    "same_banks": str(con.execute("select count(*) from dim_bank where is_in_every_period").fetchone()[0]),
    "named_banks": str(con.execute("select count(*) from dim_bank where not is_group and periods_with_loans > 0").fetchone()[0]),
    "capital_rows": str(con.execute("select count(*) from fct_capital").fetchone()[0]),
    "loans": f"{(europe[-1]['gross_loans']) / 1e6:.1f}",
}
for key, r in {"sme": sme, "cards": cards, "fr": fr_cards}.items():
    values |= {f"{key}_bn": bn(r["gross_loans"]), f"{key}_s2_first": p(r["stage_2_first"]), f"{key}_s2_last": p(r["stage_2_last"]),
               f"{key}_npl_first": p(r["npl_first"], 2), f"{key}_npl_last": p(r["npl_last"], 2), f"{key}_banks": str(r["banks"])}
readme = (ROOT / "docs" / "README.template.md").read_text()
for key, value in values.items():
    readme = readme.replace("{{" + key + "}}", value)
assert "{{" not in readme, "unfilled placeholder in README"
(ROOT / "README.md").write_text(readme)

INK, SOFT, GREY = "#191919", "#666666", "#bdbdbd"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12})
fig, ax = plt.subplots(figsize=(9.6, 5.6))
ax.axhspan(0, 1.3, xmin=7.6 / 11.6, color="#fdeee6", zorder=0)
ax.axhline(0, color="#9a9a9a", lw=1, zorder=1)
ax.axvline(0, color="#9a9a9a", lw=1, zorder=1)
orange = {id(r) for r in solid}
for r in detail:
    color = "#f47230" if id(r) in orange else "#6a4ce2" if r is de_cre else GREY
    ax.scatter(r["stage_2_change_points"], r["npl_change_points"], s=30 + r["gross_loans"] / 1000 * 0.55, color=color,
               alpha=1 if color != GREY else 0.6, edgecolor="white", lw=1.2, zorder=3 if color != GREY else 2)
for r, text, dx, dy, ha in [(sme, "France,\nsmall companies", 17, 10, "left"), (cards, "Germany,\nconsumer credit", 0, 13, "center"),
                            (fr_cards, "France, consumer credit", 14, -9, "left"), (de_cre, "Germany, commercial property:\nfewer warnings, more bad loans", -12, 0, "right")]:
    ax.annotate(text, (r["stage_2_change_points"], r["npl_change_points"]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center" if ha != "center" else "bottom",
                color=INK, fontsize=11, fontweight="bold")
ax.text(3.9, 1.24, "worse on both signs", color="#b8471a", ha="right", va="top", fontsize=11)
ax.text(-7.5, -1.62, "better on both signs", color=SOFT, ha="left", va="bottom", fontsize=11)
assert all(-7.6 <= r["stage_2_change_points"] <= 4 and -1.7 <= r["npl_change_points"] <= 1.3 for r in detail), "a dot is outside the chart"
ax.set_xlim(-7.6, 4)
ax.set_ylim(-1.7, 1.3)
ax.set_xticks(range(-6, 5, 2), ["−6", "−4", "−2", "0", "+2", "+4"])
ax.set_yticks([-1.5, -1, -0.5, 0, 0.5, 1], ["−1.5", "−1.0", "−0.5", "0", "+0.5", "+1.0"])
ax.set_xlabel("Change in stage 2 share (early warning), percentage points", color=SOFT)
ax.set_ylabel("Change in non-performing share, points", color=SOFT)
ax.set_title("Where loans got worse, September 2024 to June 2025", loc="left", color=INK, fontsize=13)
ax.tick_params(colors=SOFT, length=0)
for side in ax.spines.values():
    side.set_visible(False)
note = "One dot = one portfolio of the banks of one country, size = loans. Source: EBA 2025 transparency exercise."
fig.text(0.012, 0.01, note, color=SOFT, fontsize=9.5)
fig.tight_layout(rect=(0, 0.035, 1, 1))
fig.savefig(ROOT / "docs" / "worse_or_better.png", dpi=170, facecolor="white")
print(json.dumps(values, indent=1))

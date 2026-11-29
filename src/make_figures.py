"""Draw the charts from results.json and the per-fit files in checks/raw/.

Usage: python src/make_figures.py
"""
import glob
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#191919", "#666666"
LABEL = {"A_textbook": "A. Textbook", "B_far_from_prior": "B. True ROI far\nfrom the prior", "C_confounded": "C. Demand\ndrives media",
         "D_national": "D. National\ndata only", "E_calibrated": "E. Confounded, search\nprior from experiment"}
CHANNELS = ["search", "social", "video"]

plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GREY, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "font.family": "DejaVu Sans"})


def load(name):
    return [json.load(open(f)) for f in sorted(glob.glob(str(ROOT / "checks" / "raw" / name / "*.json")))]


def fig_coverage(res):
    names = [n for n in LABEL if n in res["scenarios"]]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    for i, n in enumerate(names):
        c = res["scenarios"][n]["coverage"]
        ok = c["boot95"][0] <= 0.90 <= c["boot95"][1]
        ax.bar(i, 100 * c["value"], color=BLUE if ok else ORANGE, width=0.6)
        ax.vlines(i, 100 * c["boot95"][0], 100 * c["boot95"][1], color=INK, lw=2)
        ax.text(i + 0.08, 100 * c["value"] + 2, f"{100 * c['value']:.0f}%", fontsize=17, fontweight="bold")
    ax.axhline(90, color=INK, ls="--", lw=1.5)
    ax.text(len(names) - 0.5, 91.5, "target: 90%", ha="right", fontsize=13)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([LABEL[n] for n in names], fontsize=12)
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylabel("90% intervals that contain the true ROI")
    ax.set_title("How often Meridian's 90% interval\ncontained the true ROI")
    n = res["scenarios"][names[0]]["n_datasets"]
    fig.text(0.01, 0.01, f"{n} simulated datasets per scenario. Lines: 95% bootstrap interval. Orange: interval misses 90%.",
             color=GREY, fontsize=12)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG / "01_coverage.png", dpi=160)
    plt.close(fig)


def fig_recovery(res):
    """Estimate divided by truth, one dot per dataset and channel, per scenario."""
    names = [n for n in LABEL if n in res["scenarios"]]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    rng = np.random.default_rng(0)
    for i, n in enumerate(names):
        for j, ch in enumerate(CHANNELS):
            r = [f["channels"][ch]["median"] / f["truth"]["roi"][ch] for f in load(n)]
            x = i + (j - 1) * 0.24 + rng.uniform(-0.06, 0.06, len(r))
            ax.scatter(x, r, s=42, color=[BLUE, ORANGE, GREY][j], alpha=0.75, edgecolor="white", lw=0.6, label=ch.capitalize() if i == 0 else None)
    ax.axhline(1, color=INK, ls="--", lw=1.5)
    ax.text(len(names) - 0.5, 1.07, "estimate = truth", ha="right", fontsize=13)
    ax.set_yscale("log")
    ax.set_yticks([0.25, 0.5, 1, 2, 4, 8])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}x")
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([LABEL[n] for n in names], fontsize=12)
    ax.set_ylabel("Estimated ROI divided by true ROI (log scale)")
    ax.set_title("Estimated ROI against the truth,\none dot per dataset and channel")
    ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG / "02_recovery.png", dpi=160)
    plt.close(fig)


def fig_calibration(res):
    if "E_calibrated" not in res["scenarios"] or "C_confounded" not in res["scenarios"]:
        return
    fig, ax = plt.subplots(figsize=(10, 6.2))
    w = 0.36
    for k, (n, c, name) in enumerate([("C_confounded", GREY, "Default prior on every channel"), ("E_calibrated", BLUE, "Search prior set from an experiment")]):
        by = res["scenarios"][n]["by_channel"]
        vals = [by[ch]["mean_of_estimates"] / by[ch]["true_roi"] for ch in CHANNELS]
        xs = np.arange(3) + (k - 0.5) * w
        ax.bar(xs, vals, width=w - 0.03, color=c, label=name)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.08, f"{v:.1f}x", ha="center", fontsize=15, fontweight="bold")
    ax.axhline(1, color=INK, ls="--", lw=1.5)
    ax.text(-0.45, 1.08, "estimate = truth", ha="left", fontsize=13, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.set_ylim(0, 7.6)
    ax.set_xticks(range(3))
    ax.set_xticklabels([c.capitalize() for c in CHANNELS])
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}x")
    ax.set_ylabel("Mean estimated ROI divided by true ROI")
    ax.set_title("An experiment-based prior on search\nhelped search and hurt the other two")
    ax.legend(frameon=False, loc="upper left", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG / "03_calibration.png", dpi=160)
    plt.close(fig)


def fig_geo_national(res):
    sc = res["scenarios"]
    names = [("A_textbook", "20 regions", BLUE), ("D_national", "National,\nMeridian's default (1 knot)", ORANGE), ("D_national_13_knots", "National, 13 knots\n(added after the results)", GREY)]
    if not all(n in sc for n, _, _ in names):
        return
    fig, ax = plt.subplots(figsize=(10, 6.2))
    for x, (n, label, color) in enumerate(names):
        v = 100 * sc[n]["median_abs_rel_err"]["value"]
        ax.bar(x, v, color=color, width=0.55)
        ax.text(x, v + 1, f"{v:.0f}%", ha="center", fontsize=20, fontweight="bold")
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels([label for _, label, _ in names], fontsize=13)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylabel("Typical error of the ROI estimate\n(median absolute error, % of truth)")
    ax.set_ylim(0, 82)
    ax.set_title("The national default missed the season.\nWith knots it matched the regional fit")
    fig.text(0.01, 0.01, f"{sc['A_textbook']['n_datasets']} simulated datasets, the same for all three fits.", color=GREY, fontsize=12)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG / "04_geo_vs_national.png", dpi=160)
    plt.close(fig)


def fig_dose(res):
    names = ["A_textbook", "C_shocks_without_confounding", "C_very_mild_confounding", "C_mild_confounding", "C_confounded"]
    sc = res["scenarios"]
    if not all(n in sc for n in names) or not (ROOT / "checks" / "ols_benchmark.json").exists():
        return
    ols = json.load(open(ROOT / "checks" / "ols_benchmark.json"))
    labels = ["No hidden\ndemand", "Hidden demand,\nno link", "Very weak\nlink", "Weak\nlink", "Strong\nlink"]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    x = np.arange(len(names))
    w = 0.38
    mer = [sc[n]["estimate_over_truth_mean"] for n in names]
    reg = [ols[n]["estimate_over_truth_mean"] for n in names]
    ax.bar(x - w / 2, mer, width=w - 0.03, color=BLUE, label="Meridian")
    ax.bar(x + w / 2, reg, width=w - 0.03, color=GREY, label="Plain regression given the true curves")
    for xs, vals in [(x - w / 2, mer), (x + w / 2, reg)]:
        for a, v in zip(xs, vals):
            ax.text(a, v + 0.12, f"{v:.1f}x", ha="center", fontsize=13, fontweight="bold")
    ax.axhline(1, color=INK, ls="--", lw=1.2, zorder=0)
    ax.set_xlim(-0.6, len(names) - 0.4)
    ax.text(len(names) - 0.42, 1.12, "truth", ha="right", fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{l}\n(corr. {sc[n]['corr_media_demand_mean']:.2f})" for l, n in zip(labels, names)], fontsize=11.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}x")
    ax.set_ylabel("Mean estimated ROI divided by true ROI")
    ax.set_title("A faint link between media and hidden demand\nwas enough to overstate ROI several times")
    ax.legend(frameon=False, loc="upper left", fontsize=13)
    fig.text(0.01, 0.01, "corr.: raw correlation of local media with hidden demand. The three middle scenarios and\nthe regression were added after the main results (not pre-registered).", color=GREY, fontsize=12)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIG / "05_confounding_dose.png", dpi=160)
    plt.close(fig)


def fig_cover(res):
    sc = res["scenarios"]
    if "C_confounded" not in sc or "A_textbook" not in sc:
        return
    truth = sc["A_textbook"]["by_channel"]["search"]["true_roi"]
    rows = [(2, truth, "#c9d4e3", "True return I planted for search"),
            (1, sc["A_textbook"]["by_channel"]["search"]["median_of_estimates"], "#338ced", "Meridian on clean data"),
            (0, sc["C_confounded"]["by_channel"]["search"]["median_of_estimates"], ORANGE, "Meridian when hidden demand moves sales and media")]
    fig = plt.figure(figsize=(16, 9), facecolor="#0e1a2b")
    ax = fig.add_axes([0.07, 0.12, 0.86, 0.60], facecolor="#0e1a2b")
    for y, v, c, name in rows:
        ax.barh(y, v, color=c, height=0.5)
        ax.text(v + 0.12, y, f"${v:.2f}", va="center", color="white", fontsize=42, fontweight="bold")
        ax.text(0, y + 0.36, name, color="white", fontsize=23, va="bottom")
    ax.set_xlim(0, rows[-1][1] * 1.3)
    ax.set_ylim(-0.5, 2.9)
    ax.axis("off")
    fig.text(0.07, 0.87, "I hid a known return in simulated data.", color="white", fontsize=44, fontweight="bold")
    fig.text(0.07, 0.78, "Then I asked Google's Meridian to find it.", color="white", fontsize=44, fontweight="bold")
    fig.text(0.07, 0.05, "Revenue per dollar of search spend, median of 20 simulated datasets", color="#c9d4e3", fontsize=20)
    fig.savefig(FIG / "cover.png", dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    FIG.mkdir(exist_ok=True)
    res = json.load(open(ROOT / "results.json"))
    for f in (fig_coverage, fig_recovery, fig_calibration, fig_geo_national, fig_dose, fig_cover):
        f(res)
    print("figures written")


if __name__ == "__main__":
    main()

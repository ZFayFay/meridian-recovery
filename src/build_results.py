"""Turn the per-fit JSON files in checks/raw/ into results.json. Every number in the README, notebook, charts and post is read from it.

Usage: python src/build_results.py
"""
import glob
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ["search", "social", "video"]
SEED, N_BOOT = 0, 10_000


def load(name):
    return [json.load(open(f)) for f in sorted(glob.glob(str(ROOT / "checks" / "raw" / name / "*.json")))]


def table(fits):
    """Arrays of shape (datasets, channels): truth, median, lo, hi, relative error, covered."""
    g = lambda k: np.array([[f["channels"][c][k] for c in CHANNELS] for f in fits])
    truth = np.array([[f["truth"]["roi"][c] for c in CHANNELS] for f in fits])
    med, lo, hi = g("median"), g("lo90"), g("hi90")
    return {"truth": truth, "median": med, "lo": lo, "hi": hi, "rel_err": med / truth - 1, "covered": (lo <= truth) & (truth <= hi),
            "width_ratio": (hi - lo) / (g("prior_hi90") - g("prior_lo90"))}


def boot(stat, n):
    """Percentile bootstrap over datasets (rows). stat takes an index array and returns a number."""
    rng = np.random.default_rng(SEED)
    draws = [stat(rng.integers(0, n, n)) for _ in range(N_BOOT)]
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def est(value, ci):
    return {"value": float(value), "boot95": ci}


def summarize(fits):
    t = table(fits)
    n = len(fits)
    idx = np.arange(n)
    out = {"n_datasets": n, "seeds": [f["seed"] for f in fits],
           "coverage": est(t["covered"].mean(), boot(lambda i: t["covered"][i].mean(), n)),
           "covered_count": int(t["covered"].sum()), "channel_fits": int(t["covered"].size),
           "mean_rel_err": est(t["rel_err"].mean(), boot(lambda i: t["rel_err"][i].mean(), n)),
           "median_abs_rel_err": est(np.median(np.abs(t["rel_err"])), boot(lambda i: np.median(np.abs(t["rel_err"][i])), n)),
           "rhat_max": float(max(f["rhat_max"] for f in fits)), "fits_with_rhat_above_1.2": int(sum(f["rhat_max"] > 1.2 for f in fits)),
           "r_squared_mean": float(np.mean([f["r_squared"] for f in fits if f.get("r_squared") is not None])) if any(f.get("r_squared") is not None for f in fits) else None,
           "seconds_mean": float(np.mean([f["seconds"] for f in fits])),
           "corr_media_demand_mean": float(np.mean([np.mean(list(f["truth"]["corr_media_demand"].values())) for f in fits])),
           "media_share_of_revenue_mean": float(np.mean([f["truth"]["media_share_of_revenue"] for f in fits])),
           "estimate_over_truth_mean": float((t["median"] / t["truth"]).mean()), "by_channel": {}}
    ok = np.array([f["rhat_max"] <= 1.2 for f in fits])
    if ok.any() and not ok.all():
        out["coverage_rhat_ok_only"] = float(t["covered"][ok].mean())
    for m, c in enumerate(CHANNELS):
        out["by_channel"][c] = {
            "true_roi": float(t["truth"][:, m].mean()),
            "median_of_estimates": float(np.median(t["median"][:, m])), "mean_of_estimates": float(t["median"][:, m].mean()),
            "coverage": est(t["covered"][:, m].mean(), boot(lambda i: t["covered"][i, m].mean(), n)), "covered_count": int(t["covered"][:, m].sum()),
            "mean_rel_err": est(t["rel_err"][:, m].mean(), boot(lambda i: t["rel_err"][i, m].mean(), n)),
            "median_abs_rel_err": float(np.median(np.abs(t["rel_err"][:, m]))),
            "posterior_width_over_prior_width": float(np.median(t["width_ratio"][:, m])),
            "median_interval": [float(np.median(t["lo"][:, m])), float(np.median(t["hi"][:, m]))]}
    # ranking and winner's curse
    true_order = np.argsort(-t["truth"], axis=1)
    est_order = np.argsort(-t["median"], axis=1)
    top = est_order[:, 0]
    out["ranking"] = {"full_order_correct": float((true_order == est_order).all(axis=1).mean()), "top_channel_correct": float((true_order[:, 0] == top).mean()),
                      "mean_rel_err_of_top_ranked": est(t["rel_err"][idx, top].mean(), boot(lambda i: t["rel_err"][i, top[i]].mean(), n))}
    return out, t


def paired(ta, tb, seeds_a, seeds_b, channels=None):
    """Difference in absolute relative error, first minus second, on the datasets both have."""
    common = sorted(set(seeds_a) & set(seeds_b))
    ia, ib = [seeds_a.index(s) for s in common], [seeds_b.index(s) for s in common]
    cols = list(range(len(CHANNELS))) if channels is None else [CHANNELS.index(c) for c in channels]
    a, b = np.abs(ta["rel_err"][ia][:, cols]), np.abs(tb["rel_err"][ib][:, cols])
    n = len(common)
    return {"n_datasets": n, "median_abs_rel_err_first": float(np.median(a)), "median_abs_rel_err_second": float(np.median(b)),
            "difference_in_medians": est(np.median(a) - np.median(b), boot(lambda i: np.median(a[i]) - np.median(b[i]), n)),
            "mean_difference": est((a - b).mean(), boot(lambda i: (a[i] - b[i]).mean(), n)),
            "share_of_datasets_first_is_better": float(((a.mean(axis=1)) < (b.mean(axis=1))).mean())}


def main():
    names = sorted(Path(p).name for p in glob.glob(str(ROOT / "checks" / "raw" / "*")))
    sc, tabs, seeds = {}, {}, {}
    for name in names:
        fits = load(name)
        if fits:
            sc[name], tabs[name] = summarize(fits)
            seeds[name] = sc[name]["seeds"]
    inside = lambda e, x: e["boot95"][0] <= x <= e["boot95"][1]
    h = {}
    if "A_textbook" in sc:
        h["H1"] = {"pass": bool(inside(sc["A_textbook"]["coverage"], 0.90)), "rule": "bootstrap interval of coverage in A contains 90%"}
        h["H2"] = {"pass": bool(inside(sc["A_textbook"]["mean_rel_err"], 0.0)), "rule": "bootstrap interval of mean relative error in A contains 0"}
    if "B_far_from_prior" in sc:
        h["H3"] = {"pass": bool(inside(sc["B_far_from_prior"]["coverage"], 0.90)), "rule": "bootstrap interval of coverage in B contains 90%"}
    if "C_confounded" in sc:
        h["H4"] = {"pass": bool(inside(sc["C_confounded"]["coverage"], 0.90)), "rule": "bootstrap interval of coverage in C contains 90%"}
    comparisons = {}
    if {"A_textbook", "D_national"} <= set(sc):
        d = paired(tabs["A_textbook"], tabs["D_national"], seeds["A_textbook"], seeds["D_national"])
        comparisons["geo_A_vs_national_D"] = d
        h["H5"] = {"pass": bool(d["difference_in_medians"]["value"] < 0 and d["difference_in_medians"]["boot95"][1] < 0),
                   "rule": "median absolute relative error smaller in A than in D, bootstrap interval of the difference excludes 0"}
    if {"C_confounded", "E_calibrated"} <= set(sc):
        d = paired(tabs["E_calibrated"], tabs["C_confounded"], seeds["E_calibrated"], seeds["C_confounded"], ["search"])
        comparisons["calibrated_E_vs_C_search"] = d
        comparisons["calibrated_E_vs_C_other_channels"] = paired(tabs["E_calibrated"], tabs["C_confounded"], seeds["E_calibrated"], seeds["C_confounded"], ["social", "video"])
        cov = sc["E_calibrated"]["by_channel"]["search"]["coverage"]
        h["H6"] = {"pass": bool(d["mean_difference"]["value"] < 0 and d["mean_difference"]["boot95"][1] < 0 and inside(cov, 0.90)),
                   "rule": "search: absolute relative error smaller in E than in C (interval of the mean difference excludes 0) and coverage interval in E contains 90%"}
    # each extra scenario against scenario A or C refit on the same seeds
    same_seeds = {}
    for name in sc:
        base = "A_textbook" if name.startswith("A_") else "C_confounded" if name.startswith("C_") else "D_national" if name.startswith("D_") else None
        if base is None or name in (base,) or base not in sc:
            continue
        keep = [seeds[base].index(x) for x in seeds[name] if x in seeds[base]]
        tb = tabs[base]
        same_seeds[name] = {"baseline": base, "n_datasets": len(keep), "baseline_coverage": float(tb["covered"][keep].mean()),
                            "baseline_median_abs_rel_err": float(np.median(np.abs(tb["rel_err"][keep]))),
                            "baseline_estimate_over_truth_mean": float((tb["median"][keep] / tb["truth"][keep]).mean()),
                            "mean_abs_change_in_estimate": float(np.mean(np.abs(tabs[name]["median"] / tb["median"][keep] - 1))) if len(keep) == len(seeds[name]) else None}
    res = {"bootstrap": {"seed": SEED, "draws": N_BOOT, "unit": "dataset"}, "hypotheses": h, "scenarios": sc, "comparisons": comparisons,
           "same_seed_baselines": same_seeds, "compute_hours_wall_clock": float(sum(v["seconds_mean"] * v["n_datasets"] for v in sc.values()) / 3600)}
    if "E_calibrated" in sc:                    # how far the simulated experiment landed from the true ROI of search
        miss = [abs(f["experiment"]["estimate"] / f["truth"]["roi"]["search"] - 1) for f in load("E_calibrated")]
        res["experiment_in_E"] = {"largest_miss": float(max(miss)), "datasets_missing_by_more_than_15pct": int(sum(m > 0.15 for m in miss)), "n_datasets": len(miss)}
    main5 = ["A_textbook", "B_far_from_prior", "C_confounded", "D_national", "E_calibrated"]
    if all(k in sc for k in main5):
        res["main_fits_with_rhat_above_1.2"] = {"k": int(sum(sc[k]["fits_with_rhat_above_1.2"] for k in main5)), "n": int(sum(sc[k]["n_datasets"] for k in main5))}
    if "A_textbook" in sc:
        res["A_seeds_with_rhat_above_1.2"] = [f["seed"] for f in load("A_textbook") if f["rhat_max"] > 1.2]
    json.dump(res, open(ROOT / "results.json", "w"), indent=1)
    for k, v in h.items():
        print(k, "PASS" if v["pass"] else "FAIL", "|", v["rule"])
    for name, s in sc.items():
        print(f"{name:20s} n={s['n_datasets']:2d} coverage={s['coverage']['value']:.2f} rel_err={s['mean_rel_err']['value']:+.2f} rhat_max={s['rhat_max']:.2f}",
              " ".join(f"{c}:{s['by_channel'][c]['median_of_estimates']:.2f}" for c in CHANNELS))


if __name__ == "__main__":
    main()

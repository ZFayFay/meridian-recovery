"""Yardsticks for Meridian, added after the main results (not pre-registered). Writes checks/ols_benchmark.json.

1. A plain regression with region and week fixed effects that is told the true carryover and saturation curves.
   If it shows the same bias as Meridian in a scenario, the bias comes from the data (a missing variable), not from Meridian.
2. The same regression on the national series, with and without seasonal terms, to explain scenario D.
3. How much of Meridian's R-squared a model with no media at all would get.

Usage: python src/ols_benchmark.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simulate as S

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {  # name -> (confounding, demand_sd, number of seeds), matching src/run_fits.py
    "A_textbook": (0.0, 0.0, 20), "C_shocks_without_confounding": (0.0, 0.15, 10), "C_very_mild_confounding": (0.1, 0.15, 10),
    "C_mild_confounding": (0.3, 0.15, 10), "C_confounded": (1.0, 0.15, 20),
}


def demean(a):
    """Remove region means, then week means."""
    a = a - a.mean(axis=1, keepdims=True)
    return a - a.mean(axis=0, keepdims=True)


def load(confounding, demand_sd, seed):
    sc = S.Scenario("C_confounded" if demand_sd > 0 else "A_textbook", confounding=confounding, demand_sd=demand_sd)
    df, truth = S.simulate(sc, seed, arrays=True)
    G, T = sc.n_geos, sc.n_weeks
    pop = df.population.values.reshape(G, T)
    y = df.revenue.values.reshape(G, T) / pop
    X = []
    for m, c in enumerate(S.CHANNELS):
        med = df[f"{c}_impressions"].values.reshape(G, T) / pop
        X.append(S.hill(S.adstock(med / np.median(med[med > 0]), sc.alpha[m], sc.max_lag), sc.ec[m]))
    return sc, df, truth, pop, y, X


def geo_regression(confounding, demand_sd, seed):
    """Estimate / truth per channel, plus how media relates to hidden demand once region and week effects are removed."""
    sc, df, truth, pop, y, X = load(confounding, demand_sd, seed)
    G, T = sc.n_geos, sc.n_weeks
    Xc = X + [df.control.values.reshape(G, T)]
    level = y.mean(axis=1, keepdims=True)                      # the simulator scales every region by its level
    coef = np.linalg.lstsq(np.column_stack([demean(x).ravel() for x in Xc]), demean(y / level).ravel(), rcond=None)[0]
    out = {"ratio": {}, "corr_within": {}, "effect_sd_share": {}}
    for m, c in enumerate(S.CHANNELS):
        out["ratio"][c] = float((coef[m] * X[m] * level * pop).sum() / df[f"{c}_spend"].values.sum() / truth["roi"][c])
        if demand_sd > 0:
            out["corr_within"][c] = float(np.corrcoef(demean(X[m]).ravel(), demean(truth["_demand"]).ravel())[0, 1])
        base = truth["_baseline"].mean(axis=1, keepdims=True)
        out["effect_sd_share"][c] = float(demean(truth["_incremental"][:, :, m] / base).std())
    out["corr_raw"] = float(np.mean(list(truth["corr_media_demand"].values())))
    # R-squared of a prediction with no media in it: region mean times week mean, on raw regional revenue
    rev = df.revenue.values.reshape(G, T)
    pred = rev.mean(axis=1, keepdims=True) * rev.mean(axis=0, keepdims=True) / rev.mean()
    out["r2_no_media"] = float(1 - ((rev - pred) ** 2).sum() / ((rev - rev.mean()) ** 2).sum())
    pred = np.broadcast_to(rev.mean(axis=1, keepdims=True), rev.shape)
    out["r2_region_mean_only"] = float(1 - ((rev - pred) ** 2).sum() / ((rev - rev.mean()) ** 2).sum())
    return out


def national_regression(seed):
    """Scenario A summed to one national series: regression with the true curves, without and with seasonal terms."""
    sc, df, truth, pop, y, X = load(0.0, 0.0, seed)
    G, T = sc.n_geos, sc.n_weeks
    tot = pop.sum(axis=0)
    yn = (y * pop).sum(axis=0) / tot
    imp = [df[f"{c}_impressions"].values.reshape(G, T).sum(axis=0) / tot for c in S.CHANNELS]
    Xn = [S.hill(S.adstock((v / np.median(v[v > 0]))[None, :], sc.alpha[m], sc.max_lag), sc.ec[m])[0] for m, v in enumerate(imp)]
    t = np.arange(T)
    season = np.column_stack([np.sin(2 * np.pi * t / 52), np.cos(2 * np.pi * t / 52), np.sin(4 * np.pi * t / 52), np.cos(4 * np.pi * t / 52), t])
    out = {"corr_with_season": {c: float(np.corrcoef(Xn[m], np.sin(2 * np.pi * t / 52))[0, 1]) for m, c in enumerate(S.CHANNELS)}}
    for label, extra in [("no_time_terms", np.zeros((T, 0))), ("seasonal_terms", season)]:
        D = np.column_stack([np.ones(T)] + Xn + [extra])
        coef = np.linalg.lstsq(D, yn, rcond=None)[0]
        out[label] = {c: float((coef[1 + m] * Xn[m] * tot).sum() / df[f"{c}_spend"].values.sum() / truth["roi"][c]) for m, c in enumerate(S.CHANNELS)}
    return out


def mean_by_channel(rows, key):
    return {c: float(np.mean([r[key][c] for r in rows])) for c in S.CHANNELS}


def main():
    res = {}
    for name, (conf, dsd, n) in SCENARIOS.items():
        rows = [geo_regression(conf, dsd, s) for s in range(n)]
        r = np.array([[row["ratio"][c] for c in S.CHANNELS] for row in rows])
        res[name] = {"n_datasets": n, "confounding": conf, "demand_sd": dsd, "corr_media_demand_mean": float(np.mean([row["corr_raw"] for row in rows])),
                     "estimate_over_truth_mean": float(r.mean()), "estimate_over_truth_sd_across_datasets": float(r.mean(axis=1).std()),
                     "by_channel": {c: float(r[:, m].mean()) for m, c in enumerate(S.CHANNELS)},
                     "effect_sd_share_of_baseline": mean_by_channel(rows, "effect_sd_share"),
                     "r2_no_media": float(np.mean([row["r2_no_media"] for row in rows])), "r2_region_mean_only": float(np.mean([row["r2_region_mean_only"] for row in rows]))}
        if dsd > 0:
            w = mean_by_channel(rows, "corr_within")
            res[name]["corr_within_region_and_week"] = w
            res[name]["corr_within_region_and_week_mean"] = float(np.mean(list(w.values())))
        print(name, {k: round(v, 2) for k, v in res[name]["by_channel"].items()}, "corr", round(res[name]["corr_media_demand_mean"], 2))
    # is the yardstick itself unbiased on clean data? many more datasets than the 20 that Meridian was fitted on
    many = np.array([[geo_regression(0.0, 0.0, s)["ratio"][c] for c in S.CHANNELS] for s in range(300)])
    res["yardstick_on_300_clean_datasets"] = {"by_channel": {c: float(many[:, m].mean()) for m, c in enumerate(S.CHANNELS)},
                                              "standard_error_of_the_20_dataset_mean": float(many.mean(axis=1).std() / np.sqrt(20))}
    nat = [national_regression(s) for s in range(20)]
    res["national_scenario_A"] = {"n_datasets": 20, "corr_of_media_with_the_season": mean_by_channel(nat, "corr_with_season"),
                                  "estimate_over_truth_no_time_terms": mean_by_channel(nat, "no_time_terms"),
                                  "estimate_over_truth_with_seasonal_terms": mean_by_channel(nat, "seasonal_terms")}
    print({k: ({c: round(x, 2) for c, x in v.items()} if isinstance(v, dict) else v) for k, v in res["national_scenario_A"].items()})
    print(res["yardstick_on_300_clean_datasets"])
    json.dump(res, open(ROOT / "checks" / "ols_benchmark.json", "w"), indent=1)


if __name__ == "__main__":
    main()

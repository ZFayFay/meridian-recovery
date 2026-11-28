"""A plain regression that is told the true carryover and saturation curves, as a yardstick for Meridian (added after the main results).

If this regression shows the same bias as Meridian in a scenario, the bias comes from the data (a missing variable), not from Meridian.
Writes checks/ols_benchmark.json. Usage: python src/ols_benchmark.py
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


def estimate_over_truth(confounding, demand_sd, seed):
    """Two-way fixed effects regression of revenue per person on the true media transforms. Returns estimate / truth per channel."""
    sc = S.Scenario("C_confounded" if demand_sd > 0 else "A_textbook", confounding=confounding, demand_sd=demand_sd)
    df, truth = S.simulate(sc, seed)
    G, T = sc.n_geos, sc.n_weeks
    pop = df.population.values.reshape(G, T)
    y = df.revenue.values.reshape(G, T) / pop
    X = []
    for m, c in enumerate(S.CHANNELS):
        med = df[f"{c}_impressions"].values.reshape(G, T) / pop
        X.append(S.hill(S.adstock(med / np.median(med[med > 0]), sc.alpha[m], sc.max_lag), sc.ec[m]))
    X.append(df.control.values.reshape(G, T))
    level = y.mean(axis=1, keepdims=True)                      # the simulator scales every geo by its level

    def demean(a):
        a = a - a.mean(axis=1, keepdims=True)
        return a - a.mean(axis=0, keepdims=True)

    coef = np.linalg.lstsq(np.column_stack([demean(x).ravel() for x in X]), demean(y / level).ravel(), rcond=None)[0]
    out = {}
    for m, c in enumerate(S.CHANNELS):
        spend = df[f"{c}_spend"].values.sum()
        out[c] = float((coef[m] * X[m] * level * pop).sum() / spend / truth["roi"][c])
    return out, float(np.mean(list(truth["corr_media_demand"].values())))


def main():
    res = {}
    for name, (conf, dsd, n) in SCENARIOS.items():
        rows = [estimate_over_truth(conf, dsd, s) for s in range(n)]
        r = np.array([[row[0][c] for c in S.CHANNELS] for row in rows])
        res[name] = {"n_datasets": n, "confounding": conf, "demand_sd": dsd, "corr_media_demand_mean": float(np.mean([row[1] for row in rows])),
                     "estimate_over_truth_mean": float(r.mean()), "estimate_over_truth_sd_across_datasets": float(r.mean(axis=1).std()),
                     "by_channel": {c: float(r[:, m].mean()) for m, c in enumerate(S.CHANNELS)}}
        print(name, {k: round(v, 2) for k, v in res[name]["by_channel"].items()}, "corr", round(res[name]["corr_media_demand_mean"], 2))
    json.dump(res, open(ROOT / "checks" / "ols_benchmark.json", "w"), indent=1)


if __name__ == "__main__":
    main()

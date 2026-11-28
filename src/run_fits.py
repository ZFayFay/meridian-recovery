"""Run the pre-registered fits. One JSON per (scenario, seed) in checks/raw/<scenario>/. Restartable: finished fits are skipped.

Usage: python src/run_fits.py [group] [minutes]
  group: main (scenarios A to E, default), checks (the pre-registered robustness fits) or posthoc (fits added after the main results)
  minutes: stop starting new fits after this many minutes (default 100)
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fit as F
import simulate as S

ROOT = Path(__file__).resolve().parents[1]
N_SEEDS = 20
SCENARIOS = {
    "A_textbook": dict(sc=S.Scenario("A_textbook")),
    "B_far_from_prior": dict(sc=S.Scenario("B_far_from_prior", true_roi=(6.0, 1.2, 0.15))),
    "C_confounded": dict(sc=S.Scenario("C_confounded", confounding=1.0, demand_sd=0.15)),
    "D_national": dict(sc=S.Scenario("A_textbook"), national=True),
    "E_calibrated": dict(sc=S.Scenario("C_confounded", confounding=1.0, demand_sd=0.15), calibrate="search"),
}
CHECKS = {
    "A_5_geos": dict(sc=S.Scenario("A_textbook", n_geos=5), seeds=10),
    "A_52_weeks": dict(sc=S.Scenario("A_textbook", n_weeks=52), seeds=10),
    "A_noise_30": dict(sc=S.Scenario("A_textbook", noise_sd=0.30), seeds=10),
    "A_long_sampling": dict(sc=S.Scenario("A_textbook"), seeds=5, mcmc=dict(n_adapt=1000, n_burnin=1000, n_keep=1000)),
}
POSTHOC = {                                     # added after seeing the main results, not pre-registered
    "C_mild_confounding": dict(sc=S.Scenario("C_confounded", confounding=0.3, demand_sd=0.15), seeds=10),
    "C_shocks_without_confounding": dict(sc=S.Scenario("C_confounded", confounding=0.0, demand_sd=0.15), seeds=10),
    "C_very_mild_confounding": dict(sc=S.Scenario("C_confounded", confounding=0.1, demand_sd=0.15), seeds=10),
    # after the final review
    "D_national_13_knots": dict(sc=S.Scenario("A_textbook"), national=True, seeds=20, mcmc=dict(knots=13)),
    "D_national_26_knots": dict(sc=S.Scenario("A_textbook"), national=True, seeds=20, mcmc=dict(knots=26)),
    "A_long_sampling_high_rhat": dict(sc=S.Scenario("A_textbook"), seed_list=[8, 9, 10, 13, 16], mcmc=dict(n_adapt=1000, n_burnin=1000, n_keep=1000)),
    "C_shocks_normal_effects": dict(sc=S.Scenario("C_confounded", confounding=0.0, demand_sd=0.15), seeds=10, mcmc=dict(media_effects_dist="normal")),
}
DEFAULT_PRIOR = (0.2, 0.9)                      # Meridian's default LogNormal ROI prior
EXPERIMENT_ERROR = 0.15                         # relative error of the simulated experiment, and sigma of the prior built from it


def run_one(name, cfg, seed):
    out_dir = ROOT / "checks" / "raw" / name
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{seed:03d}.json"
    if path.exists():
        return False
    df, truth = S.simulate(cfg["sc"], seed)
    roi_prior, experiment = None, None
    if cfg.get("calibrate"):
        c = cfg["calibrate"]
        estimate = truth["roi"][c] * float(np.exp(np.random.default_rng(1000 + seed).normal(0, EXPERIMENT_ERROR)))
        roi_prior = {ch: DEFAULT_PRIOR for ch in S.CHANNELS}
        roi_prior[c] = (float(np.log(estimate)), EXPERIMENT_ERROR)
        experiment = {"channel": c, "estimate": estimate}
    res = F.fit(df, seed=seed, national=cfg.get("national", False), roi_prior=roi_prior, **cfg.get("mcmc", {}))
    res.update({"scenario": name, "seed": seed, "truth": truth, "experiment": experiment})
    tmp = str(path) + ".tmp"
    json.dump(res, open(tmp, "w"), indent=1)
    os.replace(tmp, path)
    return True


def main():
    group = sys.argv[1] if len(sys.argv) > 1 else "main"
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 100
    t0 = time.time()
    if group == "main":                         # seed by seed across scenarios, so partial results stay balanced
        jobs = [(n, c, s) for s in range(N_SEEDS) for n, c in SCENARIOS.items()]
    else:
        jobs = [(n, c, s) for n, c in (CHECKS if group == "checks" else POSTHOC).items() for s in c.get("seed_list", range(c.get("seeds", 0)))]
    for name, cfg, seed in jobs:
        if time.time() - t0 > minutes * 60:
            break
        if run_one(name, cfg, seed):
            print(name, seed, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()

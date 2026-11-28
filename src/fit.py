"""Fit Meridian to one simulated dataset and return the ROI estimates. Usage as a module: fit(df, ...)."""
import time

import numpy as np

from simulate import CHANNELS


def fit(df, n_chains=4, n_adapt=500, n_burnin=500, n_keep=500, seed=0, national=False, roi_prior=None, knots=None, media_effects_dist=None):
    """Returns per channel: posterior mean, median, 90% credible interval, plus R-hat and seconds.

    national=True sums all geos into one series first. roi_prior: dict channel -> (mu, sigma) of a LogNormal prior on ROI.
    """
    from meridian import backend, constants
    from meridian.analysis import analyzer
    from meridian.data import load
    from meridian.model import model, prior_distribution, spec

    if national:
        num = ["revenue", "population"] + [f"{c}_{k}" for c in CHANNELS for k in ("impressions", "spend")]
        agg = df.groupby("time", as_index=False)[num].sum()
        w = df.assign(w=df.population).groupby("time").apply(lambda d: np.average(d.control, weights=d.w), include_groups=False)
        agg["control"] = agg.time.map(w)
        agg["geo"] = "national"
        df = agg
    cols = load.CoordToColumns(time="time", geo="geo", kpi="revenue", controls=["control"], population="population",
                               media=[f"{c}_impressions" for c in CHANNELS], media_spend=[f"{c}_spend" for c in CHANNELS])
    data = load.DataFrameDataLoader(df=df, coord_to_columns=cols, kpi_type="revenue",
                                    media_to_channel={f"{c}_impressions": c for c in CHANNELS},
                                    media_spend_to_channel={f"{c}_spend": c for c in CHANNELS}).load()
    kwargs = {}
    if roi_prior is not None:
        mu = np.array([roi_prior[c][0] for c in CHANNELS], dtype=np.float64)
        sd = np.array([roi_prior[c][1] for c in CHANNELS], dtype=np.float64)
        kwargs["prior"] = prior_distribution.PriorDistribution(roi_m=backend.tfd.LogNormal(mu, sd, name=constants.ROI_M))
    if knots is not None:
        kwargs["knots"] = knots
    if media_effects_dist is not None:           # Meridian's default is log-normal, so every region's media effect is positive
        kwargs["media_effects_dist"] = media_effects_dist
    mmm = model.Meridian(input_data=data, model_spec=spec.ModelSpec(**kwargs))
    t0 = time.time()
    mmm.sample_prior(500, seed=seed)
    mmm.sample_posterior(n_chains=n_chains, n_adapt=n_adapt, n_burnin=n_burnin, n_keep=n_keep, seed=seed)
    an = analyzer.Analyzer(mmm)
    roi = np.asarray(an.roi(use_posterior=True)).reshape(-1, len(CHANNELS))       # draws x channels
    prior = np.asarray(an.roi(use_posterior=False)).reshape(-1, len(CHANNELS))
    rhat = an.get_rhat()
    out = {"seconds": time.time() - t0, "rhat_max": float(max(np.nanmax(np.asarray(v)) for v in rhat.values())), "channels": {}}
    try:                                                   # in-sample fit of total revenue (all geos and weeks)
        acc = an.predictive_accuracy().to_dataframe().reset_index()
        pick = acc[(acc.metric == "R_Squared") & (acc.geo_granularity == ("national" if national else "geo"))]
        out["r_squared"] = float(pick.value.iloc[0])
    except Exception as err:                               # diagnostic only; never stop a fit for it
        out["r_squared"] = None
        out["r_squared_error"] = str(err)[:200]
    for m, c in enumerate(CHANNELS):
        d = roi[:, m]
        out["channels"][c] = {"mean": float(d.mean()), "median": float(np.median(d)), "lo90": float(np.percentile(d, 5)), "hi90": float(np.percentile(d, 95)),
                              "sd": float(d.std()), "prior_median": float(np.median(prior[:, m])), "prior_lo90": float(np.percentile(prior[:, m], 5)),
                              "prior_hi90": float(np.percentile(prior[:, m], 95))}
    return out

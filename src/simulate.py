"""Simulate geo-level weekly marketing data with a known return on ad spend (ROI) for each channel.

The data follow the same kind of model Meridian fits: media carries over in time (geometric adstock), saturates (Hill curve),
and adds to a baseline made of a geo level, a national time pattern, one control variable and noise.
The true ROI of a channel equals revenue with the channel minus revenue with that channel set to zero, over its spend (media effects are additive; tests/test_all.py checks it).
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

CHANNELS = ["search", "social", "video"]


@dataclass
class Scenario:
    name: str
    n_geos: int = 20
    n_weeks: int = 104
    true_roi: tuple = (2.0, 1.0, 0.5)             # revenue per dollar, per channel
    alpha: tuple = (0.3, 0.5, 0.7)                 # weekly carryover rate
    ec: tuple = (1.0, 1.5, 2.0)                    # half-saturation point, in units of the channel's median media per person
    spend_share: tuple = (0.05, 0.04, 0.06)        # each channel's spend as a share of baseline revenue
    confounding: float = 0.0                       # how strongly local demand shocks move local media (0 = none)
    demand_sd: float = 0.0                         # size of unobserved local demand shocks, as a share of baseline
    noise_sd: float = 0.10                         # weekly noise, as a share of baseline revenue per person
    max_lag: int = 8
    flighting: tuple = (0.0, 0.3, 0.5)             # share of weeks with the channel switched off


def adstock(x, alpha, max_lag):
    """Geometric carryover over max_lag weeks, weights normalised to sum to 1. x: (geos, weeks)."""
    w = alpha ** np.arange(max_lag + 1)
    w = w / w.sum()
    pad = np.concatenate([np.zeros((x.shape[0], max_lag)), x], axis=1)
    return sum(w[l] * pad[:, max_lag - l: pad.shape[1] - l] for l in range(max_lag + 1))


def hill(x, ec, slope=1.0):
    return x**slope / (x**slope + ec**slope)


def simulate(sc, seed, arrays=False):
    """Returns (long DataFrame for Meridian, dict of truth)."""
    rng = np.random.default_rng(seed)
    G, T, M = sc.n_geos, sc.n_weeks, len(CHANNELS)
    pop = np.round(np.exp(rng.normal(13.0, 0.8, G)))                       # people per geo
    base_level = np.exp(rng.normal(0.0, 0.2, G))                           # revenue per person per week, geo level
    t = np.arange(T)
    season = 1 + 0.15 * np.sin(2 * np.pi * t / 52) + 0.05 * np.cos(4 * np.pi * t / 52) + 0.001 * t
    control = rng.normal(0, 1, (G, T)) * 0.5 + rng.normal(0, 1, T) * 0.5   # e.g. a price index
    demand = np.zeros((G, T))
    if sc.demand_sd > 0:                                                   # unobserved local demand, persistent over weeks
        e = rng.normal(0, 1, (G, T))
        for k in range(1, T):
            e[:, k] = 0.8 * e[:, k - 1] + np.sqrt(1 - 0.8**2) * e[:, k]
        demand = sc.demand_sd * e
    baseline = base_level[:, None] * (season[None, :] + 0.05 * control + demand)

    media = np.zeros((G, T, M))                                            # impressions per person
    for m in range(M):
        national = np.exp(rng.normal(0, 0.35, T)) * (1 + 0.3 * np.sin(2 * np.pi * (t + 13 * m) / 52))
        on = rng.random(T) >= sc.flighting[m]
        geo_mult = np.exp(rng.normal(0, 0.3, G))
        local = np.exp(rng.normal(0, 0.35, (G, T)) + sc.confounding * demand / max(sc.demand_sd, 1e-9) * 0.35)
        media[:, :, m] = national[None, :] * on[None, :] * geo_mult[:, None] * local
    spend = np.zeros((G, T, M))
    effect_unit = np.zeros((G, T, M))
    for m in range(M):
        scale = np.median(media[:, :, m][media[:, :, m] > 0])
        effect_unit[:, :, m] = hill(adstock(media[:, :, m] / scale, sc.alpha[m], sc.max_lag), sc.ec[m])
        # cost per impression chosen so that the channel's spend is the wanted share of baseline revenue
        cpm = sc.spend_share[m] * (baseline * pop[:, None]).sum() / (media[:, :, m] * pop[:, None]).sum()
        spend[:, :, m] = media[:, :, m] * pop[:, None] * cpm
    # coefficient per channel chosen so that the channel's true ROI is exactly the target
    beta = np.array([sc.true_roi[m] * spend[:, :, m].sum() / (effect_unit[:, :, m] * pop[:, None]).sum() for m in range(M)])
    incremental = effect_unit * beta[None, None, :]                        # revenue per person due to each channel
    noise = rng.normal(0, sc.noise_sd, (G, T)) * base_level[:, None]
    # Meridian rejects negative revenue. With 30% noise a few cells fall below zero; they are set to zero (no effect in the other scenarios).
    revenue_pc = np.maximum(baseline + incremental.sum(axis=2) + noise, 0.0)
    revenue = revenue_pc * pop[:, None]

    weeks = pd.date_range("2023-01-02", periods=T, freq="W-MON").strftime("%Y-%m-%d")
    rows = {"geo": np.repeat([f"geo_{g:02d}" for g in range(G)], T), "time": np.tile(weeks, G), "revenue": revenue.ravel(),
            "population": np.repeat(pop, T), "control": control.ravel()}
    for m, c in enumerate(CHANNELS):
        rows[f"{c}_impressions"] = (media[:, :, m] * pop[:, None]).ravel()
        rows[f"{c}_spend"] = spend[:, :, m].ravel()
    truth = {"roi": {c: float((incremental[:, :, m] * pop[:, None]).sum() / spend[:, :, m].sum()) for m, c in enumerate(CHANNELS)},
             "spend": {c: float(spend[:, :, m].sum()) for m, c in enumerate(CHANNELS)},
             "media_share_of_revenue": float((incremental.sum(axis=2) * pop[:, None]).sum() / revenue.sum()),
             "corr_media_demand": {c: float(np.corrcoef(np.log(media[:, :, m][media[:, :, m] > 0]), demand[media[:, :, m] > 0])[0, 1]) if sc.demand_sd > 0 else 0.0
                                   for m, c in enumerate(CHANNELS)}}
    if arrays:                                   # extra arrays for the yardstick script; the random draws are the same either way
        truth = dict(truth, _demand=demand, _incremental=incremental, _baseline=baseline)
    return pd.DataFrame(rows), truth

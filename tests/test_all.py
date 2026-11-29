"""Checks that the simulator plants the ROI it claims, that the statistics are right, and that the published numbers match the raw fits.

Run: python -m pytest -q tests
"""
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build_results as br  # noqa: E402
import simulate as S  # noqa: E402

EXPECTED = {"A_textbook": 20, "B_far_from_prior": 20, "C_confounded": 20, "D_national": 20, "E_calibrated": 20, "A_5_geos": 10, "A_52_weeks": 10,
            "A_noise_30": 10, "A_long_sampling": 5, "C_mild_confounding": 10, "C_shocks_without_confounding": 10, "C_very_mild_confounding": 10,
            "D_national_13_knots": 20, "D_national_26_knots": 20, "A_long_sampling_high_rhat": 5, "C_shocks_normal_effects": 10}


@pytest.mark.parametrize("kw,target", [({}, (2.0, 1.0, 0.5)), ({"true_roi": (6.0, 1.2, 0.15)}, (6.0, 1.2, 0.15)), ({"confounding": 1.0, "demand_sd": 0.15}, (2.0, 1.0, 0.5))])
def test_simulator_plants_the_target_roi(kw, target):
    df, truth = S.simulate(S.Scenario("x", **kw), seed=3)
    for c, t in zip(S.CHANNELS, target):
        assert truth["roi"][c] == pytest.approx(t, rel=1e-9)
    assert (df.revenue >= 0).all() and len(df) == 20 * 104


def test_true_roi_is_revenue_lost_when_the_channel_is_removed():
    """Rebuild revenue without search by simulating with its ROI set to zero: the revenue difference over spend must equal the planted ROI."""
    full, truth = S.simulate(S.Scenario("x"), seed=1)
    none, _ = S.simulate(S.Scenario("x", true_roi=(0.0, 1.0, 0.5)), seed=1)
    lost = full.revenue.sum() - none.revenue.sum()
    assert lost / full.search_spend.sum() == pytest.approx(truth["roi"]["search"], rel=1e-6)


def test_confounding_links_media_to_demand_only_when_asked():
    _, clean = S.simulate(S.Scenario("x", confounding=0.0, demand_sd=0.15), seed=0)
    _, conf = S.simulate(S.Scenario("x", confounding=1.0, demand_sd=0.15), seed=0)
    assert abs(np.mean(list(clean["corr_media_demand"].values()))) < 0.1 < 0.3 < np.mean(list(conf["corr_media_demand"].values()))


def test_adstock_weights_sum_to_one_and_hill_is_half_at_ec():
    x = np.ones((1, 30))
    assert S.adstock(x, 0.5, 8)[0, -1] == pytest.approx(1.0)
    assert S.hill(np.array([2.0]), 2.0)[0] == pytest.approx(0.5)


def test_bootstrap_is_seeded():
    v = np.arange(10.0)
    assert br.boot(lambda i: v[i].mean(), 10) == br.boot(lambda i: v[i].mean(), 10)


def test_every_fit_is_present():
    for name, n in EXPECTED.items():
        files = glob.glob(str(ROOT / "checks" / "raw" / name / "*.json"))
        assert len(files) == n, f"{name}: {len(files)} fits, expected {n}"


def test_coverage_recomputes_from_raw_fits():
    res = json.load(open(ROOT / "results.json"))
    for name in ["A_textbook", "C_confounded"]:
        fits = [json.load(open(f)) for f in sorted(glob.glob(str(ROOT / "checks" / "raw" / name / "*.json")))]
        hits = [f["channels"][c]["lo90"] <= f["truth"]["roi"][c] <= f["channels"][c]["hi90"] for f in fits for c in S.CHANNELS]
        assert res["scenarios"][name]["coverage"]["value"] == pytest.approx(np.mean(hits))
        assert res["scenarios"][name]["covered_count"] == sum(hits)


def test_verdicts_follow_the_pre_registered_rules():
    res = json.load(open(ROOT / "results.json"))
    sc, h = res["scenarios"], res["hypotheses"]
    inside = lambda e, x: e["boot95"][0] <= x <= e["boot95"][1]
    assert h["H1"]["pass"] == inside(sc["A_textbook"]["coverage"], 0.9)
    assert h["H2"]["pass"] == inside(sc["A_textbook"]["mean_rel_err"], 0.0)
    assert h["H3"]["pass"] == inside(sc["B_far_from_prior"]["coverage"], 0.9)
    assert h["H4"]["pass"] == inside(sc["C_confounded"]["coverage"], 0.9)


def test_results_readme_and_post_regenerate_unchanged():
    import build_post
    import build_readme
    for name, mod in [("results.json", br), ("README.md", build_readme), ("medium_post.md", build_post)]:
        before = (ROOT / name).read_text()
        mod.main()
        assert (ROOT / name).read_text() == before, name


def test_post_length_and_style():
    body = (ROOT / "medium_post.md").read_text().split("*Code, raw fits")[0]
    assert 1200 <= len(body.split()) <= 1500, len(body.split())
    for banned in ["—", "delve", "crucial", "landscape", "game-changer", "Here's why", "?"]:
        assert banned not in body, banned


def test_notebook_only_reads_and_has_outputs():
    nb = json.load(open(ROOT / "analysis.ipynb"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    src = "\n".join("".join(c["source"]) for c in code)
    assert ".write" not in src and "json.dump" not in src and "savefig" not in src
    assert all(c.get("outputs") for c in code if "display(" in "".join(c["source"]) or "print(" in "".join(c["source"]))


def test_no_absolute_paths_or_leftovers():
    for f in list((ROOT / "src").glob("*.py")) + [ROOT / "README.md", ROOT / "medium_post.md"]:
        text = f.read_text()
        assert "/home/" not in text and "TODO" not in text and "/tmp/" not in text, f.name


def test_high_noise_touches_at_most_one_cell_per_dataset():
    for seed in range(10):
        df, _ = S.simulate(S.Scenario("x", noise_sd=0.30), seed)
        assert (df.revenue == 0).sum() <= 1

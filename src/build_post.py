"""Write medium_post.md. The prose is fixed here; every number is read from results.json and checks/ols_benchmark.json.

Usage: python src/build_post.py
"""
import json
from pathlib import Path

from build_readme import X, pc

ROOT = Path(__file__).resolve().parents[1]
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def main():
    res = json.load(open(ROOT / "results.json"))
    ols = json.load(open(ROOT / "checks" / "ols_benchmark.json"))
    sc, h, cmp_ = res["scenarios"], res["hypotheses"], res["comparisons"]
    A, B, C, D, Ecal = (sc[k] for k in ["A_textbook", "B_far_from_prior", "C_confounded", "D_national", "E_calibrated"])
    NL, VM = sc["C_shocks_without_confounding"], sc["C_very_mild_confounding"]
    ratio = lambda s, c: s["by_channel"][c]["mean_of_estimates"] / s["by_channel"][c]["true_roi"]
    passed = sum(v["pass"] for v in h.values())
    gd = cmp_["geo_A_vs_national_D"]
    n = A["n_datasets"]
    # sentences below state these facts in words; stop if the results no longer support them
    assert [h[k]["pass"] for k in ["H1", "H2", "H3", "H4", "H5", "H6"]] == [True, True, True, False, True, False]
    assert C["covered_count"] == 0 and Ecal["by_channel"]["search"]["covered_count"] == 0
    assert all(ratio(Ecal, c) > ratio(C, c) for c in ["social", "video"]) and ratio(Ecal, "search") < ratio(C, "search")
    assert abs(ols["C_confounded"]["estimate_over_truth_mean"] - C["estimate_over_truth_mean"]) < 0.5
    assert ols["C_shocks_without_confounding"]["estimate_over_truth_mean"] < 1.3 < NL["estimate_over_truth_mean"]
    assert sc["A_5_geos"]["coverage"]["value"] >= 0.9 and sc["A_52_weeks"]["coverage"]["value"] >= 0.9
    bv, bs = B["by_channel"]["video"], B["by_channel"]["search"]

    text = f"""# I hid a known ROI in simulated data and asked Google's Meridian to find it. {WORDS[passed].capitalize()} of six checks passed.

## On clean data its 90% intervals held the truth {pc(A['coverage']['value'])} of the time. When hidden local demand moved both sales and media, it overstated ROI {X(C['estimate_over_truth_mean'])} with an R-squared of {C['r_squared_mean']:.2f}, and a plain regression did no better.

![cover](figures/cover.png)

A marketing mix model tells a company how much revenue each dollar of advertising brought in. Nobody can check the answer, because with real data nobody knows the true return. So I built data where I do know it. I simulated two years of weekly sales for 20 regions, set the return of each channel myself, and asked Meridian, Google's open-source marketing mix model, to recover it. I wrote six pass or fail rules before the first full run, and {WORDS[passed]} passed. On well-behaved data Meridian's uncertainty was honest. When a demand swing the model could not see moved both sales and media, every estimate was several times too high, and the usual quality check gave no warning. That second result says more about the data than about Meridian, and Google's own documentation says as much.

## What Meridian is

A marketing mix model, or MMM, is a regression of sales on media, with two adjustments. Advertising keeps working for a few weeks after it runs, which is called carryover, and the tenth impression does less than the first, which is called saturation. Meridian fits both, for every channel, and reports a return on ad spend (ROI), the revenue caused per dollar spent.

The idea that sets it apart is that it is Bayesian. Before seeing the data it holds a prior, a range of plausible ROIs for each channel. After seeing the data it reports a posterior, an updated range. Its 90% credible interval is supposed to contain the true ROI nine times in ten. Google also recommends data by region over national data, and suggests setting the prior from an experiment when you have one, a step usually called calibration.

I have built marketing mix models at work, and whether that interval deserves its name is the question I wanted to test.

## The setup

Everything here is simulated, and no real advertiser data is involved. Each dataset has 20 regions, 104 weeks and three channels: search with a true ROI of {A['by_channel']['search']['true_roi']:.0f}, social at {A['by_channel']['social']['true_roi']:.0f}, and video at {A['by_channel']['video']['true_roi']:.1f}. The simulator uses the same family of curves Meridian assumes, which is the friendliest test I could give it.

I ran five scenarios with {n} datasets each. The first is clean. The second moves the true ROIs far from Meridian's default prior. The third adds a local demand swing the model never sees, worth 15% of baseline sales, that also pushes local media up, as when a retailer spends more where business is already good. The fourth sums the clean data into one national series. The fifth gives the third scenario an experiment-based prior on search. I used Meridian's defaults throughout, with less sampling than Google's examples because of my compute.

## What happened on clean data

Meridian's 90% intervals contained the true ROI in {pc(A['coverage']['value'])} of cases, and the estimates showed no clear bias: on average they were {pc(abs(A['mean_rel_err']['value']))} {'below' if A['mean_rel_err']['value'] < 0 else 'above'} the truth, well inside the noise. A single estimate was typically off by {pc(A['median_abs_rel_err']['value'])}, which is worth remembering the next time a model reports an ROI to two decimals. With a quarter of the regions or half the weeks the intervals got wider and stayed honest.

![coverage](figures/01_coverage.png)

Regions mattered as much as Google says. Summed to one national series, the same data gave a typical error of {pc(gd['median_abs_rel_err_second'])} against {pc(gd['median_abs_rel_err_first'])}, and the national model put search, the channel that never switches off, at {X(ratio(D, 'search'))} its true return.

When the truth sat far from the prior, coverage fell to {pc(B['coverage']['value'])}, which passed my rule at its very edge. The weak channel, with a true ROI of {bv['true_roi']:.2f}, came out at {bv['median_of_estimates']:.2f}, and the strong one, at {bs['true_roi']:.0f}, came out at {bs['median_of_estimates']:.1f}. Both were pulled toward the default prior, which centers near 1.2.

## When demand moves both sales and media

In the third scenario Meridian overstated ROI {X(C['estimate_over_truth_mean'])} on average. None of its {C['channel_fits']} intervals contained the truth. Its R-squared, the share of the movement in sales the model reproduces, was {C['r_squared_mean']:.2f}, against {A['r_squared_mean']:.2f} on clean data. A team looking at fit quality would have seen two equally good models.

![recovery](figures/02_recovery.png)

I had chosen the strength of that hidden swing in advance, and the result looked too bad to take at face value. So I added checks that were not in my plan. I ran a plain regression that I handed the true carryover and saturation curves, something no analyst ever has. It overstated ROI {X(ols['C_confounded']['estimate_over_truth_mean'])}. The error comes from the data, since the answer is not in it, and Meridian did what any model would.

Then I weakened the link between media and hidden demand. At a correlation of {VM['corr_media_demand_mean']:.2f}, where 0 means no link and 1 means they move together exactly, Meridian still overstated ROI {X(VM['estimate_over_truth_mean'])}, and so did the regression. A correlation that small would be invisible in a chart. It is enough because a channel's effect is a few percent of sales while the hidden swing is 15%, so a sliver of that swing leaking into media outweighs the signal. The 15% is my assumption, and a calmer market would be hurt less.

![dose](figures/05_confounding_dose.png)

One result does belong to Meridian. With demand swings that had no link to media at all, the regression stayed close to the truth and Meridian overstated ROI {X(NL['estimate_over_truth_mean'])}. Meridian only allows media effects to be positive, which is my first suspect, but I have not confirmed it.

## Calibrating with an experiment

In the fifth scenario I gave search a prior centered within 15% of its true ROI, as a clean experiment might. Search improved from {X(ratio(C, 'search'))} to {X(ratio(Ecal, 'search'))} of the truth, and still no interval contained it. The data overruled the experiment. The sales search could no longer claim moved to the other channels: social went from {X(ratio(C, 'social'))} to {X(ratio(Ecal, 'social'))} and video from {X(ratio(C, 'video'))} to {X(ratio(Ecal, 'video'))}. Meridian ranked the three channels correctly in {pc(Ecal['ranking']['full_order_correct'])} of calibrated datasets, down from {pc(C['ranking']['full_order_correct'])}.

![calibration](figures/03_calibration.png)

## What this can't show

A simulation can show that a method fails under a stated condition, and it cannot show that the method works on real data. My hidden demand is one design at one size. I used defaults, and an analyst who measures the missing driver and adds it as a control removes the problem. {A['fits_with_rhat_above_1.2']} of the {n} clean fits missed Meridian's own convergence threshold, and dropping them left coverage at {pc(A['coverage_rhat_ok_only'])}.

## What I take from it

Meridian's uncertainty is honest about what it can see. I would trust its intervals on a channel that varies across regions for reasons unrelated to demand, and I would stop reading R-squared as evidence of anything causal. Google's documentation says the causal reading holds only if every confounder is measured and included, and that no test can check this from the data. My numbers put a price on ignoring that sentence. My opinion is that a single experiment on one channel is too little to calibrate a model like this, and I would rotate experiments across channels before trusting the rest.

You can run this check on your own model. Take your real media data, build sales from it with ROIs you choose, add a local demand swing that leans on media, and fit your model. If it returns your ROIs, good. If it returns four times your ROIs with a fine fit, you have learned what your dashboard can hide.

*Code, raw fits and the pre-registered rules: [github.com/ZFayFay/meridian-recovery](https://github.com/ZFayFay/meridian-recovery). Meridian is by Google ([repository](https://github.com/google/meridian), [required assumptions](https://developers.google.com/meridian/docs/causal-inference/required-assumptions)). Its model builds on Jin et al., "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects" (2017), Sun et al., "Geo-level Bayesian Hierarchical Media Mix Modeling" (2017), and Zhang et al., "Media Mix Model Calibration With Bayesian Priors" (2024).*
"""
    open(ROOT / "medium_post.md", "w").write(text)
    print("post written,", len(text.split("*Code, raw fits")[0].split()), "words before the credits")


if __name__ == "__main__":
    main()

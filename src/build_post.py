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
    NL, VM, NN, K13 = sc["C_shocks_without_confounding"], sc["C_very_mild_confounding"], sc["C_shocks_normal_effects"], sc["D_national_13_knots"]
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
    assert B["coverage"]["boot95"][1] == 0.9                                   # "one of them only just", "at its very edge"
    assert abs(K13["median_abs_rel_err"]["value"] - A["median_abs_rel_err"]["value"]) < 0.1    # "as good as the regional fit"
    assert NN["estimate_over_truth_mean"] < 0.5 * (NL["estimate_over_truth_mean"] + 1)        # "fell to"
    assert A["fits_with_rhat_above_1.2"] in WORDS
    bv, bs = B["by_channel"]["video"], B["by_channel"]["search"]

    text = f"""# I hid a known return on ad spend in simulated data and asked Google's Meridian to find it

## On clean data its 90% intervals held the truth {pc(A['coverage']['value'])} of the time. When hidden local demand moved both sales and media, it overstated the return {X(C['estimate_over_truth_mean'])}, and a plain regression did no better.

![cover](figures/cover.png)

A marketing mix model tells a company how much revenue each dollar of advertising brought in. Nobody can check the answer, because with real data nobody knows the true return. So I built data where I do know it. I simulated two years of weekly sales for 20 regions, set the return of each channel myself, and asked Meridian, Google's open-source marketing mix model, to recover it. I wrote six pass or fail rules before the first full run, and {WORDS[passed]} passed, one of them only just. On well-behaved data Meridian's intervals held the truth about as often as they should. When a demand swing the model could not see moved both sales and media, every estimate was several times too high, and the usual quality check gave no warning. That second result comes from the data, since a plain regression fails the same way, and Google's own documentation warns about it.

## What Meridian is

A marketing mix model, or MMM, is a regression, a formula that explains weekly sales from media and other inputs, with two adjustments. Advertising keeps working for a few weeks after it runs, which is called carryover, and the tenth impression does less than the first, which is called saturation. Meridian fits both, for every channel, and reports a return on ad spend (ROI), the revenue caused per dollar spent.

Meridian is Bayesian. Before seeing the data it holds a prior, a range of plausible ROIs for each channel. After seeing the data it reports a posterior, an updated range. Its 90% credible interval is the range the model gives 90% belief. If the model and its prior fit the situation, that range should hold the true ROI about nine times in ten, and that is what I counted. Google also recommends data by region over national data, and suggests setting the prior from an experiment when you have one, a step usually called calibration.

I have built marketing mix models at work, and whether that interval deserves its name is the question I wanted to test.

## The setup

Everything here is simulated, and no real advertiser data is involved. Each dataset has 20 regions and 104 weeks. Search has a true ROI of {A['by_channel']['search']['true_roi']:.0f}, social {A['by_channel']['social']['true_roi']:.0f} and video {A['by_channel']['video']['true_roi']:.1f}. The simulator uses the same family of curves Meridian assumes, which is the friendliest test I could give it.

I ran five scenarios with {n} datasets each. The first is clean. The second moves the true ROIs far from Meridian's default prior. The third adds a local demand swing the model never sees, worth 15% of the sales a region would make with no advertising, that also pushes local media up, as when a retailer spends more where business is already good. The fourth sums the clean data into one national series. The fifth gives the third scenario an experiment-based prior on search. I used Meridian's defaults, with fewer sampling steps than Google's examples because of my compute.

## What happened on clean data

Meridian's 90% intervals contained the true ROI in {pc(A['coverage']['value'])} of cases, and the estimates showed no clear bias: on average they were {pc(abs(A['mean_rel_err']['value']))} {'below' if A['mean_rel_err']['value'] < 0 else 'above'} the truth, well inside the noise. A single estimate was typically off by {pc(A['median_abs_rel_err']['value'])}. With a quarter of the regions or half the weeks the intervals got wider and still held the truth at the stated rate.

![coverage](figures/01_coverage.png)

Summed to one national series and fitted with Meridian's national default, the same data gave a typical error of {pc(gd['median_abs_rel_err_second'])} against {pc(gd['median_abs_rel_err_first'])}, and search came out at {X(ratio(D, 'search'))} its true return. My rule that regions beat national data passed. A second look at my draft showed why: the national default has no seasonal term, and my search spend follows the season. I then ran a fit that was not in my plan and let the national baseline move over time. Its typical error fell to {pc(K13['median_abs_rel_err']['value'])}, as good as the regional fit. The rule passed and my reading of it was wrong.

![national](figures/04_geo_vs_national.png)

When the truth sat far from the prior, the share of intervals holding the truth fell to {pc(B['coverage']['value'])}, which passed my rule at its very edge. The weak channel, with a true ROI of {bv['true_roi']:.2f}, came out at {bv['median_of_estimates']:.2f}, and the strong one, at {bs['true_roi']:.0f}, came out at {bs['median_of_estimates']:.1f}. Both were pulled toward the default prior, which centers near 1.2.

## When demand moves both sales and media

In the third scenario Meridian overstated ROI {X(C['estimate_over_truth_mean'])} on average. None of its {C['channel_fits']} intervals contained the truth. Its R-squared, the share of the movement in sales the model reproduces, was {C['r_squared_mean']:.2f}, against {A['r_squared_mean']:.2f} on clean data. A team looking at fit quality would have seen two equally good models. That number is mostly region size, though: a prediction with no media in it scores {ols['A_textbook']['r2_no_media']:.2f} on the clean data.

![recovery](figures/02_recovery.png)

I had chosen the strength of that hidden swing in advance, and the result looked too bad to take at face value. So I added checks that were not in my plan. I ran a plain regression that I handed the true carryover and saturation curves, something no analyst ever has. It overstated ROI {X(ols['C_confounded']['estimate_over_truth_mean'])}. The error comes from the data, and Meridian did what a regression with the right curves did.

Then I weakened the link between media and hidden demand. At a raw correlation of {VM['corr_media_demand_mean']:.2f} (about {ols['C_very_mild_confounding']['corr_within_region_and_week_mean']:.2f} once region and week effects are removed), where 0 means no link and 1 means they move together exactly, Meridian still overstated ROI {X(VM['estimate_over_truth_mean'])}, and so did the regression. I would not expect to spot a link that weak by eye. It is enough because a channel's effect moves sales by {pc(max(ols['C_very_mild_confounding']['effect_sd_share_of_baseline'].values()), 1)} or less within a region and week while the hidden swing is 15%, so a sliver of that swing leaking into media outweighs the signal. The 15% is my assumption, and a calmer market would be hurt less.

![dose](figures/05_confounding_dose.png)

One result does belong to Meridian's defaults. With demand swings that had no link to media at all, the regression stayed close to the truth and Meridian overstated ROI {X(NL['estimate_over_truth_mean'])}. By default Meridian gives each region its own media effect and only lets it be positive, so a region's lucky weeks can be credited to media and its unlucky weeks cannot be charged to it. When I let regional effects take either sign, on the same {NN['n_datasets']} datasets, the average overstatement fell to {X(NN['estimate_over_truth_mean'])}, with search now at {X(ratio(NN, 'search'))}. That points to the positive-only setting as the main cause.

## Calibrating with an experiment

In the fifth scenario I gave search a prior centered on a simulated experiment that measured its ROI with a typical error of 15%. Search improved from {X(ratio(C, 'search'))} to {X(ratio(Ecal, 'search'))} of the truth, and still no interval contained it. The data, with the hidden swing still in it, outweighed the prior: 2,080 observations against one prior with a 15% spread. The sales search could no longer claim moved to the other channels: social went from {X(ratio(C, 'social'))} to {X(ratio(Ecal, 'social'))} and video from {X(ratio(C, 'video'))} to {X(ratio(Ecal, 'video'))}. Meridian ranked the three channels correctly in {pc(Ecal['ranking']['full_order_correct'])} of calibrated datasets, down from {pc(C['ranking']['full_order_correct'])}.

![calibration](figures/03_calibration.png)

## What this can't show

A simulation only shows that a method fails under a stated condition. My hidden demand is one design at one size. I used defaults, and an analyst who measures the missing driver and adds it as a control removes the problem. {WORDS[A['fits_with_rhat_above_1.2']].capitalize()} of the {n} clean fits missed Meridian's check that the sampler has settled, called convergence, and dropping them left the share of intervals holding the truth at {pc(A['coverage_rhat_ok_only'])}.

## What I take from it

Meridian's intervals held up when nothing was hidden from it, and its R-squared said nothing about whether the ROI was right. Google's documentation says the causal reading holds if every confounder, meaning anything that moves both media and sales, is measured and included, and that no test can check this from the data. In my simulation, ignoring that cost a {X(C['estimate_over_truth_mean'])} error. My opinion is that an experiment-based prior on one channel will not rescue a confounded model. The channel I calibrated still came out at {X(ratio(Ecal, 'search'))} its true return. I would use experiments to check the model's answers channel by channel before trusting any of them.

You can run this check on your own model. Take your real media data, build sales from it with ROIs you choose, add a local demand swing that leans on media, and fit your model. Then compare what comes back with what you planted.

*Code, raw fits and the pre-registered rules (committed before the first full fit, pushed after 22 of the 100 main fits): [github.com/ZFayFay/meridian-recovery](https://github.com/ZFayFay/meridian-recovery). Meridian is by Google ([repository](https://github.com/google/meridian), [required assumptions](https://developers.google.com/meridian/docs/causal-inference/required-assumptions)). Its model builds on Jin et al., "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects" (2017), Sun et al., "Geo-level Bayesian Hierarchical Media Mix Modeling" (2017), and Zhang et al., "Media Mix Model Calibration With Bayesian Priors" (2024).*
"""
    open(ROOT / "medium_post.md", "w").write(text)
    print("post written,", len(text.split("*Code, raw fits")[0].split()), "words before the credits")


if __name__ == "__main__":
    main()

"""Write README.md: results from results.json and checks/ols_benchmark.json on top, the pre-registration (prereg.md, unchanged) below.

Usage: python src/build_readme.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CH = ["search", "social", "video"]


def pc(x, d=0):
    return f"{100 * x:.{d}f}%"


def E(e, d=0):
    """An estimate with its 95% bootstrap interval, as '92% [85%, 97%]'."""
    return f"{pc(e['value'], d)} [{pc(e['boot95'][0], d)}, {pc(e['boot95'][1], d)}]"


def X(v):
    return f"{v:.1f}x"


def X2(v):
    return f"{v:.2f}x"


def main():
    res = json.load(open(ROOT / "results.json"))
    ols = json.load(open(ROOT / "checks" / "ols_benchmark.json"))
    sc, h, cmp_, base = res["scenarios"], res["hypotheses"], res["comparisons"], res["same_seed_baselines"]
    A, B, C, D, Ecal = (sc[k] for k in ["A_textbook", "B_far_from_prior", "C_confounded", "D_national", "E_calibrated"])
    V = lambda k: "PASS" if h[k]["pass"] else "FAIL"
    ratio = lambda s, c: s["by_channel"][c]["mean_of_estimates"] / s["by_channel"][c]["true_roi"]
    ratios = lambda s: ", ".join(f"{c} {X(ratio(s, c))}" for c in CH)
    gd, es, eo = cmp_["geo_A_vs_national_D"], cmp_["calibrated_E_vs_C_search"], cmp_["calibrated_E_vs_C_other_channels"]
    xp, rh, y300 = res["experiment_in_E"], res["main_fits_with_rhat_above_1.2"], ols["yardstick_on_300_clean_datasets"]
    assert B["coverage"]["boot95"][1] == 0.9 and h["H3"]["pass"], "the H3 note says the rule passes on the boundary"

    def chan_table(s):
        rows = []
        for c in CH:
            b = s["by_channel"][c]
            rows.append(f"| {c} | {b['true_roi']:.2f} | {b['median_of_estimates']:.2f} | [{b['median_interval'][0]:.2f}, {b['median_interval'][1]:.2f}] | "
                        f"{b['covered_count']}/{s['n_datasets']} | {pc(b['mean_rel_err']['value'])} | {b['posterior_width_over_prior_width']:.2f} |")
        return "| Channel | True ROI | Median estimate | Typical 90% interval | Intervals containing the truth | Mean relative error | Posterior width / prior width |\n|---|---|---|---|---|---|---|\n" + "\n".join(rows)

    dose_names = ["A_textbook", "C_shocks_without_confounding", "C_very_mild_confounding", "C_mild_confounding", "C_confounded"]
    dose_label = {"A_textbook": "A. No hidden demand", "C_shocks_without_confounding": "Hidden demand, no link to media (post-hoc)",
                  "C_very_mild_confounding": "Very weak link (post-hoc)", "C_mild_confounding": "Weak link (post-hoc)", "C_confounded": "C. Strong link (pre-registered)"}
    dose_rows = "\n".join(
        f"| {dose_label[n]} | {sc[n]['corr_media_demand_mean']:.2f} | {sc[n]['n_datasets']} | {X(sc[n]['estimate_over_truth_mean'])} ({ratios(sc[n])}) | "
        f"{X(ols[n]['estimate_over_truth_mean'])} ({', '.join(f'{c} {X(ols[n]['by_channel'][c])}' for c in CH)}) | {pc(sc[n]['coverage']['value'])} | {sc[n]['r_squared_mean']:.2f} |"
        for n in dose_names if n in sc)

    def check_row(name, label):
        if name not in sc:
            return f"| {label} | not run | | | | |"
        s, b = sc[name], base[name]
        return (f"| {label} | {s['n_datasets']} | {E(s['coverage'])} (A on the same datasets: {pc(b['baseline_coverage'])}) | {E(s['mean_rel_err'])} | "
                f"{pc(s['median_abs_rel_err']['value'])} (A: {pc(b['baseline_median_abs_rel_err'])}) | {s['fits_with_rhat_above_1.2']} |")

    conv = "\n".join(f"| {k[0]} | {s['fits_with_rhat_above_1.2']}/{s['n_datasets']} | {s['rhat_max']:.2f} | {pc(s['coverage']['value'])} | "
                     f"{pc(s['coverage_rhat_ok_only']) if 'coverage_rhat_ok_only' in s else 'same'} |" for k, s in [(k, sc[k]) for k in ["A_textbook", "B_far_from_prior", "C_confounded", "D_national", "E_calibrated"]])
    long_, hi = sc["A_long_sampling"], sc["A_long_sampling_high_rhat"]
    bad = res["A_seeds_with_rhat_above_1.2"]
    long_txt = (f"Refitting {long_['n_datasets']} datasets of A with twice the sampling moved the ROI estimates by {pc(base['A_long_sampling']['mean_abs_change_in_estimate'])} on average; "
                f"coverage was {pc(long_['coverage']['value'])} against {pc(base['A_long_sampling']['baseline_coverage'])} for the same datasets with the standard sampling. "
                f"None of those {long_['n_datasets']} was above 1.2 at either length, so after a second-pass review I also refitted the {len(bad)} fits of A that were (seeds {', '.join(str(x) for x in bad)}; post-hoc). "
                f"With twice the sampling {hi['n_datasets'] - hi['fits_with_rhat_above_1.2']} of the {hi['n_datasets']} came below 1.2 (largest R-hat {hi['rhat_max']:.2f}), their estimates moved by {pc(base['A_long_sampling_high_rhat']['mean_abs_change_in_estimate'])} on average, "
                f"and their coverage was {pc(hi['coverage']['value'])} against {pc(base['A_long_sampling_high_rhat']['baseline_coverage'])} with the standard sampling.")
    NL, NN, nat = sc["C_shocks_without_confounding"], sc["C_shocks_normal_effects"], ols["national_scenario_A"]
    K13 = {"knots": 13, "s": sc["D_national_13_knots"]}
    knot_rows = "\n".join(f"  | {label} | {k['n_datasets']} | {ratios(k)} | {E(k['coverage'])} | {pc(k['median_abs_rel_err']['value'])} | {k['r_squared_mean']:.2f} |"
                          for label, k in [("Default (1 knot, pre-registered scenario D)", D), ("13 knots", sc["D_national_13_knots"]), ("26 knots", sc["D_national_26_knots"])])
    assert NN["coverage"]["value"] > NL["coverage"]["value"] + 0.2, "the README says most of the bias went away with normal regional effects"
    assert abs(K13["s"]["median_abs_rel_err"]["value"] - A["median_abs_rel_err"]["value"]) < 0.1, "the README says the national fit with knots matches the regional fit"

    text = f"""# Does Google's Meridian recover a return on ad spend that I planted in the data?

**Question.** Meridian is Google's open-source marketing mix model. I simulated two years of weekly sales and media for 20 regions with a true return on ad spend (ROI) that I set myself, fitted Meridian with its defaults, and counted how often its 90% interval contained the truth. Six pass or fail rules were committed before any full-size fit.

**Everything here is simulated.** No real advertiser data. A simulation can show that a method fails under a stated condition. It cannot show that the method works on real data.

## Answer in three lines

- On well-behaved data Meridian did what it says: its 90% intervals contained the true ROI in {E(A['coverage'])} of cases, with no clear bias (mean relative error {E(A['mean_rel_err'])}), and the regional fit beat the default national fit (typical error {pc(gd['median_abs_rel_err_first'])} against {pc(gd['median_abs_rel_err_second'])}). That last gap came from the national default having no seasonal term: with {K13['knots']} knots (a post-hoc refit) the national fit did as well as the regional one ({pc(K13['s']['median_abs_rel_err']['value'])}).
- When a hidden local demand swing moved both sales and media, Meridian overstated ROI {X(C['estimate_over_truth_mean'])} on average, its intervals contained the truth in {C['covered_count']} of {C['channel_fits']} cases, and its fit looked excellent (R-squared {C['r_squared_mean']:.2f}). A plain regression that was handed the true response curves was just as wrong ({X(ols['C_confounded']['estimate_over_truth_mean'])}), so the information is missing from the data and the fault is not Meridian's.
- Setting the search prior from an experiment brought search from {X(ratio(C, 'search'))} to {X(ratio(Ecal, 'search'))} of the truth, still outside every interval, and made the other two channels worse.

## The six hypotheses

"Pass" means Meridian's claim or default held. Intervals are 95% bootstrap intervals over datasets (10,000 draws, seed 0). Each scenario has {A['n_datasets']} simulated datasets and 3 channels.

| | Claim | Result | Verdict |
|---|---|---|---|
| H1 | The 90% interval is honest on well-behaved data | coverage {E(A['coverage'])} | {V('H1')} |
| H2 | The ROI estimate is unbiased on well-behaved data | mean relative error {E(A['mean_rel_err'])} | {V('H2')} |
| H3 | Default priors are a reasonable start when the truth is far from them | coverage {E(B['coverage'])} | {V('H3')} |
| H4 | The model withstands media that follows local demand | coverage {E(C['coverage'])}, ROI overstated {X(C['estimate_over_truth_mean'])} | {V('H4')} |
| H5 | Geo-level data beats national data | median absolute error {pc(gd['median_abs_rel_err_first'])} against {pc(gd['median_abs_rel_err_second'])}, difference {E(gd['difference_in_medians'])} | {V('H5')} |
| H6 | An experiment-based prior fixes the calibrated channel | search goes from {X(ratio(C, 'search'))} to {X(ratio(Ecal, 'search'))} of the truth, search coverage {E(Ecal['by_channel']['search']['coverage'])} | {V('H6')} |

My written expectations were right on H1, H2, H4 and H5, wrong on H3 (I expected a fail), and half right on H6 (I expected search to be fixed and the others left alone; search was only partly fixed and the others got worse). H5 passed its rule, and the follow-up below shows the conclusion I would have drawn from it was wrong.

![Coverage](figures/01_coverage.png)
![Recovery](figures/02_recovery.png)

### Notes on each hypothesis

- **H1 and H2.** Scenario A by channel:

{chan_table(A)}

  Search, the always-on channel, is the weakest: {A['by_channel']['search']['covered_count']} of {A['n_datasets']} intervals contain the truth. Meridian ranked the three channels in the right order in {pc(A['ranking']['full_order_correct'])} of datasets and picked the right top channel in {pc(A['ranking']['top_channel_correct'])}. I found no sign of a winner's curse on clean data: the channel it ranked first was off by {E(A['ranking']['mean_rel_err_of_top_ranked'])} on average. With true ROIs this far apart the test is an easy one.
- **H3.** The rule passes on the boundary: the upper end of the interval on coverage is {pc(B['coverage']['boot95'][1], 1)} and the rule counts equality as a pass. With {B['n_datasets']} datasets this rule can only fail a badly miscalibrated model, so a coverage of {pc(B['coverage']['value'])} is not evidence that the intervals are right far from the prior. The pull toward the prior is visible:

{chan_table(B)}

  The channel with a true ROI of {B['by_channel']['video']['true_roi']:.2f} is estimated at {B['by_channel']['video']['median_of_estimates']:.2f}, about {X(ratio(B, 'video'))} the truth, and the channel at {B['by_channel']['search']['true_roi']:.1f} is pulled down to {B['by_channel']['search']['median_of_estimates']:.2f}. Both move toward the default prior (median about 1.2). A decision to cut the weak channel would still be right; a budget optimizer fed these numbers would overvalue it.
- **H4.** See the next section. This is the result that needs the most care.
- **H5.** Scenario D, the same data summed to one national series:

{chan_table(D)}

  The national fit overstates search {X(ratio(D, 'search'))}, with intervals that never contain the truth, and its R-squared is {D['r_squared_mean']:.2f} against {A['r_squared_mean']:.2f} for the geo fit. The cause is my design meeting a default. Meridian's national default has one knot, which means no time effect, and my simulator puts search in phase with the sales season (correlation {nat['corr_of_media_with_the_season']['search']:.2f} on the national series; social {nat['corr_of_media_with_the_season']['social']:.2f}, video {nat['corr_of_media_with_the_season']['video']:.2f}). The national fit hands the season to search. A national regression with the true curves and no time terms does the same ({', '.join(f'{c} {X2(v)}' for c, v in nat['estimate_over_truth_no_time_terms'].items())}), and with seasonal terms it recovers all three ROIs ({', '.join(f'{c} {X2(v)}' for c, v in nat['estimate_over_truth_with_seasonal_terms'].items())}).

  After a second-pass review of the draft I refitted the national model with knots (post-hoc; Google's knot guidance says to start a national model at the default of one knot and increase from there, which I had not done):

  | National fit | Datasets | Estimate / truth (search, social, video) | Coverage | Median absolute error | R-squared |
  |---|---|---|---|---|---|
{knot_rows}
  | Regional fit (scenario A) | {A['n_datasets']} | {ratios(A)} | {E(A['coverage'])} | {pc(A['median_abs_rel_err']['value'])} | {A['r_squared_mean']:.2f} |

  With knots the national fit is about as accurate as the regional one on this data. So H5 passes by its pre-registered rule, and what it shows is that the national default should not be used on seasonal data, not that regions beat national data. Regional data still carries more variation than its sum; this test was not built to measure what that is worth.
- **H6.** Scenario E by channel:

{chan_table(Ecal)}

  The search prior was centered on a simulated experiment estimate with a 15% standard error (the largest miss across the {xp['n_datasets']} datasets was {pc(xp['largest_miss'])}), with a 90% range of about plus or minus 25%. The posterior for search ended at {Ecal['by_channel']['search']['median_of_estimates']:.2f}, outside that prior. The confounded data outweighed it: 2,080 observations against one prior with a 15% spread. Search's posterior interval was {Ecal['by_channel']['search']['posterior_width_over_prior_width']:.1f} times as wide as its prior. The error on social and video rose by {pc(eo['mean_difference']['value'])} of the truth ({E(eo['mean_difference'])}), as the sales that search could no longer claim moved to them. Meridian ranked the channels in the right order in {pc(Ecal['ranking']['full_order_correct'])} of calibrated datasets, against {pc(C['ranking']['full_order_correct'])} without calibration.

![Calibration](figures/03_calibration.png)

## What scenario C does and does not show

Scenario C adds a persistent local demand swing (15% of baseline revenue, invisible to the model) that also raises local media. I chose its strength before running, and it turned out to be harsh. After seeing the result I added three scenarios and one yardstick, none of them pre-registered:

- the same demand swings with no link to media, and with a weak and a very weak link;
- a plain regression with region and week fixed effects that is handed the true carryover and saturation curves (`src/ols_benchmark.py`). If it shows the same bias, the bias is in the data.

| Scenario | Correlation of media with hidden demand | Datasets | Meridian: estimate / truth | Regression with the true curves: estimate / truth | Meridian coverage | Meridian R-squared |
|---|---|---|---|---|---|---|
{dose_rows}

![Dose](figures/05_confounding_dose.png)

What I read from this table:

1. **The bias is ordinary omitted-variable bias.** The regression that knows the true curves is as wrong as Meridian wherever media is linked to hidden demand. A regression of sales on media cannot recover an ROI when the driver of both is missing. The yardstick itself is sound: over 300 clean datasets it returns {', '.join(f'{X2(v)}' for v in y300['by_channel'].values())} of the truth for the three channels, and its {X2(ols['A_textbook']['estimate_over_truth_mean'])} on the 20 datasets of scenario A is within sampling error (standard error {y300['standard_error_of_the_20_dataset_mean']:.2f}).
2. **It takes very little.** A raw correlation of {sc['C_very_mild_confounding']['corr_media_demand_mean']:.2f} between media and hidden demand was enough for Meridian to overstate ROI {X(sc['C_very_mild_confounding']['estimate_over_truth_mean'])}. The raw figure understates what the model sees: once region and week effects are removed, the correlation of each channel's transformed media with hidden demand is {ols['C_very_mild_confounding']['corr_within_region_and_week_mean']:.2f} for the very weak link, {ols['C_mild_confounding']['corr_within_region_and_week_mean']:.2f} for the weak link and {ols['C_confounded']['corr_within_region_and_week_mean']:.2f} for the strong one. The reason so little is enough is scale: within a region and week, a channel's effect varies by {', '.join(pc(v, 1) for v in ols['C_very_mild_confounding']['effect_sd_share_of_baseline'].values())} of baseline (search, social, video), and the hidden swing is 15%. The size of the swing is my assumption. Local demand in real markets moves for many reasons (weather, local economy, competitors), but I have no measurement that says 15% is typical.
3. **The bias does not keep growing** from the weak to the strong link, in Meridian or in the regression. I think saturation is the cause (a strong link pushes media into the flat part of the response curve), but I did not test that.
4. **One part is specific to Meridian's default.** With demand swings that have no link to media, the regression is about right ({X(ols['C_shocks_without_confounding']['estimate_over_truth_mean'])}) and Meridian overstates the two flighted channels ({ratios(NL)}), with coverage of {pc(NL['coverage']['value'])}. Non-convergence is not the cause: {NL['fits_with_rhat_above_1.2']} of these {NL['n_datasets']} fits had an R-hat above 1.2, and coverage among the others is {pc(NL['coverage_rhat_ok_only'])}. By default Meridian gives every region its own media effect and restricts it to be positive (`media_effects_dist='log_normal'`), so a region's chance upswings can be credited to media and its downswings cannot be debited. I refitted the same {NN['n_datasets']} datasets with `media_effects_dist='normal'`, which lets regional effects take either sign (post-hoc): {ratios(NN)}, coverage {pc(NN['coverage']['value'])}. Most of the bias went away, so the positive-only regional effect is the main cause here. {NN['fits_with_rhat_above_1.2']} of those {NN['n_datasets']} refits had an R-hat above 1.2. Two other differences from the regression remain untested: Meridian estimates the carryover and saturation curves, and its default prior is centered above the true ROI of the weaker channels.
5. **R-squared does not warn you, and could not have.** It is {C['r_squared_mean']:.2f} in C and {A['r_squared_mean']:.2f} in A. Meridian's R-squared is computed on raw regional revenue, where region size alone gives {ols['A_textbook']['r2_region_mean_only']:.2f} in A, and a prediction with no media in it (region mean times week mean) scores {ols['A_textbook']['r2_no_media']:.2f} in A and {ols['C_confounded']['r2_no_media']:.2f} in C.

## Checks fixed before running, and what each changed

| Check | Datasets | Coverage | Mean relative error | Median absolute error | Fits with R-hat above 1.2 |
|---|---|---|---|---|---|
{check_row('A_5_geos', 'A with 5 geos')}
{check_row('A_52_weeks', 'A with 52 weeks')}
{check_row('A_noise_30', 'A with 30% noise')}
{check_row('A_long_sampling', 'A with twice the sampling')}

With less data or more noise the intervals still contained the truth at about the stated rate, but the estimates came out lower (mean relative error {E(sc['A_5_geos']['mean_rel_err'])} with 5 regions and {E(sc['A_noise_30']['mean_rel_err'])} with 30% noise). Only search moved toward the prior; social and video moved away from it, so this is not simply a pull toward the prior. The intervals were wide enough to cover it.

**Convergence.** R-hat is a convergence check; Meridian's health checks treat a model as likely converged when every R-hat is below 1.2.

| Scenario | Fits with R-hat above 1.2 | Largest R-hat | Coverage, all fits | Coverage, fits at or below 1.2 only |
|---|---|---|---|---|
{conv}

No fit is dropped from any table. The largest R-hat anywhere is {max(v['rhat_max'] for v in sc.values()):.2f}, in the scenario with hidden demand and no link to media. {long_txt}

## What Meridian does well

- Its intervals contained the truth at about the stated rate on clean data, including with a quarter of the regions or half the weeks. Search, the always-on channel, was covered less often ({A['by_channel']['search']['covered_count']}/{A['n_datasets']} in A, {B['by_channel']['search']['covered_count']}/{B['n_datasets']} in B).
- It showed no winner's curse when ranking channels on clean data, in a test where the channels were easy to tell apart.
- The regional fit absorbed a seasonal pattern that fooled the default national fit, with no tuning. The national fit needed knots to do the same.
- It exposes ROI priors as the place to put experimental evidence, which is the right design. My test shows the limit of a single-channel prior against strongly confounded data, not a flaw in the idea.
- Google's documentation is upfront about this limit. Its required-assumptions page says the causal reading holds "if all confounding variables are measured and included in the control array" and that "there is no statistical test to determine this from your data". Its health-checks page says a model with the best fit metrics "is not always the best model for causal insights". Scenario C puts a number on those sentences.

## Assumptions, each one explicit

1. The simulator is close to Meridian's own model form (geometric carryover, Hill saturation, geo hierarchy). This favors Meridian in scenarios A, B and D. One difference: my baseline is a region level times a seasonal pattern, and Meridian's is additive.
2. Media coefficients are the same in every geo, and the control has one national coefficient.
3. True ROI is the channel's simulated incremental revenue over its spend, which equals the revenue lost when the channel is removed (a test checks this). It is the same definition, window and carryover treatment as the ROI Meridian reports.
4. Scenario C's hidden demand is an AR(1) series per geo (week-to-week persistence 0.8) with a standard deviation of 15% of baseline. In C, media in a geo moves with it (correlation {C['corr_media_demand_mean']:.2f}, measured in the simulated data).
5. The experiment in scenario E returns the true ROI of search times a random error of 15%, and the prior built from it has the same 15% spread. A real experiment measures a marginal or regional effect, which is a further gap I do not model.
6. Meridian's defaults everywhere else, except in the post-hoc refits that say otherwise: priors, knots, maximum lag 8. Default knots means one per week (104) for the regional fits and a single knot, so no time effect, for the national fit. An analyst who adds the right control variable in scenario C would remove the bias; the scenario assumes that variable is not available.
7. Sampling is 4 chains with 500 adaptation steps, 500 burn-in and 500 kept draws each, well short of Google's examples. {rh['k']} of the {rh['n']} main fits fail Meridian's own convergence check (R-hat below 1.2).
8. Under 30% noise about one revenue cell in two thousand falls below zero and is set to zero, because Meridian rejects negative revenue.

## How to run

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/run_fits.py main 100000      # 100 fits, restartable; about 4 minutes per geo fit on 2 CPU cores
.venv/bin/python src/run_fits.py checks 100000    # the pre-registered robustness fits
.venv/bin/python src/run_fits.py posthoc 100000   # the scenarios added after the main results
.venv/bin/python src/ols_benchmark.py             # the regression yardstick
.venv/bin/python src/build_results.py             # checks/raw/ -> results.json
.venv/bin/python src/make_figures.py              # results.json -> figures/
.venv/bin/python src/build_readme.py              # results.json -> this file
.venv/bin/python src/build_post.py                # results.json -> medium_post.md
.venv/bin/python src/build_notebook.py && jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
.venv/bin/python -m pytest -q tests
```

All fits together took about {res['compute_hours_wall_clock']:.0f} hours on a 2-core machine. The raw output of every fit is in `checks/raw/`, so everything after the fits reruns in seconds. `analysis.ipynb` shows the same results with the charts and only reads the result files.

## Deviations from the pre-registration

- The pre-registration was committed at 02:23 on 2026-11-28 (as `README.md` in commit `63c3f70`), before any full-size fit, and pushed to GitHub at about 09:45 the same day, when 22 of the 100 main fits had already run on my machine. The commit date is the only evidence of the order.
- The code that runs the fits and applies the pass rules (`src/run_fits.py`, `src/build_results.py`) was first committed 15 minutes after the pre-registration, together with the first four full-size fits. The number of datasets for each robustness check (10, and 5 for the longer sampling) and the R-squared output were also fixed after the pre-registration.
- The three extra confounding scenarios and the regression yardstick were added after I saw scenario C. They are labeled post-hoc wherever they appear.
- After a second-pass review of the draft I added the national refits with knots, the refit with regional effects of either sign, and the longer refit of the fits that had not converged. They are post-hoc too.
- The 30% noise check needed assumption 8.
- H5 is judged on the difference in medians and H6 on the mean paired difference, as the pre-registered wording implies. Both verdicts are the same under either statistic.

## Limits

- Simulated data from a model close to Meridian's own. A response shape Meridian does not assume would be a harder test.
- One strength of hidden demand (15%). The post-hoc scenarios vary the link to media, not the size of the swing.
- Defaults only, apart from the post-hoc refits. A careful analyst tunes priors, knots and controls.
- {A['n_datasets']} datasets per main scenario and 10 for most checks, so the intervals on coverage are wide.
- Several fits did not reach R-hat below 1.2 (table above).
- Nothing here covers reach and frequency, organic media, or budget optimization.
- Six hypotheses, no correction for multiple comparisons. H3 passes on the boundary.
- I count how often a 90% credible interval contains a truth that I fixed. A credible interval promises that rate only on average over the prior, so some shortfall far from the prior (scenario B) is expected behavior, not a defect.

## Glossary

- ROI: revenue caused by a channel divided by what was spent on it.
- Coverage: how often an interval contains the true value. A 90% interval should do so 90% of the time.
- Prior: what the model assumes about ROI before it sees the data. Posterior: what it concludes after.
- Confounding: something that moves both the cause and the outcome, so their relationship in the data is not the causal effect.
- R-hat: a check that the sampler's chains agree. Values near 1 are good.
- R-squared: the share of the variation in sales that the model's fitted values reproduce.

"""
    open(ROOT / "README.md", "w").write(text + open(ROOT / "prereg.md").read())
    print("README written,", len(text.split()), "words in the results part")


if __name__ == "__main__":
    main()

# Does Google's Meridian recover a return on ad spend that I planted in the data?

**Question.** Meridian is Google's open-source marketing mix model. I simulated two years of weekly sales and media for 20 regions with a true return on ad spend (ROI) that I set myself, fitted Meridian with its defaults, and counted how often its 90% interval contained the truth. Six pass or fail rules were committed before any full-size fit.

**Everything here is simulated.** No real advertiser data. A simulation can show that a method fails under a stated condition. It cannot show that the method works on real data.

## Answer in three lines

- On well-behaved data Meridian did what it says: its 90% intervals contained the true ROI in 92% [85%, 97%] of cases, with no clear bias (mean relative error -4% [-12%, 5%]), and regional data beat national data (typical error 25% against 71%).
- When a hidden local demand swing moved both sales and media, Meridian overstated ROI 4.7x on average, its intervals contained the truth in 0 of 60 cases, and its fit looked excellent (R-squared 0.97). A plain regression that was handed the true response curves was just as wrong (4.8x), so the information is missing from the data and the fault is not Meridian's.
- Setting the search prior from an experiment brought search from 4.1x to 2.7x of the truth, still outside every interval, and made the other two channels worse.

## The six hypotheses

"Pass" means Meridian's claim or default held. Intervals are 95% bootstrap intervals over datasets (10,000 draws, seed 0). Each scenario has 20 simulated datasets and 3 channels.

| | Claim | Result | Verdict |
|---|---|---|---|
| H1 | The 90% interval is honest on well-behaved data | coverage 92% [85%, 97%] | PASS |
| H2 | The ROI estimate is unbiased on well-behaved data | mean relative error -4% [-12%, 5%] | PASS |
| H3 | Default priors are a reasonable start when the truth is far from them | coverage 78% [63%, 90%] | PASS |
| H4 | The model withstands media that follows local demand | coverage 0% [0%, 0%], ROI overstated 4.7x | FAIL |
| H5 | Geo-level data beats national data | median absolute error 25% against 71%, difference -46% [-119%, -27%] | PASS |
| H6 | An experiment-based prior fixes the calibrated channel | search error falls by 139% of the truth, search coverage 0% [0%, 0%] | FAIL |

My written expectations were right on H1, H2, H4 and H5, wrong on H3 (I expected a fail), and half right on H6 (I expected search to be fixed and the others left alone; search was only partly fixed and the others got worse).

![Coverage](figures/01_coverage.png)
![Recovery](figures/02_recovery.png)

### Notes on each hypothesis

- **H1 and H2.** Scenario A by channel:

| Channel | True ROI | Median estimate | Typical 90% interval | Intervals containing the truth | Mean relative error | Posterior width / prior width |
|---|---|---|---|---|---|---|
| search | 2.00 | 1.85 | [1.11, 2.93] | 16/20 | -7% | 0.38 |
| social | 1.00 | 0.77 | [0.29, 1.57] | 20/20 | -13% | 0.25 |
| video | 0.50 | 0.53 | [0.20, 1.12] | 19/20 | 9% | 0.16 |

  Search, the always-on channel, is the weakest: 16 of 20 intervals contain the truth. Meridian ranked the three channels in the right order in 65% of datasets and picked the right top channel in 90%. The channel it ranked first was not overstated on average (2% [-13%, 21%]), so I see no winner's curse here.
- **H3.** The rule passes on the boundary: the upper end of the interval on coverage is 90.0%, and one fewer covered interval would likely have failed it. The point estimate is 78% and the pull toward the prior is visible:

| Channel | True ROI | Median estimate | Typical 90% interval | Intervals containing the truth | Mean relative error | Posterior width / prior width |
|---|---|---|---|---|---|---|
| search | 6.00 | 5.29 | [4.29, 6.61] | 13/20 | -13% | 0.46 |
| social | 1.20 | 0.85 | [0.35, 1.64] | 18/20 | -23% | 0.26 |
| video | 0.15 | 0.33 | [0.12, 0.75] | 16/20 | 134% | 0.13 |

  The channel with a true ROI of 0.15 is estimated at 0.33, about 2.3x the truth, and the channel at 6.0 is pulled down to 5.29. Both move toward the default prior (median about 1.2). A decision to cut the weak channel would still be right; a budget optimizer fed these numbers would overvalue it.
- **H4.** See the next section. This is the result that needs the most care.
- **H5.** Scenario D, the same data summed to one national series:

| Channel | True ROI | Median estimate | Typical 90% interval | Intervals containing the truth | Mean relative error | Posterior width / prior width |
|---|---|---|---|---|---|---|
| search | 2.00 | 9.12 | [6.72, 12.81] | 0/20 | 340% | 1.21 |
| social | 1.00 | 1.14 | [0.42, 2.29] | 15/20 | 63% | 0.37 |
| video | 0.50 | 0.29 | [0.11, 0.67] | 12/20 | -13% | 0.12 |

  The national fit overstates the always-on channel (search) 4.4x, with intervals that never contain the truth, and its R-squared is 0.57 against 0.98 for the geo fit. With one national series, a channel that never switches off is hard to separate from the baseline.
- **H6.** Scenario E by channel:

| Channel | True ROI | Median estimate | Typical 90% interval | Intervals containing the truth | Mean relative error | Posterior width / prior width |
|---|---|---|---|---|---|---|
| search | 2.00 | 5.46 | [4.75, 6.25] | 0/20 | 174% | 1.64 |
| social | 1.00 | 6.12 | [5.20, 7.27] | 0/20 | 501% | 0.42 |
| video | 0.50 | 2.77 | [2.25, 3.35] | 0/20 | 450% | 0.23 |

  The search prior was centered within 15% of the truth with a 90% range of about plus or minus 25%. The posterior for search ended at 5.46, outside that prior: the data overruled the experiment. Search's posterior interval was 1.6 times as wide as its prior. The error on social and video rose by 71% of the truth (71% [66%, 76%]), as the sales that search could no longer claim moved to them. Meridian ranked the channels in the right order in 20% of calibrated datasets, against 100% without calibration.

![Calibration](figures/03_calibration.png)

## What scenario C does and does not show

Scenario C adds a persistent local demand swing (15% of baseline revenue, invisible to the model) that also raises local media. I chose its strength before running, and it turned out to be harsh. After seeing the result I added three scenarios and one yardstick, none of them pre-registered:

- the same demand swings with no link to media, and with a weak and a very weak link;
- a plain regression with region and week fixed effects that is handed the true carryover and saturation curves (`src/ols_benchmark.py`). If it shows the same bias, the bias is in the data.

| Scenario | Correlation of media with hidden demand | Datasets | Meridian: estimate / truth | Regression with the true curves: estimate / truth | Meridian coverage | Meridian R-squared |
|---|---|---|---|---|---|---|
| A. No hidden demand | 0.00 | 20 | 1.0x (search 0.9x, social 0.9x, video 1.1x) | 0.9x (search 1.0x, social 0.8x, video 0.9x) | 92% | 0.98 |
| Hidden demand, no link to media (post-hoc) | -0.01 | 10 | 1.9x (search 0.9x, social 2.1x, video 2.6x) | 1.1x (search 1.0x, social 1.2x, video 1.2x) | 47% | 0.95 |
| Very weak link (post-hoc) | 0.04 | 10 | 3.1x (search 2.0x, social 3.6x, video 3.8x) | 3.1x (search 2.3x, social 3.5x, video 3.5x) | 7% | 0.95 |
| Weak link (post-hoc) | 0.15 | 10 | 5.2x (search 3.7x, social 6.0x, video 5.9x) | 5.6x (search 4.2x, social 6.4x, video 6.2x) | 0% | 0.96 |
| C. Strong link (pre-registered) | 0.49 | 20 | 4.7x (search 4.1x, social 5.2x, video 4.8x) | 4.8x (search 4.7x, social 5.6x, video 4.1x) | 0% | 0.97 |

![Dose](figures/05_confounding_dose.png)

What I read from this table:

1. **The bias is ordinary omitted-variable bias.** The regression that knows the true curves is as wrong as Meridian wherever media is linked to hidden demand. No model can recover an ROI from data that does not contain it.
2. **It takes very little.** A correlation of 0.04 between media and hidden demand was enough for Meridian to overstate ROI 3.1x. The reason is scale: each channel's effect is a few percent of revenue, and the hidden swing is 15%. The size of the swing is my assumption. Local demand in real markets moves for many reasons (weather, local economy, competitors), but I have no measurement that says 15% is typical.
3. **The bias does not keep growing** from the weak to the strong link, in Meridian or in the regression. I think saturation is the cause (a strong link pushes media into the flat part of the response curve), but I did not test that.
4. **One part is specific to Meridian.** With demand swings that have no link to media, the regression is about right (1.1x) and Meridian overstates the two flighted channels (search 0.9x, social 2.1x, video 2.6x), with coverage of 47%. Meridian restricts media effects to be positive, which is my first suspect, since a positive-only effect can absorb unexplained upswings and cannot give them back. I have not confirmed it. 2 of these 10 fits also had an R-hat above 1.2.
5. **R-squared does not warn you.** It is 0.97 in C and 0.98 in A.

## Checks fixed before running, and what each changed

| Check | Datasets | Coverage | Median absolute error | Fits with R-hat above 1.2 |
|---|---|---|---|---|
| A with 5 geos | 10 | 97% [90%, 100%] (A on the same datasets: 90%) | 26% (A: 32%) | 2 |
| A with 52 weeks | 10 | 97% [90%, 100%] (A on the same datasets: 90%) | 35% (A: 32%) | 0 |
| A with 30% noise | 10 | 93% [83%, 100%] (A on the same datasets: 90%) | 23% (A: 32%) | 2 |
| A with twice the sampling | 5 | 80% [67%, 93%] (A on the same datasets: 80%) | 21% (A: 20%) | 0 |

Less data made the intervals wider and kept them honest. **Convergence.** R-hat is a convergence check; Meridian's health checks treat a model as likely converged when every R-hat is below 1.2.

| Scenario | Fits with R-hat above 1.2 | Largest R-hat | Coverage, all fits | Coverage, fits at or below 1.2 only |
|---|---|---|---|---|
| A | 5/20 | 1.76 | 92% | 91% |
| B | 6/20 | 1.63 | 78% | 81% |
| C | 2/20 | 1.46 | 0% | 0% |
| D | 0/20 | 1.03 | 45% | same |
| E | 0/20 | 1.19 | 0% | same |

No fit is dropped from any table. Refitting 5 datasets of A with twice the sampling moved the ROI estimates by 2% on average; coverage was 80% against 80% for the same datasets with the standard sampling, and 0 of the 5 long fits still had an R-hat above 1.2.

## What Meridian does well

- Its uncertainty is honest when its assumptions hold, including with a quarter of the regions or half the weeks.
- It was not fooled into a winner's curse when ranking channels on clean data.
- Geo-level modeling does what Google says it does. The national fit of the same data was far worse.
- It exposes ROI priors as the place to put experimental evidence, which is the right design. My test shows the limit of a single-channel prior against strongly confounded data, not a flaw in the idea.
- Google's documentation is upfront about this limit. Its required-assumptions page says the causal reading holds "if all confounding variables are measured and included in the control array" and that "there is no statistical test to determine this from your data". Its health-checks page says a model with the best fit metrics "is not always the best model for causal insights". Scenario C puts a number on those sentences.

## Assumptions, each one explicit

1. The simulator is close to Meridian's own model form (geometric carryover, Hill saturation, geo hierarchy). This favors Meridian in scenarios A, B and D.
2. Media coefficients are the same in every geo, and the control has one national coefficient.
3. True ROI is computed in the simulator by removing a channel and dividing the lost revenue by its spend.
4. Scenario C's hidden demand is an AR(1) series per geo (week-to-week persistence 0.8) with a standard deviation of 15% of baseline. In C, media in a geo moves with it (correlation 0.49, measured in the simulated data).
5. The experiment in scenario E returns the true ROI of search times a random error of 15%, and the prior built from it has the same 15% spread. A real experiment measures a marginal or regional effect, which is a further gap I do not model.
6. Meridian's defaults everywhere else: priors, knots, maximum lag 8. An analyst who adds the right control variable in scenario C would remove the bias; the scenario assumes that variable is not available.
7. Sampling is 4 chains with 500 kept draws each, less than Google's examples use.
8. Under 30% noise about one revenue cell in two thousand falls below zero and is set to zero, because Meridian rejects negative revenue.

## How to run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/run_fits.py main 100000      # 100 fits, restartable; about 4 minutes per geo fit on 2 CPU cores
.venv/bin/python src/run_fits.py checks 100000    # the pre-registered robustness fits
.venv/bin/python src/run_fits.py posthoc 100000   # the scenarios added after the main results
.venv/bin/python src/ols_benchmark.py             # the regression yardstick
.venv/bin/python src/build_results.py             # checks/raw/ -> results.json
.venv/bin/python src/make_figures.py              # results.json -> figures/
.venv/bin/python src/build_readme.py              # results.json -> this file
.venv/bin/python src/build_post.py                # results.json -> medium_post.md
.venv/bin/python -m pytest -q tests
```

All fits together took about 9 hours on a 2-core machine. The raw output of every fit is in `checks/raw/`, so everything after the fits reruns in seconds. `analysis.ipynb` shows the same results with the charts and only reads the result files.

## Deviations from the pre-registration

- The pre-registration was committed at 02:23 on 2026-11-28, before any full-size fit, and pushed to GitHub at about 09:45 the same day, when 22 of the 100 main fits had already run on my machine. The commit date is the only evidence of the order.
- The three extra confounding scenarios and the regression yardstick were added after I saw scenario C. They are labeled post-hoc wherever they appear.
- The 30% noise check needed assumption 8.
- H5 is judged on the difference in medians and H6 on the mean paired difference, as the pre-registered wording implies. Both verdicts are the same under either statistic.

## Limits

- Simulated data from a model close to Meridian's own. A response shape Meridian does not assume would be a harder test.
- One strength of hidden demand (15%). The post-hoc scenarios vary the link to media, not the size of the swing.
- Defaults only. A careful analyst tunes priors, knots and controls.
- 20 datasets per main scenario and 10 for most checks, so the intervals on coverage are wide.
- Several fits did not reach R-hat below 1.2 (table above).
- Nothing here covers reach and frequency, organic media, or budget optimization.
- Six hypotheses, no correction for multiple comparisons. H3 passes narrowly.

## Glossary

- ROI: revenue caused by a channel divided by what was spent on it.
- Coverage: how often an interval contains the true value. A 90% interval should do so 90% of the time.
- Prior: what the model assumes about ROI before it sees the data. Posterior: what it concludes after.
- Confounding: something that moves both the cause and the outcome, so their relationship in the data is not the causal effect.
- R-hat: a check that the sampler's chains agree. Values near 1 are good.
- R-squared: the share of the variation in sales that the model's fitted values reproduce.

# Pre-registration

This section was committed before any full-size model fit (commit `63c3f70`) and has not been edited since, except this status line.

## The question

Meridian is Google's open-source marketing mix model (MMM). It reads weekly sales and media data and returns, for each channel, a return on ad spend (ROI: revenue caused per dollar spent) with a credible interval. With real data nobody knows the true ROI, so nobody can check the answer. I simulate data where I set the true ROI of each channel myself, fit Meridian with its defaults, and count how often its answer and its interval are right. Then I break the data in ways real data are broken and see what Meridian does.

Everything here is simulated. No real advertiser data is used. A simulation can show that a method fails under a stated condition; it cannot show that the method works on real data.

## What Google says, and what I test

From Meridian's documentation: the model is Bayesian and reports credible intervals for ROI; geo-level data is recommended over national data because it gives more information; default ROI priors are a reasonable starting point; ROI priors can be set from incrementality experiments to calibrate the model. I test whether these hold on data with a known answer.

## Data-generating process (fixed in `src/simulate.py`)

Weekly data for 20 geos and 104 weeks, 3 paid channels (search, social, video), one control variable. Revenue per person in a geo and week is: a geo level, times a national seasonal pattern with a small trend, plus a control effect, plus the media effects, plus noise (10% of the geo's baseline). A channel's media effect is its impressions per person, carried over with geometric decay over up to 8 weeks, passed through a Hill saturation curve with slope 1, times a coefficient. The coefficient is set so that the channel's true ROI over the two years is exactly the target. The true ROI is computed by removing the channel in the simulator and taking the revenue difference over spend. This is the same family of model Meridian fits (adstock, then Hill, geo hierarchy), with two simplifications: the media coefficient is the same in every geo, and the control has one national coefficient.

Scenarios:

| | Name | What changes | True ROI (search, social, video) |
|---|---|---|---|
| A | Textbook | Nothing. Media varies by week and geo independently of demand | 2.0, 1.0, 0.5 |
| B | Far from the prior | True ROIs far from Meridian's default prior (median about 1.2) | 6.0, 1.2, 0.15 |
| C | Confounded | An unobserved, persistent local demand shock (15% of baseline) raises both local sales and local media | 2.0, 1.0, 0.5 |
| D | National | The data of A, summed over geos into one national series before fitting | 2.0, 1.0, 0.5 |
| E | Calibrated | The data of C, with the default ROI prior for search replaced by a prior from a simulated experiment: LogNormal centered on the truth times a random error of 15%, with sigma 0.15 | 2.0, 1.0, 0.5 |

20 simulated datasets per scenario, seeds 0 to 19. D reuses the datasets of A; E reuses those of C.

## Model settings

Meridian's defaults: ROI priors LogNormal(0.2, 0.9) on every channel, adstock before Hill, maximum lag 8, default knots. Sampling: 4 chains, 500 adaptation steps, 500 burn-in, 500 kept draws per chain, seed equal to the dataset seed. This is less sampling than Google's examples use; it is what my compute allows. I report the largest R-hat (a convergence check; values near 1 are good) for every fit and repeat a subset with twice the sampling.

What I ran before this commit: one fit of scenario A, seed 0, with 2 chains and 400 steps, to check that the code runs and to time it. Its numbers are not used.

## Measures

For each fit and channel: the posterior median ROI, the 90% credible interval (5th to 95th percentile), and the relative error (median over truth, minus 1). Coverage is the share of channel-fits whose 90% interval contains the true ROI. Intervals on coverage and on mean error come from a bootstrap that resamples whole datasets (10,000 draws, seed 0), because the three channels of one dataset are not independent.

## Hypotheses and pass rules

"Pass" means Meridian's claim or default held.

| | Claim | Measure | Pass rule |
|---|---|---|---|
| H1 | The 90% credible interval is honest on well-behaved data | Coverage in scenario A | The 95% bootstrap interval of coverage contains 90% |
| H2 | The ROI estimate is unbiased on well-behaved data | Mean relative error in A, all channels | The 95% bootstrap interval contains 0 |
| H3 | Default priors are a reasonable starting point even when the truth is far from them | Coverage in scenario B | The 95% bootstrap interval of coverage contains 90% |
| H4 | The model withstands media that follows local demand | Coverage in scenario C | The 95% bootstrap interval of coverage contains 90% |
| H5 | Geo-level data beats national data | Median absolute relative error, A against D, paired by dataset | Smaller in A, and the 95% bootstrap interval of the difference excludes 0 |
| H6 | Calibrating with an experiment fixes the calibrated channel | Search channel, E against C, paired by dataset | Absolute relative error smaller in E with the 95% bootstrap interval of the difference excluding 0, and coverage for search in E has an interval containing 90% |

My expectations, written before running: H1 and H5 pass. H2 passes or shows a small pull toward the prior. H3 fails: the estimates of the 6.0 and 0.15 channels are pulled toward 1.2. H4 fails with ROI overstated. H6 passes for search and leaves the other two channels as wrong as in C.

## Checks I will run and report, whatever they show

- Convergence: largest R-hat per fit; results with and without fits above 1.2. No fit is dropped from the main table.
- How much the data moved the prior: width of the posterior interval over width of the prior interval, per channel and scenario.
- Fit quality is not accuracy: Meridian's in-sample R-squared in A and in C, to see whether the usual diagnostic can tell the confounded case apart.
- Less data: scenario A with 5 geos, and with 52 weeks.
- More noise: scenario A with noise at 30% of baseline.
- Sampling: 5 datasets of A refit with 1,000 adaptation, 1,000 burn-in and 1,000 kept draws.
- Ranking and winner's curse: how often Meridian ranks the three channels in the right order, and whether the channel it ranks first has its ROI overstated on average.
- Spillover of calibration: errors of social and video in E against C.
- Per-channel results for every hypothesis, since channels differ in spend, carryover and flighting.

## What this setup cannot show

- That Meridian is right or wrong on real data. Real confounding is not an AR(1) shock that I designed.
- Anything about reach and frequency channels, organic media, non-media treatments or budget optimization.
- Behavior under a careful analyst. I use defaults on purpose and do not tune priors, knots or lags except where stated.
- The simulator is close to Meridian's own model form. A harder test would generate data from a different response shape.

## Credit

Meridian is by Google (github.com/google/meridian). Its model builds on Jin et al., "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects" (Google, 2017), Sun et al., "Geo-level Bayesian Hierarchical Media Mix Modeling" (2017), and Zhang et al., "Media Mix Model Calibration With Bayesian Priors" (2024).

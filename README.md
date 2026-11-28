# Does Google's Meridian recover a return on ad spend that I planted in the data?

Status: pre-registration. This file was committed before any full-size model fit. Results will be added above this section and this section will stay unchanged.

# Pre-registration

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

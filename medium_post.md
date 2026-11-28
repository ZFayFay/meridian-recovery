# I hid a known ROI in simulated data and asked Google's Meridian to find it. Four of six checks passed.

## On clean data its 90% intervals held the truth 92% of the time. When hidden local demand moved both sales and media, it overstated ROI 4.7x with an R-squared of 0.97, and a plain regression did no better.

![cover](figures/cover.png)

A marketing mix model tells a company how much revenue each dollar of advertising brought in. Nobody can check the answer, because with real data nobody knows the true return. So I built data where I do know it. I simulated two years of weekly sales for 20 regions, set the return of each channel myself, and asked Meridian, Google's open-source marketing mix model, to recover it. I wrote six pass or fail rules before the first full run, and four passed. On well-behaved data Meridian's uncertainty was honest. When a demand swing the model could not see moved both sales and media, every estimate was several times too high, and the usual quality check gave no warning. That second result says more about the data than about Meridian, and Google's own documentation says as much.

## What Meridian is

A marketing mix model, or MMM, is a regression of sales on media, with two adjustments. Advertising keeps working for a few weeks after it runs, which is called carryover, and the tenth impression does less than the first, which is called saturation. Meridian fits both, for every channel, and reports a return on ad spend (ROI), the revenue caused per dollar spent.

The idea that sets it apart is that it is Bayesian. Before seeing the data it holds a prior, a range of plausible ROIs for each channel. After seeing the data it reports a posterior, an updated range. Its 90% credible interval is supposed to contain the true ROI nine times in ten. Google also recommends data by region over national data, and suggests setting the prior from an experiment when you have one, a step usually called calibration.

I have built marketing mix models at work, and whether that interval deserves its name is the question I wanted to test.

## The setup

Everything here is simulated, and no real advertiser data is involved. Each dataset has 20 regions, 104 weeks and three channels: search with a true ROI of 2, social at 1, and video at 0.5. The simulator uses the same family of curves Meridian assumes, which is the friendliest test I could give it.

I ran five scenarios with 20 datasets each. The first is clean. The second moves the true ROIs far from Meridian's default prior. The third adds a local demand swing the model never sees, worth 15% of baseline sales, that also pushes local media up, as when a retailer spends more where business is already good. The fourth sums the clean data into one national series. The fifth gives the third scenario an experiment-based prior on search. I used Meridian's defaults throughout, with less sampling than Google's examples because of my compute.

## What happened on clean data

Meridian's 90% intervals contained the true ROI in 92% of cases, and the estimates showed no clear bias: on average they were 4% below the truth, well inside the noise. A single estimate was typically off by 25%, which is worth remembering the next time a model reports an ROI to two decimals. With a quarter of the regions or half the weeks the intervals got wider and stayed honest.

![coverage](figures/01_coverage.png)

Regions mattered as much as Google says. Summed to one national series, the same data gave a typical error of 71% against 25%, and the national model put search, the channel that never switches off, at 4.4x its true return.

When the truth sat far from the prior, coverage fell to 78%, which passed my rule at its very edge. The weak channel, with a true ROI of 0.15, came out at 0.33, and the strong one, at 6, came out at 5.3. Both were pulled toward the default prior, which centers near 1.2.

## When demand moves both sales and media

In the third scenario Meridian overstated ROI 4.7x on average. None of its 60 intervals contained the truth. Its R-squared, the share of the movement in sales the model reproduces, was 0.97, against 0.98 on clean data. A team looking at fit quality would have seen two equally good models.

![recovery](figures/02_recovery.png)

I had chosen the strength of that hidden swing in advance, and the result looked too bad to take at face value. So I added checks that were not in my plan. I ran a plain regression that I handed the true carryover and saturation curves, something no analyst ever has. It overstated ROI 4.8x. The error comes from the data, since the answer is not in it, and Meridian did what any model would.

Then I weakened the link between media and hidden demand. At a correlation of 0.04, where 0 means no link and 1 means they move together exactly, Meridian still overstated ROI 3.1x, and so did the regression. A correlation that small would be invisible in a chart. It is enough because a channel's effect is a few percent of sales while the hidden swing is 15%, so a sliver of that swing leaking into media outweighs the signal. The 15% is my assumption, and a calmer market would be hurt less.

![dose](figures/05_confounding_dose.png)

One result does belong to Meridian. With demand swings that had no link to media at all, the regression stayed close to the truth and Meridian overstated ROI 1.9x. Meridian only allows media effects to be positive, which is my first suspect, but I have not confirmed it.

## Calibrating with an experiment

In the fifth scenario I gave search a prior centered within 15% of its true ROI, as a clean experiment might. Search improved from 4.1x to 2.7x of the truth, and still no interval contained it. The data overruled the experiment. The sales search could no longer claim moved to the other channels: social went from 5.2x to 6.0x and video from 4.8x to 5.5x. Meridian ranked the three channels correctly in 20% of calibrated datasets, down from 100%.

![calibration](figures/03_calibration.png)

## What this can't show

A simulation can show that a method fails under a stated condition, and it cannot show that the method works on real data. My hidden demand is one design at one size. I used defaults, and an analyst who measures the missing driver and adds it as a control removes the problem. 5 of the 20 clean fits missed Meridian's own convergence threshold, and dropping them left coverage at 91%.

## What I take from it

Meridian's uncertainty is honest about what it can see. I would trust its intervals on a channel that varies across regions for reasons unrelated to demand, and I would stop reading R-squared as evidence of anything causal. Google's documentation says the causal reading holds only if every confounder is measured and included, and that no test can check this from the data. My numbers put a price on ignoring that sentence. My opinion is that a single experiment on one channel is too little to calibrate a model like this, and I would rotate experiments across channels before trusting the rest.

You can run this check on your own model. Take your real media data, build sales from it with ROIs you choose, add a local demand swing that leans on media, and fit your model. If it returns your ROIs, good. If it returns four times your ROIs with a fine fit, you have learned what your dashboard can hide.

*Code, raw fits and the pre-registered rules: [github.com/ZFayFay/meridian-recovery](https://github.com/ZFayFay/meridian-recovery). Meridian is by Google ([repository](https://github.com/google/meridian), [required assumptions](https://developers.google.com/meridian/docs/causal-inference/required-assumptions)). Its model builds on Jin et al., "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects" (2017), Sun et al., "Geo-level Bayesian Hierarchical Media Mix Modeling" (2017), and Zhang et al., "Media Mix Model Calibration With Bayesian Priors" (2024).*

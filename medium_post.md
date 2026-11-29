# I hid a known return on ad spend in simulated data and asked Google's Meridian to find it

## On clean data its 90% intervals held the truth 92% of the time. When hidden local demand moved both sales and media, it overstated the return 4.7x, and a plain regression did no better.

![cover](figures/cover.png)

A marketing mix model tells a company how much revenue each dollar of advertising brought in. Nobody can check the answer, because with real data nobody knows the true return. So I built data where I do know it. I simulated two years of weekly sales for 20 regions, set the return of each channel myself, and asked Meridian, Google's open-source marketing mix model, to recover it. I wrote six pass or fail rules before the first full run, and four passed, one of them only just. On well-behaved data Meridian's intervals held the truth about as often as they should. When a demand swing the model could not see moved both sales and media, every estimate was several times too high, and the usual quality check gave no warning. That second result comes from the data, since a plain regression fails the same way, and Google's own documentation warns about it.

## What Meridian is

A marketing mix model, or MMM, is a regression, a formula that explains weekly sales from media and other inputs, with two adjustments. Advertising keeps working for a few weeks after it runs, which is called carryover, and the tenth impression does less than the first, which is called saturation. Meridian fits both, for every channel, and reports a return on ad spend (ROI), the revenue caused per dollar spent.

Meridian is Bayesian. Before seeing the data it holds a prior, a range of plausible ROIs for each channel. After seeing the data it reports a posterior, an updated range. Its 90% credible interval is the range the model gives 90% belief. If the model and its prior fit the situation, that range should hold the true ROI about nine times in ten, and that is what I counted. Google also recommends data by region over national data, and suggests setting the prior from an experiment when you have one, a step usually called calibration.

I have built marketing mix models at work, and whether that interval deserves its name is the question I wanted to test.

## The setup

Everything here is simulated, and no real advertiser data is involved. Each dataset has 20 regions and 104 weeks. Search has a true ROI of 2, social 1 and video 0.5. The simulator uses the same family of curves Meridian assumes, which is the friendliest test I could give it.

I ran five scenarios with 20 datasets each. The first is clean. The second moves the true ROIs far from Meridian's default prior. The third adds a local demand swing the model never sees, worth 15% of the sales a region would make with no advertising, that also pushes local media up, as when a retailer spends more where business is already good. The fourth sums the clean data into one national series. The fifth gives the third scenario an experiment-based prior on search. I used Meridian's defaults, with fewer sampling steps than Google's examples because of my compute.

## What happened on clean data

Meridian's 90% intervals contained the true ROI in 92% of cases, and the estimates showed no clear bias: on average they were 4% below the truth, well inside the noise. A single estimate was typically off by 25%. With a quarter of the regions or half the weeks the intervals got wider and still held the truth at the stated rate.

![coverage](figures/01_coverage.png)

Summed to one national series and fitted with Meridian's national default, the same data gave a typical error of 71% against 25%, and search came out at 4.4x its true return. My rule that regions beat national data passed. A second look at my draft showed why: the national default has no seasonal term, and my search spend follows the season. I then ran a fit that was not in my plan and let the national baseline move over time. Its typical error fell to 22%, as good as the regional fit. The rule passed and my reading of it was wrong.

![national](figures/04_geo_vs_national.png)

When the truth sat far from the prior, the share of intervals holding the truth fell to 78%, which passed my rule at its very edge. The weak channel, with a true ROI of 0.15, came out at 0.33, and the strong one, at 6, came out at 5.3. Both were pulled toward the default prior, which centers near 1.2.

## When demand moves both sales and media

In the third scenario Meridian overstated ROI 4.7x on average. None of its 60 intervals contained the truth. Its R-squared, the share of the movement in sales the model reproduces, was 0.97, against 0.98 on clean data. A team looking at fit quality would have seen two equally good models. That number is mostly region size, though: a prediction with no media in it scores 0.98 on the clean data.

![recovery](figures/02_recovery.png)

I had chosen the strength of that hidden swing in advance, and the result looked too bad to take at face value. So I added checks that were not in my plan. I ran a plain regression that I handed the true carryover and saturation curves, something no analyst ever has. It overstated ROI 4.8x. The error comes from the data, and Meridian did what a regression with the right curves did.

Then I weakened the link between media and hidden demand. At a raw correlation of 0.04 (about 0.11 once region and week effects are removed), where 0 means no link and 1 means they move together exactly, Meridian still overstated ROI 3.1x, and so did the regression. I would not expect to spot a link that weak by eye. It is enough because a channel's effect moves sales by 1.2% or less within a region and week while the hidden swing is 15%, so a sliver of that swing leaking into media outweighs the signal. The 15% is my assumption, and a calmer market would be hurt less.

![dose](figures/05_confounding_dose.png)

One result does belong to Meridian's defaults. With demand swings that had no link to media at all, the regression stayed close to the truth and Meridian overstated ROI 1.9x. By default Meridian gives each region its own media effect and only lets it be positive, so a region's lucky weeks can be credited to media and its unlucky weeks cannot be charged to it. When I let regional effects take either sign, on the same 10 datasets, the average overstatement fell to 1.1x, with search now at 0.7x. That points to the positive-only setting as the main cause.

## Calibrating with an experiment

In the fifth scenario I gave search a prior centered on a simulated experiment that measured its ROI with a typical error of 15%. Search improved from 4.1x to 2.7x of the truth, and still no interval contained it. The data, with the hidden swing still in it, outweighed the prior: 2,080 observations against one prior with a 15% spread. The sales search could no longer claim moved to the other channels: social went from 5.2x to 6.0x and video from 4.8x to 5.5x. Meridian ranked the three channels correctly in 20% of calibrated datasets, down from 100%.

![calibration](figures/03_calibration.png)

## What this can't show

A simulation only shows that a method fails under a stated condition. My hidden demand is one design at one size. I used defaults, and an analyst who measures the missing driver and adds it as a control removes the problem. Five of the 20 clean fits missed Meridian's check that the sampler has settled, called convergence, and dropping them left the share of intervals holding the truth at 91%.

## What I take from it

Meridian's intervals held up when nothing was hidden from it, and its R-squared said nothing about whether the ROI was right. Google's documentation says the causal reading holds if every confounder, meaning anything that moves both media and sales, is measured and included, and that no test can check this from the data. In my simulation, ignoring that cost a 4.7x error. My opinion is that an experiment-based prior on one channel will not rescue a confounded model. The channel I calibrated still came out at 2.7x its true return. I would use experiments to check the model's answers channel by channel before trusting any of them.

You can run this check on your own model. Take your real media data, build sales from it with ROIs you choose, add a local demand swing that leans on media, and fit your model. Then compare what comes back with what you planted.

*Code, raw fits and the pre-registered rules (committed before the first full fit, pushed after 22 of the 100 main fits): [github.com/ZFayFay/meridian-recovery](https://github.com/ZFayFay/meridian-recovery). Meridian is by Google ([repository](https://github.com/google/meridian), [required assumptions](https://developers.google.com/meridian/docs/causal-inference/required-assumptions)). Its model builds on Jin et al., "Bayesian Methods for Media Mix Modeling with Carryover and Shape Effects" (2017), Sun et al., "Geo-level Bayesian Hierarchical Media Mix Modeling" (2017), and Zhang et al., "Media Mix Model Calibration With Bayesian Priors" (2024).*

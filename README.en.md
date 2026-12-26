# Offsite Restore Model (DEMO)

[繁體中文](README.md)

It estimates how many units your off-Amazon ads (Facebook, Google, YouTube, TikTok) actually sold on Amazon. Drop the files into Claude and it runs.

This DEMO is a very early, simplified version. It does only this one thing and is much less accurate than the full model. The full model is not public. Both have been tested only on simulated shops, not on any real ad account.

## It counts units bought on Amazon within 14 days of an ad click

- **Counted**: units bought on Amazon within 14 days after someone clicked your off-Amazon ad. That includes the advertised products plus other products from the same brand bought along with them. The metrics are calculated the same way as in Amazon's own ads reports, with one 14-day attribution window throughout. If you give it prices, it also works out ROAS (sales from ads ÷ ad spend).
- **Not counted**: people who would have bought anyway are not taken out, so this is not the "extra" sales the ads created.
- **Market totals only**: one row per market, no per-campaign numbers.

## One step: clicks to Amazon × benchmark

For each campaign, the number of clicks that reached Amazon is multiplied by a benchmark for that kind of ad, then added up by market. The benchmark means "units sold per 100 clicks to Amazon" and lives in `rates_demo.csv`:

| Ad category | Ad links straight to Amazon | Ad goes to your own site first, then a button to Amazon |
|---|---|---|
| Search ads (search) | 3.61 | 6.49 |
| Social ads (social) | 2.70 | 4.86 |
| Video and display ads (video_display) | 1.48 | 2.66 |

Example: a search ad linking straight to Amazon gets 1,000 clicks. The DEMO estimates 36.1 units.

## Three steps to use it

1. **Download**: on this page click the green "Code" button, choose "Download ZIP", and unzip it.
2. **Upload to Claude**: start a new chat (with Claude's code execution turned on) and upload three files from the unzipped folder (`demo.py`, `rates_demo.csv`, `README.en.md`) together with your own off-Amazon ad reports. The reports need clicks and spend per campaign per day.
3. **Paste this to Claude**:

```
I've uploaded the "Offsite Restore Model DEMO" files and my off-Amazon ad reports. Please:
1. Read README.en.md first.
2. Turn my ad reports into campaigns.csv and daily.csv (columns as in the README) in a new folder.
   - category: Google search ads (brand or non-brand keywords) = search; ads in social feeds like Facebook or TikTok = social; video ads like YouTube, and display ads = video_display.
   - landing: the ad links straight to Amazon = direct; the ad goes to my own website first and a button there goes to Amazon = via_site.
   - amazon_clicks: for direct campaigns use ad clicks; for via_site campaigns use how many times the "Go to Amazon" button on my site was clicked.
3. I'll give you the average selling price per unit for each market. Put it in prices.csv (skip this if I don't).
4. Run python3 demo.py <new folder>, show me the result, and explain each number in plain words.
```

Want to see it first? Run the sample shop (simulated): `python3 demo.py sample` (output in `sample/result.csv`).

## Two tables to prepare (a third is optional)

| File | Columns | What goes in it |
|---|---|---|
| `campaigns.csv` | campaign, market, category, landing | One row per campaign: name, market (US, JP, DE...), ad category, landing |
| `daily.csv` | date, campaign, clicks, spend, amazon_clicks | One row per campaign per day: date, campaign name, clicks, spend, clicks that reached Amazon |
| `prices.csv` (optional) | market, avg_price | One row per market: average selling price per unit. Needed for sales, ROAS and ACOS |

Spend and prices must be in the same currency. The only requirement is Python with pandas.

Results are printed on screen and saved to `result.csv`: market, clicks, clicks to Amazon, spend, CPC (cost per click), estimated units; with prices, also estimated sales, ROAS and ACOS (ad spend ÷ sales).

## On the same simulated test, the DEMO gets 4 in 10 right and the full model 7 to 8

The test is 1,500 simulated shops with 3,480 questions. One question is one market of one shop, and every question has a known answer. Within 25% of the true answer counts as right: if the true answer is 100 units, 75 to 125 is right.

| Method | Right out of 10 |
|---|---|
| Taking Amazon's own number as is (Amazon Attribution) | 2 |
| This DEMO | 4 |
| Full model (not public) | 7 to 8 |
| Questions the full model marks "very confident", about 1 in 6 | 9 or more |

- When the DEMO misses, it is too low about half the time and too high about half the time. Low misses are typically about 40% under, high misses about 65% over.
- How much Amazon misses in the simulated shops was set when the test was written. I could not find public data on how much it misses in the real world.

So the DEMO is good for understanding the method and getting a rough sense of scale, not for making budget calls on its own.

## Across all versions so far, the model has been tested on more than 36,000 simulated questions

That is a running total from the early versions to now, including the questions on on-Amazon ads. No single version took all of them.

## The full model is not public. It can also do these three things

- Estimate what share of on-Amazon ad orders would have sold without the ads.
- Compare off-Amazon and on-Amazon ads on the same metrics and the same 14-day window, to see which pays off better.
- Mark which off-Amazon numbers can be trusted.

## Tested on simulated data only

The scores and features above have been tested only on simulated shops. Nothing has been checked against a real ad account yet, so accuracy on real accounts is still unknown.

## For everything besides off-Amazon ads, use the analysis kit

Why revenue changed, on-Amazon ads, Buy Box, stock and the next 13 weeks are covered in another repository: [Amazon Analysis Kit for Claude](https://github.com/kevin-amzdata/amazon-analysis-kit). Its off-Amazon part uses this DEMO.

## Author

Kevin Cheng

- Threads: [@kevin.amzdata](https://www.threads.com/@kevin.amzdata)
- LinkedIn: [kevin-amzdata](https://www.linkedin.com/in/kevin-amzdata)
- X: [@kevin_amzdata](https://x.com/kevin_amzdata)

## License: free to use, adapt and use commercially, with credit

Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Kevin Cheng and say what you changed. Full text in [LICENSE](LICENSE).

Copyright (c) 2026 Kevin Cheng

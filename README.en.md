# Off-Amazon Attribution Recovery Model (DEMO)

[繁體中文](README.md)

This model estimates how many units your off-Amazon ads (Facebook, Google, YouTube, TikTok) actually sold on Amazon. Just drop the files into Claude and run it.

This DEMO is a simplified version. It does just this one thing. On the same simulated test, it's less accurate than the full model, which isn't public. Both have been tested only on simulated shops, never on a real ad account.

## It counts units bought on Amazon within 14 days of an ad click

- **Counted**: units bought on Amazon within 14 days after someone clicked your off-Amazon ad. That includes the advertised products plus other products from the same brand bought along with them. It calculates metrics the way Amazon's ad reports do, but with one 14-day attribution window throughout. If you provide prices, it also calculates ROAS (sales from ads ÷ ad spend).
- **Not adjusted for**: people who would have bought anyway. They aren't taken out, so this number is not the "extra" sales your ads generated.
- **Market totals only**: one row per market, with no per-campaign numbers.

## The math: estimate it two ways and take the middle

Within a market, campaigns with the same ad category and the same landing form one group. Each group gets two estimates:

1. **From what Amazon recorded**: units recorded by Amazon Attribution × 2. The 2 is a rough round number.
2. **From clicks**: clicks that reached Amazon × benchmark ÷ 100.

The benchmark is roughly how many units sell per 100 clicks to Amazon. The benchmarks are in `rates_demo.csv`:

| Ad category | Ad links straight to Amazon | Ad goes to your own site first, then a button to Amazon |
|---|---|---|
| Search ads (search) | 3.61 | 6.49 |
| Social ads (social) | 2.70 | 4.86 |
| Video and display ads (video_display) | 1.48 | 2.66 |

The result is the geometric mean of the two (multiply them, then take the square root), and it never goes below the units Amazon already recorded. If Amazon recorded 0 units, or there is no Amazon Attribution data, only the second estimate is used. Groups are then added up by market.

Example: a search ad that links straight to Amazon gets 1,000 clicks, and Amazon records 12 units. The first estimate is 24 units, the second is 36.1, and the DEMO estimates 29.4 units sold.

## How to use it in three steps

1. **Download**: on this page click the green "Code" button, choose "Download ZIP", and unzip it.
2. **Upload to Claude**: start a new chat (with Claude's code execution turned on) and upload three files from the unzipped folder (`demo.py`, `rates_demo.csv`, `README.en.md`) together with your own off-Amazon ad reports and your Amazon Attribution report. The ad reports need daily clicks and spend for each campaign. The Amazon Attribution report needs "Total units sold" for each campaign, over the same dates as the ad reports.
3. **Paste this into Claude**:

```
I've uploaded the "Off-Amazon Attribution Recovery Model DEMO" files, my off-Amazon ad reports and my Amazon Attribution report. Please:
1. Read README.en.md first.
2. Turn my reports into campaigns.csv, daily.csv and attribution.csv (columns as in the README) in a new folder.
   - category: Google search ads (brand or non-brand keywords) = search; ads in social feeds like Facebook or TikTok = social; video ads like YouTube, and display ads = video_display.
   - landing: the ad links straight to Amazon = direct; the ad goes to my own website first and a button there goes to Amazon = via_site.
   - amazon_clicks: for direct campaigns use ad clicks; for via_site campaigns use how many times the "Go to Amazon" button on my site was clicked.
   - attributed_units: use "Total units sold" from the Amazon Attribution report, not "Units sold". Match campaign names to campaigns.csv, and list any you can't match so I can tell you. If a market has no such report, leave it out. Don't fill in 0.
3. I'll give you the average selling price per unit for each market. Put it in prices.csv (skip this if I don't).
4. Run python3 demo.py <new folder>, show me the results, and explain each number in plain English.
```

Want to see what it looks like first? Run the sample shop (simulated): `python3 demo.py sample` (output in `sample/result.csv`).

## Three tables to prepare (plus an optional fourth)

| File | Columns | What goes in it |
|---|---|---|
| `campaigns.csv` | campaign, market, category, landing | One row per campaign: name, market (US, JP, DE...), ad category, landing |
| `daily.csv` | date, campaign, clicks, spend, amazon_clicks | One row per campaign per day: date, campaign name, clicks, spend, clicks that reached Amazon |
| `attribution.csv` | campaign, attributed_units | One row per campaign: campaign name (same as in `campaigns.csv`), units recorded by Amazon Attribution. Same dates as `daily.csv` |
| `prices.csv` (optional) | market, avg_price | One row per market: average selling price per unit. Needed for sales, ROAS and ACOS |

For `attributed_units`, use "Total units sold" from the Amazon Attribution report. It covers the advertised products plus other products from the same brand. "Units sold", right next to it, covers the advertised products only, so don't use that one ([Amazon's guide](https://advertising.amazon.com/library/guides/basics-of-amazon-attribution)). Amazon Attribution is free; sellers need to be enrolled in Brand Registry. It's only available in some marketplaces for now; see [Amazon's guide](https://advertising.amazon.com/library/guides/basics-of-amazon-attribution) for the current list. The DEMO still runs for markets without it, as a rough reference only.

The DEMO also runs without `attribution.csv`. It then uses clicks and benchmarks only, which is clearly less accurate and good only as a rough reference. If just one market has no data, leave that market out.

Spend and prices must be in the same currency. The only requirement is Python with pandas.

Results are printed on screen and saved to `result.csv`: market, clicks, clicks to Amazon, spend, CPC (cost per click), units recorded by Amazon, estimated units, and times (the estimate divided by the units Amazon recorded); with prices, also estimated sales, ROAS and ACOS (ad spend ÷ sales). The sample shop gives this:

| Market | Recorded by Amazon | Estimated | Times |
|---|---|---|---|
| AU | none; estimated from clicks and benchmarks | 273.1 units | – |
| US | 307 units | 809.7 units | 2.64x |

US has Amazon Attribution data, so both estimates are used. AU shows a market without it: the DEMO estimates from clicks and benchmarks instead, and adds a reminder.

A market gets a one-line reminder in these three cases:

- **May be too low**: Amazon recorded more units than the clicks suggest. When you see this, first check that the dates and the column are right.
- **No Amazon Attribution data**: clearly less accurate; rough reference only.
- **Amazon recorded fewer than 100 units**: small numbers, larger error.

If some campaigns have no matching Amazon Attribution units, or a whole market recorded 0, that is also written on screen and in `result.csv`.

## On the same simulated test, the DEMO gets 5 out of 10 right and the full model gets 7 to 8

The test covers 1,500 simulated shops and 3,480 questions. Each question is one market in one shop, and every question has a known answer. An estimate within 25% of the true answer counts as right: if the true answer is 100 units, anything from 75 to 125 is right.

| Method | Questions right |
|---|---|
| Taking Amazon's own number at face value (Amazon Attribution) | 2 out of 10 |
| This DEMO | 5 out of 10 |
| Full model (not public) | 7 to 8 out of 10 |
| Questions the full model marks "very confident" (about 1 in 6) | at least 9 out of 10 |

- When the DEMO misses, it's too high about six times out of ten and too low the other four. Low misses are typically about 40% under; high misses are typically about 48% over.
- How much Amazon undercounts in the simulated shops was set when the test was written. I couldn't find any public data on how much it undercounts in the real world.

So use the DEMO to understand the method and get a rough sense of scale. Don't base budget decisions on it directly.

## Across all versions so far, the model has been tested on more than 36,000 simulated questions

That's a running total from the early versions to now, and it includes the questions about on-Amazon ads. No single version took them all.

## The full model isn't public, but it can also do these three things

- Estimate what share of orders from on-Amazon ads would have happened without the ads.
- Compare off-Amazon and on-Amazon ads using the same metrics and the same 14-day window, to see which pays off better.
- Flag which off-Amazon numbers you can trust.

## Tested on simulated data only

The scores and features above have been tested only on simulated shops. Nothing has been validated on a real ad account yet, so accuracy on real accounts is still unknown.

## For anything beyond off-Amazon ads, use the analysis kit

Why revenue changed, on-Amazon ads, the Buy Box, inventory and the next 13 weeks are covered in a separate repository: [Amazon Analysis Kit for Claude](https://github.com/kevin-amzdata/amazon-analysis-kit). Its off-Amazon section uses this DEMO.

## Author

Kevin Cheng

- Threads: [@kevin.amzdata](https://www.threads.com/@kevin.amzdata)
- LinkedIn: [kevin-amzdata](https://www.linkedin.com/in/kevin-amzdata)
- X: [@kevin_amzdata](https://x.com/kevin_amzdata)

## License: free to use, adapt and use commercially, with credit

Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Kevin Cheng and say what you changed. Full text in [LICENSE](LICENSE).

Copyright (c) 2026 Kevin Cheng

# Do stocks keep rising after a split? Post-split drift vs momentum, US stocks 2000–2025

Stock splits are back in the news every time a large company announces one, and the market lore is that splitting stocks keep outperforming. Ikenberry, Rankine and Stice (1996) found positive abnormal returns in the year after splits; Byun and Rozeff (2003), with a longer sample and careful benchmarks, found little or none. Companies usually split after a big run-up, so the question is whether the post-split return is a split effect or just momentum. This project tests it on 1,327 forward splits by liquid US companies from January 2000 to October 2025, comparing each splitter with stocks that had the same prior 12-month return and similar liquidity. The design and pass marks were committed before any result (`PREREGISTRATION.md`, first commit).

## Results

- **Splitters beat the market, but splitters are momentum stocks.** In the 12 months after the split, the average splitter returned 10.1%, against 3.1% for the S&P 500 over the same windows. But the median splitter had already risen 42% in the year before the split, and 49% of them were in the top fifth of stocks by prior return.
- **Against stocks with the same momentum and liquidity, the edge mostly disappears.** The matched benchmark returned 8.4%, leaving +1.5 points for splitters (Newey-West t = 1.14; 47% of splitters beat their benchmark). In 2000–2012 the gap was +2.9 points (t = 1.68); in 2013–2025 it was −0.1 points (t = −0.04).
- **A portfolio of recent splitters did not reliably beat matched stocks:** +0.13% a month (t = 0.92), about 1.6% a year, holding about 51 stocks on average. 2-for-1 or larger splits did slightly better (+3.1 points, t = 1.91), still short of the bar.
- **Reverse splits did not underperform matched stocks** (+6.7 points, t = 0.82, 194 events), but this sample is the most exposed to survivorship: companies that reverse-split and then delisted are likely missing from the data.

Pre-registered hypotheses: **H1** forward splits earn a positive 12-month benchmark-adjusted return, t > 2: **rejected** (t = 1.14). **H2** in both halves: **rejected**. **H3** calendar-time portfolio, t > 2: **rejected** (t = 0.92). **H4** reverse splits underperform, t < −2: **rejected**.

![Returns after forward splits](reports/figures/split_returns.png)

![Calendar-time splitters vs matched stocks](reports/figures/calendar_abn.png)

## The commercial case

| Element | What it is |
|---|---|
| Who pays | Wealth platforms and broker research desks that publish "split candidates", event-driven and systematic equity teams, financial media data teams |
| The problem | Split announcements are marketed as buy signals, but the comparison is almost always with the index, not with stocks that had the same run-up |
| The product | An event-study service: for any corporate event, the return against matched-momentum and matched-liquidity stocks, by period, with the base rate |
| Proof | 1,327 forward splits over 25 years; matched benchmarks; design fixed in advance; halves and calendar time reported |
| Pricing logic | Illustrative: on $100m put into splitters for a year, the raw edge over the S&P 500 was about $7.0m, but only about $1.5m (not statistically reliable) over matched momentum stocks; separating the two is the product. $20–40k a year per desk |
| Adoption risk | The answer is often "it's momentum", which is less exciting to publish |
| KPI | Share of published event signals that survive a matched-benchmark test |

## Method

1. Data: the defeatbeta mirror's split events, split-adjusted daily prices and dividends, and company profiles (operating companies only), checksum-pinned. Monthly total returns from month-end closes.
2. Universe: each month, the 2,000 most liquid companies (median daily dollar volume, averaged over the previous 3 months), with 12 months of history.
3. Events: forward splits 1.5-for-1 to 20-for-1 and reverse splits 1-for-2 to 1-for-50, Jan 2000 – Oct 2025, one per stock per year, the stock in the universe at the end of the ex-date month.
4. Benchmark: equal-weighted 12-month return of universe stocks in the same prior-12-month return quintile and dollar-volume tercile, excluding stocks with a split within 12 months.
5. Tests: event-month averages with Newey-West errors (11 lags); calendar-time portfolio of stocks within 12 months of a split vs their matched buckets (3 lags).

Deviations from the pre-registration: (1) a data guard was added after the first run returned impossible benchmark values from bad price prints in the mirror: monthly returns above +300% and months with a split-adjusted price below $1 are dropped; (2) liquidity is the average of three monthly medians of daily dollar volume, not one 3-month median (for speed).

```mermaid
flowchart LR
  A["Split events, split-adjusted prices, dividends, profiles (sha256 pinned)"] --> B["Monthly total returns for US operating companies; top 2,000 by liquidity each month"]
  B --> C["Forward splits 1.5-20 for 1 and reverse splits, Jan 2000 - Oct 2025"]
  B --> D["Benchmark: same prior-12-month return quintile and liquidity tercile, no split nearby"]
  C --> E["12-month return after the split minus benchmark; Newey-West across event months"]
  D --> E
  C --> F["Calendar-time portfolio of recent splitters vs matched stocks"]
  E --> G["Verdict: four tests fixed in advance"]
  F --> G
```

## Run it

```
pip install -r requirements.txt
make ingest                  # downloads the four mirror files to data/raw and checks sha256
make run                     # reports/metrics.json, events_*.csv, calendar.csv and figures (under a minute)
make test
```

## Limits

- The mirror covers companies listed today, so stocks that split and later delisted are under-represented (survivorship); this matters most for reverse splits.
- The ex-date is used, not the announcement date; the announcement-day jump is not measured.
- Size is proxied by trading liquidity; no book-to-market control.
- Events cluster in 2000–2007 (843 of 1,327); splits became rarer after 2008.

## Sources

- defeatbeta Yahoo Finance mirror (split events, prices, dividends, profiles): huggingface.co/datasets/defeatbeta/yahoo-finance-data, ODC-BY.
- Ikenberry, D. L., Rankine, G. and Stice, E. K. (1996). "What do stock splits really signal?" *Journal of Financial and Quantitative Analysis* 31(3), 357–375.
- Byun, J. and Rozeff, M. S. (2003). "Long-run performance after stock splits: 1927 to 1996." *Journal of Finance* 58(3), 1063–1085.
- Newey, W. K. and West, K. D. (1987). *Econometrica* 55(3), 703–708.

Independent research on public data, not investment advice. Analysis, code, charts and text were produced with AI assistance and reviewed by the author.

# Pre-registration: do stocks keep rising after a split?

Committed before any result was computed (daily build, 3 Dec 2026).

## Question
After a US company splits its stock, does the share price keep outperforming over the next 12 months, once we compare it with stocks that had the same prior momentum and trading size? Or is the "post-split drift" just momentum?

## Data (real, public, checksum-pinned)
defeatbeta Yahoo Finance mirror on Hugging Face (ODC-BY): `stock_split_events.parquet` (sha256 a7c9d600…), `stock_prices.parquet` (split-adjusted daily closes and volume, sha256 ef14bb75…), `stock_dividend_events.parquet` (sha256 ce90a534…), `stock_profile.parquet` (sha256 62df8339…, to keep operating companies). SPY as the market.

## Events
- Forward split: split factor between 1.5 and 20, ex-date Jan 2000 – Oct 2025 (so 12 months of returns follow).
- Reverse split: factor between 0.02 and 0.5, same window.
- Only one event per stock in any 12-month window (the first); the stock must be in the month's universe (below) at the end of the ex-date month.

## Universe and benchmark
- Each month-end, the 2,000 operating companies with the highest median daily dollar volume over the previous 3 months (needs 12 months of history).
- Benchmark for each event: the equal-weighted average 12-month total return of all universe stocks in the same prior-12-month-return quintile and the same dollar-volume tercile at the same month-end, excluding stocks with a split in the previous or next 12 months.
- Event return: 12-month total return (price + dividends) from the end of the ex-date month.

## Hypotheses
- H1: forward splits earn a positive 12-month benchmark-adjusted return: the mean across event months is > 0 with a Newey-West t > 2 (11 lags, months overlap).
- H2: H1 holds in both 2000–2012 and 2013–2025 (positive, t > 2 each).
- H3: a calendar-time portfolio holding every stock in the 12 months after its forward split, equal-weighted, has a positive monthly benchmark-adjusted return with Newey-West t > 2.
- H4: reverse splits earn a negative 12-month benchmark-adjusted return, t < −2.

## Also reported (descriptive)
Raw 12-month returns vs SPY; prior 12-month returns of splitters; results by split size; survivorship caveat.

## What would change the conclusion
If H1–H3 fail while raw returns beat SPY, the honest reading is that post-split outperformance is momentum, not a split effect. Any change after results will be listed in the README as a deviation.

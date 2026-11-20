# L01 — Point in time and look-ahead bias

Version 0.2 · Used by: `common`, every module · Design: [00 §2](../design/00_overview.md), [01](../design/01_common_data_layer.md)

## 1. The question

When a backtest says "on 2015-03-31 the strategy bought X", could anyone actually have known
everything the strategy used to make that decision on that date?

## 2. Intuition first

A backtest is a time machine with one rule: when you travel back, you may bring nothing from the
future. Look-ahead bias is any way the future sneaks into the suitcase. It rarely looks like
cheating. It looks like an ordinary database join.

A company's fiscal year ends on 31 December. Its annual report is filed in late February. A
database stores the revenue figure under "period end = 31 December". A strategy that rebalances
on 31 January and joins on period end "knows" a number that will not be published for another
month. Nothing in the code says "future"; the bias lives in which date column was used.

Three timestamps for the same number, and only one is safe to trade on:

```mermaid
timeline
    title One annual revenue figure, three dates
    2014-12-31 : Period end : what the number describes
    2015-02-26 : Filing accepted by the SEC : first moment anyone could know it (available_at)
    2015-08-10 : Amended filing : the number is restated; the database now shows the new value
```

A second, quieter leak: **restatements**. If the database keeps only the latest value, a backtest
in March 2015 sees the restatement filed in the summer. The market in March saw the original.

## 3. Precise version

- `available_at(r)`: the earliest moment record `r` could have been known by a market participant.
- A decision at time `t` may use record `r` only if `available_at(r) <= t`.
- A feature computed from several records carries `feature_available_at = max(available_at)` of its inputs.
- **Look-ahead bias:** any feature used at decision time `t` with `feature_available_at > t`.
- **First-reported value:** for each (company, concept, period), the value from the earliest filing.
  Later amendments are new rows with their own `available_at`, never overwrites.
- **Execution lag:** a signal computed from the close at `t` trades at the next close, so it never
  earns the price move it observed.

## 4. Worked example

Monthly strategy, decision on the last business day of each month.

| Decision date | Revenue row joined on period end | Joined on `available_at` |
|---|---|---|
| 2015-01-30 | FY2014 (filed 2015-02-26): **future** | FY2013 (filed 2014-02-27): correct |
| 2015-02-27 | FY2014: available since 2015-02-26, correct | FY2014: correct |
| 2015-04-30 | restated value, if only the latest is stored: **future** | original FY2014: correct |
| 2015-09-30 | FY2014 restated value (filed 2015-08-10) | latest known: restated, correct *for September* |

Two of the four rows leak, and neither looks wrong in code review.

## 5. In this repository

- `common/pit.py`: `as_of(df, t)` keeps rows with `available_at <= t`; `latest_as_of` picks the
  newest per key; `assert_no_look_ahead` raises if any feature row was not available at its decision time.
- Design 00 §2 sets `available_at` per source, choosing the later plausible time when unsure (ADR-0003).
- p2 runs the look-ahead check on every backtest; a violation is an automatic REJECT.

## 6. Common mistakes

- Joining fundamentals on period end, or on filing *date* without the time of day.
- Storing only the latest value of a revised series (macro data, restated financials).
- Building today's index constituents into a historical universe (this is survivorship bias, a
  cousin of look-ahead: the future decides who is in the sample).
- Using the closing price at `t` both to compute the signal and as the entry price.
- Normalizing a feature with statistics from the whole sample (the mean includes future data).

## 7. Check yourself

<details><summary>1. A 10-Q is accepted at 17:45 ET on a Friday. Your decision time is 16:00 ET that Friday. Can you use it?</summary>

No. `available_at` is 17:45, after the 16:00 decision. It becomes usable at the next decision time.
</details>

<details><summary>2. You z-score a factor using the mean and standard deviation of 2010–2024, then backtest 2012–2024. What is wrong?</summary>

The 2012 z-score uses information from 2013–2024. Standardize cross-sectionally at each date,
or with statistics from data available at that date only.
</details>

<details><summary>3. Why is choosing the *later* plausible timestamp the safe default?</summary>

Too late costs a little signal; too early can make an impossible strategy look profitable. The
errors are not symmetric.
</details>

## 8. What building it taught me

1. **The free source decides the timestamp precision.** The SEC bulk archive gives each fact's
   filing *date*, not its acceptance *time*. The safe stamp is the end of that date in New York
   time: acceptance can't be later, so the stamp can only be late, never early. A monthly strategy
   loses nothing; a daily one would.
2. **"Available" has a time zone.** End of 1 May in New York is 03:59:59 UTC on 2 May. Stamping it
   23:59:59 UTC would make a filing look known four hours before it was.
3. **A data series can quietly lose its history.** The ICE BofA credit indices on FRED now keep
   three years, so a backtest that worked last year fails to reproduce. Raw snapshots stored per
   retrieval day are what make a run repeatable.
4. **Membership is data too.** The universe is stored as one member list per month end, built only
   from facts known then. An issuer that stops filing stays in the months when it was a member;
   deleting it would be survivorship bias inside the universe.
5. **A data provider's own release lag counts.** A FRED market value for date D is posted the
   next business morning, so it is usable at that morning's 09:00 ET, not at D's close.

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261119 | First version, written before building `common` |
| 0.2 | 20261120 | Section 8 filled from building `common` v0.3 |

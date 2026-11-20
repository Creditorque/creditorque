# Learning notes

Notes that build intuition for the ideas this platform rests on. They are written to be revised:
each note is updated as the module that uses it is built, with what the implementation and the
results actually taught. The design documents say *what* the system does; these notes say *why it
has to*, with a worked example for each idea.

## How the ideas build on each other

Read bottom-up: each idea needs the ones below it.

```mermaid
flowchart BT
    subgraph F["Foundations"]
        PIT["L01 Point in time<br/>what could you have known, and when?"]
        RET["Returns, risk, Sharpe ratio"]
    end
    subgraph V["Validation (p2)"]
        SEL["L02 Selection bias and the Deflated Sharpe Ratio<br/>the best of many tries is not one try"]
        CV["L03 Time-series cross-validation<br/>purging and embargo"]
        PBO["L04 Probability of backtest overfitting<br/>does the in-sample winner stay a winner?"]
        CAL["Validating the validator<br/>false positive rate and power"]
    end
    subgraph C["Credit (p1, p3)"]
        CB["L05 Credit basics<br/>spread, duration, rating, default, recovery"]
        FAC["L06 Credit factors<br/>value, quality, momentum, low risk"]
        EV["L07 Event prediction and calibration"]
    end
    subgraph K["Knowledge, agents (p4, p5)"]
        BT["L08 Bitemporal data and knowledge graphs"]
        LLM["L09 LLM extraction you can audit"]
        AG["L10 Automated research without fooling yourself"]
    end

    PIT --> CV
    RET --> SEL
    SEL --> PBO
    CV --> PBO
    SEL --> CAL
    PBO --> CAL
    RET --> CB
    CB --> FAC
    PIT --> FAC
    CAL --> FAC
    CV --> EV
    CB --> EV
    PIT --> BT
    BT --> LLM
    LLM --> AG
    CAL --> AG
    FAC --> AG
```

## Notes

| # | Note | Used by | Status |
|---|---|---|---|
| L01 | [Point in time and look-ahead bias](L01_point_in_time.md) | common, every module | v0.1, written before building |
| L02 | [Selection bias and the Deflated Sharpe Ratio](L02_selection_bias_dsr.md) | p2 | v0.1, written before building |
| L03 | [Time-series cross-validation: purging and embargo](L03_purged_cv.md) | p2, p3 | v0.1, written before building |
| L04 | [Probability of backtest overfitting](L04_pbo.md) | p2, p1, p5 | v0.1, written before building |
| L05 | Credit basics | p1, p3 | planned, before p1 |
| L06 | Credit factors | p1, p5 | planned, before p1 |
| L07 | Event prediction and calibration | p3 | planned, before p3 |
| L08 | Bitemporal data and knowledge graphs | p4 | planned, before p4 |
| L09 | LLM extraction you can audit | p3, p4 | planned, before p4 |
| L10 | Automated research without fooling yourself | p5 | planned, before p5 |

## Shape of every note

1. **The question**: the one question the idea answers.
2. **Intuition first**: a story or picture, no formulas.
3. **Precise version**: the definition and formula, with every symbol named.
4. **Worked example**: real numbers, computed, not guessed.
5. **In this repository**: where the idea lives in code and design.
6. **Common mistakes**: how people get it wrong.
7. **Check yourself**: questions with answers folded away.
8. **What building it taught me**: filled in during and after the build; this is where
   intuition gets corrected by contact with real data.
9. **Revision log**.

A note is never rewritten to hide an earlier misunderstanding. When the build shows an earlier
version was wrong, the correction goes in section 8 and the revision log, so the learning path stays visible.

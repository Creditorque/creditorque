# Design self-critique, round 3: steering risk

Lens: assume results may have been steered, consciously or not. Where could a choice made after
seeing results flatter the work?

| # | Finding | Severity | Change | Where |
|---|---|---|---|---|
| 1 | Thresholds and expectations could be adjusted after results are seen, and nothing would show it. | major | Pre-registration: rules committed before the first real run; reports cite their commit. | Design 02 §5.5 |
| 2 | Calibrating the referee on the engine's own Gaussian generator could hide thresholds tuned to that world. | major | Calibration repeated with fat-tailed, volatility-clustering returns and a regime shift. | Design 02 §8 |
| 3 | p3's audit claimed recall, but missed events never become candidates, so recall was unmeasurable as designed. | major | Extra audit of non-candidate 8-Ks where misses are most likely; miss rate bounds recall. | Design 04 §3 |
| 4 | The p4 replay event was to be chosen by hand, which invites picking a case where alerts look prescient; no false-alarm baseline. | major | Event chosen by a pre-written rule; a control issuer with no event replayed the same way. | Design 05 §7 |
| 5 | Modules did not say in advance what failure looks like, so any outcome could be narrated as success. | major | Question, success criterion and acceptable negative result per module. | Design 00 §1.1 |

Correction (found by the pre-commit review of this round): finding 3's fix claimed the miss rate
"bounds recall". It does not by itself: the number of missed events is the miss rate times the
size of the non-candidate stratum. The fix now estimates missed events with an upper bound and
reports recall as an interval (Design 04 §3).

Considered and kept:
- The LLM may know real outcomes (p3 text, p4 replay, p5 ideas). Already addressed by masked
  variants and stated limitations; no design change can remove it fully.
- Equal-weight composite (ADR-0004) could itself be seen as a choice made for convenience. Kept: it
  minimizes trials, and the alternative would be a new, separately counted family.

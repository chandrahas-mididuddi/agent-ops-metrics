# Agent ops report — document-processing

Runs: 50 · Successful: 44 · Failed: 6
Mean task latency: 2437 ms

## Cost per successful task

**$0.0156 per successful task** (total cost of successful runs divided by the number of successful runs).
Wasted cost on failed runs: $0.0556.

## Per-step latency and failure rate

| step | calls | p50 (ms) | p95 (ms) | failure rate | cost ($) |
| --- | --- | --- | --- | --- | --- |
| fetch | 50 | 121 | 184 | 6.0% | 0.0100 |
| plan | 47 | 426 | 690 | 0.0% | 0.0705 |
| call_model | 51 | 1724 | 2607 | 9.8% | 0.6120 |
| validate | 46 | 98 | 143 | 2.2% | 0.0368 |
| store | 45 | 62 | 91 | 2.2% | 0.0135 |

Highest failure rate: **call_model** at 9.8% (51 calls). That is where to look first.

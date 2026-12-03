# agent-ops-metrics

Granular operational metrics for agent workflows: p50/p95 latency per
step, real cost per successful task, and failure rate per step, with
traces you can actually read.

> Portfolio project. Not affiliated with any company, and not used in
> production anywhere. It is a working demo of how I think about
> observability for agents: measure the task, not the call, because a
> task that retries three times costs three calls.

## The problem, in plain words

When an agent workflow is slow or expensive, the usual dashboard tells
you almost nothing useful. It shows total calls, total tokens, maybe an
average latency. But the questions you actually need answered are
different: which step is slow, which step fails most, and what does one
finished task really cost, retries included?

Averages hide all of that. A p95 tells you what the bad cases look like.
Cost per successful task tells you what a finished unit of work costs,
instead of what one API call costs. And a failure rate per step tells you
where to look first instead of guessing.

## How it works

```
src/agent_metrics/
  models.py    StepEvent, StepStats, TaskSummary. One event per step run.
  tracker.py   Records events, computes percentiles (nearest-rank),
               per-step failure rates, and cost per successful task.
               A run counts as successful if every step it attempted
               has at least one successful event — a failed attempt
               followed by a good retry still counts.
  report.py    The markdown report: per-step table first, then cost.
  demo.py      A demo document-processing workflow (fetch → plan →
               call_model → validate → store) that produces real events
               from seeded distributions.
  api.py       FastAPI: record events, read step stats, task summaries,
               reports, and per-run traces.
```

The tracker has a context manager, `track_step`, that times one step and
records it as failed if the body raises — and re-raises, so the workflow
can handle the failure itself. Metrics never swallow errors.

## How to run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=src pytest -q

# produce the demo report (50 runs, seed 42)
PYTHONPATH=src python -m agent_metrics.demo --runs 50 --seed 42
uvicorn agent_metrics.api:app --reload
```

## What the numbers mean

The table below is the actual output of the demo run in this repo
(`python -m agent_metrics.demo --runs 50 --seed 42`, events in
`data/events.jsonl`, report in `data/demo_report.md`). The latencies and
costs are simulated from fixed distributions with a seeded generator, and
the cost rates are demo rates written in `config/metrics.yaml`. They are
not production numbers, and they are not meant to look like any real
system. They are here so you can see what the report looks like when the
numbers come from code, not from typing.

```
Runs: 50 · Successful: 44 · Failed: 6
Mean task latency: 2437 ms

Cost per successful task: $0.0156
Wasted cost on failed runs: $0.0556

| step       | calls | p50 (ms) | p95 (ms) | failure rate | cost ($) |
| ---------- | ----- | -------- | -------- | ------------ | -------- |
| fetch      | 50    | 121      | 184      | 6.0%         | 0.0100   |
| plan       | 47    | 426      | 690      | 0.0%         | 0.0705   |
| call_model | 51    | 1724     | 2607     | 9.8%         | 0.6120   |
| validate   | 46    | 98       | 143      | 2.2%         | 0.0368   |
| store      | 45    | 62       | 91       | 2.2%         | 0.0135   |
```

Three things to read out of that table. First, the model call is the
whole story: p50 of 1.7 seconds, p95 of 2.6 seconds, and almost 10% of
calls failing. Second, cost per successful task ($0.0156) is higher than
the cost of one clean run ($0.0148), because retries are in the number —
that is the point of measuring per task instead of per call. Third, the
wasted cost ($0.0556) is small in absolute terms here, but it is the
number that grows first when a step starts failing more often.

One honesty note: with 45–51 calls per step, the p95 is a real
percentile here, but only just. With fewer than 20 calls the report
says so explicitly, because a p95 from 4 samples is just the slowest
call with a fancy name.

## Failure modes

- **A step fails.** It is recorded with its error, the task is marked
  failed, and the cost of the failed run shows up as wasted cost. The
  failure is visible in the report, not hidden in an average.
- **A retry succeeds.** The task counts as successful, but both the
  failed attempt and the retry are in the numbers — the cost per
  successful task includes the retry, which is the honest way to count it.
- **A step is missing from a run.** A run that fails at fetch never
  reaches the later steps, so later steps simply have fewer calls. The
  report does not pretend they ran.
- **Events arrive out of order.** The tracker does not care about order;
  it groups by run id and step.

## Honest limitations

- Latencies and costs in the demo are simulated. The tracker itself is
  real — it will record whatever your workflow gives it — but the demo
  numbers are not evidence about any real model.
- Events live in memory (and optionally a JSONL file). There is no
  database, no retention policy, and no dashboard. For a real deployment
  you would want this data in something queryable.
- Percentiles are nearest-rank, which is simple and slightly crude. With
  small samples the p95 is shaky, and the report warns you about it.
- There is no alerting. The report tells you the model call is failing
  9.8% of the time; nothing pages you about it.

## What I would do differently with more time

I would add a cost budget per task type that pages someone when cost per
successful task drifts up week over week, and I would store events in a
real database so the report could show trends instead of a single run.
The per-step table would stay exactly the same — it is the part that
actually helps.

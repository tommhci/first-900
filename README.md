# We cut an alert by 92%. The first 900 characters were identical.

On December 9, 2026, a monitor checked 22 things. Four were healthy, one build check timed out, sixteen jobs depended on a single scheduler query that failed, and one disk-sampling file was three hours old against a two-hour limit.

The alert title said **18 bad**. The message body had a 900-character limit and cut off inside the first scheduler error. The one condition we could actually confirm, the stale sampler, never made it into the notification. We had no evidence that the disk was full or that any of those 16 jobs had actually failed.

## Why deduplication changed nothing

On December 30, 2026, I replayed the December 9 input. Keeping only the first instance of each distinct error text, even giving deduplication a free pass on space for repeat counts, shrank the alert by 92% yet left the outgoing body unchanged character for character.

| Message before clipping | Characters | Start index of the stale-sampler line (0-based) |
|---|---:|---:|
| Original | 12,434 | 12,414 |
| After removing 15 repeats | 1,003 | 983 |

The first duplicate started *after* the 900-character cutoff. Removing all 15 repeats saved 11,431 characters and changed zero characters in the delivered body. Even stripping the header, check names, and separators still left `184 + 738 = 922` characters of distinct diagnostics ahead of the sampler.

Dropping whole lines from the end until the message fit did not help either. It left 222 characters on screen and 678 unused, while the stale-sampler line needed only 21 characters (including its newline) and was still dropped.

**One regression test worth adding to any alert formatter:** place one short, independently actionable finding *after* a long diagnostic, assert that the final bounded message still names that finding, and then run the same test with only a single copy of the diagnostic. A flood test alone can trick you into shipping deduplication that fixes nothing.

## What would have changed the next action

> Disk sample stale — 3 h old, limit 2 h.  
> Unknown — 16 jobs, one scheduler query failed. Build check timed out.

That is an English reconstruction of the compact summary. It separates what is confirmed from what is currently unobserved, while keeping the detailed errors in the incident record. A monitoring outage can itself be urgent, so the unknown checks still get a short explicit line.

## Reproduce in plain Python 3

Open [repro.py](repro.py) or choose **Code → Download ZIP**, extract it, and run this from the extracted folder with Python 3 (use `python` instead of `python3` on Windows; no external packages required):

```sh
python3 -I repro.py
```

Expect `raw prefix 4 of 6` versus `summary 6 of 6`. Those counts are exhaustive reorderings of the three distinct entries, not incident probabilities. Each placeholder preserves the exact Unicode character length of the original field. The script uses a known marker to isolate formatting behavior; a production monitor still needs its checks to emit that classification.

~~~python
from itertools import permutations

limit = 900
header = "H" * 11


def line(name_length, diagnostic):
    return "N" * name_length + ":" + diagnostic


build = line(25, "B" * 184)
names = [20, 19, 26, 18, 21, 28, 26, 22, 20, 16, 17, 24, 20, 28, 25, 21]
jobs = [line(n, "J" * 738) for n in names]
stale = line(6, "D" * 13)
rows = [build, *jobs, stale]


def render(entries):
    return "\n".join([header, *entries])


unique = {}
for row in rows:
    unique.setdefault(row.split(":", 1)[1], row)
full, small = render(rows), render(unique.values())
assert (len(full), full.index(stale)) == (12434, 12414)
assert (len(small), small.index(stale)) == (1003, 983)
assert full[:limit] == small[:limit] and stale not in small[:limit]

whole = list(unique.values())
while len(render(whole)) > limit:
    whole.pop()
assert len(render(whole)) == 222 and stale not in whole
assert len(render(whole + [stale])) <= limit


def summary(entries):
    first = [r for r in entries if r == stale]
    return render(first + ["16 jobs unknown: query failed", "Build unknown: timeout"])


orders = list(permutations(unique.values()))
print("raw prefix", sum(stale in render(p)[:limit] for p in orders), "of", len(orders))
print("summary", sum(stale in summary(p)[:limit] for p in orders), "of", len(orders))
assert all(len(summary(p)) <= limit and stale in summary(p) for p in orders)
~~~

## What was already known

In [Prometheus Alertmanager issue #2923](https://github.com/prometheus/alertmanager/issues/2923), `iuhenio` reported a Telegram delivery failure on May 16, 2022 when message truncation broke HTML tags. On December 15, 2024, `KonstantinNosov` shared a template that fell back to a shorter format, dropped whole alerts with a truncation notice, and was later updated to output firing alerts first. Maintainers closed issue #2923 on March 9, 2026 via PR #5074 (released in Alertmanager `v0.32.0`), which sends a fallback message in HTML parse mode when a Telegram notification exceeds the character limit. (Checked December 30, 2026.)

Those changes address transport-layer breakage and Telegram's length limit. Our failure happened *before* transport: even with valid syntax, a 92% deduplication pass, or whole-line truncation, the only confirmed anomaly still vanished before the 900-character cutoff.

## Scope and limits

The 900-character limit was ours, and the December 9 record and its classification are my account. The script independently verifies the length arithmetic and formatting policies. It cannot establish what anyone read on a phone, whether a real incident was missed, or how often this happens in other stacks.

If you maintain an alerting pipeline, how do you test that a short confirmed failure survives long upstream diagnostics? Counterexamples and edge cases are welcome in this repository's Issues.

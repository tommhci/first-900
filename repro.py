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

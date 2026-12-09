# 0/1 Knapsack Blitz (make.fun entry)

Exact 0/1 knapsack solver for the make.fun **"0/1 Knapsack Blitz: Fastest Solver Wins"** bounty.

`main.py` is a Python 3.13 / standard-library-only solver. It reads one test batch from `/input/<id>.in` and writes answers to `/output/<id>.out` (one maximum total value per case, in input order).

## Approach

For each case (after filtering items heavier than `W` and zero-weight positive-value items), the solver picks the cheapest exact method that fits the case's bounds:

| Condition | Method | Notes |
|---|---|---|
| All usable items fit (`sum(weight) <= W`) | Sum values | O(n) |
| `n <= 30` usable items | Meet-in-the-middle | Split/merge with Pareto pruning (weight↑, value↑) |
| `n * W <= 2,000,000` | Capacity DP | 1D 0/1 DP over capacity; group by weight keeping top values |
| `n * sum(value) <= 2,000,000` | Value DP | 1D min-weight-for-value DP; group by value keeping min weights |
| Fallback (non-bound cases) | Same DPs / small BnB | Safety net |

DP inner loops use a C extension compiled at runtime with `gcc` when available; otherwise a pure-Python vectorized fallback (`list` + `map`/`itertools`) is used.

## I/O format

- Input: `T`, then per case `N W` and `N` lines/pairs `weight value` (decimal ints, space-separated).
- Output: `T` lines, each the exact maximum total value (decimal int). LF after last line.
- Env overrides: `IN_DIR` (default `/input`), `OUT_DIR` (default `/output`).

## Run

```sh
# competition-style (one .in file in IN_DIR)
IN_DIR=/input OUT_DIR=/output python3 main.py

# local example check
mkdir -p /tmp/in /tmp/out
cp path/to/case.in /tmp/in/
IN_DIR=/tmp/in OUT_DIR=/tmp/out python3 main.py
diff -u path/to/case.out /tmp/out/case.out
```

## Notes

- Handles `N=0`, `W=0`, all-too-heavy items, value-0 items, and large `W` (up to 10^18).
- No network, no third-party packages, Python stdlib only.

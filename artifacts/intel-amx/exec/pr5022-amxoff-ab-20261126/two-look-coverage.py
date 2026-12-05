#!/usr/bin/env python3
"""pr5022-amxoff-ab-20261126: how often does the decision rule of status/debug-amd-regression.md (section 4.7) give
a wrong verdict when it may look at the data twice?

Words: pass = one repetition of a comparison of two builds. Paired difference = the rate of the second build minus
the rate of the first build inside one pass. Interval = the confidence interval of the mean paired difference:
mean +- t * sd / sqrt(n), with Student's t for n - 1 degrees of freedom. Look = one time at which the interval is
computed and a verdict may be given. Limit = the value that the rule tests against (minus half of the nightly loss).

The rule looks after 4 passes. If the interval contains the limit, 4 more passes run and the rule looks again at
all 8 values. The worst case for a wrong verdict is a true mean that equals the limit: every verdict is then wrong.
The script draws sets of 8 independent normal differences with that mean and counts the sets with a verdict.

It prints the share of wrong verdicts for:
  one look at 4 values and one look at 8 values, 95 % interval each (the reference: 5 % is expected)
  two looks with a 95 % interval each (the rule before review round 2)
  two looks with a 97.5 % interval each (the rule since review round 2: the two looks share the 5 %)
  the same when the second look is always taken and replaces the first (a cell that waits for another cell)

The t values are computed here from the density by numeric integration, so the script needs no table.

Usage: python3 -B two-look-coverage.py [number of sets] [seed]
"""
import math
import sys

import numpy as np

SETS = int(sys.argv[1]) if len(sys.argv) > 1 else 150000
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 5022


def t_cdf(x, df, steps=20000):
    """P(T <= x) for Student's t, x >= 0, by Simpson's rule on the density from 0 to x."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda u: c * (1 + u * u / df) ** (-(df + 1) / 2)
    h = x / steps
    s = f(0) + f(x) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, steps))
    return 0.5 + s * h / 3


def t_quantile(p, df):
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < p else (lo, mid)
    return (lo + hi) / 2


def outside(d, t):
    """True per set: the interval of the values in d does not contain the true mean, which is 0 here."""
    n = d.shape[1]
    return np.abs(d.mean(axis=1)) > t * d.std(axis=1, ddof=1) / math.sqrt(n)


def main():
    t = {(conf, n): t_quantile(1 - (1 - conf) / 2, n - 1) for conf in (0.95, 0.975) for n in (4, 8)}
    for (conf, n), v in sorted(t.items()):
        print("t for a %.1f %% interval of %d values: %.4f, so the interval is mean +- %.3f x sd"
              % (100 * conf, n, v, v / math.sqrt(n)))
    d = np.random.default_rng(SEED).standard_normal((SETS, 8))
    first, both = d[:, :4], d
    rows = (("one look at 4 values, 95 % interval", outside(first, t[0.95, 4])),
            ("one look at 8 values, 95 % interval", outside(both, t[0.95, 8])),
            ("two looks, 95 % interval each (rule before round 2)",
             outside(first, t[0.95, 4]) | outside(both, t[0.95, 8])),
            ("two looks, 97.5 % interval each (rule since round 2)",
             outside(first, t[0.975, 4]) | outside(both, t[0.975, 8])),
            ("second look always taken, 97.5 % interval of 8 values", outside(both, t[0.975, 8])))
    print("%d sets of 8 normal differences with the true mean equal to the limit, seed %d" % (SETS, SEED))
    for label, wrong in rows:
        print("%-56s wrong verdict in %.2f %% of the sets" % (label, 100 * wrong.mean()))
    again = ~outside(first, t[0.975, 4])
    print("with the 97.5 %% rule the second look was needed in %.1f %% of these sets" % (100 * again.mean()))


main()

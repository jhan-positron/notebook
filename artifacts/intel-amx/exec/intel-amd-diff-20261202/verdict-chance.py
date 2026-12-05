#!/usr/bin/env python3
"""intel-amd-diff-20261202: how many pairs test 1 needs (plan muse-glimmer/status/PR5666-intel-amd-difference.md).

Words: pair difference = layer time at array offset 512 minus layer time at 2304, in microseconds (us). sd = the
standard deviation of the pair differences. T = the limit, 2.6 us. Interval = mean +- f x sd, with f = the 0.9875
quantile of Student's t with n - 1 degrees of freedom over the square root of n (the 97.5 % interval of the stored
comparisons). Verdict = "slower" (whole interval above +T), "faster" (below -T), "same" (inside +-T), "open" (else).

The script prints the factor f for 4, 8, 12 and 16 pairs. Then it draws pair differences from a normal distribution
with a given mean and sd, 60,000 times for each case, and prints how often each verdict comes out, in percent. The
means and sds are the stored values of the 8 pairs of build E (exec/results/amd-mech-20261130/
intel-amd-join-wait-20261202.txt): engine 0-2 alone +4.427 us with sd 1.793 us, both engines +5.398 us with sd
1.871 us. The result is an estimate: real pair differences need not follow a normal distribution, and the sd of a
run with one engine is not known.

Usage: verdict-chance.py > ../results/intel-amd-diff-20261202/verdict-chance-20261202.txt
"""
import math
import random
import statistics

T = 2.6
TRIALS = 60000


def t_quantile(p, v):
    c = math.gamma((v + 1) / 2) / (math.sqrt(v * math.pi) * math.gamma(v / 2))
    pdf = lambda x: c * (1 + x * x / v) ** (-(v + 1) / 2)

    def cdf(x, steps=20000):
        h = x / steps
        s = pdf(0) + pdf(x) + sum((4 if i % 2 else 2) * pdf(i * h) for i in range(1, steps))
        return 0.5 + s * h / 3
    lo, hi = 0.0, 60.0
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < p else (lo, mid)
    return (lo + hi) / 2


def chance(mean, sd, n, f):
    c = {"slower": 0, "same": 0, "open": 0, "faster": 0}
    for _ in range(TRIALS):
        d = [random.gauss(mean, sd) for _ in range(n)]
        m, s = statistics.fmean(d), statistics.stdev(d)
        lo, hi = m - f * s, m + f * s
        if lo > T:
            c["slower"] += 1
        elif hi < -T:
            c["faster"] += 1
        elif -T < lo and hi < T:
            c["same"] += 1
        else:
            c["open"] += 1
    return "  ".join("%s %5.1f %%" % (k, 100 * v / TRIALS) for k, v in c.items())


def main():
    print("interval factor f (0.9875 quantile of Student's t over the square root of the pair count):")
    f = {}
    for n in (4, 8, 12, 16):
        q = t_quantile(0.9875, n - 1)
        f[n] = q / math.sqrt(n)
        print("  %2d pairs: quantile %.4f, factor %.4f" % (n, q, f[n]))
    print()
    print("chance of each verdict, limit %.1f us, %d draws per case, seed 20261202:" % (T, TRIALS))
    random.seed(20261202)
    cases = (("loss as stored for engine 0-2: mean +4.427 us, sd 1.793 us", 4.427, 1.793),
             ("no loss: mean 0 us, sd 1.793 us", 0.0, 1.793),
             ("loss as stored for both engines: mean +5.398 us, sd 1.871 us", 5.398, 1.871),
             ("loss at the limit: mean +2.6 us, sd 1.793 us", 2.6, 1.793),
             ("loss of engine 0-2 with twice the sd: mean +4.427 us, sd 3.586 us", 4.427, 3.586))
    for label, mean, sd in cases:
        for n in (8, 16):
            print("  %-68s %2d pairs: %s" % (label, n, chance(mean, sd, n, f[n])))


if __name__ == "__main__":
    main()

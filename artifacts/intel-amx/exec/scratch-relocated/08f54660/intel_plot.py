"""Text interval plot of the Intel check for the console report, from the facts file intel-fresh.json.
One row per case: [ and ] are the ends of the 97.5 % interval, o is the mean, L is the limit of the rule.
At most 70 columns per line. Usage: intel_plot.py <intel-fresh.json>"""
import json
import sys

F = json.load(open(sys.argv[1]))
LO, HI, PER = -1.0, 1.5, 0.05          # axis from -1.0 % to +1.5 %, 0.05 % per column
W = int(round((HI - LO) / PER))
LABEL = 17


def col(v):
    c = int(round((v - LO) / PER))
    if not 0 <= c <= W:
        raise SystemExit("value outside the axis: %s" % v)
    return c


labels = [" "] * (W + 8)
ticks = ["-"] * (W + 1)
for v in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
    c = col(v)
    ticks[c] = "|"
    s = "%+.1f" % v if v else "0"
    start = max(0, c - len(s) // 2)
    labels[start:start + len(s)] = list(s)
print("Decode rate on the Intel machine: fix build minus base build, in %")
print(" " * LABEL + "".join(labels).rstrip())
print(" " * LABEL + "".join(ticks))
name = {"glm": "Glimmer", "l8b": "llama"}
outside = []
for c in sorted(F["cases"], key=lambda c: (c["cell"], c["amx"] != "on")):
    label = ("%-" + str(LABEL) + "s") % ("%s, AMX %s" % (name[c["cell"]], c["amx"]))
    if c["hi"] > HI or c["lo"] < LO:
        # A case outside the axis: the limit mark, then an arrow with the numbers.
        line = [" "] * (W + 1)
        line[col(c["limit"])] = "L"
        tail = "  ---> %+.2f (%+.2f to %+.2f)" % (c["diff"], c["lo"], c["hi"])
        print(label + "".join(line).rstrip() + tail)
        outside.append(c)
        continue
    line = [" "] * (W + 1)
    a, b, m, lim = col(c["lo"]), col(c["hi"]), col(c["diff"]), col(c["limit"])
    for i in range(a, b + 1):
        line[i] = "-"
    line[a], line[b], line[m] = "[", "]", "o"
    if line[lim] != " ":
        raise SystemExit("the limit lies inside the interval of %s %s: draw this row by hand" % (c["cell"], c["amx"]))
    line[lim] = "L"
    print(label + "".join(line).rstrip())
if outside:
    print("--->  = right of this axis (mean and interval in %).")
print("L = limit of the rule (half of the nightly loss).")
print("[ o ] = 97.5 %% interval and mean of %s." % " or ".join(sorted({"%d passes" % c["n"] for c in F["cases"]})))

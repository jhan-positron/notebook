#!/usr/bin/env python3
"""Interim scan against three model counts at once (least squares with an intercept), kernel time and layer time.
Read only. Usage: scan_multi.py READOUT_JSON MODEL_COUNTS_TSV"""
import json, sys, math
import numpy as np
d = json.load(open(sys.argv[1]))
head = None; rows = {}
for line in open(sys.argv[2]):
    if line.startswith("#"): continue
    f = line.rstrip("\n").split("\t")
    if head is None: head = f; continue
    rows[f[0]] = dict(zip(head, f))
cols = ["O>V", "P>S", "VS>O"]
for cell in ("T", "X"):
    for key in ("kernel", "layer_us"):
        m = d["part_b"][cell]["measures"][key]
        dd = {int(k): v for k, v in m["d"].items()}
        idx = sorted(dd)
        X = np.array([[1.0] + [float(rows[str(i)][c]) for c in cols] for i in idx]); y = np.array([dd[i] for i in idx])
        beta, res, rank, sv = np.linalg.lstsq(X, y, rcond=None)
        r = y - X @ beta
        s2 = float(r @ r) / (len(y) - X.shape[1])
        cov = s2 * np.linalg.inv(X.T @ X)
        se = np.sqrt(np.diag(cov))
        base = m["base_mean"]
        txt = []
        for j, c in enumerate(cols, start=1):
            if key == "kernel":
                txt.append("%s %+.3f ticks per event (2 se %.3f)" % (c, beta[j] / 100 * 64 * base, 2 * se[j] / 100 * 64 * base))
            else:
                txt.append("%s %+.5f %% per event (2 se %.5f)" % (c, beta[j], 2 * se[j]))
        print("cell %s, %-8s n %d, residual sd %.3f %%: %s" % (cell, key, len(y), math.sqrt(s2), "; ".join(txt)))

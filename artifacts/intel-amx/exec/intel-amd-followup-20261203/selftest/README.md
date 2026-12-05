# Desk tests of the tools of part 3 (queues aq, aq2p, aq2, aq3)

Everything here is a TEST TOOL. No file here holds a measurement, and no tool here sends a command to a test
machine. The folders that these tools write hold copies of real runs under other names, or random values: test
data, not results.

| File | What it does | Origin |
|---|---|---|
| `rf.py` | Builds a run folder in the real file format for every run of the queues, from copies of finished real runs, with the planned names, environment lines and address reports. One argument per fault case. | session, 2026-12-04 |
| `cases.sh` | Runs `aq-readout.py` on 15 such folders and checks the lines that each case must show. `OUT=<scratch folder> bash cases.sh` (about 1 GB, about 4 minutes). Last line: "ALL CASES AS EXPECTED". | session |
| `make_fake.py` | A synthetic complete read-out with random values, to test the texts of the report generator. It replaces the run reader, so it does not test the reading of a run. `CASES=<scratch folder of cases.sh> python3 -B make_fake.py OUTDIR clean`. | session |
| `ptext.py` | Prints the plain text of a generated page around given phrases. | session |
| `mynames.py` | Name check of a run list before a start: no run name of the list may have a marker or a file in the results folder. `python3 -B mynames.py <run list>`. Reads only. | checking agent of the tool review |
| `dmg.py` | Test of the run reader on real run files with one damaged copy (kinds: sha, addr, env, ok). | checking agent |
| `kv_offsets.py`, `vstar_offsets.py` | Offsets of the K plane, the V plane and `v_star` from a sample table of the nightly build y or the probe build Y. | reviewer agent |
| `alias_model.py`, `model_counts.tsv` | Desk model: counts the reads that follow a write to another address with the same low 12 bits, for one page visit of build YB. No measurement stands behind it, and no rule uses it. | reviewer agent |
| `scan_multi.py`, `vshift_bound.py`, `vsshift_bound.py` | Fits of the kernel time of the scan against the counts of the desk model (exploring). | checking agent |

The record of the review that produced the agent tools: `../aq2-tools-review.md`.

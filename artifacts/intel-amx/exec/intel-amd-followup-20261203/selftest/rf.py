#!/usr/bin/env python3
"""TEST ONLY: a run folder in the real file format for every run of the queues aq, aq2p and aq2, so that
aq-readout.py reads it on its full path (the run reader, the address report, the sha256 line, the .ok marker, the
sample tables). NOT measurements: each run is a copy of a finished real run of the same cell and build (the donor),
under the planned run name, with the planned environment line and the planned address report. The layer time of a
run can be scaled (option scale=) by a change of the cycle counts in the copy of the timer file.

Usage: rf.py OUTDIR [case ...]
Cases (each changes the clean folder in one point):
  no-aq2            no run list of the queue aq2 and no run of it (the state before the queue aq2)
  no-aq2p           no run list of the queue aq2p and no position run
  env-dy            one run of setting DY carries one more environment word
  env-order         one run of part C has two environment words in the other order (not void since 2026-12-04 22:26 UTC)
  env-twice         one run of part C carries one planned environment word twice
  ref2-missing      the second reference run of the queue aq2 is missing
  ref2-void         the second reference run of the queue aq2 has AMX off
  pos-nosample      the table of one position run has no sample in the second kernel (no O, no P of that kernel)
  pos-sha           one position run reports another sha256
  pos-moved         the table of the probe build shows T at another offset
  pos-damaged       the maps file of one position run is empty
  pick=T:a:b,X:c:d  the placements of part C in the run list of the queue aq2 (default T:5:9,X:11:3)
  bad-line          one log line of a run of part A contradicts itself
  no-rate           the request file of one run of part B is damaged
  aq-missing        the last reference run of the queue aq is missing
  aq3=T or aq3=T,X  with the run list and the runs of the queue aq3 (second pass of the scan) for these cells
  aq3-ref-void      the second reference run of the queue aq3 has AMX off (needs aq3=)
  aq3-missing       one placement run of the second pass of cell T is missing (needs aq3=)
  aq3-env           one base run of the second pass of cell T carries another S switch (needs aq3=)
"""
import json
import os
import re
import shutil
import subprocess
import sys

X = '/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203'
REAL = '/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/l2'
SP = '/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/sp/'
NAMES = {"Q": "q_pack", "T": "s_transposed", "S": "s_pages", "P": "p_weights", "O": "o"}
PROGRAMS = {"nightly-y": (0x337EDB0, 0x337F560, 0x2F40), "probe-Y": (0x1A6F1F0, 0x1A6F9A0, 0x3080)}
SHA = {"YB": "5f2af43037274685", "Y": "a0b197549f9e764e", "y": "83fc3961befa17d9"}
out = sys.argv[1]
cases = set(a for a in sys.argv[2:] if not a.startswith("pick=") and not a.startswith("aq3="))
aq3 = ([a[4:].split(",") for a in sys.argv[2:] if a.startswith("aq3=")] or [None])[0]
pick = ([a[5:].replace(",", " ") for a in sys.argv[2:] if a.startswith("pick=")] or ["T:5:9 X:11:3"])[0]


def spec(*args):
    return subprocess.run([sys.executable, '-B', X + '/make-aq-spec.py'] + list(args), capture_output=True, text=True, check=True).stdout


os.makedirs(out + '/l2/logs', exist_ok=True)
os.makedirs(out + '/l2/sp', exist_ok=True)
lists = {"aq": open(X + '/i3b35/specs/aq.spec').read()}
if "no-aq2p" not in cases:
    lists["aq2p"] = spec('positions', 'wrap=/var/tmp/jhan/intel-amd-followup-20261203/scripts-04')
if "no-aq2" not in cases:
    lists["aq2"] = spec('part-c', *pick.split())
if aq3:
    lists["aq3"] = spec('scan2', *aq3)
for name, text in lists.items():
    open('%s/queue-extra-%s.spec' % (out, name), 'w').write(text)
done = sorted(f[:-3] for f in os.listdir(REAL) if f.endswith('.ok'))


def sha_of(run):
    m = re.search(r"binary: sha256 (\w+) ", open(os.path.join(REAL, run + '.txt'), errors='replace').read())
    return m.group(1) if m else None


def donors(cell, arm):
    d = [r for r in done if r.startswith('%s__%s__p' % (cell, arm)) and sha_of(r) == SHA[arm]
         and os.path.exists(os.path.join(REAL, 'logs', r + '.1-2.attnstats'))]
    if arm == "YB":
        d = [r for r in d if 95000 <= int(r.rsplit('__p', 1)[1]) < 95990 or int(r.rsplit('__p', 1)[1]) >= 96000]     # runs of the queue aq
    return d


def table(arm, shift=None, drop_pv=False):
    """The stored sample table of the nightly run, as lines. For the probe build the instruction pointers go to the
    kernel addresses of that program, and the registers are changed so that the places read T 3,968, S 0, P 1,472,
    O 0 (setting DB). shift: {column: bytes} added on top. drop_pv: no line in the second kernel."""
    maps = open(SP + 'H__y__p39107.maps.0').read()
    base = [int(x.split()[0].split('-')[0], 16) for x in maps.split('\n') if x.endswith('bin/rinzler') and int(x.split()[2], 16) == 0][0]
    rows = open(SP + 'H__y__p39107.tsv').read().split('\n')
    col = {c: i for i, c in enumerate(rows[0].split('\t'))}
    res = [rows[0]]
    for row in rows[1:]:
        f = row.split('\t')
        if len(f) < len(col):
            res.append(row)
            continue
        rip = int(f[col['rip']], 16) - base
        kernel = [i for i in (0, 1) if PROGRAMS['nightly-y'][i] <= rip <= PROGRAMS['nightly-y'][i] + 0x4f4]
        if kernel and drop_pv and kernel[0] == 1:
            continue
        add = dict(shift or {})
        if kernel and arm == "Y":
            f[col['rip']] = hex(rip - PROGRAMS['nightly-y'][kernel[0]] + PROGRAMS['probe-Y'][kernel[0]] + base)
            for c, v in (("fs_base", PROGRAMS['probe-Y'][2] - PROGRAMS['nightly-y'][2] + (1472 - 1792)), ("rsp", 3968 - 3008), ("rdx", -512),
                         ("r15", -512), ("rbx", -512)):
                add[c] = add.get(c, 0) + v
        if kernel:
            for c, v in add.items():
                f[col[c]] = hex(int(f[col[c]], 16) + v)
        res.append('\t'.join(f))
    return maps, '\n'.join(res)


POOL, COUNT, USED = {}, {}, {}
for qname, text in lists.items():
    rows = [l for l in text.split('\n') if l and not l.startswith('#')]
    for l in rows:
        p, cell, arm, rounds, env, hooks, label = l.split('|')
        run = '%s__%s__p%s' % (cell, arm, p)
        if ("ref2-missing" in cases and run == "H__y__p80915") or ("aq-missing" in cases and run == "H__y__p80913"):
            continue
        if "aq3-missing" in cases and run == "T__YB__p97317":
            continue
        dcell = cell if (cell, arm) not in (("T", "y"), ("X", "y")) else "H"      # no real run of the nightly build in cell T or X
        key = (dcell, arm)
        if key not in POOL:
            POOL[key] = donors(dcell, arm)
            assert POOL[key], "no donor for %s %s" % key
        i = COUNT.get(key, 0)
        COUNT[key] = i + 1
        d = POOL[key][i % len(POOL[key])]
        USED[run] = d
        if "env-dy" in cases and "setting DY" in label and run.endswith("99403"):
            env += " TRON_PROBE_K_PREFETCH=8"
        if "env-order" in cases and "setting CS" in label and run.endswith("99002"):
            w = env.split()
            w[1], w[2] = w[2], w[1]
            env = " ".join(w)
        if "env-twice" in cases and "setting CS" in label and run.endswith("99002"):
            env += " " + env.split()[1]
        if "ref2-void" in cases and run == "H__y__p80915":
            env += " TRON_AMX_DISABLE=1"
        if "aq3-ref-void" in cases and run == "H__y__p80918":
            env += " TRON_AMX_DISABLE=1"
        if "aq3-env" in cases and run == "T__YB__p97203":
            env = env.replace("TRON_PROBE_AMX_S_OFFSET=2880", "TRON_PROBE_AMX_S_OFFSET=2944")
        text_d = open(os.path.join(REAL, d + '.txt'), errors='replace').read()
        text_d, n = re.subn(r"(engine \S+ extra environment: ).*", lambda m: m.group(1) + env + " ", text_d, count=1)
        assert n == 1, d
        text_d = text_d.replace(d, run)
        if "pos-sha" in cases and run == "X__y__p80922":
            text_d = re.sub(r"binary: sha256 \w+ ", "binary: sha256 0123456789abcdef ", text_d)
        open(os.path.join(out, 'l2', run + '.txt'), 'w').write(text_d)
        if "no-rate" in cases and run == "T__YB__p97103":
            open(os.path.join(out, 'l2', run + '.json'), 'w').write("{ damaged")
        else:
            shutil.copy(os.path.join(REAL, d + '.json'), os.path.join(out, 'l2', run + '.json'))
        for ext in ('attnstats', 'threads'):
            shutil.copy(os.path.join(REAL, 'logs', d + '.1-2.' + ext), os.path.join(out, 'l2', 'logs', run + '.1-2.' + ext))
        place = {a: int(v) for a, v in re.findall(r"TRON_PROBE_AMX_(\w)_OFFSET=(\d+)", env)}
        log = []
        for line in open(os.path.join(REAL, 'logs', d + '.1-2.log'), errors='replace'):
            if 'attn_probe:' in line:
                log.append(line)
            elif 'amx_probe:' in line and arm == "YB":
                if 'first use of' in line:
                    m = re.search(r"amx_probe: tid (\d+) first use of (\w+) at (0x[0-9a-f]+), offset (\d+)", line)
                    a = [k for k, v in NAMES.items() if v == m.group(2)][0]
                    addr = (int(m.group(3), 16) & ~0xFFF) + place[a]
                    log.append("amx_probe: tid %s first use of %s at %#x, offset %d\n" % (m.group(1), m.group(2), addr, place[a]))
                else:
                    log.append("amx_probe: q_pack offset %d, s_transposed offset %d, s_pages offset %d, p_weights offset %d, o offset %d\n" % tuple(
                        place[a] for a in "QTSPO"))
        if "bad-line" in cases and run == "T__YB__p95002":
            log.append("amx_probe: tid 4242 first use of s_pages at 0x7f0000001240, offset 512\n")
        open(os.path.join(out, 'l2', 'logs', run + '.1-2.log'), 'w').write(''.join(log))
        open(os.path.join(out, 'l2', run + '.ok'), 'w').close()
        if hooks.startswith('WRAP='):
            maps, tsv = table(arm, shift={"rsp": 64} if ("pos-moved" in cases and run == "T__Y__p80923") else None,
                              drop_pv=("pos-nosample" in cases and run == "T__y__p80921"))
            open(os.path.join(out, 'l2', 'sp', run + '.maps.0'), 'w').write("" if ("pos-damaged" in cases and run == "X__Y__p80924") else maps)
            open(os.path.join(out, 'l2', 'sp', run + '.tsv'), 'w').write(tsv)
json.dump({"donor_of": USED, "pools": {"%s %s" % k: v for k, v in POOL.items()}}, open(out + '/donors.json', 'w'), indent=1)
print("runs written: %d. Donor pools: %s" % (len(USED), ", ".join("%s %s: %d" % (k[0], k[1], len(v)) for k, v in sorted(POOL.items()))))
